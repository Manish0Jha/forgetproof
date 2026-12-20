#!/usr/bin/env bash
# The demo itself uses only the Rattle executable, Bash and standard shell tools.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
fp=${1:-"$here/.build/forgetproof-reference"}
if [[ ! -x "$fp" ]]; then
    echo "Run $here/native.sh reference first or pass the path to a compiled ForgetProof binary." >&2
    exit 1
fi
prefix="$here/fixtures/revoked.fp"
suffix="$here/fixtures/continuation.fp"

first=$("$fp" < "$prefix")
checkpoint=${first##*$'\n'}
[[ "$first" == $'ALLOW 4\nF1 5 500000 300000 0' ]]
echo "Spent USD 3,000 of USD 5,000, then revoked automatic purchases."
echo "Saved checkpoint  $checkpoint"

resumed=$({ printf '%s\n' "$checkpoint"; cat "$suffix"; } | "$fp")
full=$(cat "$prefix" "$suffix" | "$fp")
[[ "$full" == $'ALLOW 4\n'"$resumed" ]]
[[ "$resumed" == $'DENY 6\nDENY 8\nALLOW 10\nDENY 11\nF1 11 600000 600000 1' ]]
echo "After restart, requests 6 and 8 remain denied through a limit increase."
echo "Regrant permits request 10 for the remaining USD 3,000. Request 11 exceeds the cap."
printf '%s\n' "$resumed"
echo "All decisions and the final checkpoint match uninterrupted replay."

# A deliberately damaged checkpoint changes exactly one field.
damaged="${checkpoint% *} 1"
counterexample=$(printf '%s\nB 6 100\n' "$damaged" | "$fp")
[[ "$counterexample" == $'ALLOW 6\nF1 6 500000 300100 1' ]]
echo "With the permission bit flipped, the same USD 1 purchase is allowed."

compare() {
    local original=$1 candidate=$2 witness a b
    witness=$(printf 'W1\n%s\n%s\n' "$original" "$candidate" | "$fp")
    [[ "$witness" == "$3" ]]
    a=$(printf '%s\n%s\n' "$original" "$witness" | "$fp")
    b=$(printf '%s\n%s\n' "$candidate" "$witness" | "$fp")
    [[ "$a" == DENY* && "$b" == ALLOW* ]]
    printf 'Generated events\n%s\nOriginal   %s\nCandidate  %s\n' "$witness" "${a%%$'\n'*}" "${b%%$'\n'*}"
}

echo
echo "Find the smallest purchase that exposes the lost revocation."
compare "$checkpoint" "$damaged" 'B 6 1'
echo
echo "Find a difference when a summary keeps headroom and loses past spending."
compare "$checkpoint" 'F1 5 200000 0 0' $'G 6\nL 7 1\nB 8 1'
