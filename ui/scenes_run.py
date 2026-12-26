"""Cenas de screenshot e autoplay da mini-run. Usa so o RunController (e o core.ai como jogador)."""
from __future__ import annotations

from random import Random

from core.ai import choose_action
from ui import layout_run as LR
from ui.controller import load_game_content
from ui.render import UIState
from ui.run_controller import RunController

RUN_SCENES = ("mapa", "mapa_coleiras", "coleira", "duelo_coleiras", "draft", "draft_elite_1", "descanso", "descanso_remover", "descanso_bloqueado", "descanso_draft",
              "fimrun", "fimrun_vitoria", "duelrun", "abandonar")
DEMO_COLLARS = ("guizo", "lacinho", "antipulgas", "coleira-neon")   # so para as capturas


def play_duel(rc: RunController, rng: Random) -> bool:
    """Joga o duelo da run com a IA no lugar do jogador e clica CONTINUAR. True se venceu."""
    c = rc.duel_ctrl
    for _ in range(4000):
        if c.over:
            break
        if c.can_act():
            c._do(choose_action(c.duel, "player", rng))
        c.update(5.0)
    for _ in range(5):
        c.update(1.0)
    won = c.duel.winner == "player"
    rc.click(("continue",))
    return won


def pick_random(rc: RunController, rng: Random) -> None:
    i = rng.randrange(len(rc.run.draft_options))
    rc.click(("draft_card", i))
    rc.click(("draft_pick", i))


def rest_auto(rc: RunController, rng: Random) -> None:
    """Descanso automatico: cura se ha o que curar por inteiro; senao draft ou remover."""
    opts = rc.run.rest_options
    missing = rc.run.leader_hp_max - rc.run.leader_hp
    if "curar" in opts and (missing >= rc.rest_heal_amount() or opts == ["curar"]):
        rc.click(("rest_opt", "curar"))
    elif "draft" in opts:
        rc.click(("rest_opt", "draft"))
    else:
        rc.click(("rest_opt", "remover"))
        rc.click(("rest_ref", rng.choice(rc.run.removable_refs())))
        rc.click(("rest_remove",))


def step(rc: RunController, rng: Random, node_choice: str | None = None) -> None:
    """Avanca a run um passo (mapa -> no, duelo -> fim, draft -> escolha, descanso -> escolha)."""
    s = rc.screen
    if s == "map":
        ids = rc.available_ids()
        rc.click(("node", node_choice if node_choice in ids else rng.choice(ids)))
    elif s == "duel":
        play_duel(rc, rng)
    elif s == "draft":
        pick_random(rc, rng)
    elif s == "rest":
        rest_auto(rc, rng)
    elif s == "collar":
        rc.click(("collar_card", rng.randrange(len(rc.run.collar_options))))
        rc.confirm_key()


def _force_win(rc: RunController, rng: Random, done, prefer: str | None = None) -> bool:
    """So para capturas: todo Lider inimigo fica com 1 de HP ate `done` (ou a run acabar)."""
    for _ in range(200):
        if done(rc):
            return True
        if rc.screen == "finished":
            return False
        if rc.screen == "duel":
            rc.duel_ctrl.duel.sides["enemy"].leader_hp = 1
            rc.duel_ctrl.refresh()
        step(rc, rng, _first_of(rc, prefer) if prefer and rc.screen == "map" else None)
    return done(rc)


def _first_of(rc: RunController, tipo: str) -> str | None:
    return next((n["id"] for n in rc.run.available_nodes() if n["tipo"] == tipo), None)


def _center(rc: RunController, node_id: str) -> tuple[int, int]:
    return dict(rc.node_rects())[node_id].center


def autoplay(rc: RunController, rng: Random, max_steps: int = 200) -> None:
    for _ in range(max_steps):
        if rc.screen == "finished":
            return
        step(rc, rng)


