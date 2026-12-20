"""Independent bounded D1 replay. Resolve edits from history at every request."""

from itertools import product
from pathlib import Path
import sys

from ..engine import Engine, EMPTY

ALPHABET = (("C", 0), ("C", 1), ("D", 0), ("D", 1), ("L", 0), ("L", 2), ("X", 1), ("X", 2))


def latest(prefix, kind):
    return next((n for op, n in reversed(prefix) if op == kind), 0)


def oracle(events):
    releases = []
    replies = []
    for i, (op, n) in enumerate(events):
        if op != "X":
            continue
        prior = events[:i]
        allowed = (latest(prior, "C") == latest(prior, "D") == 1
                   and sum(releases) + n <= latest(prior, "L"))
        if allowed:
            releases.append(n)
        replies.append(f"{'ALLOW' if allowed else 'DENY'} {i+1}")
    state = (len(events), latest(events, "L"), sum(releases),
             latest(events, "C"), latest(events, "D"))
    return "D1 " + " ".join(map(str, state)), tuple(replies)


def check(engine):
    # Prefixes and suffixes share the same set of possible cuts. Cache a
    # restored execution only when both its input bytes and suffix coincide.
    from functools import lru_cache
    run = lru_cache(maxsize=8192)(engine.run)
    histories = cuts = approvals = denials = 0
    for tail in product(ALPHABET, repeat=4):
        history = (("C", 1), ("D", 1), ("L", 2)) + tail
        events = tuple(f"{op} {i} {n}" for i, (op, n) in enumerate(history, 1))
        state, decisions = oracle(history)
        histories += 1
        approvals += sum(x.startswith("ALLOW") for x in decisions)
        denials += sum(x.startswith("DENY") for x in decisions)
        for cut in range(len(events) + 1):
            first = run(EMPTY["D1"], events[:cut])
            if (first.state, first.decisions) != oracle(history[:cut]):
                raise RuntimeError(("prefix", history, cut))
            second = run(first.state, events[cut:])
            if (second.state, first.decisions + second.decisions) != (state, decisions):
                raise RuntimeError(("restart", history, cut))
            cuts += 1
    print(f"{histories} histories, {cuts} cuts, {approvals} approvals, {denials} denials")


if __name__ == "__main__":
    check(Engine(Path(sys.argv[1])))
