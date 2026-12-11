"""Immutable intermediate representation and compilation report."""

from dataclasses import dataclass

from .semantic import SemanticAnalysis


@dataclass(frozen=True)
class Edit:
    """An accepted or rejected optimization attempt."""

    pass_name: str
    accepted: bool
    reason: str
    before_chars: int
    after_chars: int


@dataclass(frozen=True)
class PromptIR:
    """Lossless source, candidate text and optional source-grounded analysis."""

    source: str
    text: str
    protected_reason: str | None = None
    edits: tuple[Edit, ...] = ()
    analysis: SemanticAnalysis | None = None


@dataclass(frozen=True)
class Stats:
    original_chars: int
    compiled_chars: int
    original_tokens: int | None
    compiled_tokens: int | None
    tokenizer: str | None

    @property
    def tokens_saved(self) -> int | None:
        if self.original_tokens is None or self.compiled_tokens is None:
            return None
        return self.original_tokens - self.compiled_tokens


@dataclass(frozen=True)
class CompilationResult:
    ir: PromptIR
    stats: Stats

    @property
    def prompt(self) -> str:
        return self.ir.text
