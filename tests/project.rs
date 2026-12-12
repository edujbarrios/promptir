use promptir::{build_project, init_project};
use std::fs;
use std::process::Command;

fn project(config: &str) -> tempfile::TempDir {
    let dir = tempfile::tempdir().unwrap();
    fs::write(dir.path().join("promptir.toml"), config).unwrap();
    fs::write(dir.path().join("prompt.txt"), "  Summarize   the report.  ").unwrap();
    dir
}

const CONFIG: &str = r#"
version = 1
[[prompts]]
path = "prompt.txt"
required_literals = ["report"]
"#;

#[test]
fn build_preserves_sources_and_reports_checks() {
    let dir = project(CONFIG);
    let path = dir.path().join("promptir.toml");
    let result = build_project(&path).unwrap();
    assert!(result.passed);
    assert_eq!(result.entries[0].compilation.prompt(), "Summarize the report.");
    assert_eq!(fs::read_to_string(dir.path().join("prompt.txt")).unwrap(),
        "  Summarize   the report.  ");
}

#[test]
fn rejects_bad_configs() {
    for config in [
        "version=2\nprompts=[]",
        "version=1\nprompts=[]",
        "version=1\nmax_tokens=10\n[[prompts]]\npath=\"prompt.txt\"",
        "version=1\n[[prompts]]\npath=\"../prompt.txt\"",
        "version=1\n[[prompts]]\npath=\"prompt.txt\"\n[[prompts]]\npath=\"prompt.txt\"",
        "version=1\n[[prompts]]\npath=\"missing.txt\"",
        "version=1\n[[prompts]]\npath=\"promptir.toml\"",
        "version=1\nunknown=true\n[[prompts]]\npath=\"prompt.txt\"",
        "version=1\n[[prompts]]\npath=\"prompt.txt\"\nrequired_literals=[\"absent\"]",
    ] {
        let dir = project(config);
        assert!(build_project(&dir.path().join("promptir.toml")).is_err(), "{config}");
    }
}

#[cfg(unix)]
#[test]
fn rejects_symlink_escape() {
    let dir = project(CONFIG);
    let outside = tempfile::tempdir().unwrap();
    let target = outside.path().join("external.txt");
    fs::write(&target, "External data").unwrap();
    fs::remove_file(dir.path().join("prompt.txt")).unwrap();
    std::os::unix::fs::symlink(target, dir.path().join("prompt.txt")).unwrap();
    assert!(build_project(&dir.path().join("promptir.toml")).is_err());
}

#[test]
fn init_does_not_overwrite() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("promptir.toml");
    init_project(&path).unwrap();
    let first = fs::read(&path).unwrap();
    assert!(init_project(&path).is_err());
    assert_eq!(fs::read(path).unwrap(), first);
}

#[test]
fn strict_conflict_policy_and_failed_literal_checks() {
    let dir = project("version=1\nfail_on_conflicts=true\n[[prompts]]\npath=\"prompt.txt\"");
    fs::write(dir.path().join("prompt.txt"), "Write at least 100 words and at most 50 words.").unwrap();
    let report = build_project(&dir.path().join("promptir.toml")).unwrap();
    assert!(!report.passed);
    assert!(report.entries[0].intent.possible_word_count_conflict);

    let dir = project("version=1\nmode=\"language\"\n[[prompts]]\npath=\"prompt.txt\"\nrequired_literals=[\"teh\"]");
    fs::write(dir.path().join("prompt.txt"), "Explain teh structure.").unwrap();
    let report = build_project(&dir.path().join("promptir.toml")).unwrap();
    assert!(!report.passed);
    assert!(!report.entries[0].checks.checks_passed());
}

#[cfg(feature = "tokens")]
#[test]
fn explicit_budget_policy() {
    let dir = project("version=1\nencoding=\"cl100k_base\"\nmax_tokens=1\n[[prompts]]\npath=\"prompt.txt\"");
    let report = build_project(&dir.path().join("promptir.toml")).unwrap();
    assert!(!report.passed);
    assert!(report.entries[0].checks.issues.iter().any(|issue| issue.code == "token_budget_exceeded"));
}

#[test]
fn cli_project_and_doctor() {
    let dir = project(CONFIG);
    let binary = env!("CARGO_BIN_EXE_promptir");
    let result = Command::new(binary).arg("build").current_dir(dir.path()).output().unwrap();
    assert!(result.status.success(), "{:?}", result.stderr);
    let data: serde_json::Value = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(data["passed"], true);
    assert_eq!(data["entries"][0]["compilation"]["ir"]["text"], "Summarize the report.");
    let doctor = Command::new(binary).arg("doctor").output().unwrap();
    assert!(doctor.status.success());
    let data: serde_json::Value = serde_json::from_slice(&doctor.stdout).unwrap();
    assert_eq!(data["local_only"], true);
    assert_eq!(data["tokens"], cfg!(feature = "tokens"));
    let bad = Command::new(binary).args(["init", "promptir.toml"])
        .current_dir(dir.path()).output().unwrap();
    assert_eq!(bad.status.code(), Some(2));
}

#[cfg(feature = "tokens")]
#[test]
fn cli_select_preserves_checks() {
    let dir = project(CONFIG);
    fs::write(dir.path().join("source.txt"), "Summarize the long report without speculation.").unwrap();
    fs::write(dir.path().join("bad.txt"), "Summarize report.").unwrap();
    fs::write(dir.path().join("good.txt"), "Summarize report without speculation.").unwrap();
    let result = Command::new(env!("CARGO_BIN_EXE_promptir"))
        .args(["select", "source.txt", "bad.txt", "good.txt", "--encoding", "cl100k_base", "--require", "report"])
        .current_dir(dir.path()).output().unwrap();
    assert!(result.status.success(), "{:?}", result.stderr);
    let data: serde_json::Value = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(data["selected_index"], 1);
    assert_eq!(data["reports"][0]["checks_passed"], false);
}
