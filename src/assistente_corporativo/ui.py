"""Interface web Streamlit do assistente e painel de avaliação."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

from .config import Settings
from .documents import load_dataset
from .engine import RagEngine
from .evaluation import load_eval_run, load_qualitative_review
from .exceptions import (
    AssistenteError,
    DataQualityError,
    IndexMismatchError,
    IndexNotReadyError,
)
from .indexing import build_index, index_exists
from .schemas import ChunkDataset

RESULTS_PATH = Path("evaluation/results/latest.json")
REPORT_PATH = Path("docs/testes-e-avaliacao.md")
REVIEW_PATH = Path("evaluation/qualitative_review.json")

EXAMPLE_QUESTIONS = [
    (
        "Limite de alimentação",
        "Qual é o limite diário de reembolso para despesas com alimentação?",
    ),
    (
        "Hospedagem + alimentação",
        "Quais são os limites financeiros para hospedagem e alimentação "
        "durante uma viagem corporativa?",
    ),
    (
        "Adiantamento",
        "Vou realizar uma viagem com despesas estimadas em R$ 4.000,00. "
        "Qual é o valor máximo que posso solicitar como adiantamento?",
    ),
    (
        "Fora da base",
        "A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?",
    ),
]


def _inject_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink: #0f172a;
            --muted: #64748b;
            --line: #e2e8f0;
            --teal: #0f766e;
        }
        .block-container {
            max-width: 1120px;
            padding-top: 2.2rem;
            padding-bottom: 4rem;
        }
        .hero {
            background: linear-gradient(135deg, #0f172a 0%, #134e4a 100%);
            border-radius: 22px;
            color: #f8fafc;
            margin-bottom: 1.5rem;
            padding: 2rem 2.2rem;
        }
        .hero .eyebrow {
            color: #99f6e4;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }
        .hero h1 {
            color: #ffffff;
            font-size: 2.05rem;
            letter-spacing: -0.03em;
            line-height: 1.1;
            margin: 0.45rem 0 0.55rem;
        }
        .hero p {
            color: #cbd5e1;
            font-size: 1rem;
            line-height: 1.55;
            margin: 0;
            max-width: 780px;
        }
        [data-testid="stChatMessage"] {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 16px;
            padding: 0.35rem 0.65rem;
        }
        [data-testid="stSidebar"] {
            background: #f1f5f9;
        }
        .stButton button {
            border-radius: 10px;
            text-align: left;
        }
        div[data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 14px;
            padding: 0.75rem 0.9rem;
        }
        .small-note {
            color: var(--muted);
            font-size: 0.82rem;
            line-height: 1.45;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_header() -> None:
    st.markdown(
        """
        <div class="hero">
          <div class="eyebrow">RAG · Política de viagens corporativas</div>
          <h1>Assistente Corporativo</h1>
          <p>
            Respostas fundamentadas nos 15 trechos da política, com fontes à vista
            e recusa explícita quando a documentação não contém a informação.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _provider_label(provider: str) -> str:
    return "Ollama local" if provider == "ollama" else "API em nuvem"


def _render_sidebar_settings(settings: Settings) -> None:
    with st.sidebar:
        st.markdown("### Modelos ativos")
        st.markdown(
            f"**Embeddings**  \n`{settings.embedding_provider}` · `{settings.embedding_model}`"
        )
        st.caption(_provider_label(settings.embedding_provider))
        st.markdown(f"**Geração**  \n`{settings.llm_provider}` · `{settings.llm_model}`")
        st.caption(_provider_label(settings.llm_provider))
        st.caption(
            "Configurável por variáveis de ambiente/.env. "
            "Ollama é o padrão local; `openai` usa um endpoint compatível."
        )
        st.divider()


