"""Cenas de demo/screenshot da progressao (Estreia, progresso, marcos, tutorial). So em memoria."""
from __future__ import annotations

from random import Random

from core import create_adoption
from ui import layout_progress as LPr, layout_hub as LH
from ui.hub_controller import HubController
from ui.render import UIState

PROG_SCENES = ("torneio", "torneio_liberado", "progresso", "progresso_liberado", "marcos",
               "criatorio_novato", "colecao_novato", "mapa_estreia", "tutorial_duelo", "tutorial_mapa",
               "tutorial_draft", "tutorial_adocao", "tutorial_breed", "draft_estreia")


def _won(hub: HubController) -> None:
    pg = hub.save.progress
    pg.update(estreia_vencida=True, hp_level=2, runs_completed=3,
              milestones=["vencer-estreia", "camada-5"])
    hub.save.coins = 34


def _wait_duel(hub: HubController) -> None:
    c = hub.rc.duel_ctrl
    for _ in range(400):
        if c.can_act():
            break
        hub.update(1.0)


def _until(hub: HubController, screen: str) -> None:
    """So para capturas: Lider inimigo com 1 de HP e a IA jogando ate a tela pedida."""
    from ui.scenes_run import step
    rc, rng = hub.rc, Random(5)
    for _ in range(40):
        if rc.screen == screen:
            return
        if rc.screen == "duel":
            rc.duel_ctrl.duel.sides["enemy"].leader_hp = 1
            rc.duel_ctrl.refresh()
        step(rc, rng)


def make_scene(hub: HubController, ui: UIState, name: str, seed: int) -> None:
    """`hub` ja vem com um jogo novo (Estreia pendente)."""
    ui.mouse = (-100, -100)
    if name in ("torneio", "torneio_liberado"):
        if name == "torneio_liberado":
            _won(hub)
        hub.enter_pen()
        hub.col.complete()
        hub.col.toast = None
        hub.open_stages()
    elif name in ("progresso", "progresso_liberado"):
        if name == "progresso_liberado":
            _won(hub)
            ui.mouse = LPr.buy_button().center
        hub.enter_pen()
        hub.open_progress()
    elif name == "marcos":
        _won(hub)
        hub.mode = "resultado"
        hub.result_win, hub.result_text = True, "Run encerrada: vitória, nós vencidos 3"
        hub.notices = ["vencer-estreia", "primeira-elite", "camada-5"]
    elif name == "criatorio_novato":
        hub.enter_pen()
        hub.col.complete()
        hub.col.toast = None
        hub.pen.advance(12.0)
        hub.open_breed()                  # recusado: aviso com o motivo
    elif name == "colecao_novato":
        hub.enter_pen()
        hub.col.complete()
        hub.col.toast = None
        hub.mode = "colecao"
        hub.col.sort = "nome"
        ui.mouse = LH.trick_rect(2).center
    elif name == "tutorial_adocao":
        hub.tutorial_enabled = True
        hub.tutorial.begin(hub.save, False)
        create_adoption(hub.content, hub.save, Random(seed), "vitoria", 3)
        hub.open_pending_adoption()
        hub.adopt.revealed.update(c.id for c in hub.adopt.cats())
    elif name == "tutorial_breed":
        hub.tutorial_enabled = True
        hub.tutorial.begin(hub.save, False)
        _won(hub)
        hub.enter_pen()
        hub.open_breed()
    else:
        hub.enter_pen()
        hub.col.complete()
        hub.col.toast = None
        hub.tutorial_enabled = True
        hub.start_run("estreia", tutorial=name != "mapa_estreia")
        if name == "tutorial_duelo":
            hub.rc.choose(hub.rc.available_ids()[0])
            _wait_duel(hub)
        elif name == "tutorial_draft":
            _until(hub, "draft")
        elif name == "draft_estreia":
            hub.tutorial.skip(hub.save)
            _until(hub, "draft")
        elif name == "mapa_estreia":
            hub.tutorial.skip(hub.save)
            ui.mouse = dict(hub.rc.node_rects())[hub.rc.available_ids()[0]].center
