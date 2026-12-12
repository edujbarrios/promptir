"""Hand-authored candidate checks, including known lexical blind spots."""

import json
from pathlib import Path

from promptir import check_candidate

CORPUS = Path(__file__).parent / "corpus" / "candidate-v1.jsonl"


def main() -> int:
    cases = [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines()]
    policy_mismatches = 0
    harmful_accepted = 0
    acceptable_rejected = 0
    for case in cases:
        passed = check_candidate(case["source"], case["candidate"]).checks_passed
        policy_mismatches += passed != case["expected_checks_passed"]
        harmful_accepted += passed and not case["meaning_preserved"]
        acceptable_rejected += not passed and case["meaning_preserved"]
    print(json.dumps({
        "corpus": "candidate-v1", "cases": len(cases),
        "policy_mismatches": policy_mismatches,
        "meaning_changing_candidates_accepted": harmful_accepted,
        "meaning_preserving_candidates_rejected": acceptable_rejected,
        "downstream_quality_measured": False,
    }, indent=2))
    return int(policy_mismatches != 0)


if __name__ == "__main__":
    raise SystemExit(main())
