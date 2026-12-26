"""Progressao do criador iniciante (data/progression.json). Puro, sem sorteio.

O progresso mora em `save.progress`: `estreia_vencida`, `hp_level`, `milestones`
e `runs_completed`. As funcoes que recebem `progress` aceitam esse dict (ou um
montado a mao, ex.: perfis do simulador). `progress=None` = sem bloqueios (tudo
liberado). Conteudo sem progression.json = sem progressao (tudo liberado)."""
from __future__ import annotations

import copy
from typing import Any, Iterable

from core.types import Content, IllegalAction

__all__ = ["STAGES", "POOL_KINDS", "ESTREIA", "LIGA", "BREED_LOCKED_REASON",
           "default_progress", "estreia_won", "available_stages", "default_stage",
           "breed_unlocked", "unlocked", "unlocked_tricks", "hp_level", "run_hp",
           "next_hp_upgrade", "can_buy_hp_upgrade", "buy_hp_upgrade",
           "milestone_info", "milestones_status", "reach_milestones", "tutorial_texts"]

ESTREIA = "estreia"
LIGA = "liga"
STAGES = (ESTREIA, LIGA)
POOL_KINDS = ("tricks", "effects", "specials", "collars")
BREED_LOCKED_REASON = "Vença a Estreia para liberar o criatório."


def default_progress() -> dict[str, Any]:
    return {"estreia_vencida": False, "hp_level": 0, "milestones": [], "runs_completed": 0}


def estreia_won(content: Content, progress: dict[str, Any] | None) -> bool:
    if content.progression is None or progress is None:
        return True
    return bool(progress.get("estreia_vencida", False))


def breed_unlocked(content: Content, save: Any) -> bool:
    """Breed e melhorias de HP abrem juntos, ao vencer a Estreia."""
    return estreia_won(content, save.progress)


def available_stages(content: Content, progress: dict[str, Any] | None) -> list[str]:
    """Torneios jogaveis (a Estreia pode ser rejogada depois de vencida)."""
    if content.progression is None:
        return [LIGA]
    return list(STAGES) if estreia_won(content, progress) else [ESTREIA]


def default_stage(content: Content, progress: dict[str, Any] | None) -> str:
    return LIGA if estreia_won(content, progress) else ESTREIA


# ------------------------------------------------------------ pools
def _milestones(content: Content) -> list[dict[str, Any]]:
    return (content.progression or {}).get("milestones", [])


def _dedup(ids: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(ids))


def _all_content(content: Content) -> dict[str, list[str]]:
    tricks = (content.rules.get("player_deck") or {}).get("tricks", [])
    return {"tricks": list(tricks), "effects": list(content.effects),
            "specials": list(content.specials), "collars": list(content.collars)}


def unlocked(content: Content, progress: dict[str, Any] | None = None
             ) -> dict[str, list[str]]:
    """Ids liberados por tipo (`POOL_KINDS`): os iniciais mais os dos marcos
    alcancados (todos os marcos se `progress` for None)."""
    cfg = content.progression
    if cfg is None:
        return _all_content(content)
    reached = None if progress is None else set(progress.get("milestones", []))
    out = {k: list(cfg["start"][k]) for k in POOL_KINDS}
    for m in _milestones(content):
        if reached is None or m["id"] in reached:
            for kind, ids in m["unlocks"].items():
                out[kind] += ids
    return {k: _dedup(v) for k, v in out.items()}


def unlocked_tricks(content: Content, progress: dict[str, Any] | None = None) -> list[str]:
    """Truques que entram no deck da run, alem dos gatos."""
    return unlocked(content, progress)["tricks"]


# ------------------------------------------------------------ HP
def _upgrades(content: Content) -> list[dict[str, Any]]:
    return (content.progression or {}).get("hp_upgrades", [])


def hp_level(progress: dict[str, Any] | None) -> int:
    return int((progress or {}).get("hp_level", 0))


