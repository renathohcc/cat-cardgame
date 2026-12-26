"""Coleiras (data/collars.json): passivas da run. Ids que o core sabe executar.

Os numeros vem de `params`. Gatilhos de duelo em core/duel.py, bonus de HP
(Lacinho, Cone) em core/board.py, efeitos entre duelos em core/run.py."""
from __future__ import annotations

from typing import Any

from core.types import Content

__all__ = ["KNOWN_COLLARS", "collar_params"]

GUIZO = "guizo"
TACHINHAS = "tachinhas"
PLAQUINHA_DE_PRATA = "plaquinha-de-prata"
LACINHO = "lacinho"
CONE_DA_VERGONHA = "cone-da-vergonha"
ANTIPULGAS = "antipulgas"
PEITORAL = "peitoral"
COLEIRA_NEON = "coleira-neon"

KNOWN_COLLARS = frozenset({
    GUIZO, TACHINHAS, PLAQUINHA_DE_PRATA, LACINHO, CONE_DA_VERGONHA, ANTIPULGAS,
    PEITORAL, COLEIRA_NEON})


def collar_params(content: Content, collar_id: str) -> dict[str, Any]:
    return content.collars[collar_id]["params"]
