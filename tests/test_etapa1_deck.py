"""Deck de 8 gatos + 4 truques (E1.4).

Fonte: especificacao 2026-12-24, secao 5. Casos `[interpretacao N]` seguem o E1.4-core.md.
"""
from __future__ import annotations

import copy
from random import Random

import pytest

from core import (autofill_deck, new_game, new_run, new_run_from_save, player_deck_size,
                  player_tricks, save_from_dict, save_to_dict, set_deck)
from core.types import IllegalAction
from duel_helpers import load

TRUQUES = ["arranhao-certeiro", "lambida-curativa", "rugido-de-guerra", "petisco-surpresa"]


@pytest.fixture(scope="module")
def content():
    return load()


def so_gatos(content):
    c = copy.deepcopy(content)
    c.rules["player_deck"] = {"cats": 12, "tricks": []}
    c.progression = None            # E1.9: sem progressao, os truques voltam a vir de `rules`
    return c


def test_sem_progresso_o_tamanho_e_8_e_os_4_truques_estao_liberados(content):
    assert player_deck_size(content) == 8 and player_tricks(content) == TRUQUES


def test_deck_do_jogador_no_duelo_tem_8_gatos_e_os_4_truques(content):
    r = new_run(content, Random(1))
    r.choose_node(r.available_nodes()[0]["id"])
    st = r.start_duel(Random(2)).sides["player"]
    cartas = st.deck + st.hand
    assert len(cartas) == 12
    assert sum(k.kind == "cat" for k in cartas) == 8
    assert sorted(k.ref for k in cartas if k.kind == "effect") == sorted(TRUQUES)


def test_inimigos_continuam_com_deck_de_12(content):
    r = new_run(content, Random(1))
    r.choose_node(r.available_nodes()[0]["id"])
    st = r.start_duel(Random(2)).sides["enemy"]
    assert len(st.initial_deck) == 12


def test_colecao_inicial_continua_com_12_gatos_e_o_deck_com_8(content):
    s = new_game(content, Random(1))
    assert len(s.cats) == 12 and len(s.deck) == 8


def test_set_deck_e_autofill_pedem_8(content):
    s = new_game(content, Random(1))
    for n in (7, 9, 12):
        with pytest.raises(IllegalAction):
            set_deck(content, s, [c.id for c in s.cats][:n])
    set_deck(content, s, [c.id for c in s.cats][-8:])
    assert len(autofill_deck(content, s, [])) == 8


def test_run_do_save_leva_o_deck_salvo_mais_os_truques(content):
    s = new_game(content, Random(1))
    r = new_run_from_save(content, s, Random(2))
    assert [c.id for c in r.cats] == s.deck and r.cards == TRUQUES[:2] and r.deck_size() == 10


def test_save_com_deck_de_12_abre_com_os_8_primeiros_sem_perder_gato(content):
    """[interpretacao 11]"""
    s = new_game(content, Random(1))
    d = save_to_dict(s)
    d["deck"] = [c["id"] for c in d["cats"]]
    lido = save_from_dict(d, content)
    assert lido.deck == d["deck"][:8] and len(lido.cats) == 12


def test_12_mais_0_volta_so_pelos_dados(content):
    c = so_gatos(content)
    s = new_game(c, Random(1))
    r = new_run_from_save(c, s, Random(2))
    assert len(r.cats) == 12 and r.cards == []
    assert len(new_run(c, Random(3)).cats) == 12
