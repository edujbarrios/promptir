import pytest

from promptir import Compiler


@pytest.mark.parametrize("source,expected", [
    ("  Summarize   this text.  ", "Summarize this text."),
    ("  Resume   el texto. ", "Resume el texto."),
    ("Already clear.", "Already clear."),
    ("", ""),
    ("   ", "   "),
])
def test_conservative(source: str, expected: str) -> None:
    result = Compiler().compile(source)
    assert result.prompt == expected
    assert result.ir.source == source
    assert result.stats.original_chars == len(source)
    assert result.stats.compiled_chars == len(expected)
    assert result.stats.tokens_saved is None


@pytest.mark.parametrize("source", [
    "Return exactly  two spaces.",
    "Devuelve literalmente  este texto.",
    "Do not change  whitespace.",
    'Return "a  b".',
    "Use `a  b`.",
    "print(  x  )",
    "Line one\r\n  Line two",
    "Use  42 items.",
    "https://example.com/a",
    "No  cambies el formato.",
    "Unicode\u0301  combining mark",
])
def test_protected(source: str) -> None:
    result = Compiler(mode="experimental").compile(source)
    assert result.prompt == source
    assert result.ir.protected_reason is not None


def test_experimental_is_opt_in() -> None:
    source = "Could you please summarize the text."
    assert Compiler().compile(source).prompt == source
    result = Compiler(mode="experimental").compile(source)
    assert result.prompt == "summarize the text."
    assert result.ir.edits[0].accepted


def test_spanish_prefix() -> None:
    assert Compiler(mode="experimental").compile(
        "Por favor, resume el texto."
    ).prompt == "resume el texto."


def test_token_gate() -> None:
    class Counter:
        name = "test-counter"

        def count(self, text: str) -> int:
            return 10 if "  " in text else 20

    result = Compiler(counter=Counter()).compile("One  thing.")
    assert result.prompt == "One  thing."
    assert result.stats.tokens_saved == 0
    assert not result.ir.edits[0].accepted


def test_custom_pass_cannot_return_empty() -> None:
    class Empty:
        name = "empty"

        def apply(self, text: str) -> str:
            return ""

    result = Compiler(passes=[Empty()]).compile("Keep this.")
    assert result.prompt == "Keep this."
    assert not result.ir.edits[0].accepted


def test_idempotence() -> None:
    compiler = Compiler()
    result = compiler.compile("  Keep   this. ")
    assert compiler.compile(result.prompt).prompt == result.prompt
