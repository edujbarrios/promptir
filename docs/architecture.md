# Architecture

PromptIR is a single Python package, distributed through the standard Python
build backend. No Rust toolchain or separate executable download is required.
The CLI is a thin entry point over the same public Python API.

## Components

- `frontend.py`: conservative protection and abstention policy.
- `compiler.py`, `ir.py`, `passes.py`: immutable source IR, pass pipeline,
  acceptance gates and audit trail.
- `semantic.py`: versioned, partial lexical evidence, with original Unicode
  code-point offsets.
- `language.py`: curated bilingual correction rules.
- `validation.py`: external candidate checks, literal counts, budget and
  deterministic selection.
- `structured.py`: explicit instruction/data boundaries.
- `intent.py`: advisory word-bound diagnostics.
- `tokenization.py`: pluggable token counter, optional named tiktoken encoding.
- `project.py`: versioned TOML configuration and read-only batch build.
- `cli.py`: UTF-8 streams and machine-readable diagnostics.

## Invariants

Keep original source intact. Reject empty, evidence-changing or token-growing
rewrites; only the curated lexical pass has a bounded character-growth
allowance. Preserve protected input exactly. Source evidence offsets refer to
the original text, not the compiled candidate. Explicit data segments are not
optimized. Token counts are unknown without a counter.

Project builds validate relative paths after canonicalization, reject duplicate
files and unknown configuration fields, and do not write source files.
Reports may contain sensitive input. Path checks are not a sandbox for
concurrent hostile filesystem changes.

## Limits

Lexical evidence is partial. An unchanged signature can still conceal a meaning
change. Scope, references and conditional semantics are not fully resolved.
Neither validation nor segmentation is a security guarantee. Real-world
downstream evaluation is required before claiming semantic compression.
