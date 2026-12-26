"""Vizinhanca (E1.2): especificacao 2026-12-24, secao 1, e API de reports/E1.2-core.md.

Vizinho = aliado no slot imediatamente ao lado; da frente = inimigo no mesmo slot; bonus de
posicao recalculados sempre que o campo muda; ao ganhar ou perder HP maximo, o dano sofrido
permanece (hp = maximo - dano, nunca abaixo de 1; decisao do Renatho na E1.3); ataque continua livre. As regras abaixo sao de teste
(as manias de verdade sao da E1.3).
"""
from __future__ import annotations

import pytest

from core import front_cat, front_slot, neighbor_slots, neighbors, recalc_positions
from core.duel import apply_action, attack_targets, preview_attack
from core.types import Attack, PlayCat, PlayEffect, PositionChanged
from duel_helpers import duel, fc, load, mk


@pytest.fixture(scope="module")
def content():
    return load()


def carente(d, side, slot):
    """+2 ATK com vizinhos dos dois lados."""
    return (2, 0) if len(neighbors(d, side, slot)) == 2 else (0, 0)


def antissocial(d, side, slot):
    """+2 ATK e +2 HP sem nenhum vizinho."""
    return (0, 0) if neighbors(d, side, slot) else (2, 2)


def lacinho(d, side, slot):
    """+2 HP maximo com algum vizinho."""
    return (0, 2) if neighbors(d, side, slot) else (0, 0)


def com_regras(d, *regras):
    d.position_rules = regras
    recalc_positions(d, [])
    return d


def campo(d, side="player"):
    return d.sides[side].field


@pytest.mark.parametrize("slot,esperado", [(0, [1]), (1, [0, 2]), (2, [1, 3]), (3, [2, 4]), (4, [3])])
def test_vizinhos_sao_so_os_slots_imediatamente_ao_lado(slot, esperado):
    assert sorted(neighbor_slots(slot, 5)) == esperado


def test_vizinho_e_so_aliado_e_slot_vazio_nao_conta(content):
    d = duel(content, player_field={0: fc(1, 5), 3: fc(1, 5)},
             enemy_field={0: fc(1, 5), 1: fc(1, 5), 2: fc(1, 5)})
    assert neighbors(d, "player", 1) == [(0, campo(d)[0])]
    assert neighbors(d, "player", 3) == []


@pytest.mark.parametrize("slot", range(5))
def test_da_frente_e_o_inimigo_no_mesmo_numero_de_slot(content, slot):
    d = duel(content, player_field={slot: fc(1, 5)}, enemy_field={slot: fc(2, 6)})
    assert front_slot(slot) == slot
    assert front_cat(d, "player", slot) is campo(d, "enemy")[slot]
    assert front_cat(d, "enemy", slot) is campo(d)[slot]


def test_da_frente_vazio_quando_nao_ha_inimigo_no_slot(content):
    d = duel(content, player_field={2: fc(1, 5)}, enemy_field={1: fc(1, 5), 3: fc(1, 5)})
    assert front_cat(d, "player", 2) is None


def test_ataque_continua_livre_a_posicao_nao_restringe_alvos(content):
    d = duel(content, player_field={0: fc(1, 5)}, enemy_field={4: fc(1, 5)})
    assert ("slot", 4) in attack_targets(d, 0)
    assert ("leader",) in attack_targets(d, 0)


def test_jogar_o_segundo_vizinho_da_o_bonus_na_hora_e_emite_evento(content):
    d = com_regras(duel(content, player_field={0: fc(1, 5), 1: fc(1, 5)},
                        player_hand=[mk(1, 5, cost=1)]), carente)
    assert campo(d)[1].atk == 1
    ev = apply_action(d, PlayCat(0, 2))
    assert campo(d)[1].atk == 3
    assert campo(d)[0].atk == 1 and campo(d)[2].atk == 1
    assert any(isinstance(e, PositionChanged) and (e.side, e.slot, e.atk) == ("player", 1, 3) for e in ev)


