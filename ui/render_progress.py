"""Desenho das telas de progressao em 960x540: torneio, progresso, aviso de marcos e tutorial."""
from __future__ import annotations

import pygame

from core import (available_stages, breed_unlocked, can_buy_hp_upgrade, milestone_info, milestones_status,
                  next_hp_upgrade, run_hp)
from ui import font, layout_progress as LPr, progress_view as PV, tooltip as TIP, widgets as Wd
from ui.render import UIState
from ui.theme import C, W
from ui.widgets import WHITE, button, panel

CONTEXT = {"map": "map", "duel": "duel", "draft": "draft"}


def draw_stages(surf: pygame.Surface, hub, ui: UIState) -> None:
    Wd.title(surf, "ESCOLHA O TORNEIO", W // 2, 30, C["warn"], 2, "center")
    progress = hub.save.progress
    open_ = available_stages(hub.content, progress)
    won = "liga" in open_
    info = {"estreia": [PV.stage_summary(hub.content, "estreia"),
                        "Já vencida: pode jogar de novo, sem novos desbloqueios." if won
                        else f"Vença para liberar: {PV.ESTREIA_UNLOCK}."],
            "liga": [PV.stage_summary(hub.content, "liga"),
                     "Vencer conta para o Prestígio."]}
    choices = hub.stage_choices()
    for i, stage in enumerate(choices):
        card = LPr.stage_card(i, len(choices))
        ok = stage in open_
        edge = C["good"] if ok else C["panel_edge"]
        panel(surf, card, edge)
        Wd.title(surf, PV.STAGE_NAME[stage], card.centerx, card.y + 18, C["warn"] if ok else C["dim"], 2,
                 "center")
        font.draw(surf, f"{PV.STAGE_PLACE[stage]}  |  Vida do Líder: {run_hp(hub.content, progress, stage)} HP",
                  card.centerx, card.y + 52, C["text"] if ok else C["dim"], 1, "center")
        art = pygame.Rect(card.centerx - 48, card.y + 72, 96, 96)
        Wd.leader_art(surf, PV.boss_id(hub.content, stage), art,
                      C["enemy"] if ok else C["panel_edge"], 96)
        y = card.y + 178
        for line in info[stage]:
            y = Wd.wrap_lines(surf, line, card.x + 20, y, card.w - 40, C["text"] if ok else C["dim"], 1, 2,
                              15, "center") + 4
        if not ok:
            font.draw(surf, PV.LIGA_LOCKED, card.centerx, card.bottom - 90, C["warn"], 1, "center")
        button(surf, LPr.stage_button(i, len(choices)), "JOGAR" if ok else "BLOQUEADA", ui.mouse, enabled=ok, scale=2)
    button(surf, LPr.stage_back(), "VOLTAR (ESC)", ui.mouse, base=C["card"])
    Wd.toast(surf, hub.toast)


def draw_progress(surf: pygame.Surface, hub, ui: UIState) -> None:
    content, save = hub.content, hub.save
    Wd.title(surf, "PROGRESSO DO CRIADOR", 20, 16, C["warn"], 2)
    font.draw(surf, f"MOEDAS {save.coins}", W - 24, 24, C["warn"], 1, "right")
    _draw_hp(surf, hub, ui)
    status = milestones_status(content, save)
    for i, m in enumerate(status):
        r = LPr.milestone_row(i)
        done = m["reached"]
        panel(surf, r, C["good"] if done else C["panel_edge"])
        font.draw(surf, m["nome"], r.x + 12, r.y + 8, C["good"] if done else C["text"], 1)
        font.draw(surf, "ALCANÇADO" if done else "FALTA", r.right - 12, r.y + 8,
                  C["good"] if done else C["warn"], 1, "right")
        font.draw_box(surf, PV.trigger_text(m, save.progress.get("runs_completed", 0)), r.x + 210, r.y + 8,
                      C["dim"], r.w - 320)
        y = r.y + 25
        for line in PV.unlock_lines(content, m):
            if y > r.bottom - 12:
                break
            font.draw_box(surf, line, r.x + 12, y, C["text"] if done else C["dim"], r.w - 24)
            y += 14
    button(surf, LPr.progress_back(), "VOLTAR (ESC)", ui.mouse, base=C["card"])
    Wd.toast(surf, hub.toast, 440)


def _draw_hp(surf: pygame.Surface, hub, ui: UIState) -> None:
    content, save = hub.content, hub.save
    p = LPr.hp_panel()
    panel(surf, p)
    level = save.progress.get("hp_level", 0)
    upgrades = (content.progression or {}).get("hp_upgrades", [])
    Wd.title(surf, "VIDA DO LÍDER", p.centerx, p.y + 14, C["text"], 2, "center")
    Wd.title(surf, f"{run_hp(content, save.progress)} HP", p.centerx, p.y + 46, C["hp"], 3, "center")
    font.draw(surf, f"Nível {level} de {len(upgrades)}", p.centerx, p.y + 100, C["dim"], 1, "center")
    nxt = next_hp_upgrade(content, save)
    y = p.y + 126
    for up in upgrades:
        got = up["level"] <= level
        is_next = nxt is not None and up["level"] == nxt["level"]
        col = C["good"] if got else (C["warn"] if is_next else C["dim"])
        if is_next:
            pygame.draw.rect(surf, C["warn"], pygame.Rect(p.x + 12, y - 6, p.w - 24, 24), 1, border_radius=4)
        font.draw(surf, f"Nível {up['level']}", p.x + 22, y, col, 1)
        font.draw(surf, f"{up['hp']} HP", p.x + 108, y, col, 1)
        font.draw(surf, "comprado" if got else f"{up['price']} moedas", p.right - 22, y, col, 1, "right")
        y += 28
    ok, reason = can_buy_hp_upgrade(content, save)
    if reason:
        Wd.wrap_lines(surf, reason, p.x + 16, y + 4, p.w - 32, C["warn"], 1, 2, 15, "center")
    label = "NÍVEL MÁXIMO" if nxt is None else f"COMPRAR: {nxt['hp']} HP ({nxt['price']})"
    if not breed_unlocked(content, save):
        label = "BLOQUEADO"
    button(surf, LPr.buy_button(), label, ui.mouse, enabled=ok)


def draw_notice(surf: pygame.Surface, hub, ui: UIState) -> None:
    p = LPr.notice_panel()
    ids = hub.notices
    Wd.modal(surf, p, "MARCO ALCANÇADO!" if len(ids) == 1 else "MARCOS ALCANÇADOS!")
    y = p.y + 58
    step = 52 if len(ids) > 4 else 68
    for mid in ids:
        m = milestone_info(hub.content, mid)
        font.draw(surf, m["nome"], p.x + 28, y, C["good"], 1)
        yy = y + 17
        for line in PV.unlock_lines(hub.content, m):
            yy = Wd.wrap_lines(surf, line, p.x + 44, yy, p.w - 72, C["text"], 1, 2, 14)
        y = max(y + step, yy + 8)
    font.draw(surf, "Os desbloqueios valem a partir da próxima run.", p.centerx, p.bottom - 86, C["dim"], 1,
              "center")
    for name, r in LPr.notice_buttons().items():
        button(surf, r, "OK" if name == "notice_ok" else "VER PROGRESSO", ui.mouse,
               base=None if name == "notice_ok" else C["card"])


def tutorial_context(hub) -> str | None:
    if hub.mode == "run" and hub.rc is not None:
        return CONTEXT.get(hub.rc.screen)
    return hub.mode if hub.mode in ("adocao", "criatorio") else None


def draw_tutorial(surf: pygame.Surface, hub, ui: UIState) -> None:
    key = hub.tutorial_key()
    ctx = tutorial_context(hub)
    if key is None or ctx is None:
        return
    r = LPr.tutorial_rect(ctx)
    if ctx == "duel" and not r.collidepoint(ui.mouse) \
            and TIP.hover_elem(hub.rc.duel_ctrl, ui.mouse, bool(ui.drag)):
        return                              # sai da frente da ficha da carta sob o mouse
    pygame.draw.rect(surf, (20, 24, 44), r, border_radius=8)
    pygame.draw.rect(surf, C["warn"], r, 3, border_radius=8)
    buttons = LPr.tutorial_buttons(ctx)
    box = LPr.tutorial_text_rect(ctx)
    lines = font.wrap(hub.tutorial.text(key), box.w)
    y = box.centery - (len(lines) * 17) // 2 + 3
    for line in lines:
        font.draw(surf, line, box.x, y, WHITE, 1)
        y += 17
    button(surf, buttons["tut_ok"], "ENTENDI", ui.mouse)
    button(surf, buttons["tut_skip"], "PULAR TUTORIAL", ui.mouse, base=C["card"])
