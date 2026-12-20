"""Loopback-only stateless viewer. No requests are persisted."""

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import subprocess

from ..engine import Engine, EMPTY, checkpoint

HERE = Path(__file__).resolve().parent
BINARY = HERE.parent / ".build/forgetproof-verified"
CASES = {
    "group": ("G2", ["L 1 100", "T 2 5", "A 3 10", "B 4 20", "X 5 40"]),
    "permission": ("F1", ["G 1", "L 2 1000000", "L 3 500000", "B 4 300000", "R 5"]),
    "headroom": ("F1", ["G 1", "L 2 1000000", "L 3 500000", "B 4 300000", "R 5"]),
    "consent": ("D1", ["L 1 100", "C 2 1", "D 3 1", "X 4 40", "C 5 0"]),
}


def begin(engine, case):
    version, history = CASES[case]
    state = engine.run(EMPTY[version], history).state
    alternative = {"group": "G2 5 100 0 5 10 20",
                   "permission": "F1 5 500000 300000 1",
                   "headroom": "F1 5 200000 0 0",
                   "consent": "D1 5 100 40 1 1"}[case]
    return {"state": state, "candidate": alternative, "omitted": history}


def evaluate(engine, message):
    if message["action"] == "start":
        return begin(engine, message["case"])
    state, candidate = message["state"], message["candidate"]
    version, cursor = checkpoint(state)
    if checkpoint(candidate) != (version, cursor):
        raise ValueError
    future = message["future"]
    if type(future) is not list or len(future) > 100 or any(type(x) is not str for x in future):
        raise ValueError
    lines = []
    for i, line in enumerate(future, cursor+1):
        parts = line.split()
        if not parts:
            raise ValueError
        lines.append(" ".join([parts[0], str(i), *parts[1:]]))
    answers = []
    # Only the two checkpoints and suffix cross these process boundaries.
    for header in (state, candidate):
        result = engine.run(header, lines)
        answers.append(dict(state=result.state, decisions=result.decisions))
    witness = engine.distinguish(state, candidate) if version == "F1" else None
    return dict(results=answers, events=lines, witness=witness)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, data, kind="application/json"):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        static = {"/": ("index.html","text/html"), "/style.css": ("style.css","text/css"),
                  "/demo.js": ("demo.js","text/javascript")}
        if self.path not in static:
            return self.send(404,{})
        file, mime = static[self.path]
        self.send(200, (HERE/file).read_bytes(), mime)

    def do_POST(self):
        origin = f"http://127.0.0.1:{self.server.server_port}"
        if (self.path != "/run" or self.headers.get("Origin") != origin or
                self.headers.get("Content-Type") != "application/json"):
            return self.send(403,{})
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size < 8192:
                raise ValueError
            message = json.loads(self.rfile.read(size))
            engine = Engine(self.server.binary)
            digest = hashlib.sha256(engine.binary.read_bytes()).hexdigest()
            if digest != self.server.expected:
                raise RuntimeError
            if message["action"] == "replay":
                version, history = CASES[message["case"]]
                result = engine.run(EMPTY[version], history + message["events"])
                return self.send(200, dict(state=result.state, decisions=result.decisions[1:]))
            data = evaluate(engine, message)
            self.send(200, dict(data, binary=digest))
        except (ValueError, TypeError, KeyError, IndexError, RecursionError):
            self.send(400, {"error": "Invalid event or checkpoint. Check the amounts and syntax."})
        except (OSError, RuntimeError, subprocess.SubprocessError):
            self.send(503, {"error": "Verified binary missing or changed. Restore it and retry."})


def create(port=0, binary=BINARY, expected=None):
    service = HTTPServer(("127.0.0.1", port), Handler)
    service.binary = binary
    if expected is None:
        verdict = HERE.parent / "bazel-bin/native/forgetproof.verdict"
        expected = hashlib.sha256(verdict.read_bytes()).hexdigest()
    service.expected = expected
    return service


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with create(args.port) as service:
        print(f"http://127.0.0.1:{service.server_port}", flush=True)
        try:
            service.serve_forever()
        except KeyboardInterrupt:
            pass
