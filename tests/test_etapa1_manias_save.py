"""Manias no nascimento, na heranca, nos inimigos, na run e no save v3 (E1.3).

Fonte: especificacao 2026-12-24, secao 2 e D3; decisoes do Renatho (Racao Escolha fixa a
mania do pai escolhido; save v3 com mania obrigatoria); API de reports/E1.3-core.md.
Nenhum teste toca `saves/save.json`: ele so e copiado para uma pasta temporaria."""
from __future__ import annotations

import copy
import json
import shutil
from collections import Counter
from random import Random

import pytest
from jsonschema import Draft202012Validator

from core import (Cat, Run, SaveData, advance_after_run, create_adoption, migrate_save_dict,
                  new_game, new_run_from_save, read_save, roll_cat, roll_mania, save_from_dict,
                  save_to_dict, write_save)
from core.duel import enemy_deck_spec
from economia_helpers import ROOT, SAVE_SCHEMA, build, cid, content as _content, sem_progressao

VALIDATOR = Draft202012Validator(SAVE_SCHEMA)
REAL = ROOT / "saves" / "save.json"


@pytest.fixture(scope="module")
def c():
    return _content()


def quase_uniforme(freq: Counter, ids, folga: float = 0.15) -> None:
    n = sum(freq.values())
    assert set(freq) == set(ids)
    for m in ids:
        assert abs(freq[m] / n - 1 / len(ids)) < folga / len(ids), (m, freq[m], n)


# ------------------------------------------------------------ gato novo
def test_gato_novo_tem_exatamente_uma_mania_sorteada_uniforme(c):
    rng = Random(1)
    quase_uniforme(Counter(roll_cat(c, rng).mania for _ in range(12000)), c.manias)


def test_roll_mania_e_deterministico_por_seed(c):
    assert [roll_mania(c, Random(3)) for _ in range(5)] == [roll_mania(c, Random(3))] * 5


def test_jogo_novo_tem_exatamente_4_gatos_com_mania(c):
    """E1.9: a mania no comeco e a excecao (4 dos 12)."""
    for s in range(20):
        manias = [g.mania for g in new_game(c, Random(s)).cats]
        assert sum(m is not None for m in manias) == 4 and len(manias) == 12
        assert all(m in c.manias for m in manias if m is not None)


def test_adocao_todos_os_gatos_ofertados_tem_mania(c):
    for seed in range(10):
        s = new_game(c, Random(seed))
        create_adoption(c, s, Random(seed), "vitoria", 4)
        ofertados = s.pending_adoption["cats"]
        assert ofertados and all(g.mania in c.manias for g in ofertados)


# ------------------------------------------------------------ heranca
def _ninhadas(c, pai_m: str, mae_m: str, seed: int, n: int = 6000) -> Counter:
    rng = Random(seed)
    freq: Counter = Counter()
    for _ in range(n):
        s = SaveData(cats=[
            Cat(id=cid(1), breed="siames", sex="M", nature="calmo", iv_atk=3, iv_hp=3, mania=pai_m),
            Cat(id=cid(2), breed="persa", sex="F", nature="calmo", iv_atk=3, iv_hp=3, mania=mae_m)])
        s.next_cat_id = 3
        s.breeding = [{"male": cid(1), "female": cid(2), "runs_left": 1, "ration": None,
                       "ration_choice": None}]
        freq.update(k.mania for k in advance_after_run(c, s, rng, 1).born)
    return freq


def test_heranca_45_da_mae_45_do_pai_e_10_sorteada_entre_todas(c):
    freq = _ninhadas(c, "carente", "territorial", seed=11)
    n, nova = sum(freq.values()), 0.10 / len(c.manias)
    assert abs(freq["carente"] / n - (0.45 + nova)) < 0.02
    assert abs(freq["territorial"] / n - (0.45 + nova)) < 0.02
    outras = [m for m in c.manias if m not in ("carente", "territorial")]
    assert abs(sum(freq[m] for m in outras) / n - nova * 10) < 0.01
    assert all(freq[m] > 0 for m in outras)


def test_heranca_de_pais_com_a_mesma_mania_da_90_por_cento_mais_o_sorteio(c):
    freq = _ninhadas(c, "zoomies", "zoomies", seed=12)
    assert abs(freq["zoomies"] / sum(freq.values()) - (0.90 + 0.10 / 12)) < 0.015


def test_heranca_e_deterministica_por_seed(c):
    assert _ninhadas(c, "carente", "zoomies", 4, 50) == _ninhadas(c, "carente", "zoomies", 4, 50)


