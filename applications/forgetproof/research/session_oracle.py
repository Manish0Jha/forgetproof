"""Independent, line-oriented oracle for finite synthetic streams on healthy pipes.

Use only for evaluation. No simulator, host parser or proof definitions are imported.
"""
import sys

MAX = 2**64 - 1
WIDTH = {b"F1": 4, b"D1": 5, b"G2": 6}


class Invalid(ValueError):
    pass


def integer(token):
    if not 1 <= len(token) <= 20 or not token.isdigit():
        raise Invalid
    value = int(token)
    if value > MAX or str(value).encode() != token:
        raise Invalid
    return value


def record(*values):
    return b" ".join(v if isinstance(v, bytes) else str(v).encode() for v in values) + b"\n"


def header(line):
    mode, *tokens = line.split(b" ")
    if len(tokens) != WIDTH.get(mode):
        raise Invalid
    state = list(map(integer, tokens))
    if not state[0] and any(state):
        raise Invalid
    if mode != b"G2" and max(state[3:]) > 1:
        raise Invalid
    return mode, state


def probe(left, right):
    cursor = left[0]
    if right[0] != cursor:
        raise Invalid
    # Search the protocol's ordered experiment shapes. The only possible
    # positive breakpoints are the first cent past a balance or a spend.
    states = (left, right)
    amounts = {1}
    limits = set()
    for _, cap, spent, _ in states:
        amounts.add(max(0, cap - spent) + 1)
        limits.add(spent + 1)
    for grant, replace in [(False, False), (True, False), (False, True), (True, True)]:
        if cursor + grant + replace + 1 > MAX:
            continue
        for limit in sorted(limits) if replace else [None]:
            if replace and limit > MAX:
                continue
            for amount in [1] if replace else sorted(amounts):
                if amount > MAX:
                    continue
                outcomes = {
                    bool(grant or enabled) and spent + amount <= (limit if replace else cap)
                    for _, cap, spent, enabled in states
                }
                if len(outcomes) == 2:
                    prefix = record(b"G", cursor + 1) if grant else b""
                    if replace:
                        prefix += record(b"L", cursor + grant + 1, limit)
                    return prefix + record(b"B", cursor + grant + replace + 1, amount)
    return b"NONE\n"


def event(mode, state, line):
    tag, *tokens = line.split(b" ")
    short = mode == b"F1" and tag in (b"G", b"R")
    if len(tokens) != (1 if short else 2):
        raise Invalid
    seq = integer(tokens[0])
    if seq != state[0] + 1:
        raise Invalid
    state[0] = seq
    if short:
        state[3] = int(tag == b"G")
        return b""
    value = integer(tokens[1])
    if tag == b"L":
        state[1] = value
        return b""
    if mode == b"D1" and tag in (b"C", b"D") and value <= 1:
        state[3 if tag == b"C" else 4] = value
        return b""
    if mode == b"G2" and tag in (b"T", b"A", b"B"):
        if tag == b"T" and value < state[3]:
            raise Invalid
        state[{b"T": 3, b"A": 4, b"B": 5}[tag]] = value
        return b""
    if not value:
        raise Invalid
    if mode == b"F1" and tag == b"B":
        enabled = state[3]
    elif mode == b"D1" and tag == b"X":
        enabled = all(state[3:])
    elif mode == b"G2" and tag in (b"X", b"Y"):
        enabled = state[3] < state[4 if tag == b"X" else 5]
    else:
        raise Invalid
    if enabled and state[2] + value <= state[1]:
        state[2] += value
        return record(b"ALLOW", seq)
    return record(b"DENY", seq)


def decode(raw):
    output = bytearray()
    lines = raw.split(b"\n")
    trailing = lines.pop()
    try:
        if not lines:
            raise Invalid
        if lines[0] == b"W1":
            if len(lines) != 3 or trailing:
                raise Invalid
            left, right = map(header, lines[1:])
            if left[0] != b"F1" or right[0] != b"F1":
                raise Invalid
            return 0, probe(left[1], right[1])
        mode, state = header(b"F1 0 0 0 0" if lines[0] == b"NEW" else lines[0])
        for line in lines[1:]:
            output.extend(event(mode, state, line))
        if trailing:
            raise Invalid
        output.extend(record(mode, *state))
        return 0, bytes(output)
    except Invalid:
        # A nonzero exit invalidates even a correctly formatted decision.
        return 2, bytes(output)


if __name__ == "__main__":
    code, reply = decode(sys.stdin.buffer.read())
    sys.stdout.buffer.write(reply)
    sys.exit(code)
