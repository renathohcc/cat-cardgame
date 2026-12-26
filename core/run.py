"""Mini-run: mapa em camadas, draft e deck da run. Puro, RNG injetado."""
from __future__ import annotations

import copy
from dataclasses import asdict
from random import Random
from typing import Any

from core.cats import roll_cat
from core.collars import ANTIPULGAS, PLAQUINHA_DE_PRATA, collar_params
from core.content import player_deck_size, player_tricks
from core.progression import (ESTREIA, LIGA, available_stages, default_stage, run_hp,
                              unlocked)
from core.mapgen import fixed_map, generate_map
from core.duel import card_from_effect, card_from_special, enemy_deck_spec, new_duel
from core.types import (Cat, CollarTriggered, Content, DeckSpec, Duel, Event, IllegalAction,
                        LeaderHealed, LeaderMaxChanged)

__all__ = ["Run", "new_run", "new_run_from_save", "draft_pool", "RUN_STATUSES",
           "REST_OPTIONS",
           "node_reward"]

RUN_STATUSES = ("map", "draft", "duel", "rest", "collar", "finished")
REST_OPTIONS = ("curar", "remover", "draft")


def _run_cfg(content: Content) -> dict[str, Any]:
    cfg = content.run
    if not cfg:
        raise ValueError("conteudo sem data/run.json: nao ha run")
    return cfg


def draft_pool(content: Content) -> list[str]:
    """Ids sorteaveis no draft (ordem deterministica). Sem `pool`: todos os
    efeitos e Espiritos. `pool` pode ser lista de ids ou dict de listas de ids."""
    cfg = _run_cfg(content)
    raw = cfg.get("pool", cfg.get("draft_pool"))
    if raw is None:
        raw = {"effects": True, "specials": True}
    if isinstance(raw, dict):   # formato de data/run.json: {"effects": bool|[ids], ...}
        ids = []
        for key, table in (("effects", content.effects), ("specials", content.specials)):
            v = raw.get(key, False)
            ids += list(table) if v is True else (list(v) if v else [])
    else:
        ids = list(raw)
    for i in ids:
        if i not in content.effects and i not in content.specials:
            raise ValueError(f"run.json: carta de draft inexistente '{i}'")
    return list(dict.fromkeys(ids))


def _stage_mapgen(content: Content, stage: str) -> dict[str, Any]:
    gen = _run_cfg(content).get("mapgen") or {}
    if stage == ESTREIA and content.progression:
        return {**gen, **content.progression["estreia"]["mapgen"]}
    return gen


def node_reward(content: Content, tipo: str, stage: str = LIGA) -> dict[str, Any]:
    """O que um no do tipo `tipo` da: moedas, drafts, opcoes de coleira (0 = nenhuma)
    e opcoes de descanso. Na Estreia a final paga como uma batalha."""
    cfg = _run_cfg(content)
    gen = _stage_mapgen(content, stage)
    eco = content.rules.get("economy", {}) or {}
    key = {"batalha": "coins_battle_node", "elite": "coins_elite_node",
           "chefe": "coins_boss_node"}.get(tipo)
    if stage == ESTREIA and tipo == "chefe":
        key = "coins_battle_node"
    drafts = {"batalha": 1,
              "elite": gen.get("elite_drafts", cfg.get("drafts_elite", 1))}.get(tipo, 0)
    collars = gen.get("elite_collar_options", 0) if tipo == "elite" and content.collars else 0
    rest = list(gen.get("rest_options", ["draft"])) if tipo == "descanso" else []
    return {"moedas": int(eco.get(key, 0)) if key else 0, "drafts": drafts,
            "coleiras": collars, "descanso": rest}


def _rng_state(rng: Random) -> list[Any]:
    version, internal, gauss = rng.getstate()
    return [version, list(internal), gauss]


def _set_rng_state(rng: Random, st: list[Any]) -> None:
    rng.setstate((st[0], tuple(st[1]), st[2]))


