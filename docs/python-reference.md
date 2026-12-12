# PromptIR — Python reference implementation

**An open-source compiler for human intent.**

PromptIR is local-first, model-agnostic infrastructure for transforming natural-language prompts into efficient instructions without sacrificing user intent. It is inspired by compiler architecture: a lossless frontend, an intermediate representation, composable optimization passes and measurable acceptance gates.

**Status: pre-alpha (0.1.0.dev0).** This foundation implements conservative whitespace normalization and optional experimental removal of narrow polite prefixes. A versioned evidence layer detects explicit action, constraint, negation, literal, numeric and ambiguity cues in English and Spanish. An opt-in language mode applies a small curated typo lexicon and adjacent function-word deduplication to plain prose. It does not yet perform contextual spelling correction, infer full intent, validate semantic equivalence, or perform general-purpose semantic compression. No quality, token savings, or latency improvements are claimed without benchmarks.

## Install from source

Requires Python 3.10 or later. No mandatory runtime dependencies.

```sh
git clone https://github.com/edujbarrios/promptir.git
cd promptir
python -m pip install -e .
```

The PyPI name has not been reserved or published. Install from this repository, not an unrelated package with the same name.

## Python API

```python
from promptir import Compiler

result = Compiler().compile("  Summarize   the text.  ")
assert result.prompt == "Summarize the text."
print(result.stats)
print(result.ir.edits)
```

Optional exact token accounting for a named encoding:

```sh
python -m pip install -e '.[tokens]'
```

```python
from promptir import Compiler, TiktokenCounter

compiler = Compiler(counter=TiktokenCounter("cl100k_base"))
result = compiler.compile("  Summarize   the text.  ")
print(result.stats.tokens_saved)
```

Counts are for prompt text only, not chat framing, output or reasoning tokens. Without a tokenizer, token counts are unknown, not estimated. The first tiktoken use may download encoding data; the compiler itself never sends prompts to a service.

## CLI

```sh
printf '  Summarize   the text.  ' | promptir compile --stats
promptir compile prompt.txt --encoding cl100k_base --stats
```

Optimized UTF-8 bytes go to stdout; optional JSON diagnostics go to stderr. No newline is appended. Multiline input is preserved in conservative and experimental modes; language mode permits unindented plain prose while preserving line breaks. Unsupported syntax is preserved unchanged. The experimental mode removes a small set of polite prefixes and can alter tone: use explicitly.

## Opt-in language mode

```python
compiler = Compiler(mode="language")
result = compiler.compile("Explica la la estrucutra del proeycto.")
assert result.prompt == "Explica la estructura del proyecto."
```

```sh
printf 'Explain teh teh strucutre.' | promptir compile --mode language --stats
```

This mode is experimental in maturity: dictionary replacements are not contextual, repeated function words may be intentional, and the bilingual lexicon does not perform language identification. Unknown words and uppercase identifiers remain untouched by the spelling pass. The entire input is left unchanged when unsupported syntax, indentation or literal-formatting cues are detected. The typo pass can accept equal length or bounded character growth; an explicit tokenizer still rejects token growth. Do not use this mode for sensitive or exact wording.

## Inspect semantic evidence

```python
analysis = Compiler().analyze("Resume el texto sin inventar datos.")
for evidence in analysis.evidence:
    print(evidence.kind, evidence.text, evidence.start, evidence.end)
```

```sh
printf 'Summarize without speculation.' | promptir analyze
```

The versioned analysis contains exact source slices, Unicode code-point offsets, rule identifiers and partial coverage. Cues can overlap and may occur inside quotations or context rather than actionable instructions. Missing evidence does not establish safety. Analysis does not call an LLM or rewrite input. The original source analysis is available on `result.ir.analysis`.

## Check a candidate from another optimizer

PromptIR can also check an externally generated candidate without rewriting it or
calling a model. Use explicit literals for application-specific invariants:

```python
from promptir import check_candidate

report = check_candidate(
    "Summarize the report for ACME without speculation.",
    "Summarize the report for ACME.",
    required_literals=["ACME"],
)
assert not report.checks_passed
print(report.issues)
```

The checker rejects empty candidates, changed ordered linguistic evidence, and
changed occurrence counts of required case-sensitive substrings. With an explicit
token counter, it also rejects token growth; an optional absolute budget requires
a counter. Required literals must be nonempty and present in the source.
Counts are non-overlapping; literal ordering and meaning are not checked.

```sh
promptir check original.txt candidate.txt --require ACME
promptir check original.txt candidate.txt --encoding cl100k_base --max-tokens 500
```

The CLI emits a JSON report. Exit codes: 0 = checks passed, 1 = checks failed,
2 = invalid configuration or input error. Without a tokenizer, token counts
are unknown. **Passing these checks does not prove semantic equivalence**:
e.g. changing "Summarize cats." to "Summarize dogs." can pass unless an explicit
literal protects "cats". Use downstream task evaluations for quality assurance.
The checker is not a security boundary.

### Select the smallest checked candidate

```python
from promptir import select_candidate, TiktokenCounter

selection = select_candidate(
    "Summarize the long report without speculation.",
    ["Summarize report.", "Summarize report without speculation."],
    counter=TiktokenCounter("cl100k_base"),
    required_literals=["report"],
)
print(selection.prompt)
print(selection.selected_report.issues)
```

The selector keeps the original on ties or when no candidate passes. It chooses
only strictly smaller token counts, preserving the original as a fallback even
if the requested budget cannot be met. Inspect the selected report before
sending the result downstream. Candidate generation is the caller's job.

## Structured prompts and intent diagnostics

For RAG, agent workflows and templated prompts, explicitly separate instructions
from opaque data. The compiler preserves data segments byte-for-byte at the
UTF-8 text level and retains segment order and boundaries.

```python
from promptir import Segment, compile_segments, inspect_intent

result = compile_segments([
    Segment("instruction", "  Summarize   the report. "),
    Segment("data", "Raw  report\n  with indentation."),
])
assert result.output[0].text == "Summarize the report."
assert result.output[1].text == "Raw  report\n  with indentation."

intent = inspect_intent("Write at least 100 words and at most 50 words.")
assert intent.possible_word_count_conflict
```

The caller controls message roles, separators and serialization. Do not infer
chat token counts by adding per-segment counts. Segment labels are not a
prompt-injection defense. Word-bound diagnostics are source-grounded warnings:
different deliverables may legitimately have different word limits. Quotation,
scope and conditional instructions are not resolved.

## Design

1. Preserve original text in an immutable IR.
2. Abstain when literal formatting or unsupported syntax is detected.
3. Apply independent optimization passes.
4. Reject empty candidates, changes to detected evidence and measured token growth. Ordinary passes must reduce characters; the opt-in spelling pass has a bounded character growth allowance.
5. Return the result and an audit trail.

These gates are not a proof of semantic equivalence. Natural language can encode meaning in whitespace, politeness and formatting. Do not treat this pre-alpha as a security boundary or use it to automatically rewrite sensitive instructions.

Read [architecture](architecture.md), [roadmap](../ROADMAP.md), [evaluation protocol](../benchmarks/README.md), and [contributing](../CONTRIBUTING.md).

## License

Apache License 2.0. See [LICENSE](../LICENSE).
