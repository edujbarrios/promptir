use promptir::{
    analyze, check_candidate, compile_segments, inspect_intent, select_candidate, CompilationResult,
    Compiler, Mode, Segment, SegmentKind, TiktokenCounter, TokenCounter,
};
use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use serde_json::{json, Value};

fn invalid(error: String) -> PyErr {
    PyValueError::new_err(error)
}

fn to_python(py: Python<'_>, value: &impl serde::Serialize) -> PyResult<PyObject> {
    let serialized = serde_json::to_string(value)
        .map_err(|error| PyRuntimeError::new_err(error.to_string()))?;
    Ok(py.import("json")?.call_method1("loads", (serialized,))?.unbind())
}

fn compilation_value(result: &CompilationResult) -> Value {
    json!({
        "prompt": result.prompt(),
        "ir": result.ir,
        "stats": {
            "original_chars": result.stats.original_chars,
            "compiled_chars": result.stats.compiled_chars,
            "original_tokens": result.stats.original_tokens,
            "compiled_tokens": result.stats.compiled_tokens,
            "tokenizer": result.stats.tokenizer,
            "tokens_saved": result.stats.tokens_saved()
        }
    })
}

/// Reusable native compiler. No Python implementation or model inference.
#[pyclass(name = "Compiler", frozen)]
struct NativeCompiler {
    mode: Mode,
    counter: Option<TiktokenCounter>,
}

impl NativeCompiler {
    fn engine(&self) -> Compiler<'_> {
        let engine = Compiler::new(self.mode);
        match &self.counter {
            Some(counter) => engine.with_counter(counter),
            None => engine,
        }
    }

    fn counter(&self) -> Option<&dyn TokenCounter> {
        self.counter.as_ref().map(|counter| counter as &dyn TokenCounter)
    }
}

#[pymethods]
impl NativeCompiler {
    #[new]
    #[pyo3(signature = (*, mode="conservative", encoding=None))]
    fn new(mode: &str, encoding: Option<&str>) -> PyResult<Self> {
        let mode = match mode {
            "conservative" => Mode::Conservative,
            "experimental" => Mode::Experimental,
            "language" => Mode::Language,
            _ => return Err(invalid(format!("Unknown mode: {mode}"))),
        };
        let counter = encoding.map(TiktokenCounter::new).transpose().map_err(invalid)?;
        Ok(Self { mode, counter })
    }

    fn compile(&self, py: Python<'_>, prompt: String) -> PyResult<PyObject> {
        let result = py.allow_threads(|| self.engine().compile(&prompt));
        to_python(py, &compilation_value(&result))
    }

    /// Batch processing releases the GIL once and preserves input order.
    fn compile_many(&self, py: Python<'_>, prompts: Vec<String>) -> PyResult<PyObject> {
        let results = py.allow_threads(|| {
            let engine = self.engine();
            prompts.iter().map(|prompt| compilation_value(&engine.compile(prompt)))
                .collect::<Vec<_>>()
        });
        to_python(py, &results)
    }

    fn analyze(&self, py: Python<'_>, prompt: String) -> PyResult<PyObject> {
        let result = py.allow_threads(|| analyze(&prompt));
        to_python(py, &result)
    }

    fn inspect_intent(&self, py: Python<'_>, prompt: String) -> PyResult<PyObject> {
        let result = py.allow_threads(|| inspect_intent(&prompt));
        to_python(py, &result)
    }

    #[pyo3(signature = (source, candidate, *, required_literals=None, max_tokens=None))]
    fn check_candidate(
        &self, py: Python<'_>, source: String, candidate: String,
        required_literals: Option<Vec<String>>, max_tokens: Option<usize>,
    ) -> PyResult<PyObject> {
        let literals = required_literals.unwrap_or_default();
        let refs: Vec<_> = literals.iter().map(String::as_str).collect();
        let report = py.allow_threads(|| {
            check_candidate(&source, &candidate, &refs, self.counter(), max_tokens)
        }).map_err(invalid)?;
        let mut value = serde_json::to_value(&report)
            .map_err(|error| PyRuntimeError::new_err(error.to_string()))?;
        value["checks_passed"] = json!(report.checks_passed());
        to_python(py, &value)
    }

    #[pyo3(signature = (source, candidates, *, required_literals=None, max_tokens=None))]
    fn select_candidate(
        &self, py: Python<'_>, source: String, candidates: Vec<String>,
        required_literals: Option<Vec<String>>, max_tokens: Option<usize>,
    ) -> PyResult<PyObject> {
        let counter = self.counter().ok_or_else(|| invalid("Selection requires encoding".into()))?;
        let literals = required_literals.unwrap_or_default();
        let refs: Vec<_> = literals.iter().map(String::as_str).collect();
        let choices: Vec<_> = candidates.iter().map(String::as_str).collect();
        let selection = py.allow_threads(|| {
            select_candidate(&source, &choices, counter, &refs, max_tokens)
        }).map_err(invalid)?;
        let mut value = serde_json::to_value(&selection)
            .map_err(|error| PyRuntimeError::new_err(error.to_string()))?;
        value["selected_report"]["checks_passed"] = json!(selection.selected_report.checks_passed());
        for (index, report) in selection.reports.iter().enumerate() {
            value["reports"][index]["checks_passed"] = json!(report.checks_passed());
        }
        to_python(py, &value)
    }

    fn compile_segments(&self, py: Python<'_>, segments: Vec<(String, String)>) -> PyResult<PyObject> {
        let segments: Vec<Segment> = segments.into_iter().map(|(kind, text)| {
            let kind = match kind.as_str() {
                "instruction" => SegmentKind::Instruction,
                "data" => SegmentKind::Data,
                _ => return Err(invalid(format!("Unknown segment kind: {kind}"))),
            };
            Ok(Segment::new(kind, text))
        }).collect::<PyResult<_>>()?;
        let result = py.allow_threads(|| compile_segments(&segments, &self.engine()));
        to_python(py, &result)
    }
}

#[pymodule]
fn promptir_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<NativeCompiler>()?;
    module.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}
