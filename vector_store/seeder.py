import json
import re
from pathlib import Path

from config import KB_SEED_FILE, MILVUS_COLLECTION_KB, MILVUS_COLLECTION_TICKETS, MOCK_CRM_FILE
from vector_store.client import InMemoryVectorStore, MilvusVectorStore, VectorDocument


def _product_area_from_title(title: str) -> str:
    mapping = {
        "api rate limiting": "api",
        "oauth token management": "auth",
        "dispatch job scheduler": "dispatch",
        "fedex integration": "fedex",
        "v4.2 sdk batch endpoint": "sdk",
    }
    return mapping.get(title.lower(), "general")


def seed_store() -> InMemoryVectorStore:
    store = InMemoryVectorStore()
    kb_text = Path(KB_SEED_FILE).read_text(encoding="utf-8")
    sections = re.split(r"(?m)^##\s+", kb_text)
    for index, section in enumerate(item.strip() for item in sections if item.strip()):
        title, _, body = section.partition("\n")
        content = f"{title}\n{body}".strip()
        store.upsert(
            MILVUS_COLLECTION_KB,
            VectorDocument(
                chunk_id=f"kb-{index}",
                content=content,
                metadata={
                    "content_type": "documentation",
                    "product_area": _product_area_from_title(title),
                    "source_file": KB_SEED_FILE,
                },
            ),
        )

    crm = json.loads(Path(MOCK_CRM_FILE).read_text(encoding="utf-8"))
    for customer_id, payload in crm["accounts"].items():
        for ticket in payload["ticket_history"]:
            content = f"{ticket['problem']} {ticket['resolution']}"
            store.upsert(
                MILVUS_COLLECTION_TICKETS,
                VectorDocument(
                    chunk_id=f"ticket-{ticket['ticket_id']}",
                    content=content,
                    metadata={
                        "ticket_id": ticket["ticket_id"],
                        "customer_id": customer_id,
                        "product_area": ticket["product_area"],
                        "resolution_type": ticket["resolution_type"],
                        "resolution_date": ticket["resolution_date"],
                    },
                ),
            )
    return store


if __name__ == "__main__":
    seeded = seed_store()
    print(f"Seeded {len(seeded.all(MILVUS_COLLECTION_KB))} KB docs")
    print(f"Seeded {len(seeded.all(MILVUS_COLLECTION_TICKETS))} resolved tickets")
    try:
        live = MilvusVectorStore()
        if live.available:
            for collection in [MILVUS_COLLECTION_KB, MILVUS_COLLECTION_TICKETS]:
                for document in seeded.all(collection):
                    live.upsert(collection, document)
            print("Seeded Milvus store")
        else:
            print("Milvus seeding skipped: OPENAI_API_KEY is not configured or mock vector mode is enabled")
    except Exception as exc:
        print(f"Milvus seeding skipped: {exc}")
