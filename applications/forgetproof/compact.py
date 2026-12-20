"""One account. Limit edits never reset spending or grant permission."""

import json
from dataclasses import asdict, dataclass, replace


@dataclass(frozen=True)
class Snapshot:
    policy_version: int = 1
    last_sequence: int = 0
    limit_cents: int = 0
    spent_cents: int = 0
    auto_enabled: bool = False

    def __post_init__(self):
        numbers = (self.policy_version, self.last_sequence, self.limit_cents, self.spent_cents)
        if any(type(n) is not int or n < 0 for n in numbers):
            raise ValueError("invalid snapshot counter")
        if self.policy_version != 1 or type(self.auto_enabled) is not bool:
            raise ValueError("invalid policy version or permission")

    def serialize(self):
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()

    @classmethod
    def load(cls, raw):
        def unique(pairs):
            if len(dict(pairs)) != len(pairs):
                raise ValueError("duplicate field")
            return dict(pairs)

        data = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(data, dict) or set(data) != set(asdict(cls())):
            raise ValueError("snapshot fields must match the schema")
        return cls(**data)


def step(state, event):
    if event.sequence != state.last_sequence + 1:
        raise ValueError("event out of order")
    state = replace(state, last_sequence=event.sequence)
    if event.kind == "limit":
        return None, replace(state, limit_cents=event.cents)
    if event.kind in ("grant", "revoke"):
        return None, replace(state, auto_enabled=event.kind == "grant")
    total = state.spent_cents + event.cents
    if state.auto_enabled and total <= state.limit_cents:
        return True, replace(state, spent_cents=total)
    return False, state


def compact(events):
    state = Snapshot()
    for event in events:
        _, state = step(state, event)
    return state
