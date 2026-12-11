"""Deterministic corpus regression report, not downstream semantic evaluation."""

import argparse
import json
from pathlib import Path
from time import perf_counter_ns

from promptir import Compiler, TiktokenCounter

CORPUS = Path(__file__).parent / "corpus" / "lexical-v1.jsonl"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--encoding")
    args = parser.parse_args()
    cases = [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines()]
    counter = TiktokenCounter(args.encoding) if args.encoding else None
    if counter:
        counter.count("warmup")
    compiler = Compiler(mode="language", counter=counter)
    records = []
    for case in cases:
        start = perf_counter_ns()
        result = compiler.compile(case["source"])
        elapsed = perf_counter_ns() - start
        records.append({
            "id": case["id"],
            "language": case["language"],
            "expected_match": result.prompt == case["expected"],
            "changed": result.prompt != result.ir.source,
            "protected": result.ir.protected_reason is not None,
            "characters_saved": result.stats.original_chars - result.stats.compiled_chars,
            "tokens_saved": result.stats.tokens_saved,
            "elapsed_ns": elapsed,
        })
    print(json.dumps({
        "corpus": "lexical-v1",
        "cases": len(records),
        "exact_matches": sum(r["expected_match"] for r in records),
        "encoding": args.encoding,
        "downstream_quality_measured": False,
        "records": records,
    }, indent=2))


if __name__ == "__main__":
    main()
