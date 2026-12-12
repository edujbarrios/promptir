"""Measure in-process Python reference versus native extension on the same corpus."""

import argparse
import json
import platform
import statistics
import sys
from time import perf_counter

import promptir_native
from evaluate_matrix import MODES, cases

from promptir import Compiler, TiktokenCounter


def sample(operation, repeats):
    times = []
    for _ in range(repeats):
        start = perf_counter()
        operation()
        times.append(perf_counter() - start)
    return {
        "median_seconds": statistics.median(times),
        "min_seconds": min(times),
        "max_seconds": max(times),
        "samples_seconds": times,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--encoding")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    prompts = [source for _, source, _ in cases()]
    counter = TiktokenCounter(args.encoding) if args.encoding else None
    results = []
    for mode in MODES:
        reference = Compiler(mode=mode, counter=counter)
        native = promptir_native.Compiler(mode=mode, encoding=args.encoding)
        # Warm up both engines and verify text parity outside the timed section.
        expected = [reference.compile(prompt).prompt for prompt in prompts]
        actual = [result["prompt"] for result in native.compile_many(prompts)]
        if actual != expected:
            raise RuntimeError(f"Native/Python output mismatch in {mode}")
        operations = {
            "python_reference": lambda: [reference.compile(prompt) for prompt in prompts],
            "native_single": lambda: [native.compile(prompt) for prompt in prompts],
            "native_batch": lambda: native.compile_many(prompts),
        }
        timings = {name: sample(operation, args.repeats)
                   for name, operation in operations.items()}
        baseline = timings["python_reference"]["median_seconds"]
        results.append({
            "mode": mode,
            "timings": timings,
            "native_single_speedup": baseline / timings["native_single"]["median_seconds"],
            "native_batch_speedup": baseline / timings["native_batch"]["median_seconds"],
        })
    print(json.dumps({
        "corpus": "synthetic-matrix-v1",
        "cases_per_sample": len(prompts),
        "encoding": args.encoding,
        "repeats": args.repeats,
        "python": sys.version,
        "native_version": promptir_native.__version__,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "notes": "In-process full results: Python dataclasses vs native dictionaries; includes conversion overhead, excludes initialization. Not real-world or downstream LLM performance.",
        "results": results,
    }, indent=2))


if __name__ == "__main__":
    main()
