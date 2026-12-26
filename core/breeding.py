"""Breed e filhotes (Fase 5c) + racao, casais paralelos e gatil cheio (Fase 10a)."""
from __future__ import annotations

from dataclasses import dataclass, field
from random import Random
from typing import Any

from core.cats import roll_mania
from core.collection import available_cats, get_cat
from core.content import player_deck_size
from core.kennel import couples_allowed, kennel_over_limit
from core.prestige import update_prestige
from core.progression import BREED_LOCKED_REASON, breed_unlocked, reach_milestones
from core.rations import (ParentChoice, breed_runs_for, check_choice, choice_from_dict,
                          choice_to_dict, mutation_for)
from core.save import SaveData, format_cat_id, register_dex
from core.shop import ration_stock
from core.types import Cat, Content, IllegalAction

__all__ = ["RunAftermath", "can_breed", "can_start_breed", "start_breed",
           "advance_after_run", "breeding_status", "cancel_breed", "breed_cfg",
           "initial_runs"]


@dataclass
class RunAftermath:
    born: list[Cat] = field(default_factory=list)
    grown: list[Cat] = field(default_factory=list)
    couples_done: list[tuple[str, str]] = field(default_factory=list)  # (male_id, female_id)
    milestones: list[str] = field(default_factory=list)   # marcos alcancados agora


def breed_cfg(content: Content) -> dict[str, Any]:
    cfg = content.rules.get("breed", {}) or {}
    return {
        "mutation_chance": _num(cfg.get("mutation_chance"), 0.07),
        "base_runs": int(_num(cfg.get("base_runs"), 2)),
        "growth_runs": int(_num(cfg.get("growth_runs"), 2)),
        "litter_min": int(_num(cfg.get("litter_min"), 1)),
        "litter_max": int(_num(cfg.get("litter_max"), 3)),
        "mother_breed_chance": _num(cfg.get("mother_breed_chance"), 0.6),
        "min_nodes_for_run_count": int(_num(cfg.get("min_nodes_for_run_count"), 1)),
        # nunca abaixo do numero de gatos do deck do jogador
        "min_adults_after_breed": max(player_deck_size(content),
                                      int(_num(cfg.get("min_adults_after_breed"), 0))),
        "iv_max": int((content.rules.get("stats", {}) or {}).get("iv_max", 5)),
    }


def _num(v: Any, default: float) -> float:
    return default if v is None else v


def _in_breeding(save: SaveData, cat_id: str) -> bool:
    return any(cat_id in (b["male"], b["female"]) for b in save.breeding)


def can_breed(content: Content, save: SaveData, male_id: str,
              female_id: str) -> tuple[bool, str]:
    """(ok, motivo em portugues). Motivo vazio quando ok."""
    if not breed_unlocked(content, save):
        return False, BREED_LOCKED_REASON
    if male_id == female_id:
        return False, "Um gato não pode formar casal com ele mesmo."
    by_id = {c.id: c for c in save.cats}
    male, female = by_id.get(male_id), by_id.get(female_id)
    if male is None or female is None:
        return False, "Gato inexistente."
    if male.sex != "M" or female.sex != "F":
        return False, "O casal precisa de um macho e uma fêmea."
    for c in (male, female):
        if c.stage != "adult":
            return False, "Filhotes não podem fazer breed."
        if _in_breeding(save, c.id):
            return False, "Gato já está em um casal."
        if c.rest_runs_left != 0:
            return False, "Gato em descanso."
    need = breed_cfg(content)["min_adults_after_breed"]
    if len(available_cats(save)) - 2 < need:
        return False, f"Precisa manter {need} adultos disponíveis."
    return True, ""


def initial_runs(content: Content, ration_id: str | None = None) -> int:
    """Runs de um breed recem-aberto (a Racao Veloz encurta)."""
    return breed_runs_for(content, breed_cfg(content)["base_runs"], ration_id)


def can_start_breed(content: Content, save: SaveData, male_id: str, female_id: str,
                    ration: str | None = None,
                    choice: ParentChoice | None = None) -> tuple[bool, str]:
    """(ok, motivo): `can_breed` + gatil sem excesso + casais paralelos + racao."""
    return _check_start(content, save, male_id, female_id, ration, choice, True)


def _check_start(content: Content, save: SaveData, male_id: str, female_id: str,
                 ration: str | None, choice: ParentChoice | None,
                 limits: bool) -> tuple[bool, str]:
    ok, reason = can_breed(content, save, male_id, female_id)
    if not ok:
        return False, reason
    try:
        check_choice(content, ration, choice)
    except IllegalAction as e:
        return False, str(e)
    if ration is not None and ration_stock(save, ration) < 1:
        return False, "Sem essa ração no estoque."
    if limits and content.shop:
        if kennel_over_limit(content, save):
            return False, "Gatil acima do limite: doe gatos antes de abrir outro breed."
        if len(save.breeding) >= couples_allowed(content, save):
            return False, "Todos os cercados de casal estão ocupados."
    return True, ""


def start_breed(content: Content, save: SaveData, male_id: str, female_id: str,
                ration: str | None = None, choice: ParentChoice | None = None,
                enforce_limits: bool = True) -> None:
    """Abre o breed. `ration` (id de shop.json) e opcional; gasta 1 do estoque e
    grava no casal. A Racao Escolha exige `choice`. Por padrao (`enforce_limits=True`)
    valem tambem o limite do gatil e `couples_allowed`; `False` desliga de forma
    explicita (migracao, simulador, testes)."""
    ok, reason = _check_start(content, save, male_id, female_id, ration, choice,
                              enforce_limits)
    if not ok:
        raise IllegalAction(reason)
    if ration is not None:
        save.rations[ration] = ration_stock(save, ration) - 1
    save.breeding.append({"male": male_id, "female": female_id,
                          "runs_left": initial_runs(content, ration),
                          "ration": ration,
                          "ration_choice": choice_to_dict(choice)})
    save.deck = [i for i in save.deck if i not in (male_id, female_id)]


