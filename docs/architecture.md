# Architecture

## Native implementation

The Rust crate lives in `src/*.rs`. `compiler` owns the pass pipeline; `semantic` owns evidence extraction; `validation` checks and ranks external candidates; `structured` preserves explicitly labeled data segments; `intent` reports advisory conflicts; `tokenization` defines a pluggable token-count interface and optional BPE implementation. The CLI lives in `src/main.rs`. The project module reads a versioned TOML file and compiles explicitly listed inputs into a JSON report. It checks paths after symlink resolution and never writes input files. The distribution workflow packages the CLI as a standalone executable. Rust offsets are Unicode scalar indices, not byte offsets. The existing corpus is not exhaustive.

## Invariants

- The original source is immutable and always recoverable in the compilation result.
- Unknown syntax is not rewritten by the built-in frontend.
- Default passes are deterministic and require no network inference.
- Token counts must name the encoding; no proxy is labeled as tokens.
- Every attempted change produces a diagnostic with a pass identifier and gate outcome.
- Size gates are not semantic validation. No semantic guarantee is exposed.

## Pipeline

Source -> frontend -> PromptIR -> passes -> acceptance gates -> result.

The current IR represents source, candidate text, protection reason and edit history. The versioned evidence layer adds typed lexical cues with source spans and rule identifiers. Source offsets index Unicode code points, not bytes or UTF-16. Overlapping spans are allowed. The source analysis is immutable; candidate analysis is recomputed for the evidence-preservation gate. Future work resolves scope, typed goals, constraints, entities and references without inventing user intent.

The frontend uses an intentionally restrictive prose whitelist and literal-keyword heuristics. It may miss implicit formatting requirements or abstain on harmless inputs. New passes must include adversarial regression examples. Third-party passes are trusted Rust code, not sandboxed.

## Future boundaries

Keep provider adapters and model-backed analysis optional. The Rust core has native regression checks. Profiling on representative workloads, a stable serialization contract, and downstream evaluations remain future work. No remote service or hosted dependency is required for the baseline.

## Stability

Pre-alpha APIs may change. Document breaking changes, prefer additive IR evolution, and stabilize public APIs only after evaluation. Avoid a premature plugin ABI.

## Lexical policy

Language mode is explicitly opt-in. It uses a finite bilingual dictionary and adjacent function-word collapse; no language detection or contextual spell correction is claimed. The frontend permits unindented plain multiline prose, preserving line separators, and rejects unsupported syntax or formatting cues. Only the exact built-in spelling pass in language mode may accept equal character length or growth bounded by max(2, floor(previous_length / 10)). All other passes retain the strict size gate. Token growth, when measured, and changed evidence remain grounds for rejection. The spelling allowance prioritizes clarity over character count without assuming semantic equivalence.
