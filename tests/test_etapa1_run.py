"""Etapa 1 na run: HP do Lider persistente, descanso (curar/remover/draft) e pular draft.

Fonte: especificacao 2026-12-24 (secoes 3 e 6, D2) e API de reports/E1.2-core.md.
O limite minimo do deck (mao inicial e ao menos um corpo) e uma definicao do core, ainda a
confirmar pelo Renatho.
"""
from __future__ import annotations

import copy
import json
from random import Random

import pytest

from core import (Run, close_run, get_cat, load_content, new_game, new_run)
from core.duel import apply_action
from core.types import IllegalAction, PlayEffect
from duel_helpers import DATA
from mapa_helpers import run_fixa, run_fixa_do_save
from sim import balanceamento as B
from sim import economia as E


@pytest.fixture(scope="module")
def content():
    return load_content(DATA)


def vence(run, hp: int | None = None, winner: str = "player"):
    """Inicia o duelo, fixa o HP final do Lider e o vencedor (so o fluxo da run)."""
    d = run.start_duel(Random(1))
    if hp is not None:
        d.sides["player"].leader_hp = hp
    d.winner = winner
    run.finish_duel(d)
    return d


_REGRAS = json.loads((DATA / "rules.json").read_text("utf-8"))
HP_MAX = _REGRAS["run_hp"]["leader_hp"]       # HP maximo do Lider na run
CURA = _REGRAS["run_hp"]["rest_heal"]         # cura do descanso
TRUQUES = ["arranhao-certeiro", "lambida-curativa", "rugido-de-guerra", "petisco-surpresa"]


def draftar(run):
    while run.status == "draft":
        run.pick_draft(0)
    if run.status == "collar":
        run.pick_collar(0)


def no_descanso(content, hp: int = HP_MAX, seed: int = 1) -> Run:
    """Run parada no descanso c2, depois de vencer c1 ficando com `hp`."""
    r = run_fixa(content, Random(seed))
    r.choose_node("c1-batalha")
    vence(r, hp)
    draftar(r)
    r.choose_node("c2-descanso")
    return r


def na_batalha(content, seed: int = 1) -> Run:
    r = run_fixa(content, Random(seed))
    r.choose_node("c1-batalha")
    return r


def estado(r):
    return (r.status, r.layer, r.nodes_cleared, r.leader_hp, list(r.cards), [c.id for c in r.cats],
            list(r.draft_options))


# ---------------------------------------------------------------- HP do Lider
def test_run_nova_comeca_com_lider_cheio(content):
    r = run_fixa(content, Random(1))
    assert (r.leader_hp, r.leader_hp_max) == (HP_MAX, HP_MAX)


def test_hp_perdido_no_duelo_vai_para_o_duelo_seguinte_e_o_inimigo_vem_cheio(content):
    r = na_batalha(content)
    vence(r, 7)
    assert r.leader_hp == 7
    draftar(r)
    assert r.leader_hp == 7  # sem cura automatica entre nos
    r.choose_node("c2-batalha")
    d = r.start_duel(Random(2))
    p, e = d.sides["player"], d.sides["enemy"]
    assert (p.leader_hp, p.leader_hp_max) == (7, HP_MAX)
    assert e.leader_hp == e.leader_hp_max


def test_cura_do_lider_no_duelo_passa_do_hp_trazido_ate_o_maximo(content):
    from core.duel import card_from_effect
    r = na_batalha(content)
    vence(r, HP_MAX - 2)
    draftar(r)
    r.choose_node("c2-batalha")
    d = r.start_duel(Random(2), player_first=True)
    p = d.sides["player"]
    p.hand.append(card_from_effect(content, "soneca-no-sol"))  # cura 4 no proprio Lider
    apply_action(d, PlayEffect(len(p.hand) - 1, ("leader",)))
    assert p.leader_hp == HP_MAX


def test_derrota_encerra_a_run_mesmo_com_hp_persistente(content):
    r = na_batalha(content)
    vence(r, 0, winner="enemy")
    assert (r.status, r.result) == ("finished", "derrota")


def test_hp_do_lider_sobrevive_a_salvar_e_carregar(content):
    r = na_batalha(content)
    vence(r, 9)
    r2 = Run.from_dict(content, json.loads(json.dumps(r.to_dict())))
    assert (r2.leader_hp, r2.leader_hp_max) == (9, HP_MAX)


def test_run_salva_antes_do_hp_persistente_abre_com_hp_cheio(content):
    d = run_fixa(content, Random(1)).to_dict()
    for k in ("leader_hp", "leader_hp_max", "removed_cats"):
        d.pop(k, None)
    r = Run.from_dict(content, d)
    assert (r.leader_hp, r.leader_hp_max) == (HP_MAX, HP_MAX)


