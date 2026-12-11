# Architecture

## Invariants

- The original source is immutable and always recoverable in the Python result.
- Unknown syntax is not rewritten by the built-in frontend.
- Default passes are deterministic and require no network inference.
- Token counts must name the encoding; no proxy is labeled as tokens.
- Every attempted change produces a diagnostic with a pass identifier and gate outcome.
- Size gates are not semantic validation. No semantic guarantee is exposed.

## Pipeline

Source -> frontend -> PromptIR -> passes -> acceptance gates -> result.

The current IR represents source, candidate text, protection reason and edit history. A future version will introduce typed goals, constraints, entities, references, provenance and ambiguity without inventing user intent. Preserve offsets and source spans before adding semantic rewriting.

The frontend uses an intentionally restrictive prose whitelist and literal-keyword heuristics. It may miss implicit formatting requirements or abstain on harmless inputs. New passes must include adversarial regression examples. Third-party passes are trusted Python code, not sandboxed.

## Future boundaries

Keep provider adapters and model-backed analysis optional. A native Rust core should be introduced only after profiling and with cross-language conformance fixtures, an explicit serialization schema, and stable Python/CLI contracts. No remote service or hosted dependency is required for the baseline.

## Stability

Pre-alpha APIs may change. Document breaking changes, prefer additive IR evolution, and stabilize public APIs only after evaluation. Avoid a premature plugin ABI.
