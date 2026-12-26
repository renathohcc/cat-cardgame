"""As 8 coleiras (E1.4).

Fonte: especificacao 2026-12-24, secao 6 (e D4: passivas da run inteira); numeros em
`data/collars.json`; API de reports/E1.4-core.md. Casos `[interpretacao N]` fixam um ponto que a
especificacao nao fecha e que o core resolveu (lista do E1.4-core.md).
"""
from __future__ import annotations

import copy
import json
from random import Random

import pytest

from core import Run, new_run
from core.duel import (apply_action, build_duel_for_tests, card_cost, card_from_effect,
                       card_from_special, legal_actions, new_duel, view)
from core.types import Attack, DeckSpec, EndTurn, IllegalAction, PlayCat, PlayEffect
from duel_helpers import deck_spec, duel, fc, load, mk

COLEIRAS = ("guizo", "tachinhas", "plaquinha-de-prata", "lacinho", "cone-da-vergonha",
            "antipulgas", "peitoral", "coleira-neon")
HP_MAX = load().rules["run_hp"]["leader_hp"]       # HP maximo do Lider na run


@pytest.fixture(scope="module")
def content():
    return load()


def com(content, coleira, **kw):
    return duel(content, player_collars=(coleira,), **kw)


def campo(d, side="player"):
    return d.sides[side].field


def joga(d, slot, indice=0):
    return apply_action(d, PlayCat(indice, slot))


def volta_ao_jogador(d):
    apply_action(d, EndTurn())
    apply_action(d, EndTurn())


def pode_atacar(d, slot) -> bool:
    return any(isinstance(a, Attack) and a.attacker_slot == slot for a in legal_actions(d))


def test_as_8_coleiras_da_especificacao_estao_nos_dados(content):
    assert set(content.collars) == set(COLEIRAS)


# ------------------------------------------------------------ Guizo
def test_guizo_primeiro_gato_do_turno_custa_1_a_menos(content):
    d = com(content, "guizo", player_hand=[mk(1, 1, cost=3), mk(1, 1, cost=3)], player_energy=5)
    assert card_cost(d, "player", d.sides["player"].hand[0]) == 2
    assert view(d, "player").me.hand_costs == [2, 2]
    joga(d, 0)
    assert d.sides["player"].energy == 3
    assert card_cost(d, "player", d.sides["player"].hand[0]) == 3
    joga(d, 1)
    assert d.sides["player"].energy == 0


def test_guizo_desconto_volta_no_turno_seguinte(content):
    d = com(content, "guizo", player_hand=[mk(1, 1, cost=3), mk(1, 1, cost=3)], player_energy=2)
    joga(d, 0)
    volta_ao_jogador(d)
    assert card_cost(d, "player", d.sides["player"].hand[0]) == 2


def test_guizo_permite_jogar_com_1_de_energia_a_menos(content):
    d = com(content, "guizo", player_hand=[mk(1, 1, cost=3)], player_energy=2)
    assert any(isinstance(a, PlayCat) for a in legal_actions(d))
    joga(d, 0)
    assert d.sides["player"].energy == 0


def test_guizo_nunca_desce_de_1(content):
    d = com(content, "guizo", player_hand=[mk(1, 1, cost=1)], player_energy=3)
    joga(d, 0)
    assert d.sides["player"].energy == 2


def test_guizo_nao_desconta_truque_e_truque_nao_gasta_o_desconto(content):
    truque = card_from_effect(content, "arranhao-certeiro")
    d = com(content, "guizo", player_hand=[truque, mk(1, 1, cost=3)],
            enemy_field={0: mk(1, 9)}, player_energy=7)
    assert card_cost(d, "player", truque) == truque.cost
    apply_action(d, PlayEffect(0, ("slot", 0)))
    assert d.sides["player"].energy == 7 - truque.cost
    assert card_cost(d, "player", d.sides["player"].hand[0]) == 2


def test_guizo_vale_para_espirito_por_ser_gato_em_campo(content):
    """[interpretacao 6]"""
    sp = card_from_special(content, "pelo-de-aco")
    d = com(content, "guizo", player_hand=[sp], player_energy=7)
    joga(d, 0)
    assert d.sides["player"].energy == 7 - (sp.cost - 1)


def test_guizo_nao_vale_para_o_inimigo(content):
    d = duel(content, player_collars=("guizo",), enemy_hand=[mk(1, 1, cost=3)], turn_side="enemy")
    assert card_cost(d, "enemy", d.sides["enemy"].hand[0]) == 3


