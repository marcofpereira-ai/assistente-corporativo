from __future__ import annotations

from pathlib import Path

import pytest

from assistente_corporativo.documents import build_quality_report, load_dataset
from assistente_corporativo.exceptions import DataQualityError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OFFICIAL_CHUNKS = PROJECT_ROOT / "chunks"


def test_official_dataset_is_complete_and_preserves_original_text() -> None:
    dataset = load_dataset(OFFICIAL_CHUNKS)
    assert len(dataset.chunks) == 15
    assert [chunk.id for chunk in dataset.chunks] == [f"{i:03d}" for i in range(1, 16)]
    assert dataset.chunks[5].source == "006_alimentacao.txt"
    assert dataset.chunks[5].title == "Alimentacao"
    raw_006 = (OFFICIAL_CHUNKS / "006_alimentacao.txt").read_text(encoding="utf-8")
    assert dataset.chunks[5].text == raw_006
    assert dataset.chunks[5].text.endswith("\n")
    assert "R$ 120,00 por dia de viagem" in dataset.chunks[5].search_text
    assert "\n" not in dataset.chunks[5].search_text
    assert dataset.quality.chunk_count == 15
    assert dataset.quality.total_bytes == 4494
    assert dataset.quality.total_words == 632
    assert dataset.quality.total_sentences == 37
    assert dataset.quality.min_chars == 206
    assert dataset.quality.max_chars == 389
    assert dataset.quality.exact_duplicates == 0
    assert dataset.quality.overlaps[0].source_a == "011_analise_e_pagamento_dos_reembolsos.txt"
    assert dataset.quality.overlaps[0].jaccard == 0.227
    assert {issue.code for issue in dataset.quality.issues} >= {
        "MISSING_GOVERNANCE_METADATA",
        "THEMATIC_OVERLAP",
    }
    assert len(dataset.fingerprint) == 64


def test_search_normalization_is_non_destructive(
    write_chunk,
    tmp_path: Path,
) -> None:
    raw = "\ufeffLinha   um\r\nLinha\tdois\r\n"
    write_chunk(tmp_path, "001_teste.txt", raw.encode("utf-8"))
    dataset = load_dataset(tmp_path)
    chunk = dataset.chunks[0]
    assert chunk.text == raw
    assert chunk.search_text == "Linha um Linha dois"
    assert chunk.had_bom is True
    assert any(issue.code == "BOM_REMOVED_FROM_SEARCH" for issue in dataset.quality.issues)


def test_invalid_utf8_is_blocked(write_chunk, tmp_path: Path) -> None:
    write_chunk(tmp_path, "001_invalido.txt", b"\xff\xfe\x00")
    with pytest.raises(DataQualityError, match="UTF-8"):
        load_dataset(tmp_path)


def test_bad_filename_is_blocked(write_chunk, tmp_path: Path) -> None:
    write_chunk(tmp_path, "sem-padrao.txt", "conteúdo")
    with pytest.raises(DataQualityError, match="padrão"):
        load_dataset(tmp_path)


def test_duplicate_ids_are_blocked(write_chunk, tmp_path: Path) -> None:
    write_chunk(tmp_path, "001_um.txt", "primeiro conteúdo")
    write_chunk(tmp_path, "001_dois.txt", "segundo conteúdo")
    with pytest.raises(DataQualityError, match="duplicado"):
        load_dataset(tmp_path)


def test_sequence_gap_is_blocked(write_chunk, tmp_path: Path) -> None:
    write_chunk(tmp_path, "001_um.txt", "primeiro conteúdo")
    write_chunk(tmp_path, "003_tres.txt", "terceiro conteúdo")
    with pytest.raises(DataQualityError, match="sequenciais"):
        load_dataset(tmp_path)


def test_empty_chunk_is_blocked(write_chunk, tmp_path: Path) -> None:
    write_chunk(tmp_path, "001_vazio.txt", "   \n")
    with pytest.raises(DataQualityError, match="vazio"):
        load_dataset(tmp_path)


def test_exact_duplicate_content_is_blocked(write_chunk, tmp_path: Path) -> None:
    text = "A mesma regra aparece nos dois arquivos."
    write_chunk(tmp_path, "001_um.txt", text)
    write_chunk(tmp_path, "002_dois.txt", text)
    with pytest.raises(DataQualityError, match="duplicado"):
        load_dataset(tmp_path)


def test_control_character_is_blocked(write_chunk, tmp_path: Path) -> None:
    write_chunk(tmp_path, "001_controle.txt", "texto com \x00 caractere nulo")
    with pytest.raises(DataQualityError, match="controle"):
        load_dataset(tmp_path)


def test_empty_directory_is_blocked(tmp_path: Path) -> None:
    with pytest.raises(DataQualityError, match="Nenhum arquivo"):
        load_dataset(tmp_path)


def test_quality_report_requires_chunks() -> None:
    with pytest.raises(DataQualityError):
        build_quality_report([])
