"""Geração de respostas com LLM local ou endpoint compatível com OpenAI."""

from __future__ import annotations

from typing import Protocol

from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from .config import Settings
from .exceptions import ConfigurationError, GenerationError
from .prompts import build_context, build_messages
from .schemas import DraftAnswer, RetrievedChunk


class Answerer(Protocol):
    def answer(self, question: str, retrieved: list[RetrievedChunk]) -> DraftAnswer: ...


class ChatAnswerer:
    """Adapta um chat model estruturado ao contrato usado pelo grafo."""

    def __init__(self, chat_model: BaseChatModel, structured_mode: str) -> None:
        self._structured_model = chat_model.with_structured_output(
            DraftAnswer,
            method=structured_mode,
        )

    def answer(self, question: str, retrieved: list[RetrievedChunk]) -> DraftAnswer:
        if not retrieved:
            raise GenerationError("Não há trechos recuperados para gerar uma resposta.")
        messages = build_messages(question, build_context(retrieved))
        try:
            result = self._structured_model.invoke(messages)
        except Exception as exc:
            detail = str(exc).strip().replace("\n", " ")[:400]
            raise GenerationError(
                f"Falha ao obter resposta estruturada do modelo: {detail}"
            ) from exc

        try:
            if isinstance(result, DraftAnswer):
                return result
            if isinstance(result, dict):
                return DraftAnswer.model_validate(result)
            return DraftAnswer.model_validate(result)
        except Exception as exc:
            raise GenerationError(
                "O modelo respondeu em formato diferente do contrato DraftAnswer."
            ) from exc


def build_chat_model(settings: Settings) -> BaseChatModel:
    if settings.llm_provider == "ollama":
        return ChatOllama(
            model=settings.llm_model,
            base_url=settings.effective_llm_base_url,
            temperature=settings.temperature,
            num_ctx=settings.llm_num_ctx,
            num_predict=settings.llm_num_predict,
        )

    api_key = settings.llm_api_key_value()
    if not api_key:
        raise ConfigurationError(
            "LLM_PROVIDER=openai exige LLM_API_KEY. "
            "Defina a chave no .env ou volte para LLM_PROVIDER=ollama."
        )
    return ChatOpenAI(
        model=settings.llm_model,
        api_key=api_key,
        base_url=settings.effective_llm_base_url,
        temperature=settings.temperature,
        timeout=settings.request_timeout,
        max_retries=2,
    )


def build_answerer(settings: Settings) -> Answerer:
    return ChatAnswerer(build_chat_model(settings), settings.llm_structured_mode)
