# PromptIR

**A local-first Python compiler and validator for natural-language prompts.**

PromptIR conservatively transforms prompts, preserves their original text,
records accepted and rejected edits, and exposes source-grounded linguistic
evidence. It is an auditable component for applications, agents and RAG
pipelines, not a model or a guarantee of semantic equivalence.

Status: **alpha release candidate (0.1.0a3)**. Python 3.10+; no Rust, Cargo, native extension build,
model API, or external runtime service is required by PromptIR itself.

## Install

```sh
git clone https://github.com/edujbarrios/promptir.git
cd promptir
python -m pip install -e .
promptir doctor
```

This editable installation provides the Python library and the `promptir`
terminal command. A virtual environment is recommended. The package uses
`tomli` for TOML project files. For optional exact token counts:

```sh
python -m pip install -e ".[tokens]"
```

The token extra uses tiktoken, which may fetch encoding tables on first use
if they are not cached. It never sends prompts to a model. The project is
not published to PyPI; use the repository installation above. See [release checklist](docs/release.md).

## Python API

```python
from promptir import Compiler

compiler = Compiler(mode="language")
result = compiler.compile("Explica la la estrucutra del proeycto.")
print(result.prompt)
print(result.ir.edits)
print(result.stats)

results = compiler.compile_many([
    "  Summarize   this. ",
    "Resume el documento.",
])
```

Use the default conservative mode for whitespace changes in plain prose.
Experimental mode additionally removes a limited set of polite prefixes;
language mode opts into a small bilingual typo lexicon and adjacent function
word cleanup. Unsupported syntax and likely formatting requirements are
protected. All modes preserve the original source and record accepted and
rejected edits. Use `Compiler(required_literals=["ACME"])` to protect exact
literal counts at every optimization pass. Custom passes can be supplied through `Compiler(passes=...)`.

### Check and select candidates

```python
from promptir import TiktokenCounter, check_candidate, select_candidate

counter = TiktokenCounter("cl100k_base")
source = "Summarize the long report without speculation."
report = check_candidate(
    source, "Summarize report.",
    required_literals=["report"],
)
assert not report.checks_passed

selection = select_candidate(
    source,
    ["Summarize report.", "Summarize report without speculation."],
    counter=counter,
    required_literals=["report"],
    max_tokens=20,
)
print(selection.prompt)
print(selection.selected_report.issues)
```

The validator detects changes to template variables, quoted values, email
addresses, uppercase identifiers, units, comparisons and conditional cues,
in addition to existing evidence. The checks are deliberately incomplete.
The validator checks ordered lexical evidence, exact literal occurrence
counts, empty candidates, token growth and optional absolute budgets.
Selection prefers the smallest passing candidate and preserves the source on
ties or failure. Inspect its report: the original can exceed the requested
budget. Passing observable checks is not proof of semantic equivalence.

### Structured data and intent

```python
from promptir import Segment, compile_segments, inspect_intent

result = compile_segments([
    Segment("instruction", "  Summarize   this. "),
    Segment("data", "Raw  report\n  with indentation."),
])
assert result.output[0].text == "Summarize this."
assert result.output[1].text == "Raw  report\n  with indentation."

intent = inspect_intent("Write at least 100 words and at most 50 words.")
assert intent.possible_word_count_conflict
```

Segments preserve data and boundaries; they are not a prompt-injection
defense. Word-count conflicts are advisory because scope and quotations are
not resolved. The caller controls message serialization and roles.

## CLI

```sh
promptir --version
promptir doctor
promptir compile prompt.txt --mode language --stats
promptir compile prompt.txt --require ACME
promptir analyze prompt.txt
promptir intent prompt.txt
promptir check original.txt candidate.txt --require ACME
promptir select original.txt a.txt b.txt --encoding cl100k_base
```

Compile, analyze and intent also accept UTF-8 stdin. Compile emits the
result without adding a newline; stats go to stderr. Diagnostic commands
emit JSON. Exit 0 means success, 1 means checks failed, 2 means invalid
configuration or input. Token counts exclude chat framing and outputs.

## Project workflow

```sh
promptir init
# Create prompt.txt, then:
promptir build
```

Edit the generated `promptir.toml` to configure multiple files:

```toml
version = 1
mode = "conservative"
# encoding = "cl100k_base"
# max_tokens = 500
fail_on_conflicts = true

[[prompts]]
path = "prompt.txt"
required_literals = ["report"]
```

`promptir build` emits a versioned JSON report containing original and
compiled text, edits, checks and conflict diagnostics. It never overwrites
prompt files; init refuses to overwrite an existing configuration.
All file paths must remain inside the project directory, including after
symlink resolution. Reports contain source text; keep private reports private.
Token budgets require an explicit encoding and the optional token extra.

The equivalent Python API is `init_project(path)` and
`build_project(path)`, returning a typed, immutable report.

## Development

```sh
python -m pip install -e ".[dev,tokens]"
python -m pytest
ruff check .
mypy
python -m build
python benchmarks/evaluate_matrix.py
python benchmarks/evaluate_lexical.py
```

CI verifies editable installation, unit tests, the 1,000-case bilingual
synthetic regression matrix, typing, linting and package build across
Windows, Linux and macOS. These tests are not a downstream quality benchmark
or proof of real-world token savings.

See [architecture](docs/architecture.md), [roadmap](ROADMAP.md) and
[evaluation protocol](benchmarks/README.md).

Earlier Rust experiments and bindings remain available in Git history
([standalone revision](https://github.com/edujbarrios/promptir/tree/166facdfa3c9bfd02b5e7c2945f2275c9918baec)).
They are not part of the current package or development workflow.

Apache License 2.0. See [LICENSE](LICENSE).
