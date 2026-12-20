"""Check the original contracts and require specific Rattle proof failures."""

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

APP = Path(__file__).resolve().parents[1]
# Keep zero unchanged so every counterexample to the purchase mutation has
# positive cents. Cap one, spent zero and a one-cent request are a legal case.
CONTROLS = {
    ("formal", "policy"): [
        ("cents <= cap - spent", "(cents == 0 || cents < cap - spent)",
         ("purchase-returns-goal", "specs.permits", "the goal does not follow")),
    ],
    ("native", "forgetproof"): [
        ("first == b'W'", "first == b'V'", ("k.get-first.result ≡ 87", "k.get-first.result 86", "if-first")),
        ("if c == wanted as u16 { 0 }", "if c == wanted as u16 { 2 }",
         ("expect-returns-goal", "expect-io-ensures")),
        ("return put(b'W');", "return put(b'X');", ("word-returns", "word-io-ensures")),
    ],
    ("native/channel", "channel"): [
        ("Ok(0) => 256", "Ok(0) => 257", ("get-returns-goal", "get-io-ensures")),
        ("Ok(1) => true", "Ok(1) => false", ("put-returns-goal", "put-io-ensures")),
    ],
}


def build(bazel, target):
    return subprocess.run(
        [bazel, "build", "--jobs=2", target],
        cwd=APP, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=600, check=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bazel", default=str(APP / ".build/desktop/fp-bazel"))
    args = parser.parse_args()
    for (folder, name), edits in CONTROLS.items():
        with tempfile.TemporaryDirectory(prefix="control_", dir=APP) as tmp:
            package = Path(tmp)
            shutil.copytree(APP / folder, package, dirs_exist_ok=True)
            if folder == "native":
                shutil.copytree(APP/"formal", package/"formal")
                for part in (package, package/"formal", package/"channel"):
                    definition = part/"BUILD.bazel"
                    updated = definition.read_text().replace("//native/channel", f"//{package.name}/channel")
                    updated = updated.replace("//formal:", f"//{package.name}/formal:")
                    definition.write_text(updated.replace("//native:", f"//{package.name}:"))
            target = f"//{package.name}:{name}"
            positive = build(args.bazel, target)
            if positive.returncode:
                raise RuntimeError("positive control failed\n" + positive.stdout)
            src = package / ("src/main.rt" if folder == "native" else "src/lib.rt")
            text = src.read_text()
            for original, changed, evidence in edits:
                if text.count(original) != 1:
                    raise RuntimeError("mutation site changed")
                src.write_text(text.replace(original, changed))
                negative = build(args.bazel, target)
                required = (*evidence, "found 2 errors") if "first ==" in original else (*evidence, "goal returns", "found 1 error")
                if negative.returncode != 1 or not all(s in negative.stdout for s in required):
                    raise RuntimeError("missing expected proof failure\n" + negative.stdout)
                print("PASS", name, original, "=>", changed, "failed", evidence[0])


if __name__ == "__main__":
    main()
