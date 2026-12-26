"""Simulador: determinismo por seed, sem excecoes e sem duelos no teto."""
from __future__ import annotations

import re

import pytest

from sim.run import build_report, exp_baseline
from duel_helpers import load


def _rodar(seed: int, n: int = 20):
    return build_report(load(), seed, n)


def test_mesma_seed_gera_saida_identica():
    a, ea = _rodar(1)
    b, eb = _rodar(1)
    assert a == b and ea == eb == 0


def test_seeds_diferentes_geram_saidas_diferentes():
    assert _rodar(1)[0] != _rodar(2)[0]


def test_zero_excecoes_e_zero_duelos_no_teto():
    texto, erros = _rodar(1)
    assert erros == 0
    assert re.search(r"Duelos com exce\w+: 0\b", texto)
    assert re.search(r"teto de seguran\w+: 0 ", texto)


def test_relatorio_tem_taxas_por_raca_iv_e_natureza_e_duracao():
    texto, _ = _rodar(1)
    for trecho in ("Taxa de vitoria por raca", "Efeito do IV", "Efeito da natureza",
                   "Turnos: media"):
        assert trecho in texto


@pytest.mark.slow  # 10000 duelos; roda por padrao
def test_vantagem_do_primeiro_jogador_entre_48_e_55_por_cento():
    """Meta combinada com o Renatho (E1.5): quem comeca vence entre 48% e 55%. Amostra grande
    porque com 1000 duelos o intervalo (+-3 pontos) e maior que a folga. Decks sorteados de 12
    gatos dos dois lados (seed 1); o 8+4 espelhado e medido por `sim.etapa1`."""
    st = exp_baseline(load(), 1, 10_000)
    assert st.errors == 0 and st.capped == 0
    pct = 100 * st.first_wins / st.decided
    assert 48.0 <= pct <= 55.0, pct
