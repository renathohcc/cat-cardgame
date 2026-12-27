"""python -m ui [--seed N] [--screenshot out.png [--cena inicio|selecionado|ataque|final|confirmar]]
python -m ui --run [--seed N]    mini-run (mapa, duelos, draft, fim)
python -m ui --seed 1 --screenshot out.png --cena mapa|draft|descanso|fimrun   cenas da run
python -m ui --jogo [--seed N] [--save CAMINHO]   hub: menu, colecao, run (save padrao: saves/save.json)
python -m ui --primeira-noite    a noite do comeco, com save temporario (o save real nao e tocado)
python -m ui --screenshot x.png --cena menu|colecao|colecao_deck|renomear   cenas do hub"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from random import Random


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ui", description="Duelo de teste (pygame)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--screenshot", metavar="ARQ.png", default=None,
                    help="renderiza uma cena sem janela e salva o PNG (3x)")
    ap.add_argument("--cena", default="inicio",
                    help="inicio | selecionado | ataque | final | dado | tooltip | confirmar | "
                         "efeito | espirito | chefe | manias | manias_tooltip | manias_previa | manias_aviso | manias_zoomies | manias_sete | previa_gato | previa_lider | previa_morte | provocar | passar | registro | regra_chefe | foco_mao | mapa | mapa_coleiras | coleira | duelo_coleiras | draft | descanso | descanso_remover | descanso_bloqueado | descanso_draft | fimrun | fimrun_vitoria | duelrun | pausa | pausa_cercado | opcoes | opcoes_pausa | botoes | transicao")
    ap.add_argument("--run", action="store_true", help="abre a mini-run (mapa, duelos, draft)")
    ap.add_argument("--inimigo", metavar="ID", default=None,
                    help="id de data/enemies.json (padrão: sorteia um inimigo real pelo seed)")
    ap.add_argument("--jogo", action="store_true", help="abre o jogo: menu, colecao e mini-run")
    ap.add_argument("--primeira-noite", action="store_true",
                    help="abre a Primeira Noite do comeco, com save temporario")
    ap.add_argument("--save", metavar="CAMINHO", default=None,
                    help="arquivo de save do --jogo (padrão: saves/save.json)")
    ap.add_argument("--hora", metavar="HH:MM", default=None,
                    help="forca a hora do cercado (ciclo do dia); padrao: hora do computador")
    args = ap.parse_args(argv)
    if args.hora:
        from ui.daycycle import parse_hora
        try:
            parse_hora(args.hora)
        except ValueError as e:
            ap.error(str(e))
    seed = args.seed if args.seed is not None else Random().randrange(1, 10**6)
    if args.screenshot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        from ui.scenes_hub import ALL_SCENES, NOTICE_SCENES, PROG_SCENES
        from ui.scenes_pausa import SCENES as PAUSE_SCENES
        from ui.scenes_noite import SCENES as NIGHT_SCENES
        from ui.scenes_run import RUN_SCENES
        if args.cena in PAUSE_SCENES:
            from ui.scenes_pausa import shot as pause_shot
            pause_shot(args.screenshot, seed, args.cena)
            print(f"salvo: {args.screenshot} (seed {seed}, cena {args.cena})")
            return 0
        if args.cena in ALL_SCENES + NOTICE_SCENES + PROG_SCENES + NIGHT_SCENES:
            from ui.app_hub import screenshot as hub_shot
            hub_shot(args.screenshot, seed, args.cena, args.hora)
            print(f"salvo: {args.screenshot} (seed {seed}, cena {args.cena})")
            return 0
        if args.cena in RUN_SCENES:
            from ui.app_run import screenshot as run_shot
            run_shot(args.screenshot, seed, args.cena)
            print(f"salvo: {args.screenshot} (seed {seed}, cena {args.cena})")
            return 0
        from ui.app import screenshot
        screenshot(args.screenshot, seed, args.cena, args.inimigo)
        print(f"salvo: {args.screenshot} (seed {seed}, cena {args.cena})")
        return 0
    if args.primeira_noite:
        import tempfile
        from pathlib import Path
        from ui.app_hub import run as run_hub
        with tempfile.TemporaryDirectory(prefix="chaoscats-noite-") as tmp:
            asyncio.run(run_hub(seed, Path(tmp) / "save.json", None, args.hora, first_night=True))
        return 0
    if args.jogo:
        from ui.app_hub import run as run_hub
        from ui.hub_controller import DEFAULT_SAVE
        asyncio.run(run_hub(seed, args.save or DEFAULT_SAVE, None, args.hora))
        return 0
    if args.run:
        from ui.app_run import run as run_game
        asyncio.run(run_game(seed))
        return 0
    from ui.app import run
    asyncio.run(run(seed, args.inimigo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
