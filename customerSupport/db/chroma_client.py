"""
ChromaDB client for semantic similarity search over support documents.
Used by retrieval_agent to find relevant context beyond exact keyword matches.
"""

from __future__ import annotations

import chromadb
from chromadb.utils import embedding_functions

from config import get_settings

settings = get_settings()

_client: chromadb.HttpClient | None = None
_collection = None


def _get_client() -> chromadb.HttpClient:
    global _client
    if _client is None:
        try:
            _client = chromadb.HttpClient(
                host=settings.chroma_host,
                port=settings.chroma_port,
            )
        except Exception:
            # Fallback: in-memory for local dev
            _client = chromadb.Client()
    return _client


def get_collection():
    global _collection
    if _collection is None:
        client = _get_client()
        ef = embedding_functions.DefaultEmbeddingFunction()
        _collection = client.get_or_create_collection(
            name=settings.chroma_collection,
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"},
        )
        _seed_collection(_collection)
    return _collection


def similarity_search(query: str, n_results: int = 3) -> list[dict]:
    """Return top-n similar documents with metadata."""
    col = get_collection()
    results = col.query(
        query_texts=[query],
        n_results=min(n_results, col.count() or 1),
        include=["documents", "metadatas", "distances"],
    )
    output = []
    docs      = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]
    for doc, meta, dist in zip(docs, metadatas, distances):
        output.append({"content": doc, "metadata": meta, "score": 1 - dist})
    return output


def upsert_document(doc_id: str, content: str, metadata: dict) -> None:
    col = get_collection()
    col.upsert(ids=[doc_id], documents=[content], metadatas=[metadata])


# ── Seed demo documents ────────────────────────────────────────────────────────

def _seed_collection(col) -> None:
    if col.count() > 0:
        return

    docs = [
        {
            "id": "billing_001",
            "content": "Billing amount mismatch happens when quantity or price is entered incorrectly. "
                       "Go to Billing > Invoice tab > find the wrongly entered item > correct the amount.",
            "meta": {"module": "billing", "keyword": "amount mismatch"},
        },
        {
            "id": "billing_002",
            "content": "Billing module unable to open usually caused by browser cache or permission issues. "
                       "Clear cache or contact IT support.",
            "meta": {"module": "billing", "keyword": "unable to open"},
        },
        {
            "id": "ip_001",
            "content": "IP consultation appointment not showing in list. "
                       "Check if booking was made under a different ward or doctor in the Appointments section.",
            "meta": {"module": "ipconsultation", "keyword": "appointment not showing"},
        },
        {
            "id": "op_001",
            "content": "OP consultation slot unavailable error. "
                       "Doctor schedule might not be configured. Go to Scheduling module to add available slots.",
            "meta": {"module": "opconsultation", "keyword": "slot unavailable"},
        },
        {
            "id": "discharge_001",
            "content": "Discharge summary not generated because mandatory fields are incomplete. "
                       "Open Patient record > Discharge tab > fill all required fields > Generate Summary.",
            "meta": {"module": "discharge", "keyword": "summary not generated"},
        },
    ]

    col.upsert(
        ids=[d["id"] for d in docs],
        documents=[d["content"] for d in docs],
        metadatas=[d["meta"] for d in docs],
    )