"""Leitura, validação e tratamento não destrutivo dos chunks.

O texto original nunca é reescrito. A versão `search_text` é derivada apenas para
embedding e comparação, garantindo que a resposta e as citações possam usar o
conteúdo exibido na fonte.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path

from .exceptions import DataQualityError
from .schemas import Chunk, ChunkDataset, OverlapPair, QualityIssue, QualityReport

FILENAME_RE = re.compile(r"^(?P<id>\d{3})_(?P<slug>.+)\.txt$")
WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
SENTENCE_RE = re.compile(r"[.!?](?:\s|$)")
SEARCH_WHITESPACE_RE = re.compile(r"\s+")

STOPWORDS = {
    "a",
    "o",
    "e",
    "ou",
    "de",
    "do",
    "da",
    "dos",
    "das",
    "em",
    "no",
    "na",
    "nos",
    "nas",
    "por",
    "para",
    "com",
    "sem",
    "que",
    "se",
    "um",
    "uma",
    "uns",
    "umas",
    "ao",
    "aos",
    "as",
    "os",
    "apos",
    "ate",
    "sobre",
    "como",
    "mais",
    "menos",
    "entre",
    "este",
    "esta",
    "estes",
    "estas",
    "esse",
    "essa",
    "esses",
    "essas",
    "seu",
    "sua",
    "seus",
    "suas",
    "nao",
    "sao",
    "ser",
    "sera",
    "serao",
    "tambem",
    "podera",
    "poderao",
    "devera",
    "deverao",
    "foi",
    "sido",
}


def normalize_for_search(text: str) -> str:
    """Normaliza apenas a forma do texto para busca e embedding."""

    normalized = unicodedata.normalize("NFC", text)
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Cf")
    return SEARCH_WHITESPACE_RE.sub(" ", normalized).strip()


def _display_title(slug: str) -> str:
    return slug.replace("_", " ").strip().capitalize()


def _normalized_duplicate_key(text: str) -> str:
    return text.casefold()


def _token_set(text: str) -> set[str]:
    return {
        token
        for token in WORD_RE.findall(text.casefold())
        if token not in STOPWORDS and len(token) > 2
    }


def _overlap_pairs(chunks: list[Chunk], limit: int = 5) -> list[OverlapPair]:
    pairs: list[OverlapPair] = []
    for index, first in enumerate(chunks):
        first_tokens = _token_set(first.search_text)
        for second in chunks[index + 1 :]:
            second_tokens = _token_set(second.search_text)
            union = first_tokens | second_tokens
            similarity = len(first_tokens & second_tokens) / len(union) if union else 0.0
            pairs.append(
                OverlapPair(
                    source_a=first.source,
                    source_b=second.source,
                    jaccard=round(similarity, 3),
                )
            )
    pairs.sort(key=lambda pair: (-pair.jaccard, pair.source_a, pair.source_b))
    return pairs[:limit]


def build_quality_report(chunks: list[Chunk]) -> QualityReport:
    """Calcula métricas e alertas não bloqueantes do corpus."""

    if not chunks:
        raise DataQualityError("A base não contém chunks para auditar.")

    contents = [chunk.search_text for chunk in chunks]
    word_counts = [len(WORD_RE.findall(content)) for content in contents]
    sentence_counts = [len(SENTENCE_RE.findall(content)) for content in contents]
    char_counts = [len(content) for content in contents]
    overlaps = _overlap_pairs(chunks)

    issues: list[QualityIssue] = [
        QualityIssue(
            level="warning",
            code="MISSING_GOVERNANCE_METADATA",
            message=(
                "Os arquivos não informam versão, data de vigência ou área responsável. "
                "Esses dados não serão inventados; a limitação será registrada."
            ),
        )
    ]
    if any(chunk.had_bom for chunk in chunks):
        issues.append(
            QualityIssue(
                level="info",
                code="BOM_REMOVED_FROM_SEARCH",
                message="BOM detectado e removido apenas da versão usada para busca.",
                sources=[chunk.source for chunk in chunks if chunk.had_bom],
            )
        )
    if overlaps and overlaps[0].jaccard >= 0.20:
        issues.append(
            QualityIssue(
                level="warning",
                code="THEMATIC_OVERLAP",
                message=(
                    f"Os chunks {overlaps[0].source_a} e {overlaps[0].source_b} "
                    f"têm sobreposição lexical de {overlaps[0].jaccard:.3f}. "
                    "A sobreposição será preservada porque pode conter regras complementares."
                ),
                sources=[overlaps[0].source_a, overlaps[0].source_b],
            )
        )

    return QualityReport(
        chunk_count=len(chunks),
        total_bytes=sum(chunk.byte_count for chunk in chunks),
        total_chars=sum(char_counts),
        total_words=sum(word_counts),
        total_sentences=sum(sentence_counts),
        min_chars=min(char_counts),
        max_chars=max(char_counts),
        exact_duplicates=0,
        overlaps=overlaps,
        issues=issues,
    )


def dataset_fingerprint(chunks: list[Chunk]) -> str:
    """Hash estável do conteúdo original que entra no índice."""

    digest = hashlib.sha256()
    for chunk in sorted(chunks, key=lambda item: item.id):
        digest.update(chunk.id.encode("utf-8"))
        digest.update(b"\0")
        digest.update(chunk.source.encode("utf-8"))
        digest.update(b"\0")
        digest.update(chunk.title.encode("utf-8"))
        digest.update(b"\0")
        digest.update(chunk.raw_sha256.encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def load_dataset(chunks_dir: Path | str) -> ChunkDataset:
    """Carrega, valida e prepara os chunks para indexação.

    As validações bloqueantes impedem que um corpus corrompido chegue ao modelo
    de embedding. O texto original é preservado em `Chunk.text`.
    """

    root = Path(chunks_dir)
    if not root.exists() or not root.is_dir():
        raise DataQualityError(f"Diretório de chunks não encontrado: {root}")

    paths = sorted(root.glob("*.txt"))
    if not paths:
        raise DataQualityError(f"Nenhum arquivo .txt encontrado em {root}")

    chunks: list[Chunk] = []
    seen_ids: dict[str, str] = {}

    for path in paths:
        match = FILENAME_RE.match(path.name)
        if match is None:
            raise DataQualityError(f"Arquivo fora do padrão NNN_titulo.txt: {path.name}")

        chunk_id = match.group("id")
        slug = match.group("slug")
        if not slug.strip():
            raise DataQualityError(f"Título vazio no nome do arquivo: {path.name}")
        if chunk_id in seen_ids:
            raise DataQualityError(f"ID duplicado {chunk_id}: {seen_ids[chunk_id]} e {path.name}")
        seen_ids[chunk_id] = path.name

        raw_bytes = path.read_bytes()
        try:
            decoded = raw_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise DataQualityError(f"{path.name}: conteúdo não é UTF-8 válido ({exc}).") from exc

        unsupported_controls = [
            f"U+{ord(char):04X}"
            for char in decoded
            if unicodedata.category(char) == "Cc" and char not in {"\n", "\r", "\t"}
        ]
        if unsupported_controls:
            raise DataQualityError(
                f"{path.name}: caracteres de controle não suportados: "
                f"{', '.join(sorted(set(unsupported_controls)))}"
            )

        search_text = normalize_for_search(decoded)
        if not search_text:
            raise DataQualityError(f"{path.name}: chunk vazio após normalização.")

        chunks.append(
            Chunk(
                id=chunk_id,
                title=_display_title(slug),
                source=path.name,
                text=decoded,
                search_text=search_text,
                raw_sha256=hashlib.sha256(raw_bytes).hexdigest(),
                byte_count=len(raw_bytes),
                char_count=len(search_text),
                had_bom=decoded.startswith("\ufeff"),
            )
        )

    chunks.sort(key=lambda chunk: chunk.id)

    numeric_ids = [int(chunk.id) for chunk in chunks]
    expected_ids = list(range(1, len(chunks) + 1))
    if numeric_ids != expected_ids:
        raise DataQualityError(
            "Os identificadores dos chunks devem ser sequenciais, de 001 até "
            f"{len(chunks):03d}, sem lacunas. Encontrados: {numeric_ids}."
        )

    duplicates: dict[str, str] = {}
    for chunk in chunks:
        key = _normalized_duplicate_key(chunk.search_text)
        if key in duplicates:
            raise DataQualityError(
                "Conteúdo duplicado detectado entre "
                f"{duplicates[key]} e {chunk.source}. A base não será indexada "
                "com duplicatas silenciosas."
            )
        duplicates[key] = chunk.source

    quality = build_quality_report(chunks)
    return ChunkDataset(
        chunks=chunks,
        quality=quality,
        fingerprint=dataset_fingerprint(chunks),
    )
