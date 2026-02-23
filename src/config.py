"""
Application configuration loaded from environment variables.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # --- LLM ---
    google_api_key: str = Field(..., description="Google Gemini API key")
    llm_model: str = Field(default="gemini-2.5-flash", description="Gemini model name")
    llm_temperature: float = Field(default=0.2, description="LLM temperature for scoring")

    # --- PostgreSQL ---
    database_url: str = Field(
        default="postgresql+asyncpg://hireiq:hireiq_secret@localhost:5432/hireiq",
        description="Async database URL",
    )
    database_url_sync: str = Field(
        default="postgresql://hireiq:hireiq_secret@localhost:5432/hireiq",
        description="Sync database URL for Alembic",
    )

    # --- Redis ---
    redis_url: str = Field(default="redis://localhost:6379/0")

    # --- ChromaDB ---
    chroma_persist_dir: str = Field(default="./data/chroma")
    chroma_collection_name: str = Field(default="hireiq_resumes")

    # --- AWS S3 ---
    aws_access_key_id: str = Field(default="")
    aws_secret_access_key: str = Field(default="")
    s3_bucket_name: str = Field(default="hireiq-resumes")
    s3_region: str = Field(default="ap-south-1")
    use_s3: bool = Field(default=False, description="Use S3 for resume storage (default: local disk)")

    # --- Application ---
    storage_dir: str = Field(default="./storage/resumes")
    log_level: str = Field(default="INFO")
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    streamlit_port: int = Field(default=8501)

    # --- Embedding ---
    embedding_model: str = Field(default="all-MiniLM-L6-v2")

    # --- Screening ---
    top_n_shortlist: int = Field(default=10, description="Number of candidates to shortlist")
    max_batch_size: int = Field(default=50, description="Max resumes per batch")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    """Cached singleton for settings."""
    return Settings()
