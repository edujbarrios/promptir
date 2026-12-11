# Contributing

Create a branch and open a pull request. Discuss significant changes to IR, public API, semantics or dependencies in an issue before implementation.

```sh
python -m pip install -e '.[dev,tokens]'
python -m pytest
ruff check .
mypy
python -m build
```

Add regression tests for new passes, including negation, exact literals, multilingual inputs and unchanged outputs. Do not commit private prompts or credentials. Use synthetic or appropriately licensed evaluation data. Include failure cases and baseline comparisons in performance reports.

Keep dependencies optional when possible, code reviewable and public behavior documented. Contributions are licensed under Apache-2.0.
