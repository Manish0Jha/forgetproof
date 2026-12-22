"""Post hoc F1 stress tests. Never replace the frozen challenge or model journals."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random

from ..engine import Engine, MAX
from . import challenge, session_oracle, validation

RESULTS = Path(__file__).with_name("sensitivity.json")


def suffix(seed):
    """No account, prefix, replay result or reference decision is available here."""
    rng = random.Random(90000 + seed - challenge.SEEDS.start)
    lines = []
    for _ in range(8):
        edit = rng.choice(("G", "R", "L", "L", ""))
        if edit:
            lines.append(f"L {rng.randrange(201)}" if edit == "L" else edit)
        lines.append(f"B {rng.randint(1, 50)}")
    return lines


def scaled(lines, unit):
    return [s if len(s) == 1 else f"{s[0]} {int(s[2:]) * unit}" for s in lines]


def header(i, state):
    return "F1 " + " ".join(map(str, (i, *state)))


def run(engine, i, state, events):
    raw = header(i, state)
    numbered = validation.numbered(events, i)
    if engine:
        result = engine.run(raw, numbered)
        return result.state, result.decisions
    status, response = session_oracle.decode(("\n".join([raw, *numbered]) + "\n").encode())
    if status:
        raise AssertionError((raw, events))
    *answers, final = response.decode().splitlines()
    return final, answers


def boundaries(engine):
    # Explicit outcomes, independent of both implementations.
    cases = [
        ((500000, 300000, 0), ["G", "L 200000", "B 100"], [False]),
        ((300000, 100000, 0), ["G", "L 200000", "B 100"], [True]),
        ((MAX, MAX-1, 1), ["L 0", "B 1", "L " + str(MAX), "B 1", "B 1"], [False, True, False]),
        ((MAX, 0, 1), ["R", "B 1", "G", f"B {MAX}", "B 1"], [False, True, False]),
    ]
    for state, events, expected in cases:
        _, answers = run(engine, MAX-len(events), state, events)
        if [a.startswith("ALLOW ") for a in answers] != expected:
            raise AssertionError((state, events, answers))
    for h in range(4):
        i = MAX-h
        left, right = cases[0][0], cases[1][0]
        if engine:
            witness = engine.distinguish(header(i, left), header(i, right))["events"]
        else:
            raw = session_oracle.probe((i, *left), (i, *right))
            witness = [] if raw == b"NONE\n" else raw.decode().splitlines()
        expected = validation.numbered(["G", "L 100001", "B 1"], i) if h == 3 else []
        if witness != expected:
            raise AssertionError((h, witness))
    return len(cases) + 4


def study(engine=None):
    results = {"boundary_checks": boundaries(engine)}
    for scale, unit in [("small", 1), ("large", MAX//200)]:
        counts = Counter(histories=0, approvals=0, requests=0, false_allow=0, false_deny=0)
        for seed in challenge.SEEDS:
            future = scaled(suffix(seed), unit)
            prefix = scaled(challenge.history(seed), unit)
            i = len(prefix)
            state = challenge.replay(prefix)[0]
            final, decisions = challenge.replay(prefix + future)
            gold = decisions[-8:]
            counts.update(histories=1, approvals=sum(gold), requests=len(gold))
            text = header(i, state)
            if run(engine, 0, (0, 0, 0), prefix)[0] != text:
                raise AssertionError(("prefix", seed, scale))
            records = dict(validation.encode(prefix, state, text, 32))
            for name, raw in records.items():
                if name not in ("native", "fixed", "varint", "balance"):
                    continue
                seq, restored = validation.decode(name, raw)
                if seq != i or (name != "balance" and restored != state):
                    raise AssertionError(("codec", seed, name))
                for budget in (16, 32):
                    counts[f"{name}_fit_{budget}"] += int(len(raw) <= budget)
            # All three exact codecs restore identical inputs. Score once without a ceiling.
            for name in ("varint", "balance"):
                _, restored = validation.decode(name, records[name])
                end, answers = run(engine, i, restored, future)
                got = [a.startswith("ALLOW ") for a in answers]
                if name == "varint":
                    if got != gold or end != header(i + len(future), final):
                        raise AssertionError(("exact", scale, seed))
                else:
                    for actual, expected in zip(got, gold, strict=True):
                        if actual != expected:
                            counts["false_allow" if actual else "false_deny"] += 1
        results[scale] = dict(counts)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    observed = study(Engine(args.binary) if args.binary else None)
    print(json.dumps(observed, sort_keys=True, indent=2))
    if observed != json.loads(RESULTS.read_text()):
        raise SystemExit("Sensitivity results differ from the recorded run")
