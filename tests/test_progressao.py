"""Progressao do criador iniciante (E1.9).

Fonte: docs/propostas/2026-12-25-especificacao-progressao.md e -contratos-progressao.md; API de
reports/E1.9-core.md, ja com os ajustes da secao 8 da especificacao. Casos `[interpretacao N]` seguem a lista do E1.9-core (a confirmar pelo
Renatho). Os numeros esperados sao os da especificacao, nao os lidos de data/."""
from __future__ import annotations

import copy
import json
from dataclasses import replace
from random import Random

import pytest
from jsonschema import Draft202012Validator

from core import (Run, advance_after_run, available_stages, breed_unlocked, buy_hp_upgrade,
                  can_breed, can_buy_hp_upgrade, can_start_breed, close_run, default_stage,
                  milestones_status, new_game, new_run, new_run_from_save, next_hp_upgrade,
                  read_save, run_hp, save_from_dict, save_to_dict, set_deck, start_breed, tutorial_texts,
                  unlocked, write_save)
from core.types import IllegalAction
from economia_helpers import SAVE_SCHEMA, build, cid, content as _content, liberado, sem_progressao

VALIDATOR = Draft202012Validator(SAVE_SCHEMA)

TRUQUES_INICIAIS = {"arranhao-certeiro", "lambida-curativa"}
EFEITOS_INICIAIS = {"arranhao-certeiro", "lambida-curativa", "soneca-no-sol", "farejar-a-despensa"}
ESPIRITOS_INICIAIS = {"sombra-miuda", "velha-dos-novelos", "soneca-ancestral", "guardiao-bigodudo"}
COLEIRAS_INICIAIS = {"tachinhas", "lacinho", "antipulgas"}
DESBLOQUEIOS = {  # secao 3 + contratos
    "vencer-estreia": {},
    "primeira-elite": {"collars": {"peitoral"}, "specials": {"trovao-amarelo", "pelo-de-aco"}},
    "camada-5": {"tricks": {"rugido-de-guerra"},
                 "effects": {"rugido-de-guerra", "cochilo-revigorante"}},
    "primeira-ninhada": {"collars": {"guizo"}},
    "chegar-a-chefe": {"tricks": {"petisco-surpresa"}, "collars": {"plaquinha-de-prata"},
                       "effects": {"petisco-surpresa", "bote-no-lider"}},
    "seis-runs": {"collars": {"cone-da-vergonha", "coleira-neon"},
                  "specials": {"mestre-das-garras", "gata-das-brasas"}},
}
MELHORIAS = [(1, 28, 6), (2, 32, 10), (3, 36, 15), (4, 40, 20), (5, 44, 25)]
LIDERES_ESTREIA = {"tonho-sem-sorte": 10, "irmaos-pimenta": 10}
LIDERES_LIGA = {"tonho-sem-sorte": 16, "irmaos-pimenta": 16, "berenice-da-matilha": 22,
                "madame-fifi-pelucia": 25}


@pytest.fixture(scope="module")
def c():
    return _content()


# ------------------------------------------------------------ apoio
def veterano_build(c, **progress):
    s = build(c, 16, breeds_n=3)
    s.progress.update(progress)
    return s


def vence(run, seed: int = 1, winner: str = "player"):
    d = run.start_duel(Random(seed))
    d.winner = winner
    run.finish_duel(d)


def resolve(run):
    """Draft e coleira, se houver, pegando a primeira opcao."""
    while run.status in ("draft", "collar"):
        if run.status == "draft":
            run.pick_draft(0)
        else:
            run.pick_collar(0)


def camadas(run):
    return run.map_layers()