def test_bonus_nao_vale_com_um_vizinho_so_nem_com_inimigo_ao_lado(content):
    d = com_regras(duel(content, player_field={0: fc(1, 5), 1: fc(1, 5)},
                        enemy_field={2: fc(1, 5)}), carente)
    assert campo(d)[1].atk == 1


def test_vizinho_morto_em_combate_tira_o_bonus(content):
    d = com_regras(duel(content, player_field={0: fc(1, 1), 1: fc(1, 9), 2: fc(1, 5)},
                        enemy_field={0: fc(5, 9)}), carente)
    assert campo(d)[1].atk == 3
    apply_action(d, Attack(0, ("slot", 0)))
    assert campo(d)[0] is None
    assert campo(d)[1].atk == 1


def test_vizinho_morto_por_carta_de_efeito_tira_o_bonus(content):
    from core.duel import card_from_effect
    d = com_regras(duel(content, turn_side="enemy",
                        player_field={0: fc(1, 3), 1: fc(1, 9), 2: fc(1, 5)},
                        enemy_hand=[card_from_effect(content, "arranhao-certeiro")]), carente)
    apply_action(d, PlayEffect(0, ("slot", 0)))
    assert campo(d)[0] is None and campo(d)[1].atk == 1


def test_atacante_causa_dano_com_o_bonus_de_posicao(content):
    d = com_regras(duel(content, player_field={0: fc(1, 5), 1: fc(1, 5), 2: fc(1, 5)}), carente)
    apply_action(d, Attack(1, ("leader",)))
    assert d.sides["enemy"].leader_hp == 17


def test_antissocial_sozinho_ganha_atk_e_hp_ao_entrar(content):
    d = com_regras(duel(content, player_hand=[mk(1, 4, cost=1)]), antissocial)
    apply_action(d, PlayCat(0, 2))
    c = campo(d)[2]
    assert (c.atk, c.hp, c.hp_max) == (3, 6, 6)


@pytest.mark.parametrize("hp_antes,hp_depois", [(6, 4), (5, 3), (4, 2), (2, 1), (1, 1)])
def test_ao_perder_hp_maximo_o_dano_sofrido_permanece_e_o_hp_nao_cai_abaixo_de_1(
        content, hp_antes, hp_depois):
    d = com_regras(duel(content, player_field={2: fc(1, 4)}, player_hand=[mk(1, 4, cost=1)]), antissocial)
    assert campo(d)[2].hp_max == 6
    campo(d)[2].hp = hp_antes
    apply_action(d, PlayCat(0, 3))
    c = campo(d)[2]
    assert (c.hp, c.hp_max, c.atk) == (hp_depois, 4, 1)


def test_bonus_nao_acumula_quando_o_campo_muda_varias_vezes(content):
    d = com_regras(duel(content, player_field={0: fc(1, 5), 1: fc(1, 5), 2: fc(1, 5)}), carente, lacinho)
    for _ in range(3):
        recalc_positions(d, [])
    assert (campo(d)[1].atk, campo(d)[1].hp_max) == (3, 7)


def test_sem_regra_de_posicao_nada_muda_e_nao_ha_evento(content):
    d = com_regras(duel(content, player_field={0: fc(2, 5)}, player_hand=[mk(1, 5, cost=1)]))
    ev = apply_action(d, PlayCat(0, 1))
    assert not any(isinstance(e, PositionChanged) for e in ev)
    assert (campo(d)[0].atk, campo(d)[0].hp_max) == (2, 5)


def test_previa_de_ataque_mostra_a_perda_de_bonus_sem_alterar_o_duelo(content):
    d = com_regras(duel(content, player_field={0: fc(1, 1), 1: fc(1, 9), 2: fc(1, 5)},
                        enemy_field={0: fc(5, 9)}), carente)
    p = preview_attack(d, 0, ("slot", 0))
    assert p.cat("player", 0).dies
    assert (p.cat("player", 1).atk_before, p.cat("player", 1).atk_after) == (3, 1)
    assert campo(d)[1].atk == 3 and campo(d)[0] is not None
