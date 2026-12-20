"""Pinned inputs for the final validation study."""
import random

SEEDS = range(40000, 41024)
HELD = list(SEEDS)[:80]
BUDGETS = (16, 32, 64, 128, 256, 512)


def history(seed):
    rng = random.Random(seed)
    events = ["G", "L 100"]
    for _ in range((16, 32, 64, 128)[seed % 4]-2):
        tag = rng.choice("GRLLBBBBBB")
        events.append(tag if tag in "GR" else f"{tag} {rng.randint(int(tag == 'B'), 200)}")
    return events


def replay(lines, initial=(0, 0, 0)):
    limit, used, on = initial
    charges = [used]
    decisions = []
    for line in lines:
        op, *args = line.split()
        if op in ("G", "R"):
            on = int(op == "G")
        elif op == "L":
            limit = int(args[0])
        elif op == "B":
            n = int(args[0])
            ok = bool(on and n <= limit - sum(charges))
            decisions.append(ok)
            if ok:
                charges.append(n)
        else:
            raise ValueError(op)
    return (limit, sum(charges), on), decisions


def future(prefix):
    _, spent, _ = replay(prefix)[0]
    lines = ["B 1", "G", "B 1", f"L {spent+2}", "B 1", "B 2"]
    approvals = sum(replay(prefix+lines)[1][-4:])
    lines.extend(["G", "L 500"] + ["B 1"]*(4-approvals) + ["R"] + ["B 1"]*approvals)
    if sum(replay(prefix+lines)[1][-8:]) != 4:
        raise RuntimeError("unbalanced suffix")
    return lines


def wire(lines):
    return "".join(line+"\n" for line in lines).encode("ascii")
