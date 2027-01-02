"""Registry for available LLM providers."""

import os

from providers.base import GenerationProvider
from providers.gemini import GeminiProvider
from providers.groq import GroqProvider


def build_registry(gemini_client) -> dict[str, GenerationProvider]:
    providers: dict[str, GenerationProvider] = {}

    # Gemini
    gemini = GeminiProvider(gemini_client)
    providers[gemini.id] = gemini

    # Groq
    groq_key = os.getenv("GROQ_API_KEY", "").strip()

    if groq_key:
        groq = GroqProvider(groq_key)
        providers[groq.id] = groq

    return providers