"""Cenas das manias no duelo (`python -m ui.demo manias` e --screenshot --cena manias*).

O campo e montado a mao sobre um duelo real (cartas e regras sao do `core`), para todas as
manias aparecerem sem depender do sorteio. A partir dai o duelo joga normalmente.
"""
from __future__ import annotations

from random import Random

from core import roll_cat
from core.duel import card_from_cat
from core.types import FieldCat
from ui import layout as L
from ui.controller import Controller, load_game_content
from ui.render import UIState

SCENES = ("manias", "manias_tooltip", "manias_previa", "manias_aviso", "manias_zoomies",
          "manias_sete")


def make(seed: int, name: str = "manias") -> Controller:
    content = load_game_content()
    ctrl = Controller(content, seed, enemy_id="irmaos-pimenta")
    ctrl.settle()
    duel, rng, ids = ctrl.duel, Random(seed), iter(range(1, 99))

    def card(mania: str, breed: str):
        cat = roll_cat(content, rng)
        cat.id, cat.mania, cat.breed = f"m{next(ids)}", mania, breed
        return card_from_cat(content, cat)

    def on_field(mania: str, breed: str, **state) -> FieldCat:
        c = card(mania, breed)
        return FieldCat(c, c.atk, c.hp, c.hp, c.keywords, ready=True, **state)

    me, foe = duel.sides["player"], duel.sides["enemy"]
    duel.turn_side = duel.first_side = "player"
    me.turns_taken, foe.turns_taken = 3, 3
    me.energy = ctrl.duel.content.rules["duel"]["energy_cap"]
    me.field = [on_field("territorial", "maine-coon"), on_field("carente", "vira-lata"),
                on_field("dorminhoco", "siames", napped=True, asleep=True), None,
                on_field("zoomies", "sphynx")]
    me.field[2].ready = False
    foe.field = [on_field("sete-vidas", "vira-lata"), None, on_field("fa-de-caixa", "persa", boxed=True),
                 on_field("amassa-paozinho", "maine-coon"), on_field("antissocial", "siames")]
    me.hand = [card("derruba-copos", "vira-lata"), card("miado-das-tres", "siames"),
               card("ciumento", "persa"), card("ladrao-de-sache", "sphynx")]
    from core.board import recalc_positions
    recalc_positions(duel, [])
    ctrl.refresh()
    ctrl.turn_energy = {"player": me.energy, "enemy": me.energy}
    ctrl.banner = ctrl.toast = None
    ctrl.fx = []
    return ctrl


def build(ctrl: Controller, name: str) -> UIState:
    ui = UIState(t=0.2)
    if name == "manias_tooltip":
        ui.mouse = L.slot_rect("enemy", 2).center
    elif name == "manias_previa":
        ctrl.click(("slot", "player", 0))
        ui.mouse = L.slot_rect("enemy", 0).center
    elif name == "manias_aviso":                       # Derruba-copos ao entrar, no beat do aviso
        ctrl.click(("hand", 0))
        ctrl.click(("slot", "player", 3))
        _run_until(ctrl, lambda: any(f.kind == "mania" and f.age > 0.25 for f in ctrl.fx))
    elif name == "manias_sete":                        # golpe fatal: Sete vidas salva e tira ATK
        foe = ctrl.duel.sides["enemy"].field[0]
        foe.atk, foe.hp = max(foe.atk, 4), 1
        ctrl.refresh()
        ctrl.click(("slot", "player", 0))
        ctrl.click(("slot", "enemy", 0))
        _run_until(ctrl, lambda: any((f.text or "").endswith("ATK") and f.age > 0.35 for f in ctrl.fx))
    elif name == "manias_zoomies":
        ctrl.end_turn()
        _run_until(ctrl, lambda: any(f.kind == "move" and f.age > 0.12 for f in ctrl.fx))
    return ui


def _run_until(ctrl: Controller, ready) -> None:
    for _ in range(600):
        if ready():
            return
        ctrl.update(1 / 60)
