"""Desenho das telas da mini-run em 960x540 nativo (mapa, draft, fim, confirmacao)."""
from __future__ import annotations

import pygame

from core.run import node_reward
from core.types import Card
from ui import collar_icons as CI, font, layout_run as LR, mania as M, skin, sprites, text as T, widgets as Wd
from ui.render import UIState, draw_frame, gem, mix_c, pulse, text_fit
from ui.run_controller import RunController
from ui.theme import ART_BG, C, H, KEYWORD_LONG, NODE_COLOR, NODE_LONG, NODE_NAME, W
from ui.widgets import EDGE, WHITE, button, panel

DARK = C["dark"]
mix = mix_c


# ------------------------------------------------------------------ icones dos nos
def draw_node_icon(surf: pygame.Surface, tipo: str, cx: int, cy: int, col: tuple[int, int, int],
                   k: int = 2) -> None:
    if tipo in ("batalha", "elite"):
        pygame.draw.line(surf, col, (cx - 6 * k, cy - 6 * k), (cx + 6 * k, cy + 6 * k), 2 * k)
        pygame.draw.line(surf, col, (cx + 6 * k, cy - 6 * k), (cx - 6 * k, cy + 6 * k), 2 * k)
        if tipo == "elite":
            pygame.draw.circle(surf, col, (cx, cy), 10 * k, 2)
    elif tipo == "descanso":
        pygame.draw.circle(surf, col, (cx, cy), 7 * k)
        pygame.draw.circle(surf, C["slot"], (cx + 4 * k, cy - 3 * k), 6 * k)
    elif tipo == "chefe":
        pts = [(cx - 8 * k, cy + 6 * k), (cx - 8 * k, cy - 5 * k), (cx - 4 * k, cy), (cx, cy - 7 * k),
               (cx + 4 * k, cy), (cx + 8 * k, cy - 5 * k), (cx + 8 * k, cy + 6 * k)]
        pygame.draw.polygon(surf, col, pts)


def draw_check(surf: pygame.Surface, r: pygame.Rect, col, lost: bool = False) -> None:
    x, y = r.right - 24, r.y + 8
    if lost:
        pygame.draw.line(surf, col, (x, y), (x + 12, y + 12), 4)
        pygame.draw.line(surf, col, (x + 12, y), (x, y + 12), 4)
    else:
        pygame.draw.lines(surf, col, False, [(x, y + 7), (x + 4, y + 12), (x + 14, y)], 4)


# ------------------------------------------------------------------ mapa
def draw_connections(surf: pygame.Surface, rc: RunController) -> None:
    """Uma linha por ligacao do mapa sorteado (`run.edges()`); o caminho feito e o proximo
    passo vao por cima, mais fortes."""
    rects = dict(rc.node_rects())
    live = rc.reachable_ids()
    steps = set(zip(rc.visited, rc.visited[1:]))
    nexts = set(rc.available_ids())
    here = rc.visited[-1] if rc.visited else None
    lines = []
    for a, b in rc.run.edges():
        if (a, b) in steps:
            lines.append((3, C["text"], 4, a, b))
        elif a == here and b in nexts:
            lines.append((2, C["warn"], 3, a, b))
        elif a in live and b in live:
            lines.append((1, mix(C["dim"], C["bg"], 0.2), 2, a, b))
        else:
            lines.append((0, C["slot_edge"], 1, a, b))
    for _, col, w, a, b in sorted(lines, key=lambda ln: ln[0]):
        pygame.draw.line(surf, col, rects[a].midright, rects[b].midleft, w)


def node_word(rc: RunController, tipo: str, table: dict[str, str]) -> str:
    """Nome do tipo de no; na Estreia a chefe e a final do torneio."""
    if tipo == "chefe" and rc.run.stage == "estreia":
        return "Final" if table is NODE_LONG else "FINAL"
    return table[tipo]