def anda(run, ate: int, preferir=("batalha", "descanso", "elite", "chefe")):
    """Vence (ou cura) as camadas 1..ate-1 e entra num no da camada `ate` (base 1)."""
    ordem = {t: i for i, t in enumerate(preferir)}
    for n in range(1, ate + 1):
        no = min(run.available_nodes(), key=lambda x: ordem[x["tipo"]])
        run.choose_node(no["id"])
        if n == ate:
            return no
        if run.status == "duel":
            vence(run, n)
        elif run.status == "rest":
            run.rest_heal()
        resolve(run)


def termina(c, save, run, result="derrota"):
    if run.status != "finished":
        run.abandon()
    return close_run(c, save, run)


def vence_estreia(c, save, seed: int = 1):
    run = new_run_from_save(c, save, Random(seed), stage="estreia")
    anda(run, 3)
    vence(run)
    resolve(run)
    assert (run.status, run.result) == ("finished", "vitoria")
    return run, close_run(c, save, run)


def ids_pools(c, progress) -> dict[str, set]:
    return {k: set(v) for k, v in unlocked(c, progress).items()}


# ====================================================================== gatos iniciais
def test_jogo_novo_tem_12_gatos_com_iv_1_ou_2(c):
    ivs = set()
    for seed in range(200):
        s = new_game(c, Random(seed))
        assert len(s.cats) == 12 and len(s.deck) == 8
        ivs |= {g.iv_atk for g in s.cats} | {g.iv_hp for g in s.cats}
    assert ivs == {1, 2}


def test_jogo_novo_tem_exatamente_4_gatos_com_mania_e_ao_menos_um_no_deck(c):
    for seed in range(200):
        s = new_game(c, Random(seed))
        com = [g for g in s.cats if g.mania is not None]
        assert len(com) == 4
        assert any(g.id in s.deck for g in com)       # [core] necessario para o tutorial


def test_jogo_novo_comeca_sem_estreia_melhorias_nem_marcos(c):
    p = new_game(c, Random(1)).progress
    assert (p["estreia_vencida"], p["hp_level"], p["milestones"], p["runs_completed"]) == (False, 0, [], 0)


# ====================================================================== antes da Estreia
def test_antes_da_estreia_so_existe_a_estreia(c):
    s = new_game(c, Random(1))
    assert list(available_stages(c, s.progress)) == ["estreia"]
    assert default_stage(c, s.progress) == "estreia"
    assert new_run_from_save(c, s, Random(1)).stage == "estreia"
    with pytest.raises(IllegalAction):
        new_run_from_save(c, s, Random(1), stage="liga")


def test_antes_da_estreia_o_breed_e_bloqueado(c):
    s = build(c, 16)
    s.progress["estreia_vencida"] = False
    assert breed_unlocked(c, s) is False
    for fn in (can_breed, can_start_breed):
        ok, motivo = fn(c, s, cid(1), cid(2))
        assert not ok and "Estreia" in motivo
    with pytest.raises(IllegalAction):
        start_breed(c, s, cid(1), cid(2))
    with pytest.raises(IllegalAction):
        start_breed(c, s, cid(1), cid(2), enforce_limits=False)
    assert s.breeding == []


def test_antes_da_estreia_as_melhorias_sao_bloqueadas(c):
    s = new_game(c, Random(1))
    s.coins = 999
    ok, motivo = can_buy_hp_upgrade(c, s)
    assert not ok and motivo
    with pytest.raises(IllegalAction):
        buy_hp_upgrade(c, s)
    assert s.coins == 999 and s.progress["hp_level"] == 0


def test_depois_da_estreia_o_breed_abre(c):
    s = build(c, 16)
    assert breed_unlocked(c, s) and can_breed(c, s, cid(1), cid(2)) == (True, "")


