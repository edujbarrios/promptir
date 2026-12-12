"""Public Python API for PromptIR."""

from .compiler import Compiler, Mode
from .intent import IntentReport, WordBound, inspect_intent
from .ir import CompilationResult, Edit, PromptIR, Stats
from .language import CollapseRepeatedWords, CorrectCommonTypos
from .passes import OptimizationPass
from .project import ProjectEntry, ProjectReport, build_project, init_project
from .semantic import Evidence, EvidenceKind, SemanticAnalysis
from .structured import Segment, SegmentResult, StructuredResult, compile_segments
from .tokenization import TiktokenCounter, TokenCounter
from .validation import (
    CandidateIssue,
    CandidateReport,
    CandidateSelection,
    check_candidate,
    select_candidate,
)

__all__ = [
    "Compiler", "Mode", "CompilationResult", "Edit", "PromptIR", "Stats",
    "OptimizationPass", "TiktokenCounter", "TokenCounter",
    "Evidence", "EvidenceKind", "SemanticAnalysis",
    "CollapseRepeatedWords", "CorrectCommonTypos",
    "CandidateIssue", "CandidateReport", "check_candidate",
    "CandidateSelection", "select_candidate",
    "IntentReport", "WordBound", "inspect_intent",
    "Segment", "SegmentResult", "StructuredResult", "compile_segments",
    "ProjectEntry", "ProjectReport", "build_project", "init_project",
]
