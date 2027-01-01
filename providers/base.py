"""Interface for cloud generation providers (Gemini now, Groq later)."""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None


@dataclass(frozen=True)
class GenerationResult:
    text: str
    usage: TokenUsage | None
    api: str
    warning: str | None = None


class GenerationProvider(Protocol):
    id: str
    label: str
    models: tuple[str, ...]
    supports_temperature: bool

    def generate(
        self, *, model: str, system_prompt: str, prompt: str,
        max_tokens: int, temperature: float | None = None
    ) -> GenerationResult: ...


def count(value) -> int | None:
    return value if type(value) is int and value >= 0 else None
