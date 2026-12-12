use promptir::{analyze, build_project, check_candidate, init_project, inspect_intent, select_candidate, Compiler, Mode, TokenCounter};
use serde_json::json;
use std::io::{self, Read, Write};
use std::path::Path;
use std::process::ExitCode;

const HELP: &str = "promptir compile [FILE|-] [--mode conservative|experimental|language] [--encoding NAME] [--stats]\npromptir analyze [FILE|-]\npromptir intent [FILE|-]\npromptir check SOURCE CANDIDATE [--require LITERAL] [--encoding NAME] [--max-tokens N]\npromptir select SOURCE CANDIDATE... --encoding NAME [--require LITERAL] [--max-tokens N]\npromptir init [PROJECT.toml]\npromptir build [PROJECT.toml]\npromptir doctor";

fn input(path: &str) -> Result<String, String> {
    if path == "-" {
        let mut bytes = Vec::new();
        io::stdin().read_to_end(&mut bytes).map_err(|e| e.to_string())?;
        String::from_utf8(bytes).map_err(|e| e.to_string())
    } else {
        std::fs::read_to_string(Path::new(path)).map_err(|e| e.to_string())
    }
}
fn write(text: &str) -> Result<(), String> {
    io::stdout().write_all(text.as_bytes()).map_err(|e| e.to_string())
}
fn make_counter(name: Option<&str>) -> Result<Option<Box<dyn TokenCounter>>, String> {
    match name {
        None => Ok(None),
        #[cfg(feature = "tokens")]
        Some(name) => Ok(Some(Box::new(promptir::TiktokenCounter::new(name)?))),
        #[cfg(not(feature = "tokens"))]
        Some(_) => Err("Build with the tokens feature to use --encoding".into()),
    }
}
fn value(args: &[String], index: &mut usize) -> Result<String, String> {
    *index += 1;
    args.get(*index).cloned().ok_or_else(|| "Missing option value".into())
}
fn run(args: &[String]) -> Result<u8, String> {
    let Some(command) = args.first().map(String::as_str) else {
        return Err(HELP.into());
    };
    if matches!(command, "-h" | "--help" | "help") || args.get(1).is_some_and(|a| a == "--help" || a == "-h") {
        write(&format!("{HELP}\n"))?;
        return Ok(0);
    }
    if command == "--version" {
        write(concat!("promptir ", env!("CARGO_PKG_VERSION"), "\n"))?;
        return Ok(0);
    }
    if command == "doctor" {
        if args.len() != 1 { return Err("doctor takes no arguments".into()); }
        let report = json!({
            "version": env!("CARGO_PKG_VERSION"), "os": std::env::consts::OS,
            "architecture": std::env::consts::ARCH, "tokens": cfg!(feature = "tokens"),
            "project_schema": 1, "local_only": true,
        });
        write(&format!("{report}\n"))?;
        return Ok(0);
    }
    if matches!(command, "init" | "build") {
        if args.len() > 2 || args.get(1).is_some_and(|s| s.starts_with('-')) {
            return Err("Expected at most one project configuration path".into());
        }
        let path = Path::new(args.get(1).map(String::as_str).unwrap_or("promptir.toml"));
        if command == "init" {
            init_project(path)?;
            eprintln!("Created {}", path.display());
            return Ok(0);
        }
        let report = build_project(path)?;
        let output = serde_json::to_string_pretty(&report).map_err(|e| e.to_string())?;
        write(&format!("{output}\n"))?;
        return Ok(if report.passed { 0 } else { 1 });
    }
    if !matches!(command, "compile" | "analyze" | "intent" | "check" | "select") {
        return Err(format!("Unknown command: {command}\n{HELP}"));
    }
    let mut files = Vec::new();
    let mut mode = Mode::Conservative;
    let mut encoding = None;
    let mut stats = false;
    let mut literals = Vec::new();
    let mut max_tokens = None;
    let mut index = 1;
    let mut positional = false;
    while index < args.len() {
        let arg = &args[index];
        if positional { files.push(arg.clone()); }
        else {
            match arg.as_str() {
                "--" => positional = true,
                "--mode" if command == "compile" => {
                    mode = match value(args, &mut index)?.as_str() {
                        "conservative" => Mode::Conservative,
                        "experimental" => Mode::Experimental,
                        "language" => Mode::Language,
                        _ => return Err("Unknown mode".into()),
                    };
                }
                "--encoding" if matches!(command, "compile" | "check" | "select") =>
                    encoding = Some(value(args, &mut index)?),
                "--stats" if command == "compile" => stats = true,
                "--require" if matches!(command, "check" | "select") => literals.push(value(args, &mut index)?),
                "--max-tokens" if matches!(command, "check" | "select") => {
                    max_tokens = Some(value(args, &mut index)?.parse::<usize>()
                        .map_err(|_| "max_tokens must be a non-negative integer".to_owned())?);
                }
                s if s.starts_with('-') && s != "-" => return Err(format!("Unknown option: {s}")),
                _ => files.push(arg.clone()),
            }
        }
        index += 1;
    }
    let counter = make_counter(encoding.as_deref())?;
    if command == "select" {
        if files.len() < 2 || files.iter().any(|f| f == "-") {
            return Err("select requires a source and at least one candidate file".into());
        }
        let counter = counter.as_deref().ok_or("select requires --encoding")?;
        let source = input(&files[0])?;
        let candidates = files[1..].iter().map(|f| input(f)).collect::<Result<Vec<_>, _>>()?;
        let choices: Vec<_> = candidates.iter().map(String::as_str).collect();
        let required: Vec<_> = literals.iter().map(String::as_str).collect();
        let selection = select_candidate(&source, &choices, counter, &required, max_tokens)?;
        let mut data = serde_json::to_value(&selection).map_err(|e| e.to_string())?;
        data["selected_report"]["checks_passed"] = json!(selection.selected_report.checks_passed());
        for (index, report) in selection.reports.iter().enumerate() {
            data["reports"][index]["checks_passed"] = json!(report.checks_passed());
        }
        write(&format!("{data}\n"))?;
        return Ok(if selection.selected_report.checks_passed() { 0 } else { 1 });
    }
    if command == "check" {
        if files.len() != 2 || files.iter().any(|f| f == "-") {
            return Err("check requires two file paths".into());
        }
        let source = input(&files[0])?;
        let candidate = input(&files[1])?;
        let required: Vec<_> = literals.iter().map(String::as_str).collect();
        let report = check_candidate(&source, &candidate, &required, counter.as_deref(), max_tokens)?;
        let mut data = serde_json::to_value(&report).map_err(|e| e.to_string())?;
        data["checks_passed"] = json!(report.checks_passed());
        write(&format!("{data}\n"))?;
        return Ok(if report.checks_passed() { 0 } else { 1 });
    }
    if files.len() > 1 { return Err("Expected at most one file".into()); }
    let source = input(files.first().map(String::as_str).unwrap_or("-"))?;
    if command == "analyze" || command == "intent" {
        let data = if command == "analyze" { serde_json::to_string(&analyze(&source)) }
            else { serde_json::to_string(&inspect_intent(&source)) };
        write(&format!("{}\n", data.map_err(|e| e.to_string())?))?;
        return Ok(0);
    }
    let mut compiler = Compiler::new(mode);
    compiler.counter = counter.as_deref();
    let result = compiler.compile(&source);
    write(result.prompt())?;
    if stats {
        let mut data = serde_json::to_value(&result.stats).map_err(|e| e.to_string())?;
        data["tokens_saved"] = json!(result.stats.tokens_saved());
        data["protected_reason"] = json!(result.ir.protected_reason);
        data["edits"] = json!(result.ir.edits);
        eprintln!("{data}");
    }
    Ok(0)
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match run(&args) {
        Ok(code) => ExitCode::from(code),
        Err(error) => {
            eprintln!("promptir: {error}");
            ExitCode::from(2)
        }
    }
}
