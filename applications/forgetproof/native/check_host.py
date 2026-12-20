"""Exercise the exact binary under test across restarts and SQLite transactions."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import os
import subprocess
from pathlib import Path
import resource
import signal
import sqlite3
import sys
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch

from ..engine import EMPTY, MAX, Engine, checkpoint
from ..guard import AnchoredLedger, Ledger, Rejected, Scope


class Host(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "state.db"
        self.key = os.urandom(32)
        self.scope = Scope("D1", "tenant", "person", "delegate", "purpose", "reader")
        self.ledger = Ledger(self.path, self.key, self.engine)
        self.initial = self.ledger.enroll(self.scope)

    def test_every_disclosure_restart(self):
        fixture = Path(__file__).resolve().parents[1] / "fixtures/disclosure.fp"
        start, *events = fixture.read_text().splitlines()
        for cut in range(len(events) + 1):
            with self.subTest(cut=cut):
                before = self.engine.run(start, events[:cut])
                after = self.engine.run(before.state, events[cut:])
                self.assertEqual(
                    before.decisions + after.decisions,
                    ("ALLOW 4", "DENY 6", "DENY 8", "DENY 11", "ALLOW 13", "DENY 14"),
                )
                self.assertEqual(after.state, "D1 14 200 200 1 1")

    def test_boundaries(self):
        result = self.engine.run(
            f"D1 1 {MAX} 0 1 1", [f"X 2 {MAX}", "X 3 1", "L 4 1", "X 5 1"]
        )
        self.assertEqual(result.state, f"D1 5 1 {MAX} 1 1")
        self.assertEqual(result.decisions, ("ALLOW 2", "DENY 3", "DENY 5"))
        for event in (
            "X 1 0",
            "X 1 01",
            "D 1 2",
            "C 1 2",
            "B 1 1",
            f"L 1 {MAX + 1}",
            "X 2 1",
        ):
            with self.subTest(event=event), self.assertRaises(ValueError):
                self.engine.run(EMPTY["D1"], [event])

    def test_revocation_survives_process_restart_and_stale_receipt(self):
        active = self.ledger.apply(
            self.scope, self.initial.token, ["C 1 1", "D 2 1", "L 3 5"]
        )
        revoked = self.ledger.apply(self.scope, active.token, ["C 4 0"])
        fresh = Ledger(self.path, self.key, self.engine)
        with self.assertRaises(Rejected):
            fresh.apply(self.scope, active.token, ["X 4 1"])
        with self.assertRaises(Rejected):
            fresh.enroll(self.scope)
        self.assertEqual(fresh.apply(self.scope, revoked.token, []), revoked)
        self.assertEqual(
            fresh.apply(self.scope, revoked.token, ["X 5 1"]).decisions, ("DENY 5",)
        )

    def test_authenticated_scope(self):
        token = self.initial.token
        for name in (
            "tenant",
            "subject",
            "delegate",
            "purpose",
            "recipient",
            "version",
        ):
            other = replace(
                self.scope, **{name: "F1" if name == "version" else "other"}
            )
            self.ledger.enroll(other)
            with self.subTest(field=name), self.assertRaises(Rejected):
                self.ledger.apply(other, token, [])
        for bad in (token[:5], token[:-1] + b"1", bytes([token[0] ^ 1]) + token[1:]):
            with self.assertRaises(Rejected):
                self.ledger.apply(self.scope, bad, [])
        with self.assertRaises(Rejected):
            Ledger(self.path, os.urandom(32), self.engine).current(self.scope)
        self.assertEqual(self.ledger.current(self.scope), self.initial)

    def test_corrupt_storage(self):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        with db:
            db.execute("UPDATE heads SET token=?", (self.initial.token[:-1] + b"1",))
        with self.assertRaises(Rejected):
            self.ledger.current(self.scope)

    def test_failed_batch_is_atomic(self):
        for last in ("X 4 1", "X 6 1", "D 5 2"):
            with self.assertRaises(ValueError):
                self.ledger.apply(
                    self.scope,
                    self.initial.token,
                    ["C 1 1", "D 2 1", "L 3 5", "X 4 1", last],
                )
        with patch.object(self.engine, "_invoke", return_value=["D1 1 2 0 1 1"]):
            with self.assertRaises(RuntimeError):
                self.ledger.apply(self.scope, self.initial.token, ["D 1 1", "X 2 1"])
        self.assertEqual(self.ledger.current(self.scope), self.initial)

    def test_same_cursor_cannot_authorize_twice(self):
        scope = replace(self.scope, version="F1")
        initial = self.ledger.enroll(scope)
        active = self.ledger.apply(scope, initial.token, ["G 1", "L 2 1"])
        barrier = Barrier(2)

        def buy():
            writer = Ledger(self.path, self.key, self.engine)
            barrier.wait(timeout=10)
            try:
                return writer.apply(scope, active.token, ["B 3 1"]).decisions[0]
            except Rejected:
                return "rejected"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: buy(), range(2)))
        self.assertCountEqual(results, ["ALLOW 3", "rejected"])
        self.assertEqual(self.ledger.current(scope).state, "F1 3 1 1 1")

    def anchored(self, provision=False):
        return AnchoredLedger(
            self.path.with_name("replica.db"), self.key, self.engine,
            anchor=self.path.with_name("anchor.db"), provision=provision,
        )

    def test_restore_replica_after_revocation(self):
        host = self.anchored(True)
        initial = host.enroll(self.scope)
        active = host.apply(self.scope, initial.token, ["C 1 1", "D 2 1", "L 3 5"])
        old = host.database.read_bytes()
        revoked = host.apply(self.scope, active.token, ["D 4 0"])
        host.database.write_bytes(old)
        fresh = self.anchored()
        with self.assertRaises(Rejected):
            fresh.current(self.scope)
        with self.assertRaises(Rejected):
            fresh.apply(self.scope, active.token, ["X 4 1"])
        with self.assertRaises(Rejected):
            fresh.enroll(self.scope)
        self.assertEqual(fresh.recover(self.scope), revoked)
        self.assertEqual(fresh.apply(self.scope, revoked.token, ["X 5 1"]).decisions, ("DENY 5",))

    def test_interrupted_mirror_and_lost_anchor(self):
        host = self.anchored(True)
        original = host.enroll(self.scope)
        with patch.object(host, "_mirror", side_effect=sqlite3.OperationalError):
            with self.assertRaises(sqlite3.OperationalError):
                host.apply(self.scope, original.token, ["C 1 1"])
        self.assertEqual(self.anchored().current(self.scope), original)
        host.anchor.rename(host.anchor.with_suffix(".offline"))
        with self.assertRaises(Rejected):
            self.anchored()
        with self.assertRaises(Rejected):
            self.anchored(True)
        self.assertFalse(host.anchor.exists())

    def test_wal_refused(self):
        host = self.anchored(True)
        db = sqlite3.connect(host.database)
        try:
            self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
        finally:
            db.close()
        with self.assertRaises(Rejected):
            self.anchored()

    def test_mcp_stdio_restart_and_revocation(self):
        folder = self.path.with_name("demo")
        def run(action, payload=b""):
            return subprocess.run(
                [sys.executable, "-B", "-m", "applications.forgetproof.mcp_server",
                 action, folder, "--binary", self.engine.binary],
                input=payload, capture_output=True, check=True, timeout=10,
            ).stdout

        def request(method, ident, **params):
            msg = dict(jsonrpc="2.0", method=method, params=params)
            if ident is not None:
                msg["id"] = ident
            return (json.dumps(msg) + "\n").encode()

        def call(i, **args):
            return request("tools/call", i, name="simulate_disclosure", arguments=args)

        hello = request("initialize", 1, protocolVersion="2025-11-25",
                        capabilities={}, clientInfo=dict(name="test", version="1"))
        ready = request("notifications/initialized", None)
        run("provision")
        payload = b"".join([
            hello, call(2, count=1), ready, request("tools/list", 3),
            call(None, count=1), call(4, count=True), call(5, count=1, consent=True),
            call(6, count=40).replace(b'"count": 40', b'"count": 1, "count": 40'),
            call(7, count=40), call(8, count=61),
        ])
        replies = [json.loads(line) for line in run("serve", payload).splitlines()]
        self.assertEqual(len(replies), 8)
        self.assertIn("error", replies[1])
        self.assertEqual(len(replies[2]["result"]["tools"]), 1)
        self.assertEqual([r["error"]["code"] for r in replies[3:6]], [-32602, -32602, -32700])
        self.assertEqual([r["result"]["content"][0]["text"] for r in replies[-2:]],
                         ["ALLOW 4", "DENY 5"])
        run("withdraw")
        last = run("serve", hello + ready + call(2, count=1)).splitlines()[-1]
        self.assertEqual(json.loads(last)["result"]["content"][0]["text"], "DENY 7")

    def test_all_single_byte_substitutions(self):
        wire = b"F1 5 40 9 0\n"
        for index, original in enumerate(wire):
            for byte in range(256):
                if byte == original:
                    continue
                raw = wire[:index] + bytes([byte]) + wire[index + 1:]
                try:
                    checkpoint(raw[:-1].decode("ascii"))
                    valid = raw.endswith(b"\n")
                except ValueError:
                    valid = False
                child = subprocess.run([self.engine.binary], input=raw, capture_output=True, timeout=4)
                self.assertEqual(child.returncode, 0 if valid else 2, raw)
                self.assertEqual(child.stdout, raw if valid else b"", raw)

    def test_each_partial_output(self):
        data = b"F1 3 40 0 1\nB 4 40\n"
        expected = b"ALLOW 4\nF1 4 40 40 1\n"
        for cut in range(len(expected)):
            # Set the limit only in the child. Ignore SIGXFSZ so the syscall
            # reports a write failure and the native adapter must handle it.
            def limit():
                signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
                resource.setrlimit(resource.RLIMIT_FSIZE, (cut, cut))

            with tempfile.TemporaryFile() as sink:
                child = subprocess.run([self.engine.binary], input=data, stdout=sink,
                                       preexec_fn=limit, timeout=4)
                self.assertEqual(child.returncode, 1, cut)
                sink.seek(0)
                self.assertEqual(sink.read(), expected[:cut])

    def test_probe_horizon(self):
        for distance, right in (
            (1, "3 0 1"),  # same headroom but enabled
            (2, "2 0 0"),  # grant exposes unequal headroom
            (3, "3 0 0"),  # grant and limit edit expose unequal spend
        ):
            for remaining in range(4):
                i = MAX - remaining
                with self.subTest(distance=distance, remaining=remaining):
                    result = self.engine.distinguish(
                        f"F1 {i} 4 1 0", f"F1 {i} {right}"
                    )
                    if remaining < distance:
                        self.assertEqual(result["status"], "no_witness")
                    else:
                        self.assertEqual(result["status"], "witness")
                        self.assertEqual(len(result["events"]), distance)

    def test_truncated_checkpoint_and_exhausted_cursor(self):
        for state in (f"F1 {MAX} {MAX} {MAX} 1", f"D1 {MAX} {MAX} {MAX} 1 1"):
            self.assertEqual(self.engine.run(state, []).state, state)
            for cut in range(len(state)):
                with self.subTest(cut=cut), self.assertRaises(ValueError):
                    self.engine._invoke(state[:cut] + "\n")
            for event in ("L 0 1", "L 1 1", f"L {MAX} 1", f"L {MAX + 1} 1"):
                with self.assertRaises(ValueError):
                    self.engine.run(state, [event])

    def test_native_witness(self):
        left = "F1 5 500000 300000 0"
        self.assertEqual(self.engine.distinguish(left, left)["status"], "no_witness")
        result = self.engine.distinguish(left, "F1 5 200000 0 0")
        self.assertEqual(
            (result["original"], result["candidate"]), ("DENY 8", "ALLOW 8")
        )


if __name__ == "__main__":
    Host.engine = Engine(sys.argv.pop(1))
    unittest.main()
