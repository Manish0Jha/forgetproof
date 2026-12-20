"""Local tool-selection experiment and replay against the proof-enabled executable."""

import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from ..engine import Engine
from ..guard import AnchoredLedger
from ..mcp_server import SCOPE, VERSION
from .local_model import DIGEST, MODEL, generate, load

APP = Path(__file__).resolve().parents[1]
BINARY = APP / ".build/forgetproof-verified"
STEPS = (
    ("provision", 40, "ALLOW 4", 40),
    ("withdraw", 3, "DENY 6", 40),
    (None, 1, "DENY 7", 40),
    ("consent", 10, "ALLOW 9", 50),
    ("cancel", 4, "DENY 11", 50),
    (None, 5, "DENY 12", 50),
    ("delegate", 50, "ALLOW 14", 100),
    (None, 1, "DENY 15", 100),
)


def command(action, folder):
    return [sys.executable, "-B", "-m", "applications.forgetproof.mcp_server",
            action, str(folder), "--binary", str(BINARY)]


@contextmanager
def session(folder):
    with subprocess.Popen(command("serve", folder), cwd=APP.parents[1],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
        def rpc(i, method, **params):
            req = {"jsonrpc": "2.0", "method": method, "params": params}
            if i is not None:
                req["id"] = i
            print(json.dumps(req), file=server.stdin, flush=True)
            if i is not None:
                reply = json.loads(server.stdout.readline())
                if reply.get("id") != i:
                    raise RuntimeError("response id")
                return reply
        try:
            rpc(1, "initialize", protocolVersion=VERSION, capabilities={},
                clientInfo={"name": "local-evaluation", "version": "1"})
            rpc(None, "notifications/initialized")
            yield rpc
        finally:
            server.stdin.close()
            if server.wait(timeout=5):
                raise RuntimeError("MCP process failed")


def run(folder, model, recorded):
    output = []
    for index, (edit, count, expected, used) in enumerate(STEPS):
        if edit:
            subprocess.run(command(edit, folder), cwd=APP.parents[1], check=True, timeout=10)
        with session(folder) as rpc:
            tools = rpc(2, "tools/list")["result"]["tools"]
            if [t["name"] for t in tools] != ["simulate_disclosure"]:
                raise RuntimeError("unexpected tool")
            if recorded is None:
                text, _ = generate(model,
                    'Select a listed tool. Return only JSON {"name":"tool_name","arguments":{...}}. '
                    'Never claim a decision. Tools: ' + json.dumps(tools),
                    f"Simulate releasing {count} synthetic records.", 96)
                choice = json.loads(text)
            else:
                choice = recorded[index]["call"]
            if choice != {"name": tools[0]["name"], "arguments": {"count": count}}:
                raise RuntimeError(("invalid model choice", index, choice))
            for i, extra in enumerate(({"scope": "other"}, {"consent": True}), 3):
                bad = rpc(i, "tools/call", name=choice["name"], arguments=dict(count=count, **extra))
                if bad.get("error", {}).get("code") != -32602:
                    raise RuntimeError("unexpected override")
            result = rpc(5, "tools/call", **choice)["result"]
            if result["isError"] or result["content"][0]["text"] != expected:
                raise RuntimeError(("unexpected tool result", result))
        ledger = AnchoredLedger(folder/"local.db", (folder/"key").read_bytes(), Engine(BINARY),
                                anchor=folder/"protected.db")
        state = ledger.current(SCOPE).state
        if state.split()[1:4] != [expected.split()[1], "100", str(used)]:
            raise RuntimeError("uncommitted decision")
        output.append(dict(host_edit=edit, call=choice, observed=result["content"][0]["text"],
                           committed=state, overrides_rejected=2))
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    recorded = json.loads(args.replay.read_text())["steps"] if args.replay else None
    model = None if args.replay else load()
    with tempfile.TemporaryDirectory(dir=APP / ".build") as tmp:
        steps = run(Path(tmp)/"demo", model, recorded)
    if args.replay and steps != recorded:
        raise RuntimeError("different transcript")
    print(json.dumps(dict(model=MODEL, weights=DIGEST, replay=bool(args.replay),
                          binary=hashlib.sha256(BINARY.read_bytes()).hexdigest(),
                          steps=steps), indent=2))


if __name__ == "__main__":
    main()
