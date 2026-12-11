"""Source-grounded segmentation and narrow duplicate-instruction projection."""

import re
from dataclasses import dataclass

from .frontend import protection_reason
from .semantic import analyze

_BOUNDARY = re.compile(r"(?<=[.!?]) +|\r\n|\r|\n")
_REPEAT_CUE = re.compile(
    r"\b(?:repeat|repeated|twice|again|each|every|emphasis|"
    r"repite|repetir|repetido|repetida|veces|cada|otra vez|[eé]nfasis)\b", re.I
)


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class Deletion:
    start: int
    end: int
    retained_start: int
    retained_end: int


@dataclass(frozen=True)
class Reconstruction:
    source: str
    candidate: str
    deletions: tuple[Deletion, ...] = ()


def segment(text: str) -> tuple[Segment, ...]:
    """Heuristic boundaries; spans exclude separators and index Unicode code points."""
    result: list[Segment] = []
    start = 0
    for boundary in _BOUNDARY.finditer(text):
        if boundary.start() > start:
            result.append(Segment(start, boundary.start(), text[start:boundary.start()]))
        start = boundary.end()
    if start < len(text):
        result.append(Segment(start, len(text), text[start:]))
    return tuple(result)


def _eligible(item: Segment) -> bool:
    # Narrow full, period-terminated imperative-like sentences; not a grammar parser.
    if not item.text.endswith(".") or len(item.text.split()) < 3:
        return False
    if not all(c.isalpha() or c in " ." for c in item.text):
        return False
    if "." in item.text[:-1]:
        return False
    evidence = analyze(item.text).evidence
    return bool(evidence) and all(e.kind == "goal" for e in evidence) and evidence[0].start == 0


def reconstruct(text: str) -> Reconstruction:
    """Remove adjacent exact duplicate goal sentences only in restricted prose."""
    if protection_reason(text) is not None or _REPEAT_CUE.search(text):
        return Reconstruction(text, text)
    # Disallow non-goal evidence anywhere; even other constraints may govern repetitions.
    if any(e.kind != "goal" for e in analyze(text).evidence):
        return Reconstruction(text, text)
    items = segment(text)
    if len(items) < 2 or not all(_eligible(item) for item in items):
        return Reconstruction(text, text)
    if items[0].start != 0 or items[-1].end != len(text):
        return Reconstruction(text, text)
    deletions: list[Deletion] = []
    retained = items[0]
    previous = items[0]
    for item in items[1:]:
        if item.text == retained.text:
            deletions.append(Deletion(previous.end, item.end, retained.start, retained.end))
        else:
            retained = item
        previous = item
    chunks: list[str] = []
    cursor = 0
    for deletion in deletions:
        chunks.append(text[cursor:deletion.start])
        cursor = deletion.end
    chunks.append(text[cursor:])
    return Reconstruction(text, "".join(chunks), tuple(deletions))


class RemoveDuplicateInstructions:
    name = "remove-duplicate-instructions"

    def apply(self, text: str) -> str:
        return reconstruct(text).candidate
