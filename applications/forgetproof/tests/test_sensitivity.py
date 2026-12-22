import unittest

from applications.forgetproof.research import challenge, sensitivity


class SensitivityTests(unittest.TestCase):
    def test_fixed_suffix_has_eight_positive_purchases(self):
        first = sensitivity.suffix(40000)
        self.assertEqual(first, sensitivity.suffix(40000))
        self.assertEqual(sum(e.startswith("B ") for e in first), 8)
        for event in sensitivity.scaled(first, sensitivity.MAX // 200):
            if len(event) > 1:
                self.assertLessEqual(int(event[2:]), sensitivity.MAX)
                if event.startswith("B"):
                    self.assertGreater(int(event[2:]), 0)

    def test_equal_room_after_revocation(self):
        pair = [(500000, 300000, 0), (300000, 100000, 0)]
        for future, expected in [(["G", "B 100"], [True, True]),
                                 (["L 200000", "B 100"], [False, False]),
                                 (["G", "L 200000", "B 100"], [False, True])]:
            self.assertEqual([challenge.replay(future, s)[1][0] for s in pair], expected)
        self.assertEqual(sensitivity.boundaries(None), 8)
