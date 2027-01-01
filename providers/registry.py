"""Provider registry. Register additional model adapters here, not in app.py."""
from providers.base import GenerationProvider
from providers.gemini import GeminiProvider


def build_registry(gemini_client) -> dict[str, GenerationProvider]:
    gemini = GeminiProvider(gemini_client)
    # Future: instantiate GroqProvider and add it to this dictionary.
    return {gemini.id: gemini}
