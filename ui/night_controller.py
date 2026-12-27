"""Controlador da Primeira Noite (cenas 1 a 6). Puro de desenho.

Toda regra vem de `core/first_night.py`: a interface so decide o que mostrar (licoes, partes
escondidas, animacao) e grava o save depois de cada passo.

Cenas (`scene`): "alley" -> "name" -> "duel" -> "trick" -> "duel" -> "duel" -> "party" -> fim
(`done`). Elementos clicaveis: ("night_cat",) ("night_reroll",) ("night_name_ok",)
("night_trick", i) ("night_cup",) ("night_lawn",) ("night_next",) mais os do duelo.
"""
from __future__ import annotations

from random import Random
from typing import Any, Callable

from core import (Content, NightResult, SaveData, lesson_actions, night_begin, night_create_duel,
                  night_end, night_finish_duel, night_pick_trick, night_player_cat, night_set_name,
                  night_skip, night_suggested_name, night_texts, night_tricks)
from core.save import name_max_length
from core.types import Attack, EndTurn, PlayCat, PlayEffect
from ui import audio, layout as L, layout_night as LN, stage
from ui.controller import Controller

JUMP_AT = 1.8                 # s: o gato pula depois da provocacao
FRAME_S = 0.07                # pulo.json: 70 ms por quadro
JUMP_FRAMES = 13
AIR = (4, 9)                  # quadros em que o gato se desloca (pulo.json `no_ar`)
PARTY_END = 1.6               # s entre soltar a taca e sair da festa