# ------------------------------------------------------------ Tachinhas
def test_tachinhas_mais_1_atk_so_no_turno_em_que_o_gato_entra(content):
    d = com(content, "tachinhas", player_hand=[mk(2, 5, kw=("investida",))], player_energy=3)
    joga(d, 0)
    assert campo(d)[0].atk == 3
    apply_action(d, EndTurn())
    assert campo(d)[0].atk == 2, "[interpretacao 9] o +1 sai no fim do turno do dono"
    apply_action(d, EndTurn())
    assert campo(d)[0].atk == 2


def test_tachinhas_vale_para_cada_gato_que_entra_e_nao_para_quem_ja_estava(content):
    d = com(content, "tachinhas", player_hand=[mk(2, 5), mk(3, 5)],
            player_field={4: mk(4, 4)}, player_energy=5)
    joga(d, 0)
    joga(d, 1)
    assert [campo(d)[i].atk for i in (0, 1, 4)] == [3, 4, 4]


def test_tachinhas_o_dano_do_ataque_usa_o_atk_com_bonus(content):
    d = com(content, "tachinhas", player_hand=[mk(2, 5, kw=("investida",))], player_energy=3)
    joga(d, 0)
    apply_action(d, Attack(0, ("leader",)))
    assert d.sides["enemy"].leader_hp == 17


def test_tachinhas_nao_vale_para_o_inimigo(content):
    d = duel(content, player_collars=("tachinhas",), enemy_hand=[mk(2, 5)], turn_side="enemy")
    joga(d, 0)
    assert campo(d, "enemy")[0].atk == 2


# ------------------------------------------------------------ Lacinho
def test_lacinho_gato_com_dois_vizinhos_tem_mais_1_de_hp_maximo(content):
    d = com(content, "lacinho", player_hand=[mk(1, 3), mk(1, 3), mk(1, 3)], player_energy=9)
    joga(d, 0)
    joga(d, 1)
    assert [campo(d)[i].hp_max for i in (0, 1)] == [3, 3]
    joga(d, 2)
    assert [(campo(d)[i].hp, campo(d)[i].hp_max) for i in (0, 1, 2)] == [(3, 3), (4, 4), (3, 3)]


def test_lacinho_perde_o_bonus_quando_o_vizinho_sai_e_o_dano_permanece(content):
    d = com(content, "lacinho", player_hand=[mk(1, 3), mk(1, 3), mk(1, 3)],
            enemy_field={0: mk(9, 20)}, player_energy=9)
    for slot in (0, 1, 2):
        joga(d, slot)
    apply_action(d, EndTurn())
    apply_action(d, Attack(0, ("slot", 0)))  # inimigo mata o da ponta
    assert campo(d)[0] is None
    assert (campo(d)[1].hp, campo(d)[1].hp_max) == (3, 3)


def test_lacinho_nao_vale_para_o_inimigo(content):
    d = com(content, "lacinho", turn_side="enemy", enemy_hand=[mk(1, 3), mk(1, 3), mk(1, 3)],
            enemy_energy=9)
    for slot in (0, 1, 2):
        joga(d, slot)
    assert campo(d, "enemy")[1].hp_max == 3


# ------------------------------------------------------------ Cone da vergonha
def test_cone_gato_com_provocar_tem_mais_2_de_hp_e_sem_provocar_nao(content):
    d = com(content, "cone-da-vergonha",
            player_hand=[mk(1, 3, kw=("provocar",)), mk(1, 3)], player_energy=5)
    joga(d, 0)
    joga(d, 3)
    assert (campo(d)[0].hp, campo(d)[0].hp_max) == (5, 5)
    assert (campo(d)[3].hp, campo(d)[3].hp_max) == (3, 3)


def test_cone_o_bonus_nao_se_acumula_quando_o_campo_muda(content):
    d = com(content, "cone-da-vergonha",
            player_hand=[mk(1, 3, kw=("provocar",)), mk(1, 3), mk(1, 3)], player_energy=9)
    for slot in (1, 0, 2):
        joga(d, slot)
    volta_ao_jogador(d)
    assert (campo(d)[1].hp, campo(d)[1].hp_max) == (5, 5)


def test_cone_nao_vale_para_o_inimigo(content):
    d = com(content, "cone-da-vergonha", turn_side="enemy",
            enemy_hand=[mk(1, 3, kw=("provocar",))])
    joga(d, 0)
    assert campo(d, "enemy")[0].hp_max == 3


