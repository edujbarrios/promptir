# PromptIR

**A standalone, local-first compiler and validator for human intent.**

PromptIR is local-first, model-agnostic infrastructure for checking and
transforming natural-language prompts. It preserves the original source,
records accepted and rejected passes, and exposes lexical evidence and explicit
token budgets. It does not infer full intent or guarantee semantic equivalence.

**Status: pre-alpha.** PromptIR is written entirely in Rust and distributed as
a native command-line application and Rust crate. No Python, Node.js, model
API, or runtime service is required. Lexical checks are not a proof of semantic
equivalence.

## Install

### Standalone executable (no Rust toolchain required)

The distribution workflow builds ZIP archives for its Linux, Windows and macOS
runner targets. Download the matching OS and architecture archive and its
SHA-256 checksum from [Releases](https://github.com/edujbarrios/promptir/releases)
when a version has been published, or from the successful
[Actions run](https://github.com/edujbarrios/promptir/actions) artifacts
(GitHub sign-in may be required; artifacts expire). Unzip the archive first
if the Actions download contains an inner ZIP.

Verify the archive against the adjacent checksum before extracting it. On Linux
use `sha256sum -c promptir-<version>-<target>.zip.sha256`; on macOS use
`shasum -a 256 -c promptir-<version>-<target>.zip.sha256`; on Windows use
`Get-FileHash .\promptir-<version>-<target>.zip -Algorithm SHA256` and compare
its hash with the checksum file. Checksums are integrity checks, not signatures.

On Linux/macOS, from the extracted directory:

```sh
mkdir -p "$HOME/.local/bin"
install -m 755 promptir "$HOME/.local/bin/promptir"
export PATH="$HOME/.local/bin:$PATH"
promptir doctor
```

Add the PATH setting to your shell configuration for subsequent sessions.
Linux binaries currently target the runner's GNU/Linux architecture and
require a compatible system C library; macOS targets require a compatible OS.
No universal, musl, MSI or notarized package is promised.

On Windows (PowerShell), from the extracted directory:

```powershell
$dir = Join-Path $HOME ".promptir\bin"
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item .\promptir.exe (Join-Path $dir "promptir.exe")
$env:Path = "$dir;$env:Path"
promptir doctor
```

Add that directory to your user PATH to make it permanent. No administrator
privileges are needed for these per-user installs.

### Build from source

With current stable Rust installed:

```sh
cargo install --git https://github.com/edujbarrios/promptir.git --branch main
promptir --version
```

The crate is not published to crates.io. To build without optional BPE support,
add `--no-default-features`. Source installation requires a Rust toolchain
and dependencies; the prebuilt executable does not.

## CLI

```sh
printf '  Summarize   the report.  ' | promptir compile --stats
printf 'Explain teh teh strucutre.' | promptir compile --mode language
promptir analyze prompt.txt
promptir intent prompt.txt
promptir check original.txt candidate.txt --require ACME
promptir check original.txt candidate.txt --encoding cl100k_base --max-tokens 500
promptir select original.txt candidate1.txt candidate2.txt --encoding cl100k_base
promptir doctor
```

Compile emits UTF-8 prompt bytes to stdout without appending a newline; stats
go to stderr. Analyze, intent and check emit JSON. Check exits 0 when checks
pass, 1 when checks fail and 2 for invalid inputs or configuration. The
tokenizer is explicitly selected; prompt-text counts exclude chat framing,
outputs and reasoning tokens. Without an encoding, counts are unknown.

## Project workflow

Create a directory for your prompts and initialize a project:

```sh
mkdir prompts
cd prompts
promptir init
printf '  Summarize   the report.  ' > prompt.txt
promptir build
```

The generated `promptir.toml` can be edited to define shared policy:

```toml
version = 1
mode = "conservative"
encoding = "cl100k_base"
max_tokens = 500
fail_on_conflicts = true

[[prompts]]
path = "prompt.txt"
required_literals = ["report"]

[[prompts]]
path = "review.txt"
required_literals = []
```

Create the listed files, then use `promptir build` (or
`promptir build path/to/promptir.toml`). The output is a versioned JSON report
with per-file compiled text, source, edits, token counts, literal checks and
intent warnings. To save it, use `promptir build > report.json`. The report
contains the original prompts; do not publish it if they are private.
Exit status 0 means all configured observable checks passed, 1 means checks
failed, and 2 means invalid configuration or input. Paths are explicit,
relative to the project file, and checked to remain within its directory.
Build does not modify input files. Init refuses to overwrite a config.
An invalid candidate is reported as failed, not silently treated as valid.
The conflict policy is advisory by default and becomes a failing check only
when explicitly enabled. Token limits require a named encoding.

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
Rust uses Unicode scalar offsets and regex Unicode tables. The regression
corpus is not an exhaustive proof of equivalence.

## Development

```sh
cargo test --all-features
cargo test --no-default-features
cargo build --release
cargo run --release --example benchmark
```

The native tests include the 1,000-case bilingual synthetic regression matrix
and the 24-case lexical corpus. See [architecture](docs/architecture.md),
[roadmap](ROADMAP.md), [evaluation protocol](benchmarks/README.md) and
[distribution guide](docs/distribution.md).

Previous implementations and bindings are preserved in Git history at
[the pre-standalone revision](https://github.com/edujbarrios/promptir/tree/e2adde87a59e577215618cf9d3242914e050edce).
They are no longer part of the active source tree or CI.

## License

Apache License 2.0. See [LICENSE](LICENSE).
