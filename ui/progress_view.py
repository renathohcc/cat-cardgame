"""Textos da progressao (marcos, desbloqueios, torneios). Puro (sem pygame), sem regra:
tudo vem de `core` (`milestones_status`, `milestone_info`) e de `data/`."""
from __future__ import annotations

from typing import Any

from core import Content

STAGE_NAME = {"estreia": "ESTREIA", "liga": "LIGA REGIONAL"}
STAGE_PLACE = {"estreia": "Torneio do beco", "liga": "O torneio grande"}
ESTREIA_UNLOCK = "Liga Regional, breed e melhorias de vida"
LIGA_LOCKED = "Bloqueada: vença a Estreia primeiro."
BREED_HINT = "Breed e melhorias de vida: vença a Estreia."


def _name(table: dict[str, dict[str, Any]], key: str) -> str:
    return table.get(key, {}).get("nome", key)


def stage_mapgen(content: Content, stage: str) -> dict[str, Any]:
    """Configuracao do mapa do torneio (data/run.json + o que a Estreia troca)."""
    gen = content.run.get("mapgen") or {}
    if stage == "estreia" and content.progression:
        return {**gen, **content.progression["estreia"]["mapgen"]}
    return gen


def boss_id(content: Content, stage: str) -> str:
    ids = stage_mapgen(content, stage).get("enemies", {}).get("chefe") or [""]
    return ids[0]


def stage_summary(content: Content, stage: str) -> str:
    """Frase do cartao do torneio: paradas, o que ha no caminho e quem espera no fim."""
    gen = stage_mapgen(content, stage)
    boss = _name(content.enemies, boss_id(content, stage))
    stops = f"{gen.get('layers', '?')} paradas"
    if stage == "estreia":
        word = {"batalha": "batalha", "descanso": "descanso"}
        choices = [word.get(t, t) for t, w in gen.get("node_weights", {}).items() if w > 0]
        return f"{stops}. Antes da final: {' ou '.join(choices)}. Final contra {boss}."
    extras = []
    if gen.get("elite_max"):
        extras.append("elite")
    if gen.get("elite_collar_options"):
        extras.append("coleiras")
    extras.append(f"a chefe {boss}")
    return f"{stops}, com {', '.join(extras[:-1])} e {extras[-1]}." if len(extras) > 1 \
        else f"{stops}, com {extras[0]}."


def unlock_lines(content: Content, milestone: dict[str, Any]) -> list[str]:
    """Uma linha por tipo do que o marco libera."""
    if milestone["trigger"]["type"] == "win_estreia":
        return [ESTREIA_UNLOCK]
    u = milestone.get("unlocks", {})
    cards = {**content.effects, **content.specials}
    out = []
    for kind, label, table in (("tricks", "Truque", cards), ("collars", "Coleira", content.collars),
                               ("specials", "Espírito", content.specials),
                               ("effects", "Carta no draft", cards)):
        ids = u.get(kind, [])
        if ids:
            plural = label if len(ids) == 1 else label.replace("Carta", "Cartas").replace("Truque", "Truques") \
                .replace("Coleira", "Coleiras").replace("Espírito", "Espíritos")
            out.append(f"{plural}: {', '.join(_name(table, i) for i in ids)}")
    return out


def trigger_text(milestone: dict[str, Any], runs_done: int = 0) -> str:
    t = milestone["trigger"]
    kind, value = t["type"], t.get("value")
    if kind == "runs_completed":
        return f"Conclua {value} runs ({min(runs_done, value)}/{value})"
    return {"win_estreia": "Vença a Estreia", "win_elite": "Vença uma elite na Liga",
            "reach_layer": f"Chegue à parada {value} da Liga", "first_litter": "Tenha a primeira ninhada",
            "reach_boss": "Chegue à chefe da Liga"}.get(kind, kind)
