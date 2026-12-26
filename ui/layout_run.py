"""Layout das telas da mini-run (mapa, draft, fim, confirmacao) em 960x540 e teste de clique."""
from __future__ import annotations

import pygame

from ui.theme import H, W

# ------------------------------------------------------------------ mapa
NODE_W, NODE_H = 96, 104            # 8 camadas lado a lado, ate 3 nos por camada
MAP_X0, MAP_X1 = 60, 900            # centros da primeira e da ultima camada
MAP_Y0, MAP_Y1 = 58, 434            # faixa vertical dos nos


def node_rect(layer: int, idx: int, n_in_layer: int, n_layers: int, compact: bool = False) -> pygame.Rect:
    """`compact` = mapa curto e centrado (a run diz qual torneio e)."""
    x0, x1 = (240, 720) if compact else (MAP_X0, MAP_X1)
    cx = (x0 + x1) // 2 if n_layers < 2 else x0 + (x1 - x0) * layer // (n_layers - 1)
    cy = MAP_Y0 + (MAP_Y1 - MAP_Y0) * (2 * idx + 1) // (2 * n_in_layer)
    r = pygame.Rect(0, 0, NODE_W, NODE_H)
    r.center = (cx, cy)
    return r


def map_info_rect() -> pygame.Rect:
    return pygame.Rect(12, 440, 730, 88)


def abandon_rect() -> pygame.Rect:
    return pygame.Rect(W - 200, 462, 188, 48)


def title_rect() -> pygame.Rect:
    return pygame.Rect(12, 8, W - 24, 44)


# ------------------------------------------------------------------ draft
DRAFT_W, DRAFT_H, DRAFT_PITCH = 272, 318, 288
DRAFT_Y = 76


def draft_card_rect(i: int, n: int) -> pygame.Rect:
    total = (n - 1) * DRAFT_PITCH + DRAFT_W
    return pygame.Rect((W - total) // 2 + i * DRAFT_PITCH, DRAFT_Y, DRAFT_W, DRAFT_H)


def draft_pick_rect(i: int, n: int) -> pygame.Rect:
    r = draft_card_rect(i, n)
    return pygame.Rect(r.x, r.bottom + 6, r.w, 38)


def draft_deck_rect(can_skip: bool = False) -> pygame.Rect:
    return pygame.Rect(12, 448, W - 24 - (SKIP_W + 8 if can_skip else 0), 82)


SKIP_W = 160


def draft_skip_rect() -> pygame.Rect:
    return pygame.Rect(W - 12 - SKIP_W, 466, SKIP_W, 48)


def leader_hp_rect() -> pygame.Rect:
    """HP do Lider entre duelos: canto superior direito do mapa, draft e descanso."""
    return pygame.Rect(W - 212, 8, 200, 40)


# ------------------------------------------------------------------ descanso
REST_Y, REST_H = 96, 300


def rest_card_rect(i: int, n: int) -> pygame.Rect:
    total = (n - 1) * DRAFT_PITCH + DRAFT_W
    return pygame.Rect((W - total) // 2 + i * DRAFT_PITCH, REST_Y, DRAFT_W, REST_H)


def rest_button_rect(i: int, n: int) -> pygame.Rect:
    r = rest_card_rect(i, n)
    return pygame.Rect(r.x + 16, r.bottom - 58, r.w - 32, 42)


REMOVE_COLS = 4
REMOVE_AREA = pygame.Rect(12, 76, W - 24, 328)


def remove_item_rect(i: int, n: int) -> pygame.Rect:
    """Celula i da grade de remocao; a altura encolhe para caber `n` cartas."""
    rows = max(1, -(-n // REMOVE_COLS))
    pitch = min(56, REMOVE_AREA.h // rows)
    w = (REMOVE_AREA.w - 8 * (REMOVE_COLS - 1)) // REMOVE_COLS
    return pygame.Rect(REMOVE_AREA.x + (i % REMOVE_COLS) * (w + 8),
                       REMOVE_AREA.y + (i // REMOVE_COLS) * pitch, w, pitch - 4)


def remove_info_rect() -> pygame.Rect:
    return pygame.Rect(12, 410, W - 24, 62)


def remove_buttons() -> dict[str, pygame.Rect]:
    return {"rest_remove": pygame.Rect(W // 2 - 280, 480, 270, 48),
            "rest_back": pygame.Rect(W // 2 + 10, 480, 270, 48)}


# ------------------------------------------------------------------ fim da run
def end_buttons() -> dict[str, pygame.Rect]:
    return {"new_run": pygame.Rect(W // 2 - 280, 474, 270, 48),
            "quit": pygame.Rect(W // 2 + 10, 474, 270, 48)}


# ------------------------------------------------------------------ confirmar abandono
def quit_panel() -> pygame.Rect:
    return pygame.Rect(W // 2 - 260, 170, 520, 200)


def quit_buttons() -> dict[str, pygame.Rect]:
    p = quit_panel()
    return {"quit_yes": pygame.Rect(p.x + 24, p.bottom - 66, 232, 46),
            "quit_no": pygame.Rect(p.right - 256, p.bottom - 66, 232, 46)}


def hit_test(pos: tuple[int, int], screen: str, *, nodes: list[tuple[str, pygame.Rect]] | None = None,
             n_draft: int = 0, selected: int | None = None, confirm: bool = False,
             finished: bool = False, can_skip: bool = False,
             rest_choices: tuple[str, ...] = (), rest_refs: list[str] | None = None,
             rest_selected: str | None = None) -> tuple | None:
    """Elemento sob `pos` nas telas da run (o duelo usa `layout.hit_test`).
    `rest_refs` nao-None = lista de remocao do descanso aberta."""
    if confirm:
        for name, r in quit_buttons().items():
            if r.collidepoint(pos):
                return (name,)
        return None
    if screen == "map":
        for node_id, r in nodes or []:
            if r.collidepoint(pos):
                return ("node", node_id)
        if abandon_rect().collidepoint(pos):
            return ("abandon",)
    elif screen == "draft":
        if selected is not None and 0 <= selected < n_draft and \
                draft_pick_rect(selected, n_draft).collidepoint(pos):
            return ("draft_pick", selected)
        for i in range(n_draft):
            if draft_card_rect(i, n_draft).collidepoint(pos):
                return ("draft_card", i)
        if can_skip and draft_skip_rect().collidepoint(pos):
            return ("draft_skip",)
    elif screen == "collar":
        if selected is not None and 0 <= selected < n_draft and \
                draft_pick_rect(selected, n_draft).collidepoint(pos):
            return ("collar_pick", selected)
        for i in range(n_draft):
            if draft_card_rect(i, n_draft).collidepoint(pos):
                return ("collar_card", i)
    elif screen == "rest" and rest_refs is None:
        for i, opt in enumerate(rest_choices):
            if rest_button_rect(i, len(rest_choices)).collidepoint(pos):
                return ("rest_opt", opt)
    elif screen == "rest":
        for name, r in remove_buttons().items():
            if r.collidepoint(pos) and (name == "rest_back" or rest_selected is not None):
                return (name,)
        for i, ref in enumerate(rest_refs):
            if remove_item_rect(i, len(rest_refs)).collidepoint(pos):
                return ("rest_ref", ref)
    elif screen == "finished" or finished:
        for name, r in end_buttons().items():
            if r.collidepoint(pos):
                return (name,)
    return None
