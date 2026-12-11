"""Deterministic optimization pipeline with explicit acceptance gates."""

from dataclasses import replace
from typing import Literal, Sequence

from .frontend import protection_reason
from .ir import CompilationResult, Edit, PromptIR, Stats
from .passes import NormalizeWhitespace, OptimizationPass, RemovePolitePrefix
from .semantic import SemanticAnalysis, analyze, evidence_signature
from .tokenization import TokenCounter

Mode = Literal["conservative", "experimental"]


class Compiler:
    """No network inference, hidden model calls, or semantic guarantees."""

    def __init__(
        self,
        *,
        mode: Mode = "conservative",
        counter: TokenCounter | None = None,
        passes: Sequence[OptimizationPass] | None = None,
    ) -> None:
        if mode not in ("conservative", "experimental"):
            raise ValueError(f"Unknown mode: {mode}")
        self.counter = counter
        default: list[OptimizationPass] = [NormalizeWhitespace()]
        if mode == "experimental":
            default.append(RemovePolitePrefix())
        self.passes = tuple(default if passes is None else passes)

    def analyze(self, prompt: str) -> SemanticAnalysis:
        return analyze(prompt)

    def parse(self, prompt: str) -> PromptIR:
        return PromptIR(prompt, prompt, protection_reason(prompt), analysis=self.analyze(prompt))

    def optimize(self, ir: PromptIR) -> PromptIR:
        if ir.protected_reason is not None:
            return ir
        for optimization in self.passes:
            candidate = optimization.apply(ir.text)
            if candidate == ir.text:
                continue
            accepted, reason = self._accept(ir.text, candidate)
            edit = Edit(optimization.name, accepted, reason, len(ir.text), len(candidate))
            ir = replace(
                ir,
                text=candidate if accepted else ir.text,
                edits=(*ir.edits, edit),
            )
        return ir

    def _accept(self, before: str, after: str) -> tuple[bool, str]:
        if not after.strip():
            return False, "empty candidate"
        if len(after) >= len(before):
            return False, "no character reduction"
        if evidence_signature(analyze(before)) != evidence_signature(analyze(after)):
            return False, "detected linguistic evidence changed"
        if self.counter is not None and self.counter.count(after) > self.counter.count(before):
            return False, "token count increased"
        return True, "size and evidence gates passed; semantic fidelity not independently verified"

    def compile(self, prompt: str) -> CompilationResult:
        ir = self.optimize(self.parse(prompt))
        original_tokens = self.counter.count(prompt) if self.counter else None
        compiled_tokens = self.counter.count(ir.text) if self.counter else None
        return CompilationResult(
            ir,
            Stats(
                len(prompt),
                len(ir.text),
                original_tokens,
                compiled_tokens,
                self.counter.name if self.counter else None,
            ),
        )
