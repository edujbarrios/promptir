# Roadmap

PromptIR is alpha-stage and Python-first. Keep one implementation and use
editable pip installation while the API evolves.

## Implemented

- Conservative source-preserving compiler with auditable passes.
- Bilingual lexical evidence and opt-in typo correction.
- Candidate validation, literal protection, token budgets and selection.
- Explicit instruction/data segments and advisory numeric conflicts.
- Ordered batch compilation and versioned read-only project builds.
- CLI with compile, analyze, intent, check, select, init, build and doctor.
- Synthetic bilingual regression matrix and cross-platform Python CI.

## Next

- Expand independently authored multilingual and adversarial evaluation cases.
- Improve context-sensitive detection of obligations, negation, scope and entities.
- Introduce cautious, opt-in semantic compression with held-out evaluation.
- Measure real-world downstream quality, latency, memory and token savings.
- Improve integration examples for agents, RAG and model-independent applications.
- Stabilize API and report schemas before any registry publication.

Native Rust and binding experiments are archived in Git history. Do not
maintain separate language implementations unless a future decision explicitly
changes project scope. First alpha publication is planned after registry ownership, Trusted Publisher setup and a TestPyPI rehearsal. See [release checklist](docs/release.md).
