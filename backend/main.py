import os
import structlog
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.database import init_db
from backend.api import (
    documents_router,
    query_router,
    history_router,
    customers_router,
    simulator_router,
)
from backend.mcp_tools import mcp_router

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Starting up AI Banking Risk & Compliance Analyst")
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.chroma_persist_directory, exist_ok=True)
    await init_db()
    log.info("Database initialized")
    yield
    log.info("Shutting down")


app = FastAPI(
    title=settings.app_name,
    description=(
        "A multi-agent AI system for banking risk assessment and compliance analysis. "
        "Built with LangGraph, FastAPI, RAG, and MCP."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router, prefix="/api/v1")
app.include_router(query_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")
app.include_router(customers_router, prefix="/api/v1")
app.include_router(simulator_router, prefix="/api/v1")
app.include_router(mcp_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
