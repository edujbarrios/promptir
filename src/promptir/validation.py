"""Local checks for prompt candidates produced by any optimizer.

Passing these checks does not establish semantic equivalence or safety.
"""

from dataclasses import dataclass
from typing import Sequence

from .semantic import analyze, evidence_signature
from .tokenization import TokenCounter


@dataclass(frozen=True)
class CandidateIssue:
    code: str
    message: str


@dataclass(frozen=True)
class CandidateReport:
    issues: tuple[CandidateIssue, ...]
    original_tokens: int | None
    candidate_tokens: int | None
    tokenizer: str | None

    @property
    def checks_passed(self) -> bool:
        return not self.issues


def check_candidate(
    source: str,
    candidate: str,
    *,
    required_literals: Sequence[str] = (),
    counter: TokenCounter | None = None,
    max_tokens: int | None = None,
) -> CandidateReport:
    """Check observable invariants without rewriting or sending either prompt.

    Required literals are case-sensitive substrings of the source; their
    non-overlapping occurrence counts must match in the candidate. Their
    relative positions are not checked. Detected linguistic evidence must
    retain its ordered signature. A supplied counter rejects token growth;
    an optional absolute budget also requires a counter.

    Invalid configuration raises ValueError. Counter errors propagate.
    Passing is not a semantic or security guarantee.
    """
    if isinstance(required_literals, str):
        raise ValueError("required_literals must be a sequence of strings, not a string")
    if max_tokens is not None and (type(max_tokens) is not int or max_tokens < 0 or counter is None):
        raise ValueError("max_tokens must be non-negative and requires a token counter")

    issues: list[CandidateIssue] = []
    if not candidate.strip():
        issues.append(CandidateIssue("empty_candidate", "Candidate is empty or whitespace"))
    if evidence_signature(analyze(source)) != evidence_signature(analyze(candidate)):
        issues.append(CandidateIssue(
            "evidence_changed", "Ordered detected linguistic evidence differs"
        ))

    for index, literal in enumerate(required_literals):
        if not isinstance(literal, str) or not literal or literal not in source:
            raise ValueError(f"Required literal at index {index} is empty or absent from source")
        before = source.count(literal)
        after = candidate.count(literal)
        if before != after:
            issues.append(CandidateIssue(
                "literal_count_changed",
                f"Required literal at index {index}: expected {before}, found {after}",
            ))

    original_tokens = candidate_tokens = None
    tokenizer = None
    if counter is not None:
        tokenizer = counter.name
        original_tokens = counter.count(source)
        candidate_tokens = counter.count(candidate)
        if candidate_tokens > original_tokens:
            issues.append(CandidateIssue("token_growth", "Candidate uses more tokens than source"))
        if max_tokens is not None and candidate_tokens > max_tokens:
            issues.append(CandidateIssue("token_budget_exceeded", "Candidate exceeds token budget"))

    return CandidateReport(tuple(issues), original_tokens, candidate_tokens, tokenizer)


@dataclass(frozen=True)
class CandidateSelection:
    prompt: str
    selected_index: int | None
    selected_report: CandidateReport
    reports: tuple[CandidateReport, ...]


def select_candidate(
    source: str,
    candidates: Sequence[str],
    *,
    counter: TokenCounter,
    required_literals: Sequence[str] = (),
    max_tokens: int | None = None,
) -> CandidateSelection:
    """Choose the lowest-token candidate passing all observable checks.

    Prefer the source on equal token counts, and the earliest candidate on
    ties between strictly smaller candidates. If no candidate passes, return
    the original even if it exceeds the budget: inspect selected_report.
    No inference, semantic validation or provider-specific framing is done.
    """
    if isinstance(candidates, str):
        raise ValueError("candidates must be a sequence of strings, not a string")
    selected = source
    selected_index: int | None = None
    selected_report = check_candidate(
        source, source, counter=counter, required_literals=required_literals, max_tokens=max_tokens,
    )
    reports: list[CandidateReport] = []
    for index, candidate in enumerate(candidates):
        report = check_candidate(
            source, candidate, counter=counter,
            required_literals=required_literals, max_tokens=max_tokens,
        )
        reports.append(report)
        tokens = report.candidate_tokens
        best_tokens = selected_report.candidate_tokens
        if report.checks_passed and tokens is not None and best_tokens is not None:
            if tokens < best_tokens:
                selected, selected_index, selected_report = candidate, index, report
    return CandidateSelection(selected, selected_index, selected_report, tuple(reports))
