import json
import subprocess
import sys
from pathlib import Path

import pytest

from promptir import Compiler, segment


def test_segment_offsets() -> None:
    source = "😀 First.  Second!\r\nThird."
    assert [s.text for s in segment(source)] == ["😀 First.", "Second!", "Third."]
    for item in segment(source):
        assert source[item.start:item.end] == item.text


def test_duplicate_projection() -> None:
    source = "Explain the topic. Explain the topic. Explain the topic. Describe the result."
    compiler = Compiler(mode="reconstruct")
    projection = compiler.reconstruct(source)
    assert projection.candidate == "Explain the topic. Describe the result."
    assert len(projection.deletions) == 2
    for deletion in projection.deletions:
        assert source[deletion.start:deletion.end].strip() == source[
            deletion.retained_start:deletion.retained_end
        ]
    result = compiler.compile(source)
    assert result.prompt == projection.candidate
    assert result.ir.source == source
    assert result.ir.edits[-1].accepted
    assert compiler.compile(result.prompt).prompt == result.prompt
    assert Compiler().compile(source).prompt == source


@pytest.mark.parametrize("source", [
    "Resume el documento. Resume el documento.",
    "Explica el problema. Explica el problema.",
])
def test_spanish(source: str) -> None:
    assert Compiler(mode="reconstruct").compile(source).prompt == source.split(".")[0] + "."


@pytest.mark.parametrize("source", [
    "Explain the topic. Describe the result. Explain the topic.",
    "Explain the topic. explain the topic.",
    "Explain the topic. Explain the topic. Repeat each instruction.",
    "Explain the topic. Explain the topic. Do not invent facts.",
    "Explain the topic. Explain the topic. Maybe describe the result.",
    "Explain the topic. Explain the topic. Keep the order.",
    "Explain the topic.\nExplain the topic.",
    'Explain "the topic". Explain "the topic".',
    "Explain 2 topics. Explain 2 topics.",
    "Explain the topic. Explain the topic. Summarize.",
])
def test_abstain(source: str) -> None:
    compiler = Compiler(mode="reconstruct")
    assert compiler.reconstruct(source).candidate == source
    assert compiler.compile(source).prompt == source


def test_duplicate_token_gate() -> None:
    class Counter:
        name = "synthetic"

        def count(self, text: str) -> int:
            return 5 if text.count(".") > 1 else 10

    source = "Explain the topic. Explain the topic."
    result = Compiler(mode="reconstruct", counter=Counter()).compile(source)
    assert result.prompt == source
    assert result.ir.edits[-1].reason == "token count increased"


def test_validate() -> None:
    compiler = Compiler()
    assert compiler.validate("Explain this.", "Explain this.").status == "unchanged"
    assert compiler.validate("Do not explain this.", "Explain this.").status == "rejected"
    report = compiler.validate("Explain cats.", "Explain dogs.")
    assert report.status == "unverified"
    assert report.findings == ("semantic-equivalence-not-established",)
    assert compiler.validate('Write "cat".', 'Write "dog".').status == "rejected"


def test_validate_cli(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    candidate = tmp_path / "candidate.txt"
    source.write_text("Do not explain this.", encoding="utf-8")
    candidate.write_text("Explain this.", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "validate", str(source), str(candidate)],
        capture_output=True,
    )
    assert result.returncode == 1
    assert json.loads(result.stdout)["status"] == "rejected"
