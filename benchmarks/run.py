"""Small local character/latency smoke benchmark (not a semantic evaluation)."""

import json
from time import perf_counter_ns

from promptir import Compiler

CASES = (
    "  Summarize   the text. ",
    "Por favor, resume el texto.",
    "Preserve exactly  two spaces.",
    "Keep this.\n  And this.",
)


def main() -> None:
    compiler = Compiler()
    start = perf_counter_ns()
    results = [compiler.compile(case) for _ in range(1000) for case in CASES]
    elapsed = perf_counter_ns() - start
    print(json.dumps({
        "requests": len(results),
        "characters_saved": sum(r.stats.original_chars - r.stats.compiled_chars for r in results),
        "mean_ns": elapsed / len(results),
        "semantic_quality_measured": False,
    }, indent=2))


if __name__ == "__main__":
    main()
