"""Conservative diagnostics for explicit, source-grounded numeric conflicts."""

import re
from dataclasses import dataclass

# Deliberately restricted to unambiguous integer word-count phrases.
# Bounds may belong to different tasks, so findings are warnings, not errors.
_BOUND = re.compile(
    r"\b(?P<cue>at least|at most|no more than|exactly|al menos|"
    r"como m[aá]ximo|no m[aá]s de|exactamente) +"
    r"(?P<count>[0-9]{1,9}) +(?:words?|palabras?)\b", re.I,
)
_LOWER = frozenset(("at least", "al menos"))
_EXACT = frozenset(("exactly", "exactamente"))


@dataclass(frozen=True)
class WordBound:
    start: int
    end: int
    text: str
    minimum: int | None
    maximum: int | None


@dataclass(frozen=True)
class IntentReport:
    word_bounds: tuple[WordBound, ...]
    possible_word_count_conflict: bool


def inspect_intent(text: str) -> IntentReport:
    """Extract explicit word bounds and warn about incompatible intervals.

    Scope, quotation, conditional instructions, and references are not resolved.
    A conflict may be intentional across different deliverables. The report
    is advisory and never changes the prompt.
    """
    bounds: list[WordBound] = []
    for match in _BOUND.finditer(text):
        cue = match.group("cue").lower()
        count = int(match.group("count"))
        minimum = count if cue in _LOWER or cue in _EXACT else None
        maximum = count if cue not in _LOWER else None
        bounds.append(WordBound(
            match.start(), match.end(), match.group(), minimum, maximum,
        ))
    lower = [bound.minimum for bound in bounds if bound.minimum is not None]
    upper = [bound.maximum for bound in bounds if bound.maximum is not None]
    return IntentReport(tuple(bounds), bool(lower and upper and max(lower) > min(upper)))
