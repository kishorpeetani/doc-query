"""The former ingest Edge Function, now a Python service."""
from config import MAX_FILE_BYTES
from core.chunking import chunk_markdown
from core.errors import AppError


class DocumentService:
    def __init__(self, database, embedder, enable_deletion=False):
        self.database = database
        self.embedder = embedder
        self.enable_deletion = enable_deletion

    def list(self) -> list[dict]:
        return self.database.list_documents()

    def upload(self, title: str, data: bytes) -> dict:
        if not title.lower().endswith((".txt", ".md")):
            raise AppError("Only .txt and .md files are supported.")
        if len(data) > MAX_FILE_BYTES:
            raise AppError("File exceeds the 128 KiB limit.")
        try:
            content = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise AppError("Save the document as UTF-8 before uploading.") from None

        chunks = chunk_markdown(content)
        if not chunks:
            raise AppError("The document is empty.")

        # Embed first so a Gemini failure cannot leave an empty parent row.
        vectors = self.embedder.embed(chunks)
        if len(vectors) != len(chunks):
            raise AppError("Embedding service did not return one vector per chunk.")
        document_id = self.database.create_document(title)
        rows = [
            {"document_id": document_id, "chunk_index": i, "content": text, "embedding": vector}
            for i, (text, vector) in enumerate(zip(chunks, vectors))
        ]
        try:
            self.database.insert_chunks(rows)
        except AppError:
            # Do not auto-delete after a failed or timed-out write: it may have
            # committed. Display the ID so the owner can inspect the database.
            raise AppError(
                f"Chunk insertion was not confirmed for document ID {document_id}. "
                "Refresh the document list and inspect its chunk count before retrying."
            ) from None

        return {"document_id": document_id, "chunks": len(rows)}

    def delete(self, document_id: int) -> None:
        if not self.enable_deletion:
            raise AppError("Local administrative deletion is disabled.")
        self.database.delete_document(document_id)
