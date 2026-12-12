import pytest

from promptir import Compiler, TiktokenCounter


def test_exact_token_accounting() -> None:
    tiktoken = pytest.importorskip("tiktoken")
    enc = tiktoken.get_encoding("cl100k_base")
    original = "  Summarize   this. "
    result = Compiler(counter=TiktokenCounter("cl100k_base")).compile(original)
    assert result.stats.original_tokens == len(enc.encode_ordinary(original))
    assert result.stats.compiled_tokens == len(enc.encode_ordinary(result.prompt))
    assert result.stats.tokens_saved is not None
    assert result.stats.tokens_saved >= 0
