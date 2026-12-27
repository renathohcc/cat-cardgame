"""Arte do palco (etapa A): bustos dos rivais, cenario, plateia, estados e golpes.

Mesma regra de `ui/sprites.py`: caminho relativo ao projeto, cache, nearest e fallback silencioso
(arquivo ou frame ausente devolve None/vazio e quem desenha usa o placeholder).
"""
from __future__ import annotations

import json
from pathlib import Path

import pygame

_ROOT = Path(__file__).resolve().parent.parent / "assets"

_images: dict[str, pygame.Surface | None] = {}
_jsons: dict[str, dict] = {}


def reset() -> None:
    _images.clear()
    _jsons.clear()


def image(rel: str) -> pygame.Surface | None:
    if rel not in _images:
        try:
            img = pygame.image.load(str(_ROOT / rel))
            _images[rel] = img.convert_alpha() if pygame.display.get_surface() else img
        except Exception:  # noqa: BLE001
            _images[rel] = None
    return _images[rel]


def _json(rel: str) -> dict:
    if rel not in _jsons:
        try:
            _jsons[rel] = json.loads((_ROOT / rel).read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            _jsons[rel] = {}
    return _jsons[rel]


def _frame(folder: str, stem: str, name: str) -> pygame.Surface | None:
    """Frame `name` do sheet `<folder>/<stem>.json`."""
    meta = _json(f"{folder}/{stem}.json")
    r = meta.get("sprites", {}).get(name)
    img = image(f"{folder}/{meta['image']}") if "image" in meta else None
    if r is None or img is None:
        return None
    try:
        return img.subsurface(pygame.Rect(r["x"], r["y"], r["w"], r["h"]))
    except (ValueError, KeyError):
        return None


# ------------------------------------------------------------------ rival e cenario
def rival(folder: str, expression: str) -> pygame.Surface | None:
    """Busto do rival; expressao sem arte cai na normal."""
    return image(f"{folder}/{expression}.png") or image(f"{folder}/normal.png")


def background(scene: str) -> pygame.Surface | None:
    return image(f"stage/{scene}/fundo.png")


def crowd(scene: str, reacting: bool) -> list[tuple[pygame.Surface, int, int]]:
    """[(sprite, x, y)] dos gatos da plateia no muro."""
    folder = f"stage/{scene}"
    pose = "reagindo" if reacting else "parado"
    out = []
    for spot in _json(f"{folder}/plateia.json").get("lugares", []):
        spr = _frame(folder, "plateia", f"{spot['gato']}_{pose}")
        if spr is not None:
            out.append((spr, spot["x"], spot["y"]))
    return out


# ------------------------------------------------------------------ estados e golpes
def state(name: str) -> pygame.Surface | None:
    return _frame("stage", "estados", name)


def zzz(t: float) -> pygame.Surface | None:
    anim = _json("stage/estados.json").get("anims", {}).get("zzz", {})
    frames = anim.get("frames") or ["zzz"]
    return state(frames[int(t * 1000 / max(1, anim.get("ms", 250))) % len(frames)])


def hit_info(key: str) -> tuple[int, float]:
    """(quantos frames, segundos por frame) do golpe; (0, 0) sem arte."""
    anim = _json("stage/golpes.json").get("anims", {}).get(key)
    if not anim or image("stage/golpes.png") is None:
        return 0, 0.0
    return len(anim.get("frames", [])), anim.get("ms", 60) / 1000.0


def hit_frame(key: str, age: float) -> pygame.Surface | None:
    anim = _json("stage/golpes.json").get("anims", {}).get(key)
    n, step = hit_info(key)
    if not anim or not n or age < 0 or age >= n * step:
        return None
    return _frame("stage", "golpes", anim["frames"][int(age / step)])


def sleeping(breed: str | None, t: float) -> pygame.Surface | None:
    """Gato da raca de olhos fechados: frame "sleep" da folha do quintal (64x64, sem ampliar)."""
    meta = _json("pen/cats_pen.json")
    info = meta.get("anims", {}).get(breed or "", {}).get("sleep")
    img = image("pen/cats_pen.png")
    if not info or img is None:
        return None
    fw, fh = meta.get("frame", (64, 64))
    col = int(t * info.get("fps", 3)) % max(1, info.get("frames", 1))
    try:
        return img.subsurface(pygame.Rect(col * fw, info["row"] * fh, fw, fh))
    except (ValueError, KeyError):
        return None


# ------------------------------------------------------------------ Primeira Noite
def jump(frame: int) -> pygame.Surface | None:
    """Quadro 96x96 do vira-lata pulando (assets/stage/noite/pulo)."""
    return _frame("stage/noite", "pulo", f"pulo_{frame}")


def pointer(name: str) -> tuple[pygame.Surface | None, tuple[int, int]]:
    """(mao "mao_solta"|"mao_aperta"|"mao_segura", pixel que fica sobre o alvo)."""
    tip = _json("stage/noite/mao.json").get("ponta", (32, 16))
    return _frame("stage/noite", "mao", name), (tip[0], tip[1])


def cup() -> pygame.Surface | None:
    return image("stage/noite/taca.png")
