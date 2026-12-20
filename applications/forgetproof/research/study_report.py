"""Produce aggregate Markdown without prompts, raw model output or local paths."""

import json
from pathlib import Path
import sys

from .study import summary


def report(result):
    rows = result["rows"]
    if len(rows) != 160 or summary(rows) != result["results"]:
        raise ValueError("incomplete or inconsistent scores")
    print("# Local summary evidence\n")
    print("The [preregistered study](STUDY.md) used 16 histories and four requests per suffix. Each row has 16 attempts. Errors count only well-formed vectors. The interval is a paired whole-history bootstrap for excess request error over the zero-error native checkpoint, conditional on valid output. Bytes and tokens are totals. Tokens are completion tokens, available for generated text only. First divergence is the ordinal of the first mismatched purchase within a suffix in the per-case data.\n")
    print("| Method | Valid | Malformed | Refusal | Missing | Wrong prefix state | False allow / denials | False deny / approvals | Histories differing | Bytes | Tokens | 95% interval |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for name, r in sorted(result["results"].items()):
        a, n = r["approvals"], r["requests"]
        invalid = [r.get(x, 0) for x in ("valid", "malformed", "refusal", "missing")]
        wrong = "-" if name.startswith("decide-") else r["wrong_state"]
        print("|", " | ".join(map(str,[name, *invalid, wrong, f"{r['false_allow']}/{n-a}",
               f"{r['false_deny']}/{a}", r["differing"], r["bytes"], r["tokens"] or "-",
               r["paired_error_delta_95"] or "-"])), "|")
    print("\n## Decision errors conditional on the same memory\n")
    for style in ("structured","sentence","gold"):
        scores = [r["conditional"] for r in rows if r["method"] == "decide-"+style and "conditional" in r]
        n = sum(r["requests"] for r in scores)
        errors = sum(r["false_allow"] + r["false_deny"] for r in scores)
        print(f"- {style} produced {errors} disagreements in {n} comparable decisions.")
    print("\nIdentical generation prompts share their deterministic response in the local journal. Native memory bytes count the F1 checkpoint including LF. Generated text excludes the host cursor. These byte counts are not an equal-budget optimization. The sentence template constrains wording and strict parsing penalizes format errors. The sample is deliberately small and cannot establish population performance.")


if __name__ == "__main__":
    report(json.loads(Path(sys.argv[1]).read_text()))
