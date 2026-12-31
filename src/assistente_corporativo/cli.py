"""Interface de linha de comando do assistente."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Settings
from .documents import load_dataset
from .engine import RagEngine
from .evaluation import EvalResult, evaluate_and_write
from .exceptions import AssistenteError
from .indexing import build_index

DEFAULT_CASES = Path("evaluation/golden_set.json")
DEFAULT_REPORT = Path("docs/testes-e-avaliacao.md")
DEFAULT_RESULTS = Path("evaluation/results/latest.json")
DEFAULT_REVIEW = Path("evaluation/qualitative_review.json")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="assistente",
        description="Assistente RAG para a política de viagens corporativas.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser(
        "validate",
        help="Audita a base documental sem gerar embeddings.",
    )

    subparsers.add_parser(
        "index",
        help="Valida a base, gera embeddings e persiste o índice FAISS.",
    )

    ask_parser = subparsers.add_parser(
        "ask",
        help="Faz uma pergunta ao assistente.",
    )
    ask_parser.add_argument("question", help="Pergunta em linguagem natural.")
    ask_parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Quantidade de chunks recuperados (sobrescreve TOP_K).",
    )
    ask_parser.add_argument(
        "--show-retrieval",
        action="store_true",
        help="Exibe os chunks recuperados e suas pontuações.",
    )
    ask_parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Imprime o resultado completo em JSON.",
    )

    eval_parser = subparsers.add_parser(
        "evaluate",
        help="Executa a base de avaliação e grava as evidências.",
    )
    eval_parser.add_argument(
        "--cases",
        type=Path,
        default=DEFAULT_CASES,
        help=f"Arquivo da base de avaliação (padrão: {DEFAULT_CASES}).",
    )
    eval_parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_REPORT,
        help=f"Relatório Markdown (padrão: {DEFAULT_REPORT}).",
    )
    eval_parser.add_argument(
        "--json-output",
        type=Path,
        default=DEFAULT_RESULTS,
        help=f"Saída JSON (padrão: {DEFAULT_RESULTS}).",
    )
    eval_parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Top-K usado em todos os casos (sobrescreve TOP_K).",
    )
    return parser


def _print_quality(settings: Settings) -> None:
    dataset = load_dataset(settings.chunks_dir)
    quality = dataset.quality
    print(f"Base documental validada: {settings.chunks_dir}")
    print(
        f"Chunks: {quality.chunk_count} | bytes: {quality.total_bytes} | "
        f"caracteres: {quality.total_chars} | palavras: {quality.total_words} | "
        f"sentenças: {quality.total_sentences}"
    )
    print(
        f"Faixa de tamanho: {quality.min_chars}-{quality.max_chars} caracteres | "
        f"fingerprint: {dataset.fingerprint[:16]}…"
    )
    print(f"Duplicatas exatas: {quality.exact_duplicates}")
    if quality.overlaps:
        top = quality.overlaps[0]
        print(
            f"Maior sobreposição lexical (não bloqueante): "
            f"{top.source_a} × {top.source_b} = {top.jaccard:.3f}"
        )
    if quality.issues:
        print("Alertas de qualidade:")
        for issue in quality.issues:
            print(f"  - [{issue.level.upper()}] {issue.code}: {issue.message}")
    print("Metadados explícitos: id, title, source, raw_sha256, contagens.")
    print("Texto original preservado; search_text normalizado apenas para busca.")


def _run_validate() -> int:
    _print_quality(Settings())
    return 0


def _run_index() -> int:
    settings = Settings()
    print("Validando a base e gerando embeddings...")
    dataset, store = build_index(settings)
    print(
        f"Índice criado com {store.manifest.chunk_count} chunks "
        f"({dataset.quality.total_words} palavras) em {settings.index_dir}."
    )
    print(
        f"Embeddings: {settings.embedding_provider}/{settings.embedding_model} | "
        f"dimensão: {store.manifest.dimension} | fingerprint: {dataset.fingerprint[:16]}…"
    )
    print('Próximo passo: uv run assistente ask "Qual é o limite diário de alimentação?"')
    return 0


def _print_sources(sources: list) -> None:
    if not sources:
        print("\nFontes: nenhuma")
        return
    print("\nFontes:")
    for source in sources:
        print(f"  [{source.id}] {source.title} ({source.source}) — score {source.score:.4f}")


def _run_ask(args: argparse.Namespace) -> int:
    settings = Settings()
    engine = RagEngine.from_settings(settings)
    result = engine.ask(args.question, top_k=args.top_k)

    if args.as_json:
        print(result.model_dump_json(indent=2))
        return 0

    if args.show_retrieval:
        print(f"Chunks recuperados (Top-K={result.top_k}):")
        for item in result.retrieved:
            print(f"  {item.rank}. [{item.chunk.id}] {item.chunk.title} — score {item.score:.4f}")
        print()

    if result.insufficient:
        print("Aviso: a documentação não contém informação suficiente para esta pergunta.")
        print()
    print(result.answer)
    _print_sources(result.sources)
    if result.validation_errors:
        print("\nObservações de validação:")
        for error in result.validation_errors:
            print(f"  - {error}")
    return 0


def _run_evaluate(args: argparse.Namespace) -> int:
    settings = Settings()
    engine = RagEngine.from_settings(settings)
    print("Executando avaliação com o provedor configurado...")

    def progress(done: int, total: int, result: EvalResult) -> None:
        print(
            f"  [{done}/{total}] {result.case_id} concluído ({result.latency_ms:.0f} ms).",
            flush=True,
        )

    run = evaluate_and_write(
        engine,
        cases_path=args.cases,
        report_path=args.output,
        results_path=args.json_output,
        top_k=args.top_k,
        qualitative_review_path=DEFAULT_REVIEW,
        progress=progress,
    )
    summary = run.summary
    print(
        f"Casos: {summary.total_cases} | Hit@K: "
        f"{summary.retrieval_hits}/{summary.answerable_cases} | "
        f"recusas corretas: {summary.refusals_correct}/{summary.no_answer_cases} | "
        f"citações válidas: {summary.citations_valid}/{summary.total_cases}"
    )
    print(f"Relatório: {args.output}")
    print(f"Resultados: {args.json_output}")
    return 0 if summary.errors == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            return _run_validate()
        if args.command == "index":
            return _run_index()
        if args.command == "ask":
            return _run_ask(args)
        if args.command == "evaluate":
            return _run_evaluate(args)
    except (AssistenteError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Operação interrompida.", file=sys.stderr)
        return 130
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
