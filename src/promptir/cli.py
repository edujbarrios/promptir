"""Command-line entry point; optimized text on stdout, diagnostics on stderr."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Sequence

from .compiler import Compiler
from .tokenization import TiktokenCounter
from .validation import check_candidate


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="promptir")
    commands = parser.add_subparsers(dest="command", required=True)
    compile_cmd = commands.add_parser("compile", help="Compile a file or stdin")
    compile_cmd.add_argument("file", nargs="?", default="-")
    compile_cmd.add_argument("--mode", choices=["conservative", "experimental", "language"],
                             default="conservative")
    compile_cmd.add_argument("--encoding", help="Explicit tiktoken encoding")
    compile_cmd.add_argument("--stats", action="store_true")
    analyze_cmd = commands.add_parser("analyze", help="Inspect source-grounded evidence as JSON")
    analyze_cmd.add_argument("file", nargs="?", default="-")
    check_cmd = commands.add_parser("check", help="Check observable invariants of a candidate")
    check_cmd.add_argument("source", type=Path)
    check_cmd.add_argument("candidate", type=Path)
    check_cmd.add_argument("--require", action="append", default=[], metavar="LITERAL")
    check_cmd.add_argument("--encoding", help="Explicit tiktoken encoding")
    check_cmd.add_argument("--max-tokens", type=int)
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            candidate_report = check_candidate(
                args.source.read_bytes().decode("utf-8"),
                args.candidate.read_bytes().decode("utf-8"),
                required_literals=args.require,
                counter=TiktokenCounter(args.encoding) if args.encoding else None,
                max_tokens=args.max_tokens,
            )
            check_payload = asdict(candidate_report)
            check_payload["checks_passed"] = candidate_report.checks_passed
            sys.stdout.buffer.write(
                (json.dumps(check_payload, ensure_ascii=False) + "\n").encode("utf-8")
            )
            return 0 if candidate_report.checks_passed else 1
        # Decode bytes directly: universal newline conversion would alter protected input.
        source = (sys.stdin.buffer.read() if args.file == "-"
                  else Path(args.file).read_bytes()).decode("utf-8")
        if args.command == "analyze":
            payload = json.dumps(asdict(Compiler().analyze(source)), ensure_ascii=False)
            sys.stdout.buffer.write((payload + "\n").encode("utf-8"))
            return 0
        counter = TiktokenCounter(args.encoding) if args.encoding else None
        result = Compiler(mode=args.mode, counter=counter).compile(source)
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
