import json
import subprocess
import sys

import pytest

from promptir import Compiler


@pytest.mark.parametrize("source,expected", [
    ("Summarize without inventing facts.", {"goal", "constraint"}),
    ("No traduzcas. Resume sin inventar datos.", {"goal", "negation", "constraint"}),
    ('Write exactly 3 items, including "café".', {"goal", "constraint", "quantity", "literal"}),
    ("😀 Explica eso como antes.", {"goal", "ambiguity"}),
    ("", set()),
])
def test_evidence_spans(source: str, expected: set[str]) -> None:
    result = Compiler().analyze(source)
    assert result.schema_version == "1.0"
    assert result.coverage == "partial"
    assert expected <= {e.kind for e in result.evidence}
    if not expected:
        assert not result.evidence
    for evidence in result.evidence:
        assert source[evidence.start:evidence.end] == evidence.text


def test_analysis_retains_original_offsets() -> None:
    result = Compiler().compile("  Summarize   this.")
    assert result.prompt == "Summarize this."
    assert result.ir.analysis is not None
    assert result.ir.analysis.evidence[0].start == 2


def test_gate_rejects_lost_negation() -> None:
    class UnsafePass:
        name = "unsafe"

        def apply(self, text: str) -> str:
            return text.replace("Do not ", "")

    result = Compiler(passes=[UnsafePass()]).compile("Do not summarize this.")
    assert result.prompt == result.ir.source
    assert result.ir.edits[0].reason == "detected linguistic evidence changed"


def test_analyze_cli() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "analyze"],
        input="Explica eso.".encode(), capture_output=True, check=True,
    )
    report = json.loads(result.stdout)
    assert report["schema_version"] == "1.0"
    assert report["evidence"][0]["text"] == "Explica"
    assert result.stderr == b""
