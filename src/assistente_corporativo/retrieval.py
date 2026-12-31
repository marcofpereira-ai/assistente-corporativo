"""Fachada de recuperação: embedding da pergunta + busca no FAISS."""

from __future__ import annotations

from typing import Protocol

from .embeddings import Embedder
from .schemas import RetrievedChunk
from .vector_store import FaissVectorStore


class RetrieverProtocol(Protocol):
    def retrieve(self, question: str, top_k: int) -> list[RetrievedChunk]: ...


class Retriever:
    def __init__(self, embedder: Embedder, store: FaissVectorStore) -> None:
        self._embedder = embedder
        self._store = store

    def retrieve(self, question: str, top_k: int) -> list[RetrievedChunk]:
        clean_question = question.strip()
        if not clean_question:
            raise ValueError("A pergunta não pode estar vazia.")
        query_vector = self._embedder.embed_query(clean_question)
        return self._store.search(query_vector, top_k=top_k)