def run_hp(content: Content, progress: dict[str, Any] | None = None,
           stage: str | None = None) -> int:
    """HP maximo do Lider no inicio da run: base (rules.run_hp) ou o do nivel.
    Com `stage="estreia"` e `estreia.run_hp` no progression.json, vale o maior."""
    hp = _level_hp(content, progress)
    if stage == ESTREIA and content.progression:
        hp = max(hp, int(content.progression["estreia"].get("run_hp", 0)))
    return hp


def _level_hp(content: Content, progress: dict[str, Any] | None) -> int:
    level = hp_level(progress)
    for up in _upgrades(content):
        if up["level"] == level:
            return int(up["hp"])
    if level:
        raise ValueError(f"nivel de HP inexistente: {level}")
    return int(content.rules.get("run_hp", {}).get("leader_hp",
                                                   content.rules["duel"]["leader_hp"]))


def next_hp_upgrade(content: Content, save: Any) -> dict[str, Any] | None:
    """Proxima melhoria `{"level","hp","price"}`; None = nivel maximo."""
    level = hp_level(save.progress) + 1
    return next((dict(u) for u in _upgrades(content) if u["level"] == level), None)


def can_buy_hp_upgrade(content: Content, save: Any) -> tuple[bool, str]:
    up = next_hp_upgrade(content, save)
    if up is None:
        return False, "Vida no nível máximo."
    if not breed_unlocked(content, save):
        return False, "Vença a Estreia para liberar as melhorias."
    if save.coins < up["price"]:
        return False, f"Moedas insuficientes: faltam {up['price'] - save.coins}."
    return True, ""


def buy_hp_upgrade(content: Content, save: Any) -> dict[str, Any]:
    """Compra o proximo nivel e devolve a melhoria. Nao altera o save se falhar."""
    ok, reason = can_buy_hp_upgrade(content, save)
    if not ok:
        raise IllegalAction(reason)
    up = next_hp_upgrade(content, save)
    assert up is not None
    save.coins -= up["price"]
    save.progress["hp_level"] = up["level"]
    return up


# ------------------------------------------------------------ marcos
def milestone_info(content: Content, milestone_id: str) -> dict[str, Any]:
    """`{"id","nome","trigger","unlocks"}` (copia) para a UI avisar."""
    for m in _milestones(content):
        if m["id"] == milestone_id:
            return copy.deepcopy(m)
    raise ValueError(f"marco inexistente: {milestone_id!r}")


def milestones_status(content: Content, save: Any) -> list[dict[str, Any]]:
    """Todos os marcos, na ordem do JSON, com `reached`."""
    done = set(save.progress.get("milestones", []))
    return [{**copy.deepcopy(m), "reached": m["id"] in done} for m in _milestones(content)]


def milestones_met(content: Content, met: set[str], runs_completed: int) -> list[str]:
    """Ids dos marcos cujo gatilho esta em `met` (ou no total de runs), na ordem do
    JSON. Puro: nao registra nada."""
    deepest = max((int(k.split(":")[1]) for k in met if k.startswith("reach_layer:")),
                  default=0)
    out: list[str] = []
    for m in _milestones(content):
        trigger = m["trigger"]
        kind = trigger["type"]
        if kind == "reach_layer":
            hit = deepest >= trigger["value"]
        elif kind == "runs_completed":
            hit = runs_completed >= trigger["value"]
        else:
            hit = kind in met
        if hit:
            out.append(m["id"])
    return out


def reach_milestones(content: Content, save: Any, met: set[str],
                     runs: bool = True) -> list[str]:
    """Registra os marcos ainda nao alcancados cujo gatilho esta em `met` (tipos
    "win_estreia", "win_elite", "first_litter", "reach_boss", e "reach_layer:N"
    para a camada mais funda N). `runs_completed` vem de `save.progress`.
    Devolve os ids novos, na ordem em que entraram."""
    done: list[str] = save.progress.setdefault("milestones", [])
    total = save.progress.get("runs_completed", 0) if runs else 0
    new = [i for i in milestones_met(content, met, total) if i not in done]
    done += new
    return new


def tutorial_texts(content: Content) -> dict[str, Any]:
    """Frases do tutorial (`duelo_1`, `duelo_2`, `mapa`, `draft`, `adocao`, `breed`)."""
    return copy.deepcopy((content.progression or {}).get("tutorial", {}))
