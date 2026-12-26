"""Mapa sorteado (E1.4), muitas seeds.

Fonte: especificacao 2026-12-24, secao 7, e secao 6 (recompensas); API de reports/E1.4-core.md.
"""
from __future__ import annotations

import json
from random import Random

import pytest

from core import Run, generate_map, new_run
from duel_helpers import load

SEEDS = 3000


@pytest.fixture(scope="module")
def content():
    return load()


@pytest.fixture(scope="module")
def mapas(content):
    gen = content.run["mapgen"]
    return [generate_map(gen, Random(s)) for s in range(SEEDS)]


def nos(mapa):
    return [n for camada in mapa for n in camada["nodes"]]


def test_8_camadas_primeira_batalha_penultima_descanso_ultima_chefe(mapas):
    for s, m in enumerate(mapas):
        assert len(m) == 8, s
        assert [n["tipo"] for n in m[0]["nodes"]] == ["batalha"], s
        assert [n["tipo"] for n in m[6]["nodes"]] == ["descanso"], s
        assert [n["tipo"] for n in m[7]["nodes"]] == ["chefe"], s


def test_camadas_do_meio_tem_2_ou_3_nos(mapas):
    larguras = set()
    for s, m in enumerate(mapas):
        for camada in m[1:6]:
            assert len(camada["nodes"]) in (2, 3), s
            larguras.add(len(camada["nodes"]))
    assert larguras == {2, 3}


def test_cada_no_liga_a_1_ou_2_nos_da_camada_seguinte(mapas):
    for s, m in enumerate(mapas):
        for atual, prox in zip(m, m[1:]):
            ids = [n["id"] for n in prox["nodes"]]
            for n in atual["nodes"]:
                assert 1 <= len(n["next"]) <= 2 and len(set(n["next"])) == len(n["next"]), (s, n)
                assert set(n["next"]) <= set(ids), (s, n)
        assert all(not n["next"] for n in m[-1]["nodes"]), s


def test_nenhuma_linha_cruza_outra(mapas):
    for s, m in enumerate(mapas):
        for atual, prox in zip(m, m[1:]):
            pos = {n["id"]: i for i, n in enumerate(prox["nodes"])}
            alvos = [[pos[t] for t in n["next"]] for n in atual["nodes"]]
            for esquerda, direita in zip(alvos, alvos[1:]):
                assert max(esquerda) <= min(direita), (s, alvos)


def test_todo_no_e_alcancavel_desde_o_inicio(mapas):
    for s, m in enumerate(mapas):
        vistos = {m[0]["nodes"][0]["id"]}
        for n in nos(m):  # em ordem de camada
            if n["id"] in vistos:
                vistos |= set(n["next"])
        assert vistos == {n["id"] for n in nos(m)}, s


def test_ids_unicos_e_tipos_so_batalha_elite_descanso_chefe(mapas):
    for s, m in enumerate(mapas):
        ids = [n["id"] for n in nos(m)]
        assert len(ids) == len(set(ids)), s
        assert {n["tipo"] for n in nos(m)} <= {"batalha", "elite", "descanso", "chefe"}, s


def test_1_ou_2_elites_por_mapa_nunca_antes_da_camada_3(mapas):
    quantos = set()
    for s, m in enumerate(mapas):
        camadas = [i + 1 for i, c in enumerate(m) for n in c["nodes"] if n["tipo"] == "elite"]
        assert 1 <= len(camadas) <= 2 and min(camadas) >= 3, (s, camadas)
        quantos.add(len(camadas))
    assert quantos == {1, 2}


def test_inimigo_de_cada_no_existe_e_tem_o_tipo_do_no(content, mapas):
    usados = set()
    for s, m in enumerate(mapas):
        for n in nos(m):
            if n["tipo"] == "descanso":
                assert n["inimigo"] is None, s
            else:
                assert content.enemies[n["inimigo"]]["tipo"] == n["tipo"], (s, n)
                usados.add(n["inimigo"])
    assert usados == set(content.enemies)


def test_um_inimigo_de_batalha_nunca_se_repete_em_nos_seguidos(mapas):
    for s, m in enumerate(mapas):
        por_id = {n["id"]: n for n in nos(m)}
        for n in nos(m):
            for alvo in n["next"]:
                d = por_id[alvo]
                if n["tipo"] == d["tipo"] == "batalha":
                    assert n["inimigo"] != d["inimigo"], (s, n["id"], alvo)


def test_mesma_seed_gera_o_mesmo_mapa_e_seeds_diferentes_variam(content, mapas):
    gen = content.run["mapgen"]
    assert all(generate_map(gen, Random(s)) == mapas[s] for s in range(0, SEEDS, 50))
    assert len({json.dumps(m) for m in mapas[:200]}) > 150


def test_new_run_com_a_mesma_seed_tem_o_mesmo_mapa(content):
    for s in range(50):
        assert new_run(content, Random(s)).map_layers() == new_run(content, Random(s)).map_layers()


def test_o_no_mostra_tipo_e_recompensa(content):
    r = new_run(content, Random(1))
    for camada in r.map_layers():
        for n in camada["nodes"]:
            rec = n["recompensa"]
            esperado = {"batalha": (1, 0), "elite": (1, 3), "descanso": (0, 0), "chefe": (0, 0)}
            assert (rec["drafts"], rec["coleiras"]) == esperado[n["tipo"]], n
            assert rec["descanso"] == (["curar", "remover", "draft"]
                                       if n["tipo"] == "descanso" else []), n


def test_so_se_pode_ir_aos_nos_ligados_ao_escolhido(content):
    for seed in range(60):
        r, rng = new_run(content, Random(seed)), Random(seed)
        ligados = None
        for _ in range(8):
            disp = [n["id"] for n in r.available_nodes()]
            if ligados is not None:
                assert sorted(disp) == sorted(ligados), seed
            escolha = rng.choice(r.available_nodes())
            ligados = escolha["next"]
            r.choose_node(escolha["id"])
            while r.status not in ("map", "finished"):
                if r.status == "duel":
                    d = r.start_duel(Random(1))
                    d.winner = "player"
                    r.finish_duel(d)
                elif r.status == "draft":
                    r.skip_draft()
                elif r.status == "rest":
                    r.rest_heal()
                else:
                    r.pick_collar(0)
        assert (r.status, r.result, r.nodes_cleared) == ("finished", "vitoria", 8), seed


def test_mapa_e_caminho_sobrevivem_a_salvar_e_carregar(content):
    r = new_run(content, Random(9))
    r.choose_node(r.available_nodes()[0]["id"])
    d = r.start_duel(Random(1))
    d.winner = "player"
    r.finish_duel(d)
    r.skip_draft()
    r2 = Run.from_dict(content, json.loads(json.dumps(r.to_dict())))
    assert r2.map_layers() == r.map_layers() and r2.path == r.path
    assert r2.available_nodes() == r.available_nodes()
