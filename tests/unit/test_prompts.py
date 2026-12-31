from __future__ import annotations

from assistente_corporativo.prompts import (
    _business_day_reinforcement,
    build_context,
)


def test_business_day_hint_converts_weekday_without_counting_start_day() -> None:
    question = (
        "Se eu retornar de uma viagem na segunda-feira, até quando preciso "
        "apresentar a prestação de contas?"
    )
    context = "[010] Prazo\nO colaborador deverá apresentar em até 5 dias úteis após o retorno."
    hint = _business_day_reinforcement(question, context)
    assert "5 dias úteis" in hint
    assert "segunda-feira" in hint
    assert "desconsiderando feriados" in hint


def test_business_day_hint_handles_friday() -> None:
    hint = _business_day_reinforcement(
        "Se o retorno for na sexta-feira, qual o prazo?",
        "O prazo é de 3 dias úteis.",
    )
    assert "3 dias úteis" in hint
    assert "quarta-feira" in hint


def test_business_day_hint_is_not_applied_without_weekday() -> None:
    assert (
        _business_day_reinforcement(
            "Depois de enviar a prestação, quanto tempo tenho?",
            "O setor financeiro terá até 10 dias úteis.",
        )
        == ""
    )


def test_context_keeps_ids_titles_and_original_text(retrieved_factory) -> None:
    context = build_context(
        [
            retrieved_factory("006", title="Alimentacao", rank=1),
            retrieved_factory("005", title="Hospedagem", rank=2, score=0.8),
        ]
    )
    assert "[006] Alimentacao" in context
    assert "[005] Hospedagem" in context
    assert "R$ 120,00" in context
