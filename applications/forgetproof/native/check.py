"""Black-box tests. The Python replay oracle never runs inside the Rattle process."""

import json
from itertools import product
from pathlib import Path
from random import Random
from subprocess import run
import sys
import unittest

from ..compare import replay
from ..events import Event

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
TAGS = {"grant": "G", "revoke": "R", "limit": "L", "buy": "B"}
MAX = 2**64 - 1


def shortest(left, right):
    """Independent bounded search for two test accounts. All amounts below are cents."""

    def update(state, kind, n):
        cap, spent, enabled = state
        if kind == "B":
            ok = enabled and spent + n <= cap
            return (cap, spent + n if ok else spent, enabled), ok
        if kind == "L":
            return (n, spent, enabled), None
        return (cap, spent, kind == "G"), None

    events = [("G", 0), ("R", 0)]
    events += [("L", n) for n in range(4)] + [("B", n) for n in range(1, 4)]
    states = {(left, right)}
    for depth in range(1, 4):
        new = set()
        for x, y in states:
            for kind, n in events:
                a, d1 = update(x, kind, n)
                b, d2 = update(y, kind, n)
                if d1 != d2:
                    return depth
                new.add((a, b))
        states = new
    return None


def wire(events):
    return "".join(
        f"{TAGS[e.kind]} {e.sequence}"
        + (f" {e.cents}" if e.kind in ("limit", "buy") else "")
        + "\n"
        for e in events
    )


def reference(events):
    decisions, state = replay(events)
    answers = "".join(
        f"{'ALLOW' if ok else 'DENY'} {index}\n"
        for index, ok in enumerate(decisions, 1)
        if ok is not None
    )
    checkpoint = (
        f"F1 {state.last_sequence} {state.limit_cents} "
        f"{state.spent_cents} {int(state.auto_enabled)}\n"
    )
    return answers, checkpoint


