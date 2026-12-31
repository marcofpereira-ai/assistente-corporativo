from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import pytest

from assistente_corporativo.config import Settings
from assistente_corporativo.engine import RagEngine
from assistente_corporativo.indexing import build_index

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _ollama_models() -> set[str]:
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2) as response:
            payload = json.load(response)
    except OSError:
        return set()
    models: set[str] = set()
    for item in payload.get("models", []):
        name = item.get("name", "")
        models.add(name)
        models.add(name.split(":", 1)[0])
    return models


MODELS = _ollama_models()
pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    "bge-m3" not in MODELS or "qwen2.5:7b" not in MODELS,
    reason="Requer Ollama local com bge-m3 e qwen2.5:7b.",
)
def test_real_ollama_rag_answers_direct_question_with_source(tmp_path: Path) -> None:
    settings = Settings(
        _env_file=None,
        chunks_dir=PROJECT_ROOT / "chunks",
        index_dir=tmp_path / "index",
        embedding_provider="ollama",
        embedding_model="bge-m3",
        llm_provider="ollama",
        llm_model="qwen2.5:7b",
        top_k=5,
    )
    build_index(settings)
    engine = RagEngine.from_settings(settings)
    result = engine.ask(
        "Qual é o limite diário de reembolso para despesas com alimentação?",
    )
    assert result.insufficient is False
    assert "120" in result.answer
    assert [source.id for source in result.sources] == ["006"]
    assert result.retrieved[0].chunk.id == "006"


@pytest.mark.skipif(
    "bge-m3" not in MODELS or "qwen2.5:7b" not in MODELS,
    reason="Requer Ollama local com bge-m3 e qwen2.5:7b.",
)
def test_real_ollama_rag_refuses_question_outside_corpus(tmp_path: Path) -> None:
    settings = Settings(
        _env_file=None,
        chunks_dir=PROJECT_ROOT / "chunks",
        index_dir=tmp_path / "index",
        embedding_provider="ollama",
        embedding_model="bge-m3",
        llm_provider="ollama",
        llm_model="qwen2.5:7b",
        top_k=5,
    )
    build_index(settings)
    engine = RagEngine.from_settings(settings)
    result = engine.ask(
        "A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?",
    )
    assert result.insufficient is True
    assert "Não encontrei informações suficientes" in result.answer
    assert result.sources == []