# ---------------------------------------------------------------- descanso
def test_descanso_para_numa_escolha_entre_curar_remover_e_draft(content):
    r = no_descanso(content, hp=10)
    assert r.status == "rest" and r.duel is None
    assert r.rest_options == ["curar", "remover", "draft"]
    assert r.leader_hp == 10 and r.draft_options == []


@pytest.mark.parametrize("hp,ganho,depois", [
    (1, CURA, 1 + CURA), (HP_MAX - CURA, CURA, HP_MAX), (HP_MAX - 5, 5, HP_MAX), (HP_MAX, 0, HP_MAX)])
def test_curar_no_descanso_recupera_a_cura_dos_dados_sem_passar_do_maximo(content, hp, ganho, depois):
    r = no_descanso(content, hp=hp)
    antes = r.deck_size()
    assert r.rest_heal() == ganho
    assert (r.leader_hp, r.status, r.layer, r.nodes_cleared) == (depois, "map", 2, 2)
    assert r.deck_size() == antes and r.draft_options == []


def test_remover_um_gato_no_descanso_o_tira_dos_duelos_seguintes(content):
    r = no_descanso(content, hp=10)
    antes, alvo = r.deck_size(), r.cats[0].id
    assert alvo in r.removable_refs()
    r.rest_remove(alvo)
    assert (r.status, r.layer, r.nodes_cleared, r.leader_hp) == ("map", 2, 2, 10)
    assert r.deck_size() == antes - 1 and alvo not in [c.id for c in r.cats]
    r.choose_node("c3-batalha")
    d = r.start_duel(Random(3))
    assert alvo not in [c.ref for c in d.sides["player"].initial_deck]
    assert len(d.sides["player"].initial_deck) == antes - 1


def test_truque_inicial_pode_ser_removido_no_descanso(content):
    r = no_descanso(content)
    r.rest_remove("petisco-surpresa")
    assert "petisco-surpresa" not in r.cards and len(r.cats) == 8


def test_remover_carta_repetida_tira_so_uma_copia(content):
    r = no_descanso(content)
    r.cards = ["arranhao-certeiro", "arranhao-certeiro"]
    assert r.removable_refs().count("arranhao-certeiro") == 1
    r.rest_remove("arranhao-certeiro")
    assert r.cards == ["arranhao-certeiro"] and len(r.cats) == 8


def test_draft_no_descanso_da_uma_carta_de_2_opcoes_sem_curar(content):
    r = no_descanso(content, hp=10)
    antes = r.deck_size()
    r.rest_draft()
    assert r.status == "draft" and len(r.draft_options) == 2
    r.pick_draft(0)
    assert (r.status, r.leader_hp, r.deck_size(), r.layer, r.nodes_cleared) == ("map", 10, antes + 1, 2, 2)


@pytest.mark.parametrize("primeira", ["curar", "remover", "draft"])
def test_so_uma_opcao_por_descanso(content, primeira):
    r = no_descanso(content, hp=5)
    ref = r.cats[0].id
    {"curar": r.rest_heal, "remover": lambda: r.rest_remove(ref), "draft": r.rest_draft}[primeira]()
    foto = estado(r)
    for acao in (r.rest_heal, lambda: r.rest_remove(r.cats[1].id), r.rest_draft):
        with pytest.raises(IllegalAction):
            acao()
    assert estado(r) == foto
    assert r.rest_options == []


def test_acoes_de_descanso_fora_do_descanso_sao_ilegais(content):
    r = run_fixa(content, Random(1))
    for acao in (r.rest_heal, lambda: r.rest_remove(r.cats[0].id), r.rest_draft):
        with pytest.raises(IllegalAction):
            acao()
    assert r.rest_options == [] and estado(r)[:4] == ("map", 0, 0, HP_MAX)


def test_remover_referencia_inexistente_e_ilegal_e_nao_muda_nada(content):
    r = no_descanso(content)
    foto = estado(r)
    with pytest.raises(IllegalAction):
        r.rest_remove("nao-existe")
    assert estado(r) == foto and r.status == "rest"


def test_deck_no_minimo_da_mao_inicial_nao_oferece_remover(content):
    r = run_fixa(content, Random(1))
    r.choose_node("c1-batalha")
    vence(r)
    r.skip_draft()
    r.cats = r.cats[:content.rules["duel"]["initial_hand"]]
    r.cards = []
    r.choose_node("c2-descanso")
    assert r.rest_options == ["curar", "draft"] and r.removable_refs() == []
    with pytest.raises(IllegalAction):
        r.rest_remove(r.cats[0].id)
    assert r.deck_size() == 4 and r.status == "rest"


def test_deck_uma_carta_acima_do_minimo_permite_remover_uma(content):
    r = no_descanso(content)
    r.cats, r.cards = r.cats[:5], []
    r.rest_remove(r.cats[0].id)
    assert r.deck_size() == 4


