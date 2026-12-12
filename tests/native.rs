use promptir::{
    analyze, check_candidate, compile_segments, inspect_intent, select_candidate, Compiler,
    Mode, OptimizationPass, Segment, SegmentKind, TokenCounter,
};

struct Words;
impl TokenCounter for Words {
    fn name(&self) -> &str { "test-words" }
    fn count(&self, text: &str) -> usize { text.split_whitespace().count() }
}

#[test]
fn normalization_and_protection() {
    let compiler = Compiler::default();
    let result = compiler.compile("  Summarize   this. ");
    assert_eq!(result.prompt(), "Summarize this.");
    assert_eq!(result.ir.source, "  Summarize   this. ");
    assert_eq!(result.stats.tokens_saved(), None);
    assert_eq!(compiler.compile(result.prompt()).prompt(), result.prompt());
    for text in ["Return exactly  two spaces.", "print(  x  )", "Line one\r\n  Line two",
        "Use  42 items.", "https://example.com/a", "Unicode\u{301}  combining mark", ""] {
        let result = compiler.compile(text);
        assert_eq!(result.prompt(), text);
        assert!(result.ir.protected_reason.is_some());
    }
}

#[test]
fn lexical_modes() {
    let source = "Could you please summarize the text.";
    assert_eq!(Compiler::default().compile(source).prompt(), source);
    assert_eq!(Compiler::new(Mode::Experimental).compile(source).prompt(), "summarize the text.");
    let language = Compiler::new(Mode::Language);
    assert_eq!(language.compile("Explica la la estrucutra del proeycto.").prompt(),
        "Explica la estructura del proyecto.");
    assert_eq!(language.compile("Explain teh teh strucutre.").prompt(), "Explain the structure.");
    let source = "  Explain teh\n  strucutre.";
    assert_eq!(language.compile(source).prompt(), source);
}

struct Unsafe;
impl OptimizationPass for Unsafe {
    fn name(&self) -> &str { "unsafe-test" }
    fn apply(&self, text: &str) -> String { text.replace("Do not ", "") }
}

#[test]
fn evidence_gate() {
    let result = Compiler::default().with_passes(vec![Box::new(Unsafe)])
        .compile("Do not summarize this.");
    assert_eq!(result.prompt(), "Do not summarize this.");
    assert!(!result.ir.edits[0].accepted);
    let source = "😀 Explica eso como antes. Return exactly 3 items, including \"café\".";
    for evidence in analyze(source).evidence {
        assert_eq!(source.chars().skip(evidence.start).take(evidence.end - evidence.start)
            .collect::<String>(), evidence.text);
    }
}

#[test]
fn candidate_selection() {
    let result = select_candidate("Summarize the long report without speculation.",
        &["Summarize report.", "Summarize report without speculation."], &Words,
        &["report"], None).unwrap();
    assert_eq!(result.selected_index, Some(1));
    assert!(!result.reports[0].checks_passed());
    assert!(result.selected_report.checks_passed());
    let report = check_candidate("Use XYZ and XYZ.", "Use XYZ.", &["XYZ"], None, None).unwrap();
    assert!(!report.checks_passed());
    assert!(check_candidate("Hello", "Hello", &[], None, Some(1)).is_err());
    let fallback = select_candidate("Use XYZ.", &["XYZ"], &Words, &["Use"], Some(1)).unwrap();
    assert_eq!(fallback.selected_index, None);
    assert!(!fallback.selected_report.checks_passed());
    assert_eq!(select_candidate("Use XYZ.", &["Use XYZ!"], &Words, &[], None)
        .unwrap().selected_index, None);
}

