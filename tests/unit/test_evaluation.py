from __future__ import annotations

import json
from pathlib import Path

from assistente_corporativo.config import Settings
from assistente_corporativo.evaluation import (
    evaluate,
    evaluate_and_write,
    load_cases,
    render_markdown,
    run_evaluation,
    summarize,
)
from assistente_corporativo.schemas import RAGResult, Source

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLDEN_SET = PROJECT_ROOT / "evaluation" / "golden_set.json"


class FakeEngine:
    def __init__(self, result_factory):
        self._result_factory = result_factory
        self.settings = Settings(_env_file=None, top_k=5)
        self.calls: list[tuple[str, int | None]] = []

    def ask(self, question: str, top_k: int | None = None) -> RAGResult:
        self.calls.append((question, top_k))
        return self._result_factory(question)


def _result(
    retrieved_factory,
    question: str,
    *,
    answer: str,
    source_ids: list[str],
    insufficient: bool = False,
):
    retrieved = [
        retrieved_factory(chunk_id=chunk_id, rank=index + 1, score=0.9 - index * 0.1)
        for index, chunk_id in enumerate(source_ids)
    ]
    sources = []
    if not insufficient:
        for item in retrieved:
            sources.append(
                {
                    "id": item.chunk.id,
                    "title": item.chunk.title,
                    "source": item.chunk.source,
                    "text": item.chunk.text,
                    "score": item.score,
                }
            )
    return RAGResult(
        question=question,
        answer=answer,
        sources=[Source.model_validate(source) for source in sources],
        retrieved=retrieved,
        insufficient=insufficient,
        validation_errors=[],
        top_k=5,
    )


def test_golden_set_has_expected_structure() -> None:
    cases = load_cases(GOLDEN_SET)
    assert len(cases) == 11
    assert sum(1 for case in cases if not case.expect_insufficient) == 8
    assert [case.expected_chunk_ids for case in cases if case.id == "q03"] == [["005", "006"]]


def test_evaluation_metrics_and_markdown(retrieved_factory) -> None:
    cases = load_cases(GOLDEN_SET)

    def factory(question: str) -> RAGResult:
        case = next(case for case in cases if case.question == question)
        if case.expect_insufficient:
            return _result(
                retrieved_factory,
                question,
                answer="fallback",
                source_ids=["001"],
                insufficient=True,
            )
        return _result(
            retrieved_factory,
            question,
            answer="resposta",
            source_ids=case.expected_chunk_ids,
            insufficient=False,
        )

    engine = FakeEngine(factory)
    results = run_evaluation(engine, cases, top_k=5)
    summary = summarize(results)
    assert summary.retrieval_hits == 8
    assert summary.answerable_cases == 8
    assert summary.refusals_correct == 3
    assert summary.no_answer_cases == 3
    assert summary.citation_valid_rate == 1.0
    assert summary.errors == 0
    run = evaluate(engine, GOLDEN_SET, top_k=5)
    markdown = render_markdown(run)
    assert "Evidências de teste e avaliação" in markdown
    assert "q01" in markdown
    assert "q07" in markdown
    assert "R$ 120,00" in markdown
    assert "Trechos recuperados" in markdown


def test_evaluation_reports_missing_retrieved_chunk(retrieved_factory) -> None:
    cases = load_cases(GOLDEN_SET)

    def factory(question: str) -> RAGResult:
        case = next(case for case in cases if case.question == question)
        if case.expect_insufficient:
            return _result(
                retrieved_factory,
                question,
                answer="fallback",
                source_ids=["001"],
                insufficient=True,
            )
        return _result(
            retrieved_factory,
            question,
            answer="resposta",
            source_ids=["001"],
            insufficient=False,
        )

    summary = summarize(run_evaluation(FakeEngine(factory), cases, top_k=5))
    assert summary.retrieval_hits < summary.answerable_cases
    assert summary.mean_recall < 1.0


def test_evaluate_and_write_creates_files(tmp_path: Path, retrieved_factory) -> None:
    cases = load_cases(GOLDEN_SET)

    def factory(question: str) -> RAGResult:
        case = next(case for case in cases if case.question == question)
        if case.expect_insufficient:
            return _result(
                retrieved_factory,
                question,
                answer="fallback",
                source_ids=["001"],
                insufficient=True,
            )
        return _result(
            retrieved_factory,
            question,
            answer="resposta",
            source_ids=case.expected_chunk_ids,
        )

    report_path = tmp_path / "report.md"
    results_path = tmp_path / "results.json"
    run = evaluate_and_write(
        FakeEngine(factory),
        GOLDEN_SET,
        report_path,
        results_path,
        top_k=5,
    )
    assert report_path.exists()
    assert results_path.exists()
    data = json.loads(results_path.read_text(encoding="utf-8"))
    assert data["summary"]["retrieval_hits"] == 8
    assert len(data["results"]) == 11
    assert run.summary.refusals_correct == 3
