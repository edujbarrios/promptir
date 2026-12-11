# RFC 0002: Source-grounded evidence

Status: initial implementation.

The schema 1.0 describes partial lexical evidence, not inferred intent. Each record has a kind, rule, exact source slice and half-open Unicode code-point offsets. Stable ordering uses start, end, kind and rule. Overlap is permitted. Empty evidence is not a confidence score.

The acceptance gate rejects a changed ordered evidence signature. Exact literals retain their original text; other cues normalize internal whitespace. The gate can miss changes outside the recognized vocabulary, negation scope, quoted-context distinctions, and paraphrase equivalence. It is not a semantic validator or security boundary.

Keep the source analysis in PromptIR. Candidate analysis is computed separately. No automatic structural rewrite is enabled by this RFC. Future analyzers may add source-grounded relations, explicit uncertainty and independently evaluated semantic policies.