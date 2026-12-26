"""Manias na tela: nome/texto (lidos de `content.manias`), icone 16x16 e as pecas que as mostram.

O icone e provisorio, desenhado por codigo (grade 12x12 sobre um azulejo na cor da mania). Arte
real entra por `ui.sprites` com o nome "mania-<id>" no sheet de icones, sem mexer nas telas.
Nenhuma regra mora aqui.
"""
from __future__ import annotations

import pygame

from ui import font, sprites
from ui.theme import C, H, MANIA_COLOR, W

SIZE = 16

_GLYPHS: dict[str, tuple[str, ...]] = {
    "derruba-copos": (            # copo tombando
        "............", ".#######....", ".#.....##...", "..#.....##..", "..#......#..", "...#....#...",
        "...#...#....", "....####....", "........#...", ".........#..", ".......#..#.", "............"),
    "carente": (                  # coracao
        "............", "..##....##..", ".####..####.", "############", "############", "############",
        ".##########.", "..########..", "...######...", "....####....", ".....##.....", "............"),
    "antissocial": (              # proibido
        "....####....", "..########..", ".##......##.", ".###......#.", "##.###....##", "##..###...##",
        "##...###..##", "##....###.##", ".#......###.", ".##......##.", "..########..", "....####...."),
    "dorminhoco": (               # Zz
        "............", "#######.....", "#######.....", "....##......", "...##.......", "..##.#######",
        ".##..#######", "#######..##.", "#######.##..", ".......##...", ".......#####", ".......#####"),
    "ladrao-de-sache": (          # sache
        "............", "..########..", "..#.#.#.##..", "..########..", "...######...", "..##....##..",
        ".##.#..#.##.", ".##..##..##.", ".##.#..#.##.", ".##......##.", ".##########.", "............"),
    "ciumento": (                 # olho atravessado
        "##..........", ".###........", "...###......", ".....#####..", "...########.", "..###....###",
        ".###..##..##", ".###..##..##", "..###....###", "...########.", ".....####...", "............"),
    "sete-vidas": (               # 7
        "............", ".##########.", ".##########.", ".......###..", "......###...", "......##....",
        ".....###....", ".....##.....", "....###.....", "....###.....", "....###.....", "............"),
    "zoomies": (                  # raio
        "......####..", ".....####...", "....####....", "...####.....", "..########..", "..########..",
        ".....####...", "....####....", "...###......", "..###.......", "..##........", "..#........."),
    "amassa-paozinho": (          # pata
        "............", "...##..##...", "...##..##...", "##........##", "##........##", "....####....",
        "...######...", "..########..", ".##########.", ".##########.", "..###..###..", "............"),
    "territorial": (              # bandeira
        "..#.........", "..########..", "..#########.", "..##########", "..#########.", "..########..",
        "..#.........", "..#.........", "..#.........", "..#.........", ".###........", "#####......."),
    "fa-de-caixa": (              # caixa aberta
        "............", "##........##", ".##......##.", "..########..", "..########..", "..#......#..",
        "..#.####.#..", "..#......#..", "..#......#..", "..#......#..", "..########..", "............"),
    "miado-das-tres": (           # lua crescente
        "....####....", "..####......", ".####.......", ".###.....#..", "####....###.", "####.....#..",
        "####........", "####........", ".####.....#.", ".######..##.", "..########..", "....####...."),
}

_cache: dict[tuple[str, int], pygame.Surface] = {}


def reset() -> None:
    _cache.clear()


def color(mania: str) -> tuple[int, int, int]:
    return MANIA_COLOR.get(mania, C["mania"])


def name(content, mania: str) -> str:
    return content.manias.get(mania, {}).get("nome", mania)


def text(content, mania: str) -> str:
    return content.manias.get(mania, {}).get("texto", "")


def _coded(mania: str) -> pygame.Surface:
    s = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    pygame.draw.rect(s, C["dark"], (0, 0, SIZE, SIZE), border_radius=4)
    pygame.draw.rect(s, color(mania), (1, 1, SIZE - 2, SIZE - 2), border_radius=3)
    for y, row in enumerate(_GLYPHS.get(mania, ())):
        for x, c in enumerate(row):
            if c == "#":
                s.set_at((x + 2, y + 2), C["dark"])
    return s


def icon(mania: str, scale: int = 1) -> pygame.Surface:
    key = (mania, scale)
    if key not in _cache:
        spr = sprites.get("icon", "mania-" + mania) or _coded(mania)
        if scale != 1:
            spr = pygame.transform.scale(spr, (spr.get_width() * scale, spr.get_height() * scale))
        _cache[key] = spr
    return _cache[key]


def draw_icon(surf: pygame.Surface, mania: str, center: tuple[int, int], scale: int = 1) -> pygame.Rect:
    img = icon(mania, scale)
    r = img.get_rect(center=center)
    surf.blit(img, r)
    return r


def label(surf: pygame.Surface, content, mania: str, x: int, y: int, max_w: int,
          col=None) -> pygame.Rect:
    """Icone + nome numa linha (`y` = topo das maiusculas). Devolve a area ocupada."""
    surf.blit(icon(mania), (x, y - 3))
    txt = name(content, mania)
    room = max_w - SIZE - 4
    font.draw_box(surf, txt, x + SIZE + 4, y, col or color(mania), room)
    return pygame.Rect(x, y - 3, SIZE + 4 + min(room, font.width(txt)), SIZE)


def tip(surf: pygame.Surface, content, mania: str, anchor: pygame.Rect, width: int = 300) -> None:
    """Caixa flutuante com nome e texto da mania, perto de `anchor` e dentro da tela."""
    lines = font.wrap(text(content, mania), width - 24)
    h = 36 + 14 * len(lines)
    x = max(6, min(W - width - 6, anchor.centerx - width // 2))
    y = anchor.bottom + 6
    if y + h > H - 6:
        y = anchor.y - h - 6
    r = pygame.Rect(x, max(6, y), width, h)
    pygame.draw.rect(surf, (16, 18, 30), r, border_radius=6)
    pygame.draw.rect(surf, color(mania), r, 2, border_radius=6)
    label(surf, content, mania, r.x + 12, r.y + 12, width - 24)
    for k, ln in enumerate(lines):
        font.draw(surf, ln, r.x + 12, r.y + 30 + 14 * k, C["text"])
