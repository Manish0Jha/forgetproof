"""Synthetic G2 differential and transactional checks."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import random
import tempfile
import unittest

from ..authority import Authority, Refused
from ..engine import Engine, EMPTY, MAX, Result
from .authority_check import APP, SCOPE, event


def replay(records):
    # Recompute the latest edits and sum the invoice history per request.
    edits = {k: [0] for k in "LTAB"}
    invoices, answers = [], []
    for i, (op, value) in enumerate(records, 1):
        if op in edits:
            edits[op].append(value)
        else:
            account = {"X": "A", "Y": "B"}[op]
            credit = edits["L"][-1] - sum(invoices)
            if value <= credit and edits[account][-1] > edits["T"][-1]:
                invoices.append(value)
                answers.append(f"ALLOW {i}")
            else:
                answers.append(f"DENY {i}")
    fields = (len(records), edits["L"][-1], sum(invoices), *(edits[k][-1] for k in "TAB"))
    return Result("G2 " + " ".join(map(str, fields)), tuple(answers))


class Group(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(APP / ".build/forgetproof-verified")

    def test_differential(self):
        cases = [[("L", MAX), ("A", MAX), ("B", 2), ("X", MAX-1), ("Y", 1),
                  ("L", 0), ("X", 1), ("T", 2), ("Y", 1), ("T", MAX), ("X", 1)]]
        rng = random.Random(8471)
        for _ in range(8):
            records = [("A", 5), ("B", 7), ("L", 25)]
            tick = 0
            for _ in range(40):
                op = rng.choice("LTABXXXYYY")
                if op == "T":
                    tick += rng.randrange(4)
                records.append((op, tick if op == "T" else rng.randint(int(op in "XY"), 12)))
            cases.append(records)
        for mode in ("reference", "verified"):
            engine = Engine(APP / (".build/forgetproof-" + mode))
            for records in cases:
                lines = [f"{op} {i} {n}" for i, (op, n) in enumerate(records, 1)]
                truth = replay(records)
                for cut in range(len(lines)+1):
                    prefix = engine.run(EMPTY["G2"], lines[:cut])
                    self.assertEqual(prefix, replay(records[:cut]))
                    tail = engine.run(prefix.state, lines[cut:])
                    self.assertEqual(Result(tail.state, prefix.decisions + tail.decisions), truth)
            header = "G2 " + " ".join([str(MAX)]*6)
            self.assertEqual(engine.run(header, []).state, header)
            for text in [header+"\nX 0 1", "G2 0 0 0 0 1 0", "G2 1 00 0 0 0 0",
                         f"G2 1 0 0 0 0 {MAX+1}", "G2 1 9 0 4 5 6\nT 2 3",
                         "G2 1 1 0 1 2 2\nY 2 0", "G2 1 1 0 1 2 2\nY 3 1"]:
                with self.assertRaises(ValueError):
                    engine._invoke(text+"\n")
            for i in range(len(header)+1):
                with self.assertRaises(ValueError):
                    engine._invoke(header[:i])

    def test_authority(self):
        with tempfile.TemporaryDirectory() as folder:
            scope = replace(SCOPE, version="G2", subject="group")
            args = Path(folder) / "db", self.engine, scope, 65534
            a = Authority(*args, provision=True, second_uid=65533, frozen_f1="F1 7 100 99 1")
            def buy(uid, head):
                return a.request(event(head, "X", 1), uid)["decision"]
            self.assertEqual(buy(65534, a.current()), "DENY 8")
            for op in "TAB":
                a.edit(event(a.current(), op, 5 if op == "T" else 10))
            head = a.current()
            for uid in (None, 65532):
                with self.assertRaises(Refused):
                    buy(uid, head)
            with self.assertRaises(Refused):
                a.request(event(head, "Y", 1), 65534)
            with self.assertRaises(ValueError):
                a.edit(event(head, "T", 4))
            self.assertEqual(a.current(), head)
            def race(uid):
                request = event(head, "X", 1)
                try:
                    return a.request(request, uid)["decision"], uid, request
                except Refused:
                    return "stale", uid, request
            with ThreadPoolExecutor(2) as pool:
                results = list(pool.map(race, [65533, 65534]))
            self.assertCountEqual([r[0] for r in results], ["ALLOW 12", "stale"])
            _, uid, request = next(r for r in results if r[0] != "stale")
            a = Authority(*args, second_uid=65533)
            self.assertTrue(a.request(request, uid)["duplicate"])
            with self.assertRaises(Refused):
                a.request(request, 65533+65534-uid)
            with self.assertRaises(Refused):
                buy(uid, head)
            self.assertEqual(buy(uid, a.current()), "DENY 13")
            with self.assertRaises(Refused):
                Authority(*args, second_uid=65532)
            with self.assertRaises(Refused):
                Authority(args[0], self.engine, replace(scope, tenant="different"), 65534, second_uid=65533)
            a.edit(event(a.current(), "L", 200))
            head = a.current()
            with ThreadPoolExecutor(2) as pool:
                revoke = pool.submit(a.edit, event(head, "A", 0))
                charge = pool.submit(buy, 65534, head)
            if revoke.exception() is None:
                self.assertIsInstance(charge.exception(), Refused)
            else:
                self.assertIsInstance(revoke.exception(), Refused)
                self.assertEqual(charge.result(), "ALLOW 15")
                a.edit(event(a.current(), "A", 0))
            self.assertTrue(buy(65534, a.current()).startswith("DENY"))
            self.assertTrue(buy(65533, a.current()).startswith("ALLOW"))
            a.edit(event(a.current(), "T", 10))
            self.assertTrue(buy(65533, a.current()).startswith("DENY"))


if __name__ == "__main__":
    unittest.main()