def node_tip(rc: RunController, node: dict) -> list[tuple[str, tuple]]:
    tipo = node["tipo"]
    rw = node_reward(rc.content, tipo, rc.run.stage)
    lines: list[tuple[str, tuple]] = [(rc.node_title(node), C["text"]),
                                      (node_word(rc, tipo, NODE_LONG), NODE_COLOR[tipo])]
    e = rc.enemy_of(node)
    if e:
        lines.append((f"Deck do inimigo: {sum(d.get('qtd', 1) for d in e['deck'])} cartas", C["dim"]))
        if rw["drafts"]:
            n = rw["drafts"]
            what = "1 carta" if n == 1 else f"{n} escolhas"
            lines.append((f"Vença: {what} (1 de 3).", C["dim"]))
        if rw["coleiras"]:
            lines.append((f"E 1 coleira entre {rw['coleiras']}.", C["dim"]))
        if tipo == "chefe":
            lines.append(("Vença para encerrar a run.", C["dim"]))
        if rw["moedas"]:
            lines.append((f"Vale {rw['moedas']} moedas no fim da run.", C["dim"]))
    else:
        text = {"curar": f"curar {rc.rest_heal_amount()} HP", "remover": "remover 1 carta",
                "draft": f"carta (1 de {rc.rest_draft_count()})"}
        lines.append(("Escolha uma coisa:", C["dim"]))
        lines += [(text.get(o, o), C["dim"]) for o in rw["descanso"]]
    return lines


def draw_node(surf: pygame.Surface, rc: RunController, layer: int, node: dict, r: pygame.Rect,
              ui: UIState) -> None:
    st = rc.node_state(layer, node)
    tipo = node["tipo"]
    base = NODE_COLOR[tipo]
    fade = {"future": 0.3, "done": 0.55, "skipped": 0.72, "lost": 0.45,
            "available": 0.0, "current": 0.0}[st]
    col = mix(base, C["bg"], fade)
    fill = C["slot"] if st != "current" else mix(base, C["bg"], 0.65)
    pygame.draw.rect(surf, fill, r, border_radius=8)
    if st == "available":
        k = pulse(ui.t, 5.0)
        pygame.draw.rect(surf, mix(base, WHITE, 0.3 + 0.4 * k), r.inflate(8, 8), 2, border_radius=11)
        pygame.draw.rect(surf, base, r, 3, border_radius=8)
    elif st == "current":
        pygame.draw.rect(surf, WHITE, r.inflate(8, 8), 3, border_radius=11)
        pygame.draw.rect(surf, base, r, 3, border_radius=8)
    else:
        pygame.draw.rect(surf, col, r, 2, border_radius=8)
    draw_node_icon(surf, tipo, r.centerx, r.y + 18, col, 1)
    ink = mix(C["text"], C["bg"], fade)
    font.draw(surf, node_word(rc, tipo, NODE_NAME), r.centerx, r.y + 34, ink, 1, "center")
    pygame.draw.line(surf, mix(base, C["bg"], max(fade, 0.5)), (r.x + 10, r.y + 49), (r.right - 11, r.y + 49))
    for k, line in enumerate(rc.reward_lines(node)):
        text_fit(surf, line, r.centerx, r.y + 56 + 15 * k, mix(C["dim"], C["bg"], fade * 0.7), r.w - 6,
                 "center")
    if st == "done":
        draw_check(surf, r, C["good"])
    elif st == "lost":
        draw_check(surf, r, C["bad"], lost=True)


