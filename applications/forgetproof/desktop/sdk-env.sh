#!/usr/bin/env bash
set -euo pipefail
umask 077
bash "$(dirname "$0")/../../../tools/check-host.sh"
app=applications/forgetproof
envdir="$app/.build/sdk-env"
mkdir -p "$app/.build"
if [[ ! -x $envdir/bin/python ]]; then python3 -m venv --without-pip "$envdir"; fi
python3 - "$envdir" <<'PY'
import hashlib, json, sys, urllib.request
from pathlib import Path
dest = Path(sys.argv[1]) / "pip.whl"
expected = "9655943313a94722b7774661c21049070f6bbb0a1516bf02f7c8d5d9201514cd"
if not dest.exists():
    meta = json.load(urllib.request.urlopen("https://pypi.org/pypi/pip/25.3/json", timeout=30))
    url = next(row["url"] for row in meta["urls"] if row["filename"].endswith(".whl"))
    dest.write_bytes(urllib.request.urlopen(url, timeout=60).read())
if hashlib.sha256(dest.read_bytes()).hexdigest() != expected:
    raise RuntimeError("pip checksum mismatch")
PY
PYTHONPATH="$PWD/$envdir/pip.whl" "$envdir/bin/python" -m pip install --disable-pip-version-check \
    --only-binary=:all: -r "$(dirname "$0")/sdk-requirements.txt"
