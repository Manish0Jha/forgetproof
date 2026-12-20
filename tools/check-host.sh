#!/usr/bin/env bash
set -euo pipefail
: "${FORGETPROOF_HOST:?Set FORGETPROOF_HOST to the approved Windows computer name for this local experiment.}"
actual=$(hostname.exe | tr -d '\r\n')
[[ -n $actual && ${actual,,} == "${FORGETPROOF_HOST,,}" ]] || { echo 'Wrong Windows workstation.' >&2; exit 2; }