def _render_audit(engine: RagEngine) -> None:
    quality = engine.dataset.quality
    with st.expander("Auditoria da base documental", expanded=False):
        st.write(
            f"{quality.chunk_count} chunks válidos · {quality.total_words} palavras · "
            f"{quality.total_sentences} sentenças · 0 duplicatas exatas."
        )
        st.caption(
            "Texto original preservado; versão normalizada usada apenas para busca. "
            "O relatório completo está em `docs/diagnostico-base.md`."
        )
        for issue in quality.issues:
            st.caption(f"**{issue.level.upper()}** · {issue.message}")


def _render_sources(sources: list[dict[str, Any]]) -> None:
    if not sources:
        return
    st.markdown("**Fontes usadas**")
    for source in sources:
        label = f"[{source['id']}] {source['title']} — score {source['score']:.3f}"
        with st.expander(label):
            st.caption(source["source"])
            st.write(source["text"].strip())


def _render_retrieved(retrieved: list[dict[str, Any]]) -> None:
    if not retrieved:
        return
    with st.expander(f"Chunks recuperados ({len(retrieved)})", expanded=False):
        for item in retrieved:
            chunk = item["chunk"]
            st.markdown(
                f"**{item['rank']}. [{chunk['id']}] {chunk['title']}** — score {item['score']:.3f}"
            )
            preview = chunk["search_text"]
            if len(preview) > 280:
                preview = preview[:280].rstrip() + "…"
            st.caption(preview)


def _render_assistant_payload(
    payload: dict[str, Any],
    *,
    show_retrieval: bool,
) -> None:
    if payload.get("insufficient"):
        st.warning(payload.get("answer", ""))
    else:
        st.markdown(payload.get("answer", ""))
    _render_sources(payload.get("sources", []))
    if show_retrieval:
        _render_retrieved(payload.get("retrieved", []))
        errors = payload.get("validation_errors", [])
        if errors:
            with st.expander("Observações de validação"):
                for error in errors:
                    st.write(f"- {error}")


def _index_with_feedback(settings: Settings) -> bool:
    with st.status("Indexando a base documental...", expanded=True) as status:
        try:
            dataset, store = build_index(settings)
        except Exception as exc:
            status.update(label="Falha ao indexar", state="error")
            st.error(f"Não foi possível criar o índice: {exc}")
            return False
        status.update(
            label=f"Índice criado com {store.manifest.chunk_count} chunks.",
            state="complete",
        )
    return True


def _show_index_action(settings: Settings, dataset: ChunkDataset | None) -> None:
    if dataset is not None:
        st.caption(
            f"Base validada: {dataset.quality.chunk_count} chunks · "
            f"{dataset.quality.total_words} palavras."
        )
    if st.button("Criar índice agora", type="primary", key="build_index_button"):
        if _index_with_feedback(settings):
            st.rerun()


def _prepare_engine(settings: Settings) -> RagEngine | None:
    try:
        dataset = load_dataset(settings.chunks_dir)
    except DataQualityError as exc:
        st.error(f"A base documental não passou na validação: {exc}")
        return None

    if not index_exists(settings):
        st.info(
            "A base está validada, mas ainda não foi indexada. "
            "Crie o índice para começar a perguntar."
        )
        _show_index_action(settings, dataset)
        return None

    try:
        return RagEngine.from_settings(settings)
    except (IndexMismatchError, IndexNotReadyError) as exc:
        st.error(str(exc))
        _show_index_action(settings, dataset)
        return None
    except (AssistenteError, ValueError) as exc:
        st.error(str(exc))
        return None


