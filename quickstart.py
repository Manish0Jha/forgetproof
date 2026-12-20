"""Run the offline ForgetProof walkthrough and checks with Python 3.11+."""
import argparse
import platform
import shutil
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
APP = ROOT / "applications" / "forgetproof"


def run(*args, **kwargs):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True, **kwargs)


def main():
    if sys.version_info < (3, 11):
        raise SystemExit("Please use Python 3.11 or newer.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doctor", action="store_true", help="report local prerequisites and exit")
    if parser.parse_args().doctor:
        print("Python", platform.python_version(), platform.system(), platform.machine())
        for name in ("revoked.fp", "continuation.fp", "history.json"):
            if not (APP / "fixtures" / name).is_file():
                raise SystemExit(f"Missing fixture {name}. Restore the checkout.")
        print("Walkthrough prerequisites found. Native tools are optional.")
        for name in ("git", "bash", "curl"):
            print(name, "available" if shutil.which(name) else "missing")
        print("For native requirements see BUILD.md and run the wrapper check after fetch.")
        return
    print("1/3  A purchase after revocation (Python model)")
    print("The owner grants permission. The agent spends $3,000 of $5,000.")
    print("The owner revokes permission with $2,000 left. Can the agent spend $1?", flush=True)
    run("-m", "applications.forgetproof", "demo")
    print("\n2/3  Replay the same request after a clean restart", flush=True)
    def decode(raw):
        return run("-m", "applications.forgetproof.research.session_oracle",
                   input=raw, stdout=subprocess.PIPE).stdout
    start = (APP / "fixtures/revoked.fp").read_bytes()
    rest = (APP / "fixtures/continuation.fp").read_bytes()
    first = decode(start)
    if first != b"ALLOW 4\nF1 5 500000 300000 0\n":
        raise SystemExit("Unexpected checkpoint after revocation.")
    saved = first.split(b"\n", 1)[1]
    resumed = decode(saved + rest)
    if (resumed != b"DENY 6\nDENY 8\nALLOW 10\nDENY 11\nF1 11 600000 600000 1\n"
            or decode(start + rest) != b"ALLOW 4\n" + resumed):
        raise SystemExit("Restart and full replay disagree.")
    print("Saved", saved.decode().strip())
    print("Only position, cap, spent cents and permission cross the restart. The event list stays behind.")
    print("After restart:", resumed.decode().strip().replace("\n", "  /  "))
    print("The cap increase leaves permission off. Regrant allows $3,000. One more cent exceeds the cap.")
    print("\n3/3  Run the Python tests", flush=True)
    run("-m", "unittest", "discover", "-s", "applications/forgetproof/tests", "-p", "test_*.py")
    print("\nPASS  Python replay matches across restart. See BUILD.md for native verification.")


if __name__ == "__main__":
    main()
