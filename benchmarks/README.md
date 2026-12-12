# Evaluation protocol (planned)

Evaluate the no-op baseline, conservative PromptIR, experimental PromptIR and external tools under identical target-model settings.

Report input tokens by explicit encoding, output tokens, optimizer overhead, end-to-end latency, abstention rate and downstream task quality. Measure correctness and preservation of negation, constraints, quantities, identifiers, quoted literals, language and formatting. Record target model/version, tokenizer, corpus version, settings, hardware and seeds where available.

Use synthetic or licensed prompts and split development from held-out evaluation. Include Spanish and English, code, prose and noisy informal requests. Report negative results and confidence intervals. No token savings or quality claims are made yet.

The initial benchmark is a local microbenchmark, not a semantic or downstream quality test.

## Lexical v1 regression corpus

The synthetic English/Spanish corpus in `corpus/lexical-v1.jsonl` contains 24 hand-authored cases, including unchanged and protected inputs. It is a development regression set, not a held-out evaluation or evidence of semantic fidelity. No private user prompts are included. Run:

```sh
python benchmarks/evaluate_lexical.py
python benchmarks/evaluate_lexical.py --encoding cl100k_base
```

Exact-match targets describe the untokenized policy; a named tokenizer can legitimately reject a target that increases tokens. Reports retain this distinction. Latency is local single-call timing, not an end-to-end LLM metric.

## Synthetic regression matrix v1

Run `python benchmarks/evaluate_matrix.py` for 1,000 deterministic cases
(10 templates × 10 objects × 10 contexts), evaluated in all three modes.
The no-op reference is the original source for character and token accounting.
The script reports exact policy mismatches, protected inputs, rejected passes,
changed prompts, character savings, candidate gate failures and local elapsed
time. Add `--encoding cl100k_base` for named-encoding token accounting.
The default untokenized run is a CI regression gate. A tokenizer may reject
individual passes, so tokenized exact-match differences require inspection.

This generated matrix is not a representative sample of real-world traffic,
a held-out semantic evaluation or a downstream model benchmark. Its
combinatorial variants are correlated and should not be treated as 1,000
independent measurements of semantic quality.

## Native Rust conformance

`cargo test --all-features` runs the native 1,000-case matrix in all three modes. `cargo test --no-default-features` repeats the native suite without BPE. The Python reference comparison (`python benchmarks/compare_native.py target/debug/promptir`) compares output bytes, JSON diagnostics, Unicode spans and token counts on representative cases. These are regression and compatibility checks, not evidence that Rust is faster or that a model preserves intent.

## In-process native/Python performance

Install both packages from source (`python -m pip install -e '.[tokens]'` and `python -m pip install ./bindings/python`). Run `python benchmarks/compare_performance.py --repeats 5` and optionally add `--encoding cl100k_base`. The harness checks output parity before timing and reports five repeated samples per mode, single native calls and native batch calls. This measures complete in-process result creation, including dictionary conversion, not raw Rust loop speed; initialization is excluded. Synthetic prompts are correlated, and hosted CI timings may fluctuate. No claim about end-to-end LLM latency, memory use or production savings follows from this microbenchmark.
