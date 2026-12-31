"""Contratos de dados compartilhados entre ingestão, grafo e avaliação."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Chunk(BaseModel):
    """Um trecho original da política, com metadados extraídos e versão de busca."""

    id: str
    title: str
    source: str
    text: str = Field(description="Conteúdo original, exatamente como decodificado do arquivo.")
    search_text: str = Field(
        description="Versão normalizada apenas para embedding; não substitui o original."
    )
    raw_sha256: str
    byte_count: int
    char_count: int
    had_bom: bool = False

    @property
    def display_text(self) -> str:
        return self.text.strip()


class RetrievedChunk(BaseModel):
    chunk: Chunk
    score: float
    rank: int

    @property
    def id(self) -> str:
        return self.chunk.id

    @property
    def title(self) -> str:
        return self.chunk.title


class Source(BaseModel):
    """Fonte efetivamente usada na resposta, após validação."""

    id: str
    title: str
    source: str
    text: str
    score: float


class DraftAnswer(BaseModel):
    """Saída estruturada solicitada ao LLM."""

    answer: str = Field(
        description=(
            "Resposta em português do Brasil, clara e objetiva, baseada exclusivamente "
            "nos trechos fornecidos."
        )
    )
    used_chunk_ids: list[str] = Field(
        default_factory=list,
        description="IDs dos trechos efetivamente usados para construir a resposta.",
    )
    insufficient: bool = Field(
        default=False,
        description="Verdadeiro quando os trechos não contêm informação suficiente.",
    )


class RAGResult(BaseModel):
    """Resultado final do grafo para uma pergunta."""

    question: str
    answer: str
    sources: list[Source] = Field(default_factory=list)
    retrieved: list[RetrievedChunk] = Field(default_factory=list)
    insufficient: bool = False
    validation_errors: list[str] = Field(default_factory=list)
    top_k: int


class QualityIssue(BaseModel):
    level: Literal["warning", "info"]
    code: str
    message: str
    sources: list[str] = Field(default_factory=list)


class OverlapPair(BaseModel):
    source_a: str
    source_b: str
    jaccard: float


class QualityReport(BaseModel):
    chunk_count: int
    total_bytes: int
    total_chars: int
    total_words: int
    total_sentences: int
    min_chars: int
    max_chars: int
    exact_duplicates: int = 0
    overlaps: list[OverlapPair] = Field(default_factory=list)
    issues: list[QualityIssue] = Field(default_factory=list)


class ChunkDataset(BaseModel):
    chunks: list[Chunk]
    quality: QualityReport
    fingerprint: str
