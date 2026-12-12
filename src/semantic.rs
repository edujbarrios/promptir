use fancy_regex::Regex as FancyRegex;
use regex::Regex;
use serde::Serialize;
use std::sync::LazyLock;

#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum EvidenceKind { Ambiguity, Constraint, Goal, Literal, Negation, Quantity }

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct Evidence {
    pub kind: EvidenceKind,
    pub start: usize,
    pub end: usize,
    pub text: String,
    pub rule: &'static str,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct SemanticAnalysis {
    pub schema_version: &'static str,
    pub evidence: Vec<Evidence>,
    pub coverage: &'static str,
}

type Rule = (EvidenceKind, &'static str, Regex);
static RULES: LazyLock<Vec<Rule>> = LazyLock::new(|| {
    use EvidenceKind::*;
    [
        (Goal, "action-cue", r"(?i)\b(?:summarize|explain|compare|write|create|translate|analyze|analyse|evaluate|investigate|implement|list|describe|calculate|generate|resume|resumir|explica|explicar|compara|comparar|escribe|escribir|crea|crear|traduce|traducir|analiza|analizar|eval[uú]a|evaluar|investiga|investigar|implementa|describe|calcula|genera)\b"),
        (Constraint, "requirement-cue", r"(?i)\b(?:must not|must|only|exactly|at least|at most|without|no more than|do not|never|avoid|require|debe(?:n)?|solo|s[oó]lo|solamente|exactamente|al menos|como m[aá]ximo|sin|no m[aá]s de|evita|nunca|obligatorio)\b"),
        (Negation, "negative-cue", r"(?i)\b(?:do not|must not|cannot|can't|don't|never|not|no|nunca|jam[aá]s|sin)\b"),
        (Literal, "quoted-or-code", r#"\x60{3}[\s\S]*?\x60{3}|\x60[^\x60\r\n]+\x60|"[^"\r\n]*"|“[^”]*”|«[^»]*»|https?://[^\s<>]+"#),
        (Ambiguity, "reference-cue", r"(?i)\b(?:as above|as before|same as before|it depends|maybe|como antes|lo anterior|quiz[aá]s?|tal vez|eso|aquello)\b"),
    ].into_iter().map(|(kind, name, pattern)| (kind, name, Regex::new(pattern).unwrap())).collect()
});
static QUANTITY: LazyLock<FancyRegex> = LazyLock::new(|| {
    FancyRegex::new(r"(?<!\w)[+-]?\d+(?:[.,]\d+)*(?:\s?%)?(?!\w)").unwrap()
});

/// Exact source slices; offsets are Unicode scalar indices, not byte offsets.
pub fn analyze(text: &str) -> SemanticAnalysis {
    let offsets: Vec<usize> = text.char_indices().map(|(i, _)| i)
        .chain(std::iter::once(text.len())).collect();
    let mut evidence = Vec::new();
    let mut push = |kind, rule, start, end| {
        evidence.push(Evidence {
            kind, rule, start: offsets.binary_search(&start).unwrap(),
            end: offsets.binary_search(&end).unwrap(), text: text[start..end].to_owned(),
        });
    };
    for (kind, name, pattern) in RULES.iter() {
        for found in pattern.find_iter(text) {
            push(*kind, *name, found.start(), found.end());
        }
    }
    // This bounded lookaround expression is static. If the regex engine
    // reports a resource error, omit the cue (coverage is always partial).
    for found in QUANTITY.find_iter(text) {
        match found {
            Ok(m) => push(EvidenceKind::Quantity, "numeric-cue", m.start(), m.end()),
            Err(_) => break,
        }
    }
    evidence.sort_by(|a, b| (a.start, a.end, a.kind, a.rule).cmp(&(b.start, b.end, b.kind, b.rule)));
    SemanticAnalysis { schema_version: "1.0", evidence, coverage: "partial" }
}

pub(crate) fn signature(analysis: &SemanticAnalysis) -> Vec<(EvidenceKind, &'static str, String)> {
    analysis.evidence.iter().map(|e| {
        let text = if e.kind == EvidenceKind::Literal { e.text.clone() }
            else { e.text.split_whitespace().collect::<Vec<_>>().join(" ") };
        (e.kind, e.rule, text)
    }).collect()
}
