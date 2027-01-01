"""Framework-independent RAG orchestration (formerly the chat Edge Function)."""
from dataclasses import asdict
from math import isfinite
from time import perf_counter

from config import (
    ANSWER_MAX_TOKENS, REWRITE_MAX_TOKENS, MAX_QUESTION_CHARS,
    HISTORY_MESSAGES, HISTORY_MESSAGE_CHARS,
)
from core.errors import AppError
from core.prompts import SYSTEM_PROMPT, REWRITE_PROMPT, answer_input, rewrite_input, citation_numbers


class RAGService:
    def __init__(self, retriever, providers):
        self.retriever = retriever
        self.providers = providers

    def ask(self, question: str, provider_id: str, model: str,
            temperature: float | None = None, history=None) -> dict:
        overall = perf_counter()
        question = question.strip()
        if not question or len(question) > MAX_QUESTION_CHARS:
            raise AppError("Question must contain 1–8000 characters.")
        provider = self.providers.get(provider_id)
        if provider is None or model not in provider.models:
            raise AppError("Unsupported provider or model.")
        if temperature is not None and (
            not provider.supports_temperature or type(temperature) not in (float, int)
            or not isfinite(temperature) or not 0 <= temperature <= 2
        ):
            raise AppError("Invalid temperature.")

        safe_history = []
        for item in (history or [])[-HISTORY_MESSAGES:]:
            if item.get("role") in ("user", "assistant") and isinstance(item.get("content"), str):
                safe_history.append({"role": item["role"], "content": item["content"][:HISTORY_MESSAGE_CHARS]})

        query = question
        rewrite_usage = None
        timings = {}
        if safe_history:
            start = perf_counter()
            rewrite = provider.generate(
                model=model, system_prompt=REWRITE_PROMPT,
                prompt=rewrite_input(question, safe_history), max_tokens=REWRITE_MAX_TOKENS,
            )
            timings["rewrite"] = (perf_counter() - start) * 1000
            query = rewrite.text.strip()
            if rewrite.warning or not query or len(query) > MAX_QUESTION_CHARS:
                raise AppError("The follow-up rewrite failed; try a standalone question.")
            rewrite_usage = asdict(rewrite.usage) if rewrite.usage else None

        chunks, retrieval_timings = self.retriever.retrieve(query)
        timings.update(retrieval_timings)
        warning = None
        if not chunks:
            answer = "The retrieved document excerpts do not contain enough information to answer this question."
            usage = None
            api = None
        else:
            start = perf_counter()
            generation = provider.generate(
                model=model, system_prompt=SYSTEM_PROMPT,
                prompt=answer_input(query, chunks), max_tokens=ANSWER_MAX_TOKENS,
                temperature=temperature,
            )
            timings["generation"] = (perf_counter() - start) * 1000
            answer = generation.text.strip()
            if not answer:
                raise AppError("The model returned no answer text. Try a smaller question or another model.")
            usage = asdict(generation.usage) if generation.usage else None
            api = generation.api
            warning = generation.warning

        cited, invalid = citation_numbers(answer, len(chunks))
        return {
            "answer": answer, "sources": chunks, "cited": cited,
            "invalid_citations": invalid, "provider": provider_id, "model": model,
            "retrieval_query": query, "usage": usage, "rewrite_usage": rewrite_usage,
            "generation_api": api, "generation_warning": warning, "timings_ms": timings,
            "elapsed_seconds": perf_counter() - overall,
        }
