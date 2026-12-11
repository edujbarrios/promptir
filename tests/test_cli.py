import json
import subprocess
import sys


def test_stdin_stats() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "compile", "--stats"],
        input=b"  Summarize   this. ", capture_output=True, check=True,
    )
    assert result.stdout == b"Summarize this."
    assert json.loads(result.stderr)["tokens_saved"] is None


def test_protected_bytes() -> None:
    source = b"First\r\n  Second\r\n"
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "compile"],
        input=source, capture_output=True, check=True,
    )
    assert result.stdout == source


def test_invalid_utf8() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "compile"],
        input=b"\xff", capture_output=True,
    )
    assert result.returncode == 2
    assert not result.stdout
