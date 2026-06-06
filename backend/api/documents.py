import os
import uuid
import aiofiles
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from backend.config import settings
from backend.database import get_db, Document
from backend.rag.ingestion import ingest_document
import structlog

log = structlog.get_logger()
router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}
DOC_TYPES = ["policy", "regulation", "kyc", "customer_profile", "aml", "other"]


class DocumentResponse(BaseModel):
    id: str
    filename: str
    doc_type: str
    status: str
    chunk_count: int
    uploaded_at: str

    class Config:
        from_attributes = True


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    doc_type: str = Form("other"),
    db: AsyncSession = Depends(get_db),
):
    if doc_type not in DOC_TYPES:
        raise HTTPException(status_code=400, detail=f"doc_type must be one of: {DOC_TYPES}")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Only {ALLOWED_EXTENSIONS} files are supported")

    # Check file size
    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large")

    # Save file
    os.makedirs(settings.upload_dir, exist_ok=True)
    doc_id = str(uuid.uuid4())
    safe_name = f"{doc_id}{ext}"
    file_path = os.path.join(settings.upload_dir, safe_name)

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    # Create DB record
    doc = Document(
        id=doc_id,
        filename=file.filename,
        doc_type=doc_type,
        file_path=file_path,
        status="processing",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    # Ingest in background
    background_tasks.add_task(_ingest_background, doc_id, file_path, doc_type, file.filename)

    return DocumentResponse(
        id=doc.id,
        filename=doc.filename,
        doc_type=doc.doc_type,
        status=doc.status,
        chunk_count=doc.chunk_count,
        uploaded_at=doc.uploaded_at.isoformat(),
    )


async def _ingest_background(doc_id: str, file_path: str, doc_type: str, filename: str):
    from backend.database.connection import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        try:
            chunk_count = await ingest_document(file_path, doc_type, filename)
            result = await session.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if doc:
                doc.chunk_count = chunk_count
                doc.status = "ready"
                await session.commit()
            log.info("Document ready", doc_id=doc_id, chunks=chunk_count)
        except Exception as e:
            log.error("Document ingestion failed", doc_id=doc_id, error=str(e))
            result = await session.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if doc:
                doc.status = "failed"
                await session.commit()


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).order_by(Document.uploaded_at.desc()))
    docs = result.scalars().all()
    return [
        DocumentResponse(
            id=d.id,
            filename=d.filename,
            doc_type=d.doc_type,
            status=d.status,
            chunk_count=d.chunk_count,
            uploaded_at=d.uploaded_at.isoformat(),
        )
        for d in docs
    ]


@router.delete("/{doc_id}")
async def delete_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.file_path and os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    await db.delete(doc)
    await db.commit()
    return {"message": "Document deleted", "id": doc_id}
