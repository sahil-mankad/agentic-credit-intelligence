"""Typed, environment-driven application settings.

Model identifiers are deliberately configuration values. Provider implementations consume
these settings, while domain and workflow code depends only on provider protocols.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelProfileSettings(BaseSettings):
    """Configuration for one local chat-model profile."""

    model_config = SettingsConfigDict(extra="ignore")

    name: str
    model: str
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, gt=0)


class Settings(BaseSettings):
    """Runtime settings with safe local defaults and environment overrides."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    app_name: str = "agentic-credit-intelligence"
    environment: str = "local"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://credit:credit@localhost:5432/credit"
    qdrant_url: str = "http://localhost:6333"
    ollama_base_url: str = "http://localhost:11434"
    mcp_financial_url: str = "http://localhost:8001"

    light_model: str = "llama3.2:1b"
    strong_model: str = "qwen2.5:1.5b-instruct"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dimension: int = Field(default=384, gt=0)
    reranker_name: str = "lexical-baseline"

    max_workflow_steps: int = Field(default=20, gt=0)
    workflow_timeout_seconds: int = Field(default=300, gt=0)
    retrieval_top_k: int = Field(default=8, gt=0)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide validated settings instance."""

    return Settings()
