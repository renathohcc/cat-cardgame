"""Primeira Noite pelo core: ordem das cenas, estado salvo e retomado, revanche, roteiro do duelo 1,
premios iguais aos da Estreia, o vira-lata no deck e "Pular".

Fonte: docs/propostas/2026-12-27-especificacao-etapa-b.md e -contratos-etapa-b.md (API publica de
reports/B1-core.md). Os numeros esperados sao os da especificacao, nao os lidos de data/."""
from __future__ import annotations

import json
from random import Random

import pytest
from jsonschema import Draft202012Validator

from core import (close_run, has_pending_adoption, lesson_actions, new_game, new_run_from_save,
                  night_available, night_begin, night_create_duel, night_end, night_finish_duel,
                  night_pick_trick, night_player_cat, night_set_name, night_skip,
                  night_suggested_name, night_tricks, read_save, save_from_dict, save_to_dict,
                  write_save)
from core.types import Attack, EndTurn
from duel_helpers import load
from economia_helpers import SAVE_SCHEMA, sem_progressao
from noite_helpers import avancar_noite, jogar_duelo_da_noite, perder, vencer

TRUQUES = ["arranhao-certeiro", "lambida-curativa"]
SUGERIDOS = ["Paçoca", "Faísca", "Mingau", "Pipoca", "Chico", "Feijão"]


@pytest.fixture(scope="module")
def c():
    return load()


def jogo(c, seed: int = 1):
    return new_game(c, Random(seed))


def valido(save) -> None:
    assert list(Draft202012Validator(SAVE_SCHEMA).iter_errors(save_to_dict(save))) == []


def reabrir(c, save, tmp_path):
    p = tmp_path / "save.json"
    write_save(save, p)
    return read_save(p, c)


def cartas(side) -> list[str]:
    return [x.ref for x in [*side.hand, *side.deck]]


# ------------------------------------------------------------------ quem ve a noite
def test_jogo_novo_ve_a_noite(c):
    assert night_available(c, jogo(c))


def test_save_com_estreia_vencida_nunca_ve_a_noite(c):
    s = jogo(c)
    s.progress["estreia_vencida"] = True
    assert not night_available(c, s)


def test_depois_da_festa_a_noite_nao_volta(c):
    s = jogo(c)
    avancar_noite(c, s, "festa")
    assert night_available(c, s), "falta a cena 6"
    night_end(s)
    assert not night_available(c, s)
    valido(s)


def test_comecar_de_novo_devolve_o_estado_salvo(c):
    s = jogo(c)
    avancar_noite(c, s, "duelo-2")
    estado = night_begin(c, s)
    assert (estado.step, estado.duel) == ("duelo", 1)


# ------------------------------------------------------------------ cenas na ordem
def test_as_cenas_seguem_a_ordem_da_especificacao(c, tmp_path):
    s, rng, visto = jogo(c), Random(3), []
    night_begin(c, s)

    def anota():
        valido(s)
        st = s.first_night
        visto.append((st.step, st.duel if st.step == "duelo" else None))

    anota()
    night_set_name(c, s, "Paçoca")
    for _ in range(2):
        anota()
        vencer(c, s, rng)
        if s.first_night.step == "truque":
            anota()
            night_pick_trick(c, s, TRUQUES[0])
    anota()
    vencer(c, s, rng)
    anota()
    assert visto == [("nome", None), ("duelo", 0), ("truque", None), ("duelo", 1), ("duelo", 2),
                     ("festa", None)]


def test_os_tres_duelos_sao_tonho_tonho_e_pimenta_com_vida_6_8_10(c):
    s, rng, visto = jogo(c), Random(1), []
    avancar_noite(c, s, "duelo-1")
    for _ in range(3):
        nd = night_create_duel(c, s, rng)
        visto.append((nd.rival, nd.duel.sides["enemy"].leader_hp, nd.duel.turn_side))
        nd.duel.winner = "player"
        night_finish_duel(c, s, nd, rng)
        if s.first_night.step == "truque":
            night_pick_trick(c, s, TRUQUES[0])
    assert visto == [("tonho-sem-sorte", 6, "player"), ("tonho-sem-sorte", 8, "player"),
                     ("irmaos-pimenta", 10, "player")]


