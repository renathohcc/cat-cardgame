"""Desenho da Primeira Noite. So desenha: o estado vem do NightController."""
from __future__ import annotations

import pygame

from ui import assets, font, layout as L, layout_night as LN, pen_sprites, render_stage, sprites
from ui import text as T
from ui.night_controller import NightController
from ui.render import DARK, UIState, board_surface, border, draw_frame, mix_c, outlined, pulse, tint
from ui.theme import C, H, W
from ui.widgets import button

WHITE = (255, 255, 255)


def note(surf: pygame.Surface, txt: str, area: pygame.Rect) -> None:
    """Balao de instrucao (sem voz): escuro com borda amarela, diferente do balao de fala."""
    lines = font.wrap(txt, area.w - 16)
    w = min(area.w, max(font.width(ln) for ln in lines) + 24)
    r = pygame.Rect(0, 0, w, len(lines) * 16 + 14)
    r.center = area.center
    pygame.draw.rect(surf, (20, 24, 44), r, border_radius=8)
    pygame.draw.rect(surf, C["warn"], r, 3, border_radius=8)
    for k, ln in enumerate(lines):
        font.draw(surf, ln, r.centerx, r.y + 9 + k * 16, WHITE, 1, "center")


def pointer(surf: pygame.Surface, t: float, src: tuple[int, int],
            dst: tuple[int, int] | None = None) -> None:
    """Mao mostrando um clique (so `src`) ou um arrasto de `src` ate `dst`, em laco."""
    if dst is None:
        k = t % 1.0
        pose, pos = ("mao_solta" if k < 0.5 else "mao_aperta"), src
    else:
        k = t % 1.8
        if k < 0.3:
            pose, pos = "mao_solta", src
        elif k < 0.5:
            pose, pos = "mao_aperta", src
        else:
            m = min(1.0, (k - 0.5) / 1.0)
            m = m * m * (3 - 2 * m)
            pose = "mao_segura"
            pos = (round(src[0] + (dst[0] - src[0]) * m), round(src[1] + (dst[1] - src[1]) * m))
    img, tip = assets.pointer(pose)
    if img is None:
        pygame.draw.circle(surf, WHITE, pos, 12, 3)
    else:
        surf.blit(img, (pos[0] - tip[0], pos[1] - tip[1]))


def dim_except(surf: pygame.Surface, holes: list[pygame.Rect], alpha: int = 150) -> None:
    ov = pygame.Surface((W, H), pygame.SRCALPHA)
    ov.fill((4, 6, 14, alpha))
    for r in holes:
        ov.fill((0, 0, 0, 0), r)
    surf.blit(ov, (0, 0))


# ------------------------------------------------------------------ duelo
def _elem_rect(elem: tuple, n_hand: int) -> pygame.Rect:
    r = L.rect_of(elem, n_hand)
    if elem[0] == "leader":
        return r.union(L.leader_hp_rect(elem[1])).inflate(16, 8)
    if elem[0] == "hand":
        return pygame.Rect(r.x - 6, r.y - 18, r.w + 12, r.h + 24)
    return r.inflate(10, 10)


def draw_duel(surf: pygame.Surface, night: NightController, ui: UIState) -> None:
    c = night.duel
    draw_frame(surf, c, ui)
    lesson = c.shown_lesson()
    move = c.hint_move() if lesson and not c.log_open else None
    if move:
        src, dst = move
        n = len(c.shown.me.hand)
        src_r = _elem_rect(src, n)
        dst_r = _elem_rect(dst, n) if dst else None
        if c.nd.index == 0:
            holes = [src_r] + ([dst_r] if dst_r else [])
            if lesson["id"] == "energia":
                holes.append(L.energy_rect())
            dim_except(surf, holes)
            render_stage.draw_balloon(surf, c)          # a fala do rival continua clara
        for r in (src_r, dst_r):
            if r is not None:
                border(surf, r, mix_c(C["warn"], WHITE, pulse(ui.t)), 2)
        note(surf, lesson["fala"], LN.lesson_box())
        if not ui.drag:
            chosen = dst is not None and c.sel is not None       # ja clicou a origem: aponta o destino
            goal = dst_r.center if dst_r else None
            if src == ("pass",):                             # sem cobrir o texto do botao
                src_r = src_r.move(34, 20)
            if chosen:
                pointer(surf, ui.t, goal)
            else:
                pointer(surf, ui.t, src_r.center, goal)
    if night.final_button_visible():
        _draw_end(surf, night, ui)


