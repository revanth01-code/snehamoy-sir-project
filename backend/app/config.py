"""Application configuration loaded from environment variables."""

import tempfile
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Rayleigh Wave AI backend."""

    app_name: str = "Rayleigh Wave AI"
    app_version: str = "0.1.0"
    environment: str = "development"
    api_prefix: str = "/api/v1"
    host: str = "127.0.0.1"
    port: int = 8000
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    knowledge_base_dir: Path = Path(__file__).resolve().parents[2] / "knowledge_base"
    ai_provider: str = "unconfigured"
    ai_model_id: str = ""
    ocr_provider: str = "unconfigured"

    attachment_storage_dir: Path = Path(tempfile.gettempdir()) / "rayleigh_wave_ai_attachments"
    attachment_max_file_size_bytes: int = 10 * 1024 * 1024
    attachment_max_files_per_request: int = 10
    attachment_max_pdf_pages: int = 25
    attachment_max_docx_uncompressed_bytes: int = 25 * 1024 * 1024
    attachment_ttl_seconds: int = 3600

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        env_prefix="RAYLEIGH_",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