# ====================================================================== melhorias de HP
@pytest.mark.parametrize("nivel,hp,preco", MELHORIAS)
def test_melhoria_custa_o_preco_e_da_o_hp_da_tabela(c, nivel, hp, preco):
    s = veterano_build(c, hp_level=nivel - 1)
    assert next_hp_upgrade(c, s) == {"level": nivel, "hp": hp, "price": preco}
    s.coins = preco - 1
    assert can_buy_hp_upgrade(c, s)[0] is False
    with pytest.raises(IllegalAction):
        buy_hp_upgrade(c, s)
    assert s.coins == preco - 1
    s.coins = preco
    buy_hp_upgrade(c, s)
    assert s.coins == 0 and s.progress["hp_level"] == nivel
    assert run_hp(c, s.progress) == hp
    run = new_run_from_save(c, s, Random(1))
    assert (run.leader_hp, run.leader_hp_max) == (hp, hp)


def test_sem_melhoria_o_lider_tem_20_na_estreia_e_na_liga(c):
    for stage in ("estreia", "liga"):
        r = new_run_from_save(c, veterano_build(c), Random(1), stage=stage)
        assert (r.leader_hp, r.leader_hp_max) == (20, 20)


def test_nao_ha_melhoria_alem_do_nivel_5(c):
    s = veterano_build(c, hp_level=5)
    s.coins = 999
    assert next_hp_upgrade(c, s) is None and can_buy_hp_upgrade(c, s)[0] is False
    with pytest.raises(IllegalAction):
        buy_hp_upgrade(c, s)
    assert s.coins == 999


def test_descanso_cura_8(c):
    for seed in range(60):
        r = new_run_from_save(c, veterano_build(c), Random(seed), stage="estreia")
        r.choose_node(r.available_nodes()[0]["id"])
        d = r.start_duel(Random(1))
        d.sides["player"].leader_hp = 5
        d.winner = "player"
        r.finish_duel(d)
        resolve(r)
        rest = [n for n in r.available_nodes() if n["tipo"] == "descanso"]
        if rest:
            r.choose_node(rest[0]["id"])
            r.rest_heal()
            assert r.leader_hp == 13
            return
    pytest.fail("nenhuma seed deu descanso na camada 2 da Estreia")


# ====================================================================== pools
def test_pools_iniciais(c):
    p = new_game(c, Random(1)).progress
    assert ids_pools(c, p) == {"tricks": TRUQUES_INICIAIS, "effects": EFEITOS_INICIAIS,
                               "specials": ESPIRITOS_INICIAIS, "collars": COLEIRAS_INICIAIS}


@pytest.mark.parametrize("marco", sorted(DESBLOQUEIOS))
def test_cada_marco_libera_exatamente_o_que_a_especificacao_diz(c, marco):
    base = new_game(c, Random(1)).progress
    com = {**base, "milestones": [marco]}
    antes, depois = ids_pools(c, base), ids_pools(c, com)
    for tipo in antes:
        assert depois[tipo] - antes[tipo] == DESBLOQUEIOS[marco].get(tipo, set()), tipo
        assert antes[tipo] <= depois[tipo]


def test_todos_os_marcos_liberam_o_conteudo_inteiro(c):
    p = {**new_game(c, Random(1)).progress, "milestones": list(DESBLOQUEIOS)}
    pools = ids_pools(c, p)
    assert pools["specials"] == set(c.specials) and pools["collars"] == set(c.collars)
    assert pools["effects"] == set(c.effects) and len(pools["tricks"]) == 4


def test_deck_inicial_da_run_e_8_gatos_mais_2_truques(c):
    s = new_game(c, Random(1))
    r = new_run_from_save(c, s, Random(2))
    assert len(r.cats) == 8 and set(r.cards) == TRUQUES_INICIAIS and r.deck_size() == 10


def test_draft_de_run_iniciante_so_oferece_os_4_efeitos_e_4_espiritos_iniciais(c):
    permitido = EFEITOS_INICIAIS | ESPIRITOS_INICIAIS
    visto = set()
    for seed in range(120):
        r = new_run_from_save(c, veterano_build(c), Random(seed), stage="liga")
        anda(r, 1)
        vence(r)
        assert r.status == "draft"
        visto |= set(r.draft_options)
    assert visto == permitido


