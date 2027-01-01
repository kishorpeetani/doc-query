"""Build the services once per local Streamlit session."""
from dataclasses import dataclass

from core.embeddings import GeminiEmbedder
from core.errors import remote_error
from core.rag import RAGService
from providers.registry import build_registry
from services.database import Database
from services.documents import DocumentService
from services.retrieval import DenseRetriever


@dataclass
class Runtime:
    database: Database
    embedder: GeminiEmbedder
    documents: DocumentService
    providers: dict
    rag: RAGService


def create_runtime(settings):
    from google import genai
    from google.genai import types

    try:
        client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(timeout=120_000),
        )
    except Exception as exc:
        raise remote_error("Gemini client initialization", exc) from None

    database = Database.connect(settings)
    embedder = GeminiEmbedder(client)
    providers = build_registry(client)
    documents = DocumentService(database, embedder, settings.enable_document_deletion)
    rag = RAGService(DenseRetriever(database, embedder), providers)
    return Runtime(database, embedder, documents, providers, rag)
