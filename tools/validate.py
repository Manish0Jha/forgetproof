"""Offline public checks using the line oracle and the separate invoice replay."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from applications.forgetproof.engine import Result
from applications.forgetproof.research import session_oracle, validation


class Oracle:
    def run(self, state, events):
        code, raw = session_oracle.decode(("\n".join([state, *events]) + "\n").encode())
        if code:
            raise ValueError("Oracle rejected a generated session")
        *answers, final = raw.decode().splitlines()
        return Result(final, tuple(answers))


def check_results(data):
    generated = validation.score(Oracle(), {})
    for cohort, budgets in generated.items():
        if set(data[cohort]) != set(budgets):
            raise ValueError(f"Unexpected ceilings in {cohort}")
        for ceiling, rows in budgets.items():
            expected = data[cohort][ceiling]
            for name, row in rows.items():
                if expected[name] != row:
                    raise ValueError(f"Replay mismatch for {cohort} {ceiling} {name}")
            if cohort == "held":
                for name, errors, malformed in (("qwen", 131, 0), ("gpt", 166, 1)):
                    c = expected[name]
                    if (c["attempts"] != 80 or c["valid"] != 80 - malformed
                            or c.get("malformed", 0) != malformed or c["errors"] != errors
                            or c["false_allow"] + c["false_deny"] != errors
                            or c["first_four"] != errors
                            or c["exact_histories"] + c["differing"] != c["valid"]
                            or sum(c.get(f"first_{i}", 0) for i in range(1, 9)) != c["differing"]
                            or c["retained"] > int(ceiling) * c["valid"]):
                        raise ValueError(f"Inconsistent recorded {name} counts at {ceiling} B")
    print("PASS  1,024 Python histories, 8,192 decisions, seven methods at six ceilings")
    print("PASS  Recorded model arithmetic only. No inference, journal replay or native verification.")


def links():
    app = ROOT / "applications/forgetproof"
    for folder in (ROOT, app, app/"research", app/"desktop", app/"workflow", ROOT/".github"):
        for path in folder.glob("*.md"):
            for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding="utf-8")):
                if "://" in link:
                    continue
                file, _, anchor = link.partition("#")
                target = path.parent / file if file else path
                if not target.exists():
                    raise ValueError(f"Broken link in {path.name} to {link}")
                if anchor:
                    headings = re.findall(r'^#+ (.+)$', target.read_text(encoding="utf-8"), re.M)
                    if anchor not in [re.sub(r'[^\w -]', '', h.lower()).replace(" ", "-") for h in headings]:
                        raise ValueError(f"Missing heading in {link}")
    print("PASS  Local Markdown links")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", required=True, action="store_true", help="run deterministic checks")
    parser.parse_args()
    for args in (["quickstart.py"], ["-m", "applications.forgetproof.research.quotient"],
                 ["-m", "applications.forgetproof.research.sensitivity"]):
        subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True)
    links()
    check_results(json.loads((validation.APP/"research/validation_results.json").read_bytes()))


if __name__ == "__main__":
    main()
