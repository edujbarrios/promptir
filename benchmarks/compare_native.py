"""Compare Rust CLI behavior with the retained Python reference implementation."""

import json
import subprocess
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from promptir import Compiler, TiktokenCounter, check_candidate

CORPUS = Path(__file__).parent / "corpus" / "lexical-v1.jsonl"
MODES = ("conservative", "experimental", "language")


def invoke(binary, args, source=""):
    return subprocess.run(
        [binary, *args], input=source.encode("utf-8"), capture_output=True, check=False,
    )


def compare_compile(binary, source, mode, encoding=None):
    counter = TiktokenCounter(encoding) if encoding else None
    expected = Compiler(mode=mode, counter=counter).compile(source)
    args = ["compile", "--stats", "--mode", mode]
    if encoding:
        args += ["--encoding", encoding]
    result = invoke(binary, args, source)
    assert result.returncode == 0, result.stderr.decode("utf-8")
    assert result.stdout == expected.prompt.encode("utf-8"), (source, mode, encoding)
    report = asdict(expected.stats)
    report["tokens_saved"] = expected.stats.tokens_saved
    report["protected_reason"] = expected.ir.protected_reason
    report["edits"] = [asdict(edit) for edit in expected.ir.edits]
    assert json.loads(result.stderr) == report, (source, mode, encoding)


def main():
    binary = sys.argv[1]
    sources = [json.loads(line)["source"] for line in CORPUS.read_text(
        encoding="utf-8"
    ).splitlines()]
    sources += ["", "   ", "😀 Explica eso como antes.", "Unicode\u0301  combining mark",
                "Do not  summarize this.", "Use -42.5% and 3 items.",
                "Could you please summarize the text.", "Por favor, resume el texto.",
                "Return exactly  two spaces.", "Line one\r\n  Line two",
                'Return "a  b".', "Use https://example.com/a."]
    count = 0
    for source in sources:
        result = invoke(binary, ["analyze"], source)
        expected = json.loads(json.dumps(asdict(Compiler().analyze(source))))
        assert result.returncode == 0
        assert json.loads(result.stdout) == expected, source
        for mode in MODES:
            compare_compile(binary, source, mode)
            count += 1
    for encoding in ("cl100k_base", "o200k_base"):
        for source in ("  Summarize   this. ", "Explain teh teh strucutre.",
                       "Explica la la estrucutra del proeycto.", "😀 café"):
            compare_compile(binary, source, "language", encoding)
            count += 1
    with tempfile.TemporaryDirectory() as directory:
        source_path = Path(directory) / "source.txt"
        candidate_path = Path(directory) / "candidate.txt"
        source = "Summarize ACME without speculation."
        source_path.write_text(source, encoding="utf-8")
        for candidate in (source, "Summarize ACME.", "Summarize OTHER without speculation."):
            candidate_path.write_text(candidate, encoding="utf-8")
            expected = check_candidate(source, candidate, required_literals=["ACME"])
            report = json.loads(json.dumps(asdict(expected)))
            report["checks_passed"] = expected.checks_passed
            result = invoke(binary, ["check", str(source_path), str(candidate_path),
                                     "--require", "ACME"])
            assert result.returncode == (0 if expected.checks_passed else 1)
            assert json.loads(result.stdout) == report
    print(json.dumps({"compile_comparisons": count, "analysis_comparisons": len(sources),
                      "candidate_comparisons": 3, "status": "passed"}))


if __name__ == "__main__":
    main()
