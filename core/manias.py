"""Manias (data/manias.json): ids que o core sabe executar e consultas puras.

Os numeros vem de `params`; nomes e textos, do JSON. Os gatilhos ficam em
core/duel.py e os bonus de posicao (Carente, Antissocial) em core/board.py."""
from __future__ import annotations

from typing import Any

from core.types import Content, Duel, FieldCat

__all__ = ["KNOWN_MANIAS", "mania_of", "mania_params", "attack_bonuses", "attack_damage",
           "will_revive", "targetable"]

DERRUBA_COPOS = "derruba-copos"
CARENTE = "carente"
ANTISSOCIAL = "antissocial"
DORMINHOCO = "dorminhoco"
LADRAO_DE_SACHE = "ladrao-de-sache"
CIUMENTO = "ciumento"
SETE_VIDAS = "sete-vidas"
ZOOMIES = "zoomies"
AMASSA_PAOZINHO = "amassa-paozinho"
TERRITORIAL = "territorial"
FA_DE_CAIXA = "fa-de-caixa"
MIADO_DAS_TRES = "miado-das-tres"

KNOWN_MANIAS = frozenset({
    DERRUBA_COPOS, CARENTE, ANTISSOCIAL, DORMINHOCO, LADRAO_DE_SACHE, CIUMENTO,
    SETE_VIDAS, ZOOMIES, AMASSA_PAOZINHO, TERRITORIAL, FA_DE_CAIXA, MIADO_DAS_TRES})


def mania_of(fc: FieldCat | None) -> str | None:
    return None if fc is None else fc.card.mania


def mania_params(content: Content, mania_id: str) -> dict[str, Any]:
    return content.manias[mania_id]["params"]


def attack_bonuses(duel: Duel, side: str, slot: int, target: tuple) -> list[tuple[str, int]]:
    """(mania, +ATK) que valem so neste ataque: Dorminhoco e Territorial."""
    fc = duel.sides[side].field[slot]
    assert fc is not None
    mania = mania_of(fc)
    if mania == DORMINHOCO and fc.nap_bonus_ready:
        return [(mania, mania_params(duel.content, mania)["atk"])]
    if mania == TERRITORIAL and target[0] == "slot" and target[1] == slot:
        return [(mania, mania_params(duel.content, mania)["atk"])]
    return []


def attack_damage(duel: Duel, side: str, slot: int, target: tuple, extra: int = 0) -> int:
    """Dano que o gato de (side, slot) causa ao atacar `target` agora (bonus de
    mania somados ao ATK antes do dobro da Primeira Patada)."""
    fc = duel.sides[side].field[slot]
    assert fc is not None
    atk = fc.atk + extra + sum(v for _, v in attack_bonuses(duel, side, slot, target))
    return atk * (2 if fc.first_strike_available else 1)


def will_revive(content: Content, fc: FieldCat) -> bool:
    """Sete vidas ainda disponivel: o proximo golpe fatal nao tira o gato."""
    return (mania_of(fc) == SETE_VIDAS
            and fc.revives_used < mania_params(content, SETE_VIDAS)["vezes"])


def targetable(fc: FieldCat | None) -> bool:
    """Gato que pode ser escolhido como alvo (Fa de caixa na caixa nao pode)."""
    return fc is not None and not fc.boxed
