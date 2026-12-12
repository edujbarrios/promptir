"""Versioned, source-grounded linguistic evidence; not a semantic parser."""

import re
from dataclasses import dataclass
from typing import Literal

EvidenceKind = Literal["goal", "constraint", "negation", "literal", "quantity", "ambiguity"]


@dataclass(frozen=True)
class Evidence:
    kind: EvidenceKind
    start: int
    end: int
    text: str
    rule: str


@dataclass(frozen=True)
class SemanticAnalysis:
    schema_version: str
    evidence: tuple[Evidence, ...]
    coverage: Literal["partial"] = "partial"


# Deliberately finite bilingual cue vocabulary; matches are not inferred instructions.
_RULES: tuple[tuple[EvidenceKind, str, re.Pattern[str]], ...] = (
    ("goal", "action-cue", re.compile(
        r"\b(?:summarize|explain|compare|write|create|translate|analyze|analyse|"
        r"evaluate|investigate|implement|list|describe|calculate|generate|"
        r"resume|resumir|explica|explicar|compara|comparar|escribe|escribir|"
        r"crea|crear|traduce|traducir|analiza|analizar|eval[uú]a|evaluar|"
        r"investiga|investigar|implementa|describe|calcula|genera)\b", re.I)),
    ("constraint", "requirement-cue", re.compile(
        r"\b(?:must not|must|only|exactly|at least|at most|without|"
        r"no more than|no less than|do not|never|avoid|require|should not|should|"
        r"unless|except|if|otherwise|before|after|instead of|"
        r"debe(?:n)?|solo|s[oó]lo|solamente|exactamente|al menos|como m[aá]ximo|"
        r"sin|no m[aá]s de|no menos de|evita|nunca|obligatorio|"
        r"salvo|excepto|a menos que|si|antes de|despu[eé]s de|en lugar de)\b", re.I)),
    ("negation", "negative-cue", re.compile(
        r"\b(?:do not|must not|cannot|can't|don't|never|not|no|nunca|jam[aá]s|sin)\b",
        re.I)),
    ("literal", "quoted-or-code", re.compile(
        r"\x60{3}[\s\S]*?\x60{3}|\x60[^\x60\r\n]+\x60|"
        r'"[^"\r\n]*"|“[^”]*”|«[^»]*»|https?://[^\s<>]+')),
    ("literal", "template-variable", re.compile(
        r"\{\{[^{}\r\n]+\}\}|\$\{[^{}\r\n]+\}|(?<!\{)\{[A-Za-z_][\w.]*\}(?!\})")),
    ("literal", "single-quoted", re.compile(
        r"(?<!\w)'[^'\r\n]+'(?!\w)|‘[^’\r\n]+’")),
    ("literal", "email-or-identifier", re.compile(
        r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b|"
        r"\b[A-Z][A-Z0-9]*(?:[-_][A-Z0-9]+)+\b")),
    ("quantity", "unit-cue", re.compile(
        r"(?<!\w)[+-]?\d+(?:[.,]\d+)*[ \t]*"
        r"(?:ms|seconds?|minutes?|hours?|days?|bytes?|KB|MB|GB|TB|"
        r"kg|mg|g|km|cm|mm|m|USD|EUR|GBP|segundos?|minutos?|horas?|d[ií]as?)\b",
        re.I)),
    ("quantity", "comparison-cue", re.compile(
        r"(?:<=|>=|!=|==|≤|≥|<|>)\s*[+-]?\d+(?:[.,]\d+)*")),
    ("quantity", "numeric-cue", re.compile(
        r"(?<!\w)[+-]?\d+(?:[.,]\d+)*(?:\s?%)?(?!\w)")),
    ("ambiguity", "reference-cue", re.compile(
        r"\b(?:as above|as before|same as before|it depends|maybe|"
        r"como antes|lo anterior|quiz[aá]s?|tal vez|eso|aquello)\b", re.I)),
)


def analyze(text: str) -> SemanticAnalysis:
    """Return exact source slices with Python Unicode code-point offsets."""
    found = [
        Evidence(kind, match.start(), match.end(), match.group(), rule)
        for kind, rule, pattern in _RULES
        for match in pattern.finditer(text)
    ]
    return SemanticAnalysis(
        "1.0", tuple(sorted(found, key=lambda e: (e.start, e.end, e.kind, e.rule)))
    )


def evidence_signature(analysis: SemanticAnalysis) -> tuple[tuple[str, str, str], ...]:
    """Ordered surface evidence, not a proof of semantic equivalence."""
    return tuple(
        (e.kind, e.rule, e.text if e.kind == "literal" else " ".join(e.text.split()))
        for e in analysis.evidence
    )
