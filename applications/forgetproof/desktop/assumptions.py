"""Check the proof outputs and assumption policy of the pinned Bazel targets."""
from pathlib import Path
import re

APP = Path(__file__).resolve().parents[1]
TARGETS = ("formal/policy", "native/channel/channel", "native/forgetproof", "workflow/workflow")


def check(app):
    for target in TARGETS:
        base = app/"bazel-bin"/target
        definition = app/Path(target).parent/"BUILD.bazel"
        # At this pin an ordinary, non-foreign binary without an axiom list
        # declares no .verdict.axioms. Libraries do not declare one either.
        if re.search(r"\b(axioms|cc_deps|rust_deps|proved|proves_on_build)\s*=", definition.read_text()):
            raise ValueError(f"Review changed proof configuration in {definition}")
        if list(base.parent.glob("*.axioms")):
            raise ValueError(f"Unexpected assumption report under {base.parent}")
        if not base.with_suffix(".theorem").stat().st_size:
            raise ValueError(f"Empty theorem for {target}")
        if target in ("native/forgetproof", "workflow/workflow"):
            verdict = base.with_suffix(".verdict").read_bytes()
            if not verdict or verdict != base.read_bytes():
                raise ValueError(f"Invalid verdict for {target}")
        print("PASS", target)
    for folder in ("formal", "workflow", "native/src", "native/channel", "native/specs",
                   "native/proofs", "research/theory"):
        root = app/folder
        if not root.is_dir():
            raise FileNotFoundError(root)
        for path in root.rglob("*"):
            if path.suffix in (".rt", ".antt", ".json") and re.search(
                    r'unconfined|Prim\.Axiom|#\s*\[\s*unproved|^\s*axiom\b|"axioms"',
                    path.read_text(), re.M):
                raise ValueError(f"Review assumptions in {path}")


if __name__ == "__main__":
    check(APP)
