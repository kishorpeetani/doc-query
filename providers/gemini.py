"""Gemini answer generation. The RAG service never imports a provider SDK."""
from config import GEMINI_MODELS
from core.errors import AppError, remote_error
from providers.base import GenerationResult, TokenUsage, count


class GeminiProvider:
    id = "gemini"
    label = "Gemini"
    models = GEMINI_MODELS
    supports_temperature = True

    def __init__(self, client):
        self.client = client

    def generate(self, *, model, system_prompt, prompt, max_tokens, temperature=None):
        if model not in self.models:
            raise AppError("Unsupported Gemini model.")

        try:
            if temperature is None:
                # Same Interactions API used in v1; do not pass deprecated temperature.
                response = self.client.interactions.create(
                    model=model,
                    system_instruction=system_prompt,
                    input=prompt,
                    generation_config={"max_output_tokens": max_tokens},
                    store=False,
                )
                reported = getattr(response, "usage", None)
                usage = TokenUsage(
                    count(getattr(reported, "total_input_tokens", None)),
                    count(getattr(reported, "total_output_tokens", None)),
                    count(getattr(reported, "total_tokens", None)),
                ) if reported else None
                return GenerationResult(
                    response.output_text or "", usage, "interactions",
                    "The model reported an incomplete response; some answer content may be missing."
                    if getattr(response, "status", None) == "incomplete" else None,
                )

            # Explicit temperature experiment: use GenerateContent, which
            # has a temperature parameter. Do not mix API modes in benchmarks.
            from google.genai import types
            response = self.client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    max_output_tokens=max_tokens,
                    temperature=temperature,
                ),
            )
            reported = getattr(response, "usage_metadata", None)
            usage = TokenUsage(
                count(getattr(reported, "prompt_token_count", None)),
                count(getattr(reported, "candidates_token_count", None)),
                count(getattr(reported, "total_token_count", None)),
            ) if reported else None
            return GenerationResult(
                response.text or "", usage, "generateContent (temperature override)",
                "The model reached its output token limit; the answer may be incomplete."
                if any(str(getattr(candidate, "finish_reason", "")).endswith("MAX_TOKENS")
                       for candidate in (getattr(response, "candidates", None) or [])) else None,
            )
        except AppError:
            raise
        except Exception as exc:
            raise remote_error("Gemini generation", exc) from None
