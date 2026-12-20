#!/usr/bin/env bash
# Run the native tests against either an execution-only build or a normal Rattle build.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
cd "$root"
out="$here/.build"
mkdir -p "$out"
mode=${1:-reference}
jobs=${JOBS:-2}
case "$mode" in
    reference|model|verified) ;;
    *) echo "usage: $0 [reference|model|verified]" >&2; exit 2 ;;
esac
case "$jobs" in
    ''|0*|*[!0-9]*) echo "JOBS must be a positive integer" >&2; exit 2 ;;
esac

# A new work directory matters. Stage 0 trusts the contents of WORK across runs.
tmp=$(mktemp -d "$out/run.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT

tools() {
    if [[ -z ${ANTT:-} && -z ${ANTT_CORE:-} ]]; then
        export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$root/antt/target}"
        CARGO_TARGET_DIR=$(realpath -m "$CARGO_TARGET_DIR")
        (cd antt && cargo build --locked --release -j "$jobs" -p antt -p antt-core)
        ANTT="$CARGO_TARGET_DIR/release/antt"
        ANTT_CORE="$CARGO_TARGET_DIR/release/antt-core"
    fi
    export ANTT="${ANTT:?set both ANTT and ANTT_CORE to absolute executable paths}"
    : "${ANTT_CORE:?set both ANTT and ANTT_CORE to absolute executable paths}"
    for tool in "$ANTT" "$ANTT_CORE"; do
        if [[ "$tool" != /* || ! -x "$tool" ]]; then
            echo "Missing absolute executable path for $tool" >&2
            exit 1
        fi
    done
}

check_terms() {
    local cache="$tmp/$1-cache"
    ANTT_CACHE_DIR="$cache" "$ANTT" check -j "$jobs" "$2"
    "$ANTT_CORE" --kernel both --allow-native-ext nat -j "$jobs" "$cache"
}

model() {
    check_terms model "$here/formal/specs"
    check_terms theory "$here/research/theory/src"
}

reference() {
    echo "Reference build for testing. Stage 0 does not prove application contracts." >&2
    local ref="$here/native/reference"
    # These three crates provide just the language items and one-byte Linux I/O.
    # Neither the policy nor main is generated, rewritten or swapped out.
    cat > "$tmp/crates" <<EOF
core $ref/core/lib.rt
os $ref/os/lib.rt
channel $ref/channel/lib.rt os
policy $here/formal/src/lib.rt
forgetproof $here/native/src/main.rt channel policy
EOF
    # A zero-length allowlist rejects skipped headers or uncompiled functions.
    : > "$tmp/empty"
    ANTT_CACHE_DIR="$tmp/backend" WORK="$tmp/work" JOBS="$jobs" JOB_MEMORY=3 \
        SKIPPED="$tmp/empty" UNCOMPILED="$tmp/empty" \
        rattle/reference/stage0/stage0.sh --unproved "$tmp/crates" "$tmp/program"
    for f in skipped uncompiled stubs; do
        if [[ ! -f "$tmp/work/$f" || -s "$tmp/work/$f" ]]; then
            echo "Expected an empty stage 0 $f report" >&2
            exit 1
        fi
    done
    # The translator is additional trusted code. This check does not supply
    # a compiler verdict, and the verified target never uses this build.
    python3 -B "$here/research/mir.py" "$tmp/work" "$tmp/audit"
    check_terms audit "$tmp/audit/src"
    python3 -B "$here/research/mutations.py" "$tmp/work" "$tmp/controls"
    install -m 600 "$tmp/audit/src/Lib.antt" "$tmp/PolicyPaths.antt"
}

verified() {
    if [[ ! -x rattle/build/rattle ]]; then
        echo "Missing rattle/build/rattle. See the bootstrap instructions in rattle/README.md." >&2
        exit 1
    fi
    (
        cd "$here"
        "${BAZEL:-bazel}" build --jobs="$jobs" //formal:policy //native:forgetproof
        test -s bazel-bin/native/forgetproof.theorem
        test -s bazel-bin/native/forgetproof.verdict
        cmp bazel-bin/native/forgetproof bazel-bin/native/forgetproof.verdict
        cp bazel-bin/native/forgetproof "$tmp/program"
    )
}

if [[ "$mode" == verified ]]; then
    verified
else
    tools
    model
    if [[ "$mode" == model ]]; then exit 0; fi
    reference
fi

# Install only the exact binary that passed the tests. The modes have separate outputs.
python3 -B -m unittest discover -s applications/forgetproof/tests -p 'test_*.py'
python3 -B -m applications.forgetproof.native.check "$tmp/program"
python3 -B -m applications.forgetproof.native.check_host "$tmp/program"
"$here/demo.sh" "$tmp/program"
if [[ "$mode" == reference ]]; then
    mv -f "$tmp/PolicyPaths.antt" "$out/PolicyPaths.antt"
fi
mv -f "$tmp/program" "$out/forgetproof-$mode"
echo "Tested native binary at $out/forgetproof-$mode"
