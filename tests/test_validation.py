import json
import subprocess
import sys
from pathlib import Path

import pytest

from promptir import check_candidate, select_candidate


class WordCounter:
    name = "test-word-counter"

    def count(self, text: str) -> int:
        return len(text.split())


def test_normalization_passes() -> None:
    report = check_candidate("  Resume   el texto sin inventar. ", "Resume el texto sin inventar.")
    assert report.checks_passed
    assert report.original_tokens is None
    assert report.candidate_tokens is None


@pytest.mark.parametrize(("source", "candidate"), [
    ("Do not write a report.", "Write a report."),
    ("Resume el texto sin inventar.", "Resume el texto inventando."),
    ("Return 20 items.", "Return 2 items."),
    ('Return "a  b".', 'Return "a b".'),
    ("Compare and summarize.", "Summarize and compare."),
])
def test_changed_evidence(source: str, candidate: str) -> None:
    report = check_candidate(source, candidate)
    assert not report.checks_passed
    assert "evidence_changed" in {issue.code for issue in report.issues}


@pytest.mark.parametrize("candidate", ["Use XYZ.", "Use xyz and xyz.", "Use XYZ and XYZ and XYZ."])
def test_required_literal_count(candidate: str) -> None:
    report = check_candidate("Use XYZ and XYZ.", candidate, required_literals=["XYZ"])
    assert not report.checks_passed
    assert "literal_count_changed" in {issue.code for issue in report.issues}


def test_literal_preserved() -> None:
    assert check_candidate("Use  XYZ.", "Use XYZ.", required_literals=["XYZ"]).checks_passed


@pytest.mark.parametrize("literal", ["", "absent"])
def test_invalid_literal(literal: str) -> None:
    with pytest.raises(ValueError):
        check_candidate("Original", "Candidate", required_literals=[literal])


def test_string_is_not_literal_sequence() -> None:
    with pytest.raises(ValueError):
        check_candidate("Original", "Candidate", required_literals="Original")


def test_empty_candidate() -> None:
    assert not check_candidate("Hello", "   ").checks_passed


def test_token_growth_and_budget() -> None:
    report = check_candidate("One word", "One more word", counter=WordCounter(), max_tokens=2)
    assert not report.checks_passed
    assert report.original_tokens == 2
    assert report.candidate_tokens == 3
    assert report.tokenizer == "test-word-counter"
    assert {issue.code for issue in report.issues} == {"token_growth", "token_budget_exceeded"}


def test_budget_without_growth() -> None:
    report = check_candidate("One two three", "One two", counter=WordCounter(), max_tokens=1)
    assert {issue.code for issue in report.issues} == {"token_budget_exceeded"}


def test_exact_budget() -> None:
    assert check_candidate("One two", "One", counter=WordCounter(), max_tokens=1).checks_passed


def test_invalid_budget() -> None:
    with pytest.raises(ValueError):
        check_candidate("A", "A", max_tokens=1)
    with pytest.raises(ValueError):
        check_candidate("A", "A", counter=WordCounter(), max_tokens=-1)


def test_checks_are_not_semantic_equivalence() -> None:
    assert check_candidate("Summarize cats.", "Summarize dogs.").checks_passed
    assert not check_candidate(
        "Summarize cats.", "Summarize dogs.", required_literals=["cats"]
    ).checks_passed


@pytest.mark.parametrize(("candidate", "expected"), [("Use XYZ.", 0), ("Use ABC.", 1)])
def test_cli_check(tmp_path: Path, candidate: str, expected: int) -> None:
    source = tmp_path / "source.txt"
    source.write_text("Use XYZ.", encoding="utf-8")
    target = tmp_path / "candidate.txt"
    target.write_text(candidate, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "check", str(source), str(target), "--require", "XYZ"],
        capture_output=True,
    )
    assert result.returncode == expected
    assert json.loads(result.stdout)["checks_passed"] == (expected == 0)


def test_cli_invalid_configuration(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("Hello", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "check", str(source), str(source), "--max-tokens", "1"],
        capture_output=True,
    )
    assert result.returncode == 2
    assert not result.stdout


def test_select_lowest_token_checked_candidate() -> None:
    result = select_candidate(
        "Summarize the long report without speculation.",
        [
            "Summarize report.",
            "Summarize the report without speculation.",
            "Summarize report without speculation.",
            "Summarize report without speculation.",
        ],
        counter=WordCounter(),
        required_literals=["report"],
    )
    assert result.selected_index == 2
    assert result.prompt == "Summarize report without speculation."
    assert not result.reports[0].checks_passed
    assert result.selected_report.checks_passed


def test_select_preserves_source_on_equal_tokens() -> None:
    result = select_candidate("Use XYZ.", ["Use XYZ!"], counter=WordCounter())
    assert result.selected_index is None
    assert result.prompt == "Use XYZ."


def test_select_reports_infeasible_budget() -> None:
    result = select_candidate("Use XYZ.", ["XYZ"], counter=WordCounter(),
                              required_literals=["Use"], max_tokens=1)
    assert result.selected_index is None
    assert result.prompt == "Use XYZ."
    assert not result.selected_report.checks_passed
    assert "token_budget_exceeded" in {issue.code for issue in result.selected_report.issues}


def test_select_empty_candidates_validates_configuration() -> None:
    with pytest.raises(ValueError):
        select_candidate("Original", [], counter=WordCounter(), required_literals=["missing"])
