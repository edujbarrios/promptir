use crate::{analyze, semantic::signature, TokenCounter};
use serde::Serialize;

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct CandidateIssue {
    pub code: &'static str,
    pub message: String,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct CandidateReport {
    pub issues: Vec<CandidateIssue>,
    pub original_tokens: Option<usize>,
    pub candidate_tokens: Option<usize>,
    pub tokenizer: Option<String>,
}

impl CandidateReport {
    pub fn checks_passed(&self) -> bool { self.issues.is_empty() }
}

/// Checks observed lexical invariants, not semantic equivalence.
pub fn check_candidate(
    source: &str, candidate: &str, required_literals: &[&str],
    counter: Option<&dyn TokenCounter>, max_tokens: Option<usize>,
) -> Result<CandidateReport, String> {
    if max_tokens.is_some() && counter.is_none() {
        return Err("max_tokens requires a token counter".into());
    }
    let mut issues = Vec::new();
    let mut issue = |code, message: String| issues.push(CandidateIssue { code, message });
    if candidate.trim().is_empty() {
        issue("empty_candidate", "Candidate is empty or whitespace".into());
    }
    if signature(&analyze(source)) != signature(&analyze(candidate)) {
        issue("evidence_changed", "Ordered detected linguistic evidence differs".into());
    }
    for (index, literal) in required_literals.iter().enumerate() {
        if literal.is_empty() || !source.contains(*literal) {
            return Err(format!("Required literal at index {index} is empty or absent from source"));
        }
        let before = source.matches(*literal).count();
        let after = candidate.matches(*literal).count();
        if before != after {
            issue("literal_count_changed",
                format!("Required literal at index {index}: expected {before}, found {after}"));
        }
    }
    let original_tokens = counter.map(|c| c.count(source));
    let candidate_tokens = counter.map(|c| c.count(candidate));
    if original_tokens.zip(candidate_tokens).is_some_and(|(a, b)| b > a) {
        issue("token_growth", "Candidate uses more tokens than source".into());
    }
    if max_tokens.zip(candidate_tokens).is_some_and(|(a, b)| b > a) {
        issue("token_budget_exceeded", "Candidate exceeds token budget".into());
    }
    Ok(CandidateReport { issues, original_tokens, candidate_tokens,
        tokenizer: counter.map(|c| c.name().into()) })
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct CandidateSelection {
    pub prompt: String,
    pub selected_index: Option<usize>,
    pub selected_report: CandidateReport,
    pub reports: Vec<CandidateReport>,
}

/// Select the smallest checked candidate, preserving source on ties/failure.
/// The fallback may exceed the budget; inspect selected_report.
pub fn select_candidate(
    source: &str, candidates: &[&str], counter: &dyn TokenCounter,
    required_literals: &[&str], max_tokens: Option<usize>,
) -> Result<CandidateSelection, String> {
    let mut selected = CandidateSelection {
        prompt: source.into(), selected_index: None,
        selected_report: check_candidate(source, source, required_literals, Some(counter), max_tokens)?,
        reports: Vec::with_capacity(candidates.len()),
    };
    for (index, candidate) in candidates.iter().enumerate() {
        let report = check_candidate(source, candidate, required_literals, Some(counter), max_tokens)?;
        if report.checks_passed() && report.candidate_tokens < selected.selected_report.candidate_tokens {
            selected.prompt = (*candidate).into();
            selected.selected_index = Some(index);
            selected.selected_report = report.clone();
        }
        selected.reports.push(report);
    }
    Ok(selected)
}
