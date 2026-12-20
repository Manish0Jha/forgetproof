#!/usr/bin/env bash
# Only the native builds need the upstream repository.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
cd "$root"
pin=3237c1496bb7566637d2bacf51c67d8c984d4e56
repo=https://github.com/anthropics/rattle.git
dest="$root/.rattle-upstream"
fail() { printf 'Toolchain: %s\n' "$1" >&2; exit 2; }
case ${1:-fetch} in fetch|--check) ;; *) fail 'Use tools/fetch-rattle.sh [--check]' ;; esac
if [[ ! -e "$dest" && ! -L "$dest" ]]; then
    [[ ${1:-fetch} != --check ]] || fail 'Run ./tools/fetch-rattle.sh first.'
    git init -q "$dest"
    git -C "$dest" remote add origin "$repo"
fi
[[ -d "$dest/.git" && ! -L "$dest" ]] || fail "Expected a regular Git checkout at $dest."
[[ $(git -C "$dest" remote get-url origin) == "$repo" ]] || fail 'Unexpected toolchain remote.'
if ! git -C "$dest" rev-parse --verify HEAD >/dev/null 2>&1; then
    [[ ${1:-fetch} != --check ]] || fail 'Missing upstream commit.'
    git -C "$dest" fetch --no-tags --depth=1 origin "$pin"
    git -C "$dest" checkout -q --detach "$pin"
fi
[[ $(git -C "$dest" rev-parse HEAD) == "$pin" ]] || fail 'Different upstream revision. Preserve the checkout for review.'
[[ -z $(git -C "$dest" status --porcelain -- rattle antt x86-model) ]] || fail 'Review changes to the local toolchain.'
for dir in rattle antt x86-model; do
    [[ -d "$dest/$dir" ]] || fail "Missing component $dir."
    if [[ ! -e "$dir" && ! -L "$dir" && ${1:-fetch} != --check ]]; then
        ln -s ".rattle-upstream/$dir" "$dir"
    fi
    [[ -L "$dir" && $(readlink "$dir") == ".rattle-upstream/$dir" ]] || fail "Expected a link at $dir. No existing path has been replaced."
done
echo "Rattle sources ready at $pin"
