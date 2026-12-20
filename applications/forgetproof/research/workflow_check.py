"""Compare the proof-enabled binary with an independent role/action table."""
import hashlib
from itertools import product
from pathlib import Path
import subprocess

APP = Path(__file__).resolve().parents[1]
PROGRAM = APP/"bazel-bin/workflow/workflow"
EDGES = {
    (0, 0, 1): 1, (0, 0, 2): 2, (2, 1, 3): 3,
    (1, 2, 3): 4, (3, 2, 3): 4, (4, 3, 4): 5,
    **{(s, 0, 5): 6 for s in range(5)},
}


def expected(raw):
    if not raw or raw[0] > 6:
        return 2, b""
    state = raw[0]
    reply = bytearray()
    for byte in raw[1:]:
        actor, action = divmod(byte, 16)
        key = state, actor, action
        state = EDGES.get(key, state)
        reply.append(state | (16 if key in EDGES else 0))
    return 0, bytes(reply)


def invoke(raw):
    p = subprocess.run([PROGRAM], input=raw, capture_output=True, timeout=4)
    if p.stderr or (p.returncode, p.stdout) != expected(raw):
        raise AssertionError((raw, p.returncode, p.stdout))
    return p.stdout


def main():
    if PROGRAM.read_bytes() != PROGRAM.with_suffix(".verdict").read_bytes():
        raise RuntimeError("wrong workflow binary")
    if not PROGRAM.with_suffix(".theorem").stat().st_size:
        raise RuntimeError("missing theorem")
    invoke(b"")
    for i in range(7, 256):
        invoke(bytes([i]))
    for state, event in product(range(7), range(256)):
        invoke(bytes([state, event]))
    paths = [[1,35,52], [2,19,35,52]]
    histories = set()
    for path in paths:
        for cut in range(len(path)+1):
            for op in [1,2,3,5,19,20,35,36,52,255]:
                histories.add(bytes(path[:cut]+[op]+path[cut:]+[5,52]))
    cuts = 0
    for path in sorted(histories):
        full = invoke(b"\0"+path)
        for cut in range(len(path)+1):
            first = invoke(b"\0"+path[:cut])
            checkpoint = first[-1] & 15 if first else 0
            second = invoke(bytes([checkpoint])+path[cut:])
            if full != first+second:
                raise AssertionError((path, cut))
            cuts += 1
    print("PASS", 7*256, "transitions, 250 invalid starts,", len(histories), "paths,", cuts, "cuts")
    for path in (PROGRAM, PROGRAM.with_suffix(".theorem")):
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