# ------------------------------------------------------------ inimigos
@pytest.mark.parametrize("seed", [1, 2])
def test_inimigos_batalha_sem_mania_elite_em_parte_chefe_em_todos(c, seed):
    for eid, en in c.enemies.items():
        cats = enemy_deck_spec(c, eid, Random(seed)).cats
        com = sum(g.mania is not None for g in cats)
        assert all(g.mania is None or g.mania in c.manias for g in cats)
        if en["tipo"] == "batalha":
            assert com == 0, eid
        elif en["tipo"] == "elite":
            assert 0.3 <= com / len(cats) <= 0.7, (eid, com, len(cats))
        else:
            assert com == len(cats), eid


# ------------------------------------------------------------ run
def test_os_gatos_entram_no_duelo_da_run_com_a_mania_do_save(c):
    s = new_game(c, Random(4))
    run = new_run_from_save(c, s, Random(1))
    run.choose_node(run.available_nodes()[0]["id"])
    volta = Run.from_dict(c, json.loads(json.dumps(run.to_dict()))) if run.status == "map" else run
    duelo = volta.start_duel(Random(2))
    st = duelo.sides["player"]
    esperado = {g.id: g.mania for g in s.cats if g.id in s.deck}
    assert {k.ref: k.mania for k in st.deck + st.hand if k.kind == "cat"} == esperado


def test_run_guardada_e_relida_preserva_as_manias(c):
    s = new_game(c, Random(4))
    run = new_run_from_save(c, s, Random(1))
    volta = Run.from_dict(c, json.loads(json.dumps(run.to_dict())))
    assert volta.to_dict() == run.to_dict()
    volta.choose_node(volta.available_nodes()[0]["id"])
    st = volta.start_duel(Random(2)).sides["player"]
    assert {k.ref: k.mania for k in st.deck + st.hand if k.kind == "cat"} == {
        g.id: g.mania for g in s.cats if g.id in s.deck}


# ------------------------------------------------------------ save v3
def test_save_v3_grava_a_mania_e_valida_no_schema(c, tmp_path):
    s = new_game(c, Random(6))
    p = tmp_path / "save.json"
    write_save(s, p)
    d = json.loads(p.read_text("utf-8"))
    assert d["schema_version"] == 4 and list(VALIDATOR.iter_errors(d)) == []
    lido = read_save(p, c)
    assert [g.mania for g in lido.cats] == [g.mania for g in s.cats]
    assert lido.migrated_from is None


@pytest.mark.parametrize("valor", ["mania-fantasma", "", 3],
                         ids=["inexistente", "vazia", "numero"])
def test_save_v3_sem_mania_valida_e_recusado(c, valor):
    d = save_to_dict(new_game(c, Random(6)))
    d["cats"][0]["mania"] = valor
    with pytest.raises(ValueError):
        save_from_dict(d, c)


def test_gato_sem_mania_e_valido_no_save_mas_nao_na_oferta_de_adocao(c):
    s = new_game(c, Random(6))
    d = save_to_dict(s)
    d["cats"][0].pop("mania", None)
    assert save_from_dict(copy.deepcopy(d), c).cats[0].mania is None
    assert list(VALIDATOR.iter_errors(d)) == []
    d["pending_adoption"] = {"cats": [dict(d["cats"][0], id=cid(40))], "result": "vitoria",
                             "nodes_cleared": 4}
    d["next_cat_id"] = 41
    assert list(VALIDATOR.iter_errors(d))          # o schema v4 exige mania na oferta


def test_oferta_de_adocao_sem_mania_e_recusada_pelo_core(c):
    s = new_game(c, Random(6))
    d = save_to_dict(s)
    oferta = dict(d["cats"][0], id=cid(40))
    oferta.pop("mania", None)
    d["pending_adoption"] = {"cats": [oferta], "result": "vitoria", "nodes_cleared": 4}
    d["next_cat_id"] = 41
    with pytest.raises(ValueError):
        save_from_dict(d, c)


# ------------------------------------------------------------ migracao v2 -> v3
def _v2(c, n: int = 16, choice=("atk", "mother")) -> dict:
    s = build(c, n, breeds_n=3)
    s.deck = [i for i in s.deck if i not in (cid(1), cid(2))]
    s.coins = 9
    s.rations = {r["id"]: 1 for r in c.shop["rations"]}
    s.breeding = [{"male": cid(1), "female": cid(2), "runs_left": 1, "ration": None,
                   "ration_choice": None}]
    d = sem_progressao(save_to_dict(s))
    d["schema_version"] = 2
    for g in d["cats"]:
        del g["mania"]
    if choice:
        d["breeding"][0]["ration"] = "racao-escolha"
        d["breeding"][0]["ration_choice"] = {"stat": choice[0], "parent": choice[1]}
    return d


