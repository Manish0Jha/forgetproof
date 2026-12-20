"""Synthetic, in-process MCP dispatch and D1 authority restart exercise."""
from pathlib import Path
import secrets
import tempfile
from types import SimpleNamespace

from ..authority import Authority, Refused
from ..engine import Engine
from ..mcp_server import SCOPE, TOOL, dispatch

APP = Path(__file__).resolve().parents[1]


def event(head, op, amount):
    return dict(head, id=secrets.token_hex(16), op=op, amount=amount)


class Host:
    """Trusted test adapter. The agent supplies only a count to dispatch."""

    def __init__(self, authority):
        self.authority = authority

    def current(self, scope):
        if scope != SCOPE or self.authority is None:
            raise Refused("unavailable")
        with self.authority.transaction() as db:
            state, self.head = self.authority.head(db)
        return SimpleNamespace(state=state, token=self.head["token"])

    def apply(self, scope, token, events):
        op, cursor, count = events[0].split()
        if (scope != SCOPE or token != self.head["token"] or len(events) != 1
                or op != "X" or int(cursor) != self.head["cursor"] + 1):
            raise Refused("wrong request")
        self.pending = event(self.head, op, int(count))
        receipt = self.authority.request(self.pending)
        return SimpleNamespace(decisions=[receipt["decision"]])


def check(actual, expected):
    if actual != expected:
        raise RuntimeError(f"Expected {expected}, got {actual}")
    print("PASS", expected)


def main():
    binary = APP/".build/forgetproof-verified"
    if not binary.stat().st_size or binary.read_bytes() != (APP/"bazel-bin/native/forgetproof.verdict").read_bytes():
        raise RuntimeError("Check native verdict first")
    with tempfile.TemporaryDirectory() as tmp:
        args = Path(tmp)/"protected", Engine(binary), SCOPE, 65534
        service = Authority(*args, provision=True)
        for op, value in (("C", 1), ("D", 1), ("L", 100)):
            service.edit(event(service.current(), op, value))
        host = Host(service)

        def request(ident, **arguments):
            params = dict(name=TOOL["name"], arguments=arguments)
            msg = dict(jsonrpc="2.0", id=ident, method="tools/call", params=params)
            reply, _ = dispatch(msg, host, "ready")
            if "error" in reply:
                return reply["error"]["code"]
            result = reply["result"]
            return "unavailable" if result["isError"] else result["content"][0]["text"]

        check(request(1, count=1, scope="other"), -32602)
        check(request(2, count=40), "ALLOW 4")
        previous = host.pending
        stale = service.current()
        service.edit(event(stale, "C", 0))
        # Reopen the protected head. A stale client cannot restore permission.
        fresh = Authority(*args)
        host = Host(fresh)
        try:
            fresh.request(event(stale, "X", 1))
        except Refused as error:
            check(str(error), "stale head")
        else:
            raise RuntimeError("accepted stale head")
        retry = fresh.request(previous)
        check((retry["duplicate"], retry["historical"], "decision" in retry, retry["cursor"]),
              (True, "ALLOW 4", False, 5))
        check(request(3, count=1), "DENY 6")
        host = Host(None)
        check(request(4, count=1), "unavailable")
        check(fresh.current()["cursor"], 6)


if __name__ == "__main__":
    main()
