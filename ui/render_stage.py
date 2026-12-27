"""Desenho do palco (etapa A): plateia, rival grande, balao de fala, registro e texto de
sequencia. So desenha; o estado vem do Controller."""
from __future__ import annotations

import pygame

from ui import assets, font, icons, layout as L, sprites, stage
from ui.controller import Controller
from ui.render import DARK, border, log_rows, mix_c, outlined, pill, tint
from ui.theme import C

BALLOON_BG = (248, 240, 220)
BALLOON_INK = (40, 28, 36)
LINE = 14


def draw_crowd(surf: pygame.Surface, ctrl: Controller, ui) -> None:
    """Gatos no muro; no golpe forte trocam de pose e dao um pulinho."""
    reacting = ctrl.crowd_t > 0
    for i, (spr, x, y) in enumerate(assets.crowd(stage.scenario(ctrl.enemy_id), reacting)):
        hop = (int(ui.t * 10) + i) % 2 * 3 if reacting and not ctrl.reduce_effects else 0
        surf.blit(spr, (x, y - hop))


def _portrait(ctrl: Controller) -> pygame.Surface | None:
    """Busto do rival na expressao atual; rival sem arte de palco usa o retrato ampliado 2x."""
    if ctrl.rival is not None:
        art = assets.rival(ctrl.rival.get("retrato", ""), ctrl.expression())
        if art is not None:
            return art
    spr = sprites.get("leader128", ctrl.enemy_id or "inimigo")
    if spr is None:
        return None
    return pygame.transform.scale(spr, (spr.get_width() * 2, spr.get_height() * 2))


def draw_rival(surf: pygame.Surface, ctrl: Controller, ui) -> None:
    clip = L.rival_rect()
    art = _portrait(ctrl)
    old = surf.get_clip()
    surf.set_clip(clip)
    if art is None:                                   # sem arte nenhuma: silhueta
        body = pygame.Rect(clip.x + 34, clip.y + 110, 96, 150)
        pygame.draw.rect(surf, mix_c(C["enemy"], DARK, 0.6), body, border_radius=24)
        pygame.draw.circle(surf, mix_c(C["enemy"], DARK, 0.45), (body.centerx, clip.y + 70), 40)
    else:
        x, y = L.RIVAL_POS
        if art.get_width() != 200:                    # retrato ampliado: centrado e no pe da coluna
            x, y = clip.centerx - art.get_width() // 2, clip.bottom - art.get_height()
        surf.blit(art, (x, y))
    surf.set_clip(old)


def draw_balloon(surf: pygame.Surface, ctrl: Controller) -> None:
    b = ctrl.balloon
    if b is None:
        return
    area = L.balloon_rect()
    lines = font.wrap(b.text, area.w - 14)
    w = min(area.w, max(font.width(ln) for ln in lines) + 16)
    r = pygame.Rect(0, 0, w, len(lines) * LINE + 10)
    r.midtop = (area.centerx, area.y + 8)
    tail = [(r.centerx - 8, r.y + 1), (r.centerx + 2, r.y - 8), (r.centerx + 8, r.y + 1)]
    pygame.draw.rect(surf, DARK, r.inflate(4, 4), border_radius=10)
    pygame.draw.polygon(surf, DARK, [(tail[0][0] - 2, r.y), (tail[1][0], tail[1][1] - 2), (tail[2][0] + 2, r.y)])
    pygame.draw.rect(surf, BALLOON_BG, r, border_radius=8)
    pygame.draw.polygon(surf, BALLOON_BG, tail)
    for k, ln in enumerate(lines):
        font.draw_box(surf, ln, r.centerx, r.y + 6 + k * LINE, BALLOON_INK, r.w - 6, align="center")


def draw_log_button(surf: pygame.Surface, ctrl: Controller, ui) -> None:
    r = L.log_rect()
    hot = r.collidepoint(ui.mouse) or ctrl.log_open
    tint(surf, r, (10, 12, 22), 220 if hot else 180)
    border(surf, r, C["warn"] if hot else C["panel_edge"], 1)
    font.draw(surf, "REGISTRO [L]", r.centerx, r.centery - font.CAP_H // 2,
              C["text"] if hot else C["dim"], 1, "center")


def log_capacity() -> int:
    return (L.log_panel_rect().h - 52) // LINE


def draw_log_panel(surf: pygame.Surface, ctrl: Controller) -> None:
    """Registro aberto por cima do duelo."""
    if not ctrl.log_open:
        return
    r = L.log_panel_rect()
    pygame.draw.rect(surf, (16, 18, 32), r, border_radius=10)
    border(surf, r, C["warn"], 2)
    font.draw(surf, "REGISTRO", r.centerx, r.y + 10, C["warn"], 1, "center")
    rows = log_rows(ctrl, r.w - 32, log_capacity())
    for k, (ln, col, icon, indent) in enumerate(rows):
        y = r.y + 30 + k * LINE
        ico = icons.get(icon) if icon else None
        if ico is not None:
            surf.blit(ico, (r.x + 10, y - 3))
        x = r.x + 14 + (18 if indent else 0)
        font.draw_box(surf, ln, x, y, col, r.right - 8 - x)
    font.draw(surf, "Clique ou ESC para fechar", r.centerx, r.bottom - 18, C["dim"], 1, "center")


def draw_sequence(surf: pygame.Surface, ctrl: Controller) -> None:
    """"DUPLO!", "TRIPLO!" entre os campos, grande e passageiro."""
    if not ctrl.seq:
        return
    label, left = ctrl.seq
    age = ctrl.timing.texto_sequencia.duracao - left
    scale = 4 if age < 0.12 else 3
    y = L.CENTER_Y - font.CAP_H * scale // 2
    box = pygame.Rect(0, 0, font.width(label, scale) + 24, font.CAP_H * scale + 14)
    box.center = (L.field_rect("enemy").centerx, L.CENTER_Y)
    pill(surf, box, 170)
    outlined(surf, label, box.centerx, y, C["warn"], scale)
