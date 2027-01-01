"""The tutorial's Markdown-heading and overlapping-window strategy."""
import re

from config import CHUNK_SIZE, CHUNK_OVERLAP


def chunk_markdown(
    text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[str]:
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("Chunk overlap must be nonnegative and smaller than chunk size.")
    chunks: list[str] = []
    # Keep level 1–3 headings attached to their own section, as in the v1 tutorial.
    for section in re.split(r"\n(?=#{1,3} )", text):
        cursor = 0
        while cursor < len(section):
            end = cursor + size
            passage = section[cursor:end].strip()
            if passage:
                chunks.append(passage)
            if end >= len(section):
                break
            cursor += size - overlap
    return chunks
