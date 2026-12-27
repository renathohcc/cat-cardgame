"""Janela do hub (`python -m ui --jogo`): menu, colecao, run e resultado. Compativel com pygbag."""
from __future__ import annotations

import asyncio
import math
import sys
from datetime import datetime
from pathlib import Path

import pygame

from ui import audio, errors, layout as L, scenes_hub, widgets as Wd
from ui.shell import Shell
from ui.app import DRAG_THRESHOLD
from ui.display import Display
from ui.controller import load_game_content
from ui.daycycle import fixed_clock
from ui.hub_controller import DEFAULT_SAVE, HubController
from ui.render import UIState
from ui.render_hub import draw_hub_frame
from ui.theme import H, W


def screenshot(path: str, seed: int, scene: str, hora: str | None = None) -> None:
    pygame.init()
    hub, ui = _scene(seed, scene, hora)
    canvas = pygame.Surface((W, H))
    draw_hub_frame(canvas, hub, ui)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(canvas, str(out))


def _scene(seed: int, scene: str, hora: str | None):
    if scene.startswith("noite_"):
        from ui import scenes_noite
        return scenes_noite.make(seed, scene)
    return scenes_hub.make(seed, scene, hora)


async def run(seed: int, save_path: Path | str | None = DEFAULT_SAVE, scene: str | None = None,
              hora: str | None = None, first_night: bool = False) -> None:
    """`hora` ("HH:MM") fixa a hora do cercado; sem ela usa a hora do computador. `first_night`
    comeca um jogo novo direto na Primeira Noite (`save_path` temporario; ver `--primeira-noite`)."""
    await errors.guarded(_run(seed, save_path, scene, hora, first_night), "jogo")


