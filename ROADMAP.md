# Roadmap

The project prioritizes semantic fidelity, clarity, then compression.

- [x] Lossless source IR, basic passes, conservative abstention and audit trail.
- [x] Python API, CLI and optional tokenizer.
- [ ] Establish multilingual evaluation corpus and reproducible downstream quality baselines.
- [x] Add versioned source-grounded evidence with action, constraint, negation, literal, quantity and ambiguity cues.
- [ ] Resolve cue scope, semantic relations, actual goals and constraints, and calibrated abstention.
- [x] Add opt-in curated typo correction and adjacent function-word deduplication.
- [x] Add source-span segmentation, opt-in exact duplicate instruction reconstruction and independent candidate audit.
- [ ] Implement contextual spelling correction, semantic segmentation and paraphrase redundancy detection.
- [ ] Evaluate local small-model rewriting, net cost, latency and semantic retention.
- [ ] Compare against no-op, normalization and external compression baselines.
- [ ] Decide native Rust scope based on profiling; add conformance tests.
- [ ] Establish package naming, releases, compatibility policy and contributor governance.

Milestones are design goals, not delivery promises. No performance claim is accepted without reproducible evidence.