def test_coleiras_de_elite_de_run_sem_marcos_sao_so_as_3_iniciais(c):
    visto = set()
    for seed in range(120):
        r = new_run_from_save(c, veterano_build(c), Random(seed), stage="liga")
        for n in range(1, 8):
            no = min(r.available_nodes(), key=lambda x: x["tipo"] != "elite")
            r.choose_node(no["id"])
            if r.status == "duel":
                vence(r, n)
            elif r.status == "rest":
                r.rest_heal()
            while r.status == "draft":
                r.pick_draft(0)
            if r.status == "collar":
                visto |= set(r.collar_options)
                break
    assert visto == COLEIRAS_INICIAIS


# ====================================================================== Estreia
def test_estreia_tem_3_camadas_sem_elite_com_tonho_e_irmaos_na_final(c):
    for seed in range(100):
        r = new_run_from_save(c, veterano_build(c), Random(seed), stage="estreia")
        m = camadas(r)
        assert len(m) == 3
        assert [(n["tipo"], n["inimigo"]) for n in m[0]["nodes"]] == [("batalha", "tonho-sem-sorte")]
        assert sorted(n["tipo"] for n in m[1]["nodes"]) == ["batalha", "descanso"]   # [interpretacao 1]
        assert {n["inimigo"] for n in m[1]["nodes"]} <= {"tonho-sem-sorte", None}
        assert [(n["tipo"], n["inimigo"]) for n in m[2]["nodes"]] == [("chefe", "irmaos-pimenta")]


@pytest.mark.parametrize("stage,lideres", [("estreia", LIDERES_ESTREIA), ("liga", LIDERES_LIGA)])
def test_hp_do_lider_inimigo_depende_do_estagio(c, stage, lideres):
    vistos = set()
    for seed in range(12):
        r = new_run_from_save(c, veterano_build(c), Random(seed), stage=stage)
        ordem = ("elite", "batalha", "descanso", "chefe")
        for n in range(1, len(camadas(r)) + 1):
            no = min(r.available_nodes(), key=lambda x: ordem.index(x["tipo"]))
            r.choose_node(no["id"])
            if r.status == "duel":
                d = r.start_duel(Random(n))
                assert d.sides["enemy"].leader_hp == lideres[no["inimigo"]], no
                vistos.add(no["inimigo"])
                d.winner = "player"
                r.finish_duel(d)
            else:
                r.rest_heal()
            resolve(r)
    assert vistos == set(lideres)


def test_primeira_vitoria_na_estreia_libera_liga_breed_e_melhorias(c):
    s = new_game(c, Random(1))
    _, resumo = vence_estreia(c, s)
    assert resumo.stage == "estreia" and resumo.estreia_first_win
    assert "vencer-estreia" in resumo.milestones
    assert s.progress["estreia_vencida"] is True
    assert list(available_stages(c, s.progress)) == ["estreia", "liga"]
    assert default_stage(c, s.progress) == "liga"
    assert breed_unlocked(c, s)


def test_final_da_estreia_paga_como_batalha_sem_bonus_prestigio_nem_liga(c):
    s = new_game(c, Random(1))
    run, resumo = vence_estreia(c, s)
    nos_de_batalha = run.nodes_cleared
    assert resumo.coins == s.coins == 2 * nos_de_batalha
    assert not resumo.first_league_win and not resumo.league_cleared
    assert s.first_league_win_claimed is False and s.prestige == 1
    assert s.progress["leagues_cleared"] == 0
    assert not {"primeira-elite", "camada-5", "chegar-a-chefe"} & set(s.progress["milestones"])
    jogaram = [g for g in s.cats if g.id in s.deck]
    assert all(g.history["runs"] == 1 and g.history["duels_won"] == nos_de_batalha for g in jogaram)
    assert all(g.history["bosses_defeated"] == 0 for g in s.cats)     # [interpretacao 3]


