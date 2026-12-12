use promptir::{Compiler, Mode};

#[test]
fn lexical_reference_corpus() {
    let engine = Compiler::new(Mode::Language);
    let corpus = include_str!("../benchmarks/corpus/lexical-v1.jsonl");
    let mut count = 0;
    for line in corpus.lines().filter(|line| !line.trim().is_empty()) {
        let case: serde_json::Value = serde_json::from_str(line).unwrap();
        let source = case["source"].as_str().unwrap();
        let expected = case["expected"].as_str().unwrap();
        assert_eq!(engine.compile(source).prompt(), expected, "{}", case["id"]);
        count += 1;
    }
    assert_eq!(count, 24);
}
