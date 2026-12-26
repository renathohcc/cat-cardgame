"""Adocao pos-run, doacao e moedas (Fase 5b). Sem breed/filhotes (5c)."""
from __future__ import annotations

from random import Random
from typing import Any

from core.cats import roll_cat
from core.collection import available_cats, get_cat
from core.content import player_deck_size
from core.kennel import can_adopt
from core.prestige import update_prestige
from core.save import SaveData, format_cat_id, register_dex
from core.types import Cat, Content, IllegalAction

__all__ = ["adoption_weights", "adoption_count", "donation_value", "create_adoption",
           "adopt", "donate_offer", "donate_cat", "can_donate", "has_pending_adoption", "room_candidates"]

_MAX_TRIES = 200
_VICTORY = ("vitoria", "victory")


def _cfg(content: Content) -> dict[str, Any]:
    return content.rules.get("adoption", {}) or {}


def _base_weights(content: Content) -> dict[int, int]:
    w = content.rules["iv_weights"]
    if any(v is None for v in w.values()):
        raise ValueError("rules.iv_weights tem pesos null")
    return {int(k): int(v) for k, v in w.items()}


def adoption_weights(content: Content, nodes_cleared: int) -> dict[int, int]:
    """Pesos de IV da oferta: cada no desloca `iv_shift_per_node` de `from` para `to`."""
    cfg = _cfg(content)
    per = int(cfg.get("iv_shift_per_node", 2))
    src, dst = int(cfg.get("iv_shift_from", 1)), int(cfg.get("iv_shift_to", 5))
    w = _base_weights(content)
    moved = min(w.get(src, 0), per * max(0, nodes_cleared))
    w[src] = w.get(src, 0) - moved
    w[dst] = w.get(dst, 0) + moved
    return w


def adoption_count(content: Content, nodes_cleared: int, result: str) -> int:
    cfg = _cfg(content)
    n = max(0, nodes_cleared) // max(1, int(cfg.get("nodes_per_cat", 2)))
    if result in _VICTORY:
        n += int(cfg.get("victory_bonus_cats", 2))
    return n


def donation_value(content: Content, cat: Cat) -> int:
    cfg = _cfg(content)
    table = cfg.get("donation_by_iv_sum") or []
    total = cat.iv_atk + cat.iv_hp
    best_min, value = None, 0
    for row in table:
        m = int(row["min_sum"])
        if m <= total and (best_min is None or m > best_min):
            best_min, value = m, int(row["coins"])
    if cat.stage == "kitten":
        value = int(value * float(cfg.get("kitten_donation_factor", 0.5)))
    if is_bred(cat):
        value = int(value * _bred_multiplier(content))
    return value


def is_bred(cat: Cat) -> bool:
    """Nascido de breed: geracao >= 2 ou com pais. Adotado (G1) nao e."""
    return cat.generation >= 2 or bool(cat.parents)


def _bred_multiplier(content: Content) -> float:
    cfg = _cfg(content)
    raw = cfg.get("donation_bred_multiplier", content.rules.get("donation_bred_multiplier", 1))
    return float(raw)


def has_pending_adoption(save: SaveData) -> bool:
    return bool(save.pending_adoption and save.pending_adoption["cats"])


def _sum(c: Cat) -> int:
    return c.iv_atk + c.iv_hp


def _high_cat(content: Content, rng: Random, weights: dict[int, int],
              high: int) -> Cat:
    """Gato com soma >= high: rejeicao limitada, depois eleva IVs deterministicamente."""
    cat = roll_cat(content, rng, iv_weights=weights)
    for _ in range(_MAX_TRIES):
        if _sum(cat) >= high:
            return cat
        cat = roll_cat(content, rng, iv_weights=weights)
    while _sum(cat) < high and (cat.iv_atk < 5 or cat.iv_hp < 5):
        if cat.iv_atk <= cat.iv_hp and cat.iv_atk < 5:
            cat.iv_atk += 1
        else:
            cat.iv_hp += 1
    return cat


