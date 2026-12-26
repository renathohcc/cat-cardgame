"""As 12 manias em duelo (E1.3).

Fonte: especificacao 2026-12-24, secoes 1 e 2, `data/manias.json` e a API de reports/E1.3-core.md.
Casos marcados `[interpretacao N]` fixam um ponto que a especificacao nao fecha e que o core
resolveu (lista "Interpretacoes" do E1.3-core.md): se o Renatho decidir diferente, mudam.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from random import Random

import pytest

from core import KNOWN_MANIAS, attack_damage, roll_cat
from core.duel import (apply_action, attack_targets, card_from_effect, card_targets, is_over,
                       legal_actions, new_duel, preview_attack, preview_card)
from core.ai import choose_action
from core.types import (AtkReduced, Attack, CatDied, CatSurvived, DeckSpec, Drew, EndTurn,
                        ManiaTriggered, PlayCat, PlayEffect)
from duel_helpers import duel, load, mk

MANIAS = ("derruba-copos", "carente", "antissocial", "dorminhoco", "ladrao-de-sache", "ciumento",
          "sete-vidas", "zoomies", "amassa-paozinho", "territorial", "fa-de-caixa",
          "miado-das-tres")


@pytest.fixture(scope="module")
def content():
    return load()


def gato(atk: int, hp: int, mania: str | None = None, kw: tuple[str, ...] = (), cost: int = 1):
    return replace(mk(atk, hp, cost=cost, kw=kw), mania=mania)


def f(d, side="player"):
    return d.sides[side].field


def passar(d, vezes: int = 1):
    ev = []
    for _ in range(vezes):
        ev += apply_action(d, EndTurn())
    return ev


def disparou(ev, mania) -> bool:
    return any(isinstance(e, ManiaTriggered) and e.mania == mania for e in ev)


def pode_atacar(d, slot) -> bool:
    return any(isinstance(a, Attack) and a.attacker_slot == slot for a in legal_actions(d))


def alvos_de_dano(d) -> list:
    return card_targets(d, 0)


def test_as_12_manias_da_especificacao_estao_nos_dados_e_o_core_conhece_todas(content):
    assert set(content.manias) == set(MANIAS) == set(KNOWN_MANIAS)


def test_especiais_espiritos_entram_sem_mania(content):
    from core.duel import card_from_special
    assert all(card_from_special(content, sid).mania is None for sid in content.specials)


# ------------------------------------------------------------ Derruba-copos
def test_derruba_copos_ao_entrar_causa_1_de_dano_so_no_gato_da_frente(content):
    d = duel(content, player_hand=[gato(2, 5, "derruba-copos")],
             enemy_field={1: gato(1, 5), 2: gato(1, 5), 3: gato(1, 5)})
    ev = apply_action(d, PlayCat(0, 2))
    assert [f(d, "enemy")[i].hp for i in (1, 2, 3)] == [5, 4, 5]
    assert d.sides["enemy"].leader_hp == 20 and f(d)[2].hp == 5
    assert disparou(ev, "derruba-copos")


def test_derruba_copos_sem_gato_na_frente_nada_acontece(content):
    d = duel(content, player_hand=[gato(2, 5, "derruba-copos")], enemy_field={0: gato(1, 5)})
    apply_action(d, PlayCat(0, 2))
    assert f(d, "enemy")[0].hp == 5 and d.sides["enemy"].leader_hp == 20


def test_derruba_copos_derrota_o_gato_da_frente_com_1_de_hp(content):
    d = duel(content, player_hand=[gato(2, 5, "derruba-copos")], enemy_field={0: gato(1, 1)})
    ev = apply_action(d, PlayCat(0, 0))
    assert f(d, "enemy")[0] is None and any(isinstance(e, CatDied) for e in ev)


def test_derruba_copos_so_age_ao_entrar_e_nao_a_cada_turno(content):
    d = duel(content, player_field={2: gato(2, 5, "derruba-copos")}, enemy_field={2: gato(1, 5)})
    passar(d, 4)
    assert f(d, "enemy")[2].hp == 5


# ------------------------------------------------------------ Carente
def test_carente_tem_mais_2_atk_so_com_vizinhos_dos_dois_lados(content):
    d = duel(content, player_field={0: gato(1, 5), 1: gato(3, 5, "carente")},
             player_hand=[gato(1, 5)])
    assert f(d)[1].atk == 3
    apply_action(d, PlayCat(0, 2))
    assert (f(d)[1].atk, f(d)[1].hp, f(d)[1].hp_max) == (5, 5, 5)


@pytest.mark.parametrize("slot", [0, 4])
def test_carente_na_ponta_nunca_ganha_o_bonus(content, slot):
    outro = 1 if slot == 0 else 3
    d = duel(content, player_field={slot: gato(3, 5, "carente"), outro: gato(1, 5)})
    assert f(d)[slot].atk == 3


def test_carente_perde_o_bonus_quando_um_vizinho_sai(content):
    d = duel(content, player_field={0: gato(1, 1), 1: gato(3, 5, "carente"), 2: gato(1, 5)},
             enemy_field={0: gato(5, 9)})
    assert f(d)[1].atk == 5
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[1].atk == 3


def test_carente_ataca_o_lider_com_o_bonus(content):
    d = duel(content, player_field={0: gato(1, 5), 1: gato(3, 5, "carente"), 2: gato(1, 5)})
    apply_action(d, Attack(1, ("leader",)))
    assert d.sides["enemy"].leader_hp == 15


# ------------------------------------------------------------ Antissocial
def test_antissocial_sozinho_tem_mais_1_atk_e_mais_1_hp(content):
    d = duel(content, player_hand=[gato(2, 4, "antissocial")], enemy_field={1: gato(1, 5)})
    apply_action(d, PlayCat(0, 2))
    assert (f(d)[2].atk, f(d)[2].hp, f(d)[2].hp_max) == (3, 5, 5)


def test_antissocial_perde_o_bonus_com_um_vizinho_e_recupera_sozinho_sem_curar(content):
    """Decisao do Renatho: hp = maximo - dano, nos dois sentidos (minimo 1)."""
    d = duel(content, player_field={2: gato(2, 4, "antissocial")}, player_hand=[gato(1, 1)],
             enemy_field={3: gato(5, 9)})
    f(d)[2].hp = 4                                   # 1 de dano (5 de maximo)
    apply_action(d, PlayCat(0, 3))
    assert (f(d)[2].atk, f(d)[2].hp, f(d)[2].hp_max) == (2, 3, 4)
    f(d)[3].ready = True
    apply_action(d, Attack(3, ("slot", 3)))          # vizinho morre
    assert (f(d)[2].atk, f(d)[2].hp, f(d)[2].hp_max) == (3, 4, 5)


# ------------------------------------------------------------ Dorminhoco
def test_dorminhoco_perde_a_primeira_vez_que_poderia_atacar(content):
    d = duel(content, player_hand=[gato(2, 9, "dorminhoco")])
    apply_action(d, PlayCat(0, 0))
    passar(d, 2)                                     # minha primeira chance
    assert not pode_atacar(d, 0)
    passar(d, 2)
    assert pode_atacar(d, 0)


def test_dorminhoco_o_primeiro_ataque_depois_tem_mais_3_e_so_ele(content):
    d = duel(content, player_field={0: gato(2, 9, "dorminhoco")})
    assert not pode_atacar(d, 0)
    passar(d, 2)
    assert attack_damage(d, "player", 0, ("leader",)) == 5
    ev = apply_action(d, Attack(0, ("leader",)))
    assert d.sides["enemy"].leader_hp == 15 and disparou(ev, "dorminhoco")
    passar(d, 2)
    apply_action(d, Attack(0, ("leader",)))
    assert d.sides["enemy"].leader_hp == 13


def test_dorminhoco_guarda_o_bonus_se_nao_atacar_logo(content):
    d = duel(content, player_field={0: gato(2, 9, "dorminhoco")})
    passar(d, 6)
    apply_action(d, Attack(0, ("leader",)))
    assert d.sides["enemy"].leader_hp == 15


def test_dorminhoco_o_mais_3_nao_vale_no_revide(content):
    """[interpretacao 2]"""
    d = duel(content, player_field={0: gato(2, 9, "dorminhoco")}, enemy_field={0: gato(1, 9)})
    passar(d, 1)                                     # inimigo ataca o dorminhoco
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d, "enemy")[0].hp == 7


def test_dorminhoco_com_investida_dorme_no_turno_em_que_entra(content):
    """[interpretacao 2]"""
    d = duel(content, player_hand=[gato(2, 9, "dorminhoco", kw=("investida",))])
    apply_action(d, PlayCat(0, 0))
    assert not pode_atacar(d, 0)
    passar(d, 2)
    assert pode_atacar(d, 0)


def test_dorminhoco_o_turno_sem_ataque_de_quem_comeca_nao_conta(content):
    """[interpretacao 2]"""
    d = duel(content, player_hand=[gato(2, 9, "dorminhoco", kw=("investida",))], first_turn=True)
    apply_action(d, PlayCat(0, 0))
    passar(d, 2)
    assert not pode_atacar(d, 0)                     # esta e a primeira chance de verdade
    passar(d, 2)
    assert pode_atacar(d, 0)


def test_dorminhoco_o_mais_3_entra_antes_do_dobro_da_primeira_patada(content):
    """[interpretacao 3]"""
    d = duel(content, player_field={0: gato(2, 9, "dorminhoco", kw=("primeira-patada",))})
    passar(d, 2)
    apply_action(d, Attack(0, ("leader",)))
    assert d.sides["enemy"].leader_hp == 10


# ------------------------------------------------------------ Ladrao de sache
def _ladrao(content, defensor, atacante=(5, 9), deck=2):
    return duel(content, player_field={0: gato(*atacante, "ladrao-de-sache")},
                enemy_field={0: defensor}, player_deck=[gato(1, 1) for _ in range(deck)])


def test_ladrao_de_sache_compra_1_carta_ao_derrotar_um_gato_atacando(content):
    d = _ladrao(content, gato(1, 3))
    ev = apply_action(d, Attack(0, ("slot", 0)))
    assert len(d.sides["player"].hand) == 1 and len(d.sides["player"].deck) == 1
    assert disparou(ev, "ladrao-de-sache") and any(isinstance(e, Drew) for e in ev)


def test_ladrao_de_sache_nao_compra_se_o_defensor_sobrevive(content):
    d = _ladrao(content, gato(1, 9))
    apply_action(d, Attack(0, ("slot", 0)))
    assert d.sides["player"].hand == []


def test_ladrao_de_sache_nao_compra_atacando_o_lider(content):
    d = _ladrao(content, gato(1, 3))
    apply_action(d, Attack(0, ("leader",)))
    assert d.sides["player"].hand == []


def test_ladrao_de_sache_nao_compra_ao_derrotar_no_revide(content):
    d = duel(content, turn_side="enemy", enemy_field={0: gato(1, 1)},
             player_field={0: gato(5, 9, "ladrao-de-sache")}, player_deck=[gato(1, 1)])
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d, "enemy")[0] is None and d.sides["player"].hand == []


def test_ladrao_de_sache_com_o_baralho_vazio_nao_quebra(content):
    d = _ladrao(content, gato(1, 3), deck=0)
    apply_action(d, Attack(0, ("slot", 0)))
    assert d.sides["player"].hand == []


def test_ladrao_de_sache_compra_mesmo_saindo_na_troca(content):
    """[interpretacao 5]"""
    d = _ladrao(content, gato(9, 3), atacante=(5, 2))
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0] is None and len(d.sides["player"].hand) == 1


def test_ladrao_de_sache_gato_salvo_por_sete_vidas_nao_conta_como_derrotado(content):
    """[interpretacao 5]"""
    d = _ladrao(content, gato(1, 3, "sete-vidas"))
    apply_action(d, Attack(0, ("slot", 0)))
    assert d.sides["player"].hand == []


# ------------------------------------------------------------ Ciumento
def _cura(content):
    return card_from_effect(content, "lambida-curativa")


def _ferido(atk, hp, hp_atual, mania=None):
    from core.types import FieldCat
    c = gato(atk, hp, mania)
    return FieldCat(card=c, atk=atk, hp=hp_atual, hp_max=hp, keywords=c.keywords, ready=True)


def test_ciumento_ganha_1_atk_permanente_quando_outro_aliado_e_curado(content):
    d = duel(content, player_field={0: gato(2, 5, "ciumento"), 4: _ferido(1, 9, 1)},
             player_hand=[_cura(content), _cura(content)], player_energy=9)
    apply_action(d, PlayEffect(0, ("slot", 4)))
    assert f(d)[0].atk == 3
    apply_action(d, PlayEffect(0, ("slot", 4)))
    passar(d, 4)
    assert f(d)[0].atk == 4


def test_ciumento_nao_ganha_quando_ele_mesmo_e_curado(content):
    d = duel(content, player_field={0: _ferido(2, 9, 1, "ciumento")},
             player_hand=[_cura(content)], player_energy=9)
    apply_action(d, PlayEffect(0, ("slot", 0)))
    assert f(d)[0].atk == 2 and f(d)[0].hp > 1


def test_ciumento_nao_ganha_com_cura_que_nao_cura_nada(content):
    """[interpretacao 6]"""
    d = duel(content, player_field={0: gato(2, 5, "ciumento"), 1: gato(1, 5)},
             player_hand=[_cura(content)], player_energy=9)
    apply_action(d, PlayEffect(0, ("slot", 1)))
    assert f(d)[0].atk == 2


def test_ciumento_reage_ao_robusto_e_ao_amassa_paozinho_dos_aliados(content):
    d = duel(content, player_field={0: _ferido(1, 9, 1),
                                    1: gato(1, 5, "amassa-paozinho"),
                                    4: gato(2, 5, "ciumento"),
                                    3: _ferido(1, 9, 1)})
    f(d)[3].keywords = ("robusto",)
    passar(d)
    assert f(d)[4].atk == 4


def test_ciumento_nao_reage_a_cura_de_gato_inimigo(content):
    d = duel(content, player_field={0: gato(2, 5, "ciumento")},
             enemy_field={0: _ferido(1, 9, 1), 1: gato(1, 5, "amassa-paozinho")},
             turn_side="enemy")
    passar(d)
    assert f(d, "enemy")[0].hp == 2 and f(d)[0].atk == 2


# ------------------------------------------------------------ Sete vidas
def test_sete_vidas_fica_com_1_hp_uma_vez_e_sai_na_segunda(content):
    d = duel(content, player_field={0: gato(1, 3, "sete-vidas")}, enemy_field={0: gato(9, 99)},
             turn_side="enemy")
    ev = apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0].hp == 1 and disparou(ev, "sete-vidas")
    passar(d, 2)
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0] is None


def test_sete_vidas_salva_de_carta_de_efeito(content):
    d = duel(content, turn_side="enemy", player_field={0: gato(1, 2, "sete-vidas")},
             enemy_hand=[card_from_effect(content, "arranhao-certeiro")], enemy_energy=9)
    apply_action(d, PlayEffect(0, ("slot", 0)))
    assert f(d)[0].hp == 1


def test_sete_vidas_salva_do_revide_quando_ele_ataca(content):
    """[interpretacao 7]"""
    d = duel(content, player_field={0: gato(1, 3, "sete-vidas")}, enemy_field={0: gato(9, 99)})
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0].hp == 1


def test_sete_vidas_salva_do_derruba_copos(content):
    d = duel(content, player_hand=[gato(2, 5, "derruba-copos")],
             enemy_field={0: gato(1, 1, "sete-vidas")})
    apply_action(d, PlayCat(0, 0))
    assert f(d, "enemy")[0].hp == 1


# ------------------------------------------------------------ Sete vidas: perde ATK ao se salvar
def _apanha(content, atk, **extra):
    """Turno do inimigo, que tem um atacante forte na frente do Sete vidas (slot 0)."""
    campo = {0: gato(atk, 3, "sete-vidas"), **extra}
    return duel(content, player_field=campo, enemy_field={0: gato(9, 99)}, turn_side="enemy")


def _perdas(ev) -> list:
    return [e for e in ev if isinstance(e, AtkReduced)]


def test_sete_vidas_ao_se_salvar_perde_2_atk_ate_o_fim_do_duelo(content):
    d = _apanha(content, 5)
    ev = apply_action(d, Attack(0, ("slot", 0)))
    assert (f(d)[0].atk, f(d)[0].hp) == (3, 1)
    assert _perdas(ev) == [AtkReduced("player", 0, 2, 3)]
    tipos = [type(e) for e in ev]
    assert tipos.index(CatSurvived) < tipos.index(AtkReduced)
    passar(d, 6)
    assert f(d)[0].atk == 3
    assert f(d)[0].card.atk == 5                     # a carta fora do campo nao muda


def test_sete_vidas_o_atk_perdido_vale_no_ataque_seguinte(content):
    d = _apanha(content, 5)
    apply_action(d, Attack(0, ("slot", 0)))
    passar(d)
    apply_action(d, Attack(0, ("leader",)))
    assert d.sides["enemy"].leader_hp == 17


@pytest.mark.parametrize("atk,fica", [(4, 2), (3, 1), (2, 1), (1, 1)])
def test_sete_vidas_a_perda_de_atk_para_no_minimo_1(content, atk, fica):
    d = _apanha(content, atk)
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0].atk == fica


def test_sete_vidas_o_revide_do_proprio_sete_vidas_usa_o_atk_de_antes_da_perda(content):
    d = _apanha(content, 5)
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d, "enemy")[0].hp == 94


@pytest.mark.parametrize("atk,com_bonus,depois", [(1, 3, 1), (2, 3, 1), (3, 3, 1), (5, 5, 3)])
def test_sete_vidas_o_minimo_vale_sobre_o_atk_fixo_sem_o_bonus_temporario(content, atk, com_bonus, depois):
    """[interpretacao 9] O bonus do Miado (+2, so neste turno) nao entra na conta do minimo."""
    d = duel(content, player_field={0: gato(atk, 3, "sete-vidas")},
             player_hand=[gato(1, 9, "miado-das-tres")], enemy_field={0: gato(9, 99)})
    apply_action(d, PlayCat(0, 1))
    assert f(d)[0].atk == atk + 2
    apply_action(d, Attack(0, ("slot", 0)))          # o revide o derruba: ele se salva
    assert f(d)[0].atk == com_bonus
    passar(d)                                        # o bonus do turno expira
    assert f(d)[0].atk == depois


@pytest.mark.parametrize("atk,depois", [(1, 1), (5, 3)])
def test_sete_vidas_bonus_de_posicao_nao_entra_na_conta_do_minimo(content, atk, depois):
    """[interpretacao 9] O +1 de um Zoomies vizinho tambem nao entra na conta do minimo."""
    d = duel(content, player_field={0: gato(atk, 3, "sete-vidas"), 2: gato(2, 9), 3: gato(1, 9),
                                    4: gato(1, 9, "zoomies")},
             enemy_field={0: gato(9, 99)})
    passar(d)                                        # zoomies corre para o slot 1 e da +1
    assert f(d)[0].atk == atk + 1
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0].atk == depois + 1                 # no meu proximo turno o +1 ainda vale
    passar(d, 3)
    assert f(d)[0].atk == depois


def test_sete_vidas_perde_atk_uma_so_vez(content):
    d = _apanha(content, 5)
    apply_action(d, Attack(0, ("slot", 0)))
    passar(d, 2)
    ev = apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0] is None and not _perdas(ev)


def test_sete_vidas_tambem_perde_atk_salva_de_carta_de_efeito(content):
    d = duel(content, turn_side="enemy", player_field={0: gato(5, 2, "sete-vidas")},
             enemy_hand=[card_from_effect(content, "arranhao-certeiro")], enemy_energy=9)
    apply_action(d, PlayEffect(0, ("slot", 0)))
    assert (f(d)[0].atk, f(d)[0].hp) == (3, 1)


def test_sete_vidas_tambem_perde_atk_salva_do_derruba_copos(content):
    d = duel(content, player_hand=[gato(2, 5, "derruba-copos")],
             enemy_field={0: gato(5, 1, "sete-vidas")})
    apply_action(d, PlayCat(0, 0))
    assert (f(d, "enemy")[0].atk, f(d, "enemy")[0].hp) == (3, 1)


def test_gato_sem_sete_vidas_nao_perde_atk_ao_levar_dano(content):
    d = duel(content, player_field={0: gato(5, 30)}, enemy_field={0: gato(9, 99)}, turn_side="enemy")
    ev = apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0].atk == 5 and not _perdas(ev)


@pytest.mark.parametrize("atk,depois", [(5, 3), (1, 1)])
def test_previa_de_ataque_mostra_o_atk_depois_de_sete_vidas(content, atk, depois):
    d = _apanha(content, atk)
    previa = preview_attack(d, 0, ("slot", 0)).cat("player", 0)
    assert (previa.atk_before, previa.atk_after, previa.hp_after, previa.dies) == (atk, depois, 1, False)
    assert f(d)[0].atk == atk and f(d)[0].hp == 3    # a previa nao altera o duelo
    apply_action(d, Attack(0, ("slot", 0)))
    assert f(d)[0].atk == previa.atk_after


def test_previa_de_carta_de_efeito_mostra_o_atk_depois_de_sete_vidas(content):
    d = duel(content, player_hand=[card_from_effect(content, "arranhao-certeiro")], player_energy=9,
             enemy_field={0: gato(5, 2, "sete-vidas")})
    previa = preview_card(d, 0, ("slot", 0)).cat("enemy", 0)
    assert (previa.atk_before, previa.atk_after, previa.dies) == (5, 3, False)
    assert f(d, "enemy")[0].atk == 5


# ------------------------------------------------------------ Zoomies
def test_zoomies_no_fim_do_seu_turno_pula_para_um_slot_vazio(content):
    d = duel(content, player_field={2: gato(1, 5, "zoomies")})
    ev = passar(d)
    ocupados = [i for i, c in enumerate(f(d)) if c is not None]
    assert len(ocupados) == 1 and ocupados != [2] and disparou(ev, "zoomies")


def test_zoomies_nao_se_move_no_turno_do_inimigo(content):
    d = duel(content, turn_side="enemy", player_field={2: gato(1, 5, "zoomies")})
    passar(d)
    assert f(d)[2] is not None


def test_zoomies_com_a_mesma_seed_vai_para_o_mesmo_lugar(content):
    def destino(seed):
        d = duel(content, seed=seed, player_field={2: gato(1, 5, "zoomies")})
        passar(d)
        return [i for i, c in enumerate(f(d)) if c is not None][0]
    assert destino(5) == destino(5)
    assert {destino(s) for s in range(40)} == {0, 1, 3, 4}


def test_zoomies_da_1_atk_aos_novos_vizinhos_ate_o_fim_do_proximo_turno_do_dono(content):
    # campo: aliados em 0 e 2; os vazios (1, 3, 4) decidem quem vira vizinho
    d = duel(content, seed=2, player_field={0: gato(2, 9), 2: gato(2, 9), 3: gato(1, 9),
                                            4: gato(1, 9, "zoomies")})
    passar(d)                                        # unico slot vazio: 1
    assert f(d)[1] is not None and f(d)[4] is None
    assert (f(d)[0].atk, f(d)[2].atk, f(d)[3].atk) == (3, 3, 1)
    passar(d)                                        # turno do inimigo: continua
    assert (f(d)[0].atk, f(d)[2].atk) == (3, 3)
    passar(d)                                        # fim do meu proximo turno: corre de volta (4)
    assert f(d)[4] is not None
    assert (f(d)[0].atk, f(d)[2].atk, f(d)[3].atk) == (2, 2, 2)


def test_zoomies_sem_slot_vazio_fica_e_nao_da_bonus(content):
    """[interpretacao 8]"""
    d = duel(content, player_field={i: gato(1, 9, "zoomies" if i == 2 else None) for i in range(5)})
    passar(d)
    assert [c.atk for c in f(d)] == [1] * 5 and f(d)[2].card.mania == "zoomies"


def test_zoomies_o_bonus_nao_acumula_turno_apos_turno(content):
    d = duel(content, player_field={0: gato(2, 9), 2: gato(2, 9), 3: gato(1, 9),
                                    4: gato(1, 9, "zoomies")})
    for _ in range(4):                               # antes do impasse por estagnacao
        passar(d, 2)
        assert all(c.atk <= c.card.atk + 1 for c in f(d) if c is not None)


# ------------------------------------------------------------ Amassa-paozinho
def test_amassa_paozinho_cura_1_em_cada_vizinho_no_fim_do_seu_turno(content):
    d = duel(content, player_field={0: _ferido(1, 9, 5), 1: _ferido(1, 9, 5, "amassa-paozinho"),
                                    2: _ferido(1, 9, 5), 3: _ferido(1, 9, 5)},
             enemy_field={0: _ferido(1, 9, 5)}, player_leader_hp=10)
    passar(d)
    assert [f(d)[i].hp for i in range(4)] == [6, 5, 6, 5]
    assert f(d, "enemy")[0].hp == 5 and d.sides["player"].leader_hp == 10
    passar(d)                                        # fim do turno do inimigo: nada
    assert [f(d)[i].hp for i in range(4)] == [6, 5, 6, 5]


def test_amassa_paozinho_nao_passa_do_hp_maximo(content):
    d = duel(content, player_field={0: gato(1, 4), 1: gato(1, 9, "amassa-paozinho")})
    passar(d)
    assert f(d)[0].hp == 4


# ------------------------------------------------------------ Territorial
def test_territorial_tem_mais_2_atk_so_atacando_o_gato_da_frente(content):
    d = duel(content, player_field={2: gato(3, 9, "territorial")},
             enemy_field={1: gato(1, 20), 2: gato(1, 20)})
    assert attack_damage(d, "player", 2, ("slot", 2)) == 5
    assert attack_damage(d, "player", 2, ("slot", 1)) == 3
    assert attack_damage(d, "player", 2, ("leader",)) == 3
    ev = apply_action(d, Attack(2, ("slot", 2)))
    assert f(d, "enemy")[2].hp == 15 and disparou(ev, "territorial")
    assert f(d)[2].atk == 3                          # o bonus nao fica no gato


def test_territorial_nao_vale_no_revide(content):
    """[interpretacao 4]"""
    d = duel(content, turn_side="enemy", player_field={2: gato(3, 9, "territorial")},
             enemy_field={2: gato(1, 20)})
    apply_action(d, Attack(2, ("slot", 2)))
    assert f(d, "enemy")[2].hp == 17


def test_territorial_soma_antes_do_dobro_da_primeira_patada(content):
    """[interpretacao 3]"""
    d = duel(content, player_field={2: gato(3, 9, "territorial", kw=("primeira-patada",))},
             enemy_field={2: gato(1, 20)})
    apply_action(d, Attack(2, ("slot", 2)))
    assert f(d, "enemy")[2].hp == 10


# ------------------------------------------------------------ Fa de caixa
def _caixa_jogada(content, **extra):
    """O jogador joga o Fa de caixa no slot 0 e passa: vez do inimigo."""
    d = duel(content, player_hand=[gato(1, 5, "fa-de-caixa", **extra)],
             enemy_field={0: gato(2, 9)},
             enemy_hand=[card_from_effect(content, "arranhao-certeiro")], enemy_energy=9)
    apply_action(d, PlayCat(0, 0))
    passar(d)
    return d


def test_fa_de_caixa_nao_pode_ser_alvo_de_ataque(content):
    d = _caixa_jogada(content)
    assert attack_targets(d, 0) == [("leader",)]


def test_fa_de_caixa_nao_pode_ser_alvo_de_efeito(content):
    d = _caixa_jogada(content)
    assert ("slot", 0) not in card_targets(d, 0)


def test_fa_de_caixa_sai_da_caixa_no_proximo_turno_do_dono(content):
    d = _caixa_jogada(content)
    passar(d, 2)                                     # meu turno e de volta ao inimigo
    assert ("slot", 0) in attack_targets(d, 0)


def test_fa_de_caixa_o_proprio_dono_tambem_nao_o_escolhe(content):
    """[interpretacao 1]"""
    d = duel(content, player_hand=[gato(1, 5, "fa-de-caixa"), _cura(content)], player_energy=9)
    apply_action(d, PlayCat(0, 0))
    assert ("slot", 0) not in card_targets(d, 0)


def test_fa_de_caixa_na_caixa_o_provocar_nao_vale(content):
    """[interpretacao 1]"""
    d = _caixa_jogada(content, kw=("provocar",))
    assert attack_targets(d, 0) == [("leader",)]


def test_fa_de_caixa_dano_automatico_do_derruba_copos_ainda_o_atinge(content):
    """[interpretacao 1]"""
    d = duel(content, player_hand=[gato(1, 5, "fa-de-caixa")],
             enemy_hand=[gato(1, 5, "derruba-copos")])
    apply_action(d, PlayCat(0, 0))
    passar(d)
    apply_action(d, PlayCat(0, 0))
    assert f(d)[0].hp == 4


def test_fa_de_caixa_texto_bate_com_a_regra(content):
    """O texto promete o que os testes acima conferem (inclusive a excecao do Derruba-copos)."""
    texto = next(m for m in json.loads((Path(__file__).resolve().parents[1] / "data" / "manias.json").read_text(encoding="utf-8"))
                 ["manias"] if m["id"] == "fa-de-caixa")["texto"]
    for trecho in ("próximo turno", "alvo de ataque nem de efeito", "Derruba-copos ainda o atinge"):
        assert trecho in texto


# ------------------------------------------------------------ Miado das tres
def test_miado_das_tres_ao_entrar_da_2_atk_aos_vizinhos_neste_turno(content):
    d = duel(content, player_field={0: gato(1, 9), 1: gato(1, 9), 3: gato(1, 9)},
             player_hand=[gato(1, 9, "miado-das-tres")], enemy_field={2: gato(1, 9)})
    ev = apply_action(d, PlayCat(0, 2))
    assert [f(d)[i].atk for i in range(4)] == [1, 3, 1, 3]
    assert f(d, "enemy")[2].atk == 1 and disparou(ev, "miado-das-tres")
    passar(d)
    assert [f(d)[i].atk for i in range(4)] == [1, 1, 1, 1]


def test_miado_das_tres_nao_vale_para_quem_chega_depois(content):
    d = duel(content, player_hand=[gato(1, 9, "miado-das-tres"), gato(1, 9)], player_energy=9)
    apply_action(d, PlayCat(0, 2))
    apply_action(d, PlayCat(0, 1))
    assert f(d)[1].atk == 1


# ------------------------------------------------------------ com sorteio, muitos duelos
def _time(content, seed, mania):
    rng = Random(seed)
    cats = [roll_cat(content, rng) for _ in range(12)]
    for i, c in enumerate(cats):
        c.id = f"c-{seed}-{i}"
        if mania != "misto":
            c.mania = mania
    return DeckSpec(cats)


@pytest.mark.parametrize("mania", MANIAS + ("misto",))
def test_duelos_ia_x_ia_com_a_mania_terminam_com_estado_coerente_e_previa_certa(content, mania):
    for seed in range(25):
        rng = Random(seed)
        d = new_duel(content, rng, _time(content, seed * 2, mania),
                     _time(content, seed * 2 + 1, mania))
        for _ in range(3000):
            if is_over(d):
                break
            a = choose_action(d, d.turn_side, rng)
            assert a in legal_actions(d)
            previa = preview_attack(d, a.attacker_slot, a.target) if isinstance(a, Attack) else None
            lado = d.turn_side
            if isinstance(a, PlayCat):
                previa = preview_card(d, a.hand_index, a.target, a.slot)
            apply_action(d, a)
            for s in d.sides.values():
                assert all(c is None or (0 < c.hp <= c.hp_max and c.atk >= 0) for c in s.field)
            if previa:
                for p in previa.cats:
                    c = d.sides[p.side].field[p.slot]
                    assert (c is None) if p.dies else (c.hp, c.atk) == (p.hp_after, p.atk_after), (
                        seed, lado, a)
                for p in previa.leaders:
                    assert d.sides[p.side].leader_hp == p.hp_after
        assert is_over(d), (mania, seed)
