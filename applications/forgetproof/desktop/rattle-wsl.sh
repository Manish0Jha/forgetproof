#!/usr/bin/env bash
# Run from an existing trusted Linux checkout. Never clone, reset, pull or push.
set -euo pipefail
umask 077
app=$(cd "$(dirname "$0")/.." && pwd -P)
src=$(cd "$app/../.." && pwd -P)
base="$app/.build/desktop"
tool="$HOME/rattle-home/tools"
unset ANTT ANTT_CORE CARGO_TARGET_DIR RUSTUP_TOOLCHAIN
export CARGO_HOME="$tool/cargo" RUSTUP_HOME="$tool/rustup"
export PATH="$tool/bin:$CARGO_HOME/bin:$PATH"
bazel_hash=7f775b54bbec487efaf0f49ccda1d2ed02cd34f582edfdd6aeeec76e39ef585c
rustup_hash=dd881cd289f588cae10e098b675fe77e2dc66cba7246a2ef2381f33a0f363c13

fail() { printf 'Stopped. %s\n' "$*" >&2; exit 1; }
inspect() {
    local total avail cap swap
    total=$(awk '/^MemTotal:/ {print $2}' /proc/meminfo)
    avail=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
    swap=$(awk '/^SwapTotal:/ {print $2}' /proc/meminfo)
    if [[ -r /sys/fs/cgroup/memory.max ]]; then
        cap=$(cat /sys/fs/cgroup/memory.max)
        if [[ $cap =~ ^[0-9]+$ ]] && ((cap / 1024 < total)); then
            total=$((cap / 1024))
            avail=$((total - $(cat /sys/fs/cgroup/memory.current) / 1024))
        fi
    fi
    cpu=$(nproc)
    jobs=$((avail / 4300000))
    if ((jobs > 8)); then jobs=8; fi
    if ((jobs > cpu)); then jobs=$cpu; fi
    if ((jobs < 1)); then jobs=1; fi
    printf 'Kernel %s | %s | %d logical CPUs\n' "$(uname -r)" "$(uname -m)" "$cpu"
    awk -v m="$total" -v a="$avail" -v s="$swap" 'BEGIN {
        printf "Linux memory %.1f GiB | available %.1f GiB | swap %.1f GiB\n",m/1048576,a/1048576,s/1048576
    }'
    df -h --output=target,avail "$src"
    if [[ -d /mnt/c ]]; then df -h --output=target,avail /mnt/c; fi
    echo 'Also check free space on the Windows drive holding the Ubuntu virtual disk.'
    [[ $(uname -m) == x86_64 ]] && grep -qw avx2 /proc/cpuinfo || fail 'The guest needs x86-64 with AVX2.'
    echo "AVX2 present. Suggested Stage 1 parallel jobs $jobs."
    [[ $HOME != /mnt/* && $HOME != *[[:space:]]* ]] || fail 'Use a Linux home folder without spaces.'
    [[ $src != /mnt/* && $src != *[[:space:]]* ]] || fail 'Clone in the Linux home directory, e.g. ~/forgetproof.'
    (( EUID != 0 )) || fail 'Run as your regular Ubuntu user, without sudo.'
    ((total >= 31*1024*1024)) || fail 'Bootstrap needs a 32 GiB machine. Set the WSL memory cap to 48GB and recheck.'
    if ((avail < 30*1024*1024)); then
        echo 'Memory is tight. Close heavy workloads before building.' >&2
    fi
    if (( $(df -Pk "$src" | awk 'END {print $4}') < 10*1024*1024 )); then
        echo 'Warning: less than 10 GiB free in Linux. Make space before setup.' >&2
    fi
    echo 'CPU and memory checks passed. This does not guarantee a successful build.'
}
pinned() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --check --status
}
download() {
    local url=$1 dest=$2 hash=$3 part
    if [[ -f $dest ]] && pinned "$hash" "$dest"; then return; fi
    part=$(mktemp "$dest.part.XXXXXXXX")
    curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 "$url" -o "$part"
    pinned "$hash" "$part" || fail "Checksum mismatch for $dest."
    chmod 700 "$part"
    mv -T "$part" "$dest"
}
sources() {
    [[ $(git -C "$src" rev-parse --show-toplevel) == "$src" ]] || fail 'Run from the repository checkout.'
    "$src/tools/fetch-rattle.sh" --check
    [[ -x $src/rattle/bootstrap.sh && -d $src/rattle/antt/lib && -d $src/x86-model ]] ||
        fail 'Check Linux file modes and symlinks.'
    [[ ! -e $src/rattle/user.bazelrc ]] || fail 'Review unexpected rattle/user.bazelrc before using this script.'
    [[ $(cat "$src/rattle/.bazelversion") == 9.3.1 && $(cat "$app/.bazelversion") == 9.3.1 ]] ||
        fail 'Unexpected Bazel version.'
    local changed
    changed=$(git -C "$src/.rattle-upstream" status --porcelain --untracked-files=normal -- rattle antt x86-model)
    [[ -z $changed ]] || fail 'Toolchain sources have changes. Inspect git status. Application edits are fine.'
    compiler_id=$(git -C "$src/.rattle-upstream" rev-parse HEAD:rattle HEAD:antt HEAD:x86-model | sha256sum | cut -d' ' -f1)
    [[ $compiler_id == 26714e60ec36d293313168bbd0eb48dbaf67f7147762a81d00396f30463e40a7 ]] || fail 'Unexpected compiler sources.'
    echo "Checkout $src at $(git -C "$src" rev-parse HEAD)"
    echo "Toolchain source ID $compiler_id"
}
setup() {
    local packages=(build-essential git ca-certificates curl python3 unzip util-linux)
    if ! dpkg-query -W -f='${db:Status-Status}\n' "${packages[@]}" 2>/dev/null |
            awk '$1 != "installed" {bad = 1} END {exit bad}'; then
        sudo apt-get update
        sudo apt-get install -y --no-remove "${packages[@]}"
    fi
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' ||
        fail 'The tests need Python 3.11 or newer. Ubuntu 24.04 supplies Python 3.12.'
    mkdir -p "$tool/bin"
    download https://static.rust-lang.org/rustup/archive/1.29.4/x86_64-unknown-linux-gnu/rustup-init "$tool/rustup-init" "$rustup_hash"
    if [[ ! -x $CARGO_HOME/bin/rustup ]]; then
        "$tool/rustup-init" -y --no-modify-path --default-toolchain none --profile minimal
    fi
    (cd "$src/antt" && rustup toolchain install nightly-2026-08-15 --profile minimal --component rustfmt,clippy --no-self-update &&
        rustup target add x86_64-unknown-linux-musl && rustc --version)
    download https://releases.bazel.build/9.3.1/release/bazel-9.3.1-linux-x86_64 "$tool/bin/bazel" "$bazel_hash"
    "$tool/bin/bazel" --version
    echo 'Analyzing the Bazel targets before the long build. No compilation yet.'
    (cd "$src/rattle" && "$tool/bin/bazel" --nohome_rc --batch build --nobuild --jobs=4 //tests/programs/cat)
    (cd "$src/applications/forgetproof" && "$tool/bin/bazel" --nohome_rc --batch build --nobuild --jobs=4 //formal:policy //native:forgetproof)
    echo 'Setup complete. Use build when ready for a multi-hour run.'
}
compiler_check() {
    [[ -s $base/compiler.sha256 && -s $base/compiler.source && -x build/rattle ]] ||
        fail 'Missing recorded compiler. Run build first.'
    [[ $(cat "$base/compiler.source") == "$compiler_id" ]] ||
        fail 'Compiler sources changed. Bootstrap from a clean checkout of the new version.'
    sha256sum -c "$base/compiler.sha256" || fail 'Saved compiler checksum differs. Inspect the checkout.'
}
bootstrap() {
    cd "$src/rattle"
    if [[ -f $base/compiler.sha256 ]]; then
        compiler_check
        echo 'Reusing the completed compiler.'
    elif [[ -e build/rattle ]]; then
        fail 'An unrecorded compiler exists. Preserve it and check its origin before proceeding.'
    else
        JOBS="$jobs" CARGO_BUILD_JOBS="$jobs" ./bootstrap.sh
        [[ -x build/rattle ]] || fail 'Bootstrap did not install the compiler.'
        printf '%s\n' "$compiler_id" > "$base/compiler.source"
        sha256sum build/rattle > "$base/compiler.sha256"
        cat "$base/compiler.sha256"
    fi
    echo 'Checking the standard library with the upstream cat example.'
    # Keep the lock in the wrapper. A persistent Bazel server inherits open descriptors.
    result=$(printf 'rattle-ok\n' | "$tool/bin/bazel" --nohome_rc run --jobs=4 //tests/programs/cat 9>&-)
    [[ $result == rattle-ok ]] || fail 'Unexpected output from the smoke test.'
    echo 'PASS: compiler built and cat worked.'
}
verify() {
    cd "$src/rattle"
    compiler_check
    cd "$src"
    # Keep the system certificates and workspace settings.
    printf '%s\n' '#!/bin/sh' 'exec "$HOME/rattle-home/tools/bin/bazel" --nohome_rc "$@"' > "$base/fp-bazel"
    chmod 700 "$base/fp-bazel"
    JOBS=4 BAZEL="$base/fp-bazel" applications/forgetproof/native.sh verified 9>&-
    sha256sum applications/forgetproof/.build/forgetproof-verified
    echo 'PASS: ForgetProof proof-enabled target and tests completed.'
}
action=${1:-check}
case "$action" in
    check|setup|reference|build|verify) ;;
    *) fail 'Expected check, setup, reference, build or verify.' ;;
esac
inspect
sources
if [[ $action == check ]]; then exit 0; fi
mkdir -p "$base"
exec 9>"$base/run.lock"
flock -n 9 || fail 'Another run holds the build lock.'
if [[ $action == setup ]]; then setup; exit 0; fi
pinned "$bazel_hash" "$tool/bin/bazel" || fail 'Run setup to install the expected Bazel.'
log=$base/$action-$(date +%Y%m%d-%H%M%S).log
echo "Local log $log"
{
    echo "Commit $(git -C "$src" rev-parse HEAD)"
    git -C "$src" status --short -- applications/forgetproof
    case "$action" in
        reference) JOBS=4 "$app/native.sh" reference ;;
        build) bootstrap ;;
        verify) verify ;;
    esac
} 2>&1 | tee "$log"
