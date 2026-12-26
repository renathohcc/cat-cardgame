"""Layout do Criatorio e das Novidades do Criatorio em 960x540 e teste de clique."""
from __future__ import annotations

import pygame

from ui.theme import W

# ------------------------------------------------------------------ criatorio
ROWS = 5
ROW_H = 44
LIST_Y0 = 92
LIST_W = 302
LIST_X = {"M": 12, "F": 326}
PANEL_Y, PANEL_H = 314, 222
COUPLE_H = 56
COUPLES_VISIBLE = 3
KITTENS_VISIBLE = 4
KITTEN_H = 36


def list_header(side: str) -> pygame.Rect:
    return pygame.Rect(LIST_X[side], 60, LIST_W, 28)


def scroll_button(side: str, d: int) -> pygame.Rect:
    h = list_header(side)
    return pygame.Rect(h.right - 50 + (26 if d > 0 else 0), h.y + 3, 24, 22)


def row_rect(side: str, i: int) -> pygame.Rect:
    return pygame.Rect(LIST_X[side], LIST_Y0 + i * ROW_H, LIST_W, ROW_H - 2)


def breed_panel() -> pygame.Rect:
    return pygame.Rect(LIST_X["M"], PANEL_Y, LIST_W, PANEL_H)


def kitten_panel() -> pygame.Rect:
    return pygame.Rect(LIST_X["F"], PANEL_Y, LIST_W, PANEL_H)


def couple_rect(i: int) -> pygame.Rect:
    p = breed_panel()
    return pygame.Rect(p.x + 6, p.y + 32 + i * COUPLE_H, p.w - 12, COUPLE_H - 4)


def cancel_button(i: int) -> pygame.Rect:
    r = couple_rect(i)
    return pygame.Rect(r.right - 122, r.y + r.h - 28, 116, 24)


def side_panel() -> pygame.Rect:
    return pygame.Rect(640, 56, 308, 472)


def action_buttons() -> dict[str, pygame.Rect]:
    p = side_panel()
    return {"start": pygame.Rect(p.x + 10, p.bottom - 108, p.w - 20, 48),
            "back": pygame.Rect(p.x + 10, p.bottom - 52, p.w - 20, 40)}


def odds_panel() -> pygame.Rect:
    """Previa de chances: ocupa o lugar do painel de filhotes enquanto ha um casal escolhido."""
    return kitten_panel()


CHIP_H = 26


def ration_chip(i: int) -> pygame.Rect:
    p = side_panel()
    w = (p.w - 24 - 6) // 2
    return pygame.Rect(p.x + 12 + (i % 2) * (w + 6), p.y + 166 + (i // 2) * (CHIP_H + 4), w, CHIP_H)


CHOICES = ("father", "mother")          # de qual pai vem a mania (Racao Escolha)


def choice_chip(i: int) -> pygame.Rect:
    p = side_panel()
    return pygame.Rect(p.x + 12, p.y + 240 + i * (CHIP_H + 4), p.w - 24, CHIP_H)


def row_mania_rect(side: str, i: int) -> pygame.Rect:
    """Icone da mania na linha do gato (tooltip)."""
    r = row_rect(side, i)
    return pygame.Rect(r.right - 70, r.y + 2, 20, 18)


def couple_mania_rect(side: str) -> pygame.Rect:
    """Linha da mania na caixa do casal (tooltip)."""
    p = side_panel()
    colw = (p.w - 24 - 8) // 2
    x = p.x + 12 + ("M", "F").index(side) * (colw + 8)
    return pygame.Rect(x + 3, p.y + 30 + 93, colw - 6, 18)


def verdict_rect(with_choice: bool) -> pygame.Rect:
    p = side_panel()
    top = 304 if with_choice else 232
    return pygame.Rect(p.x + 12, p.y + top, p.w - 24, p.h - 112 - top - 6)


def breed_hit(pos: tuple[int, int], male_ids: list[str], female_ids: list[str],
              cancel_pairs: list[tuple[str, str]], ration_ids: list | None = None,
              choices: bool = False) -> tuple | None:
    for i, rid in enumerate(ration_ids or []):
        if ration_chip(i).collidepoint(pos):
            return ("ration", rid)
    if choices:
        for i, parent in enumerate(CHOICES):
            if choice_chip(i).collidepoint(pos):
                return ("choice", parent)
    for side, ids in (("M", male_ids), ("F", female_ids)):
        for i, cid in enumerate(ids):
            if row_rect(side, i).collidepoint(pos):
                return ("row", side, cid)
        for d in (-1, 1):
            if scroll_button(side, d).collidepoint(pos):
                return ("scroll", side, d)
    for i, (m, f) in enumerate(cancel_pairs):
        if cancel_button(i).collidepoint(pos):
            return ("cancel", m, f)
    for name, r in action_buttons().items():
        if r.collidepoint(pos):
            return (name,)
    return None


# ------------------------------------------------------------------ novidades
NEWS_ROWS_MAX = 3
NEWS_ROW_H = 58


def news_button() -> pygame.Rect:
    return pygame.Rect(W // 2 - 140, 480, 280, 46)


def news_hit(pos: tuple[int, int]) -> tuple | None:
    return ("news_continue",) if news_button().collidepoint(pos) else None
