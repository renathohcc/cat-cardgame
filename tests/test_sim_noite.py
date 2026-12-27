"""Simulador da Primeira Noite (`sim/noite.py`) e as metas da especificacao (secao 3) para o
jogador simples. Seeds fixas."""
from __future__ import annotations

import pytest

from core import load_content
from duel_helpers import DATA
from sim import noite as N

SIMPLES = N.JOGADORES[0]
NOITES = 1500


@pytest.fixture(scope="module")
def content():
    return load_content(DATA)


@pytest.fixture(scope="module")
def simples(content):
    return N.resumo(N.medir(content, SIMPLES, NOITES, 1))


def test_o_simulador_e_deterministico_por_seed(content):
    assert N.medir(content, N.JOGADORES[2], 30, 5) == N.medir(content, N.JOGADORES[2], 30, 5)


def test_meta_duelo_1_vence_sempre(simples):
    assert simples["duelo 1"] == NOITES


def test_meta_duelo_2_vence_em_98_por_cento_ou_mais(simples):
    assert simples["duelo 2"] >= 0.98 * NOITES


def test_meta_final_75_por_cento_ou_mais_de_primeira(simples):
    assert simples["final em 1"] >= 0.75 * NOITES


def test_meta_final_98_por_cento_com_ate_2_revanches(simples):
    assert simples["final em 3"] >= 0.98 * NOITES
