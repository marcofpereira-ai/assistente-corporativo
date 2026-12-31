from __future__ import annotations

import pytest

from assistente_corporativo.retrieval import Retriever


class FakeEmbedder:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def embed_query(self, text: str) -> list[float]:
        self.queries.append(text)
        return [1.0, 0.0]

    def embed_documents(self, texts):
        return [[1.0, 0.0] for _ in texts]


class FakeStore:
    def __init__(self, results):
        self.results = results
        self.calls: list[tuple[list[float], int]] = []

    def search(self, query_vector, top_k: int):
        self.calls.append((list(query_vector), top_k))
        return self.results[:top_k]


def test_retriever_embeds_clean_question_and_forwards_top_k(retrieved_factory) -> None:
    results = [retrieved_factory("006"), retrieved_factory("005", rank=2, score=0.8)]
    embedder = FakeEmbedder()
    store = FakeStore(results)
    retriever = Retriever(embedder, store)  # type: ignore[arg-type]
    found = retriever.retrieve("  O que diz a política?  ", top_k=1)
    assert len(found) == 1
    assert embedder.queries == ["O que diz a política?"]
    assert store.calls == [([1.0, 0.0], 1)]


def test_retriever_rejects_empty_question() -> None:
    retriever = Retriever(FakeEmbedder(), FakeStore([]))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="vazia"):
        retriever.retrieve("   ", top_k=1)
