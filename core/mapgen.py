"""Mapa da run: geracao sorteada (run.mapgen) e leitura do mapa fixo. Puro, RNG injetado.

Formato: lista de camadas `{"nodes": [{"id", "tipo", "inimigo", "next": [ids]}]}`;
`next` sao os nos da camada seguinte ligados a este (arestas)."""
from __future__ import annotations

import copy
from random import Random
from typing import Any

__all__ = ["generate_map", "fixed_map", "link_patterns"]

Layer = dict[str, Any]


def fixed_map(cfg: dict[str, Any]) -> list[Layer]:
    """Mapa de `run.map`: todo no liga a todos os nos da camada seguinte."""
    layers = copy.deepcopy(cfg["map"]["layers"])
    for i, layer in enumerate(layers):
        nxt = [n["id"] for n in layers[i + 1]["nodes"]] if i + 1 < len(layers) else []
        for node in layer["nodes"]:
            node["next"] = list(nxt)
    return layers


def link_patterns(a: int, b: int, lo: int, hi: int) -> list[list[list[int]]]:
    """Todas as ligacoes validas entre camadas de `a` e `b` nos: cada origem liga a
    um trecho contiguo de `lo` a `hi` destinos, sem linhas cruzadas, e todo destino
    e alcancado."""
    out: list[list[list[int]]] = []

    def walk(i: int, last: int, acc: list[list[int]]) -> None:
        if i == a:
            if last == b - 1:
                out.append(acc)
            return
        starts = (0,) if i == 0 else (last, last + 1)
        for s in starts:
            for n in range(lo, hi + 1):
                if 0 <= s and s + n <= b:
                    walk(i + 1, s + n - 1, acc + [list(range(s, s + n))])

    walk(0, -1, [])
    return out


def _widths(gen: dict[str, Any], rng: Random) -> list[int]:
    n = gen["layers"]
    widths = [1]
    for i in range(1, n):
        if i >= n - 2:                       # penultima (descanso) e ultima (chefe)
            widths.append(1)
            continue
        reach = widths[-1] * gen["links_max"]     # nunca mais nos do que da para ligar
        top = min(gen["nodes_max"], reach)
        widths.append(rng.randint(min(gen["nodes_min"], top), top))
    return widths


def _types(gen: dict[str, Any], rng: Random, widths: list[int],
           choices: list[str]) -> list[list[str]]:
    n = len(widths)
    names = list(gen["node_weights"])
    weights = [gen["node_weights"][k] for k in names]
    types = [["batalha"]]
    for i in range(1, n - 2):
        types.append(rng.choices(names, weights=weights, k=widths[i]))
    types += [choices or ["descanso"], ["chefe"]]
    first = gen["elite_from_layer"] - 1
    spots = [(i, j) for i in range(max(1, first), n - 2) for j in range(widths[i])]
    count = min(len(spots), rng.randint(gen["elite_min"], gen["elite_max"]))
    for i, j in rng.sample(spots, count):
        types[i][j] = "elite"
    return types


def _enemies(gen: dict[str, Any], rng: Random,
             types: list[list[str]]) -> list[list[str | None]]:
    """Batalhas: um inimigo por camada, diferente do da camada anterior (assim nunca
    se repete entre nos ligados). Elite e chefe: sorteio na propria lista."""
    pools = gen["enemies"]
    out: list[list[str | None]] = []
    previous: str | None = None
    for layer in types:
        battle: str | None = None
        if "batalha" in layer:
            options = [e for e in pools["batalha"] if e != previous] or pools["batalha"]
            battle = rng.choice(options)
        previous = battle
        out.append([battle if t == "batalha" else
                    None if t == "descanso" else rng.choice(pools[t]) for t in layer])
    return out


def generate_map(gen: dict[str, Any], rng: Random,
                 choice_before_boss: bool = False) -> list[Layer]:
    """A penultima camada e sempre um descanso. Com `choice_before_boss` (Estreia)
    ela vira uma escolha: um no de cada tipo com peso > 0 em `node_weights`, todos
    ligados a camada anterior e ao chefe."""
    widths = _widths(gen, rng)
    choices = ([t for t, w in gen["node_weights"].items() if w > 0]
               if choice_before_boss else [])
    if choices:
        widths[-2] = len(choices)
    types = _types(gen, rng, widths, choices)
    enemies = _enemies(gen, rng, types)
    ids = [[f"c{i + 1}-{j + 1}-{t}" for j, t in enumerate(layer)]
           for i, layer in enumerate(types)]
    layers: list[Layer] = []
    for i, layer in enumerate(types):
        links: list[list[int]] = [[] for _ in layer]
        if choices and i == len(types) - 3:      # todos chegam a escolha
            links = [list(range(widths[i + 1])) for _ in layer]
        elif choices and i == len(types) - 2:    # as duas opcoes levam ao chefe
            links = [[0] for _ in layer]
        elif i + 1 < len(types):
            patterns = link_patterns(widths[i], widths[i + 1], gen["links_min"],
                                     gen["links_max"])
            if not patterns:
                raise ValueError(f"mapgen: nao ha ligacao valida entre camadas de "
                                 f"{widths[i]} e {widths[i + 1]} nos")
            links = rng.choice(patterns)
        layers.append({"nodes": [
            {"id": ids[i][j], "tipo": t, "inimigo": enemies[i][j],
             "next": [ids[i + 1][k] for k in links[j]]}
            for j, t in enumerate(layer)]})
    return layers
