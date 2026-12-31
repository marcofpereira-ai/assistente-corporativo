from __future__ import annotations

from pathlib import Path

import pytest

from assistente_corporativo.config import Settings
from assistente_corporativo.documents import load_dataset
from assistente_corporativo.exceptions import IndexMismatchError, IndexNotReadyError
from assistente_corporativo.vector_store import FaissVectorStore


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        chunks_dir=tmp_path / "chunks",
        index_dir=tmp_path / "index",
        embedding_provider="ollama",
        embedding_model="modelo-de-teste",
        llm_provider="ollama",
        llm_model="modelo-de-teste",
    )


def _dataset(tmp_path: Path, write_chunk):
    write_chunk(tmp_path / "chunks", "001_alpha.txt", "primeiro conteúdo")
    write_chunk(tmp_path / "chunks", "002_beta.txt", "segundo conteúdo")
    write_chunk(tmp_path / "chunks", "003_gamma.txt", "terceiro conteúdo")
    return load_dataset(tmp_path / "chunks")


def test_build_search_and_scores(tmp_path: Path, write_chunk) -> None:
    dataset = _dataset(tmp_path, write_chunk)
    settings = _settings(tmp_path)
    store = FaissVectorStore.build(
        dataset,
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        settings,
    )
    results = store.search([0.9, 0.1, 0.0], top_k=2)
    assert [item.chunk.id for item in results] == ["001", "002"]
    assert results[0].score > results[1].score
    assert abs(results[0].score - 0.9938) < 0.01
    assert results[0].rank == 1


def test_save_and_load_round_trip(tmp_path: Path, write_chunk) -> None:
    dataset = _dataset(tmp_path, write_chunk)
    settings = _settings(tmp_path)
    store = FaissVectorStore.build(
        dataset,
        [[1.0, 0.0], [0.0, 1.0], [0.7, 0.3]],
        settings,
    )
    store.save(settings.index_dir)
    loaded = FaissVectorStore.load(
        settings.index_dir,
        settings,
        expected_fingerprint=dataset.fingerprint,
    )
    results = loaded.search([0.0, 1.0], top_k=1)
    assert results[0].chunk.id == "002"
    assert loaded.manifest.chunk_count == 3
    assert loaded.manifest.embedding_model == "modelo-de-teste"
    assert loaded.manifest.chunks[0].text == dataset.chunks[0].text


def test_top_k_is_clamped_to_available_chunks(tmp_path: Path, write_chunk) -> None:
    dataset = _dataset(tmp_path, write_chunk)
    settings = _settings(tmp_path)
    store = FaissVectorStore.build(
        dataset,
        [[1.0, 0.0], [0.0, 1.0], [0.7, 0.3]],
        settings,
    )
    assert len(store.search([1.0, 0.0], top_k=99)) == 3


def test_index_mismatch_on_changed_model(tmp_path: Path, write_chunk) -> None:
    dataset = _dataset(tmp_path, write_chunk)
    settings = _settings(tmp_path)
    store = FaissVectorStore.build(dataset, [[1, 0], [0, 1], [1, 1]], settings)
    store.save(settings.index_dir)
    changed = settings.model_copy(update={"embedding_model": "outro-modelo"})
    with pytest.raises(IndexMismatchError, match="Reindexe"):
        FaissVectorStore.load(settings.index_dir, changed)


def test_index_mismatch_on_changed_chunks(tmp_path: Path, write_chunk) -> None:
    dataset = _dataset(tmp_path, write_chunk)
    settings = _settings(tmp_path)
    store = FaissVectorStore.build(dataset, [[1, 0], [0, 1], [1, 1]], settings)
    store.save(settings.index_dir)
    with pytest.raises(IndexMismatchError, match="chunks atuais"):
        FaissVectorStore.load(settings.index_dir, settings, expected_fingerprint="outro")


def test_index_mismatch_on_changed_embedding_endpoint(tmp_path: Path, write_chunk) -> None:
    dataset = _dataset(tmp_path, write_chunk)
    settings = _settings(tmp_path)
    store = FaissVectorStore.build(dataset, [[1, 0], [0, 1], [1, 1]], settings)
    store.save(settings.index_dir)
    changed = settings.model_copy(update={"embedding_base_url": "http://outro-endpoint:11434"})
    with pytest.raises(IndexMismatchError, match="endpoint"):
        FaissVectorStore.load(settings.index_dir, changed)


def test_missing_index_is_reported(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with pytest.raises(IndexNotReadyError, match="assistente index"):
        FaissVectorStore.load(tmp_path / "nao-existe", settings)


def test_invalid_query_dimension_is_reported(tmp_path: Path, write_chunk) -> None:
    dataset = _dataset(tmp_path, write_chunk)
    settings = _settings(tmp_path)
    store = FaissVectorStore.build(dataset, [[1, 0], [0, 1], [1, 1]], settings)
    with pytest.raises(IndexMismatchError, match="dimensão"):
        store.search([1.0, 0.0, 0.0], top_k=1)
