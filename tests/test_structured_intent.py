import pytest

from promptir import Compiler, Segment, compile_segments, inspect_intent


def test_structured_compilation_preserves_data_and_boundaries() -> None:
    data = "\r\n  { \"id\": 42 }\n\t"
    segments = (
        Segment("instruction", "  Summarize   this. "),
        Segment("data", data),
        Segment("instruction", "Do not invent facts."),
    )
    result = compile_segments(segments)
    assert result.output == (
        Segment("instruction", "Summarize this."),
        Segment("data", data),
        Segment("instruction", "Do not invent facts."),
    )
    assert result.segments[0].compilation is not None
    assert result.segments[1].compilation is None
    assert tuple(item.source for item in result.segments) == segments


def test_structured_language_mode() -> None:
    result = compile_segments(
        [Segment("instruction", "Explain teh teh strucutre."), Segment("data", "teh teh")],
        compiler=Compiler(mode="language"),
    )
    assert tuple(segment.text for segment in result.output) == ("Explain the structure.", "teh teh")


def test_empty_segments() -> None:
    assert compile_segments([]).output == ()


@pytest.mark.parametrize(("source", "expected"), [
    ("Write at least 100 words and at most 50 words.", True),
    ("Escribe al menos 100 palabras y como máximo 50 palabras.", True),
    ("Write exactly 20 words and no more than 10 words.", True),
    ("Escribe exactamente 20 palabras y no más de 20 palabras.", False),
    ("Write at least 10 words and at most 20 words.", False),
    ("Write at least 10 words.", False),
    ("Write about twenty words.", False),
    ("Write at least 1,000 words.", False),
])
def test_word_count_conflict(source: str, expected: bool) -> None:
    result = inspect_intent(source)
    assert result.possible_word_count_conflict == expected
    for bound in result.word_bounds:
        assert source[bound.start:bound.end] == bound.text


def test_explicit_bounds() -> None:
    report = inspect_intent("📝 Exactly 15 words.")
    assert len(report.word_bounds) == 1
    bound = report.word_bounds[0]
    assert bound.minimum == bound.maximum == 15
    assert bound.start == 2
