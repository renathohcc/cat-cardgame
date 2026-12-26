"""Eventos de mania no duelo: agrupamento em beats, linha do registro, efeito visual e a
atualizacao da copia exibida (`Controller.shown`). So exibicao; o estado real e o do `core`.
"""
from __future__ import annotations

from typing import Any

from core.types import (CatMoved, CatSurvived, Content, DuelView, ManiaExpired, ManiaTriggered,
                        PositionChanged)
from core.manias import DORMINHOCO, FA_DE_CAIXA, SETE_VIDAS, TERRITORIAL, ZOOMIES
from ui import mania as M, text as T

MANIA_LIFE = 1.3                  # quanto o aviso fica na tela (o beat e curto)
MOVE_LIFE = 0.3
_ENDED = {FA_DE_CAIXA: "SAIU DA CAIXA", DORMINHOCO: "ACORDOU"}


def kind_of(ev: Any) -> str | None:
    """Tipo de beat do evento ("join" = junto do anterior); None = nao e de mania."""
    if isinstance(ev, CatMoved):
        return "move"
    if isinstance(ev, CatSurvived):
        return "result"
    if isinstance(ev, (ManiaExpired, PositionChanged)):
        return "join"
    if isinstance(ev, ManiaTriggered):
        if ev.mania == ZOOMIES:
            return "move"
        if ev.mania == SETE_VIDAS:
            return "result"                            # no mesmo beat do golpe
        if ev.mania in (DORMINHOCO, TERRITORIAL):
            return "join"
        return "ManiaTriggered"
    return None


def _who(shown: DuelView, side: str, slot: int, fallen: dict) -> str:
    fc = T.side_view(shown, side).field[slot]
    name = T.label(fc.card) if fc is not None else fallen.get((side, slot), "gato")
    return f"{name} ({T.owner_tag(side)})"


def mania_line(ev: Any, shown: DuelView, content: Content, fallen: dict) -> tuple[str, str] | None:
    """Linha do registro, lida ANTES de aplicar o evento. None = nao registra."""
    if isinstance(ev, ManiaTriggered):
        if ev.mania == ZOOMIES:                        # o CatMoved conta a historia
            return None
        fc = T.side_view(shown, ev.side).field[ev.slot]
        if ev.mania == DORMINHOCO and fc is not None and not fc.napped:
            return (f"{_who(shown, ev.side, ev.slot, fallen)} dorme: {M.name(content, ev.mania)}", ev.side)
        return (f"{_who(shown, ev.side, ev.slot, fallen)}: {M.name(content, ev.mania)}", ev.side)
    if isinstance(ev, ManiaExpired):
        what = "saiu da caixa" if ev.mania == FA_DE_CAIXA else "acordou"
        return (f"{_who(shown, ev.side, ev.slot, fallen)} {what}", ev.side)
    if isinstance(ev, CatMoved):
        return (f"{_who(shown, ev.side, ev.from_slot, fallen)} corre: Zoomies", ev.side)
    if isinstance(ev, CatSurvived):
        return (f"{_who(shown, ev.side, ev.slot, fallen)} fica com {ev.hp_left} HP", "good")
    return None


def fx_args(ev: Any, content: Content) -> dict[str, Any] | None:
    """Argumentos de `controller.Fx` do evento de mania, ou None."""
    if isinstance(ev, ManiaTriggered):
        return dict(kind="mania", side=ev.side, slot=ev.slot, life=MANIA_LIFE,
                    text=M.name(content, ev.mania), data=ev.mania)
    if isinstance(ev, ManiaExpired):
        return dict(kind="mania", side=ev.side, slot=ev.slot, life=0.9,
                    text=_ENDED.get(ev.mania, M.name(content, ev.mania)), data=ev.mania)
    if isinstance(ev, CatMoved):
        return dict(kind="move", side=ev.side, slot=ev.to_slot, life=MOVE_LIFE, data=ev.from_slot)
    return None


def apply(ctrl: Any, ev: Any) -> bool:
    """Atualiza `ctrl.shown` para os eventos de mania/posicao. False = nao era um deles."""
    if not isinstance(ev, (ManiaTriggered, ManiaExpired, CatMoved, CatSurvived, PositionChanged)):
        return False
    field = T.side_view(ctrl.shown, ev.side).field
    if isinstance(ev, CatMoved):
        field[ev.to_slot], field[ev.from_slot] = field[ev.from_slot], None
        return True
    fc = field[ev.slot]
    if isinstance(ev, ManiaTriggered):
        ctrl._zooming = ev.mania == ZOOMIES
    if fc is None:
        return True
    if isinstance(ev, PositionChanged):
        fc.atk, fc.hp, fc.hp_max = ev.atk, ev.hp_left, ev.hp_max
    elif isinstance(ev, CatSurvived):
        fc.hp = ev.hp_left
        fc.revives_used += 1
    elif isinstance(ev, ManiaTriggered):
        if ev.mania == DORMINHOCO and not fc.napped:
            fc.napped, fc.asleep, fc.ready = True, True, False
    elif ev.mania == FA_DE_CAIXA:
        fc.boxed = False
    elif ev.mania == DORMINHOCO:
        fc.asleep = False
    return True
