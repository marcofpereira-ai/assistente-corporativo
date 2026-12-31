"""Índice FAISS persistido com manifesto auditável dos chunks."""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import faiss
import numpy as np
from pydantic import BaseModel

from .config import Settings
from .exceptions import IndexMismatchError, IndexNotReadyError
from .schemas import Chunk, ChunkDataset, QualityReport, RetrievedChunk

INDEX_FILENAME = "index.faiss"
MANIFEST_FILENAME = "metadata.json"


class IndexManifest(BaseModel):
    schema_version: Literal["1"] = "1"
    embedding_provider: str
    embedding_model: str
    embedding_base_url: str
    dimension: int
    chunk_count: int
    chunks_sha256: str
    index_type: str = "IndexFlatIP"
    normalized: bool = True
    created_at: str
    chunks: list[Chunk]
    quality: QualityReport


class FaissVectorStore:
    """Busca semântica local por produto interno de vetores normalizados."""

    def __init__(self, index: faiss.Index, manifest: IndexManifest) -> None:
        self._index = index
        self.manifest = manifest

    @classmethod
    def build(
        cls,
        dataset: ChunkDataset,
        vectors: Sequence[Sequence[float]],
        settings: Settings,
    ) -> FaissVectorStore:
        matrix = np.asarray(vectors, dtype=np.float32)
        if matrix.ndim != 2:
            raise ValueError("Os embeddings devem formar uma matriz bidimensional.")
        if matrix.shape[0] != len(dataset.chunks):
            raise ValueError("A quantidade de embeddings não corresponde à quantidade de chunks.")
        if matrix.shape[1] == 0:
            raise ValueError("Os embeddings têm dimensão zero.")
        norms = np.linalg.norm(matrix, axis=1)
        if np.any(norms == 0) or not np.all(np.isfinite(matrix)):
            raise ValueError("Há embedding vazio, zero ou com valor não finito.")

        normalized_vectors = np.ascontiguousarray(matrix.copy(), dtype=np.float32)
        faiss.normalize_L2(normalized_vectors)

        index = faiss.IndexFlatIP(normalized_vectors.shape[1])
        index.add(normalized_vectors)
        manifest = IndexManifest(
            embedding_provider=settings.embedding_provider,
            embedding_model=settings.embedding_model,
            embedding_base_url=settings.effective_embedding_base_url,
            dimension=int(normalized_vectors.shape[1]),
            chunk_count=len(dataset.chunks),
            chunks_sha256=dataset.fingerprint,
            created_at=datetime.now(UTC).isoformat(),
            chunks=dataset.chunks,
            quality=dataset.quality,
        )
        return cls(index=index, manifest=manifest)

    def search(self, query_vector: Sequence[float], top_k: int) -> list[RetrievedChunk]:
        if top_k < 1:
            raise ValueError("top_k deve ser maior ou igual a 1.")
        query = np.asarray(query_vector, dtype=np.float32)
        if query.ndim != 1 or query.shape[0] == 0:
            raise ValueError("O vetor da pergunta deve ser unidimensional e não vazio.")
        if query.shape[0] != self.manifest.dimension:
            raise IndexMismatchError(
                "A dimensão do embedding da pergunta não corresponde ao índice "
                f"({query.shape[0]} != {self.manifest.dimension}). Reindexe a base."
            )
        if not np.all(np.isfinite(query)) or not np.any(query):
            raise ValueError("O vetor da pergunta contém valor não finito ou é zero.")

        query_matrix = query.reshape(1, -1).copy()
        faiss.normalize_L2(query_matrix)
        effective_k = min(top_k, len(self.manifest.chunks))
        scores, positions = self._index.search(query_matrix, effective_k)

        results: list[RetrievedChunk] = []
        for rank, (score, position) in enumerate(
            zip(scores[0].tolist(), positions[0].tolist(), strict=True),
            start=1,
        ):
            if position < 0:
                continue
            results.append(
                RetrievedChunk(
                    chunk=self.manifest.chunks[position],
                    score=float(score),
                    rank=rank,
                )
            )
        return results

    def save(self, index_dir: Path | str) -> None:
        directory = Path(index_dir)
        directory.mkdir(parents=True, exist_ok=True)
        index_tmp = directory / f"{INDEX_FILENAME}.tmp"
        manifest_tmp = directory / f"{MANIFEST_FILENAME}.tmp"
        faiss.write_index(self._index, str(index_tmp))
        manifest_tmp.write_text(
            json.dumps(self.manifest.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        index_tmp.replace(directory / INDEX_FILENAME)
        manifest_tmp.replace(directory / MANIFEST_FILENAME)

    @classmethod
    def load(
        cls,
        index_dir: Path | str,
        settings: Settings,
        *,
        expected_fingerprint: str | None = None,
    ) -> FaissVectorStore:
        directory = Path(index_dir)
        index_path = directory / INDEX_FILENAME
        manifest_path = directory / MANIFEST_FILENAME
        if not index_path.exists() or not manifest_path.exists():
            raise IndexNotReadyError(
                f"Índice não encontrado em {directory}. "
                "Execute `uv run assistente index` antes de perguntar."
            )

        try:
            manifest = IndexManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise IndexMismatchError(
                "Manifesto do índice inválido ou incompatível. Reindexe a base."
            ) from exc

        if manifest.embedding_provider != settings.embedding_provider:
            raise IndexMismatchError(
                f"O índice usa {manifest.embedding_provider}, mas a configuração atual "
                f"usa {settings.embedding_provider}. Reindexe a base."
            )
        if manifest.embedding_model != settings.embedding_model:
            raise IndexMismatchError(
                f"O índice usa o modelo de embedding {manifest.embedding_model}, "
                f"mas a configuração atual usa {settings.embedding_model}. Reindexe a base."
            )
        if manifest.embedding_base_url != settings.effective_embedding_base_url:
            raise IndexMismatchError(
                "O índice foi criado com outro endpoint de embeddings "
                f"({manifest.embedding_base_url}). A configuração atual usa "
                f"{settings.effective_embedding_base_url}. Reindexe a base."
            )
        if expected_fingerprint is not None and manifest.chunks_sha256 != expected_fingerprint:
            raise IndexMismatchError(
                "Os chunks atuais são diferentes dos chunks usados no índice. "
                "Reindexe a base para evitar respostas desatualizadas."
            )

        index = faiss.read_index(str(index_path))
        if index.d != manifest.dimension or index.ntotal != manifest.chunk_count:
            raise IndexMismatchError(
                "O arquivo FAISS não corresponde ao manifesto do índice. Reindexe a base."
            )
        return cls(index=index, manifest=manifest)
