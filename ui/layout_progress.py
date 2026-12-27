"""Layout das telas de progressao (torneio, progresso, aviso de marcos, caixa do tutorial)."""
from __future__ import annotations

import pygame

from ui.theme import W

STAGES = ("estreia", "liga")


# ------------------------------------------------------------------ escolha do torneio
def stage_card(i: int, n: int = 2) -> pygame.Rect:
    if n == 1:
        return pygame.Rect(W // 2 - 204, 116, 408, 320)
    return pygame.Rect(W // 2 - 420 + i * 432, 116, 408, 320)


def stage_button(i: int, n: int = 2) -> pygame.Rect:
    c = stage_card(i, n)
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
    """Onde a caixa aparece em cada tela: nunca sobre algo clicavel (no, carta, slot ou botao)."""
    return {"map": pygame.Rect(232, 8, 506, 84),            # entre o titulo e o HP, acima dos nos
            "duel": pygame.Rect(802, 224, 154, 165),        # coluna direita, entre o botao e o baralho
            "draft": pygame.Rect(12, 448, 766, 82),         # sobre o resumo do deck (PULAR livre)
            "adocao": pygame.Rect(170, 6, 620, 74),         # acima das cartas
            "criatorio": pygame.Rect(170, 3, 620, 53)}[context]   # acima das listas


def tutorial_buttons(context: str) -> dict[str, pygame.Rect]:
    r = tutorial_rect(context)
    if context == "duel":                                   # caixa estreita: botoes embaixo
        return {"tut_ok": pygame.Rect(r.x + 9, r.bottom - 48, r.w - 18, 23),
                "tut_skip": pygame.Rect(r.x + 9, r.bottom - 23, r.w - 18, 20)}
    if context == "criatorio":                              # caixa baixa: botoes lado a lado
        return {"tut_ok": pygame.Rect(r.right - 260, r.y + 11, 108, 31),
                "tut_skip": pygame.Rect(r.right - 144, r.y + 11, 136, 31)}
    return {"tut_ok": pygame.Rect(r.right - 142, r.y + 8, 132, 30),
            "tut_skip": pygame.Rect(r.right - 142, r.bottom - 34, 132, 26)}


def tutorial_text_rect(context: str) -> pygame.Rect:
    r = tutorial_rect(context)
    ok = tutorial_buttons(context)["tut_ok"]
    if context == "duel":
        return pygame.Rect(r.x + 8, r.y + 8, r.w - 16, ok.y - r.y - 14)
    return pygame.Rect(r.x + 16, r.y + 5, ok.x - r.x - 26, r.h - 10)


def tutorial_hit(pos: tuple[int, int], context: str) -> tuple | None:
    for name, r in tutorial_buttons(context).items():
        if r.collidepoint(pos):
            return (name,)
    return ("tut_box",) if tutorial_rect(context).collidepoint(pos) else None


def hit_test(pos: tuple[int, int], mode: str, stages: tuple[str, ...] = STAGES) -> tuple | None:
    if mode == "torneio":
        for i, stage in enumerate(stages):
            if stage_button(i, len(stages)).collidepoint(pos):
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
