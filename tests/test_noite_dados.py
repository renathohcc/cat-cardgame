"""Primeira Noite: `data/primeira_noite.json`, o schema, `check_first_night`, o save com
`first_night` e o limite de 8 palavras por fala.

Fonte: docs/propostas/2026-12-27-especificacao-etapa-b.md e -contratos-etapa-b.md."""
from __future__ import annotations

import copy
import importlib.util
import json
from random import Random

import pytest
from jsonschema import Draft202012Validator

from core import new_game, save_to_dict
from duel_helpers import DATA, load
from economia_helpers import SAVE_SCHEMA

spec = importlib.util.spec_from_file_location("validate_data_noite", DATA / "validate_data.py")
validate_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_data)

DOCS = {p.stem: json.loads(p.read_text("utf-8")) for p in sorted(DATA.glob("*.json"))}
NIGHT = DOCS["primeira_noite"]
SCHEMA = json.loads((DATA / "schemas" / "primeira_noite.schema.json").read_text("utf-8"))
EXEMPLOS = DATA / "schemas" / "examples"
INVALIDOS = sorted((EXEMPLOS / "invalid").glob("primeira_noite.invalid_*.json"))
DUELO_1, DUELO_2, FINAL = NIGHT["duelos"]


def erros(dado) -> list:
    return list(Draft202012Validator(SCHEMA).iter_errors(dado))


def falas() -> list[tuple[str, str]]:
    out = [(f"cena {k}", v) for k, v in NIGHT["falas"].items()]
    out += [(f"{d['id']}.{x['id']}", x["fala"]) for d in NIGHT["duelos"] for x in d["licoes"]]
    rivais = DOCS["stage"]["rivais"]
    for k, v in rivais["tonho-sem-sorte"]["falas_noite"].items():
        out += [(k, ln["texto"]) for ln in v["linhas"]]
    for k, v in rivais["irmaos-pimenta"]["falas"].items():
        out += [(f"pimenta.{k}", ln["texto"]) for ln in v["linhas"]]
    return out


def checar(mudar) -> int:
    docs = copy.deepcopy(DOCS)
    mudar(docs["primeira_noite"])
    return validate_data.check_first_night(docs)


# ------------------------------------------------------------------ schema
def test_o_json_da_noite_passa_no_schema_e_nas_referencias():
    assert erros(NIGHT) == []
    assert validate_data.check_first_night(DOCS) == 0


def test_o_exemplo_valido_passa_no_schema():
    assert erros(json.loads((EXEMPLOS / "primeira_noite.example.json").read_text("utf-8"))) == []


def test_ha_exemplos_invalidos():
    assert len(INVALIDOS) >= 4


@pytest.mark.parametrize("arquivo", INVALIDOS, ids=lambda p: p.stem.split("invalid_")[1])
def test_cada_exemplo_invalido_e_recusado(arquivo):
    assert erros(json.loads(arquivo.read_text("utf-8"))) != []


@pytest.mark.parametrize("campo", ["gato_do_jogador", "time", "cartas", "truques_oferecidos",
                                   "moedas_por_duelo", "duelos", "falas"])
def test_campo_obrigatorio_ausente_e_recusado(campo):
    d = copy.deepcopy(NIGHT)
    del d[campo]
    assert erros(d) != []


# ------------------------------------------------------------------ check_first_night
def licao_com_carta_fantasma(n):
    n["duelos"][0]["licoes"][0]["exige"]["carta"] = "noite-99"


def rival_fantasma(n):
    n["duelos"][2]["rival"] = "rival-fantasma"


def gato_com_mania_no_duelo_1(n):
    n["time"][0]["mania"] = "miado-das-tres"


def ordem_do_duelo_2_incompleta(n):
    n["duelos"][1]["ordem_jogador"].pop()


def mao_inicial_sem_o_siames(n):
    ordem = n["duelos"][1]["ordem_jogador"]
    ordem.remove("noite-3")
    ordem.append("noite-3")


@pytest.mark.parametrize("mudar", [licao_com_carta_fantasma, rival_fantasma, gato_com_mania_no_duelo_1,
                                   ordem_do_duelo_2_incompleta, mao_inicial_sem_o_siames],
                         ids=lambda f: f.__name__)
def test_check_first_night_recusa_referencia_quebrada(mudar):
    assert checar(mudar) > 0


# ------------------------------------------------------------------ falas
@pytest.mark.parametrize("nome,texto", falas(), ids=[n for n, _ in falas()])
def test_cada_fala_tem_no_maximo_8_palavras(nome, texto):
    assert 1 <= len(texto.split()) <= 8, texto


def test_as_quatro_falas_novas_do_tonho_sao_as_da_especificacao():
    got = {k: [ln["texto"] for ln in v["linhas"]]
           for k, v in DOCS["stage"]["rivais"]["tonho-sem-sorte"]["falas_noite"].items()}
    assert got == {"noite_provoca": ["Perdido, novato? O beco é meu!"],
                   "noite_gato": ["Ei! Até gato você acha na rua?!"],
                   "noite_truque": ["Toma. Não fui eu que dei."],
                   "noite_revanche": ["De novo? Gostei da sua teimosia."]}


# ------------------------------------------------------------------ o que a especificacao fixa
def test_rivais_vidas_e_revanche_da_especificacao():
    got = [(d["rival"], d["vida_rival"], d["revanche_bonus"]) for d in NIGHT["duelos"]]
    assert got == [("tonho-sem-sorte", 6, 0), ("tonho-sem-sorte", 8, 0), ("irmaos-pimenta", 10, 5)]


def test_time_da_final_tem_8_gatos_e_4_cartas():
    assert len(NIGHT["time"]) + 1 == 8
    assert len(NIGHT["cartas"]) + 1 == 4                      # + o truque escolhido
    assert NIGHT["truques_oferecidos"] == ["arranhao-certeiro", "lambida-curativa"]


def test_so_o_duelo_1_tem_turnos_do_rival_roteirizados():
    assert DUELO_1["roteiro_rival"]
    assert "roteiro_rival" not in DUELO_2 and "roteiro_rival" not in FINAL
    assert "ordem_jogador" not in FINAL and "ordem_rival" not in FINAL
    assert FINAL["licoes"] == []


# ------------------------------------------------------------------ save.schema
def save_com(first_night) -> dict:
    d = save_to_dict(new_game(load(), Random(1)))
    d["first_night"] = first_night
    return d


def erros_save(d) -> list:
    return list(Draft202012Validator(SAVE_SCHEMA).iter_errors(d))


def estado(**kw) -> dict:
    return {"step": "duelo", "duel": 2, "name": "Paçoca", "trick": "lambida-curativa",
            "defeats": {"final": 3}, **kw}


def test_save_com_a_noite_em_andamento_passa_no_schema():
    assert erros_save(save_com(estado())) == []
    assert erros_save(save_com(estado(step="nome", duel=0, name=None, trick=None, defeats={}))) == []


@pytest.mark.parametrize("ruim", [estado(step="quintal"), estado(duel=-1), estado(defeats={"final": -1}),
                                  estado(extra=1), {"step": "nome"}],
                         ids=["passo", "duelo_negativo", "derrota_negativa", "extra", "faltando"])
def test_save_com_estado_da_noite_invalido_e_recusado(ruim):
    assert erros_save(save_com(ruim)) != []
