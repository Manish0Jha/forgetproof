"""Single-scope Linux authority. Run under a different uid from the client."""

from contextlib import contextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import socket
import socketserver
import sqlite3
import struct

from .engine import EMPTY, MAX, checkpoint


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def peer(sock):
    return struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]


class Refused(ValueError):
    pass


class Authority:
    """Only the trusted host invokes provision, edit or rotate. Never auto-reset."""

    def __init__(self, folder, engine, scope, application_uid, *, provision=False, second_uid=None, frozen_f1=None):
        self.path = Path(folder).resolve() / "authority.sqlite"
        self.scope = scope.binding()
        self.engine = engine
        self.uid = application_uid
        self.version = scope.version
        self.clients = (application_uid,)
        genesis = EMPTY[self.version]
        if self.version == "G2":
            self.clients += (second_uid,)
            self.scope = canonical([self.scope.hex(), self.clients])
            if frozen_f1 is not None:
                if not provision or checkpoint(frozen_f1)[0] != "F1":
                    raise Refused("expected frozen F1 head at provisioning")
                genesis = "G2 " + " ".join(frozen_f1.split()[1:4]) + " 0 0 0"
        elif self.version != "D1" or second_uid is not None or frozen_f1 is not None:
            raise Refused("invalid account configuration")
        if any(type(u) is not int or not 0 < u < 2**32-1 or u == os.getuid()
               for u in self.clients) or len(set(self.clients)) != len(self.clients):
            raise Refused("distinct unprivileged clients required")
        if provision:
            self.path.parent.mkdir(mode=0o700)
            self.path.touch(mode=0o600, exist_ok=False)
            with self.transaction() as db:
                db.execute("CREATE TABLE head(id INTEGER PRIMARY KEY CHECK(id=1), binding BLOB,"
                           " uid INTEGER, key BLOB, epoch INTEGER, state TEXT, predecessor TEXT)")
                db.execute("CREATE TABLE requests(id TEXT PRIMARY KEY, digest BLOB, answer TEXT)")
                db.execute("INSERT INTO head VALUES(1,?,?,?,1,?,?)",
                           (self.scope, self.uid, secrets.token_bytes(32), genesis, "genesis"))
        self.current()

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=5)
        try:
            with db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def head(self, db):
        row = db.execute("SELECT binding,uid,key,epoch,state,predecessor FROM head WHERE id=1").fetchone()
        if not row or row[:2] != (self.scope, self.uid):
            raise Refused("scope or client mismatch")
        binding, uid, key, epoch, state, predecessor = row
        version, seq = checkpoint(state)
        if version != self.version:
            raise Refused("wrong version")
        data = canonical(["fp/authority/1", binding.hex(), uid, epoch, state, predecessor])
        token = hmac.digest(key, data, "sha256").hex()
        return state, {"cursor": seq, "token": token}

    def current(self):
        with self.transaction() as db:
            return self.head(db)[1]

    def rotate(self):
        with self.transaction() as db:
            _, old = self.head(db)
            db.execute("UPDATE head SET key=?,epoch=epoch+1,predecessor=? WHERE id=1",
                       (secrets.token_bytes(32), old["token"]))
            return self.head(db)[1]

    def edit(self, request):
        return self._apply(request, True)

    def request(self, request, client_uid=None):
        if client_uid is None and self.version == "D1":
            client_uid = self.uid
        if client_uid not in self.clients:
            raise Refused("unknown client")
        if request == {"op": "current"}:
            return self.current()
        return self._apply(request, False, client_uid)

    def _apply(self, request, admin, client_uid=None):
        edits = ("A", "B", "L", "T") if self.version == "G2" else ("C", "D", "L")
        fields = {"op", "id", "cursor", "token", "amount"}
        if type(request) is not dict or set(request) != fields:
            raise Refused("bad fields")
        op, rid, cursor, token, n = (request[x] for x in ("op", "id", "cursor", "token", "amount"))
        if (type(rid) is not str or not re.fullmatch("[0-9a-f]{32}", rid)
                or type(token) is not str or not re.fullmatch("[0-9a-f]{64}", token)
                or type(cursor) is not int or not 0 <= cursor < MAX
                or type(n) is not int or not 0 <= n <= MAX
                or op not in (edits if admin else ("X",))):
            raise Refused("invalid request")
        if self.version == "G2" and not admin and client_uid == self.clients[1]:
            op = "Y"
        payload = [op, request] if self.version == "G2" else request
        digest = hashlib.sha256(self.scope + canonical(payload)).digest()
        with self.transaction() as db:
            state, head = self.head(db)
            previous = db.execute("SELECT digest,answer FROM requests WHERE id=?", (rid,)).fetchone()
            if previous:
                if not hmac.compare_digest(digest, previous[0]):
                    raise Refused("conflicting id")
                # Never return a historical approval as a fresh grant.
                return {"duplicate": True, "historical": previous[1], **head}
            if cursor != head["cursor"] or not hmac.compare_digest(token, head["token"]):
                raise Refused("stale head")
            result = self.engine.run(state, [f"{op} {cursor + 1} {n}"])
            answer = result.decisions[0] if result.decisions else "EDIT"
            db.execute("UPDATE head SET state=?,predecessor=? WHERE id=1", (result.state, token))
            db.execute("INSERT INTO requests VALUES(?,?,?)", (rid, digest, answer))
            return {"duplicate": False, "decision": answer, **self.head(db)[1]}


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(5)
        authority = self.server.authority
        uid = peer(self.connection)
        if uid not in authority.clients:
            return
        raw = self.rfile.readline(1025)
        try:
            if len(raw) > 1024 or not raw.endswith(b"\n"):
                raise Refused("framing")
            request = json.loads(raw)
            if canonical(request) + b"\n" != raw:
                raise Refused("noncanonical")
            answer = authority.request(request, uid)
        except (ValueError, TypeError, sqlite3.Error, OSError, RuntimeError, RecursionError):
            answer = {"error": "refused"}
        self.wfile.write(canonical(answer) + b"\n")


def server(path, authority):
    service = socketserver.UnixStreamServer(str(path), Handler)
    service.authority = authority
    # The containing directory is host-owned and not writable by the client.
    # SO_PEERCRED authenticates each connection before any input is read.
    os.chmod(path, 0o666)
    return service


def main():
    import argparse
    from .engine import Engine
    from .mcp_server import SCOPE

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["provision", "serve", "rotate", "withdraw", "cancel",
                                           "consent", "delegate", "quota"])
    parser.add_argument("root", type=Path)
    parser.add_argument("--uid", type=int, required=True)
    parser.add_argument("--amount", type=int)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.action == "provision":
        root.mkdir(mode=0o711)
        root.chmod(0o711)
    if root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o022:
        raise Refused("unsafe socket directory")
    engine = Engine(Path(__file__).resolve().parent / ".build/forgetproof-verified")
    authority = Authority(root / "private", engine, SCOPE, args.uid,
                          provision=args.action == "provision")
    if args.action == "serve":
        path = root / "authority.sock"
        with server(path, authority) as service:
            try:
                service.serve_forever()
            finally:
                path.unlink()
    elif args.action == "rotate":
        authority.rotate()
    elif args.action != "provision":
        op, n = {"withdraw": ("C", 0), "cancel": ("D", 0), "consent": ("C", 1),
                 "delegate": ("D", 1), "quota": ("L", args.amount)}[args.action]
        authority.edit(dict(authority.current(), op=op, amount=n, id=secrets.token_hex(16)))


if __name__ == "__main__":
    main()
