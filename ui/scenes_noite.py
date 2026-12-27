"""Cenas da Primeira Noite para demo (`python -m ui.demo noite_<cena>`) e capturas. So em memoria
(nada e gravado): monta o save novo e anda pela noite usando o proprio controlador."""
from __future__ import annotations

from random import Random

from core import new_game
from core.ai import choose_action
from core.types import EndTurn
from ui.controller import load_game_content
from ui.hub_controller import HubController
from ui.render import UIState

SCENES = ("noite_beco", "noite_nome", "noite_duelo1", "noite_truque", "noite_duelo2", "noite_final",
          "noite_revanche", "noite_festa")


def play_turn(night, rng: Random) -> None:
    """Uma jogada: a da licao; sem licao, a da IA do core."""
    c = night.duel
    if c.can_act():
        acts = c.allowed()
        c._do(acts[0] if acts else choose_action(c.duel, "player", rng))
    else:
        c.update(5.0)


def advance(night, name: str, rng: Random) -> None:
    """Anda a noite ate a cena `name`."""
    if name == "noite_beco":
        for _ in range(240):
            night.update(1 / 60)
        return
    night.click(None)                                      # pula o pulo do gato
    night.click(("night_cat",))
    if name == "noite_nome":
        return
    night.confirm_name()
    for _ in range(4000):
        if night.scene == "trick":
            if name == "noite_truque":
                return
            night.click(("night_trick", 0))
        elif night.scene == "duel":
            c, index = night.duel, night.duel.nd.index
            want = {0: "noite_duelo1", 1: "noite_duelo2", 2: "noite_final"}[index]
            if name == want and c.can_act() and c.duel.sides["player"].turns_taken >= (1, 2, 3)[index]:
                if index != 1 or c.shown_lesson():
                    break
            if name == "noite_revanche" and index == 2:
                if night.final_button_visible() and c.duel.winner == "enemy":
                    return
                if c.can_act():
                    c._do(EndTurn())                        # perde de proposito
                    continue
            if night.final_button_visible():
                night.next_after_duel()
                continue
            if c.over:
                night.update(1.0)
            else:
                play_turn(night, rng)
        else:
            return                                          # festa
    for _ in range(180):                                    # deixa avisos e animacoes assentarem
        night.update(1 / 60)


def make(seed: int, name: str) -> tuple[HubController, UIState]:
    content = load_game_content()
    hub = HubController(content, None, seed, ai_delay=0.1)
    hub.adopt_save(new_game(content, Random(seed)))
    hub.enter_night()
    advance(hub.night, name, Random(seed + 9))
    return hub, UIState(t=1.3)
