"""Simulador das manias: deterministico por seed e montagem dos decks."""
from __future__ import annotations

from random import Random

from core import load_content
from sim import manias as S


def test_medicao_e_deterministica_por_seed():
    t = ("dupla", ("carente", "zoomies"), "posiciona", 3, 12)
    assert S.medir(t) == S.medir(t)


def test_decks_seguem_a_receita():
    c = load_content(S.ROOT / "data")
    deck = S.montar(c, Random(1), (("carente", 4), (None, 3), ("sorteio", 5)))
    assert [g.mania for g in deck[:7]] == ["carente"] * 4 + [None] * 3
    assert all(g.mania in c.manias for g in deck[7:])