def _render_assistant_page(settings: Settings) -> None:
    with st.sidebar:
        st.markdown("### Consulta")
        top_k = st.slider(
            "Chunks recuperados (Top-K)",
            min_value=1,
            max_value=15,
            value=min(settings.top_k, 15),
            help="Quantidade de trechos usados como contexto e exibidos na evidência.",
        )
        show_retrieval = st.checkbox(
            "Mostrar chunks recuperados e pontuações",
            value=False,
        )
        st.divider()
        st.markdown("### Exemplos")
        for index, (label, question) in enumerate(EXAMPLE_QUESTIONS):
            if st.button(label, key=f"example_{index}", width="stretch"):
                st.session_state["pending_question"] = question
                st.rerun()
        if st.button("Limpar conversa", key="clear_chat", width="stretch"):
            st.session_state["messages"] = []
            st.session_state.pop("pending_question", None)
            st.rerun()
        st.divider()
        st.markdown("### Como funciona")
        st.caption(
            "A pergunta é vetorizada e comparada aos 15 chunks. Os trechos mais "
            "próximos viram contexto para o LLM; a resposta só é aceita se citar "
            "fontes recuperadas. Sem evidência, o assistente recusa."
        )
        st.caption(
            "O histórico é apenas desta sessão. Cada pergunta é independente e "
            "não usa memória de conversas anteriores."
        )

    engine = _prepare_engine(settings)
    if engine is None:
        st.session_state.pop("pending_question", None)
        return

    st.caption(
        f"Índice ativo: {engine.store.manifest.chunk_count} chunks · "
        f"Top-K configurado: {settings.top_k} · "
        f"conteúdo fictício para fins educacionais."
    )
    _render_audit(engine)

    messages: list[dict[str, Any]] = st.session_state.setdefault("messages", [])
    for message in messages:
        role = message["role"]
        if role == "user":
            with st.chat_message("user"):
                st.markdown(message["content"])
        else:
            with st.chat_message("assistant", avatar="🤖"):
                if message.get("error"):
                    st.error(message["content"])
                else:
                    _render_assistant_payload(
                        message["result"],
                        show_retrieval=show_retrieval,
                    )

    if not messages:
        st.info(
            "Comece com uma pergunta ou use um dos exemplos no menu lateral. "
            "As respostas mostram as fontes usadas; quando a política não tem a "
            "informação, o assistente recusa em vez de inventar."
        )

    prompt = st.chat_input(
        "Pergunte sobre viagens corporativas, reembolsos, prazos ou adiantamentos..."
    )
    pending_question = st.session_state.pop("pending_question", None)
    if pending_question:
        prompt = pending_question
    if not prompt or not prompt.strip():
        return

    prompt = prompt.strip()
    messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🤖"):
        try:
            with st.spinner("Consultando a base e gerando resposta..."):
                result = engine.ask(prompt, top_k=top_k)
        except Exception as exc:
            message = f"Não foi possível responder agora: {exc}"
            st.error(message)
            messages.append({"role": "assistant", "content": message, "error": True})
            st.rerun()
            return

        payload = result.model_dump(mode="json")
        _render_assistant_payload(payload, show_retrieval=show_retrieval)
        messages.append(
            {
                "role": "assistant",
                "content": result.answer,
                "result": payload,
            }
        )
        st.rerun()


