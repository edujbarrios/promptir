use regex::Regex;
use serde::Serialize;
use std::sync::LazyLock;

static BOUND: LazyLock<Regex> = LazyLock::new(|| Regex::new(
    r"(?i)\b(?P<cue>at least|at most|no more than|exactly|al menos|como m[aá]ximo|no m[aá]s de|exactamente) +(?P<count>[0-9]{1,9}) +(?:words?|palabras?)\b"
).unwrap());

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct WordBound {
    pub start: usize,
    pub end: usize,
    pub text: String,
    pub minimum: Option<u32>,
    pub maximum: Option<u32>,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct IntentReport {
    pub word_bounds: Vec<WordBound>,
    pub possible_word_count_conflict: bool,
}

/// Advisory diagnostics only: quotation, scope and conditions are unresolved.
pub fn inspect_intent(text: &str) -> IntentReport {
    let offsets: Vec<usize> = text.char_indices().map(|(i, _)| i)
        .chain(std::iter::once(text.len())).collect();
    let word_bounds: Vec<_> = BOUND.captures_iter(text).map(|caps| {
        let m = caps.get(0).unwrap();
        let cue = caps["cue"].to_lowercase();
        let count = caps["count"].parse::<u32>().unwrap();
        let lower = matches!(cue.as_str(), "at least" | "al menos");
        let exact = matches!(cue.as_str(), "exactly" | "exactamente");
        WordBound {
            start: offsets.binary_search(&m.start()).unwrap(),
            end: offsets.binary_search(&m.end()).unwrap(),
            text: m.as_str().into(),
            minimum: (lower || exact).then_some(count),
            maximum: (!lower).then_some(count),
        }
    }).collect();
    let lower = word_bounds.iter().filter_map(|b| b.minimum).max();
    let upper = word_bounds.iter().filter_map(|b| b.maximum).min();
    IntentReport { word_bounds,
        possible_word_count_conflict: lower.zip(upper).is_some_and(|(lo, hi)| lo > hi) }
}
