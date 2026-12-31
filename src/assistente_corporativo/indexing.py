"""Construção do índice a partir da base tratada."""

from __future__ import annotations

from pathlib import Path

from .config import Settings
from .documents import load_dataset
from .embeddings import build_embedder
from .schemas import ChunkDataset
from .vector_store import FaissVectorStore


def build_index(settings: Settings) -> tuple[ChunkDataset, FaissVectorStore]:
    """Valida a base, gera embeddings e grava o índice em disco."""

    dataset = load_dataset(settings.chunks_dir)
    embedder = build_embedder(settings)
    vectors = embedder.embed_documents([chunk.search_text for chunk in dataset.chunks])
    store = FaissVectorStore.build(dataset=dataset, vectors=vectors, settings=settings)
    store.save(Path(settings.index_dir))
    return dataset, store


def index_exists(settings: Settings) -> bool:
    directory = Path(settings.index_dir)
    return (directory / "index.faiss").exists() and (directory / "metadata.json").exists()
