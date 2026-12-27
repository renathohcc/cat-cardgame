"""Controlador do duelo: estado da selecao, clique -> acao, fila de animacao e log.

Puro (sem pygame): da para testar sem janela. So chama a API publica do core
(`new_duel`, `legal_actions`, `attack_targets`, `apply_action`, `view`,
`choose_action`) e nunca reimplementa regra: tudo que e permitido vem de
`legal_actions`/`attack_targets`. O estado mostrado (`shown`) e uma copia da
`view` que os eventos de `apply_action` vao atualizando, beat por beat, para a
animacao mostrar os passos em ordem; ao esvaziar a fila ele e ressincronizado
com o core.

Elementos clicaveis (`elem`), como o layout os devolve:
    ("hand", i)  ("slot", side, n)  ("leader", side)  ("pass",)  ("again",)  ("repeat",)

Selecao (`sel`):
    ("hand", i)         carta da mao (gato, Espirito ou efeito)
    ("enter", i, slot)  Espirito ja posicionado no slot, esperando o alvo do "ao entrar"
    ("slot", n)         gato proprio pronto para atacar
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from random import Random
from typing import Any, Callable

from core import load_content, roll_cat
from core.ai import choose_action
from core.duel import (
    apply_action, attack_targets, card_cost, card_targets,
    keyword_info, legal_actions, new_duel,
    new_duel_vs_enemy, view,
)
from core.types import (
    Attack, Attacked, AtkBuffExpired, AtkBuffed, AtkReduced, Card, CatDied, CatPlayed, Content,
    DamageDealt, Deadlock, DeckSpec, DiceRolled, Drew, DrawSkipped, Duel, DuelEnded, DuelView,
    EffectPlayed, EndTurn, EnergyChanged, FieldCat, Healed, IllegalAction, LeaderDamaged,
    LeaderHealed, PlayCat, PlayEffect, TurnStarted, CatMoved, CatSurvived, ManiaExpired,
    ManiaTriggered, PositionChanged, CollarTriggered, KeywordGained, LeaderMaxChanged,
)
from core.manias import FA_DE_CAIXA
from ui import anim, audio, collar_icons as CI, stage, text as T, timing as timing_mod
from ui import assets, mania_events as ME

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
INTRO_TIME = 2.4          # padrao da entrada do chefe; o valor real e `boss_intro.duration`
LOG_MAX = 80


@dataclass
class Fx:
    """Efeito visual de vida curta. `slot=None` = Lider."""
    kind: str                 # float | flash | lunge | die | poof | enter | draw | play | gems
    side: str
    slot: int | None
    life: float
    text: str = ""
    color: str = "bad"
    card: Any = None
    to_side: str | None = None
    to_slot: int | None = None
    age: float = 0.0
    amount: int = 0           # numero mostrado (dano/cura), p/ estilo do numero
    data: Any = None          # dados extras do efeito (origem da carta, energia...)
    recoil: int = 0           # investida: quanto o gato recua antes do bote
    style: str = ""           # investida: movimento da raca (stage.json `racas.*.movimento`)


class LogLine(tuple):
    """Linha do registro: desempacota como (texto, lado); `icon` (attack|damage|heal|skull|None)
    e so para o desenho."""
    icon: str | None

    def __new__(cls, text: str, side: str, icon: str | None = None) -> "LogLine":
        obj = super().__new__(cls, (text, side))
        obj.icon = icon
        return obj


ATK_LOSS_DY = 56                                # px: abaixo do aviso da mania e do dano


def _log_icon(ev: Any) -> str | None:
    if isinstance(ev, Attacked):
        return "attack"
    if isinstance(ev, (DamageDealt, LeaderDamaged)):
        return "damage"
    if isinstance(ev, (Healed, LeaderHealed)):
        return "heal"
    if isinstance(ev, CatDied):
        return "skull"
    if isinstance(ev, (ManiaTriggered, ManiaExpired)):
        return "mania-" + ev.mania
    if isinstance(ev, AtkReduced):
        return "mania-sete-vidas"                     # so Sete vidas tira ATK assim
    if isinstance(ev, CollarTriggered):
        return "collar-" + ev.collar
    return None


@dataclass
class Beat:
    events: list
    duration: float


@dataclass
class Toast:
    text: str
    kind: str = "error"       # error | warn | info
    ttl: float = 2.5


def load_game_content() -> Content:
    return load_content(DATA_DIR)


class Controller:
    night = False             # duelo da Primeira Noite (ui/night_controller.py)

    def shows(self, part: str) -> bool:
        """Parte da tela ja ensinada? (a noite esconde as que faltam; o resto mostra tudo)."""
        return True

    def __init__(self, content: Content, seed: int, *, ai_delay: float | None = None,
                 seed_source: Callable[[], int] | None = None, enemy_id: str | None = None,
                 enemy_random: bool = False, player_spec: DeckSpec | None = None,
                 duel: Duel | None = None, timing: timing_mod.Timing | None = None) -> None:
        """`enemy_id` None = duelo antigo (dois decks sorteados); com id usa
        `new_duel_vs_enemy`. `enemy_random` sorteia o inimigo a cada partida (pelo seed).
        `player_spec` fixa o deck do jogador (cenas/testes). `duel` usa um duelo ja criado
        (a mini-run cria o duelo por `Run.start_duel`; vale so para a primeira partida) e
        liga `run_mode` (o painel final mostra CONTINUAR em vez de jogar de novo)."""
        self.content = content
        self.preset_duel = duel
        self.run_mode = duel is not None
        self.enemy_id = enemy_id
        self.enemy_random = enemy_random
        self.player_spec = player_spec
        self.seed_source = seed_source or (lambda: Random().randrange(1, 10**6))
        self.speed = 1.0
        self.reduce_effects = False               # opcoes: sem tremor, clarao e camera lenta
        self.timing = timing or timing_mod.current()
        self.ai_delay = self.timing.duelo.espera_ia if ai_delay is None else ai_delay
        self.enemy_speed: str = self.timing.enemy_speed.default   # chave de enemy_speed.options
        self.new_game(seed)

    # ------------------------------------------------------------ partida
    def new_game(self, seed: int) -> None:
        self.seed = seed
        rng = Random(seed)
        if self.enemy_random:
            self.enemy_id = Random(seed).choice(sorted(self.content.enemies))
        player = self.player_spec or (None if self.preset_duel else self._deck(rng, "p"))
        if self.preset_duel is not None:
            self.duel, self.preset_duel = self.preset_duel, None
        elif self.enemy_id is not None:
            self.duel = new_duel_vs_enemy(self.content, player, self.enemy_id, rng)
        else:
            self.duel = new_duel(self.content, rng, player, self._deck(rng, "e"))
        self.enemy: dict | None = (self.content.enemies.get(self.enemy_id)
                                   if self.enemy_id else None)
        self.final_line: str | None = None
        self.spoken_line: str | None = None           # fala gravada do fim (rival com stage.json)
        self.line_rng = Random(seed + 2)
        self.ai_rng = Random(seed + 1)
        self.beats: deque[Beat] = deque()
        self.cur: Beat | None = None
        self.beat_t = 0.0
        self.fx: list[Fx] = []
        self.log: list[LogLine] = []
        self.rev = 0                                  # muda a cada acao (chave do cache da previa)
        self.pv_cache: tuple | None = None
        self.toast: Toast | None = None
        self.banner: tuple[list[str], float] | None = None
        self.banner_total = 0.0
        self.hitstop_t = 0.0
        self.shake: tuple[float, float] | None = None   # (amplitude, duracao)
        self.shake_age = 0.0
        self.intro_t: float | None = 0.0 if self._is_boss() else None
        self.sel: tuple | None = None
        self.sel_targets: list[tuple] = []
        self.confirming = False
        self._zooming = False                         # AtkBuffed em curso vem dos Zoomies
        self._fallen: dict[tuple[str, int], str] = {}  # nome de quem acabou de sair de cada slot
        self.ai_t = 0.0
        self.over_t = 0.0
        self.log_open = False
        self.rival = stage.rival_cfg(self.enemy_id)
        self.voices = stage.VoiceDirector(self.rival, Random(seed + 3), self.timing.balao.duracao,
                                          audio.voice_length)
        self.hit_face_t = 0.0
        self.crowd_t = 0.0
        self.slow_t = 0.0
        self.music_cut = False
        self.seq: tuple[str, float] | None = None
        self.kills_in_turn = 0
        self.strike: dict | None = None             # ataque em curso (raca, nivel, alvo)
        self._levels: dict[int, str] = {}
        self.pace = 1.0                             # aceleracao do turno do rival (alvo de tempo)
        self.pace_elapsed = 0.0
        self.in_deadlock = False
        self.stats = {"lost": 0, "killed": 0, "deadlock": False}
        self.turn_energy = {"player": 0, "enemy": 0}
        self.energy_cap = self.content.rules["duel"]["energy_cap"]
        self._dirty = False
        self.phase = "dice"
        self.dice_t = 0.0
        self.first = self.duel.first_side
        self.shown: DuelView = view(self.duel, "player")
        for ev in self.duel.log:                      # dado e compra inicial (ja no estado)
            if isinstance(ev, TurnStarted):
                self.turn_energy[ev.side] = ev.energy
            line = self._collar_line(ev) or T.describe(ev, self.shown)
            if line and not isinstance(ev, (Drew, DrawSkipped)):
                self._log(*line, icon=_log_icon(ev))
        self.refresh()

    def _deck(self, rng: Random, prefix: str) -> DeckSpec:
        cats = []
        for i in range(self.content.rules["duel"]["deck_size"]):
            cat = roll_cat(self.content, rng)
            cat.id = f"{prefix}{i + 1}"
            cats.append(cat)
        return DeckSpec(cats=cats)

    def again(self) -> None:
        self.new_game(self.seed_source())

    def repeat(self) -> None:
        self.new_game(self.seed)

    # ------------------------------------------------------------ estado derivado
    def refresh(self) -> None:
        """Ressincroniza `shown` e os conjuntos de jogadas legais com o core."""
        d = self.duel
        self.shown = view(d, "player")
        self.legal = legal_actions(d)
        self.playable: dict[int, set[int]] = {}
        self.attackers: set[int] = set()
        if d.winner is None and d.turn_side == "player":
            for a in self.legal:
                if isinstance(a, PlayCat):
                    self.playable.setdefault(a.hand_index, set()).add(a.slot)
                elif isinstance(a, PlayEffect):
                    self.playable.setdefault(a.hand_index, set())
            for n in range(len(self.shown.me.field)):
                if attack_targets(d, n):
                    self.attackers.add(n)
        self.sel = None
        self.sel_targets = []
        self.confirming = False

    def intro_time(self) -> float:
        """Duracao da entrada do chefe (`boss_intro.duration`; padrao 2.4)."""
        try:
            return float(self.timing.boss_intro.duration)
        except (AttributeError, KeyError, TypeError, ValueError):
            return INTRO_TIME

    @property
    def intro(self) -> bool:
        """Entrada do chefe em curso (acontece antes do dado; clique/tecla pula)."""
        return self.phase == "dice" and self.intro_t is not None

    @property
    def idle(self) -> bool:
        return self.phase == "play" and self.cur is None and not self.beats

    def can_act(self) -> bool:
        return self.idle and self.duel.winner is None and self.duel.turn_side == "player"

    @property
    def over(self) -> bool:
        return self.phase == "over"

    @property
    def final_visible(self) -> bool:
        return self.phase == "over" and self.over_t >= 0.8

    @property
    def pass_only(self) -> bool:
        """So resta passar o turno (o botao pisca)."""
        return self.can_act() and all(isinstance(a, EndTurn) for a in self.legal)

    def hand_cost(self, card: Card) -> int:
        """Custo efetivo da carta da mao do jogador (o `core` decide: Guizo)."""
        return card_cost(self.duel, "player", card)

    def hand_state(self, i: int) -> tuple[bool, list[str]]:
        """(jogavel, linhas curtas do motivo) da carta i da mao do jogador."""
        if not self.can_act():
            return True, []
        if i in self.playable:
            return True, []
        card = self.shown.me.hand[i]
        cost = self.hand_cost(card)
        if cost > self.shown.me.energy:
            return False, T.energy_short_reason(cost, self.shown.me.energy)
        if card.kind == "effect":
            return False, ["SEM ALVO", "VÁLIDO"]
        return False, ["SEM SLOT", "VAZIO"]

    # ------------------------------------------------------------ alvos de efeito
    @staticmethod
    def effect_plan(card: Card) -> tuple[str | None, str | None]:
        """(lado do gato escolhido, lado do Lider fixo) das acoes da carta. So exibicao:
        a validade vem de `card_targets`/`legal_actions`. (None, None) = sem alvo."""
        choice = leader = None
        for a in card.actions:
            alvo = a.get("alvo")
            if alvo == "inimigo_escolhido":
                choice = "enemy"
            elif alvo == "aliado_escolhido":
                choice = "player"
            elif alvo == "lider_inimigo" and leader is None:
                leader = "enemy"
            elif alvo == "lider_proprio" and leader is None:
                leader = "player"
        return choice, (None if choice else leader)

    def sel_card(self) -> Card | None:
        """Carta da mao envolvida na selecao atual (ou None)."""
        if (self.sel and self.sel[0] in ("hand", "enter")
                and self.sel[1] < len(self.shown.me.hand)):
            return self.shown.me.hand[self.sel[1]]
        return None

    def targeting(self) -> bool:
        """Esperando o jogador escolher um alvo para uma carta (efeito ou Espirito)."""
        card = self.sel_card()
        if card is None:
            return False
        return self.sel[0] == "enter" or card.kind == "effect"

    def needs_confirm(self) -> bool:
        """Efeito selecionado sem alvo: um segundo clique na carta o usa."""
        card = self.sel_card()
        return (card is not None and self.sel[0] == "hand" and card.kind == "effect"
                and self.effect_plan(card) == (None, None))

    def slot_target(self, side: str, n: int) -> str | None:
        """Rotulo do destaque do gato em (side, n): "ATACAR", "ALVO" ou None."""
        if ("slot", n) not in self.sel_targets:
            return None
        if self.sel and self.sel[0] == "slot":
            return "ATACAR" if side == "enemy" else None
        card = self.sel_card()
        if card is None:
            return None
        return "ALVO" if self.effect_plan(card)[0] == side else None

    def target_blocked(self, side: str, n: int) -> str | None:
        """Gato que NAO pode ser escolhido agora: "taunt" (Provocar na frente), "dim" ou None."""
        if ("slot", n) in self.sel_targets:
            return None
        fc = T.side_view(self.shown, side).field[n]
        if fc is not None and fc.boxed and (self.sel and self.sel[0] == "slot" and side == "enemy"
                                            or self.targeting() and self.effect_plan(self.sel_card())[0] == side):
            return "dim"                                  # na caixa: a caixa aparece, sem escudo
        if self.sel and self.sel[0] == "slot":
            if side != "enemy":
                return None
            return "taunt" if self.taunt_in_way() else "dim"
        card = self.sel_card()
        if card is not None and self.targeting() and self.effect_plan(card)[0] == side:
            return "dim"
        return None

    def leader_blocked(self, side: str) -> bool:
        """Lider inimigo protegido por Provocar enquanto um gato seu esta selecionado."""
        return (side == "enemy" and bool(self.sel) and self.sel[0] == "slot"
                and ("leader",) not in self.sel_targets)

    def leader_target(self, side: str) -> str | None:
        """"attack", "effect" ou None: o Lider de `side` e alvo valido agora?"""
        if ("leader",) not in self.sel_targets:
            return None
        if self.sel and self.sel[0] == "slot":
            return "attack" if side == "enemy" else None
        card = self.sel_card()
        if card is not None and self.effect_plan(card)[1] == side:
            return "effect"
        return None

    def spirit_ghost(self) -> tuple[int, Card] | None:
        """(slot, carta) do Espirito posicionado e esperando o alvo."""
        card = self.sel_card()
        if card is not None and self.sel[0] == "enter":
            return self.sel[2], card
        return None

    def enemy_name(self) -> str:
        return self.enemy["nome"] if self.enemy else "Inimigo"

    def cat_status(self, side: str, fc: FieldCat) -> tuple[str, str]:
        """(chave, texto) do estado do gato em campo, para destaque/tooltip."""
        if self.duel.turn_side != side or self.duel.winner is not None:
            return "idle", ""
        if fc.asleep:
            return "sleep", "Dormindo: não ataca neste turno"
        if fc.attacked:
            return "spent", "Já atacou neste turno"
        if side == "player" and self.idle:
            slot = next((n for n, c in enumerate(self.shown.me.field) if c is not None
                         and c.card is fc.card), None)
            if slot is not None and slot in self.attackers:
                return "ready", "Pode atacar"
            if fc.ready:
                return "wait", "Ninguém pode atacar neste turno (quem começa não ataca no 1o turno)"
            return "new", "Acabou de entrar: não ataca neste turno"
        if fc.ready:
            return "ready", "Pode atacar"
        return "new", "Acabou de entrar: não ataca neste turno"

    def taunt_in_way(self) -> bool:
        return any(fc is not None and "provocar" in fc.keywords and not fc.boxed
                   for fc in self.shown.opponent.field)

    def keyword_text(self, kid: str) -> tuple[str, str]:
        info = keyword_info(self.content, kid)
        return info["nome"], info["texto"]

    # ------------------------------------------------------------ mensagens
    def say(self, text: str, kind: str = "error", ttl: float = 2.5) -> None:
        self.toast = Toast(text, kind, ttl)
        if kind == "error":
            audio.sfx("ui_denied")

    def _log(self, text: str, side: str, icon: str | None = None) -> None:
        self.log.append(LogLine(text, side, icon))
        del self.log[:-LOG_MAX]

    def has_other_moves(self) -> bool:
        """Ha jogada legal alem de EndTurn (decidido so por `legal_actions`)."""
        return self.can_act() and any(not isinstance(a, EndTurn) for a in self.legal)

    def hint(self) -> str:
        if self.confirming:
            return "Passar mesmo assim? (E/ESC)"
        if self.phase == "dice":
            return "Clique para continuar"
        if self.over:
            return "Fim do duelo"
        if self.duel.turn_side == "enemy":
            return "Turno do inimigo..."
        if not self.idle:
            return "..."
        card = self.sel_card()
        if self.sel and self.sel[0] == "enter":
            return "Escolha o alvo (ESC)"
        if card is not None and card.kind == "effect":
            if self.needs_confirm():
                return "Clique de novo p/ usar"
            return "Clique no alvo (ESC)"
        if self.sel and self.sel[0] == "hand":
            return "Escolha um slot (ESC)"
        if self.sel:
            return "Escolha o alvo (ESC)"
        if self.pass_only:
            return "Passe o turno (E/ESPAÇO)"
        return "Escolha carta ou gato"

    # ------------------------------------------------------------ entrada
    def click(self, elem: tuple | None) -> None:
        if self.intro:
            self.intro_t = None
            return
        if self.phase == "dice":
            self.dismiss_dice()
            return
        if self.log_open:                          # qualquer clique fecha o registro
            self.log_open = False
            return
        if elem is not None and elem[0] == "log":
            self.toggle_log()
            return
        if self.phase == "over":
            if self.final_visible and elem:
                if self.run_mode:                  # a run trata o "continuar"
                    return
                if elem[0] == "again":
                    self.again()
                elif elem[0] == "repeat":
                    self.repeat()
            return
        if not self.can_act():
            if self.shown.turn_side == "enemy" or not self.idle:
                self.skip()                        # clique acelera a jogada atual
            return
        before = self.sel
        self._click_play(elem)
        if self.sel is not None and self.sel != before:
            audio.sfx("ui_click")

    # ------------------------------------------------------------ registro e palco
    def toggle_log(self) -> None:
        self.log_open = not self.log_open and self.phase in ("play", "over")
        if self.log_open:
            self.cancel()
            audio.sfx("ui_open_modal")

    @property
    def balloon(self) -> stage.Balloon | None:
        return self.voices.balloon

    def expression(self) -> str:
        """Expressao do rival agora (so do estado e dos eventos ja mostrados)."""
        if self.balloon is not None:
            return self.balloon.expression
        if self.hit_face_t > 0:
            return "atingido"
        foe = self.shown.opponent
        if stage.is_desperate(foe.leader_hp, foe.leader_hp_max):
            return "desesperado"
        return "normal"

    def _speak(self, moment: str) -> bool:
        got = self.voices.trigger(moment)
        if got is not None:
            audio.voice(got.audio)
        return got is not None

    def _click_play(self, elem: tuple | None) -> None:
        if self.confirming:
            if elem == ("pass_yes",):
                self.confirm_end_turn()
            else:                                  # Nao, ou qualquer outro lugar
                self.cancel_confirm()
            return
        if elem is None or elem[0] == "none":
            self.cancel()
            return
        kind = elem[0]
        if kind == "pass":
            self.request_end_turn()
        elif kind == "hand":
            self._click_hand(elem[1])
        elif kind == "slot":
            self._click_slot(elem[1], elem[2])
        elif kind == "leader":
            self._click_leader(elem[1])

    def end_turn(self) -> None:
        if self.can_act():
            self._do(EndTurn())

    def request_end_turn(self) -> None:
        """Botao/tecla E: passa direto se so resta EndTurn; senao pede confirmacao.
        Com a confirmacao aberta, repetir o pedido (E) confirma. Nada com o registro aberto."""
        if self.log_open or not self.can_act():
            return
        if self.confirming:
            self.confirm_end_turn()
        elif self.has_other_moves():
            self.cancel()
            self.confirming = True
            audio.sfx("ui_open_modal")
        else:
            self.end_turn()

    def confirm_end_turn(self) -> None:
        if self.confirming and not self.log_open:
            self.end_turn()

    def cancel_confirm(self) -> None:
        self.confirming = False

    def cancel(self) -> None:
        self.sel = None
        self.sel_targets = []
        self.confirming = False

    def escape(self) -> bool:
        """ESC: cancela selecao/confirmacao. False = nada a cancelar (a UI abre a pausa)."""
        if self.log_open:
            self.log_open = False
            return True
        if self.sel is not None or self.confirming:
            self.cancel()
            return True
        return False

    def space_key(self) -> None:
        """ESPACO: passa o turno quando e a vez do jogador (com a confirmacao de sempre se ainda
        ha jogada); fora disso pula o passo atual (dado, animacao, espera da IA). Nada com o
        registro aberto."""
        if self.log_open:
            return
        if self.can_act():
            self.request_end_turn()
        else:
            self.skip()

    def draggable(self, elem: tuple | None) -> bool:
        """Se `elem` pode virar origem de arrastar (carta jogavel ou gato que ataca)."""
        if not elem or not self.can_act() or self.confirming or self.log_open:
            return False
        if elem[0] == "hand":
            return elem[1] in self.playable
        return elem[0] == "slot" and elem[1] == "player" and elem[2] in self.attackers

    def drag_start(self, elem: tuple) -> bool:
        if not self.draggable(elem):
            return False
        self.cancel()
        self.click(elem)
        return self.sel is not None

    def drop(self, elem: tuple | None) -> None:
        """Soltar depois de arrastar: age se for destino valido, senao cancela."""
        if self.sel is None:
            return
        if elem is not None and elem != self._sel_elem():
            self.click(elem)
        if self.sel is not None and self.sel[0] != "enter":      # "enter": falta so o alvo
            if elem is not None and elem != self._sel_elem():
                self.say("Destino inválido para essa jogada", "error", 1.5)
            self.cancel()

    def _sel_elem(self) -> tuple | None:
        if not self.sel:
            return None
        if self.sel[0] in ("hand", "enter"):
            return ("hand", self.sel[1])
        return ("slot", "player", self.sel[1])

    def _click_hand(self, i: int) -> None:
        if i >= len(self.shown.me.hand):
            return
        if self.sel == ("hand", i) and self.needs_confirm():
            self._do(PlayEffect(i, ("leader",)))             # segundo clique: usar
            return
        if self.sel is not None and self.sel[0] in ("hand", "enter") and self.sel[1] == i:
            self.cancel()
            return
        ok, why = self.hand_state(i)
        if not ok:
            card = self.shown.me.hand[i]
            self.cancel()
            if why and why[0] == "FALTAM":
                self.say(f"Energia insuficiente: {T.label(card)} custa {self.hand_cost(card)} e você tem "
                         f"{self.shown.me.energy}", "error")
            elif why and why[0] == "SEM SLOT":
                self.say("Seu campo está cheio: não há slot vazio", "error")
            else:
                self.say("Essa carta não pode ser jogada agora", "error")
            return
        self.sel = ("hand", i)
        card = self.shown.me.hand[i]
        # alvos de efeito vem do core (card_targets); Espirito so os pede depois do slot
        self.sel_targets = card_targets(self.duel, i) if card.kind == "effect" else []

    def _click_slot(self, side: str, n: int) -> None:
        if self.targeting():
            self._click_card_target(side, ("slot", n))
        elif side == "player":
            self._click_own_slot(n)
        else:
            self._click_enemy_target(("slot", n))

    def _click_own_slot(self, n: int) -> None:
        fc = self.shown.me.field[n]
        if self.sel and self.sel[0] == "hand":
            if fc is not None:
                if n in self.attackers:          # troca a selecao para o gato pronto
                    self.sel = ("slot", n)
                    self.sel_targets = attack_targets(self.duel, n)
                else:
                    self.say("Esse slot já está ocupado: escolha um vazio", "error")
                return
            self._place_card(self.sel[1], n)
            return
        if fc is None:
            self.cancel()
            return
        if self.sel == ("slot", n):
            self.cancel()
            return
        if n in self.attackers:
            self.sel = ("slot", n)
            self.sel_targets = attack_targets(self.duel, n)
            return
        self.cancel()
        kind, why = self.cat_status("player", fc)
        self.say(why or "Esse gato não pode atacar agora", "error")

    def _place_card(self, i: int, n: int) -> None:
        """Gato ou Espirito da mao `i` no slot vazio `n` (so jogadas de `legal_actions`)."""
        card = self.shown.me.hand[i]
        plain = PlayCat(i, n)
        if plain in self.legal:
            if card.kind == "special" and self.effect_plan(card)[0] is not None:
                self.say("Sem alvo válido: o efeito ao entrar foi perdido", "warn", 3.5)
            self._do(plain)
        elif any(isinstance(a, PlayCat) and a.hand_index == i and a.slot == n
                 for a in self.legal):                       # pede alvo do "ao entrar"
            self.sel = ("enter", i, n)
            self.sel_targets = card_targets(self.duel, i)
        else:
            self.say("Não dá para jogar essa carta nesse slot", "error")

    def _click_card_target(self, side: str, target: tuple) -> None:
        """Clique durante a escolha de alvo de um efeito ou do "ao entrar" de um Espirito."""
        card = self.sel_card()
        if card is None:
            return
        i = self.sel[1]
        choice, leader = self.effect_plan(card)
        is_enter = self.sel[0] == "enter"
        if target[0] == "slot" and choice == side and target in self.sel_targets:
            action = PlayCat(i, self.sel[2], target) if is_enter else PlayEffect(i, target)
        elif target[0] == "leader" and not is_enter and leader == side:
            action = PlayEffect(i, ("leader",))
        else:
            action = None
        if action is not None and action in self.legal:
            self._do(action)
        elif target[0] == "slot" and self._say_boxed(side, target[1]):
            return
        elif is_enter or choice is not None:
            self.say("Escolha um dos alvos destacados (ESC cancela)", "error")
        elif leader is not None:
            self.say("Esse efeito vai no Líder destacado (ESC cancela)", "error")
        else:
            self.say("Clique de novo na carta para usar o efeito", "info")

    def _click_enemy_target(self, target: tuple) -> None:
        if not self.sel or self.sel[0] != "slot":
            if self.sel and self.sel[0] == "hand":
                self.say("Escolha um slot vazio do seu campo para jogar a carta", "error")
            else:
                self.say("Primeiro clique num gato seu que esteja pronto (verde)", "info")
            return
        action = Attack(self.sel[1], target)
        if action in self.legal:
            self._do(action)
        elif target[0] == "slot" and self._say_boxed("enemy", target[1]):
            return
        elif self.taunt_in_way():
            audio.sfx("shield_protected")
            self.say("Provocar: derrote primeiro o gato com Provocar", "error")
        else:
            self.say("Esse alvo não é permitido", "error")

    def _say_boxed(self, side: str, n: int) -> bool:
        """Avisa (e devolve True) se o gato clicado esta na caixa."""
        fc = T.side_view(self.shown, side).field[n]
        if fc is None or not fc.boxed:
            return False
        self.say("Fã de caixa: na caixa, ninguém pode escolher esse gato", "error")
        return True

    def _click_leader(self, side: str) -> None:
        if self.targeting():
            self._click_card_target(side, ("leader",))
        elif side == "enemy":
            self._click_enemy_target(("leader",))
        else:
            self.say("Esse é o seu Líder: ele não ataca nem é alvo seu", "info")

    # ------------------------------------------------------------ aplicar acao
    def _do(self, action: Any) -> bool:
        try:
            events = apply_action(self.duel, action)
        except IllegalAction as e:
            self.say(f"Ação ilegal: {e}", "error")
            self.cancel()
            return False
        self._dirty = True
        self.rev += 1
        self.confirming = False
        self.sel = None
        self.sel_targets = []
        self._enqueue(events)
        return True

    # ------------------------------------------------------------ fila de beats
    def _dur(self, kind: str) -> float:
        """Duracao do beat (de ui_timing.json). Ataque: dura ate o impacto da investida, para o
        dano aparecer no momento em que a carta bate (a volta continua como efeito)."""
        beats = self.timing.beats
        d = beats.get(kind, beats["default"])
        if kind == "Attacked":
            return min(d, anim.impact_time(self.timing.lunge.duration))
        return d

    def _is_boss(self) -> bool:
        return bool(self.enemy and self.enemy.get("tipo") == "chefe")

    def _kind(self, ev: Any, dead: bool) -> str:
        mania_kind = ME.kind_of(ev)
        if mania_kind:
            return mania_kind
        if isinstance(ev, (DamageDealt, CatDied)):
            return "result"
        if isinstance(ev, LeaderDamaged):
            return "deadhit" if dead else "result"
        if isinstance(ev, (Healed, LeaderHealed)):
            return "heal"
        if isinstance(ev, (AtkBuffed, AtkBuffExpired)):
            return "buff"
        if isinstance(ev, (TurnStarted, Drew, DrawSkipped)):
            return "turn"
        if isinstance(ev, (EnergyChanged, CollarTriggered, KeywordGained, LeaderMaxChanged,
                             AtkReduced)):                  # junto do golpe que o causou
            return "join"
        return type(ev).__name__

    def _enqueue(self, events: list) -> None:
        dead = False
        groups: list[tuple[str, list]] = []
        for ev in events:
            if isinstance(ev, Deadlock):
                dead = True
            k = self._kind(ev, dead)
            if k == "join" and groups:
                groups[-1][1].append(ev)
            elif groups and k == groups[-1][0] and (k in ("result", "heal", "turn", "buff")
                                                    or k == "move" and isinstance(ev, CatMoved)):
                groups[-1][1].append(ev)
            else:
                groups.append((k, [ev]))
        self._mark_levels(events)
        rival = self.shown.turn_side == "enemy"
        big = False                                  # o ultimo ataque foi um golpe grande
        for k, evs in groups:
            dur = self._dur(k)
            level = self._levels.get(id(evs[0]))
            if k == "Attacked":
                big = bool(self.timing.turno_rival.golpes_que_param.get(level or ""))
            turn = k == "turn" and any(isinstance(e, TurnStarted) and e.side == "enemy" for e in evs)
            if turn or rival and k != "turn" and not (k == "result" and big):
                dur *= self.timing.turno_rival.beats.get(k, 1.0)
            if level and k == "Attacked":            # golpe mais pesado: bote mais longo
                dur += anim.impact_time(self._extra_lunge(level))
            self.beats.append(Beat(evs, dur))

    def _extra_lunge(self, level: str) -> float:
        golpe = self.timing.golpe
        return max(0.0, golpe[level].investida - golpe["leve"].investida)

    def _mark_levels(self, events: list) -> None:
        """Nivel do golpe de cada `Attacked`, lido do dano que vem depois dele."""
        for i, ev in enumerate(events):
            if not isinstance(ev, Attacked):
                continue
            foe = "enemy" if ev.side == "player" else "player"
            damage, final = 0, False
            for after in events[i + 1:]:
                if isinstance(after, Attacked):
                    break
                if ev.target[0] == "leader":
                    if isinstance(after, LeaderDamaged) and after.side == foe:
                        damage, final = after.amount, after.hp_left <= 0
                        break
                elif (isinstance(after, DamageDealt) and after.side == foe
                        and after.slot == ev.target[1]):
                    damage = after.amount
                    break
            self._levels[id(ev)] = stage.hit_level(damage, final)

    def _begin(self, beat: Beat) -> None:
        self.cur = beat
        self.beat_t = 0.0
        first_fx = len(self.fx)
        for ev in beat.events:
            line = (ME.mania_line(ev, self.shown, self.content, self._fallen)
                    or self._collar_line(ev) or T.describe(ev, self.shown))
            if line:
                self._log(*line, icon=_log_icon(ev))
            starting = any(isinstance(e, TurnStarted) for e in beat.events)
            self._fx_for(ev, starting=starting)
            self._sfx_for(ev, starting)
            self._apply_shown(ev)
            self._stage_after(ev)
        level = self._strike_impact(beat.events)
        self._one_number_at_a_time(first_fx)
        self._impact_feedback(beat.events, level)

    def _collar_line(self, ev: Any) -> tuple[str, str] | None:
        """Linha do registro dos eventos de coleira."""
        if isinstance(ev, CollarTriggered):
            who = "" if ev.side == "player" else " (inimigo)"
            return (f"{CI.name(self.content, ev.collar)}{who}", ev.side)
        if isinstance(ev, KeywordGained):
            fc = T.side_view(self.shown, ev.side).field[ev.slot]
            name = T.label(fc.card) if fc is not None else "gato"
            return (f"{name} ({T.owner_tag(ev.side)}) ganha {self.keyword_text(ev.keyword)[0]}", "good")
        if isinstance(ev, LeaderMaxChanged):
            who = "Seu Líder" if ev.side == "player" else "Líder inimigo"
            return (f"{who}: HP máximo {ev.amount:+d} ({ev.hp_max})", "good")
        return None

    def _stage_before(self, ev: Any) -> None:
        """Palco: o que depende do estado ANTES do evento (ataque, carta, turno)."""
        if isinstance(ev, TurnStarted):
            self.voices.new_turn()
            self.kills_in_turn = 0
            self.pace, self.pace_elapsed = 1.0, 0.0
        elif isinstance(ev, (CatPlayed, EffectPlayed)):
            if ev.side == "enemy" and self.rival and ev.card.cost >= self.rival.get("carta_forte_custo", 3):
                self._speak("carta_forte")
            if ev.side == "player" and isinstance(ev, CatPlayed):
                self._meow(ev.card)
        elif isinstance(ev, Attacked):
            fc = T.side_view(self.shown, ev.side).field[ev.attacker_slot]
            level = self._levels.get(id(ev), "leve")
            breed = stage.breed_of(fc.card) if fc is not None else None
            foe = "enemy" if ev.side == "player" else "player"
            self.strike = {"breed": breed, "level": level, "side": foe, "from": (ev.side, ev.attacker_slot),
                           "slot": None if ev.target[0] == "leader" else ev.target[1]}
            if ev.side == "player" and fc is not None:
                self._meow(fc.card)
            if level == "final":
                self._final_blow()
                if ev.side == "enemy":
                    self._speak("golpe_final")

    def _stage_after(self, ev: Any) -> None:
        """Palco: falas, expressao e sequencia depois de o evento ir para a copia exibida."""
        if isinstance(ev, LeaderDamaged):
            if ev.hp_left <= 0:
                if not self.music_cut:              # golpe final sem ataque (carta de efeito)
                    self._final_blow()
                    if ev.side == "player":
                        self._speak("golpe_final")
            elif ev.side == "enemy":
                self.hit_face_t = self.timing.palco.rosto_atingido
                sv = self.shown.opponent
                danger = stage.is_desperate(ev.hp_left, sv.leader_hp_max)
                if not (danger and self._speak("lider_em_perigo")) \
                        and stage.hit_level(ev.amount, False) == "forte":
                    self._speak("golpe_no_lider")
        elif isinstance(ev, CatDied):
            if ev.side == "enemy":
                self.hit_face_t = self.timing.palco.rosto_atingido
                self._speak("perde_gato")
            else:
                self._meow(ev.card)
            if ev.side != self.shown.turn_side:     # derrotas seguidas no turno de quem ataca
                self.kills_in_turn += 1
                label = stage.sequence_label(self.kills_in_turn)
                if label:
                    self.seq = (label, self.timing.texto_sequencia.duracao)

    def _meow(self, card: Any) -> None:
        cue = stage.breed_cfg(stage.breed_of(card)).get("miado")
        if cue:
            audio.sfx(cue)

    def _final_blow(self) -> None:
        """Camera lenta e musica cortada."""
        self.music_cut = True
        if not self.reduce_effects:
            self.slow_t = self.timing.golpe["final"].camera_lenta_duracao

    def _golpe_fx(self, key: str, side: str, slot: int | None, delay: float = 0.0, scale: int = 1,
                  flip: bool = False) -> None:
        n, step = assets.hit_info(key)
        if n:
            self.fx.append(Fx("golpe", side, slot, n * step, color=key, amount=scale, age=-delay, data=flip))

    def _strike_impact(self, events: list) -> str | None:
        """No beat em que o dano aparece: efeito da raca, poeira, empurrao e plateia.
        Devolve o nivel do golpe (None se o beat nao tem dano)."""
        hits = [e for e in events if isinstance(e, (DamageDealt, LeaderDamaged))]
        if not hits:
            return None
        strike, self.strike = self.strike, None
        if strike is None:                          # dano de carta: nivel pelo numero
            final = any(isinstance(e, LeaderDamaged) and e.hp_left <= 0 for e in hits)
            return stage.hit_level(max(e.amount for e in hits), final)
        level, side, slot = strike["level"], strike["side"], strike["slot"]
        cfg = stage.breed_cfg(strike["breed"])
        own = cfg.get("efeito") or ""
        key = own if assets.hit_info(own)[0] else "garra"
        # efeito pintado com direcao (stage.json `espelhar`): espelha no sentido oposto ao da arte
        mirror = cfg.get("espelhar") if key == own else None
        src_side, src_slot = strike["from"]
        dx = (2 if slot is None else slot) - src_slot
        flip = (mirror == "alvo_a_esquerda" and dx < 0) or (mirror == "alvo_a_direita" and dx > 0)
        self._golpe_fx(key, side, slot, flip=flip)
        hit = self.timing.impacto
        if level != "leve":
            self._golpe_fx("garra", side, slot, delay=hit.garra_atraso)
            self._golpe_fx("poeira", side, slot, delay=hit.poeira_atraso)
        if level == "final":                        # sem clarao quando os efeitos estao reduzidos
            self._golpe_fx("poeira" if self.reduce_effects else "explosao", side, slot, delay=hit.explosao_atraso,
                           scale=hit.explosao_escala)
        push = self.timing.golpe[level].empurrao
        if push and slot is not None:
            self.fx.append(Fx("push", side, slot, hit.empurrao_duracao, amount=push, data=strike["from"]))
        if level in ("forte", "final"):
            self.crowd_t = self.timing.palco.plateia
        return level

    def _one_number_at_a_time(self, first_fx: int) -> None:
        """Numeros do mesmo beat entram em fila; o do alvo primeiro."""
        nums = [f for f in self.fx[first_fx:] if f.kind == "float"]
        attacker = "player" if self.shown.turn_side == "player" else "enemy"
        nums.sort(key=lambda f: f.side == attacker and f.color == "bad")
        for i, f in enumerate(nums):
            gap = self.timing.palco.numero_intervalo
            f.age = -i * gap
            if i < len(nums) - 1:
                f.life = min(f.life, gap)
        # numero de dano novo num alvo encerra o anterior quando entra (nunca dois sobrepostos)
        older = self.fx[:first_fx]
        for f in nums:
            if f.color == "bad":
                for o in older:
                    if o.kind == "float" and o.color == "bad" and (o.side, o.slot) == (f.side, f.slot):
                        o.life = min(o.life, o.age - min(f.age, 0.0))
        self.fx = [f for f in self.fx if f.age < f.life]

    def _impact_feedback(self, events: list, level: str | None = None) -> None:
        """Pausa no impacto e tremor de tela do beat (so cosmetico; o estado ja foi aplicado)."""
        tm = self.timing
        leader = [e for e in events if isinstance(e, LeaderDamaged)]
        lethal = (any(isinstance(e, CatDied) for e in events)
                  or any(e.hp_left <= 0 for e in leader))
        quiet = level is not None and not tm.golpe[level].tremor_amplitude   # golpe leve: sem tremor
        if lethal:
            self.hitstop_t = tm.hitstop.lethal
            if not quiet:
                self._start_shake(tm.shake.lethal)
        elif leader:
            self.hitstop_t = tm.hitstop.leader
            if not quiet:
                self._start_shake(tm.shake.leader_hit)
        elif any(isinstance(e, DamageDealt) for e in events):
            self.hitstop_t = tm.hitstop.normal
        small = not tm.turno_rival.golpes_que_param.get(level or "") and not lethal
        if small and self.shown.turn_side == "enemy":   # golpe pequeno do rival nao para o jogo
            self.hitstop_t = 0.0
        if level:                                   # o nivel do golpe so aumenta a pausa e o tremor
            golpe = tm.golpe[level]
            if not (small and self.shown.turn_side == "enemy"):
                self.hitstop_t = max(self.hitstop_t, golpe.pausa)
            cur = self.shake
            if golpe.tremor_amplitude and (cur is None or self.shake_age >= cur[1]
                                           or golpe.tremor_amplitude > cur[0]):
                self.shake, self.shake_age = (golpe.tremor_amplitude, golpe.tremor_duracao), 0.0

    def _start_shake(self, spec: Any) -> None:
        cur = self.shake
        if cur is None or self.shake_age >= cur[1] or spec.amplitude >= cur[0]:
            self.shake, self.shake_age = (spec.amplitude, spec.duration), 0.0

    def shake_offset(self) -> tuple[int, int]:
        if self.shake is None:
            return 0, 0
        return anim.shake_offset(self.shake[0], self.shake[1], self.shake_age)

    def _target_side(self, ev: EffectPlayed) -> tuple[str, int | None] | None:
        """(lado, slot|None) alvo de um EffectPlayed, so para destacar (exibicao)."""
        choice, leader = self.effect_plan(ev.card)
        foe = "enemy" if ev.side == "player" else "player"
        rel = {"player": ev.side, "enemy": foe}
        if ev.target[0] == "slot":
            return (rel[choice], ev.target[1]) if choice else None
        return (rel[leader], None) if leader else None

    def _fx_for(self, ev: Any, starting: bool = False) -> None:
        fx = self.fx
        mania_fx = ME.fx_args(ev, self.content)
        if mania_fx:
            if mania_fx["kind"] == "mania":          # aparece depois do numero de dano
                mania_fx["age"] = -self.timing.mania.atraso
            fx.append(Fx(**mania_fx))
        self._stage_before(ev)
        if isinstance(ev, CollarTriggered):
            fx.append(Fx("collar", ev.side, ev.slot, 1.2, text=CI.name(self.content, ev.collar),
                         data=ev.collar))
        elif isinstance(ev, KeywordGained):
            fx.append(Fx("flash", ev.side, ev.slot, 0.4, color="buff"))
            fx.append(Fx("float", ev.side, ev.slot, 0.95,
                         text=self.keyword_text(ev.keyword)[0].upper(), color="buff"))
        if isinstance(ev, EffectPlayed):
            fx.append(Fx("cast", ev.side, None, 1.1, text=ev.card.name))
            tgt = self._target_side(ev)
            if tgt:
                fx.append(Fx("enter", tgt[0], tgt[1], 0.6))
        elif isinstance(ev, LeaderHealed):
            fx.append(Fx("flash", ev.side, None, 0.4, color="good"))
            fx.append(Fx("float", ev.side, None, 1.0, text=f"+{ev.amount}", color="good"))
        elif isinstance(ev, AtkBuffed):
            fx.append(Fx("flash", ev.side, ev.slot, 0.4, color="buff"))
            fx.append(Fx("float", ev.side, ev.slot, 0.95, text=f"+{ev.amount} ATK", color="buff"))
        elif isinstance(ev, AtkBuffExpired):
            fx.append(Fx("float", ev.side, ev.slot, 0.8, text=f"-{ev.amount} ATK", color="dim"))
        elif isinstance(ev, AtkReduced):           # abaixo do numero de dano, sem cobri-lo
            fx.append(Fx("float", ev.side, ev.slot, 1.2, text=f"-{ev.amount} ATK", color="buff",
                         data=ATK_LOSS_DY))
        elif isinstance(ev, EnergyChanged) and not starting:
            prev = T.side_view(self.shown, ev.side).energy
            gain = ev.energy - prev
            if gain > 0:
                self._tag_fx(ev.side, "energy", f"+{gain} ENERGIA", "energy")
            elif gain < 0 and ev.side == "player":
                self._gems_fx("off", prev, ev.energy)
        elif isinstance(ev, Drew):
            if ev.side == "player":
                fx.append(Fx("draw", "player", None, self.timing.hand.draw_slide, card=ev.card))
            if not starting:
                self._tag_fx(ev.side, "draw", "+1 CARTA", "good")
        if isinstance(ev, Attacked):
            foe = "enemy" if ev.side == "player" else "player"
            lg = self.timing.lunge
            level = self._levels.get(id(ev), "leve")
            fx.append(Fx("lunge", ev.side, ev.attacker_slot, lg.duration + self._extra_lunge(level),
                         to_side=foe, to_slot=None if ev.target[0] == "leader" else ev.target[1],
                         data=lg.reach, recoil=self.timing.golpe[level].recuo,
                         style=stage.breed_cfg((self.strike or {}).get("breed")).get("movimento", "")))
        elif isinstance(ev, DamageDealt):
            fx.append(Fx("flash", ev.side, ev.slot, 0.32, color="bad"))
            fx.append(Fx("float", ev.side, ev.slot, self.timing.damage_number.life,
                         text=f"-{ev.amount}", color="bad", amount=ev.amount))
        elif isinstance(ev, LeaderDamaged):
            fx.append(Fx("flash", ev.side, None, 0.36, color="bad"))
            fx.append(Fx("float", ev.side, None, self.timing.damage_number.life,
                         text=f"-{ev.amount}", color="bad", amount=ev.amount))
        elif isinstance(ev, Healed):
            fx.append(Fx("flash", ev.side, ev.slot, 0.4, color="good"))
            fx.append(Fx("float", ev.side, ev.slot, 0.95, text=f"+{ev.amount}", color="good"))
        elif isinstance(ev, CatPlayed):
            fx.append(Fx("enter", ev.side, ev.slot, 0.4))
            self._play_arc_fx(ev)
        elif isinstance(ev, CatDied):
            fx.append(Fx("die", ev.side, ev.slot, 0.5, card=ev.card))
            fx.append(Fx("poof", ev.side, ev.slot, self.timing.poof.life, card=ev.card))
        elif isinstance(ev, DrawSkipped) and ev.side == "player":
            self.say("Mão cheia: a compra foi pulada", "warn", 3.5)
        elif isinstance(ev, TurnStarted):
            mine = ev.side == "player"
            dur = self.timing.turn_banner.duration
            self.banner = (["SEU TURNO" if mine else f"TURNO DE {self.enemy_name().upper()}"], dur)
            self.banner_total = dur
            if mine:
                self._gems_fx("on", ev.energy, 0)
        elif isinstance(ev, Deadlock):
            self.banner_total = 2.6
            self.banner = (["IMPASSE!", f"Poder dos Líderes: você {ev.powers['player']}, "
                            f"inimigo {ev.powers['enemy']}",
                            "Começa: " + ("você" if ev.first == "player" else "o inimigo")], 2.6)

    def _sfx_for(self, ev: Any, starting: bool) -> None:
        """Som de cada evento (so audio; mesmos eventos que ja viram feedback visual)."""
        if isinstance(ev, TurnStarted):
            audio.sfx("turn_start_player" if ev.side == "player" else "turn_start_enemy")
        elif isinstance(ev, Drew):
            if ev.side == "player":
                audio.sfx("card_draw")
        elif isinstance(ev, CatPlayed):
            audio.sfx("card_play_spirit" if ev.card.kind == "special" else "card_play_cat")
        elif isinstance(ev, EffectPlayed):
            if ev.card.kind == "effect":
                audio.sfx("card_play_effect")
        elif isinstance(ev, Attacked):
            audio.sfx("attack_swing")
        elif isinstance(ev, DamageDealt):
            audio.sfx("attack_hit")
        elif isinstance(ev, LeaderDamaged):
            audio.sfx("leader_hit")
        elif isinstance(ev, CatDied):
            step = self.kills_in_turn + 1 if ev.side != self.shown.turn_side else 1
            if step > 1:
                audio.manager().play("cat_death", step)
            else:
                audio.sfx("cat_death")
        elif isinstance(ev, (Healed, LeaderHealed)):
            audio.sfx("heal")
        elif isinstance(ev, (AtkBuffed, KeywordGained)):
            audio.sfx("buff")
        elif isinstance(ev, EnergyChanged) and not starting:
            if ev.energy > T.side_view(self.shown, ev.side).energy:
                audio.sfx("energy_up")

    def _play_arc_fx(self, ev: CatPlayed) -> None:
        """Arco da carta jogada ate o slot. Do jogador: sai da posicao dela na mao (indice e
        tamanho da mao antes da remocao); do inimigo: sai do baralho dele."""
        origin = None
        if ev.side == "player":
            hand = self.shown.me.hand or []
            idx = next((k for k, h in enumerate(hand) if h is ev.card), None)
            if idx is None:
                idx = next((k for k, h in enumerate(hand) if h.ref == ev.card.ref), None)
            origin = None if idx is None else (idx, len(hand))
        self.fx.append(Fx("play", ev.side, ev.slot, self.timing.hand.play_arc, card=ev.card,
                          data=origin))

    def _gems_fx(self, mode: str, a: int, b: int) -> None:
        n = max(a, b)
        life = self.timing.energy.gem_stagger * (n + 1) + 0.05
        self.fx.append(Fx("gems", "player", None, life, color=mode, data=(a, b)))

    def _tag_fx(self, side: str, where: str, text: str, color: str) -> None:
        """Texto flutuante em posicao fixa; o render decide o retangulo por `card`=where."""
        self.fx.append(Fx("tag", side, None, 1.0, text=text, color=color, card=where))

    def _apply_shown(self, ev: Any) -> None:
        sh = self.shown
        if not isinstance(ev, (ManiaTriggered, CatMoved, AtkBuffed, PositionChanged)):
            self._zooming = False
        if ME.apply(self, ev):
            return
        if isinstance(ev, TurnStarted):
            sh.turn_side = ev.side
            sv = T.side_view(sh, ev.side)
            sv.turns_taken = ev.turn
            sv.energy = ev.energy
            self.turn_energy[ev.side] = ev.energy
        elif isinstance(ev, EnergyChanged):
            T.side_view(sh, ev.side).energy = ev.energy
        elif isinstance(ev, Drew):
            sv = T.side_view(sh, ev.side)
            sv.deck_count -= 1
            sv.hand_count += 1
            if sv.hand is not None:
                sv.hand.append(ev.card)
        elif isinstance(ev, CatPlayed):
            sv = T.side_view(sh, ev.side)
            c = ev.card
            sv.field[ev.slot] = FieldCat(c, c.atk, c.hp, c.hp, c.keywords, ready=False,
                                         boxed=c.mania == FA_DE_CAIXA)
            sv.hand_count -= 1
            if sv.hand is not None:
                for k, h in enumerate(sv.hand):
                    if h.ref == c.ref:
                        del sv.hand[k]
                        break
        elif isinstance(ev, Attacked):
            fc = T.side_view(sh, ev.side).field[ev.attacker_slot]
            if fc is not None:
                fc.ready, fc.attacked = False, True
                if fc.napped:
                    fc.nap_bonus_used = True
        elif isinstance(ev, (DamageDealt, Healed)):
            fc = T.side_view(sh, ev.side).field[ev.slot]
            if fc is not None:
                fc.hp = ev.hp_left
        elif isinstance(ev, EffectPlayed):
            if ev.card.kind == "effect":
                sv = T.side_view(sh, ev.side)
                sv.hand_count -= 1
                if sv.hand is not None:
                    for k, h in enumerate(sv.hand):
                        if h.ref == ev.card.ref:
                            del sv.hand[k]
                            break
        elif isinstance(ev, LeaderHealed):
            T.side_view(sh, ev.side).leader_hp = ev.hp_left
        elif isinstance(ev, LeaderMaxChanged):
            sv = T.side_view(sh, ev.side)
            sv.leader_hp, sv.leader_hp_max = ev.hp_left, ev.hp_max
        elif isinstance(ev, KeywordGained):
            fc = T.side_view(sh, ev.side).field[ev.slot]
            if fc is not None and ev.keyword not in fc.keywords:
                fc.keywords = (*fc.keywords, ev.keyword)
                if ev.keyword == "investida":
                    fc.ready = True
        elif isinstance(ev, AtkBuffed):
            fc = T.side_view(sh, ev.side).field[ev.slot]
            if fc is not None:
                fc.atk = ev.atk
                if ev.temporary and self._zooming:       # dura ate o fim do proximo turno
                    fc.zoom_atk += ev.amount
                elif ev.temporary:
                    fc.atk_bonus_turn += ev.amount
        elif isinstance(ev, AtkBuffExpired):
            fc = T.side_view(sh, ev.side).field[ev.slot]
            if fc is not None:
                fc.atk = ev.atk
                if not fc.atk_bonus_turn and fc.zoom_atk:
                    fc.zoom_atk = max(0, fc.zoom_atk - ev.amount)
                else:
                    fc.atk_bonus_turn = max(0, fc.atk_bonus_turn - ev.amount)
        elif isinstance(ev, AtkReduced):
            fc = T.side_view(sh, ev.side).field[ev.slot]
            if fc is not None:
                fc.atk = ev.atk
        elif isinstance(ev, CatDied):
            self._fallen[(ev.side, ev.slot)] = T.label(ev.card)
            T.side_view(sh, ev.side).field[ev.slot] = None
            self.stats["lost" if ev.side == "player" else "killed"] += 1
        elif isinstance(ev, LeaderDamaged):
            T.side_view(sh, ev.side).leader_hp = ev.hp_left
        elif isinstance(ev, Deadlock):
            self.in_deadlock = True
            self.stats["deadlock"] = True
        elif isinstance(ev, DuelEnded):
            sh.winner = ev.winner

    # ------------------------------------------------------------ tempo
    def dismiss_dice(self) -> None:
        self.intro_t = None
        if self.phase == "dice":
            self.phase = "play"
            self.ai_t = 0.0
            self._speak("entrada")

    def skip(self) -> None:
        """ESPACO: pula o passo atual (dado, animacao ou espera da IA)."""
        if self.intro:
            self.intro_t = None
        elif self.phase == "dice":
            self.dismiss_dice()
        elif self.cur is not None:
            self.hitstop_t = 0.0
            self.beat_t = self.cur.duration
        elif self.phase == "over":
            self.over_t = max(self.over_t, 0.8)
        else:
            self.ai_t = self.ai_delay

    def _update_stage(self, raw: float) -> None:
        """Relogios do palco em tempo real (nao aceleram com o turno nem com a camera lenta)."""
        started = self.voices.update(raw)
        if started is not None:
            audio.voice(started.audio)
        self.hit_face_t = max(0.0, self.hit_face_t - raw)
        self.crowd_t = max(0.0, self.crowd_t - raw)
        if self.seq:
            self.seq = (self.seq[0], self.seq[1] - raw) if self.seq[1] > raw else None

    def _time_factor(self, raw: float) -> float:
        """Camera lenta do golpe final e aceleracao do turno do rival."""
        factor = 1.0
        if self.slow_t > 0:
            self.slow_t = max(0.0, self.slow_t - raw)
            factor = self.timing.golpe["final"].camera_lenta_fator
        if self.phase == "play" and self.shown.turn_side == "enemy":
            factor *= self.pace
        return factor

    def _update_pace(self) -> None:
        """Estima quanto falta do turno do rival e acelera para caber em `turno_rival.alvo`."""
        d = self.duel
        left = sum(b.duration for b in self.beats)
        if d.winner is None and d.turn_side == "enemy":
            ready = sum(1 for n in range(len(d.sides["enemy"].field)) if attack_targets(d, n))
            left += ready * (self.ai_delay * self.timing.turno_rival.espera_fracao + self._dur("Attacked") + self._dur("result"))
        total = self.pace_elapsed + left
        rival = self.timing.turno_rival
        self.pace = max(1.0, min(rival.aceleracao_max, total / rival.alvo))

    def update(self, dt: float) -> None:
        raw = dt
        self._update_stage(raw)
        dt *= self.speed * self.enemy_time_scale()
        factor = self._time_factor(raw)
        dt *= factor
        if self.phase == "play" and self.shown.turn_side == "enemy":
            self.pace_elapsed += raw * factor
        if self.toast:
            self.toast.ttl -= dt
            if self.toast.ttl <= 0:
                self.toast = None
        if self.banner:
            self.banner = (self.banner[0], self.banner[1] - dt) if self.banner[1] > dt else None
        self.shake_age += dt
        if self.intro:
            self.intro_t += dt
            if self.intro_t >= self.intro_time():
                self.intro_t = None
            return
        frozen = self.hitstop_t > 0
        dt = self._after_hitstop(dt)
        for f in self.fx:
            f.age += dt
        self.fx = [f for f in self.fx if f.age < f.life]
        if frozen and dt <= 0:
            return
        if self.phase == "dice":
            self.dice_t += dt
            if self.dice_t >= self.timing.duelo.dado:
                self.dismiss_dice()
            return
        if self.phase == "over":
            self.over_t += dt
            return
        if self.cur is not None:
            self.beat_t += dt
            if self.beat_t < self.cur.duration:
                return
            self.cur = None
        if self.beats:
            self._begin(self.beats.popleft())
            return
        self._idle(dt)

    def enemy_time_scale(self) -> float:
        """Fator do tempo no turno inimigo: 1/multiplicador de `enemy_speed.options[escolha]`
        (0.5 = durações pela metade = 2x mais rapido). Escala beats, investida, hitstop, faixas e
        a espera da IA; fora do turno inimigo (e no dado/fim) vale 1."""
        if self.phase != "play" or self.shown.turn_side != "enemy":
            return 1.0
        mult = self.timing.enemy_speed.options.get(self.enemy_speed)
        if not isinstance(mult, (int, float)) or mult <= 0:
            return 1.0
        return 1.0 / mult

    def _after_hitstop(self, dt: float) -> float:
        """Consome a pausa no impacto (congela beat e efeitos); devolve o tempo que sobrou."""
        if self.hitstop_t <= 0:
            return dt
        used = min(dt, self.hitstop_t)
        self.hitstop_t -= used
        return dt - used

    def _idle(self, dt: float) -> None:
        d = self.duel
        if self._dirty:
            self._dirty = False
            self.refresh()
        if d.winner is not None:
            self.phase = "over"
            self.over_t = 0.0
            self.final_line = self._pick_line()
            moment = "vitoria" if d.winner == "enemy" else "derrota"
            self._speak(moment)
            said = next((b for b in (self.voices.queued, self.balloon)
                         if b is not None and b.moment == moment), None)
            self.spoken_line = said.text if said else None
            audio.sfx("duel_victory" if d.winner == "player" else "duel_defeat")
            return
        if d.turn_side == "enemy":
            self.ai_t += dt
            if self.ai_t >= self.ai_delay * self.timing.turno_rival.espera_fracao:
                self.ai_t = 0.0
                self._do(choose_action(d, "enemy", self.ai_rng))
                self._update_pace()

    @property
    def final_text(self) -> str | None:
        """Frase do painel final: a mesma que o rival fala; sem fala gravada, a do inimigo."""
        return self.spoken_line or self.final_line

    def _pick_line(self) -> str | None:
        """Fala do inimigo-pessoa: vitoria se ele ganhou, derrota se perdeu (rng injetado)."""
        if not self.enemy:
            return None
        falas = self.enemy.get("falas", {})
        lines = falas.get("vitoria" if self.duel.winner == "enemy" else "derrota")
        return self.line_rng.choice(lines) if lines else None

    # ------------------------------------------------------------ resumo / testes
    def summary(self) -> list[str]:
        """Resumo completo (com a seed, para reproduzir um duelo). A tela usa `summary_lines`."""
        return self.summary_lines() + [f"Seed: {self.seed}"]

    def summary_lines(self) -> list[str]:
        sh = self.shown
        lines = [
            f"Turnos: você {sh.me.turns_taken}, inimigo {sh.opponent.turns_taken}",
            f"Seu Líder: {sh.me.leader_hp}/{sh.me.leader_hp_max} HP",
            f"Líder inimigo: {sh.opponent.leader_hp}/{sh.opponent.leader_hp_max} HP",
            f"Seus gatos perdidos: {self.stats['lost']}",
            f"Gatos inimigos derrotados: {self.stats['killed']}",
        ]
        if self.stats["deadlock"]:
            lines.append("O duelo foi decidido no Impasse")
        return lines

    def settle(self, max_steps: int = 5000) -> None:
        """Roda animacoes e a IA ate o jogador poder agir (ou o duelo acabar). Sem render."""
        for _ in range(max_steps):
            if self.phase == "dice":
                self.dismiss_dice()
            if self.can_act() or self.phase == "over":
                return
            self.update(5.0)