def test_so_os_dois_truques_da_especificacao_sao_oferecidos(c):
    assert [t.ref for t in night_tricks(c)] == TRUQUES


@pytest.mark.parametrize("invalido", ["petisco-surpresa", "nao-existe"])
def test_truque_fora_da_oferta_e_recusado(c, invalido):
    s = jogo(c)
    avancar_noite(c, s, "truque")
    with pytest.raises(Exception):
        night_pick_trick(c, s, invalido)
    assert s.first_night.step == "truque" and s.first_night.trick is None


# ------------------------------------------------------------------ o gato do jogador
def test_nome_sugerido_vem_da_lista_e_e_fixo_por_seed(c):
    nomes = {night_suggested_name(c, Random(seed)) for seed in range(100)}
    assert nomes <= set(SUGERIDOS) and len(nomes) > 1
    assert night_suggested_name(c, Random(9)) == night_suggested_name(c, Random(9))


def test_o_gato_nomeado_aparece_no_duelo_1_com_o_nome_dado(c):
    s = jogo(c)
    avancar_noite(c, s, "duelo-1", nome="Bisteca")
    me = night_create_duel(c, s, Random(1)).duel.sides["player"]
    gato = next(x for x in [*me.hand, *me.deck] if x.ref == "gato")
    assert gato.cat_name == "Bisteca" and night_player_cat(c, "Bisteca").name == "Bisteca"


# ------------------------------------------------------------------ baralhos
def test_no_duelo_1_o_jogador_tem_so_o_vira_lata_e_dois_gatos_sem_mania(c):
    s = jogo(c)
    avancar_noite(c, s, "duelo-1")
    me = night_create_duel(c, s, Random(1)).duel.sides["player"]
    assert len(cartas(me)) == 3 and "gato" in cartas(me)
    mania = {g["id"]: g["mania"] for g in c.night["time"]}
    assert all(mania.get(ref) is None for ref in cartas(me))


@pytest.mark.parametrize("truque", [0, 1], ids=TRUQUES)
@pytest.mark.parametrize("passo", ["duelo-2", "final"])
def test_o_truque_escolhido_entra_no_duelo_2_e_na_final(c, truque, passo):
    s = jogo(c)
    avancar_noite(c, s, passo, truque=truque)
    deck = cartas(night_create_duel(c, s, Random(1)).duel.sides["player"])
    assert len(deck) == 12 and TRUQUES[truque] in deck          # 8 gatos e 4 cartas
    assert sum(ref == "gato" or ref.startswith("noite-") for ref in deck) == 8


@pytest.mark.parametrize("seed", range(20))
def test_duelo_2_a_mao_inicial_traz_o_par_e_o_truque(c, seed):
    s = jogo(c, seed)
    avancar_noite(c, s, "duelo-2", seed=seed)
    mao = night_create_duel(c, s, Random(seed)).duel.sides["player"].hand
    refs = [x.ref for x in mao]
    siames = next(g["id"] for g in c.night["time"] if g["mania"] == "miado-das-tres")
    assert {"gato", siames, TRUQUES[0]} <= set(refs)


@pytest.mark.parametrize("passo,fixa", [("duelo-1", True), ("duelo-2", True), ("final", False)])
def test_ordem_das_cartas_fixa_nos_dois_primeiros_e_sorteada_na_final(c, passo, fixa):
    maos = set()
    for seed in range(12):
        s = jogo(c)
        avancar_noite(c, s, passo)
        duel = night_create_duel(c, s, Random(seed)).duel
        maos.add(tuple(x.ref for x in duel.sides["player"].hand))
    assert (len(maos) == 1) is fixa


# ------------------------------------------------------------------ roteiro do duelo 1
@pytest.mark.parametrize("seed", range(40))
def test_duelo_1_seguindo_as_licoes_vence_sempre_sem_o_rival_atacar_o_lider(c, seed):
    s = jogo(c, seed)
    avancar_noite(c, s, "duelo-1", seed=seed)
    nd = night_create_duel(c, s, Random(seed))
    vida = nd.duel.sides["player"].leader_hp
    cumpridas, do_rival = [], []

    def observar(lado, acao, night_duel):
        if lado == "enemy":
            do_rival.append(acao)
        else:
            cumpridas.append(acao)

    assert jogar_duelo_da_noite(c, nd, Random(seed), observar=observar) == "player"
    assert nd.duel.sides["player"].leader_hp == vida
    assert not [a for a in do_rival if isinstance(a, Attack) and a.target[0] == "leader"]
    assert any(isinstance(a, Attack) and a.target[0] == "leader" for a in cumpridas)