def test_estreia_rejogada_nao_desbloqueia_de_novo(c):
    s = new_game(c, Random(1))
    vence_estreia(c, s, 1)
    marcos = list(s.progress["milestones"])
    _, resumo = vence_estreia(c, s, 2)
    assert not resumo.estreia_first_win and list(resumo.milestones) == []
    assert s.progress["milestones"] == marcos and s.prestige == 1


def test_perder_na_estreia_nao_libera_a_liga(c):
    s = new_game(c, Random(1))
    r = new_run_from_save(c, s, Random(1))
    anda(r, 3)
    vence(r, winner="enemy")
    resumo = close_run(c, s, r)
    assert r.result == "derrota" and not resumo.estreia_first_win
    assert not s.progress["estreia_vencida"] and list(available_stages(c, s.progress)) == ["estreia"]


# ====================================================================== marcos
def test_vencer_uma_elite_libera_peitoral_e_2_espiritos_so_na_run_seguinte(c):
    s = veterano_build(c)
    r = new_run_from_save(c, s, Random(3))
    for n in range(1, 8):
        no = min(r.available_nodes(), key=lambda x: x["tipo"] != "elite")
        r.choose_node(no["id"])
        if r.status == "duel":
            vence(r, n)
        elif r.status == "rest":
            r.rest_heal()
        if no["tipo"] == "elite":
            assert set(r.pools["collars"]) == COLEIRAS_INICIAIS     # vale a partir da proxima
            break
        resolve(r)
    resumo = termina(c, s, r)
    assert "primeira-elite" in resumo.milestones
    prox = new_run_from_save(c, s, Random(4))
    assert "peitoral" in prox.pools["collars"] and "trovao-amarelo" in prox.pools["specials"]


@pytest.mark.parametrize("camada,libera", [(4, False), (5, True)])
def test_marco_da_camada_5(c, camada, libera):
    s = veterano_build(c)
    r = new_run_from_save(c, s, Random(2))
    anda(r, camada)
    resumo = termina(c, s, r)
    assert ("camada-5" in resumo.milestones) is libera


def test_chegar_a_chefe_conta_mesmo_perdendo(c):
    s = veterano_build(c)
    r = new_run_from_save(c, s, Random(2))
    no = anda(r, 8)
    assert no["tipo"] == "chefe"
    vence(r, winner="enemy")
    resumo = close_run(c, s, r)
    assert r.result == "derrota" and "chegar-a-chefe" in resumo.milestones
    prox = new_run_from_save(c, s, Random(3))
    assert "petisco-surpresa" in prox.cards and "plaquinha-de-prata" in prox.pools["collars"]


def test_perder_antes_da_chefe_nao_da_o_marco_da_chefe(c):
    s = veterano_build(c)
    r = new_run_from_save(c, s, Random(2))
    anda(r, 6)
    assert "chegar-a-chefe" not in termina(c, s, r).milestones


def test_primeira_ninhada_libera_o_guizo_uma_unica_vez(c):
    s = veterano_build(c)
    start_breed(c, s, cid(1), cid(2))
    s.breeding[0]["runs_left"] = 1
    out = advance_after_run(c, s, Random(1), 1)
    assert out.born and "primeira-ninhada" in out.milestones
    assert "guizo" in unlocked(c, s.progress)["collars"]
    start_breed(c, s, cid(3), cid(4))
    s.breeding[0]["runs_left"] = 1
    out = advance_after_run(c, s, Random(2), 1)
    assert out.born and "primeira-ninhada" not in out.milestones
    assert s.progress["milestones"].count("primeira-ninhada") == 1


def test_sexta_run_concluida_libera_cone_neon_e_2_espiritos(c):
    s = veterano_build(c)
    for i in range(1, 7):
        r = new_run_from_save(c, s, Random(i))
        anda(r, 1)
        vence(r)
        resolve(r)
        resumo = termina(c, s, r)
        assert s.progress["runs_completed"] == i
        assert ("seis-runs" in resumo.milestones) is (i == 6)


