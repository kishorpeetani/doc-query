"""Current dense search strategy. Introduce new retrieval methods here later."""
from time import perf_counter

from config import MATCH_COUNT, MATCH_THRESHOLD


class DenseRetriever:
    def __init__(self, database, embedder):
        self.database = database
        self.embedder = embedder

    def retrieve(self, query: str, *, k=MATCH_COUNT, threshold=MATCH_THRESHOLD):
        start = perf_counter()
        [vector] = self.embedder.embed([query])
        embedding_ms = (perf_counter() - start) * 1000

        start = perf_counter()
        chunks = self.database.match_chunks(vector, threshold, k)
        search_ms = (perf_counter() - start) * 1000

        return chunks, {"embedding": embedding_ms, "search": search_ms}
