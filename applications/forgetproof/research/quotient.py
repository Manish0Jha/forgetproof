"""Executable check of the F1 observation classes. The cursor is public here."""
from itertools import product
from math import isqrt
import random

MAX = 2**64-1


def count(m, h):
    triangle = (m+1)*(m+2)//2
    return (1, m+1, triangle+m, 2*triangle-1)[min(h, 3)]


def rank(m, h, s):
    cap, paid, active = s
    room = max(0, cap-paid)
    if h == 0:
        return 0
    if h == 1:
        return room*active
    # Triangular rows indexed by remaining possible credit.
    row = m-paid
    code = row*(row+1)//2 + room
    if active or code == 0:
        return code
    triangle = (m+1)*(m+2)//2
    if h == 2:
        return triangle + room - 1 if room else 0
    return triangle + code - 1


def representative(m, h, code):
    if not 0 <= code < count(m, h):
        raise ValueError("unused code")
    if h < 2:
        return code, 0, 1
    triangle = (m+1)*(m+2)//2
    active = int(code < triangle)
    if not active:
        code -= triangle-1
        if h == 2:
            return code, 0, 0
    row = (isqrt(8*code+1)-1)//2
    room = code - row*(row+1)//2
    paid = m-row
    return paid+room, paid, active


def refine(m):
    # Derive behavioral partitions directly from every transition, without gap formulas.
    states = list(product(range(m+1), range(m+1), (0, 1)))
    part = dict.fromkeys(states, 0)
    for h in range(5):
        forward, reverse = {}, {}
        for s in states:
            code = rank(m, h, s)
            t = representative(m, h, code)
            if (part[t] != part[s] or forward.setdefault(code, part[s]) != part[s]
                    or reverse.setdefault(part[s], code) != code):
                raise AssertionError((m, h, s, t))
        if len(forward) != count(m, h):
            raise AssertionError((m, h, len(forward)))
        labels, nxt = {}, {}
        for c, p, b in states:
            edits = [part[c, p, flag] for flag in (0, 1)] + [part[x, p, b] for x in range(m+1)]
            decisions = [(True, part[c, p+x, b]) if b and p+x <= c else (False, part[c, p, b])
                         for x in range(1, m+1)]
            signature = tuple(edits+decisions)
            nxt[c, p, b] = labels.setdefault(signature, len(labels))
        part = nxt


def main():
    for m in range(33):
        refine(m)
    rng = random.Random(31415)
    for h in range(4):
        n = count(MAX, h)
        for code in [0, n-1] + [rng.randrange(n) for _ in range(10000)]:
            if rank(MAX, h, representative(MAX, h, code)) != code:
                raise AssertionError((h, code))
        print(h, n, (n-1).bit_length(), "bits")
    print("PASS refinement m=0..32, horizons 0..4, 40008 u64 rank checks")


if __name__ == "__main__":
    main()
