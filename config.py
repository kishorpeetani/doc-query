"""Application settings and the original v1 retrieval constants."""
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit
import os

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent

# Preserve the embedding space and the v1 retrieval baseline.
EMBEDDING_MODEL = "gemini-embedding-2"
EMBEDDING_DIMENSIONS = 768
EMBEDDING_BATCH_SIZE = 32
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
MATCH_THRESHOLD = 0.6
MATCH_COUNT = 5
ANSWER_MAX_TOKENS = 1024
REWRITE_MAX_TOKENS = 512
MAX_QUESTION_CHARS = 8000
MAX_FILE_BYTES = 128 * 1024
HISTORY_MESSAGES = 6
HISTORY_MESSAGE_CHARS = 1500

# The first model is the default.
GEMINI_MODELS = ("gemini-3.5-flash-lite", "gemini-3.8-flash")


@dataclass(frozen=True)
class Settings:
    supabase_url: str
    supabase_secret_key: str = field(repr=False)
    gemini_api_key: str = field(repr=False)
    enable_document_deletion: bool = False


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env", override=False)
    load_dotenv(ROOT / ".env.local", override=False)
    url = (os.getenv("SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL") or "").strip().rstrip("/")
    secret = (os.getenv("SUPABASE_SECRET_KEY") or "").strip()
    gemini_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    origin = urlsplit(url)

    if (origin.scheme != "https" or not origin.hostname
            or not origin.hostname.endswith(".supabase.co")
            or origin.path or origin.query or origin.fragment
            or origin.username or origin.password or origin.port
            or "your_project" in origin.hostname):
        raise ValueError("Set SUPABASE_URL to your hosted Supabase project URL.")
    # This is a private, local single-user tool; never use this key in public UI code.
    if not secret.startswith("sb_secret_") or "..." in secret or len(secret) < 20:
        raise ValueError("Set SUPABASE_SECRET_KEY to your project's server-side secret key.")
    if not gemini_key or "YOUR_" in gemini_key or "..." in gemini_key:
        raise ValueError("Set GEMINI_API_KEY to your Gemini API key in .env.")

    return Settings(url, secret, gemini_key,
                    os.getenv("ENABLE_DOCUMENT_DELETION", "false").strip().lower() == "true")
