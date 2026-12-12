import subprocess
import sys

import pytest

from promptir import Compiler, check_candidate


@pytest.mark.parametrize(("source", "candidate"), [
    ("Use {{ customer_id }}.", "Use {{ account_id }}."),
    ("Return 'approved'.", "Return 'denied'."),
    ("Send to team@example.org.", "Send to sales@example.org."),
    ("Use ACME-API.", "Use ACME-DB."),
    ("Wait 10 minutes.", "Wait 10 seconds."),
    ("Keep values >= 10.", "Keep values <= 10."),
    ("Summarize unless the report is empty.", "Summarize if the report is empty."),
    ("Resume salvo que falten datos.", "Resume si faltan datos."),
    ("Write before noon.", "Write after noon."),
    ("Use 500 EUR.", "Use 500 USD."),
    ("Use ${user_id}.", "Use ${other_id}."),
])
def test_changed_observable_evidence(source: str, candidate: str) -> None:
    assert not check_candidate(source, candidate).checks_passed


def test_compiler_preserves_explicit_literals_per_pass() -> None:
    source = "Please, summarize this."
    result = Compiler(mode="experimental", required_literals=["Please"]).compile(source)
    assert result.prompt == source
    assert result.ir.edits[-1].reason == "required literal count changed"


def test_whitespace_literal_is_preserved() -> None:
    source = "Summarize  this."
    result = Compiler(required_literals=["  "]).compile(source)
    assert result.prompt == source


def test_literal_configuration_error() -> None:
    with pytest.raises(ValueError):
        Compiler(required_literals=["missing"]).compile("Summarize.")
    with pytest.raises(ValueError):
        Compiler(required_literals="")
    with pytest.raises(ValueError):
        Compiler(required_literals=[""])


def test_literal_checks_do_not_prove_semantics() -> None:
    assert check_candidate("Describe cats.", "Describe dogs.").checks_passed


def test_cli_preserves_literal() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "promptir", "compile", "--mode", "experimental",
         "--require", "Please"],
        input=b"Please, summarize this.", capture_output=True, check=True,
    )
    assert result.stdout == b"Please, summarize this."


def test_invalid_boolean_budget() -> None:
    class Counter:
        name = "test"
        def count(self, text: str) -> int:
            return len(text.split())

    with pytest.raises(ValueError):
        check_candidate("a", "a", counter=Counter(), max_tokens=True)
