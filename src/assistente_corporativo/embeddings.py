"""Integrações de embeddings para Ollama e endpoints compatíveis com OpenAI."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from langchain_ollama import OllamaEmbeddings
from langchain_openai import OpenAIEmbeddings

from .config import Settings
from .exceptions import ConfigurationError


class Embedder(Protocol):
    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class OllamaEmbedder:
    def __init__(self, model: str, base_url: str) -> None:
        self._client = OllamaEmbeddings(model=model, base_url=base_url)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._client.embed_documents(list(texts))

    def embed_query(self, text: str) -> list[float]:
        return self._client.embed_query(text)


class OpenAIEmbedder:
    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str,
        timeout: float,
    ) -> None:
        self._client = OpenAIEmbeddings(
            model=model,
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
            check_embedding_ctx_length=False,
        )

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._client.embed_documents(list(texts))

    def embed_query(self, text: str) -> list[float]:
        return self._client.embed_query(text)


def build_embedder(settings: Settings) -> Embedder:
    """Cria o provedor de embeddings configurado.

    Ollama funciona sem chave. Para o provedor `openai`, a chave é obrigatória e
    deve vir do ambiente; ela nunca é registrada em logs ou no manifesto.
    """

    if settings.embedding_provider == "ollama":
        return OllamaEmbedder(
            model=settings.embedding_model,
            base_url=settings.effective_embedding_base_url,
        )

    api_key = settings.embedding_api_key_value()
    if not api_key:
        raise ConfigurationError(
            "EMBEDDING_PROVIDER=openai exige EMBEDDING_API_KEY. "
            "Defina a chave no .env ou volte para EMBEDDING_PROVIDER=ollama."
        )
    return OpenAIEmbedder(
        model=settings.embedding_model,
        base_url=settings.effective_embedding_base_url,
        api_key=api_key,
        timeout=settings.request_timeout,
    )
