import os
import uuid
from pathlib import Path
from typing import List, Dict, Any
import structlog

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain.schema import Document as LCDocument

from backend.config import settings
from .vector_store import get_vector_store

log = structlog.get_logger()


def load_document(file_path: str, doc_type: str, filename: str) -> List[LCDocument]:
    ext = Path(file_path).suffix.lower()
    if ext == ".pdf":
        loader = PyPDFLoader(file_path)
    elif ext in (".txt", ".md"):
        loader = TextLoader(file_path, encoding="utf-8")
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    docs = loader.load()
    for doc in docs:
        doc.metadata.update({
            "doc_type": doc_type,
            "filename": filename,
            "source_id": str(uuid.uuid4()),
        })
    return docs


def chunk_documents(docs: List[LCDocument]) -> List[LCDocument]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(docs)


async def ingest_document(file_path: str, doc_type: str, filename: str) -> int:
    """Load, chunk, and embed a document. Returns number of chunks created."""
    log.info("Ingesting document", filename=filename, doc_type=doc_type)
    docs = load_document(file_path, doc_type, filename)
    chunks = chunk_documents(docs)

    texts = [c.page_content for c in chunks]
    metadatas = [
        {
            "doc_type": c.metadata.get("doc_type", doc_type),
            "filename": c.metadata.get("filename", filename),
            "page": c.metadata.get("page", 0),
            "source_id": c.metadata.get("source_id", ""),
        }
        for c in chunks
    ]

    store = get_vector_store()
    store.add_texts(texts, metadatas)

    log.info("Document ingested", filename=filename, chunks=len(chunks))
    return len(chunks)
