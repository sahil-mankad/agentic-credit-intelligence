"""Tests for configuration defaults and model substitution."""

from src.config.settings import Settings


def test_lightweight_model_defaults() -> None:
    settings = Settings()

    assert settings.light_model == "llama3.2:1b"
    assert settings.strong_model == "qwen2.5:1.5b-instruct"
    assert settings.embedding_model == "BAAI/bge-small-en-v1.5"
    assert settings.embedding_dimension == 384


def test_models_are_replaceable_without_workflow_changes() -> None:
    settings = Settings(
        light_model="custom-light",
        strong_model="custom-strong",
        embedding_model="custom-embeddings",
        embedding_dimension=768,
    )

    assert settings.light_model == "custom-light"
    assert settings.strong_model == "custom-strong"
    assert settings.embedding_model == "custom-embeddings"
    assert settings.embedding_dimension == 768
