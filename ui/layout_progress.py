"""Layout das telas de progressao (torneio, progresso, aviso de marcos, caixa do tutorial)."""
from __future__ import annotations

import pygame

from ui.theme import H, W

STAGES = ("estreia", "liga")


# ------------------------------------------------------------------ escolha do torneio
def stage_card(i: int) -> pygame.Rect:
    return pygame.Rect(W // 2 - 420 + i * 432, 116, 408, 320)


def stage_button(i: int) -> pygame.Rect:
    c = stage_card(i)
    return pygame.Rect(c.x + 24, c.bottom - 68, c.w - 48, 48)


def stage_back() -> pygame.Rect:
    return pygame.Rect(W // 2 - 120, 472, 240, 40)


# ------------------------------------------------------------------ progresso
def hp_panel() -> pygame.Rect:
    return pygame.Rect(12, 60, 300, 424)


def buy_button() -> pygame.Rect:
    p = hp_panel()
    return pygame.Rect(p.x + 16, p.bottom - 62, p.w - 32, 46)


def milestone_row(i: int) -> pygame.Rect:
    return pygame.Rect(324, 60 + i * 72, W - 336, 68)


def progress_back() -> pygame.Rect:
    return pygame.Rect(W // 2 - 140, 494, 280, 38)


# ------------------------------------------------------------------ aviso de marcos
def notice_panel() -> pygame.Rect:
    return pygame.Rect(W // 2 - 340, 40, 680, 460)


def notice_buttons() -> dict[str, pygame.Rect]:
    p = notice_panel()
    return {"notice_ok": pygame.Rect(p.centerx - 260, p.bottom - 62, 250, 44),
            "notice_all": pygame.Rect(p.centerx + 10, p.bottom - 62, 250, 44)}


# ------------------------------------------------------------------ tutorial
def tutorial_rect(context: str) -> pygame.Rect:
    """Onde a caixa aparece em cada tela, sem tampar o que a frase pede para usar."""
    return {"map": pygame.Rect(170, H - 176, 620, 74),      # acima do resumo do deck
            "duel": pygame.Rect(170, 154, 620, 74),         # entre os campos
            "draft": pygame.Rect(12, 448, 766, 82),       # sobre o resumo do deck (PULAR do draft livre)
            "adocao": pygame.Rect(170, 6, 620, 74),
            "criatorio": pygame.Rect(170, 4, 620, 74)}[context]


def tutorial_buttons(context: str) -> dict[str, pygame.Rect]:
    r = tutorial_rect(context)
    return {"tut_ok": pygame.Rect(r.right - 142, r.y + 8, 132, 30),
            "tut_skip": pygame.Rect(r.right - 142, r.bottom - 34, 132, 26)}


def tutorial_hit(pos: tuple[int, int], context: str) -> tuple | None:
    for name, r in tutorial_buttons(context).items():
        if r.collidepoint(pos):
            return (name,)
    return ("tut_box",) if tutorial_rect(context).collidepoint(pos) else None


def hit_test(pos: tuple[int, int], mode: str) -> tuple | None:
    if mode == "torneio":
        for i, stage in enumerate(STAGES):
            if stage_button(i).collidepoint(pos):
                return ("stage", stage)
        return ("stage_back",) if stage_back().collidepoint(pos) else None
    if buy_button().collidepoint(pos):
        return ("buy_hp",)
    return ("progress_back",) if progress_back().collidepoint(pos) else None


def notice_hit(pos: tuple[int, int]) -> tuple | None:
    for name, r in notice_buttons().items():
        if r.collidepoint(pos):
            return (name,)
    return None
