"""Grafo LangGraph: retrieve → generate → validate → resposta/fallback."""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from .generation import Answerer
from .prompts import FALLBACK_ANSWER
from .retrieval import RetrieverProtocol
from .schemas import DraftAnswer, RetrievedChunk, Source


class RAGState(TypedDict, total=False):
    question: str
    top_k: int
    retrieved: list[RetrievedChunk]
    draft: DraftAnswer | None
    answer: str
    sources: list[Source]
    insufficient: bool
    validation_errors: list[str]


def _sources_from_draft(
    draft: DraftAnswer,
    retrieved: list[RetrievedChunk],
) -> tuple[list[Source], list[str]]:
    errors: list[str] = []
    requested_ids = [chunk_id.strip() for chunk_id in draft.used_chunk_ids if chunk_id.strip()]
    if not requested_ids:
        errors.append("A resposta não indicou nenhuma fonte.")
        return [], errors

    retrieved_by_id = {item.chunk.id: item for item in retrieved}
    invalid_ids = [chunk_id for chunk_id in requested_ids if chunk_id not in retrieved_by_id]
    if invalid_ids:
        errors.append(
            "A resposta citou fontes que não estão entre os chunks recuperados: "
            + ", ".join(sorted(set(invalid_ids)))
            + "."
        )
        return [], errors

    used_ids = set(requested_ids)
    sources = [
        Source(
            id=item.chunk.id,
            title=item.chunk.title,
            source=item.chunk.source,
            text=item.chunk.text,
            score=item.score,
        )
        for item in retrieved
        if item.chunk.id in used_ids
    ]
    return sources, errors


def build_graph(
    retriever: RetrieverProtocol,
    answerer: Answerer,
    *,
    min_similarity: float | None = None,
) -> CompiledStateGraph:
    """Compila o grafo. `min_similarity` é opcional e fica desligado por padrão."""

    def retrieve_node(state: RAGState) -> RAGState:
        try:
            retrieved = retriever.retrieve(
                state["question"],
                top_k=state.get("top_k", 5),
            )
            return {
                "retrieved": retrieved,
                "draft": None,
                "answer": "",
                "sources": [],
                "insufficient": False,
                "validation_errors": [],
            }
        except Exception as exc:
            return {
                "retrieved": [],
                "draft": None,
                "answer": "",
                "sources": [],
                "insufficient": True,
                "validation_errors": [f"Falha na recuperação: {exc}"],
            }

    def route_after_retrieve(state: RAGState) -> str:
        retrieved = state.get("retrieved", [])
        if not retrieved:
            return "insufficient"
        if min_similarity is not None and max(item.score for item in retrieved) < min_similarity:
            return "insufficient"
        return "generate"

    def generate_node(state: RAGState) -> RAGState:
        try:
            draft = answerer.answer(state["question"], state.get("retrieved", []))
            return {"draft": draft}
        except Exception as exc:
            return {
                "draft": None,
                "validation_errors": [f"Falha na geração: {exc}"],
            }

    def validate_node(state: RAGState) -> RAGState:
        errors = list(state.get("validation_errors", []))
        draft = state.get("draft")
        if draft is None:
            if not errors:
                errors.append("Não foi produzida uma resposta estruturada.")
            return {
                "answer": "",
                "sources": [],
                "insufficient": True,
                "validation_errors": errors,
            }
        if draft.insufficient:
            errors.append("O modelo indicou que os trechos não respondem à pergunta.")
            return {
                "answer": "",
                "sources": [],
                "insufficient": True,
                "validation_errors": errors,
            }

        answer = draft.answer.strip()
        if not answer:
            errors.append("A resposta veio vazia.")
        sources, source_errors = _sources_from_draft(draft, state.get("retrieved", []))
        errors.extend(source_errors)
        if errors:
            return {
                "answer": "",
                "sources": [],
                "insufficient": True,
                "validation_errors": errors,
            }
        return {
            "answer": answer,
            "sources": sources,
            "insufficient": False,
            "validation_errors": [],
        }

    def route_after_validate(state: RAGState) -> str:
        if state.get("insufficient") or state.get("validation_errors"):
            return "insufficient"
        return "end"

    def insufficient_node(state: RAGState) -> RAGState:
        return {
            "answer": FALLBACK_ANSWER,
            "sources": [],
            "insufficient": True,
            "validation_errors": list(state.get("validation_errors", [])),
        }

    workflow = StateGraph(RAGState)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("generate", generate_node)
    workflow.add_node("validate", validate_node)
    workflow.add_node("insufficient", insufficient_node)
    workflow.add_edge(START, "retrieve")
    workflow.add_conditional_edges(
        "retrieve",
        route_after_retrieve,
        {"generate": "generate", "insufficient": "insufficient"},
    )
    workflow.add_edge("generate", "validate")
    workflow.add_conditional_edges(
        "validate",
        route_after_validate,
        {"end": END, "insufficient": "insufficient"},
    )
    workflow.add_edge("insufficient", END)
    return workflow.compile()