def test_run_sem_no_vencido_nao_conta_para_as_6_runs(c):
    """[interpretacao 4]"""
    s = veterano_build(c, runs_completed=5)
    r = new_run_from_save(c, s, Random(1))
    r.abandon()
    assert "seis-runs" not in close_run(c, s, r).milestones
    assert s.progress["runs_completed"] == 5


def test_run_da_estreia_nao_conta_para_as_6_runs(c):
    s = veterano_build(c, runs_completed=5)
    _, resumo = vence_estreia(c, s)
    assert "seis-runs" not in resumo.milestones
    assert s.progress["runs_completed"] == 5
    assert s.lifetime["runs_completed"] == 1            # o historico geral continua contando


def test_situacao_dos_marcos_reflete_o_save(c):
    s = veterano_build(c, milestones=["camada-5"])
    status = {m["id"]: m["reached"] for m in milestones_status(c, s)}
    assert set(status) == set(DESBLOQUEIOS)
    assert [k for k, v in status.items() if v] == ["camada-5"]


# ====================================================================== run guardada
def test_run_guardada_e_relida_preserva_estagio_tutorial_e_pools(c):
    s = new_game(c, Random(1))
    r = new_run_from_save(c, s, Random(2), tutorial=True)
    volta = Run.from_dict(c, json.loads(json.dumps(r.to_dict())))
    assert (volta.stage, volta.tutorial) == ("estreia", True)
    assert volta.to_dict() == r.to_dict() and volta.pools == r.pools


# ====================================================================== tutorial
def test_tutorial_so_existe_na_estreia(c):
    with pytest.raises(IllegalAction):
        new_run_from_save(c, veterano_build(c), Random(1), stage="liga", tutorial=True)


def test_tutorial_nao_forca_batalha_na_camada_2(c):
    for seed in range(100):
        s = new_game(c, Random(seed))
        r = new_run_from_save(c, s, Random(seed), tutorial=True)
        assert sorted(n["tipo"] for n in camadas(r)[1]["nodes"]) == ["batalha", "descanso"]


def segundo_duelo(c, run, caminho: str, seed: int):
    """Vence o 1o duelo, passa a camada 2 pelo `caminho` e comeca o 2o duelo (a final, se descansou)."""
    anda(run, 1)
    vence(run)
    resolve(run)
    no = next(n for n in run.available_nodes() if n["tipo"] == caminho)
    run.choose_node(no["id"])
    if caminho == "descanso":
        run.rest_heal()
        run.choose_node(run.available_nodes()[0]["id"])
        assert run.node["tipo"] == "chefe"
    return run.start_duel(Random(seed))


@pytest.mark.parametrize("caminho", ["batalha", "descanso"])
def test_tutorial_segundo_duelo_tem_gato_com_mania_na_mao(c, caminho):
    for seed in range(100):
        s = new_game(c, Random(seed))
        r = new_run_from_save(c, s, Random(seed), tutorial=True)
        d = segundo_duelo(c, r, caminho, 1000 + seed)
        mao = d.sides["player"].hand
        assert any(k.kind == "cat" and k.mania for k in mao), seed
        assert len(mao) + len(d.sides["player"].deck) == r.deck_size()


@pytest.mark.parametrize("caminho", ["batalha", "descanso"])
def test_tutorial_empresta_um_gato_com_mania_se_o_deck_nao_tem_nenhum(c, caminho):
    for seed in range(40):
        s = new_game(c, Random(seed))
        set_deck(c, s, [g.id for g in s.cats if g.mania is None][:8])
        deck_salvo = list(s.deck)
        r = new_run_from_save(c, s, Random(seed), tutorial=True)
        d = segundo_duelo(c, r, caminho, seed)
        mao = [k for k in d.sides["player"].hand if k.kind == "cat" and k.mania]
        assert mao, seed
        emprestado = next(g for g in s.cats if g.id == mao[0].ref)     # vem da colecao
        assert emprestado.id not in deck_salvo and emprestado.mania == mao[0].mania
        # so naquele duelo: a run e o save nao mudam
        assert [g.id for g in r.cats] == deck_salvo == s.deck
        assert len(d.sides["player"].hand) + len(d.sides["player"].deck) == r.deck_size()
        d.winner = "player"
        r.finish_duel(d)
        assert [g.id for g in r.cats] == deck_salvo


