//! Explicit encoding accounting, never a character-based token estimate.
pub trait TokenCounter: Send + Sync {
    fn name(&self) -> &str;
    fn count(&self, text: &str) -> usize;
}

#[cfg(feature = "tokens")]
pub struct TiktokenCounter {
    name: String,
    bpe: tiktoken_rs::CoreBPE,
}

#[cfg(feature = "tokens")]
impl TiktokenCounter {
    pub fn new(name: &str) -> Result<Self, String> {
        use tiktoken_rs::{cl100k_base, o200k_base, p50k_base, p50k_edit, r50k_base};
        let bpe = match name {
            "cl100k_base" => cl100k_base(),
            "o200k_base" => o200k_base(),
            "p50k_base" => p50k_base(),
            "p50k_edit" => p50k_edit(),
            "r50k_base" | "gpt2" => r50k_base(),
            _ => return Err(format!("Unsupported encoding: {name}")),
        }.map_err(|error| error.to_string())?;
        Ok(Self { name: name.into(), bpe })
    }
}

#[cfg(feature = "tokens")]
impl TokenCounter for TiktokenCounter {
    fn name(&self) -> &str { &self.name }
    fn count(&self, text: &str) -> usize { self.bpe.encode_ordinary(text).len() }
}
