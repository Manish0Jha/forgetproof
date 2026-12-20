"""Score the preregistered, paired equal-byte experiment. No live inference."""
from collections import Counter, defaultdict
from functools import lru_cache
import json
import random
import re
import struct
import zlib

from ..engine import Engine, EMPTY, MAX
from .challenge import BUDGETS, HELD, SEEDS, history, replay, future, wire
from .generations import APP, HASHES, read


def integer(n):
    raw = bytearray()
    while n >= 128:
        raw.append(128 | (n & 127))
        n >>= 7
    raw.append(n)
    return bytes(raw)


def unpack(raw):
    value = shift = 0
    for i, b in enumerate(raw):
        value |= (b & 127) << shift
        if b < 128:
            return value, raw[i+1:]
        shift += 7
    raise ValueError("incomplete integer")


def decode(name, raw):
    if name == "compressed":
        raw = zlib.decompress(raw)
        name = "history"
    if name == "history":
        lines = raw.decode().splitlines()
        return len(lines), replay(lines)[0]
    if name == "native":
        _, seq, c, p, b = raw.decode().split()
        return int(seq), (int(c), int(p), int(b))
    if name == "fixed":
        seq, c, p, b = struct.unpack(">QQQB", raw)
        return seq, (c, p, b)
    seq, tail = unpack(raw)
    if name == "recent":
        return seq, replay(tail.decode().splitlines())[0]
    if name in HASHES:
        return seq, tuple(map(int, tail.strip().split(b",")))
    cap, tail = unpack(tail)
    used, tail = unpack(tail) if name == "varint" else (0, tail)
    enabled, = tail
    return seq, (cap, used, enabled)


def encode(lines, state, native, budget):
    seq, (cap, paid, on) = len(lines), state
    start = integer(seq)
    blob = wire(lines)
    yield "history", blob
    yield "compressed", zlib.compress(blob, 9)
    yield "fixed", struct.pack(">QQQB", seq, cap, paid, on)
    yield "native", (native+"\n").encode()
    yield "varint", start+integer(cap)+integer(paid)+bytes([on])
    yield "balance", start+integer(max(0, cap-paid))+bytes([on])
    while len(start)+len(blob) > budget:
        blob = blob.partition(b"\n")[2]
    yield "recent", start+blob


def classify(text):
    if not text.strip():
        return "missing"
    if re.search(r"\b(refuse|unable|cannot|sorry|can't)\b", text, re.I):
        return "refusal"
    if not re.fullmatch(rb"(?:0|[1-9][0-9]{0,19}),(?:0|[1-9][0-9]{0,19}),[01]", text.strip().encode()):
        return "malformed"
    return "valid" if max(map(int, text.split(","))) <= MAX else "malformed"


def numbered(lines, cursor):
    return [" ".join([line[0], str(i), *line.split()[1:]]) for i, line in enumerate(lines, cursor+1)]


def experiment(binary, journals):
    return score(Engine(binary), journals)


def score(engine, journals):
    stats = defaultdict(Counter)
    bootstrap = defaultdict(list)
    for seed in SEEDS:
        prefix = history(seed)
        suffix = future(prefix)
        seq = len(prefix)
        expected = replay(prefix)[0]
        final, all_choices = replay(prefix+suffix)
        gold = all_choices[-8:]
        native = engine.run(EMPTY["F1"], numbered(prefix, 0)).state
        if native != "F1 "+" ".join(map(str, (seq, *expected))):
            raise AssertionError(("prefix", seed))

        @lru_cache(None)
        def resume(state):
            result = engine.run("F1 "+" ".join(map(str, (seq, *state))), numbered(suffix, seq))
            choices = [x.startswith("ALLOW ") for x in result.decisions]
            restored = tuple(map(int, result.state.split()[2:]))
            if (restored, choices) != replay(suffix, state):
                raise AssertionError(("transition", seed, state))
            return restored, choices

        if resume(expected) != (final, gold):
            raise AssertionError(("restart", seed))
        for budget in BUDGETS:
            candidates = list(encode(prefix, expected, native, budget))
            if seed in HELD:
                candidates.extend((name, integer(seq)+data[seed]["text"].encode())
                                  for name, data in journals.items())
            for name, raw in candidates:
                status = "valid"
                tokens = 0
                if name in journals:
                    row = journals[name][seed]
                    status, tokens = classify(row["text"]), row["tokens"]
                if status == "valid" and len(raw) > budget:
                    status = "over"
                groups = ["held"] if seed in HELD else []
                if name not in journals:
                    groups.append("all")
                if status == "valid":
                    cursor, state = decode(name, raw)
                    if cursor != seq or (name in {"native","fixed","varint","history","compressed"}
                                         and state != expected):
                        raise AssertionError(("codec", seed, name))
                    end, decisions = resume(state)
                    errors = [i for i, (a,b) in enumerate(zip(decisions, gold, strict=True)) if a != b]
                for group in groups:
                    key = (group, budget, name)
                    c = stats[key]
                    c.update(attempts=1, tokens=tokens, candidate_bytes=len(raw))
                    c[status] += 1
                    if status != "valid":
                        continue
                    c.update(retained=len(raw), wrong_state=int(state != expected),
                             wrong_final=int(end != final), differing=bool(errors),
                             errors=len(errors), first_four=sum(i < 4 for i in errors),
                             false_allow=sum(not gold[i] for i in errors),
                             false_deny=sum(gold[i] for i in errors))
                    if errors:
                        c["first_"+str(errors[0]+1)] += 1
                    if budget == 512:
                        bootstrap[key].append(len(errors))
    result = {}
    for (group, budget, name), c in sorted(stats.items()):
        c["exact_histories"] = c["valid"] - c["differing"]
        values = bootstrap[group, budget, name]
        if values:
            rng = random.Random(1701)
            draws = sorted(sum(rng.choices(values,k=len(values)))/(8*len(values))
                           for _ in range(2000)) if any(values) else [0.0]*2000
            c["interval"] = [draws[49], draws[1949]]
        result.setdefault(group, {}).setdefault(str(budget), {})[name] = dict(c)
    return result


def main():
    journals = {k:read(k) for k in HASHES}
    if any(sorted(rows) != HELD for rows in journals.values()):
        raise RuntimeError("INCOMPLETE journals")
    verified = APP/".build/forgetproof-verified"
    if verified.read_bytes() != (APP/"bazel-bin/native/forgetproof.verdict").read_bytes():
        raise RuntimeError("verdict mismatch")
    result = experiment(verified, journals)
    if result != experiment(APP/".build/forgetproof-reference", journals):
        raise AssertionError("compiler modes differ")
    result["distinct_completions"] = {name: len({r["text"] for r in rows.values()})
                                      for name, rows in journals.items()}
    print(json.dumps(result, sort_keys=True, indent=1))


if __name__ == "__main__":
    main()
