"""Structured prompts: optimize instructions without touching opaque data."""

from dataclasses import dataclass
from typing import Literal, Sequence

from .compiler import Compiler
from .ir import CompilationResult

SegmentKind = Literal["instruction", "data"]


@dataclass(frozen=True)
class Segment:
    kind: SegmentKind
    text: str

    def __post_init__(self) -> None:
        if self.kind not in ("instruction", "data"):
            raise ValueError(f"Unknown segment kind: {self.kind}")


@dataclass(frozen=True)
class SegmentResult:
    source: Segment
    output: Segment
    compilation: CompilationResult | None


@dataclass(frozen=True)
class StructuredResult:
    segments: tuple[SegmentResult, ...]

    @property
    def output(self) -> tuple[Segment, ...]:
        return tuple(segment.output for segment in self.segments)


def compile_segments(
    segments: Sequence[Segment], *, compiler: Compiler | None = None,
) -> StructuredResult:
    """Compile explicitly labeled instructions and preserve data verbatim.

    Boundaries and order are retained; no implicit separator is inserted.
    Per-segment counts are not the token count of a concatenated/chat prompt.
    Segmentation is supplied by the caller, not inferred from untrusted input.
    This is not a prompt-injection defense or a semantic guarantee.
    """
    engine = compiler if compiler is not None else Compiler()
    results: list[SegmentResult] = []
    for segment in segments:
        if segment.kind == "data":
            results.append(SegmentResult(segment, segment, None))
        else:
            compiled = engine.compile(segment.text)
            results.append(SegmentResult(
                segment, Segment(segment.kind, compiled.prompt), compiled,
            ))
    return StructuredResult(tuple(results))
