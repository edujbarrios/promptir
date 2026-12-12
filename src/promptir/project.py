"""Versioned project configuration and read-only compilation."""

import sys
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import cast

from .compiler import Compiler, Mode
from .intent import IntentReport, inspect_intent
from .ir import CompilationResult
from .tokenization import TiktokenCounter
from .validation import CandidateReport, check_candidate

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

_TEMPLATE = """# PromptIR project
version = 1
mode = "conservative"
# encoding = "cl100k_base"
# max_tokens = 500
# fail_on_conflicts = true

[[prompts]]
path = "prompt.txt"
required_literals = []
"""


@dataclass(frozen=True)
class ProjectEntry:
    path: str
    compilation: CompilationResult
    checks: CandidateReport
    intent: IntentReport
    passed: bool


@dataclass(frozen=True)
class ProjectReport:
    schema_version: int
    mode: Mode
    encoding: str | None
    max_tokens: int | None
    passed: bool
    entries: tuple[ProjectEntry, ...]


def init_project(path: str | Path = "promptir.toml") -> None:
    """Create a configuration without replacing any existing file."""
    with Path(path).open("x", encoding="utf-8", newline="") as file:
        file.write(_TEMPLATE)


def _unknown(data: dict[str, object], allowed: set[str]) -> None:
    if extra := data.keys() - allowed:
        raise ValueError(f"Unknown configuration keys: {', '.join(sorted(extra))}")


def build_project(path: str | Path = "promptir.toml") -> ProjectReport:
    """Compile explicit relative files; never modify sources.

    Paths are resolved within the config directory, including symlinks.
    The report includes original source text; treat it as private.
    """
    config_file = Path(path).resolve(strict=True)
    root = config_file.parent
    data: dict[str, object] = tomllib.loads(config_file.read_bytes().decode("utf-8"))
    _unknown(data, {"version", "mode", "encoding", "max_tokens", "fail_on_conflicts", "prompts"})
    version = data.get("version")
    if type(version) is not int or version != 1:
        raise ValueError("Unsupported project version; expected 1")
    mode = data.get("mode", "conservative")
    if mode not in ("conservative", "experimental", "language"):
        raise ValueError("Unknown compiler mode")
    encoding = data.get("encoding")
    if encoding is not None and (not isinstance(encoding, str) or not encoding):
        raise ValueError("encoding must be a non-empty string")
    budget = data.get("max_tokens")
    if budget is not None and (type(budget) is not int or cast(int, budget) < 0):
        raise ValueError("max_tokens must be a non-negative integer")
    if budget is not None and encoding is None:
        raise ValueError("max_tokens requires encoding")
    fail = data.get("fail_on_conflicts", False)
    if not isinstance(fail, bool):
        raise ValueError("fail_on_conflicts must be a boolean")
    prompts = data.get("prompts")
    if not isinstance(prompts, list) or not prompts:
        raise ValueError("Project requires at least one prompt")
    counter = TiktokenCounter(encoding) if isinstance(encoding, str) else None
    compiler = Compiler(mode=cast(Mode, mode), counter=counter)
    entries: list[ProjectEntry] = []
    seen: set[Path] = set()
    for item in prompts:
        if not isinstance(item, dict):
            raise ValueError("Each prompt must be a table")
        prompt = cast(dict[str, object], item)
        _unknown(prompt, {"path", "required_literals"})
        name = prompt.get("path")
        if not isinstance(name, str) or not name:
            raise ValueError("Each prompt needs a non-empty path")
        relative = Path(name)
        windows = PureWindowsPath(name)
        if (relative.is_absolute() or windows.drive or windows.root
                or ".." in relative.parts or ".." in windows.parts):
            raise ValueError(f"Expected a relative project file path: {name}")
        resolved = (root / relative).resolve(strict=True)
        if not resolved.is_relative_to(root) or resolved == config_file or not resolved.is_file():
            raise ValueError(f"Prompt must be a regular file inside the project: {name}")
        if resolved in seen:
            raise ValueError(f"Duplicate prompt: {name}")
        seen.add(resolved)
        literals = prompt.get("required_literals", [])
        if not isinstance(literals, list) or any(not isinstance(s, str) for s in literals):
            raise ValueError("required_literals must be an array of strings")
        source = resolved.read_bytes().decode("utf-8")
        compilation = compiler.compile(source)
        checks = check_candidate(
            source, compilation.prompt, required_literals=cast(list[str], literals),
            counter=counter, max_tokens=cast(int | None, budget),
        )
        intent = inspect_intent(source)
        passed = checks.checks_passed and not (fail and intent.possible_word_count_conflict)
        entries.append(ProjectEntry(name, compilation, checks, intent, passed))
    return ProjectReport(
        1, cast(Mode, mode), encoding, cast(int | None, budget),
        all(entry.passed for entry in entries), tuple(entries),
    )
