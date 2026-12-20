"""Independent F1/D1 header and W1 witness differential checks."""

import itertools
from pathlib import Path
import random
import re
import subprocess
import sys

MAX = 2**64 - 1
SEED = 24019


def header(raw):
    match = re.fullmatch(rb"(F1|D1)((?: (?:0|[1-9][0-9]{0,19})){4,5})\n", raw)
    if match is None:
        return None
    values = tuple(map(int, match[2].split()))
    if (len(values) != (4 if match[1] == b"F1" else 5) or max(values) > MAX
            or max(values[3:]) > 1 or (values[0] == 0 and any(values))):
        return None
    return values


def response(binary, raw):
    child = subprocess.run([binary], input=raw, capture_output=True, timeout=5)
    if child.stderr:
        raise RuntimeError(child.stderr[:100])
    return child.returncode, child.stdout


def mutations(raw, rng):
    for i in range(len(raw)):
        yield raw[:i]
        for byte in (0, 10, 13, 32, 48, 49, 255, rng.randrange(256)):
            yield raw[:i] + bytes([byte]) + raw[i+1:]
            yield raw[:i] + bytes([byte]) + raw[i:]
    yield raw + b"\n"
    yield raw + b"junk"


def decision(state, events):
    _, cap, paid, active = state
    for record in events:
        op, _, *n = record.split()
        if op == b"G":
            active = 1
        elif op == b"L":
            cap = int(n[0])
        elif op == b"B":
            return bool(active and paid + int(n[0]) <= cap)
        else:
            raise ValueError(record)
    raise ValueError(events)


def check(binary):
    rng = random.Random(SEED)
    counts = {"headers": 0, "witnesses": 0, "none": 0, "invalid_w1": 0}
    for raw in (b"F1 5 40 9 0\n", b"D1 5 40 9 1 0\n",
                f"D1 {MAX} {MAX} {MAX} 0 1\n".encode(), b"D1 0 0 0 0 0\n"):
        for altered in sorted(set(mutations(raw, rng)), key=lambda x: (len(x), x)):
            expected = (2, b"") if header(altered) is None else (0, altered)
            if response(binary, altered) != expected:
                raise AssertionError((SEED, altered, expected))
            counts["headers"] += 1
    for remaining, a, b in itertools.product(range(4), (0, 1), (0, 1)):
        for _ in range(10):
            i = MAX - remaining
            pair = [f"F1 {i} {rng.randrange(10)} {rng.randrange(10)} {flag}\n".encode()
                    for flag in (a, b)]
            left, right = map(header, pair)
            raw = b"W1\n" + b"".join(pair)
            code, out = response(binary, raw)
            if code or not out.endswith(b"\n"):
                raise AssertionError((raw, code, out))
            def observable(s):
                _, cap, paid, enabled = s
                room = max(0, cap - paid)
                return (room * enabled, room, paid if enabled else MAX, paid)
            needed = next((k for k, x, y in zip((1, 2, 2, 3), observable(left),
                           observable(right), strict=True) if x != y), 4)
            if needed > remaining:
                if out != b"NONE\n":
                    raise AssertionError((raw, out))
                counts["none"] += 1
            else:
                events = out.splitlines()
                if len(events) != needed or decision(left, events) == decision(right, events):
                    raise AssertionError((raw, out))
                for start, state in zip(pair, (left, right), strict=True):
                    rc, reply = response(binary, start + out)
                    verdict = b"ALLOW" if decision(state, events) else b"DENY"
                    if rc or reply.splitlines()[0] != verdict + b" " + str(i+needed).encode():
                        raise AssertionError((raw, out, reply))
                counts["witnesses"] += 1
            for invalid in (raw[:-1], raw+b"\0", raw.replace(b"W1", b"W2", 1)):
                if response(binary, invalid) != (2, b""):
                    raise AssertionError(invalid)
                counts["invalid_w1"] += 1
    print(Path(binary).name, SEED, counts)


if __name__ == "__main__":
    for executable in sys.argv[1:]:
        check(executable)
