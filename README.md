# PromptIR

**An open-source compiler for human intent, now with a native Rust core.**

PromptIR is local-first, model-agnostic infrastructure for checking and
transforming natural-language prompts. It preserves the original source,
records accepted and rejected passes, and exposes lexical evidence and explicit
token budgets. It does not infer full intent or guarantee semantic equivalence.

**Status: pre-alpha.** Rust is the native implementation under development.
The existing Python package remains available as a reference and compatibility
path during migration. The native and Python APIs are not source-compatible.
No performance advantage or downstream quality improvement is claimed without
measurements.

## Build and install

Rust 1.80 or newer for the core language features; use current stable Rust to
build the dependency graph.

```sh
git clone https://github.com/edujbarrios/promptir.git
cd promptir
cargo build --release
cargo install --path .
```

The crate name has not been published or reserved on crates.io. The Python
package name is likewise not published; install from this repository only.
To omit the optional BPE tokenization dependency, build with
`cargo build --release --no-default-features`.

## CLI

```sh
printf '  Summarize   the report.  ' | promptir compile --stats
printf 'Explain teh teh strucutre.' | promptir compile --mode language
promptir analyze prompt.txt
promptir intent prompt.txt
promptir check original.txt candidate.txt --require ACME
promptir check original.txt candidate.txt --encoding cl100k_base --max-tokens 500
```

Compile emits UTF-8 prompt bytes to stdout without appending a newline; stats
go to stderr. Analyze, intent and check emit JSON. Check exits 0 when checks
pass, 1 when checks fail and 2 for invalid inputs or configuration. The
tokenizer is explicitly selected; prompt-text counts exclude chat framing,
outputs and reasoning tokens. Without an encoding, counts are unknown.

## Rust API

```rust
use promptir::{Compiler, Mode, Segment, SegmentKind, compile_segments, inspect_intent};

let compiler = Compiler::new(Mode::Conservative);
let result = compiler.compile("  Summarize   the text.  ");
assert_eq!(result.prompt(), "Summarize the text.");
assert_eq!(result.ir.source, "  Summarize   the text.  ");

let segments = [
    Segment::new(SegmentKind::Instruction, "  Summarize   this. "),
    Segment::new(SegmentKind::Data, "Raw  data"),
];
let result = compile_segments(&segments, &compiler);
assert_eq!(result.output().nth(1).unwrap().text, "Raw  data");
assert!(inspect_intent("Write at least 100 words and at most 50 words.")
    .possible_word_count_conflict);
```

### Check and select external candidates

```rust
use promptir::{check_candidate, select_candidate, TiktokenCounter};

let counter = TiktokenCounter::new("cl100k_base").unwrap();
let report = check_candidate(
    "Summarize the report for ACME without speculation.",
    "Summarize the report for ACME.",
    &["ACME"], Some(&counter), None,
).unwrap();
assert!(!report.checks_passed());

let selection = select_candidate(
    "Summarize the long report without speculation.",
    &["Summarize report.", "Summarize report without speculation."],
    &counter, &["report"], None,
).unwrap();
println!("{}", selection.prompt);
```

The checker rejects empty candidates, changed ordered evidence, changed counts
of caller-protected literal substrings, token growth and optional budget
violations. Selection prefers strictly smaller checked candidates and falls
back to the original, even when the budget is infeasible. Inspect the selected
report. These checks are **not a proof of semantic equivalence** or a security
boundary. Segment labels do not prevent prompt injection, and word-bound
conflicts are advisory because scope and quotations are not resolved.

## Modes and limitations

- Conservative: ASCII-space normalization in plain single-line prose.
- Experimental: additionally removes a narrow set of polite prefixes.
- Language: opt-in bilingual curated typo correction and adjacent function-word
  collapse; not contextual or general-purpose spelling correction.

All modes abstain on unsupported syntax and likely formatting requirements.
Rust uses Unicode scalar offsets and regex Unicode tables; obscure Unicode
boundary cases may differ from Python. The conformance corpus is not an
exhaustive proof of equivalence.

## Native Python bindings

Python applications can call the Rust engine directly via the separately
installable pre-alpha extension. There is no subprocess or duplicate engine:

```sh
python -m pip install ./bindings/python
```

```python
from promptir_native import Compiler

engine = Compiler(mode="language", encoding="cl100k_base")
result = engine.compile("Explain teh teh strucutre.")
print(result["prompt"])
print(result["stats"]["tokens_saved"])

results = engine.compile_many(["  Summarize   this. ", "Resume el documento."])
report = engine.check_candidate(
    "Summarize without speculation.", "Summarize."
)
assert not report["checks_passed"]
```

The extension returns dictionaries rather than the old Python dataclasses and
is **not** a drop-in replacement for the reference package. It also exposes
`analyze`, `inspect_intent`, `compile_segments` and `select_candidate`.
The compiler stores the optional tokenizer, releases the GIL during native
operations, and preserves batch order. Batch calls currently process items
sequentially and collect all reports in memory. Build from source requires
Rust and maturin (installed by pip); the package is not published to PyPI.

`promptir_native` is separate from the retained `promptir` reference module.
See [native binding tests](bindings/python/tests/test_native.py).

## Development

```sh
cargo test --all-features
cargo test --no-default-features
cargo build --release
python -m pip install -e '.[tokens]'
python benchmarks/compare_native.py target/debug/promptir
```

Native tests include the 1,000-case bilingual synthetic regression matrix.
The Python reference and comparison script check representative native output,
diagnostics and token counts. See [Python reference](docs/python-reference.md),
[architecture](docs/architecture.md), [roadmap](ROADMAP.md) and
[evaluation protocol](benchmarks/README.md). Python is not needed to run the
native CLI or library.

## License

Apache License 2.0. See [LICENSE](LICENSE).