# ------------------------------------------------------------ Peitoral
def test_peitoral_da_uma_carta_a_mais_na_mao_inicial_so_do_jogador(content):
    a, b = deck_spec(content, 1), deck_spec(content, 2)
    sem = new_duel(content, Random(3), a, b, True)
    com_p = new_duel(content, Random(3), DeckSpec(cats=a.cats, collars=("peitoral",)), b, True)
    assert len(com_p.sides["player"].hand) == len(sem.sides["player"].hand) + 1
    assert len(com_p.sides["player"].deck) == len(sem.sides["player"].deck) - 1
    assert len(com_p.sides["enemy"].hand) == len(sem.sides["enemy"].hand)


# ------------------------------------------------------------ Coleira neon
def test_coleira_neon_o_primeiro_gato_jogado_pode_atacar_no_turno_em_que_entra(content):
    d = com(content, "coleira-neon", player_hand=[mk(2, 5), mk(2, 5)], player_energy=5)
    joga(d, 0)
    assert "investida" in campo(d)[0].keywords and pode_atacar(d, 0)
    joga(d, 1)
    assert "investida" not in campo(d)[1].keywords and not pode_atacar(d, 1)


def test_coleira_neon_so_uma_vez_por_duelo(content):
    d = com(content, "coleira-neon", player_hand=[mk(2, 5), mk(2, 5)], player_energy=1)
    joga(d, 0)
    volta_ao_jogador(d)
    joga(d, 1)
    assert not pode_atacar(d, 1)


def test_coleira_neon_nao_e_gasta_por_um_truque(content):
    truque = card_from_effect(content, "petisco-surpresa")
    d = com(content, "coleira-neon", player_hand=[truque, mk(2, 5)], player_deck=[mk(1, 1)] * 4,
            player_energy=7)
    apply_action(d, PlayEffect(0, ("leader",)))
    joga(d, 0, indice=0)
    assert pode_atacar(d, 0)


def test_coleira_neon_nao_vence_o_primeiro_turno_sem_ataque(content):
    """[interpretacao 8]"""
    d = com(content, "coleira-neon", player_hand=[mk(2, 5)], player_energy=3, first_turn=True)
    joga(d, 0)
    assert not pode_atacar(d, 0)


def test_coleira_neon_nao_vale_para_o_inimigo(content):
    d = com(content, "coleira-neon", turn_side="enemy", enemy_hand=[mk(2, 5)])
    joga(d, 0)
    assert not pode_atacar(d, 0)


# ------------------------------------------------------------ na run
def todas_oferecidas(content):
    c = copy.deepcopy(content)
    c.run["mapgen"]["elite_collar_options"] = len(COLEIRAS)
    return c


def vencer(run, hp: int | None = None):
    d = run.start_duel(Random(1))
    if hp is not None:
        d.sides["player"].leader_hp = hp
    d.winner = "player"
    return d, run.finish_duel(d)


def proximo(run, preferir=("batalha", "descanso", "elite", "chefe")):
    nos = sorted(run.available_nodes(), key=lambda n: preferir.index(n["tipo"]))
    run.choose_node(nos[0]["id"])


def ate_a_coleira(content, hp: int = HP_MAX):
    """Run parada na escolha de coleira da primeira elite alcancada (procura a seed)."""
    for seed in range(300):
        r = new_run(content, Random(seed))
        while r.status not in ("finished", "collar"):
            if r.status == "map":
                proximo(r, ("elite", "batalha", "descanso", "chefe"))
            elif r.status == "duel":
                vencer(r, hp)
            elif r.status == "draft":
                r.skip_draft()
            else:
                r.rest_heal()
        if r.status == "collar":
            return r
    raise AssertionError("nenhuma seed levou a uma elite")


def escolher(run, coleira):
    return run.pick_collar(run.collar_options.index(coleira))


def proximo_duelo(run):
    while run.status != "duel":
        if run.status == "map":
            proximo(run)
        elif run.status == "rest":
            run.rest_heal()
        else:
            run.skip_draft()
    return run


def test_elite_vencida_da_um_draft_e_depois_uma_coleira_entre_3(content):
    drafts = 0
    for seed in range(300):
        r = new_run(content, Random(seed))
        while r.status == "map":
            proximo(r, ("elite", "batalha", "descanso", "chefe"))
            if r.status == "rest":
                r.rest_heal()
                continue
            tipo = next(n["tipo"] for c in r.map_layers() for n in c["nodes"]
                        if n["id"] == r.path[-1])
            vencer(r)
            if tipo == "elite":
                while r.status == "draft":
                    r.skip_draft()
                    drafts += 1
                assert drafts == 1 and r.status == "collar"
                assert len(r.collar_options) == 3 == len(set(r.collar_options))
                assert set(r.collar_options) <= set(COLEIRAS)
                return
            while r.status == "draft":
                r.skip_draft()
    raise AssertionError("sem elite")


