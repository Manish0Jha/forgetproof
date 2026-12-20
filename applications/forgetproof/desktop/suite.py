"""Run from the repository root on the designated Windows workstation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "applications/forgetproof"
BUILD = APP / ".build"
PY = ["python3", "-B"]
MODULE = "applications.forgetproof."
VERIFIED = BUILD / "forgetproof-verified"
REFERENCE = BUILD / "forgetproof-reference"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true", help="also run local model inference")
    args = p.parse_args()
    if (not shutil.which("hostname.exe") or subprocess.check_output(
            ["hostname.exe"], text=True).strip().lower() != os.environ.get("FORGETPROOF_HOST", "").strip().casefold()):
        print("INCOMPLETE wrong or unknown workstation")
        return 2
    os.umask(0o077)
    BUILD.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="suite-", dir=BUILD))
    print(folder, flush=True)
    report = {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
              text=True).strip(), "live": args.live, "checks": {}}
    def run(label, cmd, seconds=180, env=None):
        started = time.monotonic()
        with (folder / label).open("wb") as out, (folder / (label+".err")).open("wb") as err:
            try:
                proc = subprocess.Popen(cmd, cwd=ROOT, env=dict(os.environ, **(env or {})),
                                        stdout=out, stderr=err, start_new_session=True)
                try:
                    code = proc.wait(timeout=seconds)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGTERM)
                    try:
                        proc.wait(10)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL)
                        proc.wait()
                    code = 124
            except (FileNotFoundError, PermissionError):
                code = 127
        status = {0:"PASS", 124:"TIMEOUT", 127:"INCOMPLETE"}.get(code,"FAIL")
        report["checks"][label] = dict(status=status, code=code, seconds=round(time.monotonic()-started,2))
        (folder / "report.json").write_text(json.dumps(report, indent=2)+"\n")
        print(status, label, flush=True)
        if code:
            sys.exit(2 if code == 127 else 3 if code == 124 else 1)

    fp = APP/"desktop/rattle-wsl.sh"
    run("environment", [fp, "check"])
    for path in (ROOT/"rattle/build/rattle", BUILD/"sdk-env/bin/python",
                 BUILD/"browser/bin/python"):
        run("require-"+str(path.relative_to(ROOT)).replace("/","-"), ["test", "-x", path]
            if path.is_file() else [path])
    for mode in ("reference", "verify"):
        run(mode, [fp, mode], 3600)
    run("verdict", ["cmp", VERIFIED, APP/"bazel-bin/native/forgetproof.verdict"])
    run("theorem", ["test", "-s", APP/"bazel-bin/native/forgetproof.theorem"])
    run("workflow-build", ["bash", "-ec",
          "cd applications/forgetproof && .build/desktop/fp-bazel build --jobs=2 //workflow:workflow"], 900)
    run("workflow", PY+["-m", MODULE+"research.workflow_check"])
    run("minimality", PY+["-m", MODULE+"research.quotient"])
    run("counterexamples", PY+["-m", MODULE+"research.falsify"])
    run("assumptions", ["bash", "-ec", """
        cd applications/forgetproof
        for f in bazel-bin/workflow/*.axioms bazel-bin/native/*.axioms bazel-bin/formal/*.axioms bazel-bin/native/channel/*.axioms; do
            test ! -s "$f" || { cat "$f"; exit 1; }
        done
        if grep -rEn --include='*.rt' --include='*.antt' 'unconfined|Prim[.]Axiom|#\\[unproved|^axiom ' formal workflow native/src native/channel native/specs native/proofs research/theory; then exit 1; else test $? = 1; fi
    """])
    run("digests", ["sha256sum", REFERENCE, VERIFIED, APP/"bazel-bin/native/forgetproof.theorem",
                    ROOT/"rattle/build/rattle"])
    run("controls", PY+[APP/"research/verdict_control.py"], 1200)
    run("wire", PY+[APP/"research/wire_check.py", REFERENCE, VERIFIED], 600)
    run("sessions", PY+["-m", MODULE+"research.session_check"], 300)
    run("disclosure", PY+["-m", MODULE+"research.disclosure_check", VERIFIED], 1200)
    run("authority", PY+["-m", "unittest", MODULE+"research.authority_check",
                         MODULE+"research.group_check"], env={"TMPDIR":"/tmp"})
    run("sdk", [BUILD/"sdk-env/bin/python", "-B", APP/"research/sdk_check.py"])
    run("agent-replay", PY+["-m", MODULE+"research.agent", "--replay", APP/"research/agent_trace.json"])
    if args.live:
        if not os.environ.get("FP_GGUF") or not Path(os.environ["FP_GGUF"]).is_file():
            print("INCOMPLETE missing local FP_GGUF")
            return 2
        live = [BUILD/"inference/bin/python", "-B", "-m"]
        run("agent-live", live+[MODULE+"research.agent"], 1800)
        run("study-live", live+[MODULE+"research.study", "--live"], 10800)
    if not (BUILD/"study.jsonl").is_file():
        print("INCOMPLETE missing study journal, use --live with local weights")
        return 2
    for mode, binary in (("reference",REFERENCE), ("verified",VERIFIED)):
        run("study-"+mode, PY+["-m", MODULE+"research.study", "--mode", mode])
        run("original-"+mode, PY+["-m", MODULE+"experiment", "benchmark", binary], 600)
    for model in ("qwen", "gpt"):
        if args.live:
            env_key = "FP_GGUF" if model == "qwen" else "FP_GPT"
            if not Path(os.environ.get(env_key, "")).is_file():
                print("INCOMPLETE missing local", env_key)
                return 2
            run("generate-"+model, live+[MODULE+"research.generations", model], 10800)
        if not (BUILD/("validation-"+model+".jsonl")).is_file():
            print("INCOMPLETE missing validation journal", model)
            return 2
    run("validation", PY+["-m", MODULE+"research.validation"], 1200)
    run("validation-match", ["cmp", folder/"validation", APP/"research/validation_results.json"])
    run("expanded", PY+["-m", MODULE+"research.benchmark"], 1200)
    run("compare", PY+[APP/"desktop/compare_results.py", folder])
    browser = BUILD/"browser"
    run("browser", [browser/"bin/python", "-B", "-m", MODULE+"visual.check"], env={
        "LD_LIBRARY_PATH":str(browser/"runtime/usr/lib/x86_64-linux-gnu"),
        "PLAYWRIGHT_BROWSERS_PATH":str(browser/"binaries")})
    run("package", PY+[APP/"desktop/package.py"])
    print("Execution suite passed. Review proof scope and release criteria separately.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