def _draw_end(surf: pygame.Surface, night: NightController, ui: UIState) -> None:
    c = night.duel
    won = c.duel.winner == "player"
    tint(surf, pygame.Rect(0, 0, W, H), (6, 8, 16), 170)
    p = LN.end_panel()
    pygame.draw.rect(surf, C["panel"], p, border_radius=10)
    border(surf, p, C["good"] if won else C["bad"], 4)
    font.draw(surf, "VITÓRIA!" if won else "DERROTA", p.centerx, p.y + 40,
              C["good"] if won else C["bad"], 3, "center")
    bonus = night.revenge_bonus()
    if not won and bonus:
        font.draw(surf, f"+{bonus} de vida na revanche", p.centerx, p.y + 110, C["warn"], 1, "center")
    button(surf, LN.end_button(), "CONTINUAR" if won else "REVANCHE", ui.mouse, scale=2)
    render_stage.draw_balloon(surf, c)


# ------------------------------------------------------------------ beco (cenas 1 e 3)
_alley: pygame.Surface | None = None


def alley() -> pygame.Surface:
    """Faixa do beco sem as molduras do duelo, entre duas tarjas pretas."""
    global _alley
    if _alley is None:
        art = board_surface("beco")
        _alley = pygame.Surface((W, H))
        _alley.fill((8, 9, 16))
        _alley.blit(art, LN.ALLEY_BAND.topleft, LN.ALLEY_BAND)
        wall = art.subsurface(pygame.Rect(640, 318, 134, 62))          # cobre a placa do seu Lider
        _alley.blit(wall, (370, 318))
        _alley.blit(pygame.transform.flip(wall, True, False), (500, 318))
    return _alley


def _bust(surf: pygame.Surface, expression: str, pos: tuple[int, int]) -> None:
    art = assets.rival("rivals/tonho-sem-sorte", expression)
    if art is not None:
        surf.blit(art, pos)


def _cat_frame(night: NightController, frame: int | None) -> pygame.Surface | None:
    img = assets.jump(0 if frame is None else frame)
    return img or sprites.get("cat", night.cat().breed)


