from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # LLM
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    # Database
    database_url: str = "sqlite+aiosqlite:///./banking_analyst.db"
    # For PostgreSQL: postgresql+asyncpg://user:password@localhost:5432/banking_analyst

    # Vector store (SQLite-backed, pure Python — no C++ dependencies)
    chroma_persist_directory: str = "./vector_store"  # used as parent dir for vectors.db
    chroma_collection_name: str = "banking_documents"  # kept for config compatibility

    # App
    app_name: str = "AI Banking Risk & Compliance Analyst"
    debug: bool = False
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 50

    # MCP server
    mcp_host: str = "localhost"
    mcp_port: int = 8001

    # Risk thresholds
    low_risk_threshold: float = 40.0
    medium_risk_threshold: float = 70.0

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
