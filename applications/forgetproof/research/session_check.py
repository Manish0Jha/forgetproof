"""Compare entire batches and invalid output prefixes against a second decoder."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import random
import subprocess

from .session_oracle import MAX, decode, record

APP = Path(__file__).resolve().parents[1]
SEED = 40813
EXPECTED = "5394433bf1a47ac70be33aaadb006fe6abbbc07f6aa3e1cbf2ba311b4c9082a7"
EXAMPLES = {
    b"NEW\nG 1\nL 2 1\nB 3 1\n": (0, b"ALLOW 3\nF1 3 1 1 1\n"),
    b"F1 1 2 1 1\nB 2 1\nR 3\nB 4 1\nG 05\n": (2, b"ALLOW 2\nDENY 4\n"),
    b"D1 1 8 5 1 1\nX 2 3\nD 3 0\nX 4 1\n": (0, b"ALLOW 2\nDENY 4\nD1 4 8 8 1 0\n"),
    b"G2 1 2 1 4 5 6\nT 2 5\nX 3 1\nY 4 1\nT 5 4\n": (2, b"DENY 3\nALLOW 4\n"),
    b"W1\nF1 2 4 3 0\nF1 2 2 1 0\n": (0, b"G 3\nL 4 2\nB 5 1\n"),
    b"W1\nF1 1 0 0 0\nF1 1 0 0 1\n": (0, b"L 2 1\nB 3 1\n"),
    b"W1\nF1 1 0 0 0\nF1 1 0 0 0\n": (0, b"NONE\n"),
}


def streams():
    yield from EXAMPLES
    # Exhaust every pair of small F1 fields at each distinct witness horizon.
    states = list(product(range(3), range(3), range(2)))
    for remaining, a, b in product(range(4), states, states):
        i = MAX - remaining
        yield b"W1\n" + record(b"F1", i, *a) + record(b"F1", i, *b)
    for remaining in range(4):
        i = MAX - remaining
        extreme = [(MAX, 0, 1), (MAX, MAX-1, 1), (MAX, MAX, 1),
                   (0, MAX, 0), (1, MAX-1, 0), (0, 0, 0)]
        for a, b in product(extreme, repeat=2):
            pair = b"W1\n" + record(b"F1", i, *a) + record(b"F1", i, *b)
            yield pair
            yield pair+b"x"
            yield b"W1\n" + record(b"F1", i, *a) + record(b"F1", i-1, *b)
    rng = random.Random(SEED)
    edges = [0, 1, 2, 9, 10, MAX-1, MAX]
    for version, tags, fields in [(b"F1", b"GRLBBB", 1), (b"D1", b"CDLXXX", 2),
                                  (b"G2", b"TABLXYY", 3)]:
        for _ in range(64):
            i = rng.choice([1, 9, MAX-6])
            gates = [rng.choice(edges if version == b"G2" else [0, 1]) for _ in range(fields)]
            start = record(version, i, rng.choice(edges), rng.choice(edges), *gates)
            raw = start
            tick = gates[0]
            for offset in range(1, 7):
                tag = bytes([rng.choice(tags)])
                n = rng.choice(edges)
                if tag == b"T":
                    tick = n = max(tick, n)
                if tag in (b"C", b"D"):
                    n %= 2
                if tag in (b"X", b"Y") or (version == b"F1" and tag == b"B"):
                    n = max(1, n)
                args = [] if tag in (b"G", b"R") else [n]
                raw += record(tag, i+offset, *args)
            yield raw
            yield raw + record(b"L", i+7, MAX+1)
            yield raw + record(b"L", i+6, 0)
            yield raw + record(b"L", i+8, 0)
            yield raw + record(b"L", i+7, 0)
            pos = rng.randrange(len(raw))
            yield raw[:pos] + bytes([rng.randrange(256)]) + raw[pos+1:]
    for raw in EXAMPLES:
        for i in range(len(raw)):
            yield raw[:i]
            yield raw[:i] + raw[i+1:]
            for c in (0, 10, 13, 32, 48, 255):
                yield raw[:i] + bytes([c]) + raw[i:]


def main():
    for raw, expected in EXAMPLES.items():
        if decode(raw) != expected:
            raise AssertionError(("oracle self-check", raw, expected, decode(raw)))
    cases = sorted(set(streams()), key=lambda x: (len(x), x))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", action="store_true", help="check the extracted kit's pinned executable")
    args = parser.parse_args()
    if args.kit:
        binary = APP/"forgetproof-verified"
        expected = (APP/"BINARY.sha256").read_text().split()[0]
        if sha256(binary.read_bytes()).hexdigest() != expected:
            raise RuntimeError("executable differs from the kit manifest")
        check(binary, "kit", cases)
        return
    verdict = APP/"bazel-bin/native/forgetproof.verdict"
    for mode in ("reference", "verified"):
        binary = APP/".build"/("forgetproof-"+mode)
        if mode == "verified" and binary.read_bytes() != verdict.read_bytes():
            raise RuntimeError("executable differs from verdict")
        check(binary, mode, cases)


def check(binary, mode, cases):
    counts = Counter()
    digest = sha256()
    for raw in cases:
        code, answer = decode(raw)
        proc = subprocess.run([binary], input=raw, capture_output=True, timeout=5)
        if (proc.returncode, proc.stdout, proc.stderr) != (code, answer, b""):
            raise AssertionError((mode, SEED, raw, (code, answer),
                                  (proc.returncode, proc.stdout, proc.stderr)))
        if code:
            counts["invalid_with_prefix" if answer else "invalid_empty"] += 1
        elif raw.startswith(b"W1\n"):
            counts["none" if answer == b"NONE\n" else "witness"] += 1
        else:
            counts[raw.partition(b"\n")[0].partition(b" ")[0].decode()] += 1
        for part in (raw, bytes([code]), answer):
            digest.update(len(part).to_bytes(4, "big"))
            digest.update(part)
    if digest.hexdigest() != EXPECTED:
        raise AssertionError(("review changes to corpus or semantics", digest.hexdigest()))
    print(mode, SEED, len(cases), dict(sorted(counts.items())), digest.hexdigest(), flush=True)


if __name__ == "__main__":
    main()
