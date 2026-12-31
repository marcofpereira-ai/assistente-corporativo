"""Configuração da aplicação, carregada de ambiente e de um `.env` opcional."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Provider = Literal["ollama", "openai"]

OLLAMA_BASE_URL = "http://localhost:11434"
OPENAI_BASE_URL = "https://api.openai.com/v1"


class Settings(BaseSettings):
    """Configuração central do assistente.

    `LLM_PROVIDER` e `EMBEDDING_PROVIDER` aceitam:
    - `ollama`: modelo local servido pelo Ollama;
    - `openai`: endpoint compatível com a API OpenAI (inclui OpenAI, Groq,
      OpenRouter e servidores locais compatíveis, conforme o modelo escolhido).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    chunks_dir: Path = Path("chunks")
    index_dir: Path = Path("artifacts/index")

    top_k: int = Field(default=5, ge=1, le=50)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    min_similarity: float | None = Field(default=None, ge=-1.0, le=1.0)
    request_timeout: float = Field(default=180.0, gt=0)

    embedding_provider: Provider = "ollama"
    embedding_model: str = Field(default="bge-m3", min_length=1)
    embedding_base_url: str | None = None
    embedding_api_key: SecretStr | None = None

    llm_provider: Provider = "ollama"
    llm_model: str = Field(default="qwen2.5:7b", min_length=1)
    llm_base_url: str | None = None
    llm_api_key: SecretStr | None = None
    llm_num_ctx: int = Field(default=4096, ge=1024)
    llm_num_predict: int = Field(default=512, ge=64)
    llm_structured_mode: Literal["json_schema", "function_calling", "json_mode"] = "json_schema"

    @field_validator(
        "embedding_base_url",
        "embedding_api_key",
        "llm_base_url",
        "llm_api_key",
        "min_similarity",
        mode="before",
    )
    @classmethod
    def _empty_string_to_none(cls, value: object) -> object:
        if value == "":
            return None
        return value

    @property
    def effective_embedding_base_url(self) -> str:
        if self.embedding_base_url:
            return self.embedding_base_url
        return OLLAMA_BASE_URL if self.embedding_provider == "ollama" else OPENAI_BASE_URL

    @property
    def effective_llm_base_url(self) -> str:
        if self.llm_base_url:
            return self.llm_base_url
        return OLLAMA_BASE_URL if self.llm_provider == "ollama" else OPENAI_BASE_URL

    def embedding_api_key_value(self) -> str | None:
        return (
            self.embedding_api_key.get_secret_value()
            if self.embedding_api_key is not None
            else None
        )

    def llm_api_key_value(self) -> str | None:
        return self.llm_api_key.get_secret_value() if self.llm_api_key is not None else None
