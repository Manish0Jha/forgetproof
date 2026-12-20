"""Version 1 events. Money uses integer cents and sequences start at one."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    sequence: int
    kind: str
    cents: int = 0

    def __post_init__(self):
        if type(self.sequence) is not int or self.sequence < 1:
            raise ValueError("expected a positive sequence")
        if type(self.cents) is not int or self.cents < 0:
            raise ValueError("expected nonnegative cents")
        if self.kind in ("grant", "revoke"):
            if self.cents:
                raise ValueError("permission changes take no amount")
        elif self.kind == "buy":
            if self.cents == 0:
                raise ValueError("purchase must be positive")
        elif self.kind != "limit":
            raise ValueError("unknown event")
