#!/usr/bin/env bash
# Install a dedicated Playwright runtime without changing system packages.
set -euo pipefail
umask 077
bash "$(dirname "$0")/../../../tools/check-host.sh"
base="$PWD/applications/forgetproof/.build"
browser="$base/browser"
[[ -x "$base/sdk-env/bin/python" && -f "$base/sdk-env/pip.whl" ]] || { echo 'Run desktop/sdk-env.sh first'; exit 2; }
if [[ ! -x "$browser/bin/python" ]]; then python3 -m venv --without-pip "$browser"; fi
PYTHONPATH="$base/sdk-env/pip.whl" "$browser/bin/python" -m pip install --disable-pip-version-check \
    --only-binary=:all: playwright==1.56.0 greenlet==3.5.6 pyee==13.0.1 typing-extensions==4.16.0
export PLAYWRIGHT_BROWSERS_PATH="$browser/binaries"
"$browser/bin/python" -m playwright install --only-shell chromium
cd "$browser"
mkdir -p runtime
for lib in libnspr4 libnss3 libasound2t64; do
    apt-get download "$lib"
    for deb in "$lib"_*.deb; do dpkg-deb -x "$deb" runtime; done
done
