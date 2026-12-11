# Evaluation protocol (planned)

Evaluate the no-op baseline, conservative PromptIR, experimental PromptIR and external tools under identical target-model settings.

Report input tokens by explicit encoding, output tokens, optimizer overhead, end-to-end latency, abstention rate and downstream task quality. Measure correctness and preservation of negation, constraints, quantities, identifiers, quoted literals, language and formatting. Record target model/version, tokenizer, corpus version, settings, hardware and seeds where available.

Use synthetic or licensed prompts and split development from held-out evaluation. Include Spanish and English, code, prose and noisy informal requests. Report negative results and confidence intervals. No token savings or quality claims are made yet.

The initial benchmark is a local microbenchmark, not a semantic or downstream quality test.
