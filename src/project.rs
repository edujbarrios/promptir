//! Explicit, versioned project configuration. Building never writes source files.
use crate::{check_candidate, inspect_intent, CandidateReport, CompilationResult, Compiler,
    IntentReport, Mode, TokenCounter};
use serde::{Deserialize, Serialize};
use std::collections::HashSet;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::{Component, Path};

const TEMPLATE: &str = r#"# PromptIR project
version = 1
mode = "conservative"
# encoding = "cl100k_base"
# max_tokens = 500
# fail_on_conflicts = true

[[prompts]]
path = "prompt.txt"
required_literals = []
"#;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ProjectConfig {
    pub version: u32,
    #[serde(default)]
    pub mode: Mode,
    pub encoding: Option<String>,
    pub max_tokens: Option<usize>,
    #[serde(default)]
    pub fail_on_conflicts: bool,
    pub prompts: Vec<PromptConfig>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PromptConfig {
    pub path: String,
    #[serde(default)]
    pub required_literals: Vec<String>,
}

#[derive(Debug, Serialize)]
pub struct ProjectEntry {
    pub path: String,
    pub compilation: CompilationResult,
    pub checks: CandidateReport,
    pub intent: IntentReport,
    pub passed: bool,
}

#[derive(Debug, Serialize)]
pub struct ProjectReport {
    pub schema_version: u32,
    pub mode: Mode,
    pub encoding: Option<String>,
    pub max_tokens: Option<usize>,
    pub passed: bool,
    pub entries: Vec<ProjectEntry>,
}

/// Create only the configuration; never replace an existing file.
pub fn init_project(path: &Path) -> Result<(), String> {
    let mut file = OpenOptions::new().write(true).create_new(true).open(path)
        .map_err(|e| format!("{}: {e}", path.display()))?;
    file.write_all(TEMPLATE.as_bytes()).map_err(|e| format!("{}: {e}", path.display()))
}

fn make_counter(encoding: Option<&str>) -> Result<Option<Box<dyn TokenCounter>>, String> {
    match encoding {
        None => Ok(None),
        #[cfg(feature = "tokens")]
        Some(name) => Ok(Some(Box::new(crate::TiktokenCounter::new(name)?))),
        #[cfg(not(feature = "tokens"))]
        Some(_) => Err("Build with the tokens feature to use encoding".into()),
    }
}

/// Compile an explicit project file list. Paths must remain within the config
/// directory, including after resolving symlinks. No output files are written.
/// Failed checks preserve their diagnostics; callers must inspect passed.
pub fn build_project(path: &Path) -> Result<ProjectReport, String> {
    let config_file = fs::canonicalize(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let root = config_file.parent().ok_or("Project has no parent directory")?;
    let text = fs::read_to_string(&config_file).map_err(|e| e.to_string())?;
    let config: ProjectConfig = toml::from_str(&text).map_err(|e| e.to_string())?;
    if config.version != 1 { return Err("Unsupported project version; expected 1".into()); }
    if config.prompts.is_empty() { return Err("Project requires at least one prompt".into()); }
    if config.max_tokens.is_some() && config.encoding.is_none() {
        return Err("max_tokens requires encoding".into());
    }
    let counter = make_counter(config.encoding.as_deref())?;
    let mut compiler = Compiler::new(config.mode);
    compiler.counter = counter.as_deref();
    let mut entries = Vec::with_capacity(config.prompts.len());
    let mut seen = HashSet::new();
    for prompt in &config.prompts {
        let relative = Path::new(&prompt.path);
        if prompt.path.is_empty() || relative.components().any(|c| !matches!(c, Component::Normal(_))) {
            return Err(format!("Expected a relative project file path: {}", prompt.path));
        }
        let resolved = fs::canonicalize(root.join(relative))
            .map_err(|e| format!("{}: {e}", prompt.path))?;
        if !resolved.starts_with(root) || resolved == config_file || !resolved.is_file() {
            return Err(format!("Prompt must be a regular file inside the project: {}", prompt.path));
        }
        if !seen.insert(resolved.clone()) { return Err(format!("Duplicate prompt: {}", prompt.path)); }
        let source = fs::read_to_string(&resolved).map_err(|e| format!("{}: {e}", prompt.path))?;
        let compilation = compiler.compile(&source);
        let required: Vec<_> = prompt.required_literals.iter().map(String::as_str).collect();
        let checks = check_candidate(&source, compilation.prompt(), &required,
            counter.as_deref(), config.max_tokens).map_err(|e| format!("{}: {e}", prompt.path))?;
        let intent = inspect_intent(&source);
        let passed = checks.checks_passed()
            && !(config.fail_on_conflicts && intent.possible_word_count_conflict);
        entries.push(ProjectEntry { path: prompt.path.clone(), compilation, checks, intent, passed });
    }
    Ok(ProjectReport { schema_version: 1, mode: config.mode, encoding: config.encoding,
        max_tokens: config.max_tokens, passed: entries.iter().all(|e| e.passed), entries })
}
