# Roadmap

PromptIR is a standalone Rust tool. Priorities: semantic fidelity, clarity,
then compression.

- [x] Lossless source IR, pass pipeline, conservative abstention and audit trail.
- [x] Native Rust library, CLI and optional explicit BPE token accounting.
- [x] External candidate checks, caller-protected literal counts and token budgets.
- [x] Candidate selection with original fallback and diagnostics.
- [x] Instruction/data segments and advisory word-count conflict detection.
- [x] Versioned bilingual evidence and opt-in curated lexical corrections.
- [x] Native synthetic 1,000-case bilingual matrix and 24-case lexical corpus.
- [x] Rust-only source tree, native project configuration and build reports.
- [x] Distribution workflow for portable archives and checksums.
- [ ] Publish a tagged pre-release and verify downloaded archives on clean machines.
- [ ] Extend project-level validation, structured intent and safe contextual rewriting.
- [ ] Resolve cue scope, semantic relations and calibrated abstention.
- [ ] Establish multilingual held-out corpus and downstream quality baselines.
- [ ] Evaluate compression against external tools and real workloads.
- [ ] Stabilize the Rust API, project schema and distribution compatibility.
- [ ] Evaluate OS-native installers and package manager integration.

Milestones are design goals, not delivery promises. No performance or semantic
claim is accepted without reproducible evidence.
