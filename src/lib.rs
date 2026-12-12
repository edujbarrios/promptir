//! Local, deterministic prompt compilation. Observable checks are not a
//! guarantee of semantic equivalence or a security boundary.
#![forbid(unsafe_code)]

mod compiler;
mod intent;
mod language;
mod project;
mod semantic;
mod structured;
mod tokenization;
mod validation;

pub use compiler::{Compiler, CompilationResult, Edit, Mode, OptimizationPass, PromptIr, Stats};
pub use project::{build_project, init_project, ProjectConfig, ProjectEntry, ProjectReport, PromptConfig};
pub use intent::{inspect_intent, IntentReport, WordBound};
pub use semantic::{analyze, Evidence, EvidenceKind, SemanticAnalysis};
pub use structured::{compile_segments, Segment, SegmentKind, SegmentResult, StructuredResult};
#[cfg(feature = "tokens")]
pub use tokenization::TiktokenCounter;
pub use tokenization::TokenCounter;
pub use validation::{check_candidate, select_candidate, CandidateIssue, CandidateReport,
                     CandidateSelection};

pub(crate) fn chars(text: &str) -> usize {
    text.chars().count()
}