class NightDuelController(Controller):
    """Duelo da noite: licoes, partes da tela ainda nao ensinadas e turno do rival do roteiro."""

    night = True

    def __init__(self, content: Content, night_duel: Any, seed: int, *, trick: str | None,
                 ai_delay: float, rematch: bool) -> None:
        self.nd = night_duel
        self.trick = trick
        self.lesson_i = 0
        self.rematch = rematch
        super().__init__(content, seed, duel=night_duel.duel, enemy_id=night_duel.rival,
                         ai_delay=ai_delay)
        self.dismiss_dice()              # nos duelos da noite o jogador comeca, sem dado
        self.refresh()

    # ------------------------------------------------------------ licoes
    @property
    def lesson(self) -> dict | None:
        return self.nd.lessons[self.lesson_i] if self.lesson_i < len(self.nd.lessons) else None

    def _mine(self) -> bool:
        return self.duel.winner is None and self.duel.turn_side == "player"

    def allowed(self) -> list:
        """Acoes que cumprem a licao atual (so na sua vez e com a tela parada)."""
        if self.lesson is None or not self.can_act():
            return []
        return lesson_actions(self.nd, self.lesson, self.trick)

    @property
    def gated(self) -> bool:
        """Duelo 1: enquanto a licao espera uma acao, so ela funciona."""
        return self.nd.index == 0 and bool(self.allowed())

    def shown_lesson(self) -> dict | None:
        """Licao a mostrar agora (balao e mao)."""
        return self.lesson if self.allowed() else None

    def _stale(self) -> bool:
        """Duelo solto: a licao nao tem mais como acontecer (carta ja usada, casa ocupada)."""
        need = (self.lesson or {}).get("exige")
        if not need or self.allowed():
            return False
        me = self.duel.sides["player"]
        if need["acao"] == "jogar":
            card = self.trick if need.get("carta") == "truque" else need.get("carta")
            if card is not None and not any(c.ref == card for c in [*me.hand, *me.deck]):
                return True
            slot = need.get("slot")
            return slot is not None and me.field[slot] is not None
        if need["acao"] == "atacar" and need.get("slot") is not None:
            return me.field[need["slot"]] is None
        return False

    def refresh(self) -> None:
        super().refresh()
        if self.nd.index and self.phase == "play":
            while self.lesson is not None and self.can_act() and self._stale():
                self.lesson_i += 1

    def _advance(self, action: Any) -> None:
        lesson = self.lesson
        if lesson is None or not self._mine():
            return
        if action in lesson_actions(self.nd, lesson, self.trick):
            last = self.lesson_i + 1 >= len(self.nd.lessons)
            if not (last and self.nd.index == 0):   # no 1o duelo a ultima volta ate vencer
                self.lesson_i += 1
        elif isinstance(action, EndTurn) and (lesson.get("exige") or {}).get("acao") == "atacar":
            self.lesson_i += 1                      # passou o turno sem atacar: segue o roteiro

    def _do(self, action: Any) -> bool:
        if self._mine() and self.gated and action not in self.allowed():
            return False
        before = self.lesson_i
        self._advance(action)
        if super()._do(action):
            return True
        self.lesson_i = before
        return False

    def _idle(self, dt: float) -> None:
        d = self.duel
        if not self._dirty and d.winner is None and d.turn_side == "enemy":
            self.ai_t += dt
            if self.ai_t >= self.ai_delay * self.timing.turno_rival.espera_fracao:
                self.ai_t = 0.0
                self._do(self.nd.rival_action(self.ai_rng))
                self._update_pace()
            return
        if self._dirty and d.winner is None and d.turn_side == "enemy":
            self._dirty = False
            self.refresh()
            return
        super()._idle(dt)

    # ------------------------------------------------------------ o que ja foi ensinado
    def _reached(self, lesson_id: str) -> bool:
        ids = [x["id"] for x in self.nd.lessons]
        return lesson_id not in ids or self.lesson_i >= ids.index(lesson_id)

    def shows(self, part: str) -> bool:
        index = self.nd.index
        if index >= 2:
            return True
        if part in ("log", "piles", "rival_energy"):
            return False
        if part == "names":
            return index == 1 and self.shown_lesson() is None
        if part == "tooltip" and index == 1:
            return self.shown_lesson() is None     # a ficha nao cobre a licao
        if index == 1:
            return part != "hint"                  # a instrucao e o balao da licao
        if part == "pass":
            return self._reached("passar")
        if part in ("stats", "leader_hp"):
            return self._reached("atacar")
        return part not in ("turn", "hint", "tooltip")

    # ------------------------------------------------------------ entrada so do que foi pedido
    @staticmethod
    def action_elems(action: Any) -> tuple[tuple, tuple | None]:
        """(origem, destino) na tela de uma acao; sem destino = um clique."""
        if isinstance(action, EndTurn):
            return ("pass",), None
        if isinstance(action, Attack):
            tgt = (("leader", "enemy") if action.target[0] == "leader"
                   else ("slot", "enemy", action.target[1]))
            return ("slot", "player", action.attacker_slot), tgt
        src = ("hand", action.hand_index)
        if isinstance(action, PlayCat):
            return src, ("slot", "player", action.slot)
        return src, None                        # efeito: o alvo depende da carta

    def hint_move(self) -> tuple[tuple, tuple | None] | None:
        """(origem, destino) que a mao mostra agora, ou None."""
        acts = self.allowed()
        if not acts:
            return None
        action = acts[0]
        src, dst = self.action_elems(action)
        if isinstance(action, PlayEffect):
            card = self.shown.me.hand[action.hand_index]
            choice, leader = self.effect_plan(card)
            if action.target[0] == "slot" and choice:
                dst = ("slot", choice, action.target[1])
            elif leader:
                dst = ("leader", leader)
        return src, dst

    def _allowed_elems(self) -> tuple[set, set]:
        sources, targets = set(), set()
        for action in self.allowed():
            src, dst = self.action_elems(action)
            sources.add(src)
            if isinstance(action, PlayEffect):
                choice, leader = self.effect_plan(self.shown.me.hand[action.hand_index])
                if action.target[0] == "slot" and choice:
                    dst = ("slot", choice, action.target[1])
                elif leader:
                    dst = ("leader", leader)
                else:
                    dst = src                        # sem alvo: segundo clique na carta
            if dst is not None:
                targets.add(dst)
        return sources, targets

    def click(self, elem: tuple | None) -> None:
        if elem is not None and elem[0] == "log" and not self.shows("log"):
            return
        if self.phase == "play" and self.gated and not self.log_open and elem is not None:
            sources, targets = self._allowed_elems()
            if elem not in sources and not (self.sel is not None and elem in targets):
                return
        super().click(elem)

    def draggable(self, elem: tuple | None) -> bool:
        if self.gated and elem not in self._allowed_elems()[0]:
            return False
        return super().draggable(elem)

    def toggle_log(self) -> None:
        if self.shows("log"):
            super().toggle_log()

    def request_end_turn(self) -> None:
        """Sem a confirmacao "ha jogadas" quando passar e a licao; no duelo 1, so nela."""
        if self.log_open or not self.can_act():
            return
        wanted = any(isinstance(a, EndTurn) for a in self.allowed())
        passing = ((self.lesson or {}).get("exige") or {}).get("acao") == "passar"
        if wanted and passing:
            self.end_turn()
        elif not self.gated:
            super().request_end_turn()

    # ------------------------------------------------------------ voz
    def _speak(self, moment: str) -> bool:
        if moment == "entrada" and self.rematch:
            line = stage.night_line(self.enemy_id, "noite_revanche")
            if line is not None:
                self.voices.balloon = line
                audio.voice(line.audio)
                return True
        return super()._speak(moment)