def _draw_alley(surf: pygame.Surface, night: NightController, ui: UIState) -> None:
    surf.blit(alley(), (0, 0))
    b = night.balloon
    _bust(surf, b.expression if b else "normal", LN.ALLEY_RIVAL)
    naming = night.scene == "name"
    if naming:
        frame, pos = 12, LN.CAT_POS
    else:
        frame, pos = night.jump_state()
    img = _cat_frame(night, frame)
    if img is not None and frame is not None:                   # antes do pulo o gato nao aparece
        surf.blit(pygame.transform.scale(img, (LN.CAT_SIZE, LN.CAT_SIZE)), pos)
    if b is not None and not naming:
        render_stage.balloon_at(surf, b, LN.ALLEY_BALLOON)
    if naming:
        _draw_name(surf, night, ui)
    elif night.landed:
        note(surf, night.texts.get("cena_1", ""), pygame.Rect(W // 2 - 220, 420, 440, 60))
        r = LN.cat_rect()
        pointer(surf, ui.t, (r.centerx + 30, r.centery + 20))


def _draw_name(surf: pygame.Surface, night: NightController, ui: UIState) -> None:
    font.draw(surf, "QUAL É O NOME DELE?", W // 2, 394, C["warn"], 1, "center")
    f = LN.name_field()
    pygame.draw.rect(surf, C["slot"], f, border_radius=6)
    border(surf, f, C["warn"], 2)
    caret = "_" if int(ui.t * 2) % 2 == 0 else " "
    w = font.width(night.name_text, 2)
    x = f.centerx - w // 2
    font.draw(surf, night.name_text, x, f.centery - font.CAP_H, WHITE, 2)
    font.draw(surf, caret, x + w + 2, f.centery - font.CAP_H, WHITE, 2)
    b = LN.name_buttons()
    button(surf, b["night_reroll"], "OUTRO", ui.mouse, base=C["card"])
    button(surf, b["night_name_ok"], "PRONTO", ui.mouse, enabled=bool(night.name_text.strip()))


def _effect_lines(card) -> list[str]:
    out = []
    for act in card.actions[:2]:
        head, target = T.action_short(act)
        out.append(head)
        if target:
            out.append(target)
    return out


def _draw_trick(surf: pygame.Surface, night: NightController, ui: UIState) -> None:
    surf.blit(alley(), (0, 0))
    tint(surf, pygame.Rect(0, 0, W, H), (6, 8, 16), 90)
    b = night.balloon
    _bust(surf, b.expression if b else "normal", LN.ALLEY_RIVAL)
    if b is not None:
        render_stage.balloon_at(surf, b, pygame.Rect(10, 396, 280, 80))
    note(surf, night.texts.get("cena_3", ""), pygame.Rect(300, 36, 590, 50))
    hovered = None
    for i, card in enumerate(night.tricks()):
        r = LN.trick_card(i)
        hot = r.collidepoint(ui.mouse)
        hovered = i if hot else hovered
        if hot:
            r = r.move(0, -8)
        pygame.draw.rect(surf, C["effect_bg"], r, border_radius=12)
        border(surf, r, WHITE if hot else C["effect"], 4 if hot else 3)
        font.draw(surf, card.name, r.centerx, r.y + 18, C["warn"], 1, "center")
        art = sprites.get("effect", card.ref)
        box = pygame.Rect(r.x + 40, r.y + 44, r.w - 80, 196)
        pygame.draw.rect(surf, C["dark"], box, border_radius=8)
        if art is not None:
            big = pygame.transform.scale(art, (art.get_width() * 2, art.get_height() * 2))
            surf.blit(big, big.get_rect(center=box.center))
        for k, ln in enumerate(_effect_lines(card)):
            font.draw(surf, ln, r.centerx, r.y + 256 + k * 26, WHITE, 2 if k == 0 else 1, "center")
    if hovered is None:                                    # a mao mostra o clique, uma carta por vez
        r = LN.trick_card(int(ui.t / 2) % 2)
        pointer(surf, ui.t, (r.centerx + 50, r.y + 180))


# ------------------------------------------------------------------ festa (cena 6)
_CONFETTI = ((255, 200, 64), (96, 200, 255), (255, 140, 200), (96, 230, 120), (255, 120, 120))


def _draw_party(surf: pygame.Surface, night: NightController, ui: UIState) -> None:
    art = pen_sprites.art()
    bg = art.background("amanhecer")
    if bg is None:
        surf.fill((70, 120, 70))
    else:
        surf.blit(bg, (0, 0))
    hop = abs((ui.t * 2.5) % 2 - 1)
    cat = _cat_frame(night, 0 if hop > 0.5 else 12)
    if cat is not None:                                    # o seu gato pula de alegria no gramado
        surf.blit(cat, (180, 190 - int(24 * hop)))
    for i, breed in enumerate(("siames", "persa", "maine-coon")):
        other = sprites.get("cat", breed)
        if other is not None:
            surf.blit(other, (60 + i * 130, 330 - int(14 * abs((ui.t * 2 + i * 0.6) % 2 - 1))))
    for i in range(60):                                    # confete (posicao fixa por indice)
        x = (i * 137 + int(ui.t * 14 * (i % 3 - 1))) % W
        y = (i * 71 + int(ui.t * (50 + i % 5 * 14))) % H
        pygame.draw.rect(surf, _CONFETTI[i % len(_CONFETTI)], (x, y, 5, 7))
    outlined(surf, "REI DO BECO!", W // 2, 16, C["warn"], 3)
    dropped = night.dropped_t is not None
    center = ui.mouse if night.cup_dragging else night.cup
    cup = assets.cup()
    r = LN.cup_rect(center)
    if not dropped:
        tint(surf, LN.LAWN, (255, 230, 120), 18 + int(30 * pulse(ui.t, 3)))
        border(surf, LN.LAWN, C["warn"], 2)
    if cup is None:
        pygame.draw.rect(surf, C["warn"], r.inflate(-30, -20), border_radius=8)
    else:
        surf.blit(cup, r.topleft)
    if night.cup_picked:
        border(surf, r, WHITE, 3)
    if dropped:
        return
    note(surf, night.texts.get("cena_6", ""), pygame.Rect(500, 470, 440, 50))
    if not night.cup_dragging:
        goal = LN.LAWN.center
        if night.cup_picked:
            pointer(surf, ui.t, goal)
        else:
            pointer(surf, ui.t, r.center, goal)


def draw_night(surf: pygame.Surface, night: NightController, ui: UIState) -> None:
    if night.scene == "duel":
        draw_duel(surf, night, ui)
    elif night.scene in ("alley", "name"):
        _draw_alley(surf, night, ui)
    elif night.scene == "trick":
        _draw_trick(surf, night, ui)
    else:
        _draw_party(surf, night, ui)
