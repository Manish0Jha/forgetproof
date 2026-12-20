"""Replay from the beginning without using the incremental transition code."""

from collections import deque
from dataclasses import asdict

from .compact import Snapshot, step
from .events import Event


def replay(events):
    limit = 0
    enabled = False
    purchases = []
    decisions = []
    for sequence, event in enumerate(events, 1):
        if event.sequence != sequence:
            raise ValueError("broken sequence")
        decision = None
        if event.kind == "grant":
            enabled = True
        elif event.kind == "revoke":
            enabled = False
        elif event.kind == "limit":
            limit = event.cents
        else:
            decision = enabled and event.cents <= limit - sum(purchases)
            if decision:
                purchases.append(event.cents)
        decisions.append(decision)
    return decisions, Snapshot(1, len(decisions), limit, sum(purchases), enabled)


def distinguish(history, snapshot, alphabet, depth):
    """Return a shortest decision mismatch, even if state already differs."""
    if type(depth) is not int or depth < 0 or snapshot.last_sequence != len(history):
        raise ValueError("invalid depth or snapshot position")
    choices = sorted(set(alphabet))
    if not choices:
        raise ValueError("empty event alphabet")
    queue = deque([((), snapshot)])
    diverged = replay(history)[1] != snapshot
    checked = 0
    while queue:
        path, state = queue.popleft()
        if len(path) == depth:
            continue
        for kind, cents in choices:
            event = Event(state.last_sequence + 1, kind, cents)
            future = path + (event,)
            observed, successor = step(state, event)
            decisions, expected = replay((*history, *future))
            checked += 1
            diverged |= successor != expected
            if observed != decisions[-1]:
                return dict(
                    continuation=[asdict(e) for e in future],
                    replay=decisions[-1],
                    compacted=observed,
                    checked=checked,
                )
            queue.append((future, successor))
    return dict(continuation=None, checked=checked, depth=depth, state_diverged=diverged)
