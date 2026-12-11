# PromptIR

**An open-source compiler for human intent.**

PromptIR is local-first, model-agnostic infrastructure for transforming natural-language prompts into efficient instructions without sacrificing user intent. It is inspired by compiler architecture: a lossless frontend, an intermediate representation, composable optimization passes and measurable acceptance gates.

**Status: pre-alpha (0.1.0.dev0).** This foundation implements conservative whitespace normalization and optional experimental removal of narrow polite prefixes. It does not yet correct spelling, extract intent, validate semantic equivalence, or perform general-purpose semantic compression. No quality, token savings, or latency improvements are claimed without benchmarks.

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

Optimized UTF-8 bytes go to stdout; optional JSON diagnostics go to stderr. No newline is appended. Multiline or unsupported syntax is preserved unchanged. The experimental mode removes a small set of polite prefixes and can alter tone: use explicitly.

## Design

1. Preserve original text in an immutable IR.
2. Abstain when literal formatting or unsupported syntax is detected.
3. Apply independent optimization passes.
4. Reject empty candidates, character growth and measured token growth.
5. Return the result and an audit trail.

These gates are not a proof of semantic equivalence. Natural language can encode meaning in whitespace, politeness and formatting. Do not treat this pre-alpha as a security boundary or use it to automatically rewrite sensitive instructions.

Read [architecture](docs/architecture.md), [roadmap](ROADMAP.md), [evaluation protocol](benchmarks/README.md), and [contributing](CONTRIBUTING.md).

## License

Apache License 2.0. See [LICENSE](LICENSE).
