"""Trusted host adapter. SQLite is the authoritative, non-rollbackable head.

Only the host may enroll scopes or submit authorized edits. Keep the database
and key outside model access. Raw simulator output never authenticates itself.
"""

from contextlib import contextmanager
from dataclasses import dataclass
import hmac
import json
from pathlib import Path
import sqlite3

from .engine import EMPTY, Engine, Result, checkpoint


@dataclass(frozen=True)
class Scope:
    version: str
    tenant: str
    subject: str
    delegate: str
    purpose: str
    recipient: str

    def binding(self):
        parts = [
            self.version,
            self.tenant,
            self.subject,
            self.delegate,
            self.purpose,
            self.recipient,
        ]
        if self.version not in EMPTY or any(
            type(x) is not str or not x.strip() or len(x) > 128 for x in parts
        ):
            raise ValueError("invalid scope")
        return json.dumps(parts, ensure_ascii=True, separators=(",", ":")).encode(
            "ascii"
        )


@dataclass(frozen=True)
class Receipt:
    state: str
    token: bytes
    decisions: tuple[str, ...]


class Rejected(ValueError):
    """The caller must reacquire authoritative state. Never retry with NEW."""


class Ledger:
    """Create one instance per trusted application. All writers use the same database."""

    def __init__(self, database, key, engine: Engine):
        if type(key) is not bytes or len(key) != 32:
            raise ValueError("supply a 32-byte random secret")
        self._key = key
        self.engine = engine
        self.database = Path(database).resolve()
        with self._transaction() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS main.heads (scope BLOB PRIMARY KEY NOT NULL, token BLOB NOT NULL)"
            )

    @contextmanager
    def _transaction(self):
        db = sqlite3.connect(self.database, timeout=10)
        try:
            with db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def _seal(self, binding, state):
        raw = state.encode("ascii")
        data = b"ForgetProof/checkpoint/v1\0" + binding + b"\0" + raw
        return hmac.digest(self._key, data, "sha256") + raw

    def _verify(self, scope, token):
        if type(token) is not bytes or not 32 < len(token) <= (160 if scope.version == "G2" else 112):
            raise Rejected("invalid envelope")
        try:
            state = token[32:].decode("ascii")
            candidate = self._seal(scope.binding(), state)
            if (
                not hmac.compare_digest(candidate, token)
                or checkpoint(state)[0] != scope.version
            ):
                raise Rejected("invalid envelope")
        except (UnicodeError, ValueError) as error:
            raise Rejected("invalid envelope") from error
        return state

    def _mirror(self, db, binding, token):
        """Single-file ledgers have no replica."""

    def enroll(self, scope):
        """Explicit trusted initialization. Duplicate enrollments cannot reset a head."""
        binding = scope.binding()
        state = EMPTY[scope.version]
        token = self._seal(binding, state)
        with self._transaction() as db:
            try:
                db.execute("INSERT INTO main.heads VALUES (?,?)", (binding, token))
                self._mirror(db, binding, token)
            except sqlite3.IntegrityError as error:
                raise Rejected("existing scope") from error
        return Receipt(state, token, ())

    def _head(self, db, scope):
        row = db.execute(
            "SELECT token FROM main.heads WHERE scope=?", (scope.binding(),)
        ).fetchone()
        if row is None:
            raise Rejected("unknown scope")
        return Receipt(self._verify(scope, row[0]), row[0], ())

    def current(self, scope):
        with self._transaction() as db:
            return self._head(db, scope)

    def apply(self, scope, token, events):
        """Compare and commit a single batch. An empty batch checks freshness only."""
        self._verify(scope, token)
        with self._transaction() as db:
            head = self._head(db, scope)
            if not hmac.compare_digest(head.token, token):
                raise Rejected("stale checkpoint")
            result: Result = self.engine.run(head.state, events)
            updated = self._seal(scope.binding(), result.state)
            db.execute(
                "UPDATE main.heads SET token=? WHERE scope=?", (updated, scope.binding())
            )
            self._mirror(db, scope.binding(), updated)
        # Nothing is released to the caller before commit.
        return Receipt(result.state, updated, result.decisions)


class AnchoredLedger(Ledger):
    """Two files on a trusted local filesystem, with separate restore policies.

    The host provisions a fresh pair explicitly. Normal startup never creates
    either file. Protect the anchor and both databases' journals from rollback.
    Only use trusted SQLite files, including when simulating snapshot restore.
    """

    def __init__(self, database, key, engine, *, anchor, provision=False):
        self.anchor = Path(anchor).resolve()
        local = Path(database).resolve()
        if local == self.anchor:
            raise ValueError("separate anchor required")
        if provision:
            # Exclusive creation prevents accidental reinitialization. A failed
            # provisioning attempt may leave empty files for manual inspection.
            if local.exists() or self.anchor.exists():
                raise Rejected("provision only a fresh pair")
            for path in (self.anchor, local):
                path.touch(mode=0o600, exist_ok=False)
        if not local.is_file() or not self.anchor.is_file() or local.samefile(self.anchor):
            raise Rejected("missing or aliased storage")
        self._provision = provision
        super().__init__(local, key, engine)
        self._provision = False

    @contextmanager
    def _transaction(self):
        # The protected main file owns the super-journal. Require rollback
        # journals for SQLite's atomic multi-file commit protocol.
        db = sqlite3.connect(self.anchor.as_uri() + "?mode=rw", uri=True, timeout=10)
        try:
            db.execute("ATTACH DATABASE ? AS replica", (self.database.as_uri() + "?mode=rw",))
            for schema in ("main", "replica"):
                if db.execute(f"PRAGMA {schema}.journal_mode").fetchone() != ("delete",):
                    raise Rejected("rollback journal required")
                db.execute(f"PRAGMA {schema}.synchronous=FULL")
            with db:
                db.execute("BEGIN IMMEDIATE")
                if self._provision:
                    db.execute("CREATE TABLE replica.copies (scope BLOB PRIMARY KEY NOT NULL, token BLOB NOT NULL)")
                else:
                    for table in ("main.heads", "replica.copies"):
                        db.execute(f"SELECT scope,token FROM {table} LIMIT 0")
                yield db
        finally:
            db.close()

    def _head(self, db, scope):
        receipt = super()._head(db, scope)
        row = db.execute(
            "SELECT token FROM replica.copies WHERE scope=?", (scope.binding(),)
        ).fetchone()
        if not row or type(row[0]) is not bytes or not hmac.compare_digest(row[0], receipt.token):
            raise Rejected("replica diverged from protected head")
        return receipt

    def recover(self, scope):
        """Trusted operation. Repair only from the authenticated protected head."""
        with self._transaction() as db:
            receipt = super()._head(db, scope)
            self._mirror(db, scope.binding(), receipt.token)
        return receipt

    def _mirror(self, db, binding, token):
        db.execute("INSERT OR REPLACE INTO replica.copies VALUES (?,?)", (binding, token))
