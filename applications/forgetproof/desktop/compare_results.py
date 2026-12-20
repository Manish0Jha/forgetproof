"""Compare deterministic outcomes independently of timing and binary identity."""
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1])
research = Path(__file__).resolve().parents[1]/"research"


def read(path):
    return json.loads(path.read_text())


def check(label, actual, expected):
    if actual != expected:
        raise SystemExit("Mismatch in "+label)
    print("MATCH", label)


expanded = read(folder/"expanded")
baseline = read(research/"benchmark_results.json")
for mode in ("reference","verified"):
    for key in ("long","trials"):
        check(mode+" "+key, expanded[mode][key], baseline[mode][key])
    scores = read(folder/("study-"+mode))
    recorded = read(research/"study_scores.json")
    for key in ("model","results","rows"):
        check(mode+" "+key, scores[key], recorded[key])
    check(mode+" binary", expanded[mode]["sha256"], scores["binary"])
    old = read(folder/("original-"+mode))
    check(mode+" original binary", old.pop("binary_sha256"), scores["binary"])
    check(mode+" original", old, read(research/"original_results.json"))
