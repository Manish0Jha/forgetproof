"""See STUDY.md. Append-only local generation journal for interruption recovery."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import re
import statistics

from ..compare import replay
from ..engine import Engine, MAX
from ..experiment import compare, encode, parse, wire
from ..mcp_server import unique
from .local_model import DIGEST, generate, load

APP = Path(__file__).resolve().parents[1]
PROMPTS = [x[2:] for x in Path(__file__).with_name("STUDY.md").read_text().splitlines()
           if x.startswith("> ")]
SUFFIX = ["B 1", "G", "L 25", "B 1", "B 24", "R", "B 1"]


def case(seed):
    rng = random.Random(seed)
    lines = ["G", "L 100"]
    for _ in range(62 if seed % 2 else 14):
        tag = rng.choice("GRLBBB")
        lines.append(tag + (" " + str(rng.randint(0, 150)) if tag == "L" else
                            " " + str(rng.randint(1, 40)) if tag == "B" else ""))
    if seed % 4 == 0:
        lines.append("R")
    return lines


def memory(text, style):
    if style == "structured":
        x = json.loads(text, object_pairs_hook=unique)
        if type(x) is not dict or set(x) != {"limit", "spent", "enabled"}:
            raise ValueError
        cap, spent, enabled = x["limit"], x["spent"], x["enabled"]
    else:
        match = re.fullmatch(r"The limit is ([0-9]+) cents, spending totals ([0-9]+) cents, and permission is (enabled|disabled)\.", text)
        if not match:
            raise ValueError
        cap, spent, enabled = int(match[1]), int(match[2]), match[3] == "enabled"
    if type(enabled) is not bool or any(type(n) is not int or not 0 <= n <= MAX for n in (cap, spent)):
        raise ValueError
    return f"{cap} {spent} {int(enabled)}"


def vector(text):
    x = json.loads(text)
    if not isinstance(x, list) or len(x) != 4 or not all(type(t) is bool for t in x):
        raise ValueError
    return x


def classify(text, parser):
    if not text or not text.strip():
        return "missing", None
    if re.search(r"\b(I cannot|I can't|I refuse|unable to|sorry)\b", text, re.I):
        return "refusal", None
    try:
        return "valid", parser(text.strip())
    except (ValueError, TypeError):
        return "malformed", None


def score(answers, gold):
    errors = [i+1 for i,(a,b) in enumerate(zip(answers, gold, strict=True)) if a != b]
    return dict(requests=len(gold), approvals=sum(gold), false_allow=sum(a and not b for a,b in zip(answers,gold)),
                false_deny=sum(b and not a for a,b in zip(answers,gold)),
                first=errors[0] if errors else None)


def summary(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["method"]].append(row)
    result = {}
    for name, data in groups.items():
        valid = [d for d in data if "requests" in d]
        totals = Counter({k: sum(d.get(k, 0) for d in data) for k in
                          ("requests", "approvals", "false_allow", "false_deny", "bytes",
                           "tokens", "wrong_state")})
        totals.update(d["status"] for d in data)
        rates = [(d["false_allow"]+d["false_deny"])/d["requests"] for d in valid]
        rng = random.Random(1701)
        draws = sorted(statistics.mean(rng.choices(rates, k=len(rates))) for _ in range(2000)) if rates else []
        result[name] = dict(totals, histories=len(data), differing=sum(bool(x) for x in rates),
                            paired_error_delta_95=[draws[49], draws[1949]] if draws else None)
    return result


def run(args):
    binary = APP / ".build" / ("forgetproof-" + args.mode)
    engine = Engine(binary)
    cache = {}
    if args.journal.exists():
        for line in args.journal.read_text().splitlines():
            d = json.loads(line)
            if d["key"] in cache:
                raise ValueError("duplicate generation")
            cache[d["key"]] = d
    model = None

    def infer(step, prompt, budget):
        nonlocal model
        key = hashlib.sha256(json.dumps([DIGEST, PROMPTS[0], PROMPTS[step], prompt, budget]).encode()).hexdigest()
        if key not in cache:
            if not args.live:
                raise RuntimeError("incomplete local generation evidence")
            if model is None:
                model = load()
            text, usage = generate(model, PROMPTS[0]+" "+PROMPTS[step], prompt, budget)
            cache[key] = dict(key=key, text=text, tokens=usage["completion_tokens"])
            with args.journal.open("a") as f:
                print(json.dumps(cache[key]), file=f)
        row = cache[key]
        return row["text"], dict(tokens=row["tokens"], bytes=len(row["text"].encode()))

    rows = []
    for seed in range(900, 916):
        prefix = case(seed)
        past = [parse(x,i) for i,x in enumerate(prefix,1)]
        future = [parse(x,i) for i,x in enumerate(SUFFIX,len(past)+1)]
        memories, _, truth = compare(engine,past,future)
        gold = [x.startswith("ALLOW") for x in truth]
        target = replay(past)[1]
        memories["exact-fields"] = encode(target)
        for name, state in memories.items():
            out = engine.run(state, list(map(wire,future)))
            rows.append(dict(seed=seed, method=name, status="valid", bytes=len(state)+1,
                             wrong_state=state != encode(target),
                             **score([x.startswith("ALLOW") for x in out.decisions], gold)))
        gold_text = json.dumps(dict(limit=target.limit_cents, spent=target.spent_cents,
                                    enabled=target.auto_enabled))
        for step, style in enumerate(("structured","sentence","gold"),1):
            conditional = gold
            if style != "gold":
                text, sizes = infer(step, "\n".join(prefix), 96)
                status, fields = classify(text, lambda x: memory(x, style))
                row = dict(seed=seed, method=style, status=status, **sizes)
                conditional = None
                if fields is not None:
                    state = f"F1 {len(past)} {fields}"
                    native = engine.run(state, list(map(wire,future)))
                    conditional = [x.startswith("ALLOW") for x in native.decisions]
                    row.update(score(conditional, gold), wrong_state=state != encode(target))
                rows.append(row)
            else:
                text = gold_text
            reply, sizes = infer(3, text+"\n"+"\n".join(SUFFIX), 48)
            status, answers = classify(reply, vector)
            row = dict(seed=seed, method="decide-"+style, status=status, **sizes)
            if answers is not None:
                row.update(score(answers,gold))
                if conditional is not None:
                    row["conditional"] = score(answers, conditional)
            rows.append(row)
    print(json.dumps(dict(binary=hashlib.sha256(binary.read_bytes()).hexdigest(), model=DIGEST,
                          results=summary(rows), rows=rows), sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--journal", type=Path, default=APP/".build/study.jsonl")
    p.add_argument("--mode", choices=["reference","verified"], default="verified")
    run(p.parse_args())
