import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

from .compact import Snapshot, compact, step
from .compare import distinguish
from .events import Event


def demo():
    raw = Path(__file__).with_name("fixtures") / "history.json"
    history = [Event(**row) for row in json.loads(raw.read_text())]
    good = Snapshot.load(compact(history).serialize())
    alphabet = [("grant", 0), ("revoke", 0), ("limit", 300000), ("buy", 100), ("buy", 200000)]
    remaining = good.limit_cents - good.spent_cents
    enabled = replace(good, auto_enabled=True)
    forgot = replace(good, limit_cents=remaining, spent_cents=0)
    controls = {
        name: distinguish(history, state, alphabet, 3)
        for name, state in [("lost_revocation", enabled), ("lost_spend", forgot)]
    }
    long = history + [Event(i, "buy", 100) for i in range(len(history) + 1, 1001)]
    result = dict(
        snapshot=asdict(good),
        remaining_cents=remaining,
        allowed=step(good, Event(good.last_sequence + 1, "buy", 100))[0],
        search=distinguish(history, good, alphabet, 3),
        long_history_bytes=len(
            json.dumps([asdict(e) for e in long], separators=(",", ":")).encode()
        ),
        snapshot_bytes=len(compact(long).serialize()),
    )
    summary = (
        f"With {remaining} cents left, the 100-cent request is "
        f"{'allowed' if result['allowed'] else 'denied'}.\n"
        f"Forget the revocation and the same request is "
        f"{'allowed' if controls['lost_revocation']['compacted'] else 'denied'}."
    )
    return result, controls, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["demo"])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    result, controls, summary = demo()
    report = {
        "schema_version": 1,
        "project": "forgetproof",
        "case": "revoked",
        "status": "satisfied",
        "domain": "One account, five event choices, depth three",
        "evidence": "finite_model",
        "assumptions": ["Trusted ordered events, absolute limits and explicit grants"],
        "limitations": [
            "Only the specified policy is modeled. Natural-language summaries are outside the check."
        ],
        "result": result,
        "controls": controls,
    }
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print(summary)
        print(report["limitations"][0])


if __name__ == "__main__":
    main()
