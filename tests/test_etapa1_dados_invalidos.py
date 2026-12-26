"""`data/validate_data.py` recusa os dados errados da etapa 1 (pedido de reports/E1.1-dados.md).

Os casos sao montados em memoria; nenhum arquivo de `data/` e alterado."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

DATA = Path(__file__).resolve().parent.parent / "data"

spec = importlib.util.spec_from_file_location("validate_data_etapa1", DATA / "validate_data.py")
validate_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_data)

DOCS = {p.stem: json.loads(p.read_text("utf-8")) for p in sorted(DATA.glob("*.json"))}
RACAS = {b["id"] for b in DOCS["breeds"]["breeds"]}


def inimigo(docs, tipo):
    return next(e for e in docs["enemies"]["enemies"] if e["tipo"] == tipo)


def mania_em_efeito(d):
    ef = d["effects"]["effects"][0]["id"]
    inimigo(d, "chefe")["deck"].append({"carta": ef, "qtd": 1, "mania": "carente"})


def mania_em_batalha(d):
    inimigo(d, "batalha")["deck"][0]["mania"] = "carente"


def chefe_sem_mania(d):
    entrada = next(x for x in inimigo(d, "chefe")["deck"] if x["carta"] in RACAS)
    del entrada["mania"]


def mania_inexistente(d):
    entrada = next(x for x in inimigo(d, "chefe")["deck"] if x["carta"] in RACAS)
    entrada["mania"] = "mania-fantasma"


def elite_sem_nenhuma_mania(d):
    for x in inimigo(d, "elite")["deck"]:
        x.pop("mania", None)


def elite_com_mania_em_todos(d):
    for x in inimigo(d, "elite")["deck"]:
        if x["carta"] in RACAS:
            x["mania"] = "carente"


def truque_inexistente(d):
    d["progression"]["start"]["tricks"][0] = "truque-fantasma"


def mapgen_tipo_errado(d):
    d["run"]["mapgen"]["enemies"]["batalha"] = [inimigo(d, "chefe")["id"]]


def mapgen_inimigo_inexistente(d):
    d["run"]["mapgen"]["enemies"]["elite"] = ["ninguem"]


def chances_nao_somam_1(d):
    d["rules"]["manias"]["new_chance"] = 0.2


def mania_repetida(d):
    d["manias"]["manias"].append(copy.deepcopy(d["manias"]["manias"][0]))


CASOS = [mania_inexistente, mania_em_efeito, mania_em_batalha, chefe_sem_mania,
         elite_sem_nenhuma_mania, elite_com_mania_em_todos,
         mapgen_tipo_errado, mapgen_inimigo_inexistente, chances_nao_somam_1, mania_repetida]


def truque_liberado_duas_vezes(d):
    d["progression"]["milestones"][2]["unlocks"]["tricks"] = ["arranhao-certeiro"]


def coleira_que_ninguem_libera(d):
    d["progression"]["start"]["collars"].pop()


def espirito_inexistente(d):
    d["progression"]["start"]["specials"][0] = "espirito-fantasma"


CASOS_PROGRESSAO = [truque_inexistente, truque_liberado_duas_vezes, coleira_que_ninguem_libera,
                    espirito_inexistente]


def test_dados_reais_passam_na_checagem_da_progressao():
    assert validate_data.check_progression(copy.deepcopy(DOCS)) == 0


@pytest.mark.parametrize("estraga", CASOS_PROGRESSAO, ids=[f.__name__ for f in CASOS_PROGRESSAO])
def test_validate_data_recusa_progressao_quebrada(estraga, capsys):
    docs = copy.deepcopy(DOCS)
    estraga(docs)
    assert validate_data.check_progression(docs) >= 1
    assert "FALHA" in capsys.readouterr().out


def test_dados_reais_passam_na_checagem_da_etapa_1():
    assert validate_data.check_etapa1(copy.deepcopy(DOCS)) == 0


@pytest.mark.parametrize("estraga", CASOS, ids=[f.__name__ for f in CASOS])
def test_validate_data_recusa(estraga, capsys):
    docs = copy.deepcopy(DOCS)
    estraga(docs)
    assert validate_data.check_etapa1(docs) >= 1
    assert "FALHA" in capsys.readouterr().out


@pytest.mark.parametrize("campo", ["leader_hp", "rest_heal"])
@pytest.mark.parametrize("valor", [None, 0], ids=["ausente", "zero"])
def test_run_hp_sem_campo_ou_zerado_e_recusado_pelo_schema(campo, valor):
    schema = json.loads((DATA / "schemas" / "rules.schema.json").read_text("utf-8"))
    doc = copy.deepcopy(DOCS["rules"])
    assert not list(Draft202012Validator(schema).iter_errors(doc))
    if valor is None:
        del doc["run_hp"][campo]
    else:
        doc["run_hp"][campo] = valor
    assert list(Draft202012Validator(schema).iter_errors(doc))


def _erros_de_manias(doc):
    schema = json.loads((DATA / "schemas" / "manias.schema.json").read_text("utf-8"))
    return list(Draft202012Validator(schema).iter_errors(doc))


def _params(doc, mania):
    return next(m for m in doc["manias"] if m["id"] == mania)["params"]


@pytest.mark.parametrize("campo", ["atk_perda", "atk_min"])
@pytest.mark.parametrize("valor", [None, 0], ids=["ausente", "zero"])
def test_sete_vidas_sem_os_campos_de_perda_ou_zerados_e_recusada_pelo_schema(campo, valor):
    doc = copy.deepcopy(DOCS["manias"])
    assert not _erros_de_manias(doc)
    if valor is None:
        del _params(doc, "sete-vidas")[campo]
    else:
        _params(doc, "sete-vidas")[campo] = valor
    assert _erros_de_manias(doc)


@pytest.mark.parametrize("campo", ["atk_perda", "atk_min"])
def test_campos_de_perda_de_atk_so_sao_aceitos_em_sete_vidas(campo):
    doc = copy.deepcopy(DOCS["manias"])
    _params(doc, "carente")[campo] = 1
    assert _erros_de_manias(doc)
