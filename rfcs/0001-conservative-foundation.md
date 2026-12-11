# RFC 0001: Conservative compiler foundation

Status: proposed in initial implementation.

Start with a pure Python, dependency-free pipeline and an immutable lossless IR. Optional tokenization is an explicit adapter. Default behavior optimizes only simple whitespace in narrowly recognized single-line prose. Tone-changing heuristics require experimental mode. Unsupported inputs are passed through.

Alternatives: LLM-based rewriting by default (rejected for cost, reproducibility and privacy), aggressive regex compression (rejected for semantic risk), Rust first (deferred pending profiling).

Open questions: formal source-span schema, confidence calibration, semantic quality thresholds, and stable package name.