class Run:
    """Estado de uma run. Estados: map -> (duel | draft | rest) -> map ... -> finished.
    Elite vencida: draft(s) -> collar (escolha de coleira) -> map.

    O HP do Lider do jogador (`leader_hp`) passa de duelo para duelo, sem cura
    automatica. Descanso (status "rest"): uma unica escolha entre `rest_heal`,
    `rest_remove` e `rest_draft` (quais existem: `rest_options`).

    `stage` e "estreia" ou "liga". `progress` (`save.progress`) define o HP e o que
    pode sair no draft e nas coleiras; e lido uma vez, na criacao (desbloqueios
    valem a partir da run seguinte). None = tudo liberado e HP base.
    """

    def __init__(self, content: Content, rng: Random, cats: list[Cat],
                 run_map: list[dict[str, Any]] | None = None, stage: str = LIGA,
                 progress: dict[str, Any] | None = None, tutorial: bool = False) -> None:
        self.stage = stage
        self.tutorial = tutorial
        self.reserve: list[Cat] = []   # gatos com mania fora do deck (tutorial, 2o duelo)
        self.pools: dict[str, list[str]] | None = (
            None if progress is None or content.progression is None
            else {k: v for k, v in unlocked(content, progress).items() if k != "tricks"})
        self.content = content
        self.rng = rng
        self.cfg = _run_cfg(content)
        self.cats: list[Cat] = cats
        self.cards: list[str] = []          # ids de efeitos/Espiritos (truques e draft)
        self.collars: list[str] = []        # coleiras da run, na ordem em que vieram
        self.collar_options: list[str] = []
        self.path: list[str] = []           # ids dos nos escolhidos
        self._map = run_map                 # mapa sorteado (None = run.map fixo)
        self._layers = run_map if run_map is not None else fixed_map(self.cfg)
        self.removed_cats: list[Cat] = []   # tirados no descanso (contam no historico)
        self.leader_hp_max: int = run_hp(content, progress, stage)
        self.leader_hp: int = self.leader_hp_max
        self.layer = 0
        self.status = "map"
        self.result: str | None = None      # "vitoria" | "derrota"
        self.nodes_cleared = 0
        self.wins: dict[str, int] = {}      # duelos vencidos por tipo de no (batalha/elite/chefe)
        self.settled = False                # True depois de `close_run` (paga uma vez so)
        self.node: dict[str, Any] | None = None   # no escolhido na camada atual
        self.draft_options: list[str] = []
        self.drafts_left = 0        # drafts ainda por abrir DEPOIS do atual
        self.draft_total = 0        # tamanho da sequencia de drafts em curso
        self._draft_taken: list[str] = []   # escolhidas nesta sequencia
        self._draft_key = "draft_options"
        self.duel: Duel | None = None

    # ------------------------------------------------------------ consulta
    @property
    def layers(self) -> list[dict[str, Any]]:
        """Mapa completo; cada no traz `next` (ids ligados na camada seguinte)."""
        return self._layers

    def map_layers(self) -> list[dict[str, Any]]:
        """Copia do mapa para exibir: nos com `id`, `tipo`, `inimigo`, `next` e
        `recompensa` (ver `node_reward`)."""
        return [{"nodes": [self._shown(n) for n in layer["nodes"]]} for layer in self._layers]

    def edges(self) -> list[tuple[str, str]]:
        return [(n["id"], t) for layer in self._layers for n in layer["nodes"]
                for t in n["next"]]

    def _shown(self, node: dict[str, Any]) -> dict[str, Any]:
        return {**copy.deepcopy(node),
                "recompensa": node_reward(self.content, node["tipo"], self.stage)}

    def _reachable(self) -> list[dict[str, Any]]:
        nodes = self._layers[self.layer]["nodes"]
        if self.layer and self.path:
            for prev in self._layers[self.layer - 1]["nodes"]:
                if prev["id"] == self.path[-1]:
                    return [n for n in nodes if n["id"] in prev["next"]]
        return nodes

    @property
    def draft_step(self) -> int:
        """Posicao (1-based) do draft atual na sequencia; 0 fora de draft."""
        if self.status != "draft":
            return 0
        return self.draft_total - self.drafts_left

    def available_nodes(self) -> list[dict[str, Any]]:
        if self.status != "map":
            return []
        return [self._shown(n) for n in self._reachable()]

    def deck_spec(self) -> DeckSpec:
        """Deck atual da run (copias; o duelo nao altera a run)."""
        cards = [card_from_special(self.content, c) if c in self.content.specials
                 else card_from_effect(self.content, c) for c in self.cards]
        return DeckSpec(cats=[copy.copy(c) for c in self.cats], cards=cards,
                        leader_hp=self.leader_hp, leader_hp_max=self.leader_hp_max,
                        collars=tuple(self.collars))

    def deck_size(self) -> int:
        return len(self.cats) + len(self.cards)

    @property
    def can_skip_draft(self) -> bool:
        return self.status == "draft" and bool(self._mapgen().get("draft_skip", False))

    @property
    def rest_options(self) -> list[str]:
        """Escolhas validas agora, na ordem de data/run.json; [] fora do descanso."""
        if self.status != "rest":
            return []
        return [o for o in self._configured_rest()
                if o != "remover" or self.removable_refs()]

    def removable_refs(self) -> list[str]:
        """Ids (gato ou carta) que podem sair do deck no descanso, sem repetir.

        O deck nunca fica com menos cartas que `rules.duel.initial_hand`, nem sem
        nenhum corpo (gato ou Espirito)."""
        if self.deck_size() - 1 < self.content.rules["duel"]["initial_hand"]:
            return []
        bodies = len(self.cats) + sum(c in self.content.specials for c in self.cards)
        refs = [c.id for c in self.cats] + self.cards
        if bodies <= 1:
            refs = [r for r in self.cards if r not in self.content.specials]
        return list(dict.fromkeys(refs))

    def _mapgen(self) -> dict[str, Any]:
        return _stage_mapgen(self.content, self.stage)

    def _configured_rest(self) -> list[str]:
        opts = self._mapgen().get("rest_options")
        if opts is None:                       # run.json sem mapgen: so o draft
            opts = ["draft"]
        unknown = [o for o in opts if o not in REST_OPTIONS]
        if unknown:
            raise ValueError(f"run.json: rest_options desconhecidas {unknown}")
        return [o for o in opts if o != "draft" or self.cfg.get("rest_draft", True)]

    def _need(self, status: str, what: str) -> None:
        if self.status != status:
            raise IllegalAction(f"{what}: run em '{self.status}', esperado '{status}'")

    # ------------------------------------------------------------ transicoes
    def choose_node(self, node_id: str) -> None:
        self._need("map", "choose_node")
        for n in self._reachable():
            if n["id"] == node_id:
                self.node = copy.deepcopy(n)
                break
        else:
            raise IllegalAction(f"no '{node_id}' nao esta disponivel nesta camada")
        self.path.append(node_id)
        if self.node["tipo"] != "descanso":
            self.status = "duel"
        elif self._mapgen().get("rest_options") is not None:
            self.status = "rest"
            if not self.rest_options:
                self._finish_rest()
        elif self.cfg.get("rest_draft", True):
            self._open_draft("draft_options_rest", 1, fallback="draft_options")
        else:
            self._finish_rest()

    # ------------------------------------------------------------ descanso
    def _need_rest(self, option: str, what: str) -> None:
        self._need("rest", what)
        if option not in self.rest_options:
            raise IllegalAction(f"{what}: opcao '{option}' indisponivel neste descanso")

    def rest_heal(self) -> int:
        """Cura o Lider (rules.run_hp.rest_heal, ate o maximo); devolve o quanto curou."""
        self._need_rest("curar", "rest_heal")
        gain = self._heal(self.content.rules["run_hp"]["rest_heal"])
        self._finish_rest()
        return gain

    def rest_remove(self, ref: str) -> None:
        """Tira do deck da run 1 copia de `ref` (id de gato ou de carta)."""
        self._need_rest("remover", "rest_remove")
        if ref not in self.removable_refs():
            raise IllegalAction(f"rest_remove: '{ref}' nao pode ser removido do deck")
        cat = next((c for c in self.cats if c.id == ref), None)
        if cat is not None:
            self.cats.remove(cat)
            self.removed_cats.append(cat)
        else:
            self.cards.remove(ref)
        self._finish_rest()

    def rest_draft(self) -> None:
        """Troca o descanso pelo draft de descanso (status vira "draft")."""
        self._need_rest("draft", "rest_draft")
        self._open_draft("draft_options_rest", 1, fallback="draft_options")

    def _finish_rest(self) -> None:
        self.nodes_cleared += 1
        self._advance()

    def start_duel(self, rng: Random, player_first: bool | None = None) -> Duel:
        self._need("duel", "start_duel")
        if self.duel is not None:
            raise IllegalAction("start_duel: duelo ja em andamento")
        enemy = self.node["inimigo"]
        if not enemy:
            raise IllegalAction(f"no '{self.node['id']}' sem inimigo")
        deck = self.deck_spec()
        # tutorial: no 2o duelo a mao inicial traz um gato com mania
        deck.mania_in_hand = self.tutorial and sum(self.wins.values()) == 1
        if deck.mania_in_hand:
            self._lend_mania_cat(deck, rng)
        foe = enemy_deck_spec(self.content, enemy, rng)
        if self.stage == ESTREIA and self.content.progression:
            foe.leader_hp = self.content.progression["estreia"]["leader_hp"].get(
                enemy, foe.leader_hp)
        self.duel = new_duel(self.content, rng, deck, foe, player_first)
        return self.duel

    def _lend_mania_cat(self, deck: DeckSpec, rng: Random) -> None:
        """Deck sem gato com mania: um da colecao entra no lugar de um do deck, so
        neste duelo (`cats` e o deck salvo nao mudam)."""
        if not deck.cats or any(c.mania for c in deck.cats):
            return
        donor = next((c for c in self.reserve + self.removed_cats if c.mania), None)
        if donor is not None:
            deck.cats[rng.randrange(len(deck.cats))] = copy.copy(donor)

    def finish_duel(self, duel: Duel) -> list[Event]:
        """Fecha o duelo na run; devolve os eventos de coleira (Antipulgas)."""
        self._need("duel", "finish_duel")
        if duel is not self.duel:
            raise IllegalAction("finish_duel: duelo nao pertence a esta run")
        if duel.winner is None:
            raise IllegalAction("finish_duel: duelo ainda nao terminou")
        self.duel = None
        self.leader_hp = max(0, duel.sides["player"].leader_hp)
        if duel.winner != "player":
            self._finish("derrota")
            return []
        events = self._after_victory()
        self.nodes_cleared += 1
        tipo = self.node["tipo"]
        self.wins[tipo] = self.wins.get(tipo, 0) + 1
        if self.node["tipo"] == "chefe":
            self._finish("vitoria")
        elif self.node["tipo"] == "elite":
            count = self._mapgen().get("elite_drafts", self.cfg.get("drafts_elite", 1))
            if count > 0:
                self._open_draft("draft_options_elite", count, fallback="draft_options")
            else:
                self._after_drafts()
        else:
            self._open_draft("draft_options", 1)
        return events

    def _after_victory(self) -> list[Event]:
        if ANTIPULGAS not in self.collars:
            return []
        gain = self._heal(collar_params(self.content, ANTIPULGAS)["cura"])
        if not gain:
            return []
        return [CollarTriggered("player", ANTIPULGAS),
                LeaderHealed("player", gain, self.leader_hp)]

    def _heal(self, amount: int) -> int:
        gain = max(0, min(amount, self.leader_hp_max - self.leader_hp))
        self.leader_hp += gain
        return gain

    # ------------------------------------------------------------ coleiras
    def _after_drafts(self) -> None:
        """Depois dos drafts de um no: elite ainda oferece uma coleira nova."""
        count = self._mapgen().get("elite_collar_options", 0)
        allowed = self.content.collars if self.pools is None else self.pools["collars"]
        free = [c for c in self.content.collars
                if c in allowed and c not in self.collars]
        if self.node["tipo"] == "elite" and count and free:
            self.collar_options = self.rng.sample(free, min(count, len(free)))
            self.status = "collar"
        else:
            self._advance()

    def pick_collar(self, index: int) -> list[Event]:
        """Fica com `collar_options[index]`; devolve os eventos imediatos."""
        self._need("collar", "pick_collar")
        if isinstance(index, bool) or not isinstance(index, int) \
                or not 0 <= index < len(self.collar_options):
            raise IllegalAction(f"pick_collar: indice invalido {index!r}")
        collar = self.collar_options[index]
        self.collars.append(collar)
        self.collar_options = []
        events: list[Event] = []
        if collar == PLAQUINHA_DE_PRATA:
            p = collar_params(self.content, collar)
            self.leader_hp_max += p["hp_max"]
            events = [CollarTriggered("player", collar),
                      LeaderMaxChanged("player", p["hp_max"], self.leader_hp,
                                       self.leader_hp_max)]
            gain = self._heal(p["cura"])
            if gain:
                events.append(LeaderHealed("player", gain, self.leader_hp))
        self._advance()
        return events

    def pick_draft(self, index: int) -> str:
        self._need("draft", "pick_draft")
        if isinstance(index, bool) or not isinstance(index, int) \
                or not 0 <= index < len(self.draft_options):
            raise IllegalAction(f"pick_draft: indice invalido {index!r}")
        card = self.draft_options[index]
        self.cards.append(card)
        self._draft_taken.append(card)
        self._next_draft()
        return card

    def skip_draft(self) -> None:
        """Pula o draft atual sem premio; numa sequencia, abre o seguinte."""
        self._need("draft", "skip_draft")
        if not self.can_skip_draft:
            raise IllegalAction("skip_draft: esta run nao permite pular o draft")
        self._next_draft()

    def _next_draft(self) -> None:
        self.draft_options = []
        if self.drafts_left > 0:
            self.drafts_left -= 1
            self._roll_draft()
            return
        self.draft_total = 0
        self._draft_taken = []
        if self.node["tipo"] == "descanso":
            self.nodes_cleared += 1
        self._after_drafts()

    def _advance(self) -> None:
        self.node = None
        self.layer += 1
        if self.layer >= len(self.layers):
            self._finish("vitoria")
        else:
            self.status = "map"

    def abandon(self) -> None:
        if self.status == "finished":
            raise IllegalAction("run ja encerrada")
        self.duel = None
        self._finish("derrota")

    # ------------------------------------------------------------ internos
    def _open_draft(self, key: str, count: int, fallback: str = "draft_options") -> None:
        self._draft_key = key if key in self.cfg else fallback
        self.draft_total = max(1, int(count))
        self.drafts_left = self.draft_total - 1
        self._draft_taken = []
        self._roll_draft()

    def _roll_draft(self) -> None:
        n = self.cfg.get(self._draft_key, 3)
        pool = draft_pool(self.content)
        if self.pools is not None:
            allowed = set(self.pools["effects"]) | set(self.pools["specials"])
            pool = [c for c in pool if c in allowed]
        fresh = [c for c in pool if c not in self._draft_taken]
        if len(fresh) >= min(n, len(pool)):   # sem repetir a ja escolhida na sequencia
            pool = fresh
        self.draft_options = self.rng.sample(pool, min(n, len(pool)))
        self.status = "draft"

    def _finish(self, result: str) -> None:
        self.status = "finished"
        self.result = result
        self.node = None
        self.draft_options = []
        self.collar_options = []
        self.drafts_left = self.draft_total = 0
        self._draft_taken = []

    # ------------------------------------------------------------ serializacao
    def to_dict(self) -> dict[str, Any]:
        if self.duel is not None:
            raise IllegalAction("to_dict: a run so e salva entre duelos")
        return {
            "version": 1,
            "stage": self.stage, "tutorial": self.tutorial,
            "pools": copy.deepcopy(self.pools),
            "status": self.status, "result": self.result, "layer": self.layer,
            "nodes_cleared": self.nodes_cleared, "node": copy.deepcopy(self.node),
            "wins": dict(self.wins),
            "draft_options": list(self.draft_options),
            "drafts_left": self.drafts_left, "draft_total": self.draft_total,
            "draft_taken": list(self._draft_taken), "draft_key": self._draft_key,
            "cats": [asdict(c) for c in self.cats], "cards": list(self.cards),
            "reserve": [asdict(c) for c in self.reserve],
            "leader_hp": self.leader_hp, "leader_hp_max": self.leader_hp_max,
            "removed_cats": [asdict(c) for c in self.removed_cats],
            "collars": list(self.collars), "collar_options": list(self.collar_options),
            "path": list(self.path), "map": copy.deepcopy(self._map),
            "rng": _rng_state(self.rng),
        }

    @classmethod
    def from_dict(cls, content: Content, d: dict[str, Any]) -> "Run":
        if d.get("version") != 1:
            raise ValueError(f"versao de run desconhecida: {d.get('version')!r}")
        if d["status"] not in RUN_STATUSES:
            raise ValueError(f"status de run invalido: {d['status']!r}")
        run = cls(content, Random(), [Cat(**c) for c in d["cats"]],
                  copy.deepcopy(d.get("map")), stage=d.get("stage", LIGA),
                  tutorial=d.get("tutorial", False))
        run.pools = copy.deepcopy(d.get("pools"))
        run.reserve = [Cat(**c) for c in d.get("reserve", [])]
        run.collars = list(d.get("collars", []))
        run.collar_options = list(d.get("collar_options", []))
        run.path = list(d.get("path", []))
        run.status, run.result, run.layer = d["status"], d["result"], d["layer"]
        run.nodes_cleared = d["nodes_cleared"]
        run.wins = dict(d.get("wins", {}))
        run.node = copy.deepcopy(d["node"])
        run.draft_options = list(d["draft_options"])
        run.cards = list(d["cards"])
        run.leader_hp_max = d.get("leader_hp_max", run.leader_hp_max)
        run.leader_hp = d.get("leader_hp", run.leader_hp_max)
        run.removed_cats = [Cat(**c) for c in d.get("removed_cats", [])]
        in_draft = run.status == "draft"
        run.drafts_left = d.get("drafts_left", 0)
        run.draft_total = d.get("draft_total", 1 if in_draft else 0)
        run._draft_taken = list(d.get("draft_taken", []))
        run._draft_key = d.get("draft_key", "draft_options")
        _set_rng_state(run.rng, d["rng"])
        return run