class Native(unittest.TestCase):
    def invoke(self, data, status=0):
        proc = run(
            [self.executable],
            input=data.encode(),
            capture_output=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(proc.returncode, status, (data[:250], proc.stderr[:200]))
        if status:
            self.assertNotIn(b"F1 ", proc.stdout)
        return proc.stdout.decode("ascii")

    def compare(self, events, boundaries):
        answers, final = reference(events)
        self.assertEqual(self.invoke("NEW\n" + wire(events)), answers + final)
        for offset in boundaries:
            prefix, suffix = events[:offset], events[offset:]
            first = self.invoke("NEW\n" + wire(prefix))
            past, snapshot = reference(prefix)
            self.assertEqual(first, past + snapshot)
            restored = self.invoke(first.splitlines(keepends=True)[-1] + wire(suffix))
            self.assertEqual(past + restored, answers + final, (events[:6], offset))

    def test_fixture_and_forged_grant(self):
        events = [
            Event(**row) for row in json.loads((FIXTURES / "history.json").read_text())
        ]
        prefix = (FIXTURES / "revoked.fp").read_text()
        self.assertEqual(prefix, "NEW\n" + wire(events))
        self.assertEqual(self.invoke(prefix), "ALLOW 4\nF1 5 500000 300000 0\n")
        suffix = (FIXTURES / "continuation.fp").read_text()
        output = "DENY 6\nDENY 8\nALLOW 10\nDENY 11\nF1 11 600000 600000 1\n"
        self.assertEqual(self.invoke("F1 5 500000 300000 0\n" + suffix), output)
        self.assertEqual(self.invoke(prefix + suffix), "ALLOW 4\n" + output)
        tampered = "F1 5 500000 300000 1\nB 6 100\n"
        self.assertEqual(self.invoke(tampered), "ALLOW 6\nF1 6 500000 300100 1\n")

    def test_all_short_histories(self):
        alphabet = [("grant", 0), ("revoke", 0), ("limit", 2), ("buy", 1)]
        for rows in product(alphabet, repeat=4):
            self.compare([Event(i, *row) for i, row in enumerate(rows, 1)], range(5))

    def test_generated_witnesses(self):
        states = list(product(range(3), range(3), (0, 1)))
        for x, y in product(states, repeat=2):
            left = "F1 5 %d %d %d\n" % x
            right = "F1 5 %d %d %d\n" % y
            witness = self.invoke("W1\n" + left + right)
            expected = shortest(x, y)
            if expected is None:
                self.assertEqual(witness, "NONE\n", (x, y))
            else:
                self.assertEqual(len(witness.splitlines()), expected, (x, y))
                a = self.invoke(left + witness).splitlines()[0]
                b = self.invoke(right + witness).splitlines()[0]
                self.assertEqual(
                    {a, b}, {f"ALLOW {5 + expected}", f"DENY {5 + expected}"}
                )

    def test_witness_boundaries(self):
        for prefix in ("W1\nNEW\n", "W2\n", "W1\nF1 2 5 0 1\n"):
            self.invoke(prefix + "F1 1 5 0 1\n", 2)
        self.invoke("W1\nF1 1 0 0 0\nF1 1 0 0 1\nG 2\n", 2)
        for cursor in (MAX, MAX - 1):
            pair = f"W1\nF1 {cursor} 10 1 0\nF1 {cursor} 10 2 0\n"
            self.assertEqual(self.invoke(pair), "NONE\n")
        pair = f"W1\nF1 {MAX - 1} {MAX} 0 1\nF1 {MAX - 1} {MAX - 1} 0 1\n"
        self.assertEqual(self.invoke(pair), f"B {MAX} {MAX}\n")

    def test_lower_restore(self):
        rows = [
            ("grant", 0),
            ("limit", 10),
            ("buy", 8),
            ("limit", 3),
            ("buy", 1),
            ("revoke", 0),
            ("limit", 10),
            ("buy", 2),
            ("grant", 0),
            ("buy", 2),
        ]
        self.compare(
            [Event(i, *row) for i, row in enumerate(rows, 1)], range(len(rows) + 1)
        )

    def test_u64_boundaries(self):
        rows = [
            ("grant", 0),
            ("limit", MAX),
            ("buy", MAX - 1),
            ("buy", 2),
            ("buy", 1),
            ("buy", MAX),
            ("limit", 0),
            ("buy", 1),
        ]
        self.compare(
            [Event(i, *row) for i, row in enumerate(rows, 1)], range(len(rows) + 1)
        )
        self.assertEqual(
            self.invoke(f"F1 {MAX - 1} 0 0 1\nR {MAX}\n"), f"F1 {MAX} 0 0 0\n"
        )
        self.invoke(f"F1 {MAX} 0 0 1\nB 0 100\n", 2)

    def test_reject_corrupt_records(self):
        for malformed in [
            "",
            "NE",
            "NEW",
            "NEW\r\n",
            "F0 1 1 0 0\n",
            "F2 1 0 0 0\n",
            "F1 2 1 1\n",
            "F1 0 0 0 1\n",
            "F1 0 1 0 0\n",
            "F1 1 0 0 2\n",
            f"F1 1 0 {MAX + 1} 0\n",
            f"F1 {MAX + 1} 1 0 0\n",
        ]:
            self.invoke(malformed, 2)
        for bad in [
            "G 0\n",
            "G 2\n",
            "G 01\n",
            "G 1\nG 1\n",
            "R 1\nG 3\n",
            "B 1 -1\n",
            "B 1 0\n",
            "B 1 1",
            "B 1\n",
            "X 1\n",
            "L 1 1 \n",
            "L  1 10\n",
            "R 1 10\n",
            "G 1\nF1 1 1 0 1\n",
            "B 1 1\nG 1\n",
            "L 1 00\n",
            "L 1 1\x00\n",
            f"L 1 {MAX + 1}\n",
            "B 1 " + "9" * 1000 + "\n",
        ]:
            self.invoke("NEW\n" + bad, 2)

    def test_long_history(self):
        rng = Random(712)
        events = []
        for seq in range(1, 1001):
            kind = rng.choice(["grant", "revoke", "limit", "buy", "buy"])
            cents = 0
            if kind == "limit":
                cents = rng.choice([0, 100, 10_000, MAX])
            elif kind == "buy":
                cents = rng.choice([1, 100, MAX, rng.randint(1, 1500)])
            events.append(Event(seq, kind, cents))
        self.compare(events, [0, 1, 333, 738, 999, 1000])

    def test_snapshot_size(self):
        events = [
            Event(**row) for row in json.loads((FIXTURES / "history.json").read_text())
        ]
        events.extend(Event(i, "buy", 100) for i in range(6, 1001))
        history = "NEW\n" + wire(events)
        answers, snapshot = reference(events)
        self.assertEqual(self.invoke(history), answers + snapshot)
        self.assertEqual((len(history.encode()), len(snapshot.encode())), (9899, 24))

    def test_output_failure(self):
        with open("/dev/full", "wb") as sink:
            for request in (b"NEW\n", b"NEW\nB 1 100\n"):
                result = run([self.executable], input=request, stdout=sink, timeout=5)
                self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    Native.executable = str(Path(sys.argv.pop(1)).resolve(strict=True))
    unittest.main()
