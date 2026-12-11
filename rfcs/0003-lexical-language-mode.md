# RFC 0003: Opt-in lexical language mode

Status: initial implementation.

The default mode remains unchanged. Language mode enables three independent passes: whitespace normalization, explicit typo replacements, and adjacent repeated function-word collapse. It accepts plain unindented multiline prose while abstaining on unsupported syntax and formatting cues. It is not a grammar checker, language identifier or contextual spelling model.

The spelling pass may grow text by at most max(2, floor(previous_length / 10)) characters. Other passes require character reduction. All passes retain evidence and optional token-count gates. No pass may claim semantic equivalence. Repeated words may be meaningful emphasis; opt-in is required.

Future work: source-span edit diagnostics, context-aware candidates, segmentation, semantic comparison and a held-out corpus. The 24 synthetic fixtures are development regressions only.
