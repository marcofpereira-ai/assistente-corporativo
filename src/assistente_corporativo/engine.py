"""Fachada de alto nível para indexar e consultar o assistente."""

from __future__ import annotations

from typing import Any

from .config import Settings
from .documents import load_dataset
from .embeddings import build_embedder
from .exceptions import IndexMismatchError
from .generation import build_answerer
from .graph import RAGState, build_graph
from .retrieval import Retriever
from .schemas import ChunkDataset, RAGResult
from .vector_store import FaissVectorStore


class RagEngine:
    def __init__(
        self,
        graph: Any,
        settings: Settings,
        store: FaissVectorStore,
        dataset: ChunkDataset,
    ) -> None:
        self._graph = graph
        self.settings = settings
        self.store = store
        self.dataset = dataset

    @classmethod
    def from_settings(cls, settings: Settings) -> RagEngine:
        dataset = load_dataset(settings.chunks_dir)
        store = FaissVectorStore.load(
            settings.index_dir,
            settings,
            expected_fingerprint=dataset.fingerprint,
        )
        embedder = build_embedder(settings)
        answerer = build_answerer(settings)
        retriever = Retriever(embedder=embedder, store=store)
        graph = build_graph(
            retriever=retriever,
            answerer=answerer,
            min_similarity=settings.min_similarity,
        )
        return cls(graph=graph, settings=settings, store=store, dataset=dataset)

    def ask(self, question: str, top_k: int | None = None) -> RAGResult:
        clean_question = question.strip()
        if not clean_question:
            raise ValueError("A pergunta não pode estar vazia.")

        requested_top_k = self.settings.top_k if top_k is None else top_k
        if requested_top_k < 1:
            raise ValueError("top_k deve ser maior ou igual a 1.")
        effective_top_k = min(requested_top_k, len(self.store.manifest.chunks))

        state: RAGState = {
            "question": clean_question,
            "top_k": effective_top_k,
        }
        final_state: RAGState = self._graph.invoke(state)
        return RAGResult(
            question=clean_question,
            answer=final_state.get("answer", ""),
            sources=final_state.get("sources", []),
            retrieved=final_state.get("retrieved", []),
            insufficient=final_state.get("insufficient", False),
            validation_errors=final_state.get("validation_errors", []),
            top_k=effective_top_k,
        )


def ensure_index_compatible(settings: Settings) -> None:
    """Valida a compatibilidade entre base e índice sem construir o grafo."""

    dataset = load_dataset(settings.chunks_dir)
    try:
        FaissVectorStore.load(
            settings.index_dir,
            settings,
            expected_fingerprint=dataset.fingerprint,
        )
    except IndexMismatchError:
        raise
