use crate::{CompilationResult, Compiler};
use serde::Serialize;

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum SegmentKind { Instruction, Data }

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct Segment {
    pub kind: SegmentKind,
    pub text: String,
}

impl Segment {
    pub fn new(kind: SegmentKind, text: impl Into<String>) -> Self {
        Self { kind, text: text.into() }
    }
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct SegmentResult {
    pub source: Segment,
    pub output: Segment,
    pub compilation: Option<CompilationResult>,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct StructuredResult {
    pub segments: Vec<SegmentResult>,
}

impl StructuredResult {
    pub fn output(&self) -> impl Iterator<Item = &Segment> {
        self.segments.iter().map(|s| &s.output)
    }
}

/// Preserve caller-declared data exactly. Not a prompt-injection defense.
pub fn compile_segments(segments: &[Segment], compiler: &Compiler<'_>) -> StructuredResult {
    StructuredResult { segments: segments.iter().map(|segment| {
        let compilation = (segment.kind == SegmentKind::Instruction)
            .then(|| compiler.compile(&segment.text));
        let output = compilation.as_ref()
            .map(|c| Segment::new(segment.kind, c.prompt()))
            .unwrap_or_else(|| segment.clone());
        SegmentResult { source: segment.clone(), output, compilation }
    }).collect() }
}