def make(seed: int, name: str) -> tuple[RunController, UIState] | None:
    if name not in RUN_SCENES:
        raise SystemExit(f"cena desconhecida: {name} (use: {', '.join(RUN_SCENES)})")
    content = load_game_content()
    for s in range(seed, seed + 80):
        rc = RunController(content, s)
        rng = Random(s + 5)
        ui = UIState(t=0.2)
        ui.mouse = (-100, -100)
        if name in ("mapa", "mapa_coleiras"):      # duas camadas vencidas
            if _force_win(rc, rng, lambda r: r.run.layer >= 2 and r.screen == "map"):
                if name == "mapa_coleiras":
                    rc.run.collars = list(DEMO_COLLARS)
                ui.mouse = _center(rc, rc.available_ids()[0])
                rc.toast = None
                return rc, ui
        elif name == "abandonar":                  # mapa com a confirmacao de abandono aberta
            if _until(rc, rng, lambda r: r.run.layer >= 1 and r.screen == "map"):
                rc.quit_confirm = True
                ui.mouse = LR.quit_buttons()["quit_no"].center
                return rc, ui
        elif name == "coleira":
            if _force_win(rc, rng, lambda r: r.screen == "collar", "elite"):
                rc.click(("collar_card", 1))
                rc.toast = None
                ui.mouse = LR.draft_pick_rect(1, len(rc.run.collar_options)).center
                return rc, ui
        elif name == "duelo_coleiras":
            rc.run.collars = list(DEMO_COLLARS)
            rc.click(("node", rc.available_ids()[0]))
            c = rc.duel_ctrl
            for _ in range(400):
                c.update(5.0)
                if c.can_act() and any(c.shown.me.field):
                    break
                if c.can_act():
                    c._do(choose_action(c.duel, "player", rng))
            if not c.over:
                return rc, ui
        elif name == "draft":
            if _until(rc, rng, lambda r: r.screen == "draft"):
                rc.click(("draft_card", 1))
                ui.mouse = LR.draft_pick_rect(1, len(rc.run.draft_options)).center
                return rc, ui
        elif name == "draft_elite_1":
            if _force_win(rc, rng, lambda r: r.screen == "draft" and r.draft_from == "elite", "elite"):
                rc.click(("draft_card", 0))
                return rc, ui
        elif name.startswith("descanso"):
            if _force_win(rc, rng, lambda r: r.screen == "map" and _first_of(r, "descanso") is not None):
                if name == "descanso_bloqueado":   # so para a captura: deck no tamanho minimo
                    del rc.run.cats[content.rules["duel"]["initial_hand"]:]
                    rc.run.cards.clear()
                rc.click(("node", _first_of(rc, "descanso")))
                if name == "descanso_remover":
                    rc.click(("rest_opt", "remover"))
                    rc.click(("rest_ref", rc.run.removable_refs()[-1]))
                    ui.mouse = LR.remove_buttons()["rest_remove"].center
                elif name == "descanso_draft":
                    rc.click(("rest_opt", "draft"))
                    rc.click(("draft_card", 0))
                rc.toast = None
                return rc, ui
        elif name in ("fimrun", "fimrun_vitoria"):
            if name == "fimrun_vitoria":
                _force_win(rc, rng, lambda r: r.screen == "finished")
            else:
                autoplay(rc, rng)
            if rc.screen == "finished" and (name == "fimrun" or rc.run.result == "vitoria"):
                rc.toast = None
                return rc, ui
        elif name == "duelrun":                    # fim de duelo com CONTINUAR
            rc.click(("node", rc.available_ids()[0]))
            c = rc.duel_ctrl
            for _ in range(4000):
                if c.over:
                    break
                if c.can_act():
                    c._do(choose_action(c.duel, "player", rng))
                c.update(5.0)
            for _ in range(5):
                c.update(1.0)
            return rc, ui
    return None


def _until(rc: RunController, rng: Random, done, limit: int = 60) -> bool:
    for _ in range(limit):
        if done(rc):
            return True
        if rc.screen == "finished":
            return False
        step(rc, rng)
    return done(rc)
