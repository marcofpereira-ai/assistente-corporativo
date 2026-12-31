from __future__ import annotations

from pathlib import Path

import pytest

from assistente_corporativo.schemas import Chunk, RetrievedChunk


def make_chunk(
    chunk_id: str = "006",
    title: str = "Alimentacao",
    text: str = "As despesas com alimentação terão limite de R$ 120,00 por dia.",
) -> Chunk:
    return Chunk(
        id=chunk_id,
        title=title,
        source=f"{chunk_id}_alimentacao.txt",
        text=text + "\n",
        search_text=text,
        raw_sha256="0" * 64,
        byte_count=len(text.encode("utf-8")) + 1,
        char_count=len(text),
    )


def make_retrieved(
    chunk_id: str = "006",
    *,
    score: float = 0.9,
    rank: int = 1,
    title: str = "Alimentacao",
    text: str = "As despesas com alimentação terão limite de R$ 120,00 por dia.",
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk=make_chunk(chunk_id, title, text),
        score=score,
        rank=rank,
    )


@pytest.fixture
def retrieved_factory():
    return make_retrieved


@pytest.fixture
def write_chunk():
    def _write(root: Path, filename: str, content: str | bytes) -> Path:
        root.mkdir(parents=True, exist_ok=True)
        target = root / filename
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8", newline="")
        return target

    return _write