def test_migrar_v2_gera_v3_valido_com_mania_em_todos_os_gatos(c):
    s = save_from_dict(_v2(c), c)
    d = save_to_dict(s)
    assert s.migrated_from == 2 and d["schema_version"] == 4
    assert list(VALIDATOR.iter_errors(d)) == []
    assert all(g.mania in c.manias for g in s.cats)


def test_migrar_v2_preserva_tudo_o_que_ja_existia(c):
    antigo = _v2(c)
    novo = save_to_dict(save_from_dict(copy.deepcopy(antigo), c))
    for k, v in antigo.items():
        if k not in ("schema_version", "cats", "breeding", "deck", "progress"):
            assert novo[k] == v, k
    assert {k: novo["progress"][k] for k in antigo["progress"]} == antigo["progress"]
    assert novo["deck"] == antigo["deck"][:8]
    for g, velho in zip(novo["cats"], antigo["cats"]):
        assert {k: g[k] for k in velho} == velho


@pytest.mark.parametrize("stat", ["atk", "hp"])
@pytest.mark.parametrize("parent", ["father", "mother"])
def test_migrar_v2_racao_escolha_por_iv_vira_escolha_do_mesmo_pai(c, stat, parent):
    s = save_from_dict(_v2(c, choice=(stat, parent)), c)
    assert s.breeding[0]["ration"] == "racao-escolha"
    assert s.breeding[0]["ration_choice"] == {"parent": parent}
    pai = next(g for g in s.cats if g.id == (cid(1) if parent == "father" else cid(2)))
    assert {k.mania for k in advance_after_run(c, s, Random(3), 1).born} == {pai.mania}


def test_migrar_v2_sorteia_manias_de_forma_uniforme(c):
    freq: Counter = Counter()
    for seed in range(400):
        d = _v2(c)
        freq.update(g.mania for g in save_from_dict(d, c, Random(seed)).cats)
    quase_uniforme(freq, c.manias, folga=0.2)


def test_migrar_v2_reabrir_sem_gravar_nao_sorteia_de_novo(c, tmp_path):
    p = tmp_path / "save.json"
    p.write_text(json.dumps(_v2(c)), encoding="utf-8")
    assert [g.mania for g in read_save(p, c).cats] == [g.mania for g in read_save(p, c).cats]


def test_migrar_v2_com_rng_injetado_e_deterministico_e_nao_altera_a_entrada(c):
    d = _v2(c)
    antes = copy.deepcopy(d)
    a = migrate_save_dict(d, c, Random(8))
    assert a == migrate_save_dict(d, c, Random(8)) and d == antes


def test_migrar_v2_adocao_pendente_tambem_ganha_mania(c):
    d = _v2(c)
    oferta = dict(d["cats"][0], id=cid(40))
    d["pending_adoption"] = {"cats": [oferta], "result": "vitoria", "nodes_cleared": 4}
    d["next_cat_id"] = 41
    s = save_from_dict(d, c)
    assert s.pending_adoption["cats"][0].mania in c.manias
    assert list(VALIDATOR.iter_errors(save_to_dict(s))) == []


def test_gravar_sobre_v2_guarda_save_v2_bak_identico_e_nao_sobrescreve(c, tmp_path):
    p = tmp_path / "save.json"
    p.write_text(json.dumps(_v2(c)), encoding="utf-8")
    original = p.read_bytes()
    s = read_save(p, c)
    assert write_save(s, p) is None
    write_save(s, p)
    assert (tmp_path / "save.v2.bak").read_bytes() == original
    assert not (tmp_path / "save.v1.bak").exists()
    assert read_save(p, c).migrated_from is None


def test_copia_do_save_real_v2_migra_sem_tocar_no_original(c, tmp_path):
    if not REAL.exists() or json.loads(REAL.read_text("utf-8")).get("schema_version") != 2:
        pytest.skip("sem save real v2 nesta maquina")
    antes = REAL.read_bytes()
    p = tmp_path / "save.json"
    shutil.copyfile(REAL, p)
    s = read_save(p, c)
    write_save(s, p)
    assert list(VALIDATOR.iter_errors(json.loads(p.read_text("utf-8")))) == []
    assert (tmp_path / "save.v2.bak").read_bytes() == antes
    assert REAL.read_bytes() == antes
