"""Vizinhanca e bonus posicionais. Puro, sem sorteio.

Vizinho = gato aliado no slot imediatamente ao lado. Da frente = gato inimigo no
mesmo numero de slot.

Bonus posicional: uma `PositionRule` diz quanto de ATK e de HP maximo o gato em
(side, slot) ganha AGORA, lendo o campo. `recalc_positions` soma as regras do duelo
(`duel.position_rules`) e aplica so a diferenca; o duelo chama a cada mudanca de
campo. Regras so podem devolver valores >= 0 e nao podem alterar o estado.
"""
from __future__ import annotations

from typing import Callable

from core.collars import CONE_DA_VERGONHA, LACINHO, collar_params
from core.manias import ANTISSOCIAL, CARENTE, mania_of, mania_params
from core.types import CollarTriggered, Duel, Event, FieldCat, PositionChanged, other

__all__ = ["PositionRule", "POSITION_RULES", "neighbor_slots", "neighbors",
           "front_slot", "front_cat", "recalc_positions"]

PositionRule = Callable[[Duel, str, int], tuple[int, int]]   # -> (atk, hp_max)

def neighbor_slots(slot: int, n_slots: int) -> list[int]:
    """Slots imediatamente ao lado (esquerda, direita), dentro do campo."""
    return [i for i in (slot - 1, slot + 1) if 0 <= i < n_slots]


def neighbors(duel: Duel, side: str, slot: int) -> list[tuple[int, FieldCat]]:
    """(slot, gato) dos aliados vizinhos de `slot` (o proprio slot pode estar vazio)."""
    fld = duel.sides[side].field
    return [(i, fld[i]) for i in neighbor_slots(slot, len(fld)) if fld[i] is not None]


def front_slot(slot: int) -> int:
    return slot


def front_cat(duel: Duel, side: str, slot: int) -> FieldCat | None:
    """Gato inimigo da frente de (side, slot), ou None."""
    return duel.sides[other(side)].field[front_slot(slot)]


def mania_position_rule(duel: Duel, side: str, slot: int) -> tuple[int, int]:
    """Carente (vizinhos dos dois lados) e Antissocial (nenhum vizinho)."""
    mania = mania_of(duel.sides[side].field[slot])
    if mania == CARENTE and len(neighbors(duel, side, slot)) == 2:
        return mania_params(duel.content, mania)["atk"], 0
    if mania == ANTISSOCIAL and not neighbors(duel, side, slot):
        params = mania_params(duel.content, mania)
        return params["atk"], params["hp"]
    return 0, 0


# Regras ativas em todo duelo novo.
POSITION_RULES: tuple[PositionRule, ...] = (mania_position_rule,)


def collar_bonuses(duel: Duel, side: str, slot: int) -> list[tuple[str, int]]:
    """(coleira, +HP maximo) que valem agora para o gato em (side, slot)."""
    owned = duel.sides[side].collars
    fc = duel.sides[side].field[slot]
    out: list[tuple[str, int]] = []
    if LACINHO in owned and len(neighbors(duel, side, slot)) == 2:
        out.append((LACINHO, collar_params(duel.content, LACINHO)["hp"]))
    if CONE_DA_VERGONHA in owned and fc is not None and "provocar" in fc.keywords:
        out.append((CONE_DA_VERGONHA, collar_params(duel.content, CONE_DA_VERGONHA)["hp"]))
    return out


def _bonus(duel: Duel, side: str, slot: int) -> tuple[int, int]:
    atk = hp = 0
    for rule in duel.position_rules:
        a, h = rule(duel, side, slot)
        atk, hp = atk + a, hp + h
    return atk, hp + sum(v for _, v in collar_bonuses(duel, side, slot))


def recalc_positions(duel: Duel, log: list[Event]) -> None:
    """Reaplica os bonus posicionais nos dois lados.

    Quando o HP maximo muda, o dano sofrido permanece: hp = maximo - dano, nunca
    abaixo de 1 (`hp_deficit` guarda o excesso, para o bonus de volta nao curar).
    Gato com HP <= 0 (morrendo) e ignorado.
    """
    # calcula tudo antes de aplicar: o resultado nao depende da ordem dos slots
    pending = [(side, slot, fc, _bonus(duel, side, slot),
                tuple(c for c, _ in collar_bonuses(duel, side, slot)))
               for side, st in duel.sides.items()
               for slot, fc in enumerate(st.field) if fc is not None and fc.hp > 0]
    for side, slot, fc, (atk, hp), worn in pending:
        for collar in worn:
            if collar not in fc.collar_bonus:
                log.append(CollarTriggered(side, collar, slot))
        fc.collar_bonus = worn
        d_atk, d_hp = atk - fc.pos_atk, hp - fc.pos_hp
        if not d_atk and not d_hp:
            continue
        fc.pos_atk, fc.pos_hp = atk, hp
        fc.atk += d_atk
        if d_hp:
            damage = fc.hp_max - fc.hp + fc.hp_deficit
            fc.hp_max += d_hp
            raw = fc.hp_max - damage
            fc.hp, fc.hp_deficit = max(1, raw), max(0, 1 - raw)
        log.append(PositionChanged(side, slot, fc.atk, fc.hp, fc.hp_max))
