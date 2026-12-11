"""Small, independently testable optimization passes."""

import re
from typing import Protocol


class OptimizationPass(Protocol):
    @property
    def name(self) -> str: ...

    def apply(self, text: str) -> str: ...


class NormalizeWhitespace:
    name = "normalize-whitespace"

    def apply(self, text: str) -> str:
        return re.sub(r" +", " ", text.strip(" "))


class RemovePolitePrefix:
    """Opt-in heuristic. Tone can be part of intent; never enabled by default."""

    name = "remove-polite-prefix"
    _prefix = re.compile(
        r"^(?:could you please |would you please |please, |por favor, )",
        re.IGNORECASE,
    )

    def apply(self, text: str) -> str:
        return self._prefix.sub("", text, count=1)