#[test]
fn structure_and_conflicts() {
    let segments = [Segment::new(SegmentKind::Instruction, "  Summarize   this. "),
        Segment::new(SegmentKind::Data, "\r\n  { \"id\": 42 }\n\t")];
    let result = compile_segments(&segments, &Compiler::default());
    let output: Vec<_> = result.output().collect();
    assert_eq!(output[0].text, "Summarize this.");
    assert_eq!(output[1], &segments[1]);
    assert!(result.segments[1].compilation.is_none());
    assert!(inspect_intent("Escribe al menos 100 palabras y como máximo 50 palabras.")
        .possible_word_count_conflict);
    assert!(!inspect_intent("Write at least 10 words and at most 20 words.")
        .possible_word_count_conflict);
    assert_eq!(inspect_intent("📝 Exactly 15 words.").word_bounds[0].start, 2);
}

#[cfg(feature = "tokens")]
#[test]
fn explicit_tokenization() {
    let counter = promptir::TiktokenCounter::new("cl100k_base").unwrap();
    assert_eq!(counter.count("hello world"), 2);
    assert!(promptir::TiktokenCounter::new("unknown").is_err());
    let result = Compiler::default().with_counter(&counter).compile("  Summarize   this. ");
    assert!(result.stats.tokens_saved().unwrap() >= 0);
}

#[test]
fn bilingual_matrix() {
    let objects = ["report", "article", "message", "document", "proposal", "summary",
        "review", "note", "memo", "description"];
    let contexts = ["team", "client", "manager", "editor", "reader", "student",
        "teacher", "reviewer", "author", "researcher"];
    let es_objects = ["informe", "artículo", "mensaje", "documento", "propuesta", "resumen",
        "reseña", "nota", "memorando", "descripción"];
    let es_contexts = ["equipo", "cliente", "gerente", "editor", "lector", "estudiante",
        "docente", "revisor", "autor", "investigador"];
    let modes = [Mode::Conservative, Mode::Experimental, Mode::Language];
    let mut cases = 0;
    for i in 0..10 {
        for j in 0..10 {
            let (o, c, eo, ec) = (objects[i], contexts[j], es_objects[i], es_contexts[j]);
            let clean = format!("Summarize the {o} for the {c}.");
            let es_clean = format!("Resume el {eo} para el {ec}.");
            let unchanged = |text: String| (text.clone(), [text.clone(), text.clone(), text]);
            let polite = format!("Please, summarize the {o} for the {c}.");
            let es_polite = format!("Por favor, resume el {eo} para el {ec}.");
            let typo = format!("Explain teh teh {o} to the {c}.");
            let es_typo = format!("Explica la la estrucutra del {eo} al {ec}.");
            let negation = format!("Do not summarize the {o} for the {c}.");
            let dataset = [
                (format!("  Summarize   the {o} for the {c}.  "), [clean.clone(), clean.clone(), clean.clone()]),
                (format!("  Resume   el {eo} para el {ec}.  "), [es_clean.clone(), es_clean.clone(), es_clean.clone()]),
                (polite.clone(), [polite.clone(), clean.to_lowercase(), polite]),
                (es_polite.clone(), [es_polite.clone(), es_clean.replacen("Resume", "resume", 1), es_polite]),
                (typo.clone(), [typo.clone(), typo, format!("Explain the {o} to the {c}.")]),
                (es_typo.clone(), [es_typo.clone(), es_typo, format!("Explica la estructura del {eo} al {ec}.")]),
                unchanged(format!("Summarize the {o} for the {c} in exactly 20 words.")),
                unchanged(format!("Return \"{o}  {c}\" unchanged.")),
                unchanged(format!("Summarize {o}.\r\n  For {c}.")),
                (format!("Do not  summarize the {o} for the {c}."), [negation.clone(), negation.clone(), negation]),
            ];
            for (source, expected) in dataset {
                cases += 1;
                for (mode, target) in modes.iter().zip(expected) {
                    let result = Compiler::new(*mode).compile(&source);
                    assert_eq!(result.prompt(), target, "{mode:?}: {source}");
                    assert!(check_candidate(&source, result.prompt(), &[], None, None)
                        .unwrap().checks_passed());
                }
            }
        }
    }
    assert_eq!(cases, 1000);
}
