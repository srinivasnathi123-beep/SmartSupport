from vector_store.client import InMemoryVectorStore, VectorDocument
from vector_store.embedder import similarity


def search(
    store: InMemoryVectorStore,
    collection: str,
    query: str,
    filters: dict | None = None,
    top_k: int = 5,
) -> list[dict]:
    filters = filters or {}
    scored: list[dict] = []
    for doc in store.all(collection):
        if any(doc.metadata.get(key) != value for key, value in filters.items() if value is not None):
            continue
        score = similarity(query, doc.content)
        if score <= 0:
            continue
        scored.append(
            {
                "chunk_id": doc.chunk_id,
                "content": doc.content,
                "score": round(score, 4),
                **doc.metadata,
            }
        )
    return sorted(scored, key=lambda item: item["score"], reverse=True)[:top_k]
