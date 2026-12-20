"""Fixture-level regressions independent of the native build."""
from pathlib import Path
import unittest

from applications.forgetproof.research.session_oracle import decode

FIXTURES = Path(__file__).resolve().parents[1]/"fixtures"


class RestartTests(unittest.TestCase):
    def test_disclosure_cuts(self):
        lines = (FIXTURES/"disclosure.fp").read_bytes().splitlines(keepends=True)
        expected = b"ALLOW 4\nDENY 6\nDENY 8\nDENY 11\nALLOW 13\nDENY 14\nD1 14 200 200 1 1\n"
        for cut in range(1, len(lines)+1):
            with self.subTest(cut=cut):
                code, output = decode(b"".join(lines[:cut]))
                self.assertEqual(code, 0)
                *answers, state = output.splitlines(keepends=True)
                code, tail = decode(state + b"".join(lines[cut:]))
                self.assertEqual((code, b"".join(answers) + tail), (0, expected))

    def test_late_failure_invalidates_approval(self):
        for suffix in (b"B 4 1\n", b"B 6 1\n", b"B 5 0\n", b"R 5", b"R 05\n"):
            self.assertEqual(decode(b"F1 3 10 0 1\nB 4 1\n" + suffix), (2, b"ALLOW 4\n"))

    def test_exhausted_cursor(self):
        last = b"F1 18446744073709551615 1 0 1\n"
        self.assertEqual(decode(last), (0, last))
        self.assertEqual(decode(last+b"B 0 1\n"), (2, b""))
