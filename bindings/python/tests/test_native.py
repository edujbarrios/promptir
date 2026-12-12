import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

import promptir_native
import pytest

from promptir import Compiler, TiktokenCounter, check_candidate


def test_native_matches_reference():
    for mode in ("conservative", "experimental", "language"):
        native = promptir_native.Compiler(mode=mode)
        reference = Compiler(mode=mode)
        sources = ["  Summarize   this. ", "Explain teh teh strucutre.",
                   "Explica la la estrucutra del proeycto.", "😀 café",
                   "Do not  summarize this.", 'Return "a  b".', ""]
        batch = native.compile_many(sources)
        assert len(batch) == len(sources)
        assert native.compile_many([]) == []
        for source, result in zip(sources, batch):
            expected = reference.compile(source)
            assert result == native.compile(source)
            assert result["prompt"] == expected.prompt
            assert result["ir"] == json.loads(json.dumps(asdict(expected.ir)))
            stats = asdict(expected.stats)
            stats["tokens_saved"] = expected.stats.tokens_saved
            assert result["stats"] == stats


def test_tokenizer_and_candidate_checks():
    native = promptir_native.Compiler(encoding="cl100k_base")
    reference = Compiler(counter=TiktokenCounter("cl100k_base"))
    source = "Summarize the long report without speculation."
    candidate = "Summarize report without speculation."
    assert native.compile(source)["stats"]["original_tokens"] == (
        reference.compile(source).stats.original_tokens
    )
    report = native.check_candidate(source, "Summarize report.", required_literals=["report"])
    assert not report["checks_passed"]
    expected = check_candidate(source, candidate, required_literals=["report"])
    assert native.check_candidate(source, candidate)["checks_passed"] == expected.checks_passed
    selection = native.select_candidate(
        source, ["Summarize report.", candidate], required_literals=["report"]
    )
    assert selection["selected_index"] == 1
    assert selection["prompt"] == candidate
    assert selection["selected_report"]["checks_passed"]
    assert not selection["reports"][0]["checks_passed"]


def test_structured_and_intent():
    native = promptir_native.Compiler()
    source = "😀 Exactly 15 words."
    assert native.analyze(source) == json.loads(
        json.dumps(asdict(Compiler().analyze(source)))
    )
    assert native.inspect_intent("Write at least 100 words and at most 50 words.")[
        "possible_word_count_conflict"
    ]
    data = "\r\n  { \"id\": 42 }\n\t"
    result = native.compile_segments([("instruction", "  Summarize   this. "), ("data", data)])
    assert result["segments"][0]["output"]["text"] == "Summarize this."
    assert result["segments"][1]["output"]["text"] == data
    assert result["segments"][1]["compilation"] is None


def test_bad_configuration():
    with pytest.raises(ValueError):
        promptir_native.Compiler(mode="unknown")
    with pytest.raises(ValueError):
        promptir_native.Compiler(encoding="unknown")
    native = promptir_native.Compiler()
    with pytest.raises(ValueError):
        native.check_candidate("a", "a", max_tokens=1)
    with pytest.raises(ValueError):
        native.select_candidate("a", ["a"])
    with pytest.raises(ValueError):
        native.compile_segments([("unknown", "a")])


def test_threaded_calls_preserve_results():
    native = promptir_native.Compiler(mode="language", encoding="cl100k_base")
    prompts = ["Explain teh teh strucutre.", "Explica la la estrucutra del proeycto."] * 20
    expected = native.compile_many(prompts)
    with ThreadPoolExecutor(max_workers=4) as executor:
        assert list(executor.map(native.compile, prompts)) == expected