def test_nunca_se_remove_o_ultimo_corpo_do_deck(content):
    r = no_descanso(content)
    r.cats = r.cats[:1]
    r.cards = ["arranhao-certeiro", "lambida-curativa", "petisco-surpresa", "rugido-de-guerra"]
    assert r.cats[0].id not in r.removable_refs()
    assert "arranhao-certeiro" in r.removable_refs()
    with pytest.raises(IllegalAction):
        r.rest_remove(r.cats[0].id)


def test_descanso_salvo_e_carregado_mantem_as_opcoes(content):
    r = no_descanso(content, hp=6)
    r2 = Run.from_dict(content, json.loads(json.dumps(r.to_dict())))
    assert r2.status == "rest" and r2.rest_options == r.rest_options
    assert r2.rest_heal() == CURA and r2.leader_hp == 6 + CURA


def test_abandonar_no_descanso_e_derrota(content):
    r = no_descanso(content)
    r.abandon()
    assert (r.status, r.result) == ("finished", "derrota")


def test_gato_removido_no_descanso_ainda_ganha_historico_da_run(content):
    save = new_game(content, Random(3))
    r = run_fixa_do_save(content, save, Random(3))
    r.choose_node("c1-batalha")
    vence(r)
    draftar(r)
    r.choose_node("c2-descanso")
    removido, mantido = r.cats[0].id, r.cats[1].id
    r.rest_remove(removido)
    r.abandon()
    close_run(content, save, r)
    assert get_cat(save, removido).history["runs"] == get_cat(save, mantido).history["runs"] == 1
    assert removido in save.deck  # a remocao vale so para a run


# ---------------------------------------------------------------- pular draft
def test_pular_o_draft_de_batalha_nao_da_carta_e_volta_ao_mapa(content):
    r = na_batalha(content)
    vence(r)
    assert r.can_skip_draft
    antes = r.deck_size()
    r.skip_draft()
    assert (r.status, r.layer, r.nodes_cleared, r.deck_size()) == ("map", 1, 1, antes)
    assert r.cards == TRUQUES and r.draft_options == [] and not r.can_skip_draft


def test_pular_o_primeiro_draft_de_uma_sequencia_abre_o_seguinte(content):
    c = copy.deepcopy(content)
    c.run["mapgen"]["elite_drafts"] = 2
    r = run_fixa(c, Random(1))
    for no in ("c1-batalha", "c2-batalha", "c3-batalha"):
        r.choose_node(no)
        vence(r)
        r.skip_draft()
    r.choose_node("c4-elite")
    vence(r)
    assert (r.draft_step, r.draft_total) == (1, 2)
    r.skip_draft()
    assert r.status == "draft" and r.draft_step == 2
    r.pick_draft(0)
    assert r.status == "collar" and len(r.cards) == 4 + 1
    r.pick_collar(0)
    assert r.status == "map" and r.layer == 4


def test_pular_o_draft_do_descanso_conta_o_no(content):
    r = no_descanso(content)
    antes = r.deck_size()
    r.rest_draft()
    r.skip_draft()
    assert (r.status, r.layer, r.nodes_cleared, r.deck_size()) == ("map", 2, 2, antes)


def test_pular_fora_do_draft_e_ilegal(content):
    r = run_fixa(content, Random(1))
    assert not r.can_skip_draft
    with pytest.raises(IllegalAction):
        r.skip_draft()


def test_pular_desligado_nos_dados_e_ilegal(content):
    c = copy.deepcopy(content)
    c.run["mapgen"]["draft_skip"] = False
    r = na_batalha(c)
    vence(r)
    assert not r.can_skip_draft
    with pytest.raises(IllegalAction):
        r.skip_draft()
    assert r.status == "draft"


# ---------------------------------------------------------------- simuladores
@pytest.mark.parametrize("jogar", [lambda c, rng, r: B.jogar_run(c, rng, r),
                                   lambda c, rng, r: E.jogar_run(r, rng, "aleatorio")],
                         ids=["balanceamento", "economia"])
@pytest.mark.parametrize("hp", [5, HP_MAX])
def test_simulador_termina_uma_run_parada_no_descanso(content, jogar, hp):
    r = no_descanso(content, hp=hp)
    jogar(content, Random(4), r)
    assert r.status == "finished" and r.result in ("vitoria", "derrota")


@pytest.mark.parametrize("modo", ["persistente", "cheio"])
def test_medicao_de_hp_persistente_e_deterministica_pela_seed(content, modo):
    from sim import hp_persistente as H
    a = H.jogar_run(content, 1, 0, "planejador", modo)
    assert a == H.jogar_run(content, 1, 0, "planejador", modo)
    if modo == "cheio" and a["hp_chefe"] is not None:
        assert a["hp_chefe"] in (HP_MAX, HP_MAX + 5)  # +5 com a Plaquinha de prata