def test_cada_licao_do_duelo_1_pode_ser_cumprida_na_ordem(c):
    s = jogo(c)
    avancar_noite(c, s, "duelo-1")
    nd = night_create_duel(c, s, Random(1))
    pendentes = [x["id"] for x in nd.lessons]

    def observar(lado, acao, night_duel):
        if lado == "player" and pendentes:
            atual = next(x for x in night_duel.lessons if x["id"] == pendentes[0])
            if acao in lesson_actions(night_duel, atual):
                pendentes.pop(0)

    jogar_duelo_da_noite(c, nd, Random(1), observar=observar)
    assert pendentes == []


@pytest.mark.parametrize("truque", [0, 1], ids=TRUQUES)
def test_todas_as_licoes_do_duelo_2_sao_cumpriveis(c, truque):
    s = jogo(c)
    avancar_noite(c, s, "duelo-2", truque=truque)
    nd = night_create_duel(c, s, Random(1))
    pendentes = [x["id"] for x in nd.lessons]

    def observar(lado, acao, night_duel):
        if lado == "player" and pendentes:
            atual = next(x for x in night_duel.lessons if x["id"] == pendentes[0])
            if acao in lesson_actions(night_duel, atual, TRUQUES[truque]):
                pendentes.pop(0)

    jogar_duelo_da_noite(c, nd, Random(1), TRUQUES[truque], observar=observar)
    assert pendentes == []


# ------------------------------------------------------------------ revanche
def test_cada_derrota_na_final_soma_5_de_vida_e_a_noite_nao_termina(c, tmp_path):
    s, rng = jogo(c), Random(2)
    avancar_noite(c, s, "final")
    base = night_create_duel(c, s, rng).duel.sides["player"].leader_hp
    for derrotas in range(1, 4):
        r = perder(c, s, rng)
        assert not r.won and r.settlement is None
        s = reabrir(c, s, tmp_path)                       # a vida extra sobrevive a fechar o jogo
        assert (s.first_night.step, s.first_night.duel) == ("duelo", 2)
        nd = night_create_duel(c, s, rng)
        assert nd.duel.sides["player"].leader_hp == base + 5 * derrotas
        assert nd.duel.sides["enemy"].leader_hp == 10 and nd.duel.winner is None
    assert night_available(c, s) and not s.progress["estreia_vencida"]


@pytest.mark.parametrize("passo", ["duelo-1", "duelo-2"])
def test_derrota_antes_da_final_recomeca_o_duelo_sem_bonus(c, passo):
    s, rng = jogo(c), Random(2)
    avancar_noite(c, s, passo)
    nd = night_create_duel(c, s, rng)
    antes = (s.first_night.duel, nd.duel.sides["player"].leader_hp)
    perder(c, s, rng)
    assert (s.first_night.duel, night_create_duel(c, s, rng).duel.sides["player"].leader_hp) == antes


def test_derrotas_na_final_nao_contam_nos_outros_duelos(c):
    s, rng = jogo(c), Random(2)
    avancar_noite(c, s, "final")
    base = night_create_duel(c, s, rng).duel.sides["player"].leader_hp
    outro = jogo(c)
    avancar_noite(c, outro, "duelo-1")
    assert night_create_duel(c, outro, rng).duel.sides["player"].leader_hp == base


# ------------------------------------------------------------------ fechar e retomar
@pytest.mark.parametrize("passo", ["nome", "duelo-1", "truque", "duelo-2", "final", "festa"])
def test_fechar_o_jogo_volta_ao_mesmo_passo(c, tmp_path, passo):
    s = jogo(c)
    avancar_noite(c, s, passo, truque=1, nome="Bisteca")
    lido = reabrir(c, s, tmp_path)
    assert save_to_dict(lido) == save_to_dict(s)
    assert lido.first_night == s.first_night
    assert night_available(c, lido)
    valido(lido)


