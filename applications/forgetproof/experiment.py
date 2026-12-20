"""Compare native continuations to full-history replay on synthetic F1 data."""

import argparse
from collections import Counter
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import random

from .compare import replay
from .engine import Engine, EMPTY, MAX
from .events import Event

TAGS = {"G": "grant", "R": "revoke", "L": "limit", "B": "buy"}
NAMES = ("ForgetProof", "assume-grant", "headroom", "recent-8")


def parse(line, seq):
    fields = line.split()
    if not fields or fields[0] not in TAGS or len(fields) != (2 if fields[0] in ("B", "L") else 1):
        raise ValueError("Use G, R, L cents or B cents")
    amount = fields[1] if len(fields) == 2 else "0"
    if not amount.isascii() or not amount.isdigit() or len(amount) > 20 or int(amount) > MAX:
        raise ValueError("Expected a u64 amount")
    return Event(seq, TAGS[fields[0]], int(amount))


def wire(event):
    tag = next(key for key, name in TAGS.items() if name == event.kind)
    suffix = f" {event.cents}" if tag in ("L", "B") else ""
    return f"{tag} {event.sequence}{suffix}"


def encode(state):
    return f"F1 {state.last_sequence} {state.limit_cents} {state.spent_cents} {int(state.auto_enabled)}"


def summaries(engine, past):
    actual = engine.run(EMPTY["F1"], list(map(wire, past))).state
    expected = replay(past)[1]
    if actual != encode(expected):
        raise RuntimeError("prefix disagrees with independent replay")
    recent = [replace(e, sequence=i) for i, e in enumerate(past[-8:], 1)]
    partial = replace(replay(recent)[1], last_sequence=len(past))
    return dict(zip(NAMES, (
        actual,
        encode(replace(expected, auto_enabled=True)),
        encode(replace(expected, limit_cents=max(0, expected.limit_cents - expected.spent_cents),
                       spent_cents=0)),
        encode(partial),
    ), strict=True))


def compare(engine, past, future):
    decisions, end = replay(past + future)
    oracle = tuple(
        f"{'ALLOW' if d else 'DENY'} {e.sequence}"
        for e, d in zip(future, decisions[len(past):], strict=True) if d is not None
    )
    memories = summaries(engine, past)
    results = {name: engine.run(state, list(map(wire, future))) for name, state in memories.items()}
    if results["ForgetProof"].state != encode(end) or results["ForgetProof"].decisions != oracle:
        raise RuntimeError("native continuation disagrees with independent replay")
    return memories, results, oracle


def interactive(engine):
    past = [parse(line, i) for i, line in enumerate(["G", "L 1000000", "L 500000", "B 300000", "R"], 1)]
    future = []
    print("Spent 300000 of 500000 cents. Permission was revoked. Try B 100 or G, L 1, B 1.")
    print("Enter one event per line. G grants, R revokes, L sets the limit, B buys.")
    print("Use reset, probe, or quit. All amounts are synthetic cents.")
    while True:
        memories, results, oracle = compare(engine, past, future)
        print(f"{'Memory':<16} {'Current checkpoint':<32} Decisions after restart")
        print(f"{'Full replay':<16} {'all events retained':<32} {', '.join(oracle) or '-'}")
        for name, result in results.items():
            flag = "  MISMATCH" if result.decisions != oracle else ""
            print(f"{name:<16} {result.state:<32} {', '.join(result.decisions) or '-'}{flag}")
        try:
            line = input("future> ").strip()
        except EOFError:
            return
        if line == "quit":
            return
        if line == "reset":
            future.clear()
        elif line == "probe":
            for name in NAMES[1:]:
                witness = engine.distinguish(results["ForgetProof"].state, results[name].state)
                print(name, json.dumps(witness))
        elif len(future) >= 4096:
            print("Reset to start another continuation.")
        else:
            try:
                future.append(parse(line, len(past) + len(future) + 1))
            except ValueError as error:
                print(error)


def workload(seed, family):
    rng = random.Random(seed)
    choices = ["G", "R", "L", "B"] if family == "edits" else ["B"] * 16 + ["L", "G", "R"]
    events = []
    for seq in range(1, 161):
        tag = rng.choice(choices)
        amount = rng.randrange(1001) if tag == "L" else rng.randint(1, 100) if tag == "B" else 0
        events.append(Event(seq, TAGS[tag], amount))
    return events[:128], events[128:]


def benchmark(engine):
    report = {"binary_sha256": hashlib.sha256(engine.binary.read_bytes()).hexdigest(),
              "seeds": [0, 63], "prefix": 128, "suffix": 32, "families": {}}
    for family in ("edits", "requests"):
        totals = Counter()
        metrics = {name: Counter(false_allow=0, false_deny=0) for name in NAMES}
        for seed in range(64):
            past, future = workload(seed, family)
            memories, results, oracle = compare(engine, past, future)
            totals["history_bytes"] += len("NEW\n" + "".join(wire(e) + "\n" for e in past))
            totals["requests"] += len(oracle)
            totals["approvals"] += sum(x.startswith("ALLOW") for x in oracle)
            for name, result in results.items():
                stats = metrics[name]
                stats["checkpoint_bytes"] += len(memories[name]) + 1
                for actual, expected in zip(result.decisions, oracle, strict=True):
                    if actual != expected:
                        stats["false_allow" if actual.startswith("ALLOW") else "false_deny"] += 1
        report["families"][family] = dict(totals, methods=metrics)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["demo", "benchmark"])
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    engine = Engine(args.binary)
    if args.mode == "demo":
        interactive(engine)
    else:
        print(json.dumps(benchmark(engine), sort_keys=True, indent=2))
