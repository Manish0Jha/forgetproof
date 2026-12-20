"""Run the offline ForgetProof walkthrough and checks with Python 3.11+."""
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
    print("1/3  A purchase after revocation", flush=True)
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
    print("After restart:", resumed.decode().strip().replace("\n", "  /  "))
    print("\n3/3  Run the Python tests", flush=True)
    run("-m", "unittest", "discover", "-s", "applications/forgetproof/tests", "-p", "test_*.py")
    print("\nPASS  Python replay matches across restart. See BUILD.md for native verification.")


if __name__ == "__main__":
    main()
