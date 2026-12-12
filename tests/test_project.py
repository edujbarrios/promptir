import json
import subprocess
import sys
from pathlib import Path

import pytest

from promptir import Compiler, build_project, init_project


def write_config(root: Path, text: str) -> Path:
    config = root / "promptir.toml"
    config.write_text(text, encoding="utf-8")
    return config


def test_init_and_read_only_build(tmp_path: Path) -> None:
    config = tmp_path / "promptir.toml"
    init_project(config)
    with pytest.raises(FileExistsError):
        init_project(config)
    source = tmp_path / "prompt.txt"
    original = b"  Summarize   this. "
    source.write_bytes(original)
    result = build_project(config)
    assert result.passed
    assert result.entries[0].compilation.prompt == "Summarize this."
    assert source.read_bytes() == original
    assert result.schema_version == 1


def test_protected_crlf(tmp_path: Path) -> None:
    init_project(tmp_path / "promptir.toml")
    source = tmp_path / "prompt.txt"
    original = b"First\r\n  Second\r\n"
    source.write_bytes(original)
    result = build_project(tmp_path / "promptir.toml")
    assert result.entries[0].compilation.prompt.encode() == original


@pytest.mark.parametrize("extra", [
    "max_tokens = 20", "max_tokens = true", "max_tokens = -1",
    'mode = "unknown"', "unknown = 1", "fail_on_conflicts = 1",
])
def test_bad_configuration(tmp_path: Path, extra: str) -> None:
    config = write_config(tmp_path, f'version = 1\n{extra}\n[[prompts]]\npath = "prompt.txt"\n')
    (tmp_path / "prompt.txt").write_text("Explain this.", encoding="utf-8")
    with pytest.raises(ValueError):
        build_project(config)


@pytest.mark.parametrize("path", ["../outside.txt", "/etc/passwd", "C:/outside.txt"])
def test_reject_outside_paths(tmp_path: Path, path: str) -> None:
    config = write_config(tmp_path, f'version = 1\n[[prompts]]\npath = "{path}"\n')
    with pytest.raises(ValueError, match="relative"):
        build_project(config)


def test_duplicate_paths(tmp_path: Path) -> None:
    config = write_config(tmp_path, 'version = 1\n[[prompts]]\npath = "prompt.txt"\n'
                          '[[prompts]]\npath = "prompt.txt"\n')
    (tmp_path / "prompt.txt").write_text("Explain this.", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        build_project(config)


def test_conflict_policy_and_cli(tmp_path: Path) -> None:
    config = write_config(tmp_path, 'version = 1\nfail_on_conflicts = true\n'
                          '[[prompts]]\npath = "prompt.txt"\n')
    (tmp_path / "prompt.txt").write_text(
        "Write at least 100 words and at most 50 words.", encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "build", str(config)],
        capture_output=True, check=False,
    )
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert not payload["passed"]
    assert payload["entries"][0]["intent"]["possible_word_count_conflict"]
    assert payload["entries"][0]["checks"]["checks_passed"]


def test_batch_order() -> None:
    compiler = Compiler(mode="language")
    prompts = ["Explain teh teh strucutre.", "Resume el documento.", ""]
    assert compiler.compile_many(prompts) == tuple(compiler.compile(p) for p in prompts)
    assert compiler.compile_many([]) == ()
    with pytest.raises(ValueError):
        compiler.compile_many("not a sequence")


def test_project_protects_literal_during_compilation(tmp_path: Path) -> None:
    config = write_config(tmp_path, 'version = 1\nmode = "experimental"\n'
                          '[[prompts]]\npath = "prompt.txt"\nrequired_literals = ["Please"]\n')
    source = "Please, summarize this."
    (tmp_path / "prompt.txt").write_text(source, encoding="utf-8")
    report = build_project(config)
    assert report.passed
    assert report.entries[0].compilation.prompt == source
