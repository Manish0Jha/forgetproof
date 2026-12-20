"""Boundary cases and counterexamples to extensions of the actual theorem."""
from .validation import APP, Engine, EMPTY, MAX, classify, numbered, integer, unpack
from .quotient import rank
from .workflow_check import invoke


def check(condition, name):
    if not condition:
        raise AssertionError(name)


def main():
    for mode in ("verified", "reference"):
        engine = Engine(APP/(".build/forgetproof-"+mode))
        def run(events):
            return engine.run(EMPTY["F1"], numbered(events, 0)).state

        check(run(["G", "R"]) == run(["R", "R"]), "ever granted is lost")
        for h, events, first, second in [
            (1, ["B 1"], (MAX, MAX-1, 1), (MAX, MAX, 1)),
            (2, ["G", "B 1"], (MAX, MAX-1, 0), (MAX, MAX, 0)),
            (3, ["G", f"L {MAX}", "B 1"], (0, MAX-1, 0), (0, MAX, 0)),
        ]:
            i = MAX-h
            check(rank(MAX, h-1, first) == rank(MAX, h-1, second), "short horizon")
            check(rank(MAX, h, first) != rank(MAX, h, second), "long horizon")
            for state, answer in [(first, "ALLOW "), (second, "DENY ")]:
                wire = "F1 "+" ".join(map(str, (i, *state)))
                out = engine.run(wire, numbered(events, i))
                check(out.decisions[0].startswith(answer), (mode, h, answer))
    for a, b in [((0, 4, 1), (3, 4, 1)), ((0, MAX, 0), (MAX, MAX, 1))]:
        check(rank(MAX, MAX-5, a) == rank(MAX, MAX-5, b), "redundant field")
    for n in [0, 127, 128, 16383, 16384, MAX]:
        check(unpack(integer(n)+b"x") == (n, b"x"), "integer boundary")
    for raw, label in [("", "missing"), ("Sorry", "refusal"), ("01,1,1", "malformed"),
                       ("0,0,2", "malformed"), (f"{MAX+1},0,0", "malformed"),
                       (f" {MAX},0,1\n", "valid")]:
        check(classify(raw) == label, label)
    check(invoke(bytes([0, 52])) == bytes([0]), "new item denies execution")
    check(invoke(bytes([4, 52])) == bytes([21]), "forged ready checkpoint works")
    print("PASS horizon boundaries, policy change, field collisions, formats and trust boundary")


if __name__ == "__main__":
    main()
