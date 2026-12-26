"""Coleiras na tela: icones 16x16 provisorios (desenhados por codigo), fileira das coleiras
possuidas e tooltip. Um sprite `collar-<id>` no sheet de icones substitui o desenho sem mexer
nas telas. Nome e texto vem de data/collars.json (via `content.collars`)."""
from __future__ import annotations

import pygame

from ui import font, sprites
from ui.theme import C, COLLAR_COLOR, H, W

SIZE = 16
TILE = 22                      # azulejo com moldura na fileira (escala 1)

# "#" cor da coleira, "o" contorno, "+" brilho
_ART = {
    "guizo": ("................", "......oooo......", ".....o....o.....", "......o..o......",
              "....oooooooo....", "...o##++####o...", "..o##+#######o..", "..o##########o..",
              "..o##########o..", ".oooooooooooooo.", ".o############o.", "..ooooo##ooooo..",
              "......o##o......", ".......oo.......", "................", "................"),
    "tachinhas": ("................", "................", "...o....o....o..", "..o+o..o+o..o+o.",
                  "..o+o..o+o..o+o.", ".o+++oo+++oo+++o", ".o+++oo+++oo+++o", "oooooooooooooooo",
                  "o##############o", "o##############o", "o##o###o###o###o", "o##############o",
                  "oooooooooooooooo", "................", "................", "................"),
    "plaquinha-de-prata": ("................", "......oooo......", ".....o....o.....", ".....o....o.....",
                           "...oooooooooo...", "..o++########o..", ".o++##oooo####o.", ".o+###o##o####o.",
                           ".o##ooo##ooo##o.", ".o##o######o##o.", ".o##ooo##ooo##o.", ".o####o##o####o.",
                           "..o###oooo###o..", "...o########o...", "....oooooooo....", "................"),
    "lacinho": ("................", "................", ".ooo........ooo.", "o+##o......o##+o",
                "o+###o....o###+o", "o####ooooo#####o", "o#####o++o#####o", "o#####o##o#####o",
                "o####ooooo#####o", "o###o.o##o..o##o", "o##o.o#oo#o..o#o", ".oo..o#o.o#o..o.",
                "....o##o.o##o...", "....ooo...ooo...", "................", "................"),
    "cone-da-vergonha": ("................", "oooooooooooooooo", "o++###########+o", ".o++##########o.",
                         ".o+###########o.", "..o+#########o..", "..o+#########o..", "...o+#######o...",
                         "...o+#######o...", "....o+#####o....", "....o+#####o....", ".....o+###o.....",
                         ".....o+###o.....", "......ooooo.....", "................", "................"),
    "antipulgas": ("................", ".......oo.......", "......o##o......", "......o##o......",
                   ".....o+###o.....", "....o++####o....", "...o++######o...", "..o++#######+o..",
                   "..o+##o##o###o..", ".o+####oo#####o.", ".o+####oo#####o.", ".o+###o##o####o.",
                   "..o##########o..", "...o########o...", "....oooooooo....", "................"),
    "peitoral": ("................", ".oo..........oo.", "o##o........o##o", "o###o......o###o",
                 ".o###o....o###o.", "..o###oooo###o..", "...o###++###o...", "...oo######oo...",
                 "..oooooooooooo..", "..o##########o..", "..oooooooooooo..", "...o##o..o##o...",
                 "...o##o..o##o...", "...oooo..oooo...", "................", "................"),
    "coleira-neon": ("................", "....oooooooo....", "..oo########oo..", ".o###oooooo###o.",
                     "o##oo......oo##o", "o#o..........o#o", "o#o....++....o#o", "o##oo..++..oo##o",
                     ".o###oooooo###o.", "..oo########oo..", "....ooo##ooo....", "......o++o......",
                     "......o++o......", ".......oo.......", "................", "................"),
}

_cache: dict[tuple[str, int], pygame.Surface] = {}


def color(cid: str) -> tuple[int, int, int]:
    return COLLAR_COLOR.get(cid, C["warn"])


def _coded(cid: str) -> pygame.Surface:
    s = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    base = color(cid)
    light = tuple((c + 255) // 2 for c in base)
    pal = {"#": base, "o": C["dark"], "+": light}
    rows = _ART.get(cid)
    if rows is None:                                    # coleira nova sem desenho: aro simples
        pygame.draw.circle(s, base, (8, 8), 7, 3)
        return s
    for y, row in enumerate(rows):
        for x, ch in enumerate(row[:SIZE]):
            if ch in pal:
                s.set_at((x, y), pal[ch])
    return s


def icon(cid: str, scale: int = 1) -> pygame.Surface:
    key = (cid, scale)
    if key not in _cache:
        spr = sprites.get("icon", "collar-" + cid) or _coded(cid)
        if scale != 1:
            spr = pygame.transform.scale(spr, (spr.get_width() * scale, spr.get_height() * scale))
        _cache[key] = spr
    return _cache[key]


def strip_rects(ids, x: int, y: int, cols: int = 8, pitch: int = 26) -> list[tuple[pygame.Rect, str]]:
    """[(area, id)] da fileira/grade de coleiras possuidas."""
    return [(pygame.Rect(x + (i % cols) * pitch, y + (i // cols) * pitch, TILE, TILE), cid)
            for i, cid in enumerate(ids)]


def draw_strip(surf: pygame.Surface, ids, x: int, y: int, mouse, cols: int = 8,
               pitch: int = 26) -> tuple[str, pygame.Rect] | None:
    """Desenha as coleiras; devolve (id, area) sob o mouse para o `tip`."""
    hover = None
    for r, cid in strip_rects(ids, x, y, cols, pitch):
        hot = r.collidepoint(mouse)
        pygame.draw.rect(surf, (16, 18, 30), r, border_radius=5)
        pygame.draw.rect(surf, (255, 255, 255) if hot else color(cid), r, 1, border_radius=5)
        surf.blit(icon(cid), icon(cid).get_rect(center=r.center))
        if hot:
            hover = (cid, r)
    return hover


def name(content, cid: str) -> str:
    return content.collars.get(cid, {}).get("nome", cid)


def text(content, cid: str) -> str:
    return content.collars.get(cid, {}).get("texto", "")


def tip(surf: pygame.Surface, content, cid: str, anchor: pygame.Rect, width: int = 280) -> None:
    lines = font.wrap(text(content, cid), width - 24)
    h = 36 + 14 * len(lines)
    x = max(6, min(W - width - 6, anchor.centerx - width // 2))
    y = anchor.bottom + 6
    if y + h > H - 6:
        y = anchor.y - h - 6
    r = pygame.Rect(x, max(6, y), width, h)
    pygame.draw.rect(surf, (16, 18, 30), r, border_radius=6)
    pygame.draw.rect(surf, color(cid), r, 2, border_radius=6)
    surf.blit(icon(cid), (r.x + 12, r.y + 9))
    font.draw_box(surf, name(content, cid), r.x + 34, r.y + 12, color(cid), width - 46)
    for k, ln in enumerate(lines):
        font.draw(surf, ln, r.x + 12, r.y + 30 + 14 * k, C["text"])
