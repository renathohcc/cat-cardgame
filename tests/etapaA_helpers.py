"""Auxiliares dos testes da etapa A: audio falso, controlador em cenario montado e Random fixo."""
from __future__ import annotations

import os
from pathlib import Path
from random import Random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from duel_helpers import duel
from ui.controller import Controller

ROOT = Path(__file__).resolve().parent.parent
TONHO = "tonho-sem-sorte"
DT = 1 / 60


class Fixo(Random):
    """Random cujo `random()` devolve sempre `v` (para testar a borda das chances)."""

    def __init__(self, v: float) -> None:
        super().__init__(0)
        self.v = v

    def random(self) -> float:
        return self.v


class Mixer:
    """Backend de audio falso, com canais de camada e de voz."""

    available = True

    def __init__(self) -> None:
        self.voices: list[tuple[str, float]] = []
        self.played: list[tuple[str, float]] = []
        self.layers: list[str] = []
        self.layer_volumes: list[float] = []
        self.layer_starts = 0
        self.layer_stops = 0
        self.music: list[str] = []

    def load_sound(self, path: Path):
        return path.name

    def play_sound(self, sound, volume: float) -> None:
        self.played.append((sound, volume))

    def play_voice(self, sound, volume: float) -> None:
        self.voices.append((sound, volume))

    def music_start(self, path: Path, loop: bool, volume: float, fade_ms: int) -> bool:
        self.music.append(path.name)
        return True

    def music_stop(self) -> None:
        pass

    def music_set_volume(self, volume: float) -> None:
        pass

    def layers_start(self, sounds: list, volumes: list[float]) -> bool:
        self.layers, self.layer_volumes = list(sounds), list(volumes)
        self.layer_starts += 1
        return True

    def layers_set_volume(self, volumes: list[float]) -> None:
        self.layer_volumes = list(volumes)

    def layers_stop(self) -> None:
        self.layer_stops += 1
        self.layers = []


def cena(content, *, enemy_id: str = TONHO, seed: int = 1, timing=None, abrir: bool = True, **kw) -> Controller:
    """Controlador sobre um duelo montado (kwargs de `build_duel_for_tests`)."""
    c = Controller(content, seed, duel=duel(content, **kw), enemy_id=enemy_id, ai_delay=0.0,
                   timing=timing)
    if abrir:
        c.dismiss_dice()
    return c


def atacar(c: Controller, slot: int = 0, alvo: tuple = ("leader", "enemy")) -> None:
    c.click(("slot", "player", slot))
    c.click(alvo)


def assentar(c: Controller, limite: float = 40.0, cada=None) -> None:
    """Roda quadros ate a animacao acabar (ou o duelo terminar); `cada` e chamado a cada quadro."""
    t = 0.0
    while t < limite:
        c.update(DT)
        t += DT
        if cada:
            cada(c)
        if c.over:
            return
        if c.idle and c.shown.turn_side == "player":
            return
    raise AssertionError("o duelo nao assentou")


def passar(c: Controller, seg: float) -> None:
    for _ in range(int(seg / DT) + 1):
        c.update(DT)