def draw_leader_hp(surf: pygame.Surface, rc: RunController) -> None:
    """HP do Lider que vai para o proximo duelo (vermelho com 25% ou menos, como no duelo)."""
    hp, top = rc.run.leader_hp, rc.run.leader_hp_max
    r = LR.leader_hp_rect()
    low = hp / top <= 0.25
    panel(surf, r, C["bad"] if low else EDGE)
    font.draw(surf, "HP LÍDER", r.x + 10, r.y + (r.h - font.CAP_H) // 2, C["dim"], 1)
    font.draw(surf, f"{hp}/{top}", r.right - 10, r.y + (r.h - font.CAP_H * 2) // 2,
              C["bad"] if low else C["text"], 2, "right")


def deck_text(rc: RunController) -> str:
    s = rc.deck_summary()
    return f"{rc.deck_summary_text()}  ({s['total']} cartas)"


def draw_map(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    r = rc.run
    Wd.title(surf, "ESTREIA" if r.stage == "estreia" else "MAPA DA RUN", 24, 16, C["text"], 2)
    if r.stage == "estreia":
        font.draw(surf, "Torneio do beco", 24, 46, C["dim"], 1)
    draw_leader_hp(surf, rc)
    draw_connections(surf, rc)
    hover: tuple[dict, pygame.Rect] | None = None
    rects = dict(rc.node_rects())
    for li, layer in enumerate(r.layers):
        for n in layer["nodes"]:
            nr = rects[n["id"]]
            draw_node(surf, rc, li, n, nr, ui)
            if nr.collidepoint(ui.mouse):
                hover = (n, nr)
    p = LR.map_info_rect()
    panel(surf, p)
    font.draw(surf, "DECK DA RUN", p.x + 14, p.y + 8, C["warn"], 1)
    font.draw(surf, f"Nós vencidos: {r.nodes_cleared}", p.right - 14, p.y + 8, C["text"], 1, "right")
    left_w = 440 if r.collars else p.w - 28
    text_fit(surf, deck_text(rc), p.x + 14, p.y + 32, C["text"], left_w, "left")
    font.draw(surf, font.fit(rc.hint(), left_w), p.x + 14, p.y + 58, C["dim"])
    collar = None
    if r.collars:
        font.draw(surf, "COLEIRAS", p.x + 480, p.y + 32, C["dim"], 1)
        collar = CI.draw_strip(surf, r.collars, p.x + 480, p.y + 52, ui.mouse, pitch=30)
    button(surf, LR.abandon_rect(), "ABANDONAR", ui.mouse, base=(110, 50, 60))
    if rc.quit_confirm:
        return
    if hover:
        draw_tip(surf, node_tip(rc, hover[0]), hover[1], NODE_COLOR[hover[0]["tipo"]])
    elif collar:
        CI.tip(surf, rc.content, *collar)


def draw_tip(surf: pygame.Surface, lines: list[tuple[str, tuple]], anchor: pygame.Rect,
             edge: tuple[int, int, int]) -> None:
    sc = 1
    w = min(520, max(font.width(t, sc) for t, _ in lines) + 28)
    h = 20 + 18 * len(lines)
    x = max(4, min(W - w - 4, anchor.centerx - w // 2))      # centrado no no, abaixo (ou acima)
    y = anchor.bottom + 10
    if y + h > LR.map_info_rect().y - 4:
        y = max(4, anchor.y - h - 10)
    tr = pygame.Rect(x, y, w, h)
    if not skin.nine(surf, "tooltip", tr):
        pygame.draw.rect(surf, (16, 18, 30), tr, border_radius=6)
        pygame.draw.rect(surf, edge, tr, 2, border_radius=6)
    for k, (t, c) in enumerate(lines):
        font.draw_box(surf, t, tr.x + 14, tr.y + 10 + k * 18, c, w - 24, scale=sc)


# ------------------------------------------------------------------ draft
def draw_draft_card(surf: pygame.Surface, rc: RunController, r: pygame.Rect, card: Card,
                    selected: bool, hot: bool) -> None:
    special = card.kind == "special"
    main = C["special"] if special else C["effect"]
    pygame.draw.rect(surf, C["special_bg"] if special else C["effect_bg"], r, border_radius=8)
    head = pygame.Rect(r.x + 2, r.y + 2, r.w - 4, 32)
    pygame.draw.rect(surf, main, head, border_top_left_radius=7, border_top_right_radius=7)
    text_fit(surf, card.name, head.centerx, head.centery - font.CAP_H // 2, DARK, head.w - 16, "center")
    font.draw(surf, "ESPÍRITO" if special else "CARTA DE EFEITO", r.x + 12, r.y + 48, main, 1)
    gem(surf, r.right - 28, r.y + 54, C["cost"], str(card.cost))
    art = pygame.Rect(r.x + 8, r.y + 74, r.w - 16, 100)
    pygame.draw.rect(surf, ART_BG["special" if special else "effect"], art)
    spr = sprites.get("special" if special else "effect", card.ref)
    if spr is not None:
        surf.blit(spr, spr.get_rect(center=art.center))
    else:
        font.draw(surf, "?", art.centerx, art.centery - 10, main, 2, "center")
    y = art.bottom + 8
    x, w = r.x + 12, r.w - 24
    if special:
        cx = Wd.stat_pill(surf, x, y, C["atk"], "ATK", str(card.atk), 62).right + 6
        Wd.stat_pill(surf, cx, y, C["hp"], "HP", str(card.hp), 62)
        y += 28
        if card.keywords:
            y = Wd.keyword_row(surf, x, y, r.right - 10,
                               [(k, KEYWORD_LONG.get(k, k.upper())) for k in card.keywords], 1) + 6
        else:
            y += 2
        sents = T.card_sentences(card)
        if sents:
            font.draw(surf, "Ao entrar:", x, y, C["special"], 1)
            y += 18
    else:
        y += 2
        sents = T.card_sentences(card)
    for sn in sents:
        y = Wd.wrap_lines(surf, sn, x, y, w, C["text"], 1, 3, 14)
    if card.text and y < r.bottom - 40:
        y += 2
        lines = font.wrap('"' + card.text + '"', w, 1)
        floor = r.bottom - (24 if rc.draft_owned(card.ref) else 4)   # onde o texto precisa parar
        step = 14 if y + 14 * len(lines) - 4 <= floor else 12
        for ln in lines:
            font.draw_box(surf, ln, x, y, C["dim"], w)
            y += step
    owned = rc.draft_owned(card.ref)
    if owned:
        font.draw(surf, f"Já no deck: {owned}", x, r.bottom - 22, C["warn"], 1)
    if selected:
        pygame.draw.rect(surf, WHITE, r.inflate(10, 10), 3, border_radius=11)
    pygame.draw.rect(surf, main, r, 2, border_radius=8)
    if hot and not selected:
        pygame.draw.rect(surf, WHITE, r, 2, border_radius=8)


def draw_list(surf: pygame.Surface, label: str, items: list[tuple[str, int]], x: int, y: int,
              w: int, col, max_lines: int) -> int:
    """Rotulo + itens separados por virgula, quebrando linhas. Devolve o proximo y."""
    txt = ", ".join(f"{n}x {nome}" if n > 1 else nome for nome, n in items) or "nenhuma ainda"
    lines = font.wrap(f"{label}: {txt}", w)
    for k, ln in enumerate(lines[:max_lines]):
        if k == max_lines - 1 and len(lines) > max_lines:
            ln = font.fit(ln + " ...", w)
        font.draw(surf, ln, x, y, col)
        y += 14
    return y


def draw_deck_panel(surf: pygame.Surface, rc: RunController) -> None:
    p = LR.draft_deck_rect(rc.screen == "draft" and rc.run.can_skip_draft)
    panel(surf, p)
    s = rc.deck_summary()
    font.draw(surf, f"SEU DECK: {s['cats']} gatos + {s['cards']} carta{'' if s['cards'] == 1 else 's'}",
              p.x + 12, p.y + 7, C["warn"], 1)
    if rc.screen == "draft":
        font.draw(surf, "ESC: desmarcar", p.right - 12, p.y + 7, C["dim"], 1, "right")
    y = draw_list(surf, "Efeitos", rc.deck_counts(False), p.x + 12, p.y + 25, p.w - 24, C["effect"], 2)
    draw_list(surf, "Espíritos", rc.deck_counts(True), p.x + 12, y + 1, p.w - 24, C["special"], 2)


def draw_draft(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    descanso = rc.draft_from == "descanso"
    col = NODE_COLOR["descanso"] if descanso else C["good"]
    Wd.title(surf, rc.draft_title(), W // 2, 14, col, 2, "center")
    font.draw_box(surf, rc.draft_subtitle(), W // 2, 52, C["dim"], W - 60, align="center")
    cards = rc.draft_cards()
    n = len(cards)
    for i, card in enumerate(cards):
        r = LR.draft_card_rect(i, n)
        sel = rc.draft_sel == i
        draw_draft_card(surf, rc, r, card, sel, r.collidepoint(ui.mouse))
        pr = LR.draft_pick_rect(i, n)
        if sel:
            button(surf, pr, "ESCOLHER", ui.mouse)
        else:
            font.draw(surf, "clique para selecionar", pr.centerx, pr.centery - font.CAP_H // 2, C["dim"], 1, "center")
    draw_deck_panel(surf, rc)
    if rc.run.can_skip_draft:
        button(surf, LR.draft_skip_rect(), "PULAR", ui.mouse, base=(96, 104, 136))
    draw_leader_hp(surf, rc)
    draw_owned_collars(surf, rc, ui)


def draw_owned_collars(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    """Coleiras possuidas no canto superior esquerdo (draft, descanso, escolha de coleira)."""
    hover = CI.draw_strip(surf, rc.run.collars, 12, 16, ui.mouse)
    if hover:
        CI.tip(surf, rc.content, *hover)


# ------------------------------------------------------------------ coleira
def draw_collar_card(surf: pygame.Surface, rc: RunController, r: pygame.Rect, cid: str,
                     selected: bool, hot: bool) -> None:
    main = CI.color(cid)
    pygame.draw.rect(surf, C["panel"], r, border_radius=8)
    head = pygame.Rect(r.x + 2, r.y + 2, r.w - 4, 32)
    pygame.draw.rect(surf, main, head, border_top_left_radius=7, border_top_right_radius=7)
    text_fit(surf, CI.name(rc.content, cid), head.centerx, head.centery - font.CAP_H // 2, DARK,
             head.w - 16, "center")
    art = pygame.Rect(r.x + 8, r.y + 48, r.w - 16, 140)
    pygame.draw.rect(surf, C["dark"], art, border_radius=6)
    big = CI.icon(cid, 6)
    surf.blit(big, big.get_rect(center=art.center))
    Wd.wrap_lines(surf, CI.text(rc.content, cid), r.x + 16, art.bottom + 20, r.w - 32, C["text"], 1, 5, 18)
    font.draw(surf, "Vale até o fim da run.", r.centerx, r.bottom - 26, C["dim"], 1, "center")
    if selected:
        pygame.draw.rect(surf, WHITE, r.inflate(10, 10), 3, border_radius=11)
    pygame.draw.rect(surf, WHITE if hot and not selected else main, r, 2, border_radius=8)


def draw_collar(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    Wd.title(surf, "COLEIRA DA ELITE", W // 2, 14, NODE_COLOR["elite"], 2, "center")
    font.draw(surf, rc.collar_title(), W // 2, 52, C["dim"], 1, "center")
    options = rc.run.collar_options
    n = len(options)
    for i, cid in enumerate(options):
        r = LR.draft_card_rect(i, n)
        sel = rc.collar_sel == i
        draw_collar_card(surf, rc, r, cid, sel, r.collidepoint(ui.mouse))
        pr = LR.draft_pick_rect(i, n)
        if sel:
            button(surf, pr, "ESCOLHER", ui.mouse)
        else:
            font.draw(surf, "clique para selecionar", pr.centerx, pr.centery - font.CAP_H // 2, C["dim"], 1, "center")
    draw_deck_panel(surf, rc)
    draw_leader_hp(surf, rc)
    draw_owned_collars(surf, rc, ui)


# ------------------------------------------------------------------ descanso
REST_TEXT = {"curar": "CURAR", "remover": "REMOVER", "draft": "DRAFT"}


def rest_lines(rc: RunController, option: str) -> list[str]:
    if option == "curar":
        full = rc.run.leader_hp >= rc.run.leader_hp_max
        return [f"O Líder recupera até {rc.rest_heal_amount()} HP."] + \
               (["O HP já está cheio: não cura nada."] if full else [])
    if option == "remover":
        return ["Tira 1 carta do deck pelo resto da run."]
    return [f"Escolha 1 carta entre {rc.rest_draft_count()} para o deck."]


def draw_rest_choices(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    col = NODE_COLOR["descanso"]
    Wd.title(surf, "DESCANSO", W // 2, 14, col, 2, "center")
    font.draw(surf, "Escolha uma das três.", W // 2, 56, C["dim"], 1, "center")
    n = len(rc.rest_choices)
    for i, opt in enumerate(rc.rest_choices):
        r = LR.rest_card_rect(i, n)
        reason = rc.rest_reason(opt)
        panel(surf, r, EDGE if reason else col)
        text_fit(surf, REST_TEXT[opt], r.centerx, r.y + 18, C["dim"] if reason else col,
                 r.w - 20, "center", top=2)
        y = r.y + 76
        for line in rest_lines(rc, opt):
            y = Wd.wrap_lines(surf, line, r.x + 16, y, r.w - 32,
                              C["dim"] if reason else C["text"], 1, 4, 16) + 8
        br = LR.rest_button_rect(i, n)
        if reason:
            Wd.wrap_lines(surf, reason, r.x + 16, br.y - 48, r.w - 32, C["warn"], 1, 3, 14)
        button(surf, br, "INDISPONÍVEL" if reason else "ESCOLHER", ui.mouse, enabled=not reason)
    draw_deck_panel(surf, rc)
    draw_leader_hp(surf, rc)
    draw_owned_collars(surf, rc, ui)


def draw_rest_remove(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    Wd.title(surf, "REMOVER 1 CARTA", W // 2, 14, NODE_COLOR["descanso"], 2, "center")
    items = rc.removable_cards()
    font.draw(surf, f"Deck: {rc.run.deck_size()} cartas. Marque a que vai sair.", W // 2, 52,
              C["dim"], 1, "center")
    picked: tuple[Card, int] | None = None
    for i, (ref, card, copies) in enumerate(items):
        r = LR.remove_item_rect(i, len(items))
        main = {"special": C["special"], "effect": C["effect"]}.get(card.kind, C["player"])
        sel = rc.remove_sel == ref
        pygame.draw.rect(surf, mix(main, C["bg"], 0.6 if sel else 0.85), r, border_radius=6)
        pygame.draw.rect(surf, WHITE if sel or r.collidepoint(ui.mouse) else main, r,
                         3 if sel else 1, border_radius=6)
        top = r.y + max(2, (r.h - 2 * font.CAP_H - 6) // 2)
        name = f"{card.name} x{copies}" if copies > 1 else card.name
        font.draw_box(surf, name, r.x + 8, top, C["text"], r.w - 16)
        stats = f"Custo {card.cost}" + ("" if card.kind == "effect" else f"  ATK {card.atk}  HP {card.hp}")
        font.draw_box(surf, stats, r.x + 8, top + font.CAP_H + 6, C["dim"], r.w - (34 if card.mania else 16))
        if card.mania:
            M.draw_icon(surf, card.mania, (r.right - 14, top + font.CAP_H + 11))
        if sel:
            picked = (card, copies)
    p = LR.remove_info_rect()
    panel(surf, p)
    if picked is None:
        font.draw(surf, "Nenhuma carta marcada.", p.x + 14, p.y + (p.h - font.CAP_H) // 2, C["dim"], 1)
    else:
        card, copies = picked
        head = f"Sai do deck: {card.name}" + (f" (1 de {copies} cópias)" if copies > 1 else "")
        font.draw_box(surf, head, p.x + 14, p.y + 8, C["warn"], p.w - 28)
        info = [KEYWORD_LONG.get(k, k.upper()) for k in card.keywords] + T.card_sentences(card)
        if card.mania:
            info.append(f"{M.name(rc.content, card.mania)}: {M.text(rc.content, card.mania)}")
        if info:
            Wd.wrap_lines(surf, " · ".join(info), p.x + 14, p.y + 28, p.w - 28, C["text"], 1, 2, 16)
    for name, r in LR.remove_buttons().items():
        if name == "rest_remove":
            button(surf, r, "REMOVER (ENTER)", ui.mouse, enabled=picked is not None, base=(150, 60, 60))
        else:
            button(surf, r, "VOLTAR (ESC)", ui.mouse)
    draw_leader_hp(surf, rc)
    draw_owned_collars(surf, rc, ui)


# ------------------------------------------------------------------ fim da run
def draw_finished(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    win = rc.run.result == "vitoria"
    col = C["good"] if win else C["bad"]
    Wd.title(surf, "RUN COMPLETA!" if win else "FIM DA RUN", W // 2, 16, col, 3, "center")
    if win:
        sub = f"Você derrotou {rc.end_line[0]}." if rc.end_line else "Você chegou ao fim do mapa."
    else:
        sub = "Você abandonou a run." if rc.abandoned else "Você foi derrotado."
    font.draw(surf, font.fit(sub, W - 40), W // 2, 70, C["dim"], 1, "center")
    left = pygame.Rect(12, 108, 462, 196)
    right = pygame.Rect(486, 108, 462, 196)
    for box in (left, right):
        panel(surf, box)
    font.draw(surf, f"NÓS VENCIDOS: {rc.run.nodes_cleared}", left.x + 14, left.y + 10, C["warn"], 1)
    y = left.y + 34
    for txt, st in rc.path_lines()[:8]:
        mark = {"done": ("OK", C["good"]), "lost": ("X", C["bad"])}.get(st, ("-", C["dim"]))
        font.draw(surf, mark[0], left.x + 14, y, mark[1], 1)
        font.draw(surf, font.fit(txt, left.w - 70), left.x + 54, y, C["text"], 1)
        y += 20
    s = rc.deck_summary()
    font.draw(surf, f"CARTAS DA RUN: {s['cards']}", right.x + 14, right.y + 10, C["warn"], 1)
    y = right.y + 34
    items = [(nm, n, C["effect"]) for nm, n in rc.deck_counts(False)] + \
            [(nm, n, C["special"]) for nm, n in rc.deck_counts(True)]
    if not items:
        font.draw(surf, "Nenhuma carta.", right.x + 14, y, C["dim"], 1)
    for k, (nm, n, c) in enumerate(items):
        if k >= 7:
            font.draw(surf, f"... e mais {len(items) - 7}", right.x + 14, y, C["dim"], 1)
            break
        font.draw(surf, font.fit(f"{n}x {nm}" if n > 1 else nm, right.w - 28), right.x + 14, y, c, 1)
        y += 20
    q = pygame.Rect(12, 314, W - 24, 150)
    panel(surf, q)
    if rc.end_line:
        who, line = rc.end_line
        Wd.leader_art(surf, rc.end_leader_id, pygame.Rect(q.x + 10, q.y + 10, 130, 130), C["enemy"])
        font.draw(surf, who, q.x + 160, q.y + 14, C["enemy"], 1)
        Wd.wrap_lines(surf, '"' + line + '"', q.x + 160, q.y + 38, q.w - 180, C["text"], 1, 6, 16)
    else:
        Wd.leader_art(surf, "heroi", pygame.Rect(q.x + 10, q.y + 10, 130, 130), C["player"])
    for name, r in LR.end_buttons().items():
        button(surf, r, "NOVA RUN (ENTER)" if name == "new_run" else "SAIR (ESC)", ui.mouse,
               base=None if name == "new_run" else (110, 50, 60))


# ------------------------------------------------------------------ overlays
def draw_quit_confirm(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    p = LR.quit_panel()
    Wd.modal(surf, p, "ABANDONAR A RUN?")
    font.draw(surf, "Conta como derrota.", p.centerx, p.y + 80, C["dim"], 1, "center")
    for name, r in LR.quit_buttons().items():
        yes = name == "quit_yes"
        button(surf, r, "SIM, ABANDONAR" if yes else "CONTINUAR", ui.mouse,
               base=(150, 60, 60) if yes else C["button"])


# ------------------------------------------------------------------ quadro completo
def draw_run_frame(surf: pygame.Surface, rc: RunController, ui: UIState) -> None:
    """Quadro 960x540 nativo: duelo ou mapa/draft/fim, mais os overlays (abandonar, aviso)."""
    s = rc.screen
    if s == "duel" and rc.duel_ctrl is not None:
        draw_frame(surf, rc.duel_ctrl, ui)
    else:
        Wd.fill_background(surf)
        if s == "map":
            draw_map(surf, rc, ui)
        elif s == "draft":
            draw_draft(surf, rc, ui)
        elif s == "collar":
            draw_collar(surf, rc, ui)
        elif s == "rest":
            (draw_rest_remove if rc.removing else draw_rest_choices)(surf, rc, ui)
        else:
            draw_finished(surf, rc, ui)
    if rc.quit_confirm:
        draw_quit_confirm(surf, rc, ui)
    Wd.toast(surf, rc.toast)