def create_adoption(content: Content, save: SaveData, rng: Random, result: str,
                    nodes_cleared: int) -> None:
    if has_pending_adoption(save):
        raise IllegalAction("ja existe uma adocao pendente")
    cfg = _cfg(content)
    high = int(cfg.get("high_iv_sum", 8))
    pity_runs = int(cfg.get("pity_runs", 5))
    weights = adoption_weights(content, nodes_cleared)
    cats = [roll_cat(content, rng, iv_weights=weights)
            for _ in range(adoption_count(content, nodes_cleared, result))]
    if cats:  # oferta vazia nao cria gato nem mexe no pity
        if save.pity.get("runs_without_high_iv", 0) >= pity_runs \
                and not any(_sum(c) >= high for c in cats):
            low = min(range(len(cats)), key=lambda i: _sum(cats[i]))
            cats[low] = _high_cat(content, rng, weights, high)
        if any(_sum(c) >= high for c in cats):
            save.pity["runs_without_high_iv"] = 0
        else:
            save.pity["runs_without_high_iv"] = save.pity.get("runs_without_high_iv", 0) + 1
    for c in cats:
        c.id = format_cat_id(save.next_cat_id)
        save.next_cat_id += 1
    save.progress["best_distance"] = max(save.progress.get("best_distance", 0),
                                         nodes_cleared)
    save.pending_adoption = ({"cats": cats, "result": result,
                              "nodes_cleared": nodes_cleared} if cats else None)


def _take(save: SaveData, cat_id: str) -> Cat:
    if not has_pending_adoption(save):
        raise IllegalAction("nao ha adocao pendente")
    cats = save.pending_adoption["cats"]  # type: ignore[index]
    for i, c in enumerate(cats):
        if c.id == cat_id:
            cats.pop(i)
            if not cats:
                save.pending_adoption = None
            return c
    raise IllegalAction(f"gato {cat_id!r} nao esta na oferta")


def adopt(content: Content, save: SaveData, cat_id: str,
          enforce_capacity: bool = True) -> Cat:
    """Adota um gato da oferta. Por padrao (`enforce_capacity=True`) o
    gatil cheio recusa (IllegalAction): libere vaga com `donate_cat` (um gato da
    colecao, ver `room_candidates`) ou doe o novo com `donate_offer`. O gato nunca
    se perde sozinho: ao recusar, a oferta fica intacta. `enforce_capacity=False`
    desliga o limite de forma explicita (migracao, simulador, testes)."""
    if enforce_capacity and content.shop:
        if not any(c.id == cat_id for c in (save.pending_adoption or {"cats": []})["cats"]):
            raise IllegalAction(f"gato {cat_id!r} nao esta na oferta")
        ok, reason = can_adopt(content, save)
        if not ok:
            raise IllegalAction(reason)
    cat = _take(save, cat_id)
    save.cats.append(cat)
    register_dex(save, cat)
    update_prestige(content, save)
    return cat


def room_candidates(content: Content, save: SaveData) -> list[Cat]:
    """Gatos da colecao que podem ser doados para abrir vaga (`can_donate`: fora de
    breed e sobrando um deck de adultos disponiveis). O gato novo sempre pode ser doado."""
    return [c for c in save.cats if can_donate(content, save, c.id)[0]]


def donate_offer(content: Content, save: SaveData, cat_id: str) -> int:
    cat = _take(save, cat_id)
    value = donation_value(content, cat)
    save.coins += value
    return value


def can_donate(content: Content, save: SaveData, cat_id: str) -> tuple[bool, str]:
    """(ok, motivo em portugues). Motivo vazio quando ok."""
    if not any(c.id == cat_id for c in save.cats):
        return False, "Gato inexistente."
    if any(cat_id in (b.get("male"), b.get("female")) for b in save.breeding):
        return False, "Gato em breed."
    size = player_deck_size(content)
    if len([c for c in available_cats(save) if c.id != cat_id]) < size:
        return False, f"Precisa manter {size} adultos disponíveis."
    return True, ""


def donate_cat(content: Content, save: SaveData, cat_id: str) -> int:
    ok, reason = can_donate(content, save, cat_id)
    if not ok:
        raise IllegalAction(reason)
    cat = get_cat(save, cat_id)
    value = donation_value(content, cat)
    save.cats = [c for c in save.cats if c.id != cat_id]
    save.deck = [i for i in save.deck if i != cat_id]
    save.legacy_capacity = min(save.legacy_capacity, len(save.cats))
    save.coins += value
    return value
