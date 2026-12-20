"""WSL2 synthetic test. No persistent system accounts or privileged shell."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import tempfile
from threading import Thread
import unittest

from ..authority import Authority, Refused, server
from ..authority_client import call
from ..engine import Engine
from ..mcp_server import SCOPE

APP = Path(__file__).resolve().parents[1]
CLIENT = 65534


def event(head, op, n):
    return {"id": secrets.token_hex(16), "op": op, "amount": n,
            "cursor": head["cursor"], "token": head["token"]}


class Check(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir="/tmp", prefix="fp-socket-")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.sock = self.base / "service"
        self.engine = Engine(APP / ".build/forgetproof-verified")
        self.args = self.base / "protected", self.engine, SCOPE, CLIENT
        self.a = Authority(*self.args, provision=True)
        for tag, n in [("C", 1), ("D", 1), ("L", 1)]:
            self.a.edit(event(self.a.current(), tag, n))

    def test_race_and_replay(self):
        h = self.a.current()
        def submit(request):
            try:
                return Authority(*self.args).request(request)["decision"]
            except Refused:
                return "stale"
        left, right = event(h, "X", 1), event(h, "X", 1)
        with ThreadPoolExecutor(max_workers=2) as pool:
            answers = list(pool.map(submit, [left, right]))
        self.assertCountEqual(answers, ["ALLOW 4", "stale"])
        winner = [left, right][answers.index("ALLOW 4")]
        self.assertTrue(self.a.request(winner)["duplicate"])
        self.assertEqual(self.a.current()["cursor"], 4)
        with self.assertRaises(Refused):
            self.a.request(dict(winner, amount=2))
        self.assertEqual(self.a.request(event(self.a.current(), "X", 1))["decision"], "DENY 5")

    def test_interrupted_and_rotated(self):
        h = self.a.current()
        with self.a.transaction() as db:
            db.execute("CREATE TRIGGER stop BEFORE INSERT ON requests BEGIN SELECT RAISE(ABORT,'stop'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.a.request(event(h, "X", 1))
        self.assertEqual(h, self.a.current())
        with self.a.transaction() as db:
            db.execute("DROP TRIGGER stop")
        self.a.rotate()
        for stale in (h, dict(h, token="0"*64)):
            with self.assertRaises(Refused):
                self.a.request(event(stale, "X", 1))
        self.assertEqual(self.a.request(event(self.a.current(), "X", 1))["decision"], "ALLOW 4")

    def test_two_restores(self):
        files = [self.base / "local", self.base / "replica"]
        old = json.dumps(self.a.current())
        for path in files:
            path.write_text(old)
        self.a.edit(event(self.a.current(), "C", 0))
        for path in files:
            path.write_text(json.dumps(self.a.current()))
            path.write_text(old)
        fresh = Authority(*self.args)
        for path in files:
            with self.assertRaises(Refused):
                fresh.request(event(json.loads(path.read_text()), "X", 1))
        self.assertEqual(fresh.request(event(fresh.current(), "X", 1))["decision"], "DENY 5")

    def test_uid_boundary(self):
        # Pass only the client code on stdin. No repo, credentials or shell access.
        code = (APP / "authority_client.py").read_text() + """
import os,sys
path,db,owner = sys.argv[1:]
if os.getuid() != 65534: raise RuntimeError("wrong uid")
for mode in ("rb","r+b"):
    try: open(db,mode)
    except PermissionError: pass
    else: raise RuntimeError("direct access")
def rpc(msg): return call(path,int(owner),msg)
head=rpc({"op":"current"})
msg=dict(head,id="a"*32,amount=1,op="X")
for bad in (dict(msg,op="C"),dict(msg,scope="other"),dict(msg,token="0"*64)):
    try: rpc(bad)
    except PermissionError: pass
    else: raise RuntimeError("unauthorized")
if rpc(msg)["decision"]!="ALLOW 4": raise RuntimeError("decision")
if not rpc(msg)["duplicate"]: raise RuntimeError("duplicate")
print("isolated")
"""
        self.base.chmod(0o711)
        with server(self.sock, self.a) as svc:
            thread = Thread(target=svc.serve_forever, daemon=True)
            thread.start()
            try:
                with self.assertRaises((ConnectionError, OSError)):
                    call(self.sock, os.getuid(), {"op": "current"})
                result = subprocess.run([
                    "/mnt/c/Windows/System32/wsl.exe", "-d", "Ubuntu", "-u", "nobody",
                    "--cd", "/tmp", "--exec", "/usr/bin/python3", "-I", "-B", "-",
                    self.sock, self.a.path, str(os.getuid())],
                    input=code, text=True, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "isolated")
            finally:
                svc.shutdown()
                thread.join()
        with self.assertRaises(OSError):
            call(self.sock, os.getuid(), {"op": "current"})


if __name__ == "__main__":
    unittest.main()
