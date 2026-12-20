"""Negative controls on disposable copies of the compiler output."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from mir import generate, require


def controls(work, scratch):
    copy = scratch / "changed"
    (copy / "src").mkdir(parents=True)
    for src in [
        work / "Crate_policy",
        work / "src/Whole.antt",
        *work.glob("src/StepMir*.antt"),
    ]:
        shutil.copyfile(src, copy / src.relative_to(work))
    (batch,) = [
        p
        for p in work.glob("src/StepMir*.antt")
        if "translate_batch Seen_policy " in p.read_text()
    ]
    name = batch.stem.removeprefix("Step")
    original = (work / name).read_text()
    for label, before, after, proof in [
        (
            "revocation",
            "M.constant (M.int M.u8) 82",
            "M.constant (M.int M.u8) 84",
            "step",
        ),
        ("boundary", "M.binary M.le ", "M.binary M.lt ", "purchase"),
        ("unknown", "M.binary M.le ", "M.binary M.unknown ", None),
    ]:
        require(before in original, "missing mutation site")
        (copy / name).write_text(original.replace(before, after, 1))
        dest = scratch / label
        try:
            generate(copy, dest)
        except KeyError as error:
            if proof is None and error.args == ("M.unknown",):
                print("Refused unknown MIR operation")
                continue
            raise
        require(proof, "translator accepted an unknown operation")
        proc = subprocess.run(
            [os.environ["ANTT"], "check", "-j", "2", "src"],
            cwd=dest,
            text=True,
            capture_output=True,
            env=dict(os.environ, ANTT_CACHE_DIR=str(dest / "cache")),
        )
        log = proc.stdout + proc.stderr
        require(
            proc.returncode == 1
            and re.search(r"(NoProofFound|TacticRefused): in .check_" + proof, log),
            "expected a proof refusal for " + label + "\n" + log[:600],
        )
        print("Rejected mutation", label)


if __name__ == "__main__":
    controls(Path(sys.argv[1]), Path(sys.argv[2]))
