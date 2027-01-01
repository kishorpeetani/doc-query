"""Embedding is independent of the generation provider."""
from math import isfinite

from config import EMBEDDING_BATCH_SIZE, EMBEDDING_DIMENSIONS, EMBEDDING_MODEL
from core.errors import AppError, remote_error


def validate_vectors(vectors: list[list[float]], expected: int) -> None:
    if len(vectors) != expected:
        raise AppError("Embedding response did not contain one vector per input.")
    for vector in vectors:
        if (len(vector) != EMBEDDING_DIMENSIONS
                or not all(isinstance(v, (int, float)) and isfinite(v) for v in vector)
                or not any(v != 0 for v in vector)):
            raise AppError("Invalid embedding: expected a finite, nonzero 768-dimensional vector.")


class GeminiEmbedder:
    def __init__(self, client):
        self.client = client

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise AppError("Embedding inputs must be nonempty text.")

        # Import lazily so offline tests of the core pipeline need no provider SDK.
        from google.genai import types

        vectors: list[list[float]] = []
        for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
            batch = texts[start:start + EMBEDDING_BATCH_SIZE]
            # A separate Content for every text avoids merging different texts
            # into one multimodal Gemini Embedding 2 vector.
            contents = [
                types.Content(parts=[types.Part.from_text(text=text)])
                for text in batch
            ]
            try:
                response = self.client.models.embed_content(
                    model=EMBEDDING_MODEL,
                    contents=contents,
                    config=types.EmbedContentConfig(
                        output_dimensionality=EMBEDDING_DIMENSIONS
                    ),
                )
            except Exception as exc:
                raise remote_error("Gemini embedding", exc) from None

            result = [list(item.values or []) for item in (response.embeddings or [])]
            validate_vectors(result, len(batch))
            vectors.extend(result)

        return vectors