def test_sem_tutorial_o_deck_sem_mania_fica_sem_mania(c):
    s = new_game(c, Random(3))
    set_deck(c, s, [g.id for g in s.cats if g.mania is None][:8])
    r = new_run_from_save(c, s, Random(3))
    d = segundo_duelo(c, r, "batalha", 3)
    lado = d.sides["player"]
    assert not any(k.kind == "cat" and k.mania for k in lado.hand + lado.deck)


# ====================================================================== HP proprio da Estreia
def com_hp_da_estreia(c, hp: int):
    prog = copy.deepcopy(c.progression)
    prog["estreia"]["run_hp"] = hp
    return replace(c, progression=prog)


@pytest.mark.parametrize("nivel,esperado", [(0, 32), (1, 32), (2, 32), (3, 36), (5, 44)])
def test_hp_na_estreia_e_o_maior_entre_o_dela_e_o_das_melhorias(c, nivel, esperado):
    c2 = com_hp_da_estreia(c, 32)
    s = veterano_build(c2, hp_level=nivel)
    liga = [20, 28, 32, 36, 40, 44][nivel]
    assert run_hp(c2, s.progress, "estreia") == esperado
    assert run_hp(c2, s.progress, "liga") == run_hp(c2, s.progress) == liga
    for stage, hp in (("estreia", esperado), ("liga", liga)):
        r = new_run_from_save(c2, s, Random(1), stage=stage)
        assert (r.leader_hp, r.leader_hp_max) == (hp, hp)


def test_sem_hp_proprio_a_estreia_usa_o_hp_normal(c):
    sem = copy.deepcopy(c.progression)
    sem["estreia"].pop("run_hp", None)
    c2 = replace(c, progression=sem)
    s = veterano_build(c2)
    assert run_hp(c2, s.progress, "estreia") == 20


def test_textos_do_tutorial_cobrem_os_dois_duelos_e_as_quatro_frases(c):
    t = tutorial_texts(c)
    assert set(t["duelo_1"]) == {"energia", "jogar_gato", "atacar"}
    assert set(t["duelo_2"]) == {"vizinhanca", "manias"}
    assert all(isinstance(t[k], str) and t[k] for k in ("mapa", "draft", "adocao", "breed"))


# ====================================================================== save v4 e migracao
def test_save_v4_grava_e_rele_o_progresso(c, tmp_path):
    s = liberado(new_game(c, Random(1)))
    s.progress.update(hp_level=3, milestones=["vencer-estreia", "camada-5"], runs_completed=4)
    p = tmp_path / "save.json"
    write_save(s, p)
    d = json.loads(p.read_text("utf-8"))
    assert d["schema_version"] == 4 and list(VALIDATOR.iter_errors(d)) == []
    lido = read_save(p, c)
    assert lido.progress == s.progress and lido.migrated_from is None


@pytest.mark.parametrize("campo,valor", [("hp_level", 6), ("hp_level", -1), ("runs_completed", -1),
                                         ("estreia_vencida", "sim"), ("milestones", "camada-5")])
def test_save_v4_com_progresso_invalido_e_recusado(c, campo, valor):
    d = save_to_dict(new_game(c, Random(1)))
    d["progress"][campo] = valor
    with pytest.raises(ValueError):
        save_from_dict(d, c)


