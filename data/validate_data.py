"""Valida cada data/*.json real contra data/schemas/<nome>.schema.json
e confere referências cruzadas (decks dos inimigos, manias, coleiras, mapa)."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from jsonschema import Draft202012Validator

DATA = Path(__file__).resolve().parent
SCHEMAS = DATA / "schemas"
ASSETS = DATA.parent / "assets"
EXPRESSIONS = ("normal", "provocando", "atingido", "desesperado")
# Rivais com arte, vozes e trilha ainda em producao: o que falta deles (e as falas da
# Primeira Noite) sai como "pendente", nao como "aviso". Tirar daqui quando os arquivos chegarem.
PENDING_RIVALS: set[str] = set()


def _load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def player_cats(rules: dict) -> int:
    """Gatos no deck do jogador; sem player_deck, vale duel.deck_size (deck dos inimigos)."""
    return rules.get("player_deck", {}).get("cats", rules["duel"]["deck_size"])


def check_schemas() -> tuple[int, dict[str, dict]]:
    errors = 0
    docs: dict[str, dict] = {}
    for path in sorted(DATA.glob("*.json")):
        schema_path = SCHEMAS / f"{path.stem}.schema.json"
        if not schema_path.exists():
            print(f"FALHA {path.name}: sem schema")
            errors += 1
            continue
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        doc = json.loads(path.read_text(encoding="utf-8"))
        errs = list(Draft202012Validator(schema).iter_errors(doc))
        for e in errs:
            print(f"FALHA {path.name}: {list(e.path)}: {e.message}")
        errors += len(errs)
        if not errs:
            print(f"ok {path.name}")
            docs[path.stem] = doc
    return errors, docs


def check_cross_refs(docs: dict[str, dict]) -> int:
    needed = ("breeds", "specials", "effects", "enemies", "natures", "rules")
    if any(n not in docs for n in needed):
        print("FALHA refs: arquivos de dados ausentes ou inválidos")
        return 1
    breeds = {b["id"] for b in docs["breeds"]["breeds"]}
    specials = {s["id"] for s in docs["specials"]["specials"]}
    effects = {e["id"] for e in docs["effects"]["effects"]}
    natures = {n["id"] for n in docs["natures"]["natures"]}
    deck_size = docs["rules"]["duel"]["deck_size"]
    iv_min = docs["rules"]["stats"]["iv_min"]
    iv_max = docs["rules"]["stats"]["iv_max"]
    keywords = {k["id"] for k in docs["keywords"]["keywords"]}
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA refs: {msg}")
        errors += 1

    for kw_owner in docs["specials"]["specials"]:
        for kw in kw_owner["keywords"]:
            if kw not in keywords:
                fail(f"{kw_owner['id']}: keyword '{kw}' inexistente")
    all_ids = breeds | specials | effects
    if len(all_ids) != len(breeds) + len(specials) + len(effects):
        fail("id repetido entre raças, especiais e efeitos")
    enemy_ids: set[str] = set()
    for enemy in docs["enemies"]["enemies"]:
        eid = enemy["id"]
        if eid in enemy_ids:
            fail(f"inimigo repetido: {eid}")
        enemy_ids.add(eid)
        total = 0
        for entry in enemy["deck"]:
            card = entry["carta"]
            total += entry["qtd"]
            if card not in all_ids:
                fail(f"{eid}: carta '{card}' inexistente")
            if entry["qtd"] <= 0:
                fail(f"{eid}: qtd inválida em '{card}'")
            is_breed = card in breeds
            has_iv = "iv_atk" in entry
            if is_breed != has_iv:
                fail(f"{eid}: '{card}' " + ("sem IV/natureza" if is_breed else "não deve ter IV/natureza"))
            if has_iv:
                for key in ("iv_atk", "iv_hp"):
                    if not iv_min <= entry[key] <= iv_max:
                        fail(f"{eid}: {key} fora de {iv_min}-{iv_max} em '{card}'")
                if entry["nature"] not in natures:
                    fail(f"{eid}: natureza '{entry['nature']}' inexistente")
        if total != deck_size:
            fail(f"{eid}: deck soma {total}, esperado {deck_size}")
    if not errors:
        print("ok referências cruzadas")
    return errors


def check_run(docs: dict[str, dict]) -> int:
    if "run" not in docs or "enemies" not in docs or "rules" not in docs:
        print("FALHA run: arquivos ausentes ou inválidos")
        return 1
    run = docs["run"]
    enemies = {e["id"]: e["tipo"] for e in docs["enemies"]["enemies"]}
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA run: {msg}")
        errors += 1

    seen: set[str] = set()
    layers = run["map"]["layers"]
    for node in (n for layer in layers for n in layer["nodes"]):
        nid, tipo, ini = node["id"], node["tipo"], node["inimigo"]
        if nid in seen:
            fail(f"id de nó repetido: {nid}")
        seen.add(nid)
        if tipo == "descanso":
            if ini is not None:
                fail(f"{nid}: descanso não deve ter inimigo")
        elif ini not in enemies:
            fail(f"{nid}: inimigo '{ini}' inexistente")
        elif enemies[ini] != tipo:
            fail(f"{nid}: tipo '{tipo}' != tipo do inimigo '{enemies[ini]}'")
    last = layers[-1]["nodes"]
    if len(last) != 1 or last[0]["tipo"] != "chefe":
        fail("última camada deve ter exatamente 1 nó chefe")
    if run["start_deck"]["gatos"] != docs["rules"]["duel"]["deck_size"]:
        fail("start_deck.gatos != rules.duel.deck_size")
    pool = 0
    if run["pool"]["effects"] and "effects" in docs:
        pool += len(docs["effects"]["effects"])
    if run["pool"]["specials"] and "specials" in docs:
        pool += len(docs["specials"]["specials"])
    for key in ("draft_options", "draft_options_elite", "draft_options_rest"):
        if run[key] > pool:
            fail(f"{key} ({run[key]}) maior que o pool ({pool})")
    meta = docs["rules"]["meta"]
    if meta["start_cats"] < player_cats(docs["rules"]):
        fail("meta.start_cats < gatos do deck do jogador")
    if meta["name_max_length"] < 1:
        fail("meta.name_max_length < 1")
    if meta["max_per_breed_autofill"] < 1:
        fail("meta.max_per_breed_autofill < 1")
    errors += check_adoption(docs["rules"])
    errors += check_breed(docs["rules"])
    if not errors:
        print("ok run")
    return errors


def check_adoption(rules: dict) -> int:
    ad = rules["adoption"]
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA adoption: {msg}")
        errors += 1

    table = ad["donation_by_iv_sum"]
    sums = [t["min_sum"] for t in table]
    coins = [t["coins"] for t in table]
    if sums != sorted(set(sums)):
        fail("donation_by_iv_sum fora de ordem crescente de min_sum")
    if sums and sums[0] > 2:
        fail("donation_by_iv_sum deve começar em min_sum <= 2")
    if any(b <= a for a, b in zip(coins, coins[1:])):
        fail("moedas de donation_by_iv_sum devem ser crescentes")
    for key in ("iv_shift_from", "iv_shift_to"):
        if not 1 <= ad[key] <= 5:
            fail(f"{key} fora de 1-5")
    if ad["iv_shift_from"] == ad["iv_shift_to"]:
        fail("iv_shift_from == iv_shift_to")
    if not 2 <= ad["high_iv_sum"] <= 10:
        fail("high_iv_sum fora de 2-10")
    if ad["pity_runs"] < 1:
        fail("pity_runs < 1")
    return errors


def check_breed(rules: dict) -> int:
    br = rules["breed"]
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA breed: {msg}")
        errors += 1

    if not 1 <= br["litter_min"] <= br["litter_max"]:
        fail("litter_min deve ser >= 1 e <= litter_max")
    for key in ("mother_breed_chance", "mutation_chance"):
        if not 0 <= br[key] <= 1:
            fail(f"{key} fora de 0-1")
    for key in ("base_runs", "growth_runs"):
        if br[key] < 1:
            fail(f"{key} < 1")
    if br["min_adults_after_breed"] < player_cats(rules):
        fail("min_adults_after_breed < gatos do deck do jogador")
    return errors


def check_ui_timing(docs: dict[str, dict]) -> int:
    if "ui_timing" not in docs:
        print("FALHA ui_timing: arquivo ausente ou inválido")
        return 1
    speed = docs["ui_timing"]["enemy_speed"]
    if speed["default"] not in speed["options"]:
        print(f"FALHA ui_timing: enemy_speed.default '{speed['default']}' não está em options")
        return 1
    print("ok ui_timing")
    return 0


def check_shop(docs: dict[str, dict]) -> int:
    if "shop" not in docs or "rules" not in docs:
        print("FALHA shop: arquivos ausentes ou inválidos")
        return 1
    shop, rules = docs["shop"], docs["rules"]
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA shop: {msg}")
        errors += 1

    areas = shop["areas"]
    start = shop["start"]
    if shop["max_slots"] != start["slots"] + sum(a["slots_bonus"] for a in areas):
        fail("max_slots != start.slots + soma dos slots_bonus")
    for name in ("areas", "rations", "decorations"):
        ids = [x["id"] for x in shop[name]]
        if len(ids) != len(set(ids)):
            fail(f"ids repetidos em {name}")
    area_ids = {a["id"] for a in areas}
    for d in shop["decorations"]:
        if d["area_required"] not in area_ids:
            fail(f"decoração '{d['id']}': area_required '{d['area_required']}' inexistente")
        if not 10 <= d["price"] <= 60:
            fail(f"decoração '{d['id']}': preço fora de 10-60")
    ordered = sorted(areas, key=lambda a: a["order"])
    if [a["order"] for a in ordered] != list(range(1, len(areas) + 1)):
        fail("order das áreas deve ser 1..N sem repetição")
    if any(b["prestige_required"] < a["prestige_required"] for a, b in zip(ordered, ordered[1:])):
        fail("Prestígio das áreas decresce com a ordem")
    br = rules["breed"]
    min_slots = player_cats(rules) + 2 + br["litter_max"]
    if start["slots"] < min_slots:
        fail(f"start.slots ({start['slots']}) < deck + casal + ninhada máxima ({min_slots})")
    levels = [lv["level"] for lv in rules["prestige"]["levels"]]
    if levels != sorted(set(levels)):
        fail("níveis de Prestígio fora de ordem ou repetidos")
    top = max(levels)
    for item in areas + shop["rations"]:
        if item["prestige_required"] > top:
            fail(f"'{item['id']}': Prestígio acima do máximo {top}")
    if not errors:
        print("ok shop")
    return errors


def check_etapa1(docs: dict[str, dict]) -> int:
    """Manias, coleiras e chaves novas da etapa 1 (todas opcionais em rules/run/enemies)."""
    needed = ("manias", "collars", "rules", "run", "enemies", "effects", "breeds")
    if any(n not in docs for n in needed):
        print("FALHA etapa1: arquivos ausentes ou inválidos")
        return 1
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA etapa1: {msg}")
        errors += 1

    for name in ("manias", "collars"):
        ids = [x["id"] for x in docs[name][name]]
        if len(ids) != len(set(ids)):
            fail(f"ids repetidos em {name}")
    rules, run = docs["rules"], docs["run"]
    manias = rules.get("manias")
    if manias:
        total = manias["mother_chance"] + manias["father_chance"] + manias["new_chance"]
        if abs(total - 1) > 1e-9:
            fail(f"rules.manias: chances somam {total}, esperado 1")
    effects = {e["id"] for e in docs["effects"]["effects"]}
    for trick in rules.get("player_deck", {}).get("tricks", []):
        if trick not in effects:
            fail(f"rules.player_deck: truque '{trick}' inexistente")
    if "mapgen" in run:
        errors += check_mapgen(run["mapgen"], docs)
    errors += check_enemy_manias(docs)
    if not errors:
        print("ok etapa1")
    return errors


def check_mapgen(mapgen: dict, docs: dict[str, dict]) -> int:
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA mapgen: {msg}")
        errors += 1

    for name in ("nodes", "links", "elite"):
        if mapgen[f"{name}_min"] > mapgen[f"{name}_max"]:
            fail(f"{name}_min > {name}_max")
    if mapgen["elite_from_layer"] > mapgen["layers"] - 2:
        fail("elite_from_layer depois da última camada livre")
    if not any(mapgen["node_weights"].values()):
        fail("node_weights todos zerados")
    types = {e["id"]: e["tipo"] for e in docs["enemies"]["enemies"]}
    for tipo, ids in mapgen["enemies"].items():
        for eid in ids:
            if eid not in types:
                fail(f"inimigo '{eid}' inexistente")
            elif types[eid] != tipo:
                fail(f"inimigo '{eid}' é '{types[eid]}', listado em '{tipo}'")
    if mapgen["elite_collar_options"] > len(docs["collars"]["collars"]):
        fail("elite_collar_options maior que o número de coleiras")
    return errors


def check_enemy_manias(docs: dict[str, dict]) -> int:
    manias = {m["id"] for m in docs["manias"]["manias"]}
    breeds = {b["id"] for b in docs["breeds"]["breeds"]}
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA manias: {msg}")
        errors += 1

    for enemy in docs["enemies"]["enemies"]:
        eid, tipo = enemy["id"], enemy["tipo"]
        for entry in enemy["deck"]:
            mania = entry.get("mania")
            if mania is None:
                continue
            if mania not in manias:
                fail(f"{eid}: mania '{mania}' inexistente")
            if entry["carta"] not in breeds:
                fail(f"{eid}: '{entry['carta']}' não é raça e não pode ter mania")
        cats = [e for e in enemy["deck"] if e["carta"] in breeds]
        with_mania = sum(e["qtd"] for e in cats if "mania" in e)
        total = sum(e["qtd"] for e in cats)
        if tipo == "batalha" and with_mania:
            fail(f"{eid}: batalha não tem mania")
        if tipo == "elite" and not 0 < with_mania < total:
            fail(f"{eid}: elite deve ter mania só em parte dos gatos")
        if tipo == "chefe" and with_mania != total:
            fail(f"{eid}: chefe deve ter mania em todos os gatos")
    return errors


def check_progression(docs: dict[str, dict]) -> int:
    """Ids, cobertura dos pools, marcos, melhorias de HP e mapa da Estreia."""
    needed = ("progression", "effects", "specials", "collars", "enemies", "rules")
    if any(n not in docs for n in needed):
        print("FALHA progression: arquivos ausentes ou inválidos")
        return 1
    prog, rules = docs["progression"], docs["rules"]
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA progression: {msg}")
        errors += 1

    pools = {name: {x["id"] for x in docs[name][name]} for name in ("effects", "specials", "collars")}
    pools["tricks"] = pools["effects"]
    start = prog["start"]
    unlocked = {kind: list(start[kind]) for kind in pools}
    for milestone in prog["milestones"]:
        for kind, ids in milestone["unlocks"].items():
            unlocked[kind] += ids
    for kind, ids in unlocked.items():
        for card in ids:
            if card not in pools[kind]:
                fail(f"{kind}: id '{card}' inexistente")
        if len(ids) != len(set(ids)):
            fail(f"{kind}: id liberado mais de uma vez")
    for kind in ("effects", "specials", "collars"):
        missing = pools[kind] - set(unlocked[kind])
        if missing:
            fail(f"{kind} que nunca são liberados: {sorted(missing)}")
    milestone_ids = [m["id"] for m in prog["milestones"]]
    if len(milestone_ids) != len(set(milestone_ids)):
        fail("ids de marco repetidos")
    if start["iv_max"] > rules["stats"]["iv_max"] or start["iv_max"] < rules["stats"]["iv_min"]:
        fail("start.iv_max fora de rules.stats")
    if start["cats_with_mania"] > rules["meta"]["start_cats"]:
        fail("start.cats_with_mania > meta.start_cats")
    upgrades = prog["hp_upgrades"]
    if [u["level"] for u in upgrades] != list(range(1, len(upgrades) + 1)):
        fail("níveis de hp_upgrades devem ser 1..N em ordem")
    hps = [rules["run_hp"]["leader_hp"]] + [u["hp"] for u in upgrades]
    if any(b <= a for a, b in zip(hps, hps[1:])):
        fail("HP das melhorias deve crescer a partir de rules.run_hp.leader_hp")
    mapgen = prog["estreia"]["mapgen"]
    for name in ("nodes", "links"):
        if mapgen[f"{name}_min"] > mapgen[f"{name}_max"]:
            fail(f"estreia.mapgen: {name}_min > {name}_max")
    enemies = {e["id"] for e in docs["enemies"]["enemies"]}
    used = {eid for ids in mapgen["enemies"].values() for eid in ids}
    for eid in used | set(prog["estreia"]["leader_hp"]):
        if eid not in enemies:
            fail(f"estreia: inimigo '{eid}' inexistente")
    if used != set(prog["estreia"]["leader_hp"]):
        fail("estreia.leader_hp deve cobrir exatamente os inimigos do mapa")
    if not errors:
        print("ok progression")
    return errors


def check_stage(docs: dict[str, dict]) -> int:
    """Rivais, limiares e falas do palco. Arquivo de asset que ainda falta é só aviso."""
    if any(n not in docs for n in ("stage", "enemies", "breeds", "audio")):
        print("FALHA stage: arquivos ausentes ou inválidos")
        return 1
    stage = docs["stage"]
    enemies = {e["id"] for e in docs["enemies"]["enemies"]}
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA stage: {msg}")
        errors += 1

    if stage["golpes"]["leve_ate"] >= stage["golpes"]["medio_ate"]:
        fail("golpes.leve_ate deve ser menor que golpes.medio_ate")
    files = [ASSETS / "audio" / path for path in stage["musica"]["camadas"].values()]
    breeds = {b["id"] for b in docs["breeds"]["breeds"]}
    for bid in sorted(breeds ^ set(stage["racas"])):
        fail(f"racas: '{bid}' precisa existir em breeds.json e em stage.racas")
    for bid, raca in stage["racas"].items():
        if raca["miado"] not in docs["audio"]["sfx"]:
            fail(f"racas.{bid}: miado '{raca['miado']}' não existe em audio.json")
    hits = ASSETS / "stage" / "golpes.json"
    if hits.exists():
        anims = json.loads(hits.read_text(encoding="utf-8")).get("anims", {})
        for bid, raca in stage["racas"].items():
            if raca["efeito"] not in anims:
                print(f"aviso stage: racas.{bid}: efeito '{raca['efeito']}' sem arte em assets/stage/golpes.json")
    ready = [r for rid, r in stage["rivais"].items() if rid not in PENDING_RIVALS]
    scenes = {stage["cenario_padrao"], *(r["cenario"] for r in ready)}
    files += [ASSETS / "stage" / scene / "fundo.png" for scene in sorted(scenes)]
    pending: list[Path] = []
    for rid, rival in stage["rivais"].items():
        if rid not in enemies:
            fail(f"rival '{rid}' não existe em enemies.json")
        dest = pending if rid in PENDING_RIVALS else files
        dest += [ASSETS / rival["retrato"] / f"{n}.png" for n in EXPRESSIONS]
        if rid in PENDING_RIVALS:
            dest.append(ASSETS / "stage" / rival["cenario"] / "fundo.png")
        dest += [ASSETS / "audio" / p for p in rival["musica"]["camadas"].values()]
        if "intro" in rival["musica"]:
            dest.append(ASSETS / "audio" / rival["musica"]["intro"])
        for group, target in (("falas", dest), ("falas_noite", pending)):
            for momento, fala in rival.get(group, {}).items():
                for n, linha in enumerate(fala["linhas"], 1):
                    if not linha["audio"].endswith(f"/{momento}_{n}.ogg"):
                        fail(f"{rid}: áudio '{linha['audio']}' deveria terminar em {momento}_{n}.ogg")
                    partes = linha.get("partes")
                    if partes and " ".join(p["texto"] for p in partes) != linha["texto"]:
                        fail(f"{rid}: {momento}_{n}: 'partes' não forma o texto do balão")
                    target.append(ASSETS / "audio" / linha["audio"])
    for label, group in (("aviso", files), ("pendente", pending)):
        missing = sum(not f.exists() for f in set(group))
        if missing:
            print(f"{label} stage: {missing} de {len(set(group))} arquivos de assets/ ainda não existem")
    if not errors:
        print("ok stage")
    return errors


def check_first_night(docs: dict[str, dict]) -> int:
    """Referências cruzadas da Primeira Noite (core.night_check) e o que o roteiro promete."""
    needed = ("primeira_noite", "stage", "breeds", "natures", "manias", "effects", "specials", "enemies")
    if any(n not in docs for n in needed):
        print("FALHA primeira_noite: arquivos ausentes ou inválidos")
        return 1
    sys.path.insert(0, str(DATA.parent))
    try:
        from core.night_check import PLAYER_CAT, TRICK, check_night
    finally:
        sys.path.pop(0)
    night = docs["primeira_noite"]
    by_id = {n: {x["id"]: x for x in docs[n][n]}
             for n in ("breeds", "natures", "manias", "effects", "specials", "enemies")}
    try:
        check_night(SimpleNamespace(night=night, **by_id))
    except ValueError as e:
        print(f"FALHA {e}")
        return 1
    errors = 0

    def fail(msg: str) -> None:
        nonlocal errors
        print(f"FALHA primeira_noite: {msg}")
        errors += 1

    cats = {c["id"]: c for c in night["time"]}
    known = {PLAYER_CAT, TRICK, *cats, *night["cartas"]}
    for duel in night["duelos"]:
        if duel["rival"] not in docs["stage"]["rivais"]:
            fail(f"{duel['id']}: rival '{duel['rival']}' sem entrada em stage.json")
        ids = [x["id"] for x in duel["licoes"]]
        if len(ids) != len(set(ids)):
            fail(f"{duel['id']}: ids de lição repetidos")
        for lesson in duel["licoes"]:
            card = lesson.get("exige", {}).get("carta")
            if card is not None and card not in known:
                fail(f"{duel['id']}: lição '{lesson['id']}' pede carta inexistente '{card}'")
    first, second = night["duelos"][0], night["duelos"][1]
    if any(cats.get(c, {}).get("mania") for c in first.get("ordem_jogador", [])):
        fail("duelo 1: os gatos do jogador não podem ter mania")
    for key in ("ordem_jogador", "ordem_rival"):
        if key not in first or key not in second:
            fail(f"duelos 1 e 2 precisam de {key}")
    full = sorted([PLAYER_CAT, TRICK, *cats, *night["cartas"]])
    if sorted(second.get("ordem_jogador", [])) != full:
        fail("duelo 2: ordem_jogador deve listar o deck inteiro")
    deck = sorted(e["carta"] for e in by_id["enemies"][second["rival"]]["deck"] for _ in range(e["qtd"]))
    if sorted(second.get("ordem_rival", [])) != deck:
        fail("duelo 2: ordem_rival deve listar o deck inteiro do rival")
    hand = second.get("ordem_jogador", [])[:4]
    if not {PLAYER_CAT, TRICK} <= set(hand) or not any(
            cats.get(c, {}).get("mania") == "miado-das-tres" for c in hand):
        fail("duelo 2: a mão inicial precisa do vira-lata, do Siamês com miado-das-tres e do truque")
    if not errors:
        print("ok primeira_noite")
    return errors


def main() -> int:
    errors, docs = check_schemas()
    errors += check_cross_refs(docs)
    errors += check_run(docs)
    errors += check_ui_timing(docs)
    errors += check_shop(docs)
    errors += check_etapa1(docs)
    errors += check_progression(docs)
    errors += check_stage(docs)
    errors += check_first_night(docs)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
