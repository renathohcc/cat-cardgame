"""Instrumentacao de audio/travamento SO para o pacote de diagnostico (build/diag_web.py).
Nunca entra no Chaoscats-web.zip. Escreve linhas "DIAG {json}" no console do navegador."""
import asyncio
import json
import time

import platform

_hub = []


def log(kind, **data):
    platform.window.console.log("DIAG " + json.dumps({"k": kind, "t": round(time.monotonic(), 3), **data}))


def _wrap(cls, name, after):
    original = getattr(cls, name)

    def wrapper(self, *args, **kwargs):
        start = time.monotonic()
        result = original(self, *args, **kwargs)
        try:
            after(self, args, result, round((time.monotonic() - start) * 1000, 1))
        except Exception as e:  # noqa: BLE001
            log("diag_error", where=name, err=repr(e))
        return result

    setattr(cls, name, wrapper)


def _loaded(be, args, snd, ms):
    log("load", file=args[0].name, ms=ms, ok=snd is not None, available=be.available,
        secs=round(snd.get_length(), 2) if snd else None)


async def _watch():
    """Intervalo entre quadros (travamentos) e estado dos canais a cada ~1 s."""
    import pygame

    last = sample = time.monotonic()
    while True:
        await asyncio.sleep(0)
        now = time.monotonic()
        if now - last > 0.1:
            log("stall", ms=round((now - last) * 1000))
        last = now
        if now - sample < 1.0:
            continue
        sample = now
        try:
            hub = _hub[0] if _hub else None
            duel = hub.rc.duel_ctrl if hub and hub.mode == "run" and hub.rc else None
            state = {"mode": hub.mode if hub else None}
            if duel:
                state.update(phase=duel.phase, side=duel.shown.turn_side, confirming=duel.confirming,
                             turns=[duel.shown.me.turns_taken, duel.shown.opponent.turns_taken],
                             hp=[duel.shown.me.leader_hp, duel.shown.opponent.leader_hp])
            init = pygame.mixer.get_init()
            if init:
                state["mixer"] = list(init)
                state["ch"] = [[bool(pygame.mixer.Channel(i).get_busy()),
                                round(pygame.mixer.Channel(i).get_volume(), 2)] for i in range(4)]
            log("state", **state)
        except Exception as e:  # noqa: BLE001
            log("diag_error", where="watch", err=repr(e))


def install():
    from ui import audio
    from ui.hub_controller import HubController

    be = audio.PygameBackend
    _wrap(be, "load_sound", _loaded)
    _wrap(be, "layers_start", lambda s, a, r, ms: log("layers_start", ok=r, ms=ms))
    _wrap(be, "layers_stop", lambda s, a, r, ms: log("layers_stop"))
    _wrap(be, "play_voice", lambda s, a, r, ms: log("voice", ms=ms, vol=a[1], secs=round(a[0].get_length(), 2),
                                                    busy=s._pg.mixer.Channel(3).get_busy()))
    _wrap(be, "pitched", lambda s, a, r, ms: log("pitched", ms=ms, factor=a[1], changed=r is not a[0]))
    _wrap(HubController, "__init__", lambda s, a, r, ms: _hub.append(s))
    asyncio.ensure_future(_watch())
    log("installed")


def force_low_hp():
    """Poe o seu Lider (so na exibicao) em perigo, para conferir a camada de tensao."""
    duel = _hub[0].rc.duel_ctrl
    duel.shown.me.leader_hp = 3


async def commands():
    """Comandos vindos da pagina: window.diagCmd = "lowhp" | "pitch"."""
    from ui import audio

    while True:
        await asyncio.sleep(0.2)
        cmd = str(getattr(platform.window, "diagCmd", "") or "")
        if cmd not in ("lowhp", "pitch", "vozes"):
            continue
        platform.window.diagCmd = ""
        try:
            if cmd == "vozes":          # decodifica todas as falas do stage.json
                from ui import stage

                mgr, lens = audio.manager(), {}
                for rival in stage.current().get("rivais", {}).values():
                    for spec in rival.get("falas", {}).values():
                        for line in spec.get("linhas", []):
                            snd = mgr._sound(line["audio"])
                            lens[line["audio"].split("/")[-1][:-4]] = round(snd.get_length(), 2) if snd else None
                log("voices", n=len(lens), failed=[k for k, v in lens.items() if v is None], secs=lens)
            elif cmd == "lowhp":
                force_low_hp()
            else:                       # som de derrota em sequencia (reamostragem em Python)
                mgr = audio.manager()
                for step in (2, 3):
                    mgr.play("cat_death", step)
                log("pitch_done", cached=len(mgr._pitched))
        except Exception as e:  # noqa: BLE001
            log("diag_error", where=cmd, err=repr(e))
