"""Unprivileged client. No SQLite, administrative operations or signing keys."""

import json
import socket
import struct


def call(path, expected_uid, message):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(8)
        sock.connect(str(path))
        _, uid, _ = struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if uid != expected_uid:
            raise PermissionError("wrong service")
        sock.sendall(json.dumps(message, sort_keys=True, separators=(",", ":")).encode() + b"\n")
        with sock.makefile("rb") as stream:
            line = stream.readline(1025)
        if len(line) > 1024 or not line.endswith(b"\n"):
            raise ConnectionError("incomplete response")
        reply = json.loads(line)
        if "error" in reply:
            raise PermissionError("refused")
        return reply
