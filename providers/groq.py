"""Groq-based answer generation."""

from core.errors import AppError, remote_error
from providers.base import GenerationResult, TokenUsage, count


class GroqProvider:
    id = "groq"
    label = "Groq"

    models = (
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
    )

    supports_temperature = True

    def __init__(self, api_key):
        self._api_key = api_key
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from groq import Groq
            except ImportError:
                raise AppError(
                    "Install Groq using pip install groq."
                ) from None

            self._client = Groq(
                api_key=self._api_key,
                timeout=60.0,
                max_retries=0,
            )

        return self._client

    def generate(
        self,
        *,
        model,
        system_prompt,
        prompt,
        max_tokens,
        temperature=None,
    ):
        if model not in self.models:
            raise AppError("Unsupported Groq model.")

        options = {}

        if temperature is not None:
            options["temperature"] = temperature

        # Reduce reasoning overhead for GPT-OSS models.
        if model.startswith("openai/gpt-oss-"):
            options["reasoning_effort"] = "low"

        try:
            response = self._get_client().chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                max_completion_tokens=max_tokens,
                **options,
            )

        except AppError:
            raise

        except Exception as exc:
            raise remote_error("Groq generation", exc) from None

        if not response.choices:
            raise AppError("Groq returned no choices.")

        choice = response.choices[0]
        text = (choice.message.content or "").strip()

        truncated = choice.finish_reason == "length"

        if not text:
            if truncated:
                raise AppError(
                    "Groq reached the token limit before answering."
                )

            raise AppError("Groq returned no answer text.")

        # Extract token usage.
        usage = response.usage

        tokens = (
            TokenUsage(
                count(usage.prompt_tokens),
                count(usage.completion_tokens),
                count(usage.total_tokens),
            )
            if usage
            else None
        )

        return GenerationResult(
            text=text,
            usage=tokens,
            api="Groq Chat Completions",
            warning=(
                "Groq reached the token limit. "
                "The answer may be incomplete."
                if truncated
                else None
            ),
        )