"""Run sobre o mapa conhecido de `data/run.json` (`run.map`), para testar o fluxo por id de no.

O jogo sorteia o mapa (test_etapa1_mapa.py cobre o sorteio). Aqui so a topologia e trocada, pela
serializacao publica da run; todas as outras regras (deck, recompensas, descanso) sao as atuais."""
from __future__ import annotations

import copy
from random import Random

from core import Cat, Content, Run, new_run, new_run_from_save


def mapa_fixo(content: Content) -> list[dict]:
    camadas = copy.deepcopy(content.run["map"]["layers"])
    for atual, prox in zip(camadas, camadas[1:] + [{"nodes": []}]):
        for no in atual["nodes"]:
            no["next"] = [n["id"] for n in prox["nodes"]]
    return camadas


def fixar_mapa(content: Content, run: Run) -> Run:
    d = run.to_dict()
    d["map"] = mapa_fixo(content)
    nova = Run.from_dict(content, d)
    return nova


def run_fixa(content: Content, rng: Random, cats: list[Cat] | None = None) -> Run:
    return fixar_mapa(content, new_run(content, rng, cats))


def run_fixa_do_save(content: Content, save, rng: Random) -> Run:
    return fixar_mapa(content, new_run_from_save(content, save, rng))
