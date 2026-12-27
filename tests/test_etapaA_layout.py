"""Etapa A: o palco novo (rival grande, balao, plateia, botao REGISTRO) nao cobre slots, mao nem
botoes, inclusive no tutorial. Sem posicoes fixas: compara quadros e mede o que foi desenhado."""
from __future__ import annotations

from itertools import combinations

import pygame
import pytest

from duel_helpers import fc, load, mk
from etapaA_helpers import TONHO, cena
from ui import layout as L, layout_progress as LPr, render_stage, stage
from ui.render import UIState, draw_frame
from ui.theme import H, W

SCREEN = pygame.Rect(0, 0, W, H)
HAND_MAX = 7
LINHAS = [(m, ln["texto"]) for m, f in stage.rival_cfg(TONHO)["falas"].items() for ln in f["linhas"]]


@pytest.fixture(scope="module", autouse=True)
def pg():
    pygame.init()
    pygame.display.set_mode((W, H))


@pytest.fixture(scope="module")
def content():
    return load()


def slots() -> dict[str, pygame.Rect]:
    return {f"slot {s} {n}": L.slot_rect(s, n) for s in ("enemy", "player") for n in range(5)}


def mao() -> dict[str, pygame.Rect]:
    return {f"mao {i}/{n}": L.hand_hit_rect(i, n) for n in range(1, HAND_MAX + 1) for i in range(n)}


def botoes() -> dict[str, pygame.Rect]:
    return {"fim de turno": L.pass_rect(), "sim": L.pass_yes_rect(), "nao": L.pass_no_rect(),
            "registro": L.log_rect()}


def intocaveis() -> dict[str, pygame.Rect]:
    out = {**slots(), **mao(), **botoes()}
    out.update({f"lider {s}": L.leader_rect(s) for s in ("enemy", "player")})
    out.update({"baralho": L.pile_rect(), "baralho inimigo": L.enemy_pile_rect(),
                "energia": L.energy_rect()})
    return out


def desenhado(fn, *args) -> pygame.Rect:
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    fn(surf, *args)
    return surf.get_bounding_rect()


# ------------------------------------------------------------------ rival e plateia
@pytest.mark.parametrize("expressao", ["normal", "provocando", "atingido", "desesperado"])
@pytest.mark.parametrize("rival", [TONHO, "irmaos-pimenta"])
def test_rival_grande_nao_invade_slots_mao_nem_fim_de_turno(content, monkeypatch, expressao, rival):
    c = cena(content, enemy_id=rival)
    monkeypatch.setattr(c, "expression", lambda: expressao)
    r = desenhado(render_stage.draw_rival, c, UIState())
    assert r.w > 0 and r.h > 100, "o rival precisa aparecer grande"
    alvos = {**slots(), **mao(), "fim de turno": L.pass_rect()}
    cobre = {n: r.clip(a) for n, a in alvos.items() if r.colliderect(a)}
    if rival == TONHO:
        assert list(cobre) == []
    else:
        # Os dois irmaos sao largos: o da direita passa da coluna e fica POR BAIXO do 1o slot
        # (previa aprovada; o slot e desenhado por cima, ver o teste de pixels abaixo). So a
        # coluna 0 e no maximo um quarto da largura do slot.
        assert set(cobre) <= {"slot enemy 0", "slot player 0"}
        assert all(c.w <= L.slot_rect("player", 0).w // 4 for c in cobre.values()), cobre


@pytest.mark.parametrize("rival", [TONHO, "irmaos-pimenta"])
def test_palco_nao_muda_um_pixel_de_slots_mao_e_botoes(content, monkeypatch, rival):
    c = cena(content, enemy_id=rival, player_hand=[mk(2, 2) for _ in range(HAND_MAX)],
             player_field={n: fc(2, 3) for n in range(5)}, enemy_field={n: fc(2, 3) for n in range(5)})
    c.voices.balloon = None
    com = pygame.Surface((W, H))
    draw_frame(com, c, UIState())
    monkeypatch.setattr(render_stage, "draw_rival", lambda *a: None)
    monkeypatch.setattr(render_stage, "draw_crowd", lambda *a: None)
    sem = pygame.Surface((W, H))
    draw_frame(sem, c, UIState())
    areas = {**slots(), **botoes(), **{f"mao {i}": L.hand_rect(i, HAND_MAX) for i in range(HAND_MAX)}}
    areas.pop("sim")
    areas.pop("nao")
    cobertos = [n for n, a in areas.items()
                if pygame.image.tobytes(com.subsurface(a), "RGB") != pygame.image.tobytes(sem.subsurface(a), "RGB")]
    assert cobertos == []
    assert pygame.image.tobytes(com, "RGB") != pygame.image.tobytes(sem, "RGB")


# ------------------------------------------------------------------ balao
@pytest.mark.parametrize("momento,texto", LINHAS, ids=[f"{m}-{i}" for i, (m, _) in enumerate(LINHAS)])
def test_balao_de_cada_fala_fica_na_tela_sem_cobrir_nada(content, momento, texto):
    c = cena(content)
    c.voices.balloon = stage.Balloon(momento, texto, "normal", "", 2.0)
    r = desenhado(render_stage.draw_balloon, c)
    assert r.w > 0 and SCREEN.contains(r)
    assert [n for n, a in intocaveis().items() if r.colliderect(a)] == []
    assert [n for n, a in L.final_buttons().items() if r.colliderect(a)] == []


def test_sem_fala_nao_ha_balao(content):
    c = cena(content, abrir=False)
    assert desenhado(render_stage.draw_balloon, c).size == (0, 0)


# ------------------------------------------------------------------ registro
def test_botao_registro_nao_sobrepoe_nenhum_outro_elemento():
    r = L.log_rect()
    outros = {n: a for n, a in intocaveis().items() if n != "registro"}
    outros.update({"turno": L.turn_rect(), "info": L.info_rect(), "dica": L.message_rect()})
    assert SCREEN.contains(r)
    assert [n for n, a in outros.items() if r.colliderect(a)] == []


def test_registro_aberto_fica_dentro_da_tela_e_so_aparece_quando_aberto(content):
    c = cena(content)
    assert desenhado(render_stage.draw_log_panel, c).size == (0, 0)
    c.toggle_log()
    r = desenhado(render_stage.draw_log_panel, c)
    assert r.w > 200 and SCREEN.contains(r)


def test_paineis_fixos_da_coluna_nao_se_sobrepoem():
    r = {"turno": L.turn_rect(), "info": L.info_rect(), "registro": L.log_rect(), "dica": L.message_rect()}
    assert [(a, b) for (a, ra), (b, rb) in combinations(r.items(), 2) if ra.colliderect(rb)] == []


# ------------------------------------------------------------------ tutorial
def test_caixa_do_tutorial_no_duelo_nao_cobre_o_palco_nem_os_botoes():
    caixa = LPr.tutorial_rect("duel")
    alvos = intocaveis()
    alvos.update({"balao": L.balloon_rect(), "turno": L.turn_rect(), "info": L.info_rect(),
                  "dica": L.message_rect()})
    assert SCREEN.contains(caixa)
    assert [n for n, a in alvos.items() if caixa.colliderect(a)] == []


@pytest.mark.parametrize("expressao", ["normal", "provocando", "atingido", "desesperado"])
def test_rival_desenhado_nao_passa_por_baixo_da_caixa_do_tutorial(content, monkeypatch, expressao):
    c = cena(content)
    monkeypatch.setattr(c, "expression", lambda: expressao)
    assert not desenhado(render_stage.draw_rival, c, UIState()).colliderect(LPr.tutorial_rect("duel"))
