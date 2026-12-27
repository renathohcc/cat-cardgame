"""Referencias cruzadas de data/primeira_noite.json (o formato fica no schema).

`ordem_jogador` usa "gato" (o vira-lata do jogador), ids de `time`, ids de `cartas`
e, do 2o duelo em diante, "truque" (a posicao do truque escolhido). `ordem_rival`
usa ids de raca, Especial ou efeito presentes no deck do rival."""
from __future__ import annotations

from collections import Counter
from typing import Any

from core.types import Content

__all__ = ["check_night", "PLAYER_CAT", "TRICK", "LESSON_ACTIONS", "SCRIPT_ACTIONS"]

PLAYER_CAT = "gato"
TRICK = "truque"
LESSON_ACTIONS = ("jogar", "atacar", "passar")
SCRIPT_ACTIONS = ("jogar", "atacar")


def _fail(msg: str) -> None:
    raise ValueError(f"primeira_noite.json: {msg}")


def _check_cat(content: Content, owner: str, cat: dict[str, Any]) -> None:
    if cat["raca"] not in content.breeds:
        _fail(f"{owner}: raca inexistente '{cat['raca']}'")
    if cat["nature"] not in content.natures:
        _fail(f"{owner}: natureza inexistente '{cat['nature']}'")
    mania = cat.get("mania")
    if mania is not None and mania not in content.manias:
        _fail(f"{owner}: mania inexistente '{mania}'")


def _check_order(owner: str, order: list[str], available: Counter) -> None:
    extra = Counter(order) - available
    if extra:
        _fail(f"{owner}: cartas inexistentes ou repetidas demais {sorted(extra)}")


def _check_duel(content: Content, index: int, duel: dict[str, Any],
                available: Counter) -> None:
    owner = f"duelo '{duel['id']}'"
    enemy = content.enemies.get(duel["rival"])
    if enemy is None:
        _fail(f"{owner}: rival inexistente '{duel['rival']}'")
    if "ordem_jogador" in duel:
        extra = Counter({TRICK: 1}) if index else Counter()
        _check_order(f"{owner} ordem_jogador", duel["ordem_jogador"], available + extra)
    if "ordem_rival" in duel:
        deck: Counter = Counter()
        for entry in enemy["deck"]:
            deck[entry["carta"]] += entry["qtd"]
        _check_order(f"{owner} ordem_rival", duel["ordem_rival"], deck)
    for turn in duel.get("roteiro_rival", []):
        for act in turn:
            if act["acao"] not in SCRIPT_ACTIONS:
                _fail(f"{owner}: acao de roteiro desconhecida '{act['acao']}'")
            if "slot" not in act or (act["acao"] == "jogar" and "mao" not in act) \
                    or (act["acao"] == "atacar" and "alvo" not in act):
                _fail(f"{owner}: acao de roteiro incompleta {act}")
    for lesson in duel.get("licoes", []):
        need = lesson.get("exige")
        if need and need["acao"] not in LESSON_ACTIONS:
            _fail(f"{owner}: licao '{lesson['id']}' com acao desconhecida '{need['acao']}'")


def check_night(content: Content) -> None:
    night = content.night
    if night is None:
        return
    _check_cat(content, "gato_do_jogador", night["gato_do_jogador"])
    available: Counter = Counter([PLAYER_CAT])
    for cat in night["time"]:
        if cat["id"] in (PLAYER_CAT, TRICK) or available[cat["id"]]:
            _fail(f"time: id reservado ou repetido '{cat['id']}'")
        _check_cat(content, f"time '{cat['id']}'", cat)
        available[cat["id"]] += 1
    cards = set(content.effects) | set(content.specials)
    for cid in [*night["cartas"], *night["truques_oferecidos"]]:
        if cid not in cards:
            _fail(f"carta inexistente '{cid}'")
    available.update(night["cartas"])
    ids = [d["id"] for d in night["duelos"]]
    if len(set(ids)) != len(ids):
        _fail("ids de duelo repetidos")
    for index, duel in enumerate(night["duelos"]):
        _check_duel(content, index, duel, available)
