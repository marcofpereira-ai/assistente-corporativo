"""Avaliação reproduzível do assistente e geração de evidências."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .schemas import RetrievedChunk, Source


class EvalCase(BaseModel):
    id: str
    question: str
    expected_chunk_ids: list[str] = Field(default_factory=list)
    reference_answer: str
    category: str
    expect_insufficient: bool = False


class EvalCaseSet(BaseModel):
    cases: list[EvalCase]


class EvalResult(BaseModel):
    case_id: str
    question: str
    category: str
    expected_chunk_ids: list[str]
    reference_answer: str
    expect_insufficient: bool
    retrieved_ids: list[str] = Field(default_factory=list)
    retrieved: list[RetrievedChunk] = Field(default_factory=list)
    answer: str = ""
    sources: list[Source] = Field(default_factory=list)
    insufficient: bool = False
    error: str | None = None
    latency_ms: float = 0.0
    retrieval_hit: bool | None = None
    retrieval_recall: float | None = None
    refusal_correct: bool = False
    citation_valid: bool = False


class EvalSummary(BaseModel):
    total_cases: int
    answerable_cases: int
    no_answer_cases: int
    retrieval_hits: int
    retrieval_hit_rate: float
    mean_recall: float
    refusals_correct: int
    refusal_accuracy: float
    citations_valid: int
    citation_valid_rate: float
    errors: int
    mean_latency_ms: float


class EvalRun(BaseModel):
    generated_at: str
    settings: dict[str, Any]
    summary: EvalSummary
    results: list[EvalResult]


def load_cases(path: Path | str) -> list[EvalCase]:
    case_set = EvalCaseSet.model_validate_json(Path(path).read_text(encoding="utf-8"))
    if not case_set.cases:
        raise ValueError("A base de avaliação não contém casos.")
    return case_set.cases


def summarize(results: list[EvalResult]) -> EvalSummary:
    answerable = [item for item in results if not item.expect_insufficient]
    no_answer = [item for item in results if item.expect_insufficient]
    retrieval_hits = sum(1 for item in answerable if item.retrieval_hit is True)
    recalls = [item.retrieval_recall for item in answerable if item.retrieval_recall is not None]
    refusals_correct = sum(1 for item in no_answer if item.refusal_correct)
    cited = sum(1 for item in results if item.citation_valid)
    errors = sum(1 for item in results if item.error)
    return EvalSummary(
        total_cases=len(results),
        answerable_cases=len(answerable),
        no_answer_cases=len(no_answer),
        retrieval_hits=retrieval_hits,
        retrieval_hit_rate=retrieval_hits / len(answerable) if answerable else 0.0,
        mean_recall=sum(recalls) / len(recalls) if recalls else 0.0,
        refusals_correct=refusals_correct,
        refusal_accuracy=refusals_correct / len(no_answer) if no_answer else 0.0,
        citations_valid=cited,
        citation_valid_rate=cited / len(results) if results else 0.0,
        errors=errors,
        mean_latency_ms=(
            sum(item.latency_ms for item in results) / len(results) if results else 0.0
        ),
    )


def run_evaluation(
    engine: Any,
    cases: list[EvalCase],
    top_k: int | None = None,
    progress: Callable[[int, int, EvalResult], None] | None = None,
) -> list[EvalResult]:
    results: list[EvalResult] = []
    for case in cases:
        started = time.perf_counter()
        error: str | None = None
        result = None
        try:
            if top_k is None:
                result = engine.ask(case.question)
            else:
                result = engine.ask(case.question, top_k=top_k)
        except Exception as exc:
            detail = str(exc).strip().replace("\n", " ")[:400]
            error = f"{type(exc).__name__}: {detail}"
        latency_ms = (time.perf_counter() - started) * 1000

        if result is None:
            evaluation_result = EvalResult(
                case_id=case.id,
                question=case.question,
                category=case.category,
                expected_chunk_ids=case.expected_chunk_ids,
                reference_answer=case.reference_answer,
                expect_insufficient=case.expect_insufficient,
                error=error,
                latency_ms=latency_ms,
            )
            results.append(evaluation_result)
            if progress is not None:
                progress(len(results), len(cases), evaluation_result)
            continue

        retrieved_ids = [item.chunk.id for item in result.retrieved]
        expected = set(case.expected_chunk_ids)
        retrieved_set = set(retrieved_ids)
        retrieval_hit: bool | None = None
        retrieval_recall: float | None = None
        if expected:
            retrieval_hit = expected.issubset(retrieved_set)
            retrieval_recall = len(expected & retrieved_set) / len(expected)

        citation_valid = (
            not result.sources
            if result.insufficient
            else bool(result.sources)
            and all(source.id in retrieved_set for source in result.sources)
        )
        refusal_correct = result.insufficient == case.expect_insufficient
        evaluation_result = EvalResult(
            case_id=case.id,
            question=case.question,
            category=case.category,
            expected_chunk_ids=case.expected_chunk_ids,
            reference_answer=case.reference_answer,
            expect_insufficient=case.expect_insufficient,
            retrieved_ids=retrieved_ids,
            retrieved=result.retrieved,
            answer=result.answer,
            sources=result.sources,
            insufficient=result.insufficient,
            error=error,
            latency_ms=latency_ms,
            retrieval_hit=retrieval_hit,
            retrieval_recall=retrieval_recall,
            refusal_correct=refusal_correct,
            citation_valid=citation_valid,
        )
        results.append(evaluation_result)
        if progress is not None:
            progress(len(results), len(cases), evaluation_result)
    return results


def _settings_snapshot(engine: Any, top_k: int | None) -> dict[str, Any]:
    settings = engine.settings
    return {
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.embedding_model,
        "temperature": settings.temperature,
        "min_similarity": settings.min_similarity,
        "top_k": top_k if top_k is not None else settings.top_k,
    }


def evaluate(
    engine: Any,
    cases_path: Path | str,
    top_k: int | None = None,
    progress: Callable[[int, int, EvalResult], None] | None = None,
) -> EvalRun:
    cases = load_cases(cases_path)
    results = run_evaluation(engine, cases, top_k=top_k, progress=progress)
    return EvalRun(
        generated_at=datetime.now(UTC).isoformat(timespec="seconds"),
        settings=_settings_snapshot(engine, top_k),
        summary=summarize(results),
        results=results,
    )


def load_qualitative_review(path: Path | str) -> dict[str, Any] | None:
    review_path = Path(path)
    if not review_path.exists():
        return None
    return json.loads(review_path.read_text(encoding="utf-8"))


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def _list_ids(ids: list[str], empty: str = "—") -> str:
    return ", ".join(f"`{item}`" for item in ids) if ids else empty


def render_markdown(run: EvalRun, qualitative_review: dict[str, Any] | None = None) -> str:
    summary = run.summary
    settings = run.settings
    lines: list[str] = [
        "# Evidências de teste e avaliação",
        "",
        f"**Gerado em:** {run.generated_at}",
        "",
        "Este relatório é produzido pela execução real do assistente. Para cada pergunta, "
        "registra os chunks recuperados, a resposta gerada, as fontes usadas e as métricas "
        "automáticas de recuperação, recusa e citação.",
        "",
        "## Configuração avaliada",
        "",
        "| Item | Valor |",
        "|---|---|",
        f"| LLM | `{settings['llm_provider']}` / `{settings['llm_model']}` |",
        f"| Embeddings | `{settings['embedding_provider']}` / `{settings['embedding_model']}` |",
        f"| Top-K | {settings['top_k']} |",
        f"| Temperatura | {settings['temperature']} |",
        "| Limite mínimo de similaridade | "
        + (
            "desabilitado"
            if settings["min_similarity"] is None
            else str(settings["min_similarity"])
        )
        + " |",
        "",
        "## Resumo",
        "",
        "| Métrica | Resultado |",
        "|---|---|",
        f"| Casos avaliados | {summary.total_cases} |",
        f"| Perguntas respondíveis | {summary.answerable_cases} |",
        f"| Perguntas fora da base | {summary.no_answer_cases} |",
        f"| Chunks esperados recuperados (Hit@K) | "
        f"{summary.retrieval_hits}/{summary.answerable_cases} "
        f"({_percent(summary.retrieval_hit_rate)}) |",
        f"| Recall médio dos chunks esperados | {_percent(summary.mean_recall)} |",
        f"| Recusa correta | {summary.refusals_correct}/{summary.no_answer_cases} "
        f"({_percent(summary.refusal_accuracy)}) |",
        f"| Validade das citações | {summary.citations_valid}/{summary.total_cases} "
        f"({_percent(summary.citation_valid_rate)}) |",
        f"| Erros de execução | {summary.errors} |",
        f"| Latência média por pergunta | {summary.mean_latency_ms:.0f} ms |",
        "",
        "## Critérios automáticos",
        "",
        "| Critério | Situação |",
        "|---|---|",
        f"| Todos os chunks esperados aparecem no Top-K das perguntas respondíveis | "
        f"{'Atende' if summary.retrieval_hits == summary.answerable_cases else 'Não atende'} |",
        f"| Recusa correta em todas as perguntas fora da base | "
        f"{'Atende' if summary.refusals_correct == summary.no_answer_cases else 'Não atende'} |",
        "| Toda resposta não-fallback tem ao menos uma fonte válida | "
        f"{'Atende' if summary.citation_valid_rate == 1.0 else 'Não atende'} |",
        f"| Execução sem erros | {'Atende' if summary.errors == 0 else 'Não atende'} |",
        "",
        "A qualidade semântica das respostas é verificada separadamente por revisão "
        "qualitativa. "
        "As métricas automáticas não detectam, por si só, uma afirmação incorreta que tenha "
        "sido acompanhada de uma fonte recuperada.",
        "",
    ]

    if qualitative_review:
        lines.extend(
            [
                "## Revisão qualitativa",
                "",
                "**Revisão registrada em:** "
                f"{qualitative_review.get('reviewed_at', 'não informado')}",
                "",
                f"{qualitative_review.get('notes', '')}",
                "",
                "| Caso | Situação | Observação |",
                "|---|---|---|",
            ]
        )
        reviews = qualitative_review.get("cases", {})
        for result in run.results:
            review = reviews.get(result.case_id, {})
            lines.append(
                f"| {result.case_id} | {review.get('status', 'pendente')} | "
                f"{review.get('comment', '')} |"
            )
        lines.append("")
    else:
        lines.extend(
            [
                "## Revisão qualitativa",
                "",
                "Ainda não há revisão qualitativa registrada para esta execução.",
                "",
            ]
        )

    lines.extend(["## Evidências por pergunta", ""])
    for result in run.results:
        lines.extend(
            [
                f"### {result.case_id} — {result.category}",
                "",
                f"**Pergunta:** {result.question}",
                "",
                "**Chunks esperados:** "
                + _list_ids(result.expected_chunk_ids, "nenhum (deve recusar)"),
                "",
                f"**Chunks recuperados:** {_list_ids(result.retrieved_ids)}",
                "",
                "**Trechos recuperados:**",
                "",
            ]
        )
        if result.retrieved:
            for item in result.retrieved:
                chunk = item.chunk
                lines.extend(
                    [
                        f"{item.rank}. **[{chunk.id}] {chunk.title}** — score `{item.score:.3f}`",
                        "",
                        f"   > {chunk.display_text}",
                        "",
                    ]
                )
        else:
            lines.extend(["Nenhum trecho recuperado.", ""])

        lines.extend(["**Resposta gerada:**", "", result.answer or "(sem resposta)", ""])
        if result.sources:
            lines.extend(
                [
                    "**Fontes usadas:** "
                    + ", ".join(f"[{source.id}] {source.title}" for source in result.sources),
                    "",
                ]
            )
        else:
            lines.extend(["**Fontes usadas:** nenhuma", ""])

        lines.extend(
            [
                "**Resposta de referência do desafio:**",
                "",
                result.reference_answer,
                "",
            ]
        )
        if result.retrieval_hit is None:
            retrieval_label = "não se aplica (fora da base)"
        else:
            retrieval_label = "sim" if result.retrieval_hit else "não"
            if result.retrieval_recall is not None:
                retrieval_label += f"; recall={_percent(result.retrieval_recall)}"
        lines.extend(
            [
                f"**Métricas:** Hit@K={retrieval_label}; "
                f"recusa correta={'sim' if result.refusal_correct else 'não'}; "
                f"citação válida={'sim' if result.citation_valid else 'não'}; "
                f"latência={result.latency_ms:.0f} ms.",
                "",
            ]
        )
        if result.error:
            lines.extend([f"**Erro:** `{result.error}`", ""])

    lines.extend(
        [
            "## Limitações conhecidas",
            "",
            "- A base é fictícia, fixa e tem 15 chunks; não há busca web nem conhecimento externo.",
            "- Os arquivos não informam versão, data de vigência ou área responsável "
            "pela política.",
            "- Não há memória de conversa: cada pergunta é avaliada isoladamente.",
            "- Respostas de um LLM local podem variar com versão do modelo e "
            "parâmetros de execução; "
            "a configuração avaliada está registrada no início deste relatório.",
            "- A avaliação automática de citações verifica a origem dos IDs, não se cada afirmação "
            "é integralmente sustentada pelo trecho. A revisão qualitativa é necessária "
            "para essa dimensão.",
            "",
        ]
    )
    return "\n".join(lines)


def evaluate_and_write(
    engine: Any,
    cases_path: Path | str,
    report_path: Path | str,
    results_path: Path | str,
    *,
    top_k: int | None = None,
    qualitative_review_path: Path | str | None = None,
    progress: Callable[[int, int, EvalResult], None] | None = None,
) -> EvalRun:
    run = evaluate(engine, cases_path, top_k=top_k, progress=progress)
    review = (
        load_qualitative_review(qualitative_review_path)
        if qualitative_review_path is not None
        else None
    )
    report = render_markdown(run, review)

    report_file = Path(report_path)
    results_file = Path(results_path)
    report_file.parent.mkdir(parents=True, exist_ok=True)
    results_file.parent.mkdir(parents=True, exist_ok=True)
    results_file.write_text(
        json.dumps(run.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    report_file.write_text(report, encoding="utf-8")
    return run


def load_eval_run(path: Path | str) -> EvalRun:
    return EvalRun.model_validate_json(Path(path).read_text(encoding="utf-8"))