def new_run_from_save(content: Content, save: Any, rng: Random, stage: str | None = None,
                      tutorial: bool = False) -> Run:
    """Run com o deck salvo (`save.deck`) da colecao e o progresso do save.
    `stage` None = a Liga se a Estreia ja foi vencida, senao a Estreia."""
    by_id = {c.id: c for c in save.cats}
    try:
        cats = [by_id[i] for i in save.deck]
    except KeyError as e:
        raise IllegalAction(f"deck usa gato inexistente {e.args[0]!r}") from None
    busy = set(save.deck) | {b[k] for b in save.breeding for k in ("male", "female")}
    reserve = [c for c in save.cats if c.mania and c.id not in busy
               and c.stage == "adult" and c.rest_runs_left == 0]
    return new_run(content, rng, cats, stage=stage, progress=save.progress,
                   tutorial=tutorial, reserve=reserve)


def new_run(content: Content, rng: Random, cats: list[Cat] | None = None,
            stage: str | None = None, progress: dict[str, Any] | None = None,
            tutorial: bool = False, reserve: list[Cat] | None = None) -> Run:
    """Cria a run. Sem `cats`: deck inicial sorteado pelo `rng`. Com `cats` (deck
    da colecao): usa copias desses gatos (mesmos ids e nomes), sem sortear.

    Sem `progress`: tudo liberado, HP base e Liga. `tutorial` so vale na Estreia:
    a mao inicial do 2o duelo traz um gato com mania (se o deck nao tiver, um de
    `reserve` entra so naquele duelo). O mapa e o mesmo de sempre."""
    cfg = _run_cfg(content)
    if stage is None:
        stage = default_stage(content, progress)
    if stage not in available_stages(content, progress):
        raise IllegalAction(f"torneio '{stage}' indisponivel")
    if tutorial and stage != ESTREIA:
        raise IllegalAction("o tutorial so existe na Estreia")
    start = cfg["start_deck"]
    size = player_deck_size(content)
    if cats is not None:
        if len(cats) != size:
            raise IllegalAction(f"o deck da run precisa de {size} gatos (veio {len(cats)})")
        if len({c.id for c in cats}) != len(cats):
            raise IllegalAction("deck da run com gatos repetidos")
        if any(c.stage != "adult" or c.rest_runs_left != 0 for c in cats):
            raise IllegalAction("deck da run so aceita adultos disponiveis")
    elif start.get("origem", "sorteio") != "sorteio":
        raise ValueError(f"start_deck.origem desconhecida: '{start.get('origem')}'")
    elif not content.rules.get("player_deck") and start["gatos"] != size:
        raise ValueError(f"start_deck.gatos ({start['gatos']}) != rules.duel.deck_size ({size})")
    # o mapa e sorteado antes dos gatos: mesma seed, mesmo mapa, com ou sem colecao
    estreia = stage == ESTREIA
    gen = _stage_mapgen(content, stage) if estreia else cfg.get("mapgen")
    run_map = generate_map(gen, rng, choice_before_boss=estreia) if gen else None
    if cats is None:
        cats = []
        for i in range(size):
            cat = roll_cat(content, rng)
            cat.id = f"run-{i + 1}"
            cats.append(cat)
    else:
        cats = [copy.copy(c) for c in cats]
    run = Run(content, rng, cats, run_map, stage=stage, progress=progress,
              tutorial=tutorial)
    run.cards = player_tricks(content, progress)
    if tutorial:
        run.reserve = [copy.copy(c) for c in reserve or []]
    return run