def cancel_breed(content: Content, save: SaveData, male_id: str, female_id: str) -> None:
    """Cancela sem custo, so se ainda nao passou nenhuma run (a racao volta ao
    estoque). Pais nao voltam ao deck."""
    for i, b in enumerate(save.breeding):
        if b["male"] == male_id and b["female"] == female_id:
            ration = b.get("ration")
            if b["runs_left"] != initial_runs(content, ration):
                raise IllegalAction("Breed já em andamento, não dá para cancelar.")
            if ration is not None:
                save.rations[ration] = ration_stock(save, ration) + 1
            save.breeding.pop(i)
            return
    raise IllegalAction("Casal não encontrado.")


def breeding_status(save: SaveData, content: Content | None = None) -> list[dict[str, Any]]:
    """Para a UI: [{"male": Cat, "female": Cat, "runs_left": int, "ration": id|None,
    "choice": ParentChoice|None}] (ration/choice so resolvem com `content`)."""
    out = []
    for b in save.breeding:
        ration, choice = b.get("ration"), choice_from_dict(b.get("ration_choice"))
        out.append({"male": get_cat(save, b["male"]), "female": get_cat(save, b["female"]),
                    "runs_left": b["runs_left"], "ration": ration, "choice": choice})
    return out


def _kitten_iv(rng: Random, father_iv: int, mother_iv: int, mutation: float,
               cap: int = 5) -> int:
    iv = father_iv if rng.random() < 0.5 else mother_iv
    if rng.random() < mutation:
        iv = min(cap, iv + 1)
    return iv


def _kitten_mania(content: Content, rng: Random, male: Cat, female: Cat,
                  choice: ParentChoice | None) -> str | None:
    """Racao Escolha: a mania do pai escolhido. Senao, rules.manias: mae, pai ou
    uma nova entre todas. Pai sem mania cai no sorteio uniforme."""
    if not content.manias:
        return None
    if choice is not None:
        chosen = male.mania if choice.parent == "father" else female.mania
    else:
        cfg = content.rules["manias"]
        roll = rng.random()
        if roll < cfg["mother_chance"]:
            chosen = female.mania
        elif roll < cfg["mother_chance"] + cfg["father_chance"]:
            chosen = male.mania
        else:
            chosen = None
    return chosen or roll_mania(content, rng)


def _birth(content: Content, save: SaveData, rng: Random, male: Cat, female: Cat,
           cfg: dict[str, Any], ration: str | None = None,
           choice: ParentChoice | None = None) -> list[Cat]:
    n = rng.randint(cfg["litter_min"], cfg["litter_max"])
    mutation = mutation_for(content, cfg["mutation_chance"], ration)
    generation = max(male.generation, female.generation) + 1
    kittens: list[Cat] = []
    for _ in range(n):
        breed = female.breed if rng.random() < cfg["mother_breed_chance"] else male.breed
        sex = rng.choice(("M", "F"))
        nature = rng.choice(list(content.natures))
        iv_atk = _kitten_iv(rng, male.iv_atk, female.iv_atk, mutation, cfg["iv_max"])
        iv_hp = _kitten_iv(rng, male.iv_hp, female.iv_hp, mutation, cfg["iv_max"])
        cat = Cat(id=format_cat_id(save.next_cat_id), breed=breed, sex=sex,
                  nature=nature, iv_atk=iv_atk, iv_hp=iv_hp, stage="kitten",
                  rest_runs_left=0, runs_as_kitten=0, generation=generation,
                  parents=[male.id, female.id],
                  mania=_kitten_mania(content, rng, male, female, choice))
        save.next_cat_id += 1
        save.cats.append(cat)
        register_dex(save, cat)
        kittens.append(cat)
    return kittens


def advance_after_run(content: Content, save: SaveData, rng: Random,
                      nodes_cleared: int) -> RunAftermath:
    """Avanca breeds e crescimento uma vez por run concluida (nos vencidos >=
    min_nodes_for_run_count). Chame ANTES de create_adoption e grave uma vez so."""
    out = RunAftermath()
    cfg = breed_cfg(content)
    if nodes_cleared < cfg["min_nodes_for_run_count"]:
        return out
    for c in save.cats:  # filhotes ja existentes (os recem-nascidos ficam de fora)
        if c.stage == "kitten":
            c.runs_as_kitten += 1
            if c.runs_as_kitten >= cfg["growth_runs"]:
                c.stage = "adult"
                out.grown.append(c)
    remaining: list[dict[str, Any]] = []
    for b in save.breeding:
        b["runs_left"] = max(0, b["runs_left"] - 1)
        if b["runs_left"] > 0:
            remaining.append(b)
            continue
        ration, choice = b.get("ration"), choice_from_dict(b.get("ration_choice"))
        out.born += _birth(content, save, rng, get_cat(save, b["male"]),
                           get_cat(save, b["female"]), cfg, ration, choice)
        out.couples_done.append((b["male"], b["female"]))
    save.breeding = remaining
    if out.born:
        out.milestones = reach_milestones(content, save, {"first_litter"}, runs=False)
    update_prestige(content, save)     # filhotes podem completar o marco de racas
    return out
