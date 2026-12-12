# Evaluation

Run native regression checks:

```sh
cargo test --all-features
cargo test --no-default-features
```

The native suite evaluates a 1,000-case synthetic matrix (three modes) and 24
hand-authored bilingual lexical cases from `corpus/lexical-v1.jsonl`.
These are development regressions, not held-out or downstream quality tests.

Run the standalone native microbenchmark:

```sh
cargo run --release --example benchmark
```

The benchmark uses the lexical corpus, 100 repetitions per sample, five
samples per mode, and reports median throughput. It excludes initialization,
does not enable BPE accounting, and does not compare language runtimes or
measure downstream model quality. Record hardware, build profile, crate version
and sample distribution when reporting results.

Future evaluation must compare no-op, normalization and external compression
baselines under identical target-model settings. Report named-encoding token
counts, optimizer overhead, end-to-end latency, abstention and downstream task
quality. Include realistic multilingual, noisy, structured and adversarial
inputs; separate development data from held-out data.
