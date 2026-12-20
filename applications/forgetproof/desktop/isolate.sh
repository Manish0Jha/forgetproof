#!/usr/bin/env bash
# Run from the source root. Only tracked Git objects cross into the clone.
set -euo pipefail
umask 077
bash "$(dirname "$0")/../../../tools/check-host.sh"
root=$(git rev-parse --show-toplevel)
app=applications/forgetproof
work="$root/$app/.build/isolated"
rev=$(git rev-parse --verify "${1:?supply pinned revision}^{commit}")
phase=${2:-fresh}
mkdir -p "$work"
exec 8>"$work/lock"
flock -n 8 || exit 2
if [[ $phase == fresh ]]; then
    [[ ! -e $work/clone && ! -e $work/home ]] || { echo 'Use resume to preserve previous work.'; exit 2; }
    mkdir "$work/home" "$work/tmp"
    git clone --no-local --no-checkout "$root" "$work/clone"
else
    [[ $phase == resume && -d $work/clone ]] || exit 2
    git -C "$work/clone" fetch --no-tags origin "$rev"
fi
cd "$work/clone"
[[ -z $(git status --porcelain --untracked-files=normal 2>/dev/null) || $phase == fresh ]] || exit 2
git checkout --detach "$rev"
[[ $(git rev-parse HEAD) == "$rev" ]] || exit 2
echo "Isolated revision $rev"
export HOME="$work/home" TMPDIR="$work/tmp" XDG_CACHE_HOME="$work/home/.cache"
hostbin=$(dirname "$(command -v hostname.exe)")
export PATH=/usr/local/bin:/usr/bin:/bin:"$hostbin"
unset CARGO_HOME CARGO_TARGET_DIR RUSTUP_HOME ANTT_CACHE_DIR BAZELISK_HOME BAZEL_OUTPUT_BASE PYTHONPATH
if [[ ! -x "$app/.build/sdk-env/bin/python" ]]; then "$app/desktop/sdk-env.sh"; fi
./tools/fetch-rattle.sh
fp="$app/desktop/rattle-wsl.sh"
"$fp" check
if [[ ! -f $work/setup.ok ]]; then
    "$fp" setup
    touch "$work/setup.ok"
fi
if [[ ! -f $work/build.ok ]]; then
    "$fp" build 8>&-
    touch "$work/build.ok"
fi
if [[ ! -x "$app/.build/browser/bin/python" ]]; then "$app/desktop/browser-env.sh"; fi
# Raw responses are fixed experiment inputs, never used as executable code.
for data in study validation-qwen validation-gpt; do
    journal="$root/$app/.build/$data.jsonl"
    [[ -s $journal ]] || { echo "INCOMPLETE missing local $data journal" >&2; exit 2; }
    install -m 600 "$journal" "$app/.build/$data.jsonl"
    cmp "$journal" "$app/.build/$data.jsonl"
done
python3 -B "$app/desktop/suite.py" 8>&-
for artifact in rattle/build/rattle "$app"/.build/forgetproof-{reference,verified} "$app"/bazel-bin/native/forgetproof.{theorem,verdict} "$app"/bazel-bin/workflow/workflow{,.verdict,.theorem}; do
    sha256sum "$artifact"
    cmp "$artifact" "$root/$artifact"
done
echo 'PASS same-host isolated execution and binary comparisons'
