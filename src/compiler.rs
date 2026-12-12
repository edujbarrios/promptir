use crate::{analyze, chars, semantic::signature, SemanticAnalysis, TokenCounter};
use regex::Regex;
use serde::{Deserialize, Serialize};
use std::sync::LazyLock;

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Mode {
    #[default]
    Conservative,
    Experimental,
    Language,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct Edit {
    pub pass_name: String,
    pub accepted: bool,
    pub reason: String,
    pub before_chars: usize,
    pub after_chars: usize,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct PromptIr {
    pub source: String,
    pub text: String,
    pub protected_reason: Option<String>,
    pub edits: Vec<Edit>,
    pub analysis: SemanticAnalysis,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct Stats {
    pub original_chars: usize,
    pub compiled_chars: usize,
    pub original_tokens: Option<usize>,
    pub compiled_tokens: Option<usize>,
    pub tokenizer: Option<String>,
}

impl Stats {
    pub fn tokens_saved(&self) -> Option<isize> {
        Some(self.original_tokens? as isize - self.compiled_tokens? as isize)
    }
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct CompilationResult {
    pub ir: PromptIr,
    pub stats: Stats,
}

impl CompilationResult {
    pub fn prompt(&self) -> &str { &self.ir.text }
}

pub trait OptimizationPass: Send + Sync {
    fn name(&self) -> &str;
    fn apply(&self, text: &str) -> String;
}

static LITERAL: LazyLock<Regex> = LazyLock::new(|| Regex::new(
    r"(?i)\b(?:verbatim|exact(?:ly)?|literal(?:ly|mente)?|whitespace|spaces?|spacing|espacios?|espaciado|textualmente|exactamente|tal cual|sin modificar|character(?:s)?|caracteres|format(?:ting|o)?|indent(?:ation)?|indentaci[oó]n)\b"
).unwrap());
static SPACES: LazyLock<Regex> = LazyLock::new(|| Regex::new(r" +").unwrap());
static POLITE: LazyLock<Regex> = LazyLock::new(|| Regex::new(
    r"(?i)^(?:could you please |would you please |please, |por favor, )"
).unwrap());

fn protection(text: &str, mode: Mode) -> Option<&'static str> {
    if text.is_empty() { return Some("empty input"); }
    if LITERAL.is_match(text) { return Some("possible literal or formatting requirement"); }
    let language = mode == Mode::Language;
    if text.chars().any(|c| !(c.is_alphabetic() || " .,?!¿¡".contains(c)
        || (language && ";:\r\n".contains(c)))) {
        return Some(if language { "non-prose or unsupported syntax" }
            else { "non-prose, multiline or unsupported syntax" });
    }
    if language && (text.contains('\r') || text.contains('\n'))
        && text.split(['\r', '\n']).any(|line| line.starts_with(' ') && !line.trim().is_empty()) {
        return Some("possible indentation requirement");
    }
    None
}

#[derive(Default)]
pub struct Compiler<'a> {
    pub mode: Mode,
    pub counter: Option<&'a dyn TokenCounter>,
    passes: Option<Vec<Box<dyn OptimizationPass>>>,
}

impl<'a> Compiler<'a> {
    pub fn new(mode: Mode) -> Self { Self { mode, ..Self::default() } }
    pub fn with_counter(mut self, counter: &'a dyn TokenCounter) -> Self {
        self.counter = Some(counter);
        self
    }
    /// Custom passes replace the default pipeline; they never receive the lexical growth allowance.
    pub fn with_passes(mut self, passes: Vec<Box<dyn OptimizationPass>>) -> Self {
        self.passes = Some(passes);
        self
    }
    pub fn analyze(&self, prompt: &str) -> SemanticAnalysis { analyze(prompt) }
    pub fn parse(&self, prompt: &str) -> PromptIr {
        PromptIr { source: prompt.into(), text: prompt.into(),
            protected_reason: protection(prompt, self.mode).map(str::to_owned),
            edits: Vec::new(), analysis: analyze(prompt) }
    }
    fn accept(&self, before: &str, after: &str, lexical: bool) -> (bool, &'static str) {
        if after.trim().is_empty() { return (false, "empty candidate"); }
        let (b, a) = (chars(before), chars(after));
        if lexical {
            if a > b.saturating_add(2.max(b / 10)) {
                return (false, "lexical growth budget exceeded");
            }
        } else if a >= b {
            return (false, "no character reduction");
        }
        if signature(&analyze(before)) != signature(&analyze(after)) {
            return (false, "detected linguistic evidence changed");
        }
        if self.counter.is_some_and(|c| c.count(after) > c.count(before)) {
            return (false, "token count increased");
        }
        (true, if lexical { "lexical policy and evidence gates passed; semantics not verified" }
            else { "size and evidence gates passed; semantic fidelity not independently verified" })
    }
    fn attempt(&self, ir: &mut PromptIr, name: &str, candidate: String, lexical: bool) {
        if candidate == ir.text { return; }
        let (accepted, reason) = self.accept(&ir.text, &candidate, lexical);
        ir.edits.push(Edit { pass_name: name.into(), accepted, reason: reason.into(),
            before_chars: chars(&ir.text), after_chars: chars(&candidate) });
        if accepted { ir.text = candidate; }
    }
    pub fn optimize(&self, mut ir: PromptIr) -> PromptIr {
        if ir.protected_reason.is_some() { return ir; }
        if let Some(passes) = &self.passes {
            for pass in passes {
                let candidate = pass.apply(&ir.text);
                self.attempt(&mut ir, pass.name(), candidate, false);
            }
            return ir;
        }
        let candidate = SPACES.replace_all(ir.text.trim_matches(' '), " ").into_owned();
        self.attempt(&mut ir, "normalize-whitespace", candidate, false);
        match self.mode {
            Mode::Conservative => {}
            Mode::Experimental => {
                let candidate = POLITE.replace(&ir.text, "").into_owned();
                self.attempt(&mut ir, "remove-polite-prefix", candidate, false);
            }
            Mode::Language => {
                let candidate = crate::language::correct_typos(&ir.text);
                self.attempt(&mut ir, "correct-common-typos", candidate, true);
                let candidate = crate::language::collapse_repeated(&ir.text);
                self.attempt(&mut ir, "collapse-repeated-words", candidate, false);
            }
        }
        ir
    }
    pub fn compile(&self, prompt: &str) -> CompilationResult {
        let ir = self.optimize(self.parse(prompt));
        let stats = Stats {
            original_chars: chars(prompt), compiled_chars: chars(&ir.text),
            original_tokens: self.counter.map(|c| c.count(prompt)),
            compiled_tokens: self.counter.map(|c| c.count(&ir.text)),
            tokenizer: self.counter.map(|c| c.name().into()),
        };
        CompilationResult { ir, stats }
    }
}
