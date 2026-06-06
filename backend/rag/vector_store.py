"""
Pure-Python SQLite-backed vector store.
No C++ / Rust compilation required.

Uses OpenAI Embeddings API + numpy cosine similarity.
Stores embeddings as JSON blobs in a local SQLite file.

This is functionally equivalent to ChromaDB for our use case,
and is a great talking point in interviews — it shows understanding
of how vector databases work internally.
"""
import json
import math
import sqlite3
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

import numpy as np
from openai import OpenAI

from backend.config import settings

_client: Optional[OpenAI] = None


def _get_openai_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def _embed(texts: List[str]) -> List[List[float]]:
    """Call the OpenAI Embeddings API. Returns list of float vectors."""
    client = _get_openai_client()
    resp = client.embeddings.create(
        model=settings.openai_embedding_model,
        input=texts,
    )
    return [item.embedding for item in resp.data]


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    dot = float(np.dot(va, vb))
    norm = float(np.linalg.norm(va) * np.linalg.norm(vb))
    return dot / norm if norm > 0 else 0.0


class SQLiteVectorStore:
    """
    Lightweight vector store backed by a single SQLite file.

    Schema:
      chunks(id TEXT PK, content TEXT, embedding TEXT, doc_type TEXT,
             filename TEXT, page INTEGER, source_id TEXT)
    """

    def __init__(self, db_path: str = "./vector_store.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    id        TEXT PRIMARY KEY,
                    content   TEXT NOT NULL,
                    embedding TEXT NOT NULL,
                    doc_type  TEXT DEFAULT 'other',
                    filename  TEXT DEFAULT '',
                    page      INTEGER DEFAULT 0,
                    source_id TEXT DEFAULT ''
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_doc_type ON chunks(doc_type)")

    def add_texts(
        self,
        texts: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
    ) -> List[str]:
        """Embed texts and store them. Returns list of chunk IDs."""
        if not texts:
            return []

        metadatas = metadatas or [{} for _ in texts]
        embeddings = _embed(texts)
        ids = []

        with self._conn() as conn:
            for text, emb, meta in zip(texts, embeddings, metadatas):
                chunk_id = str(uuid.uuid4())
                conn.execute(
                    """INSERT INTO chunks (id, content, embedding, doc_type, filename, page, source_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        chunk_id,
                        text,
                        json.dumps(emb),
                        meta.get("doc_type", "other"),
                        meta.get("filename", ""),
                        meta.get("page", 0),
                        meta.get("source_id", ""),
                    ),
                )
                ids.append(chunk_id)
        return ids

    def similarity_search(
        self,
        query: str,
        k: int = 5,
        doc_type_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Return top-k most similar chunks with relevance scores."""
        if not query.strip():
            return []

        query_emb = _embed([query])[0]

        with self._conn() as conn:
            if doc_type_filter:
                rows = conn.execute(
                    "SELECT * FROM chunks WHERE doc_type = ?", (doc_type_filter,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM chunks").fetchall()

        if not rows:
            return []

        scored = []
        for row in rows:
            stored_emb = json.loads(row["embedding"])
            score = _cosine_similarity(query_emb, stored_emb)
            scored.append({
                "content": row["content"],
                "score": round(score, 4),
                "source": row["filename"],
                "doc_type": row["doc_type"],
                "page": row["page"],
            })

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:k]

    def count(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]

    def delete_by_filename(self, filename: str):
        with self._conn() as conn:
            conn.execute("DELETE FROM chunks WHERE filename = ?", (filename,))


# Module-level singleton
_store: Optional[SQLiteVectorStore] = None


def get_vector_store() -> SQLiteVectorStore:
    global _store
    if _store is None:
        _store = SQLiteVectorStore(db_path=settings.chroma_persist_directory + "/vectors.db")
    return _store
