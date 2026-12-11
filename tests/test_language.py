import json
from pathlib import Path

import pytest

from promptir import Compiler

CORPUS = Path(__file__).resolve().parents[1] / "benchmarks" / "corpus" / "lexical-v1.jsonl"
CASES = [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_lexical_corpus(case: dict[str, str]) -> None:
    compiler = Compiler(mode="language")
    result = compiler.compile(case["source"])
    assert result.prompt == case["expected"]
    assert result.ir.source == case["source"]
    assert compiler.compile(result.prompt).prompt == result.prompt


def test_default_does_not_rewrite_words() -> None:
    source = "Explain teh teh strucutre."
    assert Compiler().compile(source).prompt == source
    assert Compiler(mode="experimental").compile(source).prompt == source


def test_lexical_growth_is_allowed_without_token_counter() -> None:
    result = Compiler(mode="language").compile("Explain the libary.")
    assert result.prompt == "Explain the library."
    assert result.ir.edits[0].accepted


def test_token_growth_still_rejected() -> None:
    class Counter:
        name = "synthetic"

        def count(self, text: str) -> int:
            return 10 if "library" in text else 5

    result = Compiler(mode="language", counter=Counter()).compile("Explain the libary.")
    assert result.prompt == result.ir.source
    assert result.ir.edits[0].reason == "token count increased"


def test_repeated_negation_is_not_removed() -> None:
    source = "No no cambies nada."
    assert Compiler(mode="language").compile(source).prompt == source
