from config import MILVUS_COLLECTION_KB, MILVUS_COLLECTION_TICKETS
from mcp_servers.base import BaseMCPServer
from vector_store.client import InMemoryVectorStore, MilvusVectorStore, VectorDocument
from vector_store.retriever import search
from vector_store.seeder import seed_store


class VectorStoreMCPServer(BaseMCPServer):
    def __init__(self, store: InMemoryVectorStore | None = None):
        self.fallback_store = store or seed_store()
        self.milvus: MilvusVectorStore | None = None
        try:
            candidate = MilvusVectorStore()
            self.milvus = candidate if candidate.available else None
        except Exception:
            self.milvus = None

    def get_tools(self) -> list:
        return [self.search_kb, self.search_resolved_tickets, self.upsert_resolved_ticket]

    def search_kb(self, query: str, product_area: str, top_k: int) -> list[dict]:
        if self.milvus:
            results = self.milvus.search(
                MILVUS_COLLECTION_KB,
                query,
                filters={"product_area": product_area},
                top_k=top_k,
            )
            if results:
                return results
        return search(
            self.fallback_store,
            MILVUS_COLLECTION_KB,
            query,
            filters={"product_area": product_area},
            top_k=top_k,
        )

    def search_resolved_tickets(
        self,
        query: str,
        product_area: str | None = None,
        customer_id: str | None = None,
        top_k: int = 5,
    ) -> list[dict]:
        if self.milvus:
            results = self.milvus.search(
                MILVUS_COLLECTION_TICKETS,
                query,
                filters={"product_area": product_area, "customer_id": customer_id},
                top_k=top_k,
            )
            if results:
                return results
        return search(
            self.fallback_store,
            MILVUS_COLLECTION_TICKETS,
            query,
            filters={"product_area": product_area, "customer_id": customer_id},
            top_k=top_k,
        )

    def upsert_resolved_ticket(self, ticket_id: str, problem: str, resolution: str, metadata: dict) -> bool:
        document = VectorDocument(
            chunk_id=f"ticket-{ticket_id}",
            content=f"{problem} {resolution}",
            metadata={"ticket_id": ticket_id, **metadata},
        )
        if self.milvus:
            self.milvus.upsert(MILVUS_COLLECTION_TICKETS, document)
            return True
        self.fallback_store.upsert(
            MILVUS_COLLECTION_TICKETS,
            document,
        )
        return True
