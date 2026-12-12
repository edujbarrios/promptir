# Evaluation protocol

`python benchmarks/evaluate_matrix.py` runs 1,000 deterministic synthetic
bilingual prompts across conservative, experimental and language modes.
It reports exact policy mismatches, candidate gate failures, protected inputs,
character savings and elapsed time. The untokenized run is a CI regression
gate. Add `--encoding cl100k_base` after installing the token extra to
measure prompt-text tokens explicitly; tokenizer-driven abstention can change
expected transformations.

`python benchmarks/evaluate_lexical.py` reports results for the independent
24-case curated lexical fixture in `corpus/lexical-v1.jsonl`.
These tests verify implementation policy, not preservation of full meaning.
The synthetic matrix's combinatorial variants are correlated and are not
representative production traffic. No claim about end-to-end LLM quality,
latency or savings follows from these benchmarks.

The old Rust comparison was an experiment against a previous revision,
retained in Git history but not a current performance claim.

## Candidate validation corpus

`python benchmarks/evaluate_candidates.py` checks 24 manually authored cases,
including meaning-changing edits that the current lexical policy misses.
The report distinguishes regression mismatches from known false accepts and
false rejects against the author's example labels. A zero policy mismatch
count does not mean semantic equivalence; the fixture is small and deliberately
contains blind spots. No LLM output is evaluated.
