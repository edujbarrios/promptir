"""Command-line entry point; optimized text on stdout, diagnostics on stderr."""

import argparse
import json
import platform
import sys
from dataclasses import asdict
from importlib.metadata import PackageNotFoundError, version
from importlib.util import find_spec
from pathlib import Path
from typing import Sequence

from .compiler import Compiler
from .intent import inspect_intent
from .project import build_project, init_project
from .tokenization import TiktokenCounter
from .validation import CandidateReport, check_candidate, select_candidate


def _version() -> str:
    try:
        return version("promptir")
    except PackageNotFoundError:
        return "uninstalled"


def _json(payload: object) -> None:
    sys.stdout.buffer.write((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))


def _report(report: CandidateReport) -> dict[str, object]:
    result: dict[str, object] = asdict(report)
    result["checks_passed"] = report.checks_passed
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="promptir")
    parser.add_argument("--version", action="version", version=f"promptir {_version()}")
    commands = parser.add_subparsers(dest="command", required=True)
    compile_cmd = commands.add_parser("compile", help="Compile a file or stdin")
    compile_cmd.add_argument("file", nargs="?", default="-")
    compile_cmd.add_argument("--mode", choices=["conservative", "experimental", "language"],
                             default="conservative")
    compile_cmd.add_argument("--encoding", help="Explicit tiktoken encoding")
    compile_cmd.add_argument("--stats", action="store_true")
    compile_cmd.add_argument("--require", action="append", default=[], metavar="LITERAL")
    for command in ("analyze", "intent"):
        sub = commands.add_parser(command, help="Inspect source-grounded diagnostics as JSON")
        sub.add_argument("file", nargs="?", default="-")
    for command in ("check", "select"):
        sub = commands.add_parser(command, help="Check or rank external candidates")
        sub.add_argument("source", type=Path)
        if command == "check":
            sub.add_argument("candidate", type=Path)
        else:
            sub.add_argument("candidates", type=Path, nargs="+")
        sub.add_argument("--require", action="append", default=[], metavar="LITERAL")
        sub.add_argument("--encoding", required=command == "select")
        sub.add_argument("--max-tokens", type=int)
    for command in ("init", "build"):
        sub = commands.add_parser(command, help="Initialize or compile a prompt project")
        sub.add_argument("project", nargs="?", default="promptir.toml", type=Path)
    commands.add_parser("doctor", help="Inspect local installation")
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            _json({"version": _version(), "python": platform.python_version(),
                   "os": platform.system(), "architecture": platform.machine(),
                   "tokens": find_spec("tiktoken") is not None,
                   "project_schema": 1, "local_only": True})
            return 0
        if args.command == "init":
            init_project(args.project)
            print(f"Created {args.project}", file=sys.stderr)
            return 0
        if args.command == "build":
            project = build_project(args.project)
            project_payload = asdict(project)
            for entry, payload_entry in zip(project.entries, project_payload["entries"]):
                payload_entry["checks"] = _report(entry.checks)
                payload_entry["compilation"]["prompt"] = entry.compilation.prompt
                payload_entry["compilation"]["stats"]["tokens_saved"] = (
                    entry.compilation.stats.tokens_saved
                )
            _json(project_payload)
            return 0 if project.passed else 1
        if args.command in ("check", "select"):
            source = args.source.read_bytes().decode("utf-8")
            counter = TiktokenCounter(args.encoding) if args.encoding else None
            if args.command == "check":
                candidate_report = check_candidate(
                    source, args.candidate.read_bytes().decode("utf-8"),
                    required_literals=args.require, counter=counter, max_tokens=args.max_tokens,
                )
                _json(_report(candidate_report))
                return 0 if candidate_report.checks_passed else 1
            if counter is None:
                raise ValueError("select requires --encoding")
            selection = select_candidate(
                source, [p.read_bytes().decode("utf-8") for p in args.candidates],
                required_literals=args.require, counter=counter, max_tokens=args.max_tokens,
            )
            selection_payload = asdict(selection)
            selection_payload["selected_report"] = _report(selection.selected_report)
            selection_payload["reports"] = [_report(report) for report in selection.reports]
            _json(selection_payload)
            return 0 if selection.selected_report.checks_passed else 1
        source = (sys.stdin.buffer.read() if args.file == "-"
                  else Path(args.file).read_bytes()).decode("utf-8")
        if args.command == "analyze":
            _json(asdict(Compiler().analyze(source)))
            return 0
        if args.command == "intent":
            _json(asdict(inspect_intent(source)))
            return 0
        counter = TiktokenCounter(args.encoding) if args.encoding else None
        result = Compiler(mode=args.mode, counter=counter, required_literals=args.require).compile(source)
    except (OSError, UnicodeError, RuntimeError, ValueError) as exc:
        print(f"promptir: {exc}", file=sys.stderr)
        return 2
    sys.stdout.buffer.write(result.prompt.encode("utf-8"))
    if args.stats:
        report = asdict(result.stats)
        report["tokens_saved"] = result.stats.tokens_saved
        report["protected_reason"] = result.ir.protected_reason
        report["edits"] = [asdict(edit) for edit in result.ir.edits]
        print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
