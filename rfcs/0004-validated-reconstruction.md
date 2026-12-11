# RFC 0004: Bounded reconstruction and candidate audit

Status: initial implementation.

Expose heuristic source spans and an exact duplicate projection. Reconstruct mode is opt-in, separate from lexical mode, and preserves original order. Only adjacent identical complete goal-like sentences in restricted prose qualify. Any recognized non-goal evidence, explicit repetition cues or unsupported syntax prevents the transformation. The exact projection is recomputed by the compiler gate before accepting a duplicate-removal pass. Normal token and size gates remain.

Expose an independent audit for arbitrary candidates. The status vocabulary is unchanged, rejected and unverified. There is deliberately no "semantically equivalent" status. A candidate may pass observable checks while changing meaning. The audit is stricter than the exact projection policy and does not authorize arbitrary candidate use.

Future work: richer segmentation and source maps across passes, scoped constraints, contextual equivalence models, held-out human-annotated evaluation.
