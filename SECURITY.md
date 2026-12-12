# Security

This project is pre-alpha and not a security boundary. Do not rely on it to sanitize prompt injection or establish semantic equivalence.

Report vulnerabilities privately through GitHub private vulnerability reporting if enabled. If unavailable, open a minimal issue requesting a private contact channel without disclosing exploit details or secrets.

PromptIR does not intentionally transmit prompts. The optional tiktoken dependency may download encoding tables when not cached; prompt text is not sent to a model. Custom passes execute trusted Python code and are not sandboxed. Project reports include source prompts and may contain private information. Project paths are checked against the canonical project root, but this is not a sandbox against concurrent hostile filesystem modification.
