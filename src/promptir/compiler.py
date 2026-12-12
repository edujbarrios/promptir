"""Deterministic optimization pipeline with explicit acceptance gates."""

from dataclasses import replace
from typing import Literal, Sequence

from .frontend import language_protection_reason, protection_reason
from .ir import CompilationResult, Edit, PromptIR, Stats
from .language import CollapseRepeatedWords, CorrectCommonTypos
from .passes import NormalizeWhitespace, OptimizationPass, RemovePolitePrefix
from .semantic import SemanticAnalysis, analyze, evidence_signature
from .tokenization import TokenCounter

Mode = Literal["conservative", "experimental", "language"]


class Compiler:
    """No network inference, hidden model calls, or semantic guarantees."""

    def __init__(
        self,
        *,
        mode: Mode = "conservative",
        counter: TokenCounter | None = None,
        passes: Sequence[OptimizationPass] | None = None,
        required_literals: Sequence[str] = (),
    ) -> None:
        if mode not in ("conservative", "experimental", "language"):
            raise ValueError(f"Unknown mode: {mode}")
        if isinstance(required_literals, str) or any(
            not isinstance(item, str) or not item for item in required_literals
        ):
            raise ValueError("required_literals must contain non-empty strings")
        self.required_literals = tuple(required_literals)
        self.mode = mode
        self.counter = counter
        default: list[OptimizationPass] = [NormalizeWhitespace()]
        if mode == "experimental":
            default.append(RemovePolitePrefix())
        if mode == "language":
            default.extend([CorrectCommonTypos(), CollapseRepeatedWords()])
        self.passes = tuple(default if passes is None else passes)

    def analyze(self, prompt: str) -> SemanticAnalysis:
        return analyze(prompt)

    def parse(self, prompt: str) -> PromptIR:
        if any(literal not in prompt for literal in self.required_literals):
            raise ValueError("A required literal is absent from the source")
        reason = (language_protection_reason(prompt) if self.mode == "language"
                  else protection_reason(prompt))
        return PromptIR(prompt, prompt, reason, analysis=self.analyze(prompt))

    def optimize(self, ir: PromptIR) -> PromptIR:
        if ir.protected_reason is not None:
            return ir
        for optimization in self.passes:
            candidate = optimization.apply(ir.text)
            if candidate == ir.text:
                continue
            lexical = self.mode == "language" and type(optimization) is CorrectCommonTypos
            accepted, reason = self._accept(ir.text, candidate, lexical=lexical)
            edit = Edit(optimization.name, accepted, reason, len(ir.text), len(candidate))
            ir = replace(
                ir,
                text=candidate if accepted else ir.text,
                edits=(*ir.edits, edit),
            )
        return ir

    def _accept(self, before: str, after: str, *, lexical: bool = False) -> tuple[bool, str]:
        if not after.strip():
            return False, "empty candidate"
        if lexical:
            if len(after) > len(before) + max(2, len(before) // 10):
                return False, "lexical growth budget exceeded"
        elif len(after) >= len(before):
            return False, "no character reduction"
        if any(before.count(literal) != after.count(literal)
               for literal in self.required_literals):
            return False, "required literal count changed"
        if evidence_signature(analyze(before)) != evidence_signature(analyze(after)):
            return False, "detected linguistic evidence changed"
        if self.counter is not None and self.counter.count(after) > self.counter.count(before):
            return False, "token count increased"
        if lexical:
            return True, "lexical policy and evidence gates passed; semantics not verified"
        return True, "size and evidence gates passed; semantic fidelity not independently verified"

    def compile(self, prompt: str) -> CompilationResult:
        ir = self.optimize(self.parse(prompt))
        original_tokens = self.counter.count(prompt) if self.counter is not None else None
        compiled_tokens = self.counter.count(ir.text) if self.counter is not None else None
        return CompilationResult(
            ir,
            Stats(
                len(prompt),
                len(ir.text),
                original_tokens,
                compiled_tokens,
                self.counter.name if self.counter is not None else None,
            ),
        )

    def compile_many(self, prompts: Sequence[str]) -> tuple[CompilationResult, ...]:
        """Compile a batch in order, reusing this compiler and its counter."""
        if isinstance(prompts, str):
            raise ValueError("prompts must be a sequence of strings, not a string")
        return tuple(self.compile(prompt) for prompt in prompts)