def test_coleira_escolhida_fica_pela_run_e_vai_para_os_duelos(content):
    r = ate_a_coleira(content)
    escolhida = r.collar_options[1]
    r.pick_collar(1)
    assert r.collars == [escolhida] and r.status == "map" and r.collar_options == []
    proximo_duelo(r)
    d = r.start_duel(Random(2))
    assert d.sides["player"].collars == (escolhida,) and d.sides["enemy"].collars == ()


@pytest.mark.parametrize("indice", [-1, 3, 99])
def test_escolher_coleira_com_indice_invalido_e_ilegal(content, indice):
    r = ate_a_coleira(content)
    with pytest.raises(IllegalAction):
        r.pick_collar(indice)
    assert r.collars == [] and r.status == "collar"


def test_coleira_nunca_se_repete_na_mesma_run(content):
    c = copy.deepcopy(content)
    r = ate_a_coleira(c)
    r.pick_collar(0)
    primeira = r.collars[0]
    for _ in range(40):
        if r.status == "finished":
            break
        if r.status == "map":
            proximo(r, ("elite", "batalha", "descanso", "chefe"))
        elif r.status == "duel":
            vencer(r)
        elif r.status == "draft":
            r.skip_draft()
        elif r.status == "rest":
            r.rest_heal()
        else:
            assert primeira not in r.collar_options
            r.pick_collar(0)
    assert len(r.collars) == len(set(r.collars))


def test_escolha_de_coleira_sobrevive_a_salvar_e_carregar(content):
    r = ate_a_coleira(content)
    r2 = Run.from_dict(content, json.loads(json.dumps(r.to_dict())))
    assert r2.status == "collar" and r2.collar_options == r.collar_options
    r2.pick_collar(0)
    r3 = Run.from_dict(content, json.loads(json.dumps(r2.to_dict())))
    assert r3.collars == r2.collars and r3.status == "map"


@pytest.mark.parametrize("hp,depois", [(10, 15), (HP_MAX, HP_MAX + 5), (1, 6)])
def test_plaquinha_da_mais_5_de_hp_maximo_e_cura_5_na_hora(content, hp, depois):
    c = todas_oferecidas(content)
    r = ate_a_coleira(c, hp)
    escolher(r, "plaquinha-de-prata")
    assert (r.leader_hp, r.leader_hp_max) == (depois, HP_MAX + 5)
    proximo_duelo(r)
    d = r.start_duel(Random(2))
    p = d.sides["player"]
    assert p.leader_hp_max == HP_MAX + 5 and p.leader_hp <= HP_MAX + 5


@pytest.mark.parametrize("hp,depois", [(10, 13), (HP_MAX - 2, HP_MAX), (HP_MAX, HP_MAX)])
def test_antipulgas_cura_3_ao_vencer_um_duelo_sem_passar_do_maximo(content, hp, depois):
    c = todas_oferecidas(content)
    r = ate_a_coleira(c)
    escolher(r, "antipulgas")
    proximo_duelo(r)
    vencer(r, hp)
    assert r.leader_hp == depois


def test_antipulgas_nao_cura_no_descanso_nem_na_derrota(content):
    c = todas_oferecidas(content)
    r = ate_a_coleira(c, 10)
    escolher(r, "antipulgas")
    assert r.leader_hp == 10
    proximo_duelo(r)
    d = r.start_duel(Random(1))
    d.sides["player"].leader_hp = 0
    d.winner = "enemy"
    r.finish_duel(d)
    assert (r.status, r.result, r.leader_hp) == ("finished", "derrota", 0)


def test_sem_antipulgas_vencer_nao_cura(content):
    r = new_run(content, Random(1))
    proximo(r)
    vencer(r, 7)
    assert r.leader_hp == 7


def test_neon_vale_de_novo_no_duelo_seguinte_da_run(content):
    c = todas_oferecidas(content)
    r = ate_a_coleira(c)
    escolher(r, "coleira-neon")
    for _ in range(2):
        proximo_duelo(r)
        d = r.start_duel(Random(4), player_first=False)
        apply_action(d, EndTurn())
        p = d.sides["player"]
        p.hand.append(mk(2, 5))
        p.energy = 7
        joga(d, 0, indice=len(p.hand) - 1)
        assert pode_atacar(d, 0)
        d.winner = "player"
        r.finish_duel(d)
        if r.status == "finished":
            break
