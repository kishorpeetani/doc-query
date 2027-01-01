from config import Settings
from core.errors import AppError, remote_error


class Database:
    def __init__(self, client):
        self.client = client

    @classmethod
    def connect(cls, settings: Settings):
        from supabase import create_client
        from supabase.client import ClientOptions

        try:
            client = create_client(
                settings.supabase_url,
                settings.supabase_secret_key,
                options=ClientOptions(
                    auto_refresh_token=False,
                    persist_session=False,
                    postgrest_client_timeout=60,
                    schema="public",
                ),
            )
        except Exception as exc:
            raise remote_error("Supabase initialization", exc) from None
        return cls(client)

    @staticmethod
    def _execute(query, operation):
        try:
            return query.execute().data
        except Exception as exc:
            raise remote_error(operation, exc) from None

    def list_documents(self) -> list[dict]:
        docs = []
        page_size = 100
        start = 0
        while True:
            rows = self._execute(
                self.client.table("documents")
                .select("id,title,document_chunks(count)")
                .order("id")
                .range(start, start + page_size - 1),
                "Document listing",
            )
            if not isinstance(rows, list):
                raise AppError("Unexpected document list response.")
            for row in rows:
                nested = row.get("document_chunks") or []
                count = nested[0].get("count", 0) if nested else 0
                docs.append({"id": row["id"], "title": row["title"], "chunks": count})
            if len(rows) < page_size:
                return docs
            start += page_size

    def create_document(self, title: str) -> int:
        rows = self._execute(
            self.client.table("documents").insert({"title": title}),
            "Document creation",
        )
        if not isinstance(rows, list) or len(rows) != 1 or type(rows[0].get("id")) is not int:
            raise AppError("Document creation was not confirmed. Refresh the list before retrying.")
        return rows[0]["id"]

    def insert_chunks(self, rows: list[dict]) -> None:
        # A bulk INSERT is one DB statement; avoid returning large vectors.
        self._execute(
            self.client.table("document_chunks").insert(rows, returning="minimal"),
            "Chunk insertion",
        )

    def delete_document(self, document_id: int) -> None:
        if type(document_id) is not int or document_id <= 0:
            raise AppError("Invalid document ID.")
        # No anon DELETE grant. The existing FK removes chunks on parent deletion.
        rows = self._execute(
            self.client.table("documents").delete().eq("id", document_id),
            "Document deletion",
        )
        if (not isinstance(rows, list) or len(rows) != 1
                or rows[0].get("id") != document_id):
            raise AppError("Deletion not confirmed. Refresh the document list before retrying.")

    def match_chunks(self, vector: list[float], threshold: float, count: int) -> list[dict]:
        rows = self._execute(
            self.client.rpc("match_chunks", {
                "query_embedding": vector,
                "match_threshold": threshold,
                "match_count": count,
            }),
            "Semantic retrieval",
        )
        if not isinstance(rows, list):
            raise AppError("Unexpected retrieval response.")
        if any(not isinstance(row.get("title"), str)
               or not isinstance(row.get("content"), str) for row in rows):
            raise AppError("Unexpected match_chunks result fields. Check the existing SQL RPC.")
        return rows

    def save_demo_query(self, question: str, vector: list[float]) -> None:
        self._execute(
            self.client.table("demo_queries").upsert({"q": question, "embedding": vector}),
            "Saving demo query",
        )
