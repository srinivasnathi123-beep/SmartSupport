from dataclasses import dataclass

from config import (
    EMBEDDING_MODEL,
    MILVUS_DB_PATH,
    OPENAI_API_KEY,
    USE_MOCK_VECTOR_STORE,
)
from integrations.retry import with_retry


@dataclass
class VectorDocument:
    chunk_id: str
    content: str
    metadata: dict


class InMemoryVectorStore:
    def __init__(self):
        self.collections: dict[str, list[VectorDocument]] = {}

    def upsert(self, collection: str, document: VectorDocument) -> None:
        docs = self.collections.setdefault(collection, [])
        self.collections[collection] = [item for item in docs if item.chunk_id != document.chunk_id]
        self.collections[collection].append(document)

    def all(self, collection: str) -> list[VectorDocument]:
        return list(self.collections.get(collection, []))


class OpenAIEmbedder:
    def __init__(self):
        from openai import OpenAI

        self.client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

    @property
    def available(self) -> bool:
        return self.client is not None

    def embed(self, text: str) -> list[float]:
        if not self.client:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        def call() -> list[float]:
            response = self.client.embeddings.create(model=EMBEDDING_MODEL, input=text)
            return response.data[0].embedding

        return with_retry(call)


class MilvusVectorStore:
    def __init__(self, uri: str = MILVUS_DB_PATH):
        from pymilvus import MilvusClient

        self.client = MilvusClient(uri=uri)
        self.embedder = OpenAIEmbedder()

    @property
    def available(self) -> bool:
        return self.embedder.available and not USE_MOCK_VECTOR_STORE

    def ensure_collection(self, collection: str, dimension: int) -> None:
        if not self.client.has_collection(collection):
            self.client.create_collection(collection_name=collection, dimension=dimension, auto_id=False)

    def upsert(self, collection: str, document: VectorDocument) -> None:
        vector = self.embedder.embed(document.content)
        self.ensure_collection(collection, len(vector))
        payload = {
            "id": document.chunk_id,
            "vector": vector,
            "content": document.content,
            **document.metadata,
        }
        self.client.upsert(collection_name=collection, data=[payload])

    def search(self, collection: str, query: str, filters: dict | None = None, top_k: int = 5) -> list[dict]:
        if not self.client.has_collection(collection):
            return []
        filters = filters or {}
        expr = " and ".join(f'{key} == "{value}"' for key, value in filters.items() if value is not None)
        query_vector = self.embedder.embed(query)
        results = self.client.search(
            collection_name=collection,
            data=[query_vector],
            limit=top_k,
            filter=expr or "",
            output_fields=["content", "*"],
        )
        hits: list[dict] = []
        for hit in results[0] if results else []:
            entity = hit.get("entity", {})
            hits.append(
                {
                    "chunk_id": hit.get("id"),
                    "content": entity.get("content", ""),
                    "score": round(float(hit.get("distance", 0.0)), 4),
                    **{key: value for key, value in entity.items() if key != "content"},
                }
            )
        return hits
