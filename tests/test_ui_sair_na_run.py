"""Fechar o jogo no meio da run = run abandonada (derrota) e save gravado (E1.7d).

Decisao do Renatho de 2026-10-28. Estado final conferido no save relido (`read_save`).
A vitoria e forcada em `duel.winner` para nao depender do equilibrio do combate.
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from core import has_pending_adoption, read_save
from ui_eco_helpers import iniciar_liga
from ui.controller import load_game_content
from ui.hub_controller import HubController

SEED = 7


@pytest.fixture(scope="module")
def content():
    return load_game_content()


def hub_em_run(content, tmp_path: Path) -> tuple[HubController, Path]:
    p = tmp_path / "save.json"
    h = HubController(content, p, SEED, ai_delay=0.0)
    h.click(("menu", "new_game"))
    h.save.progress["estreia_vencida"] = True       # E1.9: estes testes sao da Liga
    h.click(("pen_btn", "colecao"))
    iniciar_liga(h)
    assert h.mode == "run"
    return h, p


def entrar_no_duelo(h: HubController) -> None:
    h.click(("node", h.rc.available_ids()[0]))
    assert h.rc.screen == "duel"


def decidir_duelo(h: HubController, vencedor: str = "player") -> None:
    """Duelo decidido, tela final ainda aberta (jogador nao clicou em continuar)."""
    h.rc.duel_ctrl.duel.winner = vencedor


def vencer_e_continuar(h: HubController) -> None:
    decidir_duelo(h)
    for _ in range(10):
        h.update(1.0)
    h.click(("continue",))


def andar_ate_o_draft_da_vitoria(h: HubController, vitorias: int) -> None:
    """Vence duelos ate o `vitorias`-esimo e para no draft dele."""
    feitas = 0
    for _ in range(60):
        tela = h.rc.screen
        if tela == "map":
            h.click(("node", h.rc.available_ids()[0]))
        elif tela == "duel":
            vencer_e_continuar(h)
            feitas += 1
            if feitas == vitorias:
                assert h.rc.screen == "draft"
                return
        elif tela == "draft":
            h.rc.skip_draft()
        elif tela == "collar":
            h.rc.pick_collar(0)
        else:                                        # descanso
            h.rc.rest_choose("draft")
    raise AssertionError(f"nao chegou a {vitorias} vitorias")


def conferir_derrota_gravada(content, h: HubController, p: Path, duelos_vencidos: int):
    assert h.mode != "run" and h.rc is None
    assert h.result_win is False
    s = read_save(p, content)
    assert s.lifetime["duels_won"] == duelos_vencidos
    assert s.progress["leagues_cleared"] == 0
    return s


def test_fechar_no_mapa_antes_de_qualquer_no_e_derrota_sem_vitorias(content, tmp_path):
    h, p = hub_em_run(content, tmp_path)
    h.shutdown()
    assert h.rc is None and h.result_win is False
    assert read_save(p, content).lifetime["duels_won"] == 0


def test_fechar_no_duelo_em_andamento_e_derrota(content, tmp_path):
    h, p = hub_em_run(content, tmp_path)
    entrar_no_duelo(h)
    h.shutdown()
    assert h.rc is None and h.result_win is False
    s = read_save(p, content)
    assert s.lifetime["duels_won"] == 0 and s.progress["leagues_cleared"] == 0


def test_fechar_no_draft_mantem_o_no_vencido_e_reabrindo_ha_recompensa_e_adocao(content, tmp_path):
    h, p = hub_em_run(content, tmp_path)
    andar_ate_o_draft_da_vitoria(h, 2)               # 2 nos: derrota ja rende oferta de adocao
    moedas = read_save(p, content).coins
    h.shutdown()
    s = conferir_derrota_gravada(content, h, p, duelos_vencidos=2)
    assert s.coins > moedas and has_pending_adoption(s)

    reaberto = HubController(content, p, SEED, ai_delay=0.0)
    reaberto.click(("menu", "continue"))
    assert reaberto.adoption_pending and reaberto.save.coins == s.coins
    reaberto.click(("pen_btn", "adocao"))
    assert reaberto.mode == "adocao"


def test_fechar_com_duelo_ja_vencido_conta_o_no(content, tmp_path):
    h, p = hub_em_run(content, tmp_path)
    entrar_no_duelo(h)
    decidir_duelo(h)
    h.shutdown()
    s = conferir_derrota_gravada(content, h, p, duelos_vencidos=1)
    assert s.coins > 0


def test_fechar_com_duelo_ja_perdido_e_derrota_sem_contar_o_no(content, tmp_path):
    h, p = hub_em_run(content, tmp_path)
    entrar_no_duelo(h)
    decidir_duelo(h, "enemy")
    h.shutdown()
    assert h.rc is None and h.result_win is False
    assert read_save(p, content).lifetime["duels_won"] == 0


def test_fechar_com_chefe_vencido_e_vitoria(content, tmp_path):
    h, p = hub_em_run(content, tmp_path)
    vencidos = 0
    for _ in range(60):
        tela = h.rc.screen
        if tela == "map":
            h.click(("node", h.rc.available_ids()[0]))
        elif tela == "duel":
            vencidos += 1
            if h.rc.run.node["tipo"] == "chefe":
                break
            vencer_e_continuar(h)
        elif tela == "draft":
            h.rc.skip_draft()
        elif tela == "collar":
            h.rc.pick_collar(0)
        else:                                        # descanso
            h.rc.rest_choose("draft")
    assert h.rc.run.node["tipo"] == "chefe"
    decidir_duelo(h)
    h.shutdown()
    assert h.rc is None and h.result_win is True
    s = read_save(p, content)
    assert s.progress["leagues_cleared"] >= 1 and s.lifetime["duels_won"] == vencidos


def test_fechar_duas_vezes_nao_paga_nem_encerra_de_novo(content, tmp_path):
    h, p = hub_em_run(content, tmp_path)
    entrar_no_duelo(h)
    decidir_duelo(h)
    h.shutdown()
    antes = p.read_bytes()
    h.shutdown()
    assert p.read_bytes() == antes


@pytest.mark.parametrize("modo", ["menu", "cercado"])
def test_fechar_sem_run_nao_muda_o_save(content, tmp_path, modo):
    p = tmp_path / "save.json"
    h = HubController(content, p, SEED, ai_delay=0.0)
    h.click(("menu", "new_game"))
    h.save.progress["estreia_vencida"] = True       # E1.9: estes testes sao da Liga
    if modo == "menu":
        h.go_menu()
    assert h.mode == modo
    antes = p.read_bytes()
    h.shutdown()
    assert h.mode == modo and p.read_bytes() == antes


def test_fechar_a_janela_no_loop_do_jogo_chama_o_encerramento(monkeypatch):
    from ui.app_hub import run
    chamadas = []
    monkeypatch.setattr(HubController, "shutdown", lambda self: chamadas.append(self.mode))
    real_flip = pygame.display.flip

    def flip() -> None:
        real_flip()
        pygame.event.post(pygame.event.Event(pygame.QUIT))

    monkeypatch.setattr(pygame.display, "flip", flip)
    asyncio.run(run(1, None, None, None))
    assert len(chamadas) == 1