class NightController:
    def __init__(self, content: Content, save: SaveData, persist: Callable[[], Any], seed: int, *,
                 ai_delay: float = 0.5) -> None:
        self.content = content
        self.save = save
        self.persist = persist
        self.seed = seed
        self.ai_delay = ai_delay
        self.rng = Random(seed * 31 + 5)
        self.texts = night_texts(content)
        self.result: NightResult | None = None     # premios (final vencida ou "Pular")
        self.done = False
        self.skipped = False
        self.duel: NightDuelController | None = None
        self.duels_started = 0
        self.finished_duel: NightResult | None = None
        self.balloon: stage.Balloon | None = None
        self.t = 0.0
        self.scene = ""
        self.name_text = ""
        self.name_typed = False
        self.cup = LN.CUP_HOME
        self.cup_dragging = False
        self.cup_picked = False                     # clique na taca e depois no gramado
        self.dropped_t: float | None = None
        night_begin(content, save)
        persist()
        self._enter_step()

    # ------------------------------------------------------------ passos
    @property
    def state(self):
        return self.save.first_night

    @property
    def cat_name(self) -> str:
        return (self.state.name if self.state else None) or ""

    def cat(self):
        return night_player_cat(self.content, self.cat_name or None)

    def tricks(self):
        return night_tricks(self.content)

    def _scene(self, name: str) -> None:
        self.scene, self.t = name, 0.0

    def _enter_step(self) -> None:
        step = self.state.step
        self.duel = None
        self.balloon = None
        self.finished_duel = None
        if step == "nome":
            self._scene("alley")
            self.landed = False
            self.thanked = False
            self._say("noite_provoca")
        elif step == "duelo":
            self._new_duel()
        elif step == "truque":
            self._scene("trick")
            self._say("noite_truque")
        else:
            self._scene("party")

    def _say(self, moment: str) -> None:
        self.balloon = stage.night_line(self._tonho(), moment)
        if self.balloon is not None:
            audio.voice(self.balloon.audio)

    def _tonho(self) -> str:
        return "tonho-sem-sorte"

    def _new_duel(self) -> None:
        self.duels_started += 1
        rng = Random(self.seed * 7919 + self.duels_started)
        nd = night_create_duel(self.content, self.save, rng)
        rematch = self.state.defeats.get(nd.id, 0) > 0
        self.duel = NightDuelController(self.content, nd, self.seed + self.duels_started,
                                        trick=self.state.trick, ai_delay=self.ai_delay,
                                        rematch=rematch)
        self._scene("duel")

    def revenge_bonus(self) -> int:
        """Vida extra somada a cada derrota no duelo atual (0 = sem aviso)."""
        return self.content.night["duelos"][self.duel.nd.index].get("revanche_bonus", 0)

    def next_after_duel(self) -> None:
        """Botao do painel: proximo passo, ou a revanche."""
        if self.finished_duel is None:
            return
        self._enter_step()

    def _close_duel(self) -> None:
        c = self.duel
        result = night_finish_duel(self.content, self.save, c.nd, self.rng)
        self.finished_duel = result
        if result.settlement is not None:
            self.result = result
        self.persist()

    def skip(self) -> None:
        """"Pular" na pausa: mesmos premios de vencer a noite."""
        if self.done:
            return
        self.skipped = self.state is not None and self.state.step != "festa"   # na festa ja venceu
        if self.state is not None:
            got = night_skip(self.content, self.save, self.rng)
            if got.settlement is not None:
                self.result = got
            self.persist()
        self.duel = None
        self.done = True

    # ------------------------------------------------------------ entrada
    @property
    def editing_text(self) -> bool:
        return self.scene == "name"

    def final_button_visible(self) -> bool:
        return self.duel is not None and self.duel.final_visible and self.finished_duel is not None

    def hit(self, pos: tuple[int, int]) -> tuple | None:
        s = self.scene
        if s == "duel":
            c = self.duel
            if c.final_visible:
                return ("night_next",) if LN.end_button().collidepoint(pos) else None
            return L.hit_test(pos, len(c.shown.me.hand), confirm=c.confirming)
        if s == "alley":
            return ("night_cat",) if LN.cat_rect().collidepoint(pos) else None
        if s == "name":
            for name, r in LN.name_buttons().items():
                if r.collidepoint(pos):
                    return (name,)
            return None
        if s == "trick":
            for i in range(len(self.tricks())):
                if LN.trick_card(i).collidepoint(pos):
                    return ("night_trick", i)
            return None
        if s == "party":
            if LN.cup_rect(self.cup).collidepoint(pos):
                return ("night_cup",)
            return ("night_lawn",) if LN.LAWN.collidepoint(pos) else None
        return None

    def click(self, elem: tuple | None, pos: tuple[int, int] | None = None) -> None:
        s = self.scene
        if s == "duel":
            if elem == ("night_next",):
                audio.sfx("ui_click")
                self.next_after_duel()
            elif not self.duel.final_visible:
                self.duel.click(elem)
        elif s == "alley":
            if not self.landed:
                self._land()
            elif elem == ("night_cat",):
                audio.sfx("ui_click")
                audio.sfx(stage.breed_cfg(self.cat().breed).get("miado") or "ui_click")
                self.name_text = night_suggested_name(self.content, self.rng)
                self.name_typed = False
                self._scene("name")
        elif s == "name":
            if elem == ("night_reroll",):
                audio.sfx("ui_click")
                self.reroll()
            elif elem == ("night_name_ok",):
                self.confirm_name()
        elif s == "trick":
            if elem and elem[0] == "night_trick":
                audio.sfx("ui_click")
                night_pick_trick(self.content, self.save, self.tricks()[elem[1]].ref)
                self.persist()
                self._enter_step()
        elif s == "party" and self.dropped_t is None:
            if elem == ("night_cup",):
                self.cup_picked = True
                audio.sfx("ui_click")
            elif elem == ("night_lawn",) and self.cup_picked and pos is not None:
                self._drop_cup(pos)

    # arrasto (duelo e taca)
    def drag_start(self, elem: tuple | None) -> bool:
        if self.scene == "duel":
            return not self.duel.final_visible and self.duel.drag_start(elem)
        if self.scene == "party" and elem == ("night_cup",) and self.dropped_t is None:
            self.cup_dragging = True
            return True
        return False

    def drop(self, elem: tuple | None, pos: tuple[int, int]) -> None:
        if self.scene == "duel":
            self.duel.drop(elem)
        elif self.cup_dragging:
            self.cup_dragging = False
            if LN.LAWN.collidepoint(pos):
                self._drop_cup(pos)

    def _drop_cup(self, pos: tuple[int, int]) -> None:
        self.cup, self.dropped_t = pos, 0.0
        self.cup_picked = False
        audio.sfx("level_up")

    def cancel(self) -> None:
        self.cup_dragging = self.cup_picked = False
        if self.scene == "duel":
            self.duel.cancel()

    def reroll(self) -> None:
        names = [n for n in self.content.night["gato_do_jogador"]["nomes_sugeridos"]
                 if n != self.name_text]
        self.name_text = self.rng.choice(names) if names else self.name_text
        self.name_typed = False

    def type_text(self, text: str) -> None:
        if self.scene != "name":
            return
        base = self.name_text if self.name_typed else ""
        self.name_text = (base + text)[:name_max_length(self.content)]
        self.name_typed = True

    def backspace(self) -> None:
        if self.scene == "name":
            self.name_text, self.name_typed = self.name_text[:-1], True

    def confirm_name(self) -> None:
        if self.scene != "name" or not self.name_text.strip():
            return
        night_set_name(self.content, self.save, self.name_text)
        self.persist()
        audio.sfx("adopt")
        self._enter_step()

    def key_enter(self) -> None:
        if self.scene == "name":
            self.confirm_name()
        elif self.final_button_visible():
            self.next_after_duel()

    def escape(self) -> bool:
        """True = o ESC cancelou algo; False = abre a pausa."""
        if self.scene == "duel":
            return self.duel.escape()
        self.cup_dragging = False               # a pausa engole o soltar do mouse
        return False

    # ------------------------------------------------------------ tempo
    def _land(self) -> None:
        self.landed = True
        self.t = max(self.t, JUMP_AT + JUMP_FRAMES * FRAME_S)
        if not self.thanked:
            self.thanked = True
            self._say("noite_gato")

    def jump_state(self) -> tuple[int | None, tuple[int, int]]:
        """(quadro do pulo ou None antes de pular, canto do sprite)."""
        if self.landed:
            return JUMP_FRAMES - 1, LN.CAT_POS
        if self.t < JUMP_AT:
            return None, LN.CAT_FROM
        frame = min(JUMP_FRAMES - 1, int((self.t - JUMP_AT) / FRAME_S))
        a, b = AIR
        k = min(1.0, max(0.0, ((self.t - JUMP_AT) / FRAME_S - a) / (b - a + 1)))
        x = LN.CAT_FROM[0] + (LN.CAT_POS[0] - LN.CAT_FROM[0]) * k
        y = LN.CAT_POS[1] - 90 * 4 * k * (1 - k)
        return frame, (round(x), round(y))

    def update(self, dt: float) -> None:
        self.t += dt
        if self.scene == "alley" and not self.landed and self.t >= JUMP_AT + JUMP_FRAMES * FRAME_S:
            self._land()
        if self.scene == "duel":
            c = self.duel
            c.update(dt)
            if c.over and self.finished_duel is None:
                self._close_duel()
        if self.dropped_t is not None:
            self.dropped_t += dt
            if self.dropped_t >= PARTY_END and not self.done:
                night_end(self.save)
                self.persist()
                self.done = True
