"""Desenho do hub em 960x540 nativo: menu, colecao, adocao, resultado, renomear, doar.

Retangulos e texto, paleta em theme.py, pecas em widgets.py. Sem regra de jogo."""
from __future__ import annotations

import pygame

from ui import progress_view as PV, render_progress, text as T
from ui import font, layout_hub as LH, mania as M, sprites, timing as timing_mod, widgets as Wd
from ui.adoption_controller import AdoptionController
from ui.collection_controller import CollectionController
from ui.hub_controller import SHORT_RUN_TEXT, HubController
from ui.render import UIState, border, mix_c, pulse, text_fit, tint
from ui.render_run import draw_run_frame
from ui.theme import C, H, NATURE_COLOR, W
from ui.widgets import WHITE, button, panel

STATE_COLOR = {"deck": C["good"], "livre": C["dim"], "filhote": C["female"], "descanso": C["warn"],
               "breed": C["warn"]}
DANGER = (150, 60, 60)
SOFT = (196, 202, 222)               # nome padrao (sem apelido)
SEX_NAME = {"M": "Macho", "F": "Fêmea"}


def sex_color(sex: str):
    return C["male"] if sex == "M" else C["female"]


def sex_line(surf: pygame.Surface, x: int, y: int, sex: str, scale: int = 1) -> int:
    """Selo do sexo + nome por extenso. Devolve o x do fim."""
    Wd.sex_badge(surf, x + 10, y + font.CAP_H * scale // 2, sex)
    w = font.draw(surf, SEX_NAME[sex], x + 26, y, sex_color(sex), scale)
    return x + 26 + w


# ------------------------------------------------------------------ menu
def draw_menu(surf: pygame.Surface, hub: HubController, ui: UIState) -> None:
    Wd.title(surf, "CHAOSCATS", W // 2, 56, C["warn"], 4, "center")
    font.draw(surf, "card game roguelike de gatos", W // 2, 150, C["dim"], 1, "center")
    Wd.leader_art(surf, "heroi", pygame.Rect(96, 236, 160, 160), C["player"])
    Wd.leader_art(surf, "madame-fifi-pelucia", pygame.Rect(W - 256, 236, 160, 160), C["enemy"])
    for i, (key, label, enabled) in enumerate(hub.menu_labels()):
        r = LH.menu_button(i)
        hot_ok = enabled and not hub.confirm_new
        button(surf, r, label, ui.mouse if hot_ok else (-100, -100), enabled, scale=2,
               base=DANGER if key == "quit" else None)
    button(surf, LH.options_button(), "OPÇÕES", ui.mouse if not hub.confirm_new else (-100, -100), scale=2,
           base=C["card"])
    info = LH.menu_info_rect()
    if hub.load_error:
        Wd.panel(surf, info, C["bad"])
        font.draw(surf, "SAVE CORROMPIDO", info.centerx, info.y + 6, C["bad"], 1, "center")
        font.draw(surf, "Comece um novo jogo para recriar o save.", info.centerx, info.y + 26, C["text"], 1, "center")
        font.draw(surf, font.fit(hub.load_error, info.w - 20), info.centerx, info.y + 46, C["dim"], 1, "center")
    else:
        font.draw(surf, font.fit(hub.save_summary(), info.w - 20), W // 2, info.centery - font.CAP_H // 2,
                  C["dim"], 1, "center")
    font.draw(surf, "F11: tela cheia", W - 20, 18, C["slot_edge"], 1, "right")
    if hub.confirm_new:
        draw_confirm(surf, ui)
    Wd.toast(surf, hub.toast)


def draw_confirm(surf: pygame.Surface, ui: UIState) -> None:
    p = LH.confirm_panel()
    Wd.modal(surf, p, "SOBRESCREVER O SAVE?")
    font.draw(surf, "Os gatos e o deck atuais", p.centerx, p.y + 72, C["text"], 1, "center")
    font.draw(surf, "serão perdidos.", p.centerx, p.y + 96, C["text"], 1, "center")
    for name, r in LH.confirm_buttons().items():
        yes = name == "confirm_yes"
        button(surf, r, "SIM, NOVO JOGO" if yes else "CANCELAR", ui.mouse,
               base=DANGER if yes else C["card"])


# ------------------------------------------------------------------ colecao
def draw_header(surf: pygame.Surface, col: CollectionController, ui: UIState) -> None:
    Wd.title(surf, "COLEÇÃO", 20, 14, C["text"], 2)
    full = col.can_start
    Wd.title(surf, col.deck_text, 620, 14, C["good"] if full else C["warn"], 2, "right")
    font.draw(surf, f"MOEDAS {col.coins}", W - 24, 20, C["warn"], 1, "right")
    font.draw(surf, "ORDEM", 20, 70, C["dim"], 1)
    for i, key in enumerate(LH.SORT_KEYS):
        r = LH.sort_button(i)
        on = col.sort == key
        pygame.draw.rect(surf, C["button"] if on else (C["card"] if r.collidepoint(ui.mouse) else C["slot"]),
                         r, border_radius=4)
        pygame.draw.rect(surf, WHITE if on else C["panel_edge"], r, 2, border_radius=4)
        font.draw(surf, {"poder": "PODER", "raca": "RAÇA", "nome": "NOME"}[key], r.centerx,
                  r.centery - font.CAP_H // 2, WHITE if on else C["dim"], 1, "center")
    r = LH.filter_button()
    pygame.draw.rect(surf, C["card"] if r.collidepoint(ui.mouse) else C["slot"], r, border_radius=4)
    pygame.draw.rect(surf, C["warn"] if col.filter_breed else C["panel_edge"], r, 2, border_radius=4)
    text_fit(surf, col.filter_label(), r.centerx, r.centery - font.CAP_H // 2, C["warn"] if col.filter_breed else C["dim"],
             r.w - 12, "center")


def draw_column_labels(surf: pygame.Surface) -> None:
    x0, y = LH.LIST_X, 98
    for off, txt in ((LH.COL_NAME, "NOME"), (LH.COL_INFO, "RAÇA"),
                     (LH.COL_IV_ATK, "IV ATK"), (LH.COL_IV_HP, "IV HP"), (LH.COL_STATS, "ATK/HP"),
                     (LH.COL_STATE, "ESTADO")):
        font.draw(surf, txt, x0 + off, y, C["dim"])


def draw_row(surf: pygame.Surface, col: CollectionController, row, i: int, ui: UIState) -> None:
    r = LH.row_rect(i)
    cat, st = row.cat, row.stats
    in_deck = row.state == "deck"
    sel = col.selected == cat.id
    usable = row.state in ("deck", "livre")
    fill = (40, 72, 60) if in_deck else C["slot"]
    if r.collidepoint(ui.mouse) and not col.editing:
        fill = mix_c(fill, WHITE, 0.12)
    pygame.draw.rect(surf, fill, r, border_radius=4)
    pygame.draw.rect(surf, WHITE if sel else (C["good"] if in_deck else C["slot_edge"]), r,
                     2 if sel else 1, border_radius=4)
    cy = r.centery
    box = pygame.Rect(r.x + LH.COL_CHECK, cy - 8, 16, 16)
    pygame.draw.rect(surf, C["dark"], box, border_radius=3)
    pygame.draw.rect(surf, C["good"] if in_deck else C["panel_edge"], box, 2, border_radius=3)
    if in_deck:
        pygame.draw.lines(surf, C["good"], False, [(box.x + 3, cy), (box.x + 7, cy + 4), (box.x + 13, cy - 4)], 3)
    kit = cat.stage == "kitten"
    spr = sprites.get("cat", cat.breed, 24 if kit else 32)
    if spr is not None:
        surf.blit(spr, spr.get_rect(center=(r.x + LH.COL_SPRITE + 16, cy)))
    dim = not usable
    lines = font.box_lines(row.label, LH.NAME_W, 2)
    for k, ln in enumerate(lines):
        font.draw_box(surf, ln, r.x + LH.COL_NAME, cy - font.CAP_H // 2 if len(lines) == 1 else cy - 13 + k * 14,
                      C["dim"] if dim else (C["text"] if cat.name else SOFT), LH.NAME_W)
    Wd.sex_badge(surf, r.x + LH.COL_SEX + 8, cy, cat.sex)
    bcol = Wd.breed_color(cat.breed)
    font.draw_box(surf, row.breed, r.x + LH.COL_INFO, cy - 16,
                  mix_c(bcol, C["bg"], 0.4) if dim else bcol, LH.INFO_W)
    font.draw_box(surf, col.nature_name(cat), r.x + LH.COL_INFO, cy + 3,
                  NATURE_COLOR.get(cat.nature, C["text"]), LH.INFO_W)
    Wd.stars(surf, r.x + LH.COL_IV_ATK, cy - 5, cat.iv_atk, 2)
    Wd.stars(surf, r.x + LH.COL_IV_HP, cy - 5, cat.iv_hp, 2)
    x = r.x + LH.COL_STATS
    font.draw(surf, str(st.atk), x, cy - 16, C["atk"], 1)
    font.draw(surf, str(st.hp), x, cy + 3, C["hp"], 1)
    if cat.mania:
        M.draw_icon(surf, cat.mania, LH.row_mania_rect(i).center)
    font.draw_box(surf, col.state_text(row), r.x + LH.COL_STATE, cy - font.CAP_H // 2,
                  STATE_COLOR[row.state], LH.STATE_W)


def draw_detail(surf: pygame.Surface, col: CollectionController, ui: UIState,
                d: pygame.Rect | None = None, cat=None, close: bool = False) -> pygame.Rect | None:
    """Painel de detalhe do gato. `d`/`cat`/`close` servem a ficha do cercado."""
    d = d or LH.detail_panel()
    panel(surf, d)
    cat = cat or col.selected_cat()
    if cat is None:
        font.draw(surf, "Selecione um gato", d.centerx, d.y + 40, C["dim"], 1, "center")
        return None
    row = col.row_of(cat)
    x, y = d.x + 12, d.y + 10
    text_fit(surf, row.label, x, y, C["warn"] if cat.name else C["text"], d.w - 24 - (30 if close else 0), "left", top=2)
    y += 28
    art = pygame.Rect(x, y, 96, 96)
    Wd.cat_art(surf, cat.breed, art, kitten=cat.stage == "kitten")
    pygame.draw.rect(surf, Wd.breed_color(cat.breed), art, 2)
    tx, tw = art.right + 10, d.right - 12 - (art.right + 10)
    ty = y
    text_fit(surf, row.breed, tx, ty, Wd.breed_color(cat.breed), tw, "left")
    ty += 18
    Wd.sex_badge(surf, tx + 10, ty + 5, cat.sex)
    font.draw(surf, SEX_NAME[cat.sex], tx + 26, ty, sex_color(cat.sex), 1)
    ty += 18
    text_fit(surf, col.nature_name(cat), tx, ty, NATURE_COLOR.get(cat.nature, C["text"]), tw, "left")
    ty += 16
    Wd.wrap_lines(surf, col.nature_effect(cat), tx, ty, tw, C["dim"], 1, 1, 13)
    ty += 18
    Wd.wrap_lines(surf, col.state_long_text(row), tx, ty, tw, STATE_COLOR[row.state], 1, 2, 13)
    y = art.bottom + 10
    font.draw(surf, "IV ATK", x, y, C["atk"], 1)
    Wd.stars(surf, x + 82, y, cat.iv_atk, 2)
    font.draw(surf, f"{cat.iv_atk}/5", d.right - 12, y, C["dim"], 1, "right")
    y += 18
    font.draw(surf, "IV HP", x, y, C["hp"], 1)
    Wd.stars(surf, x + 82, y, cat.iv_hp, 2)
    font.draw(surf, f"{cat.iv_hp}/5", d.right - 12, y, C["dim"], 1, "right")
    y += 22
    st = row.stats
    cx = x
    for lab, fill, val in (("ATK", C["atk"], st.atk), ("HP", C["hp"], st.hp), ("CUSTO", C["cost"], st.cost)):
        cx = Wd.stat_pill(surf, cx, y, fill, lab, str(val), 82).right + 6
    y += 26
    mania_area = None                               # nome aqui; o texto abre com o mouse em cima
    if cat.mania:
        mania_area = M.label(surf, col.content, cat.mania, x, y + 2, d.w - 24)
        y += 20
    Wd.keyword_row(surf, x, y, d.right - 12, col.keyword_names(cat), 1)
    iy = LH.donate_button(d).y - 34            # linhagem e historico (ficha 10a)
    pygame.draw.line(surf, C["slot_edge"], (x, iy - 4), (d.right - 12, iy - 4))
    parents = font.box_lines(col.lineage_text(cat), d.w - 24, 2)
    for k, ln in enumerate(parents):
        font.draw_box(surf, ln, x, iy - 1 + k * 11, C["female"], d.w - 24)
    font.draw_box(surf, col.history_text(cat), x, iy - 1 + len(parents) * 11 + (5 if len(parents) == 1 else 0),
                  C["dim"], d.w - 24, 3 - len(parents), step=11)
    quiet = col.editing or col.confirm_donate
    m = (-100, -100) if quiet else ui.mouse
    button(surf, LH.rename_button(d), "RENOMEAR", m)
    button(surf, LH.donate_button(d), f"DOAR +{col.donate_value(cat)}", m, base=(120, 86, 28))
    return mania_area


def mania_hover(surf: pygame.Surface, content, items, mouse) -> None:
    """Tooltip da mania sob o mouse; `items` = [(area, id da mania | None)]."""
    for rect, mid in items:
        if mid and rect.collidepoint(mouse):
            M.tip(surf, content, mid, rect)
            return


def draw_collection(surf: pygame.Surface, col: CollectionController, ui: UIState) -> None:
    draw_header(surf, col, ui)
    draw_column_labels(surf)
    rows = col.visible_rows()
    for i, row in enumerate(rows):
        draw_row(surf, col, row, i, ui)
    if not rows:
        font.draw(surf, "Nenhum gato com esse filtro.", LH.LIST_X + LH.ROW_W // 2, LH.ROW_Y0 + 40,
                  C["dim"], 1, "center")
    draw_scrollbar(surf, col, ui)
    detail_mania = draw_detail(surf, col, ui)
    m = ui.mouse if not (col.editing or col.confirm_donate) else (-100, -100)
    b = LH.action_buttons()
    button(surf, b["complete"], "COMPLETAR", m)
    button(surf, b["clear"], "LIMPAR", m, base=(110, 50, 60))
    button(surf, b["start"], "INICIAR RUN", m, enabled=col.can_start, scale=2)
    button(surf, b["back"], "VOLTAR (ESC)", m, base=C["card"])
    button(surf, b["breed"], "BREED TRANCADO" if col.breed_locked else "BREED", m, base=(104, 76, 132),
           enabled=not col.breed_locked)
    if col.breed_locked:
        font.draw_box(surf, PV.BREED_HINT, W - 12, 522, C["warn"], 320, align="right")
    text_fit(surf, col.hint(), LH.LIST_X + 4, 498, C["dim"], LH.ROW_W, "left")
    trick = draw_tricks(surf, col, m)
    if not (col.editing or col.confirm_donate):
        hover = [(LH.row_mania_rect(i), r.cat.mania) for i, r in enumerate(rows)]
        sel = col.selected_cat()
        if detail_mania and sel is not None:
            hover.append((detail_mania, sel.mania))
        mania_hover(surf, col.content, hover, ui.mouse)
        if trick:
            if isinstance(trick[0], tuple):
                draw_locked_tip(surf, *trick[0], trick[1])
            else:
                draw_trick_tip(surf, *trick)
    if col.editing:
        draw_rename(surf, col, ui)
    if col.confirm_donate:
        draw_donate_confirm(surf, col, ui)
    Wd.toast(surf, col.toast)


def draw_tricks(surf: pygame.Surface, col: CollectionController, mouse):
    """Os truques que acompanham os gatos no deck; devolve (carta, area) sob o mouse."""
    hover = None
    for i, card in enumerate(col.trick_cards()):
        r = LH.trick_rect(i)
        hot = r.collidepoint(mouse)
        pygame.draw.rect(surf, C["effect_bg"], r, border_radius=5)
        pygame.draw.rect(surf, WHITE if hot else C["effect"], r, 1, border_radius=5)
        text_fit(surf, card.name, r.centerx, r.centery - font.CAP_H // 2, C["text"], r.w - 8, "center")
        if hot:
            hover = (card, r)
    for k, (name, how) in enumerate(col.locked_tricks()):
        r = LH.trick_rect(len(col.trick_cards()) + k)
        pygame.draw.rect(surf, C["slot"], r, border_radius=5)
        pygame.draw.rect(surf, C["panel_edge"], r, 1, border_radius=5)
        text_fit(surf, "TRUQUE TRANCADO", r.centerx, r.centery - font.CAP_H // 2, C["dim"], r.w - 8, "center")
        if r.collidepoint(mouse):
            hover = ((name, how), r)
    return hover


def draw_trick_tip(surf: pygame.Surface, card, anchor: pygame.Rect) -> None:
    lines = [f"Truque fixo · custo {card.cost}"]
    for sentence in T.card_sentences(card):
        lines += font.wrap(sentence, 296)
    r = pygame.Rect(0, 0, 320, 36 + 16 * len(lines))
    r.midbottom = (anchor.centerx, anchor.y - 6)
    r.left = max(6, r.left)
    pygame.draw.rect(surf, (16, 18, 30), r, border_radius=6)
    pygame.draw.rect(surf, C["effect"], r, 2, border_radius=6)
    font.draw(surf, card.name, r.x + 12, r.y + 10, C["effect"], 1)
    for k, ln in enumerate(lines):
        font.draw(surf, ln, r.x + 12, r.y + 28 + 16 * k, C["text"])


def draw_locked_tip(surf: pygame.Surface, name: str, how: str, anchor: pygame.Rect) -> None:
    r = pygame.Rect(0, 0, 320, 56)
    r.midbottom = (anchor.centerx, anchor.y - 6)
    r.left = max(6, r.left)
    pygame.draw.rect(surf, (16, 18, 30), r, border_radius=6)
    pygame.draw.rect(surf, C["panel_edge"], r, 2, border_radius=6)
    font.draw_box(surf, name, r.x + 12, r.y + 10, C["dim"], r.w - 24)
    font.draw_box(surf, f"Libera: {how}", r.x + 12, r.y + 32, C["warn"], r.w - 24)


def draw_scrollbar(surf: pygame.Surface, col: CollectionController, ui: UIState) -> None:
    up, dn = LH.scroll_up_rect(), LH.scroll_down_rect()
    Wd.arrow(surf, up, True, col.scroll > 0, ui.mouse)
    Wd.arrow(surf, dn, False, col.scroll < col.max_scroll(), ui.mouse)
    Wd.scrollbar(surf, LH.scroll_track(), len(col.rows()), LH.ROWS_VISIBLE, col.scroll, col.max_scroll())


def draw_rename(surf: pygame.Surface, col: CollectionController, ui: UIState) -> None:
    p = LH.rename_panel()
    cat = col.selected_cat()
    Wd.modal(surf, p, f"RENOMEAR: {col.breed_name(cat)}")
    inp = LH.rename_input()
    pygame.draw.rect(surf, C["dark"], inp, border_radius=4)
    pygame.draw.rect(surf, WHITE, inp, 2, border_radius=4)
    txt = col.edit or ""
    w = font.draw(surf, txt, inp.x + 10, inp.centery - font.CAP_H // 2, C["text"], 1)
    if int(ui.t * 2) % 2 == 0:
        pygame.draw.rect(surf, C["text"], (inp.x + 12 + w, inp.y + 10, 3, inp.h - 20))
    full = len(txt) >= col.name_max
    font.draw(surf, col.edit_counter(), inp.right, inp.bottom + 8, C["warn"] if full else C["dim"], 1, "right")
    font.draw(surf, "Vazio volta ao nome padrão.", inp.x, inp.bottom + 8, C["dim"], 1)
    font.draw(surf, "Enter confirma   ESC cancela", p.centerx, inp.bottom + 34, C["dim"], 1, "center")
    for name, r in LH.rename_buttons().items():
        ok = name == "rename_ok"
        button(surf, r, "CONFIRMAR" if ok else "CANCELAR", ui.mouse, base=None if ok else C["card"])


def draw_donate_confirm(surf: pygame.Surface, col: CollectionController, ui: UIState) -> None:
    p = LH.donate_panel()
    Wd.modal(surf, p, "DOAR GATO?")
    y = Wd.wrap_lines(surf, col.donate_question(), p.x + 24, p.y + 70, p.w - 48, C["text"], 1, 3, 16, "center")
    font.draw(surf, "O gato sai da coleção para sempre.", p.centerx, y + 10, C["dim"], 1, "center")
    for name, r in LH.donate_buttons().items():
        yes = name == "donate_yes"
        button(surf, r, "SIM, DOAR" if yes else "CANCELAR", ui.mouse, base=DANGER if yes else C["card"])


# ------------------------------------------------------------------ adocao
def draw_adoption(surf: pygame.Surface, ad: AdoptionController, ui: UIState) -> None:
    Wd.title(surf, "ADOÇÃO", 24, 16, C["warn"], 2)
    font.draw(surf, f"MOEDAS {ad.coins}", W - 24, 22, C["warn"], 1, "right")
    n = len(ad.cats())
    font.draw_box(surf, f"{ad.summary()}. Adotar ou doar cada gato.", 24, 56, C["dim"], W - 200)
    font.draw(surf, f"Restam {n}", W - 24, 56, C["text"], 1, "right")
    font.draw(surf, ad.slots_text + (" (cheio)" if ad.kennel_full else ""), W - 24, 72,
              C["warn"] if ad.kennel_full else C["dim"], 1, "right")
    if ad.note:
        font.draw_box(surf, ad.note, W - 24, 38, C["warn"], 420, align="right")
    for i, cat in enumerate(ad.visible()):
        if cat.id in ad.revealed:
            draw_offer_card(surf, ad, cat, i, ui)
        else:
            draw_hidden_card(surf, i, ui)
    nav = LH.adopt_nav()
    button(surf, nav["reveal_all"], "REVELAR TODOS", ui.mouse, enabled=not ad.all_revealed())
    if ad.paged:
        button(surf, nav["prev"], "< ANT", ui.mouse, enabled=ad.page > 0, base=C["card"])
        button(surf, nav["next"], "PRÓX >", ui.mouse, enabled=ad.page < ad.pages - 1, base=C["card"])
        font.draw(surf, f"Pág. {ad.page + 1}/{ad.pages}", nav["prev"].right + 16, nav["prev"].centery - font.CAP_H // 2, C["dim"], 1)
    font.draw(surf, "ESC volta ao criatório", W // 2, 20, C["slot_edge"], 1, "center")
    if ad.room_for:
        from ui.render_adopt import draw_room
        draw_room(surf, ad, ui)
        return
    Wd.toast(surf, ad.toast, H - 90)


def draw_hidden_card(surf: pygame.Surface, i: int, ui: UIState) -> None:
    r = LH.adopt_card(i)
    hot = r.collidepoint(ui.mouse)
    pygame.draw.rect(surf, mix_c(C["slot"], WHITE, 0.12) if hot else C["slot"], r, border_radius=8)
    pygame.draw.rect(surf, WHITE if hot else C["panel_edge"], r, 2, border_radius=8)
    font.draw(surf, "?", r.centerx, r.centery - 60, C["slot_edge"], 6, "center")
    font.draw(surf, "CLIQUE PARA", r.centerx, r.bottom - 64, C["dim"], 1, "center")
    font.draw(surf, "REVELAR", r.centerx, r.bottom - 44, C["dim"], 1, "center")


def draw_offer_card(surf: pygame.Surface, ad: AdoptionController, cat, i: int, ui: UIState) -> None:
    r = LH.adopt_card(i)
    tier = ad.tier(cat)
    pygame.draw.rect(surf, mix_c(C["panel"], C["warn"], 0.12) if tier else C["panel"], r, border_radius=8)
    if tier == "perfeito":
        edge = mix_c(C["warn"], WHITE, pulse(ui.t, 5.0))
    elif tier == "alto":
        edge = mix_c(C["warn"], C["panel_edge"], 0.5 * pulse(ui.t, 4.0))
    else:
        edge = C["panel_edge"]
    pygame.draw.rect(surf, edge, r, 3 if tier else 2, border_radius=8)
    x, iw = r.x + 10, r.w - 20
    art = pygame.Rect(x, r.y + 4, iw, 94)
    Wd.cat_art(surf, cat.breed, art)
    if tier:
        label = "IV PERFEITO 5/5!" if tier == "perfeito" else "IV ALTO!"
        strip = pygame.Rect(art.x, art.bottom - 20, art.w, 20)
        pygame.draw.rect(surf, C["warn"], strip)
        font.draw_box(surf, label, strip.centerx, strip.centery - font.CAP_H // 2, C["dark"], strip.w - 8, align="center")
    y = art.bottom + 4
    text_fit(surf, ad.breed_name(cat), x, y, Wd.breed_color(cat.breed), iw, "left")
    y += 18
    sex_line(surf, x, y, cat.sex)
    font.draw_box(surf, ad.nature_name(cat), r.right - 10, y,
                  NATURE_COLOR.get(cat.nature, C["text"]), 100, align="right")
    y += 17
    y = Wd.wrap_lines(surf, ad.nature_effect(cat), x, y, iw, C["dim"], 1, 1, 13) + 2
    st = ad.stats_of(cat)
    for lab, col_, iv in (("ATK", C["atk"], cat.iv_atk), ("HP", C["hp"], cat.iv_hp)):
        font.draw(surf, f"IV {lab}", x, y, col_, 1)
        Wd.stars(surf, x + 82, y, iv, 2)
        y += 15
    y += 2
    cx = x
    for lab, fill, val in (("ATK", C["atk"], st.atk), ("HP", C["hp"], st.hp), ("CUSTO", C["cost"], st.cost)):
        cx = Wd.stat_pill(surf, cx, y, fill, lab, str(val), 62).right + 6
    names = ad.keyword_names(cat)
    y = Wd.keyword_row(surf, x, y + 24, r.right - 8, names, 1)
    if cat.mania:
        y += 5 if names else 1
        M.label(surf, ad.content, cat.mania, x, y + 2, iw)
        room = LH.adopt_buttons(i)["adopt"].y - 3 - (y + 16)
        lines = font.wrap(M.text(ad.content, cat.mania), iw)
        step = 12 if len(lines) * 12 <= room + 3 else 11
        Wd.wrap_lines(surf, M.text(ad.content, cat.mania), x, y + 17, iw, C["text"], 1, len(lines), step)
    b = LH.adopt_buttons(i)
    button(surf, b["adopt"], "ADOTAR (SEM VAGA)" if ad.kennel_full else "ADOTAR", ui.mouse, base=(46, 120, 80))
    button(surf, b["donate"], f"DOAR +{ad.value_of(cat)}", ui.mouse, base=(120, 86, 28))


# ------------------------------------------------------------------ resultado
EARN_NAME = {"batalha": "Batalhas vencidas", "elite": "Elites vencidas", "chefe": "Chefes vencidos",
             "primeira-vitoria-liga": "1ª vitória da liga 1"}


def draw_summary(surf: pygame.Surface, hub: HubController, ui: UIState) -> None:
    """Fim de run (10a): ganhos por fonte, barra de proxima meta e Prestigio."""
    from core import next_goal, prestige_info
    from ui import render_eco
    sm = hub.summary
    st = sm.settlement
    p = pygame.Rect(150, 100, W - 300, 100)
    col = C["good"] if hub.result_win else C["bad"]
    panel(surf, p, col)
    Wd.leader_art(surf, "heroi", pygame.Rect(p.x - 120, p.y + 2, 96, 96), C["player"], 96)
    y = Wd.wrap_lines(surf, hub.result_text, p.x + 20, p.y + 14, p.w - 40, C["text"], 1, 2, 18, "center") + 4
    for line in hub.result_detail[:2]:
        y = Wd.wrap_lines(surf, line, p.x + 20, y, p.w - 40, C["dim"], 1, 2, 16, "center")
    g = pygame.Rect(150, 208, 270, 156)
    panel(surf, g)
    font.draw(surf, "GANHOS DA RUN", g.x + 12, g.y + 10, C["warn"], 1)
    yy = g.y + 34
    for src, coins in st.earnings:
        font.draw(surf, EARN_NAME.get(src, src), g.x + 12, yy, C["text"], 1)
        render_eco.coins_text(surf, g.right - 12, yy, coins, C["good"], "right")
        yy += 22
    if not st.earnings:
        font.draw(surf, "Nenhuma vitória desta vez.", g.x + 12, yy, C["dim"], 1)
    k = min(1.0, sm.age / max(1e-6, timing_mod.current().economy.coin_tick))
    pygame.draw.line(surf, C["slot_edge"], (g.x + 12, g.bottom - 34), (g.right - 12, g.bottom - 34))
    font.draw(surf, "TOTAL", g.x + 12, g.bottom - 26, C["text"], 1)
    render_eco.coins_text(surf, g.right - 12, g.bottom - 26, round(st.coins * k), C["warn"], "right")
    goal = pygame.Rect(432, 208, W - 150 - 432, 74)
    render_eco.draw_goal_bar(surf, goal, next_goal(hub.content, hub.save), hub.save.coins, sm.age)
    pr = pygame.Rect(432, 290, goal.w, 74)
    panel(surf, pr, C["effect"] if st.prestige_up else None)
    if st.prestige_up:
        render_eco.icon(surf, "prestigio", pr.x + 14, pr.y + 12, 3)
        font.draw(surf, "PRESTÍGIO SUBIU!", pr.x + 74, pr.y + 14, C["warn"], 1)
        font.draw(surf, f"Nível {st.prestige_before} para {st.prestige_after}", pr.x + 74, pr.y + 36, C["effect"], 1)
    else:
        render_eco.prestige_bar(surf, pygame.Rect(pr.x + 12, pr.y + 8, pr.w - 24, 40), st.prestige_after,
                                prestige_info(hub.content, hub.save))


def draw_result(surf: pygame.Surface, hub: HubController, ui: UIState) -> None:
    col = C["good"] if hub.result_win else C["bad"]
    heading = "PRIMEIRA NOITE" if "Primeira Noite" in hub.result_text else "RUN ENCERRADA"
    Wd.title(surf, heading, W // 2, 28 if hub.summary else 40, col, 3, "center")
    if hub.summary is not None:
        if hub.short_run:
            font.draw(surf, SHORT_RUN_TEXT, W // 2, 74, C["warn"], 1, "center")
        draw_summary(surf, hub, ui)
        button(surf, LH.result_button(), "VOLTAR AO CRIATÓRIO", ui.mouse)
        font.draw(surf, "Enter ou ESC volta", W // 2, LH.result_button().bottom + 16, C["dim"], 1, "center")
        Wd.toast(surf, hub.toast)
        return
    if hub.short_run:
        Wd.wrap_lines(surf, SHORT_RUN_TEXT, 120, 100, W - 240, C["warn"], 1, 2, 16, "center")
    p = pygame.Rect(150, 150, W - 300, 200)
    panel(surf, p, col)
    Wd.leader_art(surf, "heroi", pygame.Rect(p.x - 120, p.y + 40, 96, 96), C["player"], 96)
    y = Wd.wrap_lines(surf, hub.result_text, p.x + 20, p.y + 22, p.w - 40, C["text"], 1, 3, 18, "center")
    y += 10
    for line in hub.result_detail:
        y = Wd.wrap_lines(surf, line, p.x + 20, y, p.w - 40, C["dim"], 1, 3, 16, "center") + 4
    button(surf, LH.result_button(), "VOLTAR AO CRIATÓRIO", ui.mouse)
    font.draw(surf, "Enter ou ESC volta", W // 2, LH.result_button().bottom + 16, C["dim"], 1, "center")
    Wd.toast(surf, hub.toast)


# ------------------------------------------------------------------ quadro completo
def draw_hub_frame(surf: pygame.Surface, hub: HubController, ui: UIState) -> None:
    """Quadro 960x540 nativo de qualquer tela do hub (ou da run, que e delegada)."""
    if hub.mode == "noite" and hub.night is not None:
        from ui.render_night import draw_night
        draw_night(surf, hub.night, ui)
        Wd.toast(surf, hub.toast)
        return
    if hub.mode == "run" and hub.rc is not None:
        draw_run_frame(surf, hub.rc, ui)
        render_progress.draw_tutorial(surf, hub, ui)
        return
    Wd.fill_background(surf)
    _draw_mode(surf, hub, ui)
    render_progress.draw_tutorial(surf, hub, ui)
    if hub.notice_open():
        render_progress.draw_notice(surf, hub, ui)
    if hub.seal is not None:
        from ui import render_eco
        render_eco.draw_seal(surf, hub.seal[0], hub.seal[1])


def _draw_mode(surf: pygame.Surface, hub: HubController, ui: UIState) -> None:
    if hub.mode == "menu":
        draw_menu(surf, hub, ui)
    elif hub.mode == "colecao":
        draw_collection(surf, hub.col, ui)
    elif hub.mode == "adocao":
        draw_adoption(surf, hub.adopt, ui)
    elif hub.mode == "criatorio":
        from ui.render_breed import draw_breed
        draw_breed(surf, hub.breed, ui)
    elif hub.mode == "novidades":
        from ui.render_breed import draw_news
        draw_news(surf, hub.news, ui)
    elif hub.mode == "cercado":
        from ui.render_pen import draw_pen
        draw_pen(surf, hub, ui)
    elif hub.mode == "loja":
        from ui import render_eco
        render_eco.draw_shop(surf, hub.shop, ui)
    elif hub.mode == "torneio":
        render_progress.draw_stages(surf, hub, ui)
    elif hub.mode == "progresso":
        render_progress.draw_progress(surf, hub, ui)
    else:
        draw_result(surf, hub, ui)
