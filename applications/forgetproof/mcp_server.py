"""Local synthetic disclosure simulator. The host controls paths and scope."""

import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from .engine import Engine, MAX, checkpoint
from .guard import AnchoredLedger, Scope

VERSION = "2025-11-25"
SCOPE = Scope("D1", "demo", "synthetic", "local-agent", "research", "simulator")
TOOL = {
    "name": "simulate_disclosure",
    "description": (
        "Request a synthetic disclosure. Consumes quota on approval and advances "
        "the cursor on every valid request. Never releases real records."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {"count": {"type": "integer", "minimum": 1, "maximum": MAX}},
        "required": ["count"],
        "additionalProperties": False,
    },
}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def invalid_constant(_):
    raise ValueError("nonfinite number")


def dispatch(message, ledger, phase):
    def error(code, text, ident=None):
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": text}}, phase

    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return error(-32600, "Invalid request")
    method = message.get("method")
    params = message.get("params", {})
    if type(method) is not str:
        return error(-32600, "Invalid request")
    if "id" not in message:
        if method == "notifications/initialized" and phase == "negotiated":
            phase = "ready"
        return None, phase
    ident = message["id"]
    if type(ident) not in (int, str):
        return error(-32600, "Invalid request")
    if type(params) is not dict:
        return error(-32602, "Invalid params", ident)
    if method == "initialize" and phase == "new":
        if (type(params.get("protocolVersion")) is not str
                or type(params.get("capabilities")) is not dict
                or type(params.get("clientInfo")) is not dict):
            return error(-32602, "Invalid params", ident)
        result = {
            "protocolVersion": VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "forgetproof-synthetic", "version": "0.2.0"},
        }
        phase = "negotiated"
    elif method == "ping":
        result = {}
    elif phase != "ready":
        return error(-32002, "Initialize first", ident)
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        args = params.get("arguments")
        if (params.get("name") != TOOL["name"] or type(args) is not dict
                or set(args) != {"count"} or type(args["count"]) is not int
                or not 1 <= args["count"] <= MAX):
            return error(-32602, "Invalid tool or arguments", ident)
        try:
            current = ledger.current(SCOPE)
            _, cursor = checkpoint(current.state)
            receipt = ledger.apply(SCOPE, current.token, [f"X {cursor + 1} {args['count']}"])
            text, failed = receipt.decisions[0], False
        except (ValueError, RuntimeError, sqlite3.Error, OSError, subprocess.SubprocessError):
            text, failed = "Result unavailable. Ask the host to reconcile before retrying.", True
        result = {"content": [{"type": "text", "text": text}], "isError": failed}
    else:
        return error(-32601, "Method not found", ident)
    return {"jsonrpc": "2.0", "id": ident, "result": result}, phase


def serve(ledger, source, sink):
    phase = "new"
    while line := source.readline(65537):
        if len(line) > 65536 or not line.endswith(b"\n"):
            return 2
        try:
            message = json.loads(line.decode("utf-8"), object_pairs_hook=unique,
                                 parse_constant=invalid_constant)
        except (ValueError, RecursionError):
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            response, phase = dispatch(message, ledger, phase)
        if response is not None:
            print(json.dumps(response, separators=(",", ":")), file=sink, flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["provision", "serve", "withdraw", "cancel", "consent", "delegate"])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    engine = Engine(args.binary)
    folder = args.directory
    provision = args.action == "provision"
    if provision:
        folder.mkdir(mode=0o700)
        (folder / "key").write_bytes(os.urandom(32))
    ledger = AnchoredLedger(folder / "local.db", (folder / "key").read_bytes(), engine,
                            anchor=folder / "protected.db", provision=provision)
    if provision:
        first = ledger.enroll(SCOPE)
        ledger.apply(SCOPE, first.token, ["L 1 100", "C 2 1", "D 3 1"])
    elif args.action == "serve":
        return serve(ledger, sys.stdin.buffer, sys.stdout)
    else:
        current = ledger.current(SCOPE)
        tag = "C" if args.action in ("withdraw", "consent") else "D"
        value = int(args.action in ("consent", "delegate"))
        ledger.apply(SCOPE, current.token, [f"{tag} {checkpoint(current.state)[1]+1} {value}"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
