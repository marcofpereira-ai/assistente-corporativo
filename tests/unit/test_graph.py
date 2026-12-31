from __future__ import annotations

from assistente_corporativo.graph import build_graph
from assistente_corporativo.prompts import FALLBACK_ANSWER
from assistente_corporativo.schemas import DraftAnswer


class StaticRetriever:
    def __init__(self, results, error: Exception | None = None) -> None:
        self.results = results
        self.error = error
        self.calls: list[tuple[str, int]] = []

    def retrieve(self, question: str, top_k: int):
        self.calls.append((question, top_k))
        if self.error is not None:
            raise self.error
        return self.results[:top_k]


class StaticAnswerer:
    def __init__(self, draft: DraftAnswer | None = None, error: Exception | None = None) -> None:
        self.draft = draft
        self.error = error
        self.calls = 0

    def answer(self, question: str, retrieved):
        self.calls += 1
        if self.error is not None:
            raise self.error
        assert self.draft is not None
        return self.draft


def _invoke(retriever, answerer, *, top_k: int = 5, min_similarity=None):
    graph = build_graph(retriever, answerer, min_similarity=min_similarity)
    return graph.invoke(
        {
            "question": "Qual é o limite diário de alimentação?",
            "top_k": top_k,
        }
    )


def test_valid_answer_returns_only_used_sources(retrieved_factory) -> None:
    retrieved = [
        retrieved_factory("006", score=0.9, rank=1),
        retrieved_factory("005", score=0.7, rank=2, title="Hospedagem"),
    ]
    retriever = StaticRetriever(retrieved)
    answerer = StaticAnswerer(
        DraftAnswer(
            answer="O limite é de R$ 120,00 por dia de viagem.",
            used_chunk_ids=["006"],
        )
    )
    final = _invoke(retriever, answerer, top_k=2)
    assert final["answer"].startswith("O limite é de R$ 120,00")
    assert [source.id for source in final["sources"]] == ["006"]
    assert final["insufficient"] is False
    assert retriever.calls == [("Qual é o limite diário de alimentação?", 2)]
    assert len(final["retrieved"]) == 2


def test_no_retrieved_chunks_returns_fallback_without_llm_call() -> None:
    retriever = StaticRetriever([])
    answerer = StaticAnswerer(DraftAnswer(answer="inventado", used_chunk_ids=["006"]))
    final = _invoke(retriever, answerer)
    assert final["answer"] == FALLBACK_ANSWER
    assert final["insufficient"] is True
    assert final["sources"] == []
    assert answerer.calls == 0


def test_min_similarity_routes_to_fallback(retrieved_factory) -> None:
    retrieved = [retrieved_factory("006", score=0.31)]
    answerer = StaticAnswerer(DraftAnswer(answer="resposta", used_chunk_ids=["006"]))
    final = _invoke(StaticRetriever(retrieved), answerer, min_similarity=0.5)
    assert final["insufficient"] is True
    assert final["answer"] == FALLBACK_ANSWER
    assert answerer.calls == 0


def test_model_marked_insufficient_returns_fallback(retrieved_factory) -> None:
    retrieved = [retrieved_factory("006")]
    draft = DraftAnswer(answer="Não sei.", used_chunk_ids=[], insufficient=True)
    final = _invoke(StaticRetriever(retrieved), StaticAnswerer(draft))
    assert final["answer"] == FALLBACK_ANSWER
    assert final["insufficient"] is True
    assert final["sources"] == []
    assert any("não respondem" in error for error in final["validation_errors"])


def test_invented_source_id_is_rejected(retrieved_factory) -> None:
    retrieved = [retrieved_factory("006")]
    draft = DraftAnswer(answer="Resposta", used_chunk_ids=["999"])
    final = _invoke(StaticRetriever(retrieved), StaticAnswerer(draft))
    assert final["insufficient"] is True
    assert final["answer"] == FALLBACK_ANSWER
    assert any("999" in error for error in final["validation_errors"])


def test_answer_without_sources_is_rejected(retrieved_factory) -> None:
    retrieved = [retrieved_factory("006")]
    draft = DraftAnswer(answer="Resposta sem fonte.", used_chunk_ids=[])
    final = _invoke(StaticRetriever(retrieved), StaticAnswerer(draft))
    assert final["insufficient"] is True
    assert any("nenhuma fonte" in error for error in final["validation_errors"])


def test_empty_answer_is_rejected(retrieved_factory) -> None:
    retrieved = [retrieved_factory("006")]
    draft = DraftAnswer(answer="   ", used_chunk_ids=["006"])
    final = _invoke(StaticRetriever(retrieved), StaticAnswerer(draft))
    assert final["insufficient"] is True
    assert any("vazia" in error for error in final["validation_errors"])


def test_generation_error_is_safe_fallback(retrieved_factory) -> None:
    retrieved = [retrieved_factory("006")]
    final = _invoke(
        StaticRetriever(retrieved),
        StaticAnswerer(error=RuntimeError("provedor indisponível")),
    )
    assert final["insufficient"] is True
    assert final["answer"] == FALLBACK_ANSWER
    assert any("provedor indisponível" in error for error in final["validation_errors"])


def test_retrieval_error_is_safe_fallback() -> None:
    final = _invoke(
        StaticRetriever([], error=RuntimeError("índice fora do ar")),
        StaticAnswerer(DraftAnswer(answer="não importa", used_chunk_ids=["006"])),
    )
    assert final["insufficient"] is True
    assert final["answer"] == FALLBACK_ANSWER
    assert any("índice fora do ar" in error for error in final["validation_errors"])
