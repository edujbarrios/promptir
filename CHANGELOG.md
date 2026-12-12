# Changelog

## 0.1.0a2

- Return to a single Python implementation and editable pip installation.
- Preserve the compiler, bilingual analysis, candidate checks and selection,
  explicit segmentation, token budgets and advisory intent diagnostics.
- Port the read-only TOML project workflow and extended CLI to Python.
- Add ordered batch compilation and project/CLI regression tests.
- Remove Rust crate, native bindings and distribution workflows from the
  active tree; history remains intact.
- Keep optional named tokenization and restore Python package CI.

## Earlier pre-alpha revisions

The original Python compiler and Rust migration experiments are available
in Git history. The current API is pre-alpha and may change.
