# Roadmap

The project prioritizes semantic fidelity, clarity, then compression.

- [x] Lossless source IR, basic passes, conservative abstention and audit trail.
- [x] Python API, CLI and optional tokenizer.
- [x] Add external candidate checks, caller-protected literal counts and token budgets.
- [x] Add caller-labeled instruction/data segments and advisory word-count conflict detection.
- [x] Add a deterministic 1,000-case bilingual synthetic regression matrix to CI.
- [ ] Establish multilingual evaluation corpus and reproducible downstream quality baselines.
- [x] Add versioned source-grounded evidence with action, constraint, negation, literal, quantity and ambiguity cues.
- [ ] Resolve cue scope, semantic relations, actual goals and constraints, and calibrated abstention.
- [x] Add opt-in curated typo correction and adjacent function-word deduplication.
- [ ] Implement contextual spelling correction, instruction segmentation and semantic redundancy detection.
- [ ] Evaluate local small-model rewriting, net cost, latency and semantic retention.
- [ ] Compare against no-op, normalization and external compression baselines.
- [ ] Decide native Rust scope based on profiling; add conformance tests.
- [ ] Establish package naming, releases, compatibility policy and contributor governance.

Milestones are design goals, not delivery promises. No performance claim is accepted without reproducible evidence.
