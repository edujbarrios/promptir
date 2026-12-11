"""Explicit observable validation checks, never a semantic-equivalence oracle."""

from dataclasses import dataclass
from typing import Literal

from .frontend import language_protection_reason
from .semantic import analyze, evidence_signature
from .tokenization import TokenCounter

ValidationStatus = Literal["unchanged", "rejected", "unverified"]


@dataclass(frozen=True)
class ValidationReport:
    status: ValidationStatus
    findings: tuple[str, ...]
    original_tokens: int | None
    candidate_tokens: int | None
    tokenizer: str | None


def validate(
    source: str, candidate: str, counter: TokenCounter | None = None,
) -> ValidationReport:
    """Audit an arbitrary candidate without authorizing its use."""
    before = counter.count(source) if counter is not None else None
    after = counter.count(candidate) if counter is not None else None
    name = counter.name if counter is not None else None
    if source == candidate:
        return ValidationReport("unchanged", (), before, after, name)
    findings: list[str] = []
    if not candidate.strip():
        findings.append("empty-candidate")
    if language_protection_reason(source) is not None:
        findings.append("protected-source-changed")
    if evidence_signature(analyze(source)) != evidence_signature(analyze(candidate)):
        findings.append("linguistic-evidence-changed")
    if before is not None and after is not None and after > before:
        findings.append("token-count-increased")
    if findings:
        return ValidationReport("rejected", tuple(findings), before, after, name)
    return ValidationReport(
        "unverified", ("semantic-equivalence-not-established",), before, after, name,
    )
