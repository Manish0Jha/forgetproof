"""Private source kit, deliberately without third-party executable payloads."""
import hashlib
from pathlib import Path
import os
import re
import subprocess
import tempfile
import zipfile

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[1]
BUILD = APP/".build"
FILES = """
demo.sh fixtures/revoked.fp fixtures/continuation.fp fixtures/disclosure.fp
research/session_oracle.py research/session_check.py
research/MINIMALITY.md research/quotient.py research/VALIDATION.md research/challenge.py
research/validation_results.json research/FINAL_RESULTS.md research/theory/src/Lib.antt
research/theory/src/Canonical.antt research/theory/src/Codec.antt
research/theory/src/Gates.antt research/theory/src/DisclosureCodec.antt
research/theory/src/Group.antt research/theory/src/GroupCodec.antt
workflow/README.md workflow/BUILD.bazel workflow/src/main.rt workflow/specs/Lib.antt
workflow/proofs/Lib.antt workflow/proofs/Invariants.antt workflow/proofs/Guarantee.antt
PROTOCOL.md research/STUDY_RESULTS.md research/original_results.json
research/benchmark_results.json research/agent_trace.json
formal/src/lib.rt formal/specs/Lib.antt formal/proofs/Lib.antt
native/src/main.rt native/src/disclosure.rt native/src/group.rt native/src/probes.rt
native/channel/src/lib.rt native/channel/proofs/Lib.antt native/channel/specs/Lib.antt
native/specs/Lib.antt native/specs/Model.antt native/proofs/Lib.antt native/proofs/Invariants.antt native/proofs/Guarantee.antt
""".split()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def main():
    os.umask(0o077)
    if not os.environ.get("FORGETPROOF_HOST", "").strip() or subprocess.check_output(["hostname.exe"],text=True).strip().lower() != os.environ["FORGETPROOF_HOST"].strip().casefold():
        raise SystemExit("unexpected host")
    revision = git("rev-parse","HEAD").decode().strip()
    if git("status","--porcelain","--","applications/forgetproof"):
        raise SystemExit("commit or preserve pending work before packaging")
    binary = BUILD/"forgetproof-verified"
    sha = digest(binary.read_bytes())
    if sha != digest((APP/"bazel-bin/native/forgetproof.verdict").read_bytes()):
        raise SystemExit("verdict mismatch")
    payload = {name:git("show","HEAD:applications/forgetproof/"+name) for name in FILES}
    for name in ("LICENSE","NOTICE","DEPENDENCIES.md"):
        payload[name] = git("show","HEAD:"+name)
    payload["REVISION"] = (revision+"\n").encode()
    payload["BINARY.sha256"] = (sha+"  forgetproof-verified\n").encode()
    payload["run.sh"] = b"""#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
sha256sum -c BINARY.sha256
case "${1:-}" in
    "") bash demo.sh "$PWD/forgetproof-verified" ;;
    --minimality) python3 -B research/quotient.py ;;
    --sessions) python3 -B -m research.session_check --kit ;;
    *) echo "Usage: bash run.sh [--sessions|--minimality]" >&2; exit 2 ;;
esac
"""
    payload["README.txt"] = b"""ForgetProof v0.2.0 Open Research Release | Synthetic evaluation only
Source companion for local review. See LICENSE and NOTICE.
Provided as is, without warranty, subject to applicable law and any
written agreement. You assess suitability and assume the risks of use.
No support, maintenance or fixes are promised. See LICENSE sections 7-9.
This kit contains selected project sources and recorded synthetic evidence.
Some evidence comes from the earlier preview. Its hashes identify the measured programs.
The original benchmark JSON omits the mode-dependent binary digest.

Requirements: authorized local Ubuntu WSL2 x86-64 AVX2, Bash and GNU coreutils.
No network, model, external package or database is needed by the demo.
From the full ForgetProof repository at REVISION, follow the checkout README
and BUILD.md to install and verify the pinned compiler.
Run applications/forgetproof/desktop/rattle-wsl.sh verify at repository root.
Copy applications/forgetproof/.build/forgetproof-verified here with mode 700.
Compare the archive digest with the separately recorded digest before extraction.
Run bash run.sh here. Expect ALLOW 4 followed by DENY 6 after restart and
opposite decisions for both probes. The manifest detects accidental changes.
It cannot authenticate itself. This is a source companion to the full checkout,
not a standalone compiler distribution. No third-party binary is bundled.
The repository LICENSE and NOTICE accompany the sources. Consult the original
checkout for the toolchain and its third-party notices before any redistribution.

Optional decoder comparison with Python 3.12 and no extra packages
Run bash run.sh --sessions here after installing the verified executable.
Expect 4,316 matching synthetic sessions with seed 40813. The checker compares
exit status, stdout including failed-batch prefixes, and empty stderr.
For one synthetic input, use python3 -B -m research.session_oracle < fixtures/revoked.fp
The Python decoder is an internal test oracle. Only the full checkout checks
both compiler modes and the native theorem. The kit checks binary identity.

Run bash run.sh --minimality to check the finite partitions and u64 ranks.
See research/FINAL_RESULTS.md and research/MINIMALITY.md for evidence and limits.
The workflow is a separate source target in the full checkout. Raw local
generations, weights and credentials are deliberately excluded.

Scope: the mathematical results concern modeled legal policy continuations.
Inspect the proof map in the pinned checkout for remaining exclusions.
Discard partial output on failure. No real authorizations, erasure guarantee,
production security claim or compliance assessment is provided.
"""
    for name,raw in payload.items():
        if (re.search(rb"(?i)\b" + re.escape(os.environ["FORGETPROOF_HOST"].strip().encode()) + rb"\b", raw) or
            re.search(rb"(?i)/home/|/mnt/[a-z]/|[a-z]:\\\\users|BEGIN .*PRIVATE KEY|gh[pousr]_[a-z0-9]{20}",raw)):
            raise SystemExit("sensitive content in "+name)
    payload["SHA256SUMS"] = "".join(digest(raw)+"  "+name+"\n"
        for name,raw in sorted(payload.items())).encode()
    path = BUILD/("forgetproof-0.2.0-source-"+revision[:12]+".zip")
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        archive = Path(temp)/"candidate.zip"
        with zipfile.ZipFile(archive,"w") as out:
            for name,raw in sorted(payload.items()):
                out.writestr(zipfile.ZipInfo(name),raw)
        clean = Path(temp)/"clean"
        with zipfile.ZipFile(archive) as check:
            if sorted(check.namelist()) != sorted(payload):
                raise SystemExit("unexpected inventory")
            check.extractall(clean)
        copy = clean/"forgetproof-verified"
        copy.write_bytes(binary.read_bytes())
        copy.chmod(0o700)
        for args in ([], ["--sessions"], ["--minimality"]):
            subprocess.run(["bash", "run.sh", *args], check=True, cwd=clean,
                           stdin=subprocess.DEVNULL, timeout=90, env={"PATH":"/usr/bin:/bin"})
        if path.exists() and path.read_bytes()!=archive.read_bytes():
            raise SystemExit("conflicting archive at same revision")
        archive.replace(path)
    print(digest(path.read_bytes()),path.name)


if __name__ == "__main__":
    main()
