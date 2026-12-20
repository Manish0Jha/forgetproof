#!/usr/bin/env bash
# Compare with the historical executable before running a trusted local copy.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
app="$root/applications/forgetproof"
binary=${1:-"$app/.build/forgetproof-verified"}
[[ -f "$binary" && -x "$binary" ]] || { echo 'Pass the path of the trusted executable or see BUILD.md.' >&2; exit 2; }
expected=83ce66ef7d7d68840407d7537874434e5a442600683f87b858865c54f242a1ce
actual=$(sha256sum < "$binary")
if [[ ${actual%% *} != "$expected" ]]; then
    echo 'Digest differs from the original v0.2.0 study. Stopping before execution.' >&2
    echo 'For a new local build follow BUILD.md to check its own Rattle verdict.' >&2
    exit 1
fi
exec "$app/demo.sh" "$binary"
