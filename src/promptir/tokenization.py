"""Optional exact token counts for explicitly selected encodings."""

from dataclasses import dataclass
from typing import Protocol


class TokenCounter(Protocol):
    @property
    def name(self) -> str: ...

    def count(self, text: str) -> int: ...


@dataclass(frozen=True)
class TiktokenCounter:
    name: str

    def count(self, text: str) -> int:
        try:
            import tiktoken
        except ImportError as exc:
            raise RuntimeError("Install the tokens extra: pip install '.[tokens]'") from exc
        return len(tiktoken.get_encoding(self.name).encode_ordinary(text))