def test_retomar_no_meio_de_um_duelo_recomeca_o_duelo(c, tmp_path):
    s = jogo(c)
    avancar_noite(c, s, "duelo-2")
    nd = night_create_duel(c, s, Random(4))
    nd.duel.sides["enemy"].leader_hp = 1                  # duelo quase ganho, jogo fechado
    lido = reabrir(c, s, tmp_path)
    novo = night_create_duel(c, lido, Random(4))
    assert novo.duel.sides["enemy"].leader_hp == 8 and novo.duel.winner is None


def test_save_sem_o_campo_da_noite_continua_valido(c):
    d = save_to_dict(jogo(c))
    d.pop("first_night", None)
    s = save_from_dict(d, c)
    assert s.first_night is None and night_available(c, s)


def test_fechar_na_festa_nao_repete_os_premios(c, tmp_path):
    s = jogo(c)
    avancar_noite(c, s, "festa")
    lido = reabrir(c, s, tmp_path)
    antes = save_to_dict(lido)
    night_begin(c, lido)
    night_end(lido)
    depois = save_to_dict(lido)
    for chave in ("coins", "cats", "deck", "progress", "pending_adoption"):
        assert depois[chave] == antes[chave], chave


# ------------------------------------------------------------------ premios
def vencer_estreia(c, s):
    """Vence a Estreia antiga pela API da run: a referencia dos premios da noite."""
    run = new_run_from_save(c, s, Random(1), stage="estreia")
    ordem = {"batalha": 0, "descanso": 1, "elite": 2, "chefe": 3}
    for n in range(1, 10):
        if run.status == "finished":
            break
        run.choose_node(min(run.available_nodes(), key=lambda x: ordem[x["tipo"]])["id"])
        if run.status == "duel":
            d = run.start_duel(Random(n))
            d.winner = "player"
            run.finish_duel(d)
        elif run.status == "rest":
            run.rest_heal()
        while run.status in ("draft", "collar"):
            (run.pick_draft if run.status == "draft" else run.pick_collar)(0)
    assert (run.status, run.result) == ("finished", "vitoria")
    return close_run(c, s, run)


def test_vencer_a_noite_entrega_os_premios_da_estreia(c):
    antiga = jogo(c)
    esperado = vencer_estreia(c, antiga)
    s = jogo(c)
    avancar_noite(c, s, "final")
    r = vencer(c, s, Random(1))
    got = r.settlement
    assert r.won and got is not None
    assert s.progress["estreia_vencida"]
    assert got.milestones == esperado.milestones == ["vencer-estreia"]
    assert got.estreia_first_win and got.counted == esperado.counted
    assert s.coins == antiga.coins == got.coins, (s.coins, antiga.coins)
    assert s.progress["runs_completed"] == antiga.progress["runs_completed"]
    assert has_pending_adoption(s)


@pytest.mark.parametrize("passo", ["nome", "duelo-1", "truque", "duelo-2", "final"])
def test_pular_em_qualquer_cena_entrega_os_mesmos_premios(c, passo):
    vencida = jogo(c)
    avancar_noite(c, vencida, "festa", truque=0)
    s = jogo(c)
    avancar_noite(c, s, passo)
    r = night_skip(c, s, Random(1))
    assert r.settlement is not None and r.settlement.milestones == ["vencer-estreia"]
    assert s.coins == vencida.coins
    assert s.progress["estreia_vencida"] and has_pending_adoption(s)
    assert len(s.cats) == 12 and any(g.name in SUGERIDOS + ["Paçoca"] for g in s.cats)
    assert not night_available(c, s)
    valido(s)


