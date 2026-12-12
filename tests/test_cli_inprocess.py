"""Exercise CLI branches in-process as well as the subprocess integration tests."""

import io
import json
import sys
from pathlib import Path

import pytest

from promptir.cli import main


def test_compile_stats_and_required_literals(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"Please, summarize this.")))
    assert main(["compile", "--stats", "--mode", "experimental", "--require", "Please"]) == 0
    output = capsys.readouterr()
    assert output.out == "Please, summarize this."
    assert not json.loads(output.err)["edits"][-1]["accepted"]


@pytest.mark.parametrize(("command", "key"), [
    ("analyze", "evidence"), ("intent", "word_bounds"),
])
def test_analysis_commands(
    command: str, key: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"Write exactly 10 words.")))
    assert main([command]) == 0
    assert key in json.loads(capsys.readouterr().out)


def test_build_workflow(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "promptir.toml"
    assert main(["init", str(config)]) == 0
    capsys.readouterr()
    assert main(["init", str(config)]) == 2
    capsys.readouterr()
    (tmp_path / "prompt.txt").write_text("Explain this.", encoding="utf-8")
    assert main(["build", str(config)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["passed"]
    assert report["entries"][0]["compilation"]["prompt"] == "Explain this."


def test_checks_and_config_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "source.txt"
    candidate = tmp_path / "candidate.txt"
    source.write_text("Do not summarize this.", encoding="utf-8")
    candidate.write_text("Summarize this.", encoding="utf-8")
    assert main(["check", str(source), str(candidate)]) == 1
    assert not json.loads(capsys.readouterr().out)["checks_passed"]
    assert main(["check", str(source), str(source)]) == 0
    assert json.loads(capsys.readouterr().out)["checks_passed"]
    assert main(["check", str(source), str(source), "--max-tokens", "1"]) == 2
    assert "requires a token counter" in capsys.readouterr().err


def test_select_command_in_process(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pytest.importorskip("tiktoken")
    source = tmp_path / "source.txt"
    candidate = tmp_path / "candidate.txt"
    source.write_text("Summarize the long report without speculation.", encoding="utf-8")
    candidate.write_text("Summarize report without speculation.", encoding="utf-8")
    assert main(["select", str(source), str(candidate), "--encoding", "cl100k_base"]) == 0
    assert json.loads(capsys.readouterr().out)["selected_index"] == 0


def test_doctor_and_invalid_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["doctor"]) == 0
    assert json.loads(capsys.readouterr().out)["local_only"]
    assert main(["compile", str(tmp_path / "missing.txt")]) == 2
    assert "promptir:" in capsys.readouterr().err
