from __future__ import annotations

import pytest
from pydantic import ValidationError

from assistente_corporativo.config import OLLAMA_BASE_URL, OPENAI_BASE_URL, Settings
from assistente_corporativo.embeddings import build_embedder
from assistente_corporativo.exceptions import ConfigurationError
from assistente_corporativo.generation import build_chat_model


def test_defaults_are_local_and_configurable() -> None:
    settings = Settings(_env_file=None)
    assert settings.top_k == 5
    assert settings.embedding_provider == "ollama"
    assert settings.embedding_model == "bge-m3"
    assert settings.llm_provider == "ollama"
    assert settings.llm_model == "qwen2.5:7b"
    assert settings.effective_embedding_base_url == OLLAMA_BASE_URL
    assert settings.effective_llm_base_url == OLLAMA_BASE_URL
    assert settings.min_similarity is None


def test_environment_overrides_and_empty_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TOP_K", "7")
    monkeypatch.setenv("MIN_SIMILARITY", "")
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "modelo-exemplo")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "openai")
    monkeypatch.setenv("EMBEDDING_MODEL", "embedding-exemplo")
    settings = Settings(_env_file=None)
    assert settings.top_k == 7
    assert settings.min_similarity is None
    assert settings.llm_provider == "openai"
    assert settings.effective_llm_base_url == OPENAI_BASE_URL
    assert settings.effective_embedding_base_url == OPENAI_BASE_URL


def test_top_k_must_be_positive() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, top_k=0)


def test_invalid_provider_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_provider="desconhecido")


def test_openai_provider_requires_api_key() -> None:
    settings = Settings(
        _env_file=None,
        llm_provider="openai",
        llm_model="modelo-exemplo",
        llm_api_key=None,
    )
    with pytest.raises(ConfigurationError, match="LLM_API_KEY"):
        build_chat_model(settings)

    embedder_settings = Settings(
        _env_file=None,
        embedding_provider="openai",
        embedding_model="embedding-exemplo",
        embedding_api_key=None,
    )
    with pytest.raises(ConfigurationError, match="EMBEDDING_API_KEY"):
        build_embedder(embedder_settings)


def test_cloud_clients_can_be_built_without_network() -> None:
    settings = Settings(
        _env_file=None,
        llm_provider="openai",
        llm_model="modelo-exemplo",
        llm_api_key="chave-de-teste",
        embedding_provider="openai",
        embedding_model="embedding-exemplo",
        embedding_api_key="chave-de-teste",
    )
    assert build_chat_model(settings) is not None
    assert build_embedder(settings) is not None