# ------------------------------------------------------------------ o vira-lata na colecao
@pytest.mark.parametrize("seed", range(60))
def test_o_vira_lata_entra_no_deck_no_lugar_de_um_gato_inicial_sem_mania(c, seed):
    s = jogo(c, seed)
    antes = {g.id: g for g in s.cats}
    deck_antes = list(s.deck)
    avancar_noite(c, s, "festa", seed=seed, nome="Bisteca")
    novos = [g for g in s.cats if g.id not in antes]
    saiu = [antes[i] for i in antes if i not in {g.id for g in s.cats}]
    assert len(s.cats) == len(antes) and len(novos) == len(saiu) == 1
    gato, fora = novos[0], saiu[0]
    assert (gato.name, gato.breed, gato.iv_atk, gato.iv_hp, gato.nature, gato.sex.lower(),
            gato.stage) == ("Bisteca", "vira-lata", 2, 2, "calmo", "m", "adult")
    assert fora.mania is None
    # A preferencia e conferida entre os gatos do DECK (o contrato nao diz o que fazer quando o
    # unico vira-lata sem mania esta fora dele; ver reports/B5-testes.md).
    if any(antes[i].breed == "vira-lata" and antes[i].mania is None for i in deck_antes):
        assert fora.breed == "vira-lata"
    assert gato.id in s.deck and len(s.deck) == len(deck_antes) and len(set(s.deck)) == len(s.deck)
    assert fora.id not in s.deck
    valido(s)


# ------------------------------------------------------------------ save antigo nao perde gato
def arquivo_antigo(c, tmp_path, seed: int, v3: bool = False):
    """Save que ja existia no disco, lido do arquivo (v4 sem noite, ou v3 nunca jogado)."""
    p = tmp_path / "save.json"
    s = jogo(c, seed)
    if v3:
        d = sem_progressao(save_to_dict(s))
        d["schema_version"] = 3
        p.write_text(json.dumps(d), encoding="utf-8")
    else:
        write_save(s, p)
    return read_save(p, c)


def encerrar(c, s, como: str) -> None:
    if como == "pular":
        night_skip(c, s, Random(1))
    else:
        avancar_noite(c, s, "festa", nome="Bisteca")
        night_end(s)


def conferir_ninguem_saiu(s, antes: dict, deck_antes: list) -> None:
    novos = [g for g in s.cats if g.id not in antes]
    assert len(s.cats) == len(antes) + 1 and len(novos) == 1
    assert {g.id for g in s.cats} >= set(antes), "um gato sumiu da colecao"
    saiu = [i for i in deck_antes if i not in s.deck]
    assert len(saiu) == 1 and saiu[0] in antes and antes[saiu[0]].mania is None
    assert novos[0].id in s.deck and len(s.deck) == len(deck_antes) == len(set(s.deck))
    valido(s)


@pytest.mark.parametrize("v3", [False, True], ids=["v4", "v3"])
@pytest.mark.parametrize("como", ["vencer", "pular"])
@pytest.mark.parametrize("seed", [1, 15, 20, 26])
def test_save_antigo_lido_do_arquivo_fica_com_13_gatos(c, tmp_path, seed, como, v3):
    s = arquivo_antigo(c, tmp_path, seed, v3)
    antes, deck = {g.id: g for g in s.cats}, list(s.deck)
    encerrar(c, s, como)
    conferir_ninguem_saiu(s, antes, deck)
    lido = reabrir(c, s, tmp_path)
    assert [g.id for g in lido.cats] == [g.id for g in s.cats]


@pytest.mark.parametrize("como", ["vencer", "pular"])
def test_save_antigo_com_a_noite_interrompida_continua_sem_perder_gato(c, tmp_path, como):
    s = arquivo_antigo(c, tmp_path, 3)
    antes, deck = {g.id: g for g in s.cats}, list(s.deck)
    avancar_noite(c, s, "duelo-2")
    s = reabrir(c, s, tmp_path)
    if como == "pular":
        night_skip(c, s, Random(1))
    else:
        rng = Random(2)
        vencer(c, s, rng)
        vencer(c, s, rng)
    conferir_ninguem_saiu(s, antes, deck)


@pytest.mark.parametrize("como", ["vencer", "pular"])
def test_novo_jogo_fechado_no_meio_da_noite_continua_com_12(c, tmp_path, como):
    s = jogo(c, 3)
    avancar_noite(c, s, "duelo-2")
    s = reabrir(c, s, tmp_path)
    if como == "pular":
        night_skip(c, s, Random(1))
    else:
        rng = Random(2)
        vencer(c, s, rng)
        vencer(c, s, rng)
    assert len(s.cats) == 12
    valido(s)
