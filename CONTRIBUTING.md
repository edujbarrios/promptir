# Contributing

PromptIR is a pure Python project (Python 3.10+). Install from a local checkout:

```sh
python -m pip install -e ".[dev,tokens]"
python -m pytest
ruff check .
mypy
python -m build
python benchmarks/evaluate_matrix.py
```

Add regression tests for changed behavior, preserve original source and Unicode
offsets, and document the limitations of lexical heuristics. Avoid claims of
semantic equivalence or production savings without downstream evidence.
Keep core code local and deterministic. Do not add a separate runtime or native
toolchain. The optional tokenizer is explicitly configured by callers.
