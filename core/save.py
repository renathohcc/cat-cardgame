"""Save local (CONTRATOS 1.9): dados da colecao e progresso. Sem run em andamento."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from random import Random
from typing import Any

from core.cats import roll_cat, roll_mania
from core.content import player_deck_size
from core.progression import default_progress, milestones_met
from core.types import Cat, Content, NightState

__all__ = ["SaveData", "new_game", "save_to_dict", "save_from_dict",
           "write_save", "read_save", "meta_cfg", "start_cats", "name_max_length",
           "SCHEMA_VERSION", "migrate_save_dict"]

SCHEMA_VERSION = 4
_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_V1_KEYS = ("schema_version", "cats", "deck", "coins", "next_cat_id", "breeding",
            "pity", "progress", "dex", "items", "settings")
_KEYS = _V1_KEYS + ("prestige", "areas_unlocked", "rations", "decorations_owned",
                    "first_league_win_claimed", "lifetime")
_OPTIONAL_KEYS = ("pending_adoption", "legacy_capacity", "first_night")
_NIGHT_KEYS = ("step", "duel", "name", "trick", "defeats")
NIGHT_STEPS = ("nome", "duelo", "truque", "festa")
_HISTORY_KEYS = ("runs", "duels_won", "bosses_defeated")
_LIFETIME_KEYS = ("runs_completed", "duels_won")
_CAT_REQUIRED = ("id", "breed", "sex", "nature", "iv_atk", "iv_hp", "stage",
                 "rest_runs_left", "runs_as_kitten", "generation", "parents", "history")
_CAT_KEYS = _CAT_REQUIRED + ("name", "mania")
_OLD_VERSIONS = (1, 2, 3)


@dataclass
class SaveData:
    cats: list[Cat] = field(default_factory=list)
    deck: list[str] = field(default_factory=list)
    coins: int = 0
    next_cat_id: int = 1
    breeding: list[dict[str, Any]] = field(default_factory=list)
    pity: dict[str, Any] = field(default_factory=lambda: {"runs_without_high_iv": 0})
    progress: dict[str, Any] = field(default_factory=lambda: {
        "leagues_cleared": 0, "best_distance": 0, "records": {},
        **default_progress()})
    dex: dict[str, Any] = field(default_factory=lambda: {
        "breeds_seen": [], "perfect_cats": []})
    items: dict[str, Any] = field(default_factory=lambda: {"nature_item": False})
    settings: dict[str, Any] = field(default_factory=dict)
    pending_adoption: dict[str, Any] | None = None   # {cats: [Cat], result, nodes_cleared}
    first_night: NightState | None = None   # Primeira Noite em andamento
    # save v2 (economia)
    prestige: int = 1
    areas_unlocked: list[str] = field(default_factory=list)
    rations: dict[str, int] = field(default_factory=dict)
    decorations_owned: list[str] = field(default_factory=list)
    first_league_win_claimed: bool = False
    lifetime: dict[str, int] = field(default_factory=lambda: {
        "runs_completed": 0, "duels_won": 0})
    legacy_capacity: int = 0            # vagas extras de saves v1 (ausente = 0)
    migrated_from: int | None = None    # versao lida do arquivo, se foi migrado (nao serializa)
    deck_trimmed: int = 0     # gatos tirados do deck ao abrir (deck menor agora; nao serializa)
    # criado por `new_game` nesta sessao (nao serializa: save lido do arquivo e antigo)
    created_now: bool = field(default=False, compare=False)


def register_dex(save: SaveData, cat: Cat) -> None:
    """Registra raca vista e gato perfeito (IV 5/5) na dex, sem duplicar."""
    seen = save.dex.setdefault("breeds_seen", [])
    if cat.breed not in seen:
        seen.append(cat.breed)
    if cat.iv_atk == 5 and cat.iv_hp == 5:
        perfect = save.dex.setdefault("perfect_cats", [])
        if cat.id not in perfect:
            perfect.append(cat.id)


def meta_cfg(content: Content) -> dict[str, Any]:
    return content.rules.get("meta", {}) or {}


def start_cats(content: Content) -> int:
    return int(meta_cfg(content).get("start_cats", 12))


def name_max_length(content: Content) -> int:
    return int(meta_cfg(content).get("name_max_length", 16))


def zero_rations(content: Content | None) -> dict[str, int]:
    """Estoque zerado para cada racao de data/shop.json ({} sem loja)."""
    shop = content.shop if content is not None else {}
    return {r["id"]: 0 for r in (shop or {}).get("rations", [])}


def format_cat_id(n: int) -> str:
    return f"c-{n:06d}"


def new_game(content: Content, rng: Random) -> SaveData:
    """Jogo novo: `start_cats` adultos sorteados; o deck ja vem com eles.

    Com data/progression.json: IV de 1 a `start.iv_max` (pesos de rules.iv_weights)
    e exatamente `start.cats_with_mania` gatos com mania, ao menos um deles no
    deck inicial."""
    save = SaveData(rations=zero_rations(content), created_now=True)
    for cat in _starting_cats(content, rng):
        cat.id = format_cat_id(save.next_cat_id)
        save.next_cat_id += 1
        save.cats.append(cat)
        register_dex(save, cat)
    save.deck = [c.id for c in save.cats][: player_deck_size(content)]
    return save


def _starting_cats(content: Content, rng: Random) -> list[Cat]:
    n = start_cats(content)
    if content.progression is None:
        return [roll_cat(content, rng) for _ in range(n)]
    start = content.progression["start"]
    weights = {int(k): v for k, v in content.rules["iv_weights"].items()
               if int(k) <= start["iv_max"]}
    cats = [roll_cat(content, rng, iv_weights=weights, with_mania=False)
            for _ in range(n)]
    count = min(start["cats_with_mania"], n) if content.manias else 0
    if count:
        first = rng.randrange(min(n, player_deck_size(content)))
        others = rng.sample([i for i in range(n) if i != first], count - 1)
        for i in [first, *others]:
            cats[i].mania = roll_mania(content, rng)
    return cats


# ------------------------------------------------------------ serializacao
def _cat_to_dict(c: Cat) -> dict[str, Any]:
    d = asdict(c)
    d["parents"] = list(c.parents)
    d["history"] = dict(c.history)
    for optional in ("name", "mania"):
        if d.get(optional) is None:
            d.pop(optional, None)
    return d


def save_to_dict(save: SaveData) -> dict[str, Any]:
    cats = [_cat_to_dict(c) for c in save.cats]
    out = {
        "schema_version": SCHEMA_VERSION, "cats": cats, "deck": list(save.deck),
        "coins": save.coins, "next_cat_id": save.next_cat_id,
        "breeding": copy.deepcopy(save.breeding), "pity": copy.deepcopy(save.pity),
        "progress": copy.deepcopy(save.progress), "dex": copy.deepcopy(save.dex),
        "items": copy.deepcopy(save.items), "settings": copy.deepcopy(save.settings),
        "prestige": save.prestige, "areas_unlocked": list(save.areas_unlocked),
        "rations": dict(save.rations), "decorations_owned": list(save.decorations_owned),
        "first_league_win_claimed": save.first_league_win_claimed,
        "lifetime": dict(save.lifetime),
    }
    if save.legacy_capacity > 0:
        out["legacy_capacity"] = save.legacy_capacity
    if save.first_night is not None:
        night = out["first_night"] = asdict(save.first_night)
        if not night["new_game"]:
            del night["new_game"]          # ausente = save antigo
    if save.pending_adoption is not None:
        p = save.pending_adoption
        out["pending_adoption"] = {
            "cats": [_cat_to_dict(c) for c in p["cats"]],
            "result": p["result"], "nodes_cleared": p["nodes_cleared"]}
    return out


def _int(v: Any, where: str, lo: int, hi: int | None = None) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(f"save invalido: {where} deve ser inteiro (veio {v!r})")
    if v < lo or (hi is not None and v > hi):
        faixa = f">= {lo}" if hi is None else f"{lo} a {hi}"
        raise ValueError(f"save invalido: {where} fora da faixa ({faixa}): {v}")
    return v


def _dict(d: dict[str, Any], key: str) -> dict[str, Any]:
    v = d[key]
    if not isinstance(v, dict):
        raise ValueError(f"save invalido: '{key}' deve ser objeto")
    return v


def _id_list(v: Any, where: str) -> list[str]:
    if not isinstance(v, list) or any(not isinstance(i, str) or not _ID_RE.match(i)
                                      for i in v):
        raise ValueError(f"save invalido: {where} deve ser lista de ids")
    return list(v)


def _counters(v: Any, keys: tuple[str, ...], where: str) -> dict[str, int]:
    if not isinstance(v, dict) or set(v) != set(keys):
        raise ValueError(f"save invalido: {where} deve ter exatamente {list(keys)}")
    return {k: _int(v[k], f"{where}.{k}", 0) for k in keys}


def _lineage(d: dict[str, Any], where: str) -> tuple[list[str], dict[str, int]]:
    parents = _id_list(d["parents"], f"{where}.parents")
    if len(parents) not in (0, 2):
        raise ValueError(f"save invalido: {where}.parents deve ter 0 ou 2 ids")
    return parents, _counters(d["history"], _HISTORY_KEYS, f"{where}.history")


def _cat_from_dict(d: Any, i: int, content: Content | None) -> Cat:
    where = f"cats[{i}]"
    if not isinstance(d, dict):
        raise ValueError(f"save invalido: {where} deve ser objeto")
    missing = [k for k in _CAT_REQUIRED if k not in d]
    if missing:
        raise ValueError(f"save invalido: {where} sem campos {missing}")
    extra = [k for k in d if k not in _CAT_KEYS]
    if extra:
        raise ValueError(f"save invalido: {where} com campos desconhecidos {extra}")
    for k in ("id", "breed", "nature"):
        if not isinstance(d[k], str) or not _ID_RE.match(d[k]):
            raise ValueError(f"save invalido: {where}.{k} invalido: {d[k]!r}")
    if d["sex"] not in ("M", "F"):
        raise ValueError(f"save invalido: {where}.sex invalido: {d['sex']!r}")
    if d["stage"] not in ("kitten", "adult"):
        raise ValueError(f"save invalido: {where}.stage invalido: {d['stage']!r}")
    name = d.get("name")
    if "name" in d and (not isinstance(name, str) or not name):
        raise ValueError(f"save invalido: {where}.name deve ser texto nao vazio")
    mania = d.get("mania")
    if "mania" in d and (not isinstance(mania, str) or not _ID_RE.match(mania)):
        raise ValueError(f"save invalido: {where}.mania invalida: {mania!r}")
    if content is not None:
        if content.manias and mania is not None and mania not in content.manias:
            raise ValueError(f"save invalido: {where}: mania inexistente ({mania!r})")
        if d["breed"] not in content.breeds:
            raise ValueError(f"save invalido: {where}: raca inexistente '{d['breed']}'")
        if d["nature"] not in content.natures:
            raise ValueError(f"save invalido: {where}: natureza inexistente '{d['nature']}'")
    parents, history = _lineage(d, where)
    return Cat(id=d["id"], breed=d["breed"], sex=d["sex"], nature=d["nature"],
               generation=_int(d["generation"], f"{where}.generation", 1),
               parents=parents, history=history,
               iv_atk=_int(d["iv_atk"], f"{where}.iv_atk", 1, 5),
               iv_hp=_int(d["iv_hp"], f"{where}.iv_hp", 1, 5),
               stage=d["stage"], name=name, mania=mania,
               rest_runs_left=_int(d["rest_runs_left"], f"{where}.rest_runs_left", 0),
               runs_as_kitten=_int(d["runs_as_kitten"], f"{where}.runs_as_kitten", 0))


def _is_old_version(version: Any) -> bool:
    return (isinstance(version, int) and not isinstance(version, bool)
            and version in _OLD_VERSIONS)


def save_from_dict(d: Any, content: Content | None = None,
                   rng: Random | None = None) -> SaveData:
    """Valida e constroi o SaveData. Com `content`, confere tambem raca/natureza/
    mania existentes e o tamanho maximo do deck. Save v1/v2/v3 e migrado (`rng`: ver
    `migrate_save_dict`; sem `content` as manias nao sao sorteadas). Erro -> ValueError."""
    if not isinstance(d, dict):
        raise ValueError("save invalido: raiz deve ser objeto")
    version = d.get("schema_version")
    migrated_from: int | None = None
    if _is_old_version(version):
        d, migrated_from = migrate_save_dict(d, content, rng), version
    elif version != SCHEMA_VERSION or isinstance(version, bool):
        raise ValueError(f"versao de save desconhecida: {version!r}")
    missing = [k for k in _KEYS if k not in d]
    if missing:
        raise ValueError(f"save invalido: faltam campos {missing}")
    extra = [k for k in d if k not in _KEYS and k not in _OPTIONAL_KEYS]
    if extra:
        raise ValueError(f"save invalido: campos desconhecidos {extra}")
    if not isinstance(d["cats"], list) or not isinstance(d["deck"], list) \
            or not isinstance(d["breeding"], list):
        raise ValueError("save invalido: 'cats', 'deck' e 'breeding' devem ser listas")
    cats = [_cat_from_dict(c, i, content) for i, c in enumerate(d["cats"])]
    by_id: dict[str, Cat] = {}
    for c in cats:
        if c.id in by_id:
            raise ValueError(f"save invalido: id de gato repetido '{c.id}'")
        by_id[c.id] = c
    deck = d["deck"]
    if len(set(map(str, deck))) != len(deck):
        raise ValueError("save invalido: deck com ids repetidos")
    if content is not None and len(deck) > max(content.rules["duel"]["deck_size"],
                                               player_deck_size(content)):
        raise ValueError("save invalido: deck maior que rules.duel.deck_size")
    for cid in deck:
        cat = by_id.get(cid) if isinstance(cid, str) else None
        if cat is None:
            raise ValueError(f"save invalido: deck usa gato inexistente {cid!r}")
        if cat.stage != "adult":
            raise ValueError(f"save invalido: deck usa filhote '{cid}'")
    in_couple: set[str] = set()
    for i, b in enumerate(d["breeding"]):
        if not isinstance(b, dict) or set(b) != {"male", "female", "runs_left", "ration",
                                         "ration_choice"}:
            raise ValueError(f"save invalido: breeding[{i}] malformado")
        if b["male"] not in by_id or b["female"] not in by_id:
            raise ValueError(f"save invalido: breeding[{i}] usa gato inexistente")
        _int(b["runs_left"], f"breeding[{i}].runs_left", 0)
        if b["ration"] is not None and (not isinstance(b["ration"], str)
                                        or not _ID_RE.match(b["ration"])):
            raise ValueError(f"save invalido: breeding[{i}].ration invalida")
        _check_ration_choice(b["ration_choice"], i)
        m, f = by_id[b["male"]], by_id[b["female"]]
        if m.sex != "M" or f.sex != "F":
            raise ValueError(f"save invalido: breeding[{i}] sem macho e femea")
        if m.stage != "adult" or f.stage != "adult":
            raise ValueError(f"save invalido: breeding[{i}] com filhote")
        for cid in (m.id, f.id):
            if cid in in_couple:
                raise ValueError(f"save invalido: gato '{cid}' em mais de um casal")
            in_couple.add(cid)
    for cid in deck:
        if cid in in_couple:
            raise ValueError(f"save invalido: gato '{cid}' esta no deck e em um casal "
                             "de criatorio ao mesmo tempo")
    next_id = _int(d["next_cat_id"], "next_cat_id", 1)
    pending = _pending_from_dict(d.get("pending_adoption"), content, by_id)
    all_ids = list(by_id)
    if pending is not None:
        all_ids += [c.id for c in pending["cats"]]
    for cid in all_ids:
        m = re.fullmatch(r"c-(\d+)", cid)
        if m and int(m.group(1)) >= next_id:
            raise ValueError(f"save invalido: next_cat_id ({next_id}) <= id existente '{cid}'")
    if pending is not None and content is not None and content.manias \
            and any(c.mania is None for c in pending["cats"]):
        raise ValueError("save invalido: pending_adoption com gato sem mania")
    pity, progress = _dict(d, "pity"), _dict(d, "progress")
    dex, items = _dict(d, "dex"), _dict(d, "items")
    settings = _dict(d, "settings")
    _int(pity.get("runs_without_high_iv"), "pity.runs_without_high_iv", 0)
    _int(progress.get("leagues_cleared"), "progress.leagues_cleared", 0)
    _int(progress.get("best_distance"), "progress.best_distance", 0)
    if not isinstance(progress.get("records"), dict):
        raise ValueError("save invalido: progress.records deve ser objeto")
    _check_progression_fields(progress, content)
    for k in ("breeds_seen", "perfect_cats"):
        if not isinstance(dex.get(k), list):
            raise ValueError(f"save invalido: dex.{k} deve ser lista")
    if not isinstance(items.get("nature_item"), bool):
        raise ValueError("save invalido: items.nature_item deve ser booleano")
    trimmed = 0
    if content is not None:       # deck salvo com o tamanho antigo: os gatos ficam na colecao
        trimmed = max(0, len(deck) - player_deck_size(content))
        deck = deck[: player_deck_size(content)]
    econ = _economy_from_dict(d, content)
    econ["legacy_capacity"] = _int(d.get("legacy_capacity", 0), "legacy_capacity", 0)
    return SaveData(cats=cats, deck=list(deck), coins=_int(d["coins"], "coins", 0),
                    next_cat_id=next_id, breeding=copy.deepcopy(d["breeding"]),
                    pity=copy.deepcopy(pity), progress=copy.deepcopy(progress),
                    dex=copy.deepcopy(dex), items=copy.deepcopy(items),
                    settings=copy.deepcopy(settings), pending_adoption=pending,
                    first_night=_night_from_dict(d.get("first_night"), content),
                    migrated_from=migrated_from, deck_trimmed=trimmed, **econ)


def _night_from_dict(n: Any, content: Content | None) -> NightState | None:
    if n is None:
        return None
    if not isinstance(n, dict) or set(n) - {"new_game"} != set(_NIGHT_KEYS):
        raise ValueError("save invalido: first_night malformado")
    if not isinstance(n.get("new_game", False), bool):
        raise ValueError("save invalido: first_night.new_game deve ser booleano")
    if n["step"] not in NIGHT_STEPS:
        raise ValueError(f"save invalido: first_night.step invalido: {n['step']!r}")
    for key in ("name", "trick"):
        if n[key] is not None and (not isinstance(n[key], str) or not n[key]):
            raise ValueError(f"save invalido: first_night.{key} invalido")
    if not isinstance(n["defeats"], dict):
        raise ValueError("save invalido: first_night.defeats deve ser objeto")
    defeats = {k: _int(v, f"first_night.defeats.{k}", 0) for k, v in n["defeats"].items()}
    top = None
    if content is not None and content.night:
        top = len(content.night["duelos"]) - 1
        if n["trick"] is not None and n["trick"] not in content.night["truques_oferecidos"]:
            raise ValueError(f"save invalido: first_night.trick desconhecido: {n['trick']!r}")
    return NightState(step=n["step"], duel=_int(n["duel"], "first_night.duel", 0, top),
                      name=n["name"], trick=n["trick"], defeats=defeats,
                      new_game=n.get("new_game", False))


def _check_progression_fields(progress: dict[str, Any], content: Content | None) -> None:
    if not isinstance(progress.get("estreia_vencida"), bool):
        raise ValueError("save invalido: progress.estreia_vencida deve ser booleano")
    prog = content.progression if content is not None else None
    top = len(prog["hp_upgrades"]) if prog else None
    _int(progress.get("hp_level"), "progress.hp_level", 0, top)
    _int(progress.get("runs_completed"), "progress.runs_completed", 0)
    done = _id_list(progress.get("milestones"), "progress.milestones")
    if len(set(done)) != len(done):
        raise ValueError("save invalido: progress.milestones repetidos")
    if prog:
        known = {m["id"] for m in prog["milestones"]}
        for i in done:
            if i not in known:
                raise ValueError(f"save invalido: marco inexistente '{i}'")


def _check_ration_choice(rc: Any, i: int) -> None:
    if rc is None:
        return
    if (not isinstance(rc, dict) or set(rc) != {"parent"}
            or rc["parent"] not in ("father", "mother")):
        raise ValueError(f"save invalido: breeding[{i}].ration_choice invalida")


def _economy_from_dict(d: dict[str, Any], content: Content | None) -> dict[str, Any]:
    areas = _id_list(d["areas_unlocked"], "areas_unlocked")
    decos = _id_list(d["decorations_owned"], "decorations_owned")
    if len(set(areas)) != len(areas) or len(set(decos)) != len(decos):
        raise ValueError("save invalido: areas/decoracoes repetidas")
    rations = d["rations"]
    if not isinstance(rations, dict) or any(not isinstance(k, str) or not _ID_RE.match(k)
                                            for k in rations):
        raise ValueError("save invalido: rations deve ser objeto de ids")
    rations = {k: _int(v, f"rations.{k}", 0) for k, v in rations.items()}
    if not isinstance(d["first_league_win_claimed"], bool):
        raise ValueError("save invalido: first_league_win_claimed deve ser booleano")
    if content is not None and content.shop:
        _check_shop_ids(content, areas, decos, rations)
    return {"prestige": _int(d["prestige"], "prestige", 1, 5), "areas_unlocked": areas,
            "rations": rations, "decorations_owned": decos,
            "first_league_win_claimed": d["first_league_win_claimed"],
            "lifetime": _counters(d["lifetime"], _LIFETIME_KEYS, "lifetime")}


def _check_shop_ids(content: Content, areas: list[str], decos: list[str],
                    rations: dict[str, int]) -> None:
    shop = content.shop
    for ids, key, label in ((areas, "areas", "area"), (decos, "decorations", "decoracao"),
                            (list(rations), "rations", "racao")):
        known = {x["id"] for x in shop[key]}
        for i in ids:
            if i not in known:
                raise ValueError(f"save invalido: {label} inexistente '{i}'")


def migrate_save_dict(d: dict[str, Any], content: Content | None = None,
                      rng: Random | None = None) -> dict[str, Any]:
    """Save v1/v2/v3 -> v4 (copia; nao muta `d`). Acrescenta so os campos novos;
    qualquer defeito do arquivo antigo continua para a validacao reclamar.

    v4: quem ja jogou alguma run comeca com a Estreia vencida e sem melhorias; ganha
    os marcos que o historico comprova (`_proven_triggers`; precisa de `content`);
    a colecao fica como esta.

    As manias dos gatos existentes sao sorteadas com `rng`. Sem `rng`, a semente
    vem do proprio conteudo do save: reler o mesmo arquivo antigo da as mesmas
    manias (fechar sem gravar nao permite sortear de novo)."""
    out = copy.deepcopy(d)
    version = out.get("schema_version")
    if version == 1:
        _migrate_v1(out, content)
    if version in (1, 2):
        if rng is None:
            rng = Random(_digest(d))
        _migrate_v2(out, content, rng)
    _migrate_v3(out, content)
    out["schema_version"] = SCHEMA_VERSION
    return out


def _migrate_v3(out: dict[str, Any], content: Content | None) -> None:
    progress = out.get("progress")
    if not isinstance(progress, dict):
        return
    cats = _dict_items(out.get("cats"))
    history = [c["history"] for c in cats if isinstance(c.get("history"), dict)]
    values = default_progress()
    values["runs_completed"] = max(
        [_count(out.get("lifetime"), "runs_completed")]
        + [_count(h, "runs") for h in history])
    met = _proven_triggers(out, cats, history, content)
    values["estreia_vencida"] = "win_estreia" in met
    if content is not None and content.progression is not None:
        values["milestones"] = milestones_met(content, met, values["runs_completed"])
    for key, value in values.items():
        progress.setdefault(key, value)


def _count(block: Any, key: str) -> int:
    v = block.get(key) if isinstance(block, dict) else None
    return v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else 0


def _proven_triggers(out: dict[str, Any], cats: list[dict[str, Any]],
                     history: list[dict[str, Any]], content: Content | None) -> set[str]:
    """Gatilhos de marco que o save antigo prova (saves v1 nao tinham lifetime nem
    historico). Elite nao deixa registro, entao nunca entra."""
    progress, lifetime = out.get("progress"), out.get("lifetime")
    litter = any(c.get("parents") or _count(c, "generation") > 1 for c in cats)
    league = (_count(progress, "leagues_cleared") > 0
              or out.get("first_league_win_claimed") is True
              or any(_count(h, "bosses_defeated") for h in history))
    layer = _count(progress, "best_distance")     # nos vencidos na melhor run
    played = (litter or league or layer > 0
              or any(_count(lifetime, k) for k in _LIFETIME_KEYS)
              or any(_count(h, k) for h in history for k in ("runs", "duels_won")))
    met: set[str] = set()
    if played:
        met.add("win_estreia")
    if litter:
        met.add("first_litter")
    if league:                       # venceu a chefe: passou por todas as camadas
        met.add("reach_boss")
        gen = ((content.run or {}).get("mapgen") or {}) if content is not None else {}
        layer = max(layer, int(gen.get("layers", 0)))
    met.add(f"reach_layer:{layer}")
    return met


def _digest(d: dict[str, Any]) -> int:
    text = json.dumps(d, sort_keys=True, default=str)
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def _migrate_v2(out: dict[str, Any], content: Content | None, rng: Random) -> None:
    """Mania para cada gato; escolha de IV em casal aberto vira a do mesmo pai."""
    pend = out.get("pending_adoption")
    cats = _dict_items(out.get("cats"))
    if isinstance(pend, dict):
        cats += _dict_items(pend.get("cats"))
    if content is not None and content.manias:
        for c in cats:
            if "mania" not in c:
                c["mania"] = roll_mania(content, rng)
    for b in _dict_items(out.get("breeding")):
        rc = b.get("ration_choice")
        if isinstance(rc, dict) and set(rc) == {"stat", "parent"} and rc["stat"] in ("atk", "hp"):
            b["ration_choice"] = {"parent": rc["parent"]}


def _migrate_v1(out: dict[str, Any], content: Content | None) -> None:
    for c in _dict_items(out.get("cats")):
        _add_lineage(c)
    pend = out.get("pending_adoption")
    if isinstance(pend, dict):
        for c in _dict_items(pend.get("cats")):
            _add_lineage(c)
    for b in _dict_items(out.get("breeding")):
        b.setdefault("ration", None)
        b["ration"], legacy = split_legacy_ration(b["ration"])
        b.setdefault("ration_choice", legacy)
    out.setdefault("prestige", 1)
    out.setdefault("areas_unlocked", [])
    out.setdefault("rations", zero_rations(content))
    out.setdefault("decorations_owned", [])
    out.setdefault("first_league_win_claimed", False)
    out.setdefault("lifetime", {"runs_completed": 0, "duels_won": 0})
    _add_legacy_capacity(out, content)


def _add_legacy_capacity(out: dict[str, Any], content: Content | None) -> None:
    """Vagas extras: numero de gatos do v1, so se maior que as vagas iniciais."""
    cats = out.get("cats")
    if "legacy_capacity" in out or not isinstance(cats, list):
        return
    start = 0
    if content is not None and content.shop:
        start = int(content.shop["start"]["slots"])
    if len(cats) > start:
        out["legacy_capacity"] = len(cats)


_LEGACY_RATION_RE = re.compile(r"(racao-escolha)-(atk|hp)-(pai|mae)")


def split_legacy_ration(value: str | None) -> tuple[str | None, dict[str, str] | None]:
    """Migracao: `racao-escolha-<stat>-<pai|mae>` -> (`racao-escolha`, ration_choice).
    Qualquer outro valor passa intacto, com escolha None."""
    m = _LEGACY_RATION_RE.fullmatch(value) if isinstance(value, str) else None
    if m is None:
        return value, None
    return m.group(1), {"stat": m.group(2), "parent": {"pai": "father", "mae": "mother"}[m.group(3)]}


def _dict_items(v: Any) -> list[dict[str, Any]]:
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def _add_lineage(c: dict[str, Any]) -> None:
    c.setdefault("generation", 1)
    c.setdefault("parents", [])
    c.setdefault("history", {"runs": 0, "duels_won": 0, "bosses_defeated": 0})


def _pending_from_dict(p: Any, content: Content | None,
                       by_id: dict[str, Cat]) -> dict[str, Any] | None:
    if p is None:
        return None
    if not isinstance(p, dict) or set(p) != {"cats", "result", "nodes_cleared"} \
            or not isinstance(p["cats"], list) or not isinstance(p["result"], str):
        raise ValueError("save invalido: pending_adoption malformado")
    _int(p["nodes_cleared"], "pending_adoption.nodes_cleared", 0)
    cats = [_cat_from_dict(c, i, content) for i, c in enumerate(p["cats"])]
    if any(c.stage != "adult" for c in cats):
        raise ValueError("save invalido: pending_adoption com filhote")
    seen = set(by_id)
    for c in cats:
        if c.id in seen:
            raise ValueError(f"save invalido: id de gato repetido '{c.id}'")
        seen.add(c.id)
    if not cats:
        return None
    return {"cats": cats, "result": p["result"], "nodes_cleared": p["nodes_cleared"]}


# ------------------------------------------------------------ arquivo
def _old_version_of(path: Path) -> int | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    v = raw.get("schema_version") if isinstance(raw, dict) else None
    return v if _is_old_version(v) else None


def backup_path(path: str | Path, version: int) -> Path:
    """`save.json` -> `save.v<version>.bak` (mesma pasta)."""
    path = Path(path)
    return path.with_name(f"{path.stem}.v{version}.bak")


def v1_backup_path(path: str | Path) -> Path:
    return backup_path(path, 1)


def _backup_old(path: Path) -> str | None:
    """Se `path` guarda um save v1/v2/v3, preserva em `<nome>.v<n>.bak` (atomico). O
    primeiro vale: se o backup ja existe, nao e sobrescrito. Devolve aviso ou None."""
    version = None
    try:
        version = _old_version_of(path) if path.is_file() else None
        if version is None:
            return None
        dest = backup_path(path, version)
        if dest.exists():
            return None
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=dest.name + ".", suffix=".tmp")
        os.close(fd)
        try:
            shutil.copyfile(path, tmp)
            os.replace(tmp, dest)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    except OSError as e:
        return f"nao foi possivel guardar o backup do save v{version or ''}: {e}"
    return None


def write_save(save: SaveData, path: str | Path) -> str | None:
    """Escrita atomica: temporario na mesma pasta + replace. Se o arquivo atual e um
    save v1/v2/v3, antes o preserva em `<nome>.v<n>.bak`. Devolve um aviso (texto) se esse
    backup falhou; a gravacao segue mesmo assim."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    warning = _backup_old(path)
    text = json.dumps(save_to_dict(save), ensure_ascii=False, indent=2)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return warning


def read_save(path: str | Path, content: Content | None = None,
              rng: Random | None = None) -> SaveData:
    path = Path(path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"save ausente: {path}") from None
    except json.JSONDecodeError as e:
        raise ValueError(f"save com JSON invalido em {path}: {e}") from e
    return save_from_dict(raw, content, rng)