def _render_evaluation_page(settings: Settings) -> None:
    st.markdown("## Avaliação do assistente")
    st.caption(
        "Evidências da última execução de `uv run assistente evaluate`. "
        "As métricas automáticas cobrem recuperação, recusa e citações; a "
        "qualidade semântica depende da revisão qualitativa."
    )

    if not RESULTS_PATH.exists():
        st.info(
            "Nenhuma avaliação foi executada ainda. Rode o comando abaixo e recarregue esta página."
        )
        st.code("uv run assistente evaluate", language="bash")
        return

    try:
        run = load_eval_run(RESULTS_PATH)
    except Exception as exc:
        st.error(f"Não foi possível ler o resultado da avaliação: {exc}")
        return

    summary = run.summary
    st.caption(
        f"Executada em {run.generated_at} · LLM `{run.settings['llm_provider']}/"
        f"{run.settings['llm_model']}` · embeddings "
        f"`{run.settings['embedding_provider']}/{run.settings['embedding_model']}` · "
        f"Top-K {run.settings['top_k']}."
    )
    metric_columns = st.columns(5)
    metric_columns[0].metric(
        "Hit@K",
        f"{summary.retrieval_hits}/{summary.answerable_cases}",
        help="Perguntas respondíveis em que todos os chunks esperados foram recuperados.",
    )
    metric_columns[1].metric(
        "Recall médio",
        f"{summary.mean_recall * 100:.1f}%",
        help="Proporção média dos chunks esperados presente no Top-K.",
    )
    metric_columns[2].metric(
        "Recusa correta",
        f"{summary.refusals_correct}/{summary.no_answer_cases}",
        help="Perguntas fora da base que receberam o fallback em vez de uma resposta inventada.",
    )
    metric_columns[3].metric(
        "Citações válidas",
        f"{summary.citations_valid}/{summary.total_cases}",
        help="Respostas com fontes compatíveis com os chunks recuperados, ou fallback sem fontes.",
    )
    metric_columns[4].metric(
        "Latência média",
        f"{summary.mean_latency_ms:.0f} ms",
    )

    rows = []
    for result in run.results:
        rows.append(
            {
                "Caso": result.case_id,
                "Categoria": result.category,
                "Pergunta": result.question,
                "Hit@K": "sim" if result.retrieval_hit else "—",
                "Recusa correta": "sim" if result.refusal_correct else "não",
                "Citação válida": "sim" if result.citation_valid else "não",
                "Latência (ms)": round(result.latency_ms),
            }
        )
    st.dataframe(rows, hide_index=True, width="stretch")

    st.markdown("### Detalhes por caso")
    case_ids = [result.case_id for result in run.results]
    selected_id = st.selectbox("Selecione um caso", case_ids)
    selected = next(result for result in run.results if result.case_id == selected_id)
    st.markdown(f"**Pergunta:** {selected.question}")
    if selected.answer:
        if selected.insufficient:
            st.warning(selected.answer)
        else:
            st.markdown(selected.answer)
    else:
        st.info("Sem resposta gerada para este caso.")
    if selected.error:
        st.error(selected.error)
    if selected.sources:
        st.markdown(
            "**Fontes usadas:** "
            + ", ".join(f"[{source.id}] {source.title}" for source in selected.sources)
        )
    with st.expander("Resposta de referência do desafio"):
        st.write(selected.reference_answer)
    with st.expander("Chunks recuperados"):
        for item in selected.retrieved:
            chunk = item.chunk
            st.markdown(f"**{item.rank}. [{chunk.id}] {chunk.title}** — score {item.score:.3f}")
            st.caption(chunk.display_text)

    qualitative_review = load_qualitative_review(REVIEW_PATH)
    if qualitative_review:
        st.markdown("### Revisão qualitativa")
        st.caption(qualitative_review.get("notes", ""))
        review_rows = []
        for case_id, review in qualitative_review.get("cases", {}).items():
            review_rows.append(
                {
                    "Caso": case_id,
                    "Situação": review.get("status", "pendente"),
                    "Observação": review.get("comment", ""),
                }
            )
        st.dataframe(review_rows, hide_index=True, width="stretch")

    if REPORT_PATH.exists():
        st.download_button(
            "Baixar relatório completo em Markdown",
            data=REPORT_PATH.read_text(encoding="utf-8"),
            file_name=REPORT_PATH.name,
            mime="text/markdown",
        )


def run_app() -> None:
    st.set_page_config(
        page_title="Assistente Corporativo",
        page_icon="✈️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _inject_css()
    _render_header()

    settings = Settings()
    with st.sidebar:
        st.markdown("## Assistente")
        page = st.radio(
            "Navegação",
            ["Assistente", "Avaliação"],
            label_visibility="collapsed",
        )
        st.divider()
    _render_sidebar_settings(settings)

    if page == "Assistente":
        _render_assistant_page(settings)
    else:
        _render_evaluation_page(settings)

    st.divider()
    st.caption(
        "Base fictícia de 15 chunks · RAG com LangGraph · "
        "respostas que não encontram evidência nos documentos são recusadas."
    )