async def _run(seed: int, save_path: Path | str | None, scene: str | None, hora: str | None,
               first_night: bool = False) -> None:
    pygame.init()
    if first_night:                      # teste: preferencias tambem na pasta temporaria
        audio.setup(prefs_dir=Path(save_path).parent, legacy_dirs=(audio.PREFS_DIR,))
    else:
        audio.setup(legacy_dirs=(Path(save_path).parent,) if save_path else ())
    hover = audio.HoverSound()
    disp = Display()
    shell = Shell(disp)
    clock = pygame.time.Clock()
    overlay = {"pausa": ("criatorio_hub", "pause"), "opcoes": ("menu", "options")}.get(scene or "")
    if overlay:                                  # demo: tela ja com a camada aberta
        scene = overlay[0]
        shell.open_pause(menu=True) if overlay[1] == "pause" else shell.open_options()
    if scene:
        hub, ui = _scene(seed, scene, hora)
        ui.mouse = (-100, -100)
    else:
        now_fn = fixed_clock(hora) if hora else datetime.now
        hub, ui = HubController(load_game_content(), save_path, seed, clock=now_fn), UIState()
        if first_night:
            hub.start_new_game()
    canvas = pygame.Surface((W, H))
    press: tuple[tuple | None, tuple[int, int]] | None = None
    pygame.key.start_text_input()

    def internal(pos: tuple[int, int]) -> tuple[int, int]:
        return disp.to_internal(pos)

    running = True
    while running and not hub.wants_quit:
        dt = clock.tick(60) / 1000.0
        rc = hub.rc if hub.mode == "run" else None
        duel = rc.duel_ctrl if rc and rc.screen == "duel" and not rc.quit_confirm else None
        night = hub.night if hub.mode == "noite" else None
        if night is not None:
            duel = night.duel
        for ev in pygame.event.get():
            audio.on_event(ev)
            if ev.type == pygame.QUIT:
                running = False
            elif shell.handle(ev, hub.editing_text):
                pass
            elif ev.type == pygame.TEXTINPUT:
                hub.text_input(ev.text)
            elif ev.type == pygame.MOUSEWHEEL:
                hub.scroll(-ev.y)
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    if not hub.escape():
                        shell.open_pause(run=hub.mode == "run", menu=hub.mode in ("cercado", "noite"),
                                         skip=hub.mode == "noite")
                    ui.drag = None
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    hub.key_enter()
                elif ev.key == pygame.K_BACKSPACE:
                    hub.backspace()
                elif ev.key in (pygame.K_UP, pygame.K_DOWN) and hub.mode == "colecao":
                    hub.scroll(-1 if ev.key == pygame.K_UP else 1)
                elif duel is not None and ev.key == pygame.K_SPACE:
                    duel.space_key()
                elif duel is not None and ev.key == pygame.K_e:
                    duel.request_end_turn()
                elif duel is not None and ev.key == pygame.K_l:
                    duel.toggle_log()
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                pos = internal(ev.pos)
                if ev.button == 1:
                    press = (hub.hit(pos), pos)
                elif ev.button == 3 and night is not None:
                    night.cancel()
                    ui.drag = None
                    press = None
                elif ev.button == 3 and rc is not None:
                    if duel is not None:
                        duel.cancel()
                    else:
                        rc.cancel()
                    hub._check_run_end()
                    ui.drag = None
                    press = None
            elif ev.type == pygame.MOUSEMOTION:
                pos = internal(ev.pos)
                ui.mouse = pos
                hover.update(hub.hit(pos))
                dragger = night or duel
                if dragger is not None and press and ui.drag is None and press[0] is not None:
                    if math.dist(pos, press[1]) > DRAG_THRESHOLD and dragger.drag_start(press[0]):
                        ui.drag = (press[0], pos)
                if ui.drag is not None:
                    ui.drag = (ui.drag[0], pos)
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                pos = internal(ev.pos)
                ui.mouse = pos
                elem = hub.hit(pos)
                if ui.drag is not None and night is not None:
                    night.drop(elem, pos)
                    ui.drag = None
                elif ui.drag is not None and duel is not None:
                    duel.drop(elem)
                    ui.drag = None
                elif press is not None and elem == press[0]:
                    hub.click(elem, pos)
                press = None
        if hub.options_requested:
            hub.options_requested = False
            shell.open_options()
        act = shell.take_action()
        if act == "quit":
            running = False
        elif act == "menu":
            hub.go_menu()
        elif act == "skip":
            hub.skip_night()
        elif act == "abandon" and hub.rc is not None:
            hub.rc.request_abandon()
        if hub.mode not in ("run", "noite"):
            ui.drag = None
        shell.sync(ui)
        live = hub.night.duel if hub.mode == "noite" and hub.night else (hub.rc.duel_ctrl if hub.rc else None)
        if live is not None:
            live.enemy_speed = ui.enemy_speed
            live.reduce_effects = ui.reduce_effects
            if not shell.paused:
                live.speed = 6.0 if pygame.key.get_pressed()[pygame.K_SPACE] else 1.0
        if not shell.paused:                         # pausa: nem turno, nem animacao, nem relogio
            hub.update(dt)
            ui.t += dt
        on_duel = hub.mode == "run" and hub.rc is not None and hub.rc.screen == "duel"
        if hub.mode == "noite" and hub.night is not None:
            on_duel = hub.night.duel is not None
            music = hub.night.duel if on_duel else None
            if hub.night.scene == "trick":                  # carrega a musica da final antes dela
                audio.manager().preload_step(hub.content.night["duelos"][-1]["rival"])
        else:
            music = hub.rc.duel_ctrl if on_duel else None
        audio.scene_music(hub.audio_context(), music)
        audio.update(dt)
        shell.tick(dt)
        draw_hub_frame(canvas, hub, ui)
        Wd.mute_badge(canvas)
        shell.finish(canvas, hub.scene_key())
        disp.render(canvas)
        pygame.display.flip()
        await asyncio.sleep(0)
    hub.shutdown()                                   # run em andamento = abandonada; grava o save
    if sys.platform == "emscripten":
        await asyncio.sleep(1.5)                     # build/web copia o save ao localStorage a cada 1 s
    pygame.quit()
