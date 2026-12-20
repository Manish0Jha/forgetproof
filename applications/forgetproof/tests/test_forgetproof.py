import unittest
from dataclasses import replace
from itertools import product

from applications.forgetproof.__main__ import demo
from applications.forgetproof.compact import Snapshot, compact, step
from applications.forgetproof.compare import distinguish, replay
from applications.forgetproof.events import Event


def make(*entries):
    return [Event(i, *e) for i, e in enumerate(entries, 1)]


class PolicyTests(unittest.TestCase):
    def test_revoked(self):
        result, controls, _ = demo()
        self.assertEqual(result["remaining_cents"], 200000)
        self.assertFalse(result["allowed"])
        self.assertFalse(result["search"]["state_diverged"])
        self.assertEqual(result["search"]["checked"], 155)
        self.assertEqual(len(controls["lost_revocation"]["continuation"]), 1)
        self.assertTrue(controls["lost_revocation"]["compacted"])

    def test_lower_restore_and_regrant(self):
        events = make(
            ("grant",),
            ("limit", 10),
            ("buy", 8),
            ("limit", 3),
            ("buy", 1),
            ("revoke",),
            ("limit", 10),
            ("buy", 2),
            ("grant",),
            ("buy", 2),
        )
        decisions, state = replay(events)
        self.assertFalse(decisions[4])
        self.assertEqual(decisions[7:], [False, None, True])
        self.assertEqual(state.spent_cents, 10)
        self.assertEqual(compact(events), state)

    def test_shortest_missing_spend(self):
        history = make(("grant",), ("limit", 5), ("buy", 3))
        bad = replace(compact(history), spent_cents=0, limit_cents=2)
        alphabet = [("limit", 3), ("buy", 1)]
        short = distinguish(history, bad, alphabet, 1)
        self.assertIsNone(short["continuation"])
        self.assertTrue(short["state_diverged"])
        found = distinguish(history, bad, alphabet, 3)
        self.assertEqual([e["kind"] for e in found["continuation"]], ["limit", "buy"])
        self.assertFalse(found["replay"])
        self.assertTrue(found["compacted"])

    def test_every_boundary(self):
        for entries in product([("grant",), ("revoke",), ("limit", 2), ("buy", 1)], repeat=4):
            history = make(*entries)
            decisions, expected = replay(history)
            for i in range(5):
                state = Snapshot.load(compact(history[:i]).serialize())
                for j in range(i, 4):
                    answer, state = step(state, history[j])
                    self.assertEqual(answer, decisions[j])
                self.assertEqual(state, expected)

    def test_bad_inputs(self):
        for sequence in (1, 3):
            with self.assertRaises(ValueError):
                compact([Event(1, "grant"), Event(sequence, "grant")])
        with self.assertRaises(ValueError):
            Event(1, "buy", -1)
        for raw in [
            b"{}",
            Snapshot().serialize().replace(b'"policy_version":1', b'"policy_version":2'),
        ]:
            with self.assertRaises(ValueError):
                Snapshot.load(raw)
