"""Bounded, fail-closed interface to the native simulator. No real tool calls."""

from dataclasses import dataclass
from pathlib import Path
import re
import subprocess

DEFAULT = Path(__file__).resolve().parent / ".build/forgetproof-reference"
MAX = (1 << 64) - 1
EMPTY = {"F1": "F1 0 0 0 0", "D1": "D1 0 0 0 0 0", "G2": "G2 0 0 0 0 0 0"}


def checkpoint(text):
    """Strict outer framing, including the version, before starting a child process."""
    if not isinstance(text, str) or len(text) > 128:
        raise ValueError("invalid checkpoint")
    fields = text.split(" ")
    version = fields[0]
    if version not in EMPTY or len(fields) != len(EMPTY[version].split()):
        raise ValueError("invalid schema")
    if not all(re.fullmatch(r"0|[1-9][0-9]{0,19}", x) for x in fields[1:]):
        raise ValueError("noncanonical integer")
    seq, limit, spent, *flags = map(int, fields[1:])
    if (
        max(seq, limit, spent) > MAX
        or max(flags) > (MAX if version == "G2" else 1)
        or (seq == 0 and text != EMPTY[version])
    ):
        raise ValueError("checkpoint out of range")
    return version, seq


@dataclass(frozen=True)
class Result:
    state: str
    decisions: tuple[str, ...]


class Engine:
    def __init__(self, executable=DEFAULT):
        self.binary = Path(executable).resolve(strict=True)

    def _invoke(self, text):
        # No ambient secrets are passed into the experimental program.
        result = subprocess.run(
            [self.binary],
            input=text.encode("ascii"),
            capture_output=True,
            timeout=4,
            env={"LC_ALL": "C"},
            check=False,
        )
        if result.returncode == 2:
            raise ValueError("invalid event or checkpoint")
        if result.returncode or result.stderr or not result.stdout.endswith(b"\n"):
            raise RuntimeError("no valid native result")
        return result.stdout[:-1].decode("ascii").split("\n")

    def run(self, state, events):
        version, seq = checkpoint(state)
        if type(events) not in (tuple, list) or len(events) > 4096:
            raise ValueError("expected up to 4096 events")
        lines = [state]
        requests = []
        for event in events:
            if (
                type(event) is not str
                or len(event) > 48
                or not re.fullmatch(r"[A-Z] [0-9]{1,20}( [0-9]{1,20})?", event)
            ):
                raise ValueError("invalid event record")
            lines.append(event)
            if event[0] in (("X", "Y") if version == "G2" else ("X", "B")):
                requests.append(event.split(" ")[1])
        output = self._invoke("\n".join(lines) + "\n")
        final = output.pop()
        if (
            checkpoint(final) != (version, seq + len(events))
            or (not events and final != state)
            or len(output) != len(requests)
        ):
            raise RuntimeError("unexpected native response")
        for answer, n in zip(output, requests, strict=True):
            if answer not in ("ALLOW " + n, "DENY " + n):
                raise RuntimeError("unexpected native decision")
        return Result(final, tuple(output))

    def distinguish(self, left, right):
        if checkpoint(left)[0] != "F1" or checkpoint(left) != checkpoint(right):
            raise ValueError("expected two F1 checkpoints at the same cursor")
        events = self._invoke(f"W1\n{left}\n{right}\n")
        if events == ["NONE"]:
            return {"events": [], "status": "no_witness"}
        if not 1 <= len(events) <= 3:
            raise RuntimeError("invalid witness size")
        a, b = self.run(left, events), self.run(right, events)
        if len(a.decisions) != 1 or len(b.decisions) != 1 or a.decisions == b.decisions:
            raise RuntimeError("witness failed replay")
        return {
            "events": events,
            "status": "witness",
            "original": a.decisions[0],
            "candidate": b.decisions[0],
        }
