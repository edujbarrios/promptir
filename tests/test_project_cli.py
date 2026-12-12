import json
import subprocess
import sys
from pathlib import Path

import pytest


def test_doctor_and_version() -> None:
    doctor = subprocess.run(
        [sys.executable, "-m", "promptir", "doctor"], capture_output=True, check=True,
    )
    report = json.loads(doctor.stdout)
    assert report["local_only"]
    assert report["project_schema"] == 1
    version = subprocess.run(
        [sys.executable, "-m", "promptir", "--version"], capture_output=True, check=True,
    )
    assert version.stdout.startswith(b"promptir ")


def test_intent_command() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "intent"],
        input=b"Write exactly 10 words and at least 20 words.",
        capture_output=True, check=True,
    )
    assert json.loads(result.stdout)["possible_word_count_conflict"]


def test_select_command(tmp_path: Path) -> None:
    pytest.importorskip("tiktoken")
    source = tmp_path / "source.txt"
    bad = tmp_path / "bad.txt"
    good = tmp_path / "good.txt"
    source.write_text("Summarize the long report without speculation.", encoding="utf-8")
    bad.write_text("Summarize report.", encoding="utf-8")
    good.write_text("Summarize report without speculation.", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "select", str(source), str(bad), str(good),
         "--encoding", "cl100k_base", "--require", "report"],
        capture_output=True, check=True,
    )
    report = json.loads(result.stdout)
    assert report["selected_index"] == 1
    assert report["selected_report"]["checks_passed"]
    assert not report["reports"][0]["checks_passed"]
