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
