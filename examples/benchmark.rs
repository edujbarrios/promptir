//! Native, in-process microbenchmark; no model-quality claims.
use promptir::{Compiler, Mode};
use serde_json::json;
use std::hint::black_box;
use std::time::Instant;

fn main() {
    let corpus = include_str!("../benchmarks/corpus/lexical-v1.jsonl");
    let prompts: Vec<String> = corpus.lines().filter(|line| !line.trim().is_empty())
        .map(|line| {
            let item: serde_json::Value = serde_json::from_str(line).unwrap();
            item["source"].as_str().unwrap().to_owned()
        }).collect();
    let mut results = Vec::new();
    for mode in [Mode::Conservative, Mode::Experimental, Mode::Language] {
        let compiler = Compiler::new(mode);
        for prompt in &prompts { black_box(compiler.compile(prompt)); }
        let mut samples = Vec::new();
        for _ in 0..5 {
            let start = Instant::now();
            for _ in 0..100 {
                for prompt in &prompts { black_box(compiler.compile(black_box(prompt))); }
            }
            samples.push(start.elapsed().as_secs_f64());
        }
        let mut sorted = samples.clone();
        sorted.sort_by(f64::total_cmp);
        let count = prompts.len() * 100;
        results.push(json!({"mode": mode, "prompts_per_sample": count,
            "samples_seconds": samples, "median_seconds": sorted[2],
            "median_prompts_per_second": count as f64 / sorted[2]}));
    }
    println!("{}", serde_json::to_string_pretty(&json!({
        "version": env!("CARGO_PKG_VERSION"), "corpus": "lexical-v1",
        "os": std::env::consts::OS, "architecture": std::env::consts::ARCH,
        "downstream_quality_measured": false, "results": results
    })).unwrap());
}
