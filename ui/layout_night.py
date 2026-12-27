"""Layout da Primeira Noite (960x540): beco, nome, truque, festa e painel do fim de duelo."""
from __future__ import annotations

import pygame

from ui.theme import W

# cena 1: faixa do beco entre duas tarjas pretas
ALLEY_BAND = pygame.Rect(0, 100, W, 280)
CAT_SIZE = 192                                        # sprite 96 ampliado 2x
CAT_POS = (500, 188)                                  # canto do gato parado (ao lado do jogador)
CAT_FROM = (200, 188)                                 # de onde ele pula (perto do Tonho)
ALLEY_RIVAL = (-6, 120)                               # busto 200x260 com os pes na faixa
ALLEY_BALLOON = pygame.Rect(150, 108, 300, 70)


def cat_rect() -> pygame.Rect:
    return pygame.Rect(*CAT_POS, CAT_SIZE, CAT_SIZE).inflate(-32, -32)


def name_field() -> pygame.Rect:
    return pygame.Rect(W // 2 - 150, 420, 300, 44)


def name_buttons() -> dict[str, pygame.Rect]:
    f = name_field()
    return {"night_reroll": pygame.Rect(f.x, f.bottom + 14, 144, 44),
            "night_name_ok": pygame.Rect(f.right - 144, f.bottom + 14, 144, 44)}


# cena 3: duas cartas grandes
def trick_card(i: int) -> pygame.Rect:
    return pygame.Rect(300 + i * 310, 116, 280, 330)


# cena 6
CUP = 96
CUP_HOME = (466, 436)                                 # centro da taca antes de arrastar
LAWN = pygame.Rect(44, 60, 396, 420)                  # o gramado grande do quintal


def cup_rect(center: tuple[int, int]) -> pygame.Rect:
    r = pygame.Rect(0, 0, CUP, CUP)
    r.center = center
    return r


# fim de um duelo da noite
def end_panel() -> pygame.Rect:
    return pygame.Rect(W // 2 - 180, 150, 360, 220)


def end_button() -> pygame.Rect:
    p = end_panel()
    return pygame.Rect(p.centerx - 120, p.bottom - 72, 240, 52)


# balao de instrucao (sem voz) no duelo: a esquerda da placa do seu Lider
def lesson_box() -> pygame.Rect:
    return pygame.Rect(166, 322, 200, 56)