def _v3(c, jogado: bool) -> dict:
    s = new_game(c, Random(5))
    if jogado:
        s.lifetime["runs_completed"] = 2
    s.coins = 11
    d = sem_progressao(save_to_dict(s))
    d["schema_version"] = 3
    return d


@pytest.mark.parametrize("jogado", [True, False], ids=["ja_jogou", "nunca_jogou"])
def test_migracao_v3_para_v4(c, jogado):
    antigo = _v3(c, jogado)
    s = save_from_dict(copy.deepcopy(antigo), c)
    novo = save_to_dict(s)
    assert s.migrated_from == 3 and novo["schema_version"] == 4
    assert list(VALIDATOR.iter_errors(novo)) == []
    assert novo["cats"] == antigo["cats"] and novo["deck"] == antigo["deck"]
    assert novo["coins"] == 11
    assert s.progress["estreia_vencida"] is jogado
    assert s.progress["hp_level"] == 0
    assert s.progress["milestones"] == (["vencer-estreia"] if jogado else [])
    assert s.progress["runs_completed"] == (2 if jogado else 0)


def _gato_nascido(d):
    d["cats"][0].update(generation=2, parents=[d["cats"][1]["id"], d["cats"][2]["id"]])


PROVAS = {
    "so uma run": (lambda d: d["lifetime"].update(runs_completed=1), {"vencer-estreia"}),
    "ninhada": (_gato_nascido, {"vencer-estreia", "primeira-ninhada"}),
    "liga vencida": (lambda d: d["progress"].update(leagues_cleared=1),
                     {"vencer-estreia", "chegar-a-chefe", "camada-5"}),
    "bonus da liga": (lambda d: d.update(first_league_win_claimed=True),
                      {"vencer-estreia", "chegar-a-chefe", "camada-5"}),
    "chefe no historico": (lambda d: d["cats"][0]["history"].update(runs=1, bosses_defeated=1),
                           {"vencer-estreia", "chegar-a-chefe", "camada-5"}),
    "4 nos": (lambda d: d["progress"].update(best_distance=4), {"vencer-estreia"}),
    "5 nos": (lambda d: d["progress"].update(best_distance=5), {"vencer-estreia", "camada-5"}),
    "5 runs": (lambda d: d["lifetime"].update(runs_completed=5), {"vencer-estreia"}),
    "6 runs": (lambda d: d["lifetime"].update(runs_completed=6), {"vencer-estreia", "seis-runs"}),
}


@pytest.mark.parametrize("prova", sorted(PROVAS))
def test_migracao_concede_so_os_marcos_que_o_save_comprova(c, prova):
    marca, esperado = PROVAS[prova]
    d = _v3(c, False)
    marca(d)
    s = save_from_dict(d, c)
    assert set(s.progress["milestones"]) == esperado          # elite nunca: o save nao registra
    assert len(s.progress["milestones"]) == len(esperado)
    assert s.progress["estreia_vencida"] is True
    assert ids_pools(c, s.progress)["collars"] >= COLEIRAS_INICIAIS


def test_save_ja_v4_nao_recebe_marcos_de_novo(c):
    d = save_to_dict(liberado(new_game(c, Random(1))))
    d["progress"]["leagues_cleared"] = 1
    assert save_from_dict(d, c).progress["milestones"] == []


def test_migracao_v3_reconhece_historico_nos_gatos_como_ja_jogado(c):
    d = _v3(c, False)
    d["cats"][0]["history"]["runs"] = 1
    assert save_from_dict(d, c).progress["estreia_vencida"] is True


def test_gravar_sobre_v3_guarda_save_v3_bak_identico(c, tmp_path):
    p = tmp_path / "save.json"
    p.write_text(json.dumps(_v3(c, True)), encoding="utf-8")
    original = p.read_bytes()
    write_save(read_save(p, c), p)
    assert (tmp_path / "save.v3.bak").read_bytes() == original
    assert read_save(p, c).migrated_from is None
