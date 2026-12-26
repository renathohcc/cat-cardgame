"""UI da progressao (E1.9): comprar HP, tutorial (ENTENDI, PULAR, estado no save), VER PROGRESSO e
truque trancado. Headless; clica nos retangulos como o jogador e confere o estado pelo `core`."""
from __future__ import annotations

from random import Random

import pytest

from core import read_save
from ui_eco_helpers import SEED, draw_texts, has_text, new_hub  # prepara o SDL antes do pygame
from ui import layout_hub as LH
from ui import layout_progress as LPr
from ui.render import UIState

def clicar(h, rect) -> None:
    h.click(h.hit(rect.center))


def novo_jogo(tmp_path):
    h = new_hub(tmp_path / "save.json")
    h.click(("menu", "new_game"))
    assert h.mode == "cercado"
    return h


def salvo(tmp_path, h):
    return read_save(tmp_path / "save.json", h.content)


def iniciar_estreia(h) -> None:
    h.click(("pen_btn", "start"))
    assert h.mode == "torneio"
    clicar(h, LPr.stage_button(0))
    assert h.mode == "run" and h.rc.run.stage == "estreia"


def abandonar(h) -> None:
    h.key_escape()
    h.click(("quit_yes",))
    for _ in range(5):
        if h.mode == "resultado":
            h.click(("result_back",))
    assert h.mode == "cercado"


def vencer_estreia(h) -> None:
    """Forca as vitorias direto na run (so o fluxo interessa) e deixa a UI perceber o fim."""
    run = h.rc.run
    while run.status != "finished":
        if run.status == "map":
            nos = run.available_nodes()
            run.choose_node(next((n for n in nos if n["tipo"] != "descanso"), nos[0])["id"])
        elif run.status == "duel":
            d = run.start_duel(Random(1))
            d.winner = "player"
            run.finish_duel(d)
        else:
            run.pick_draft(0)
    h.click(None)
    for _ in range(40):
        if h.mode in ("resultado", "cercado"):
            return
        if h.mode == "adocao":
            h.click(("reveal_all",))
            h.click(("adopt", h.adopt.visible_ids()[0]))
    raise AssertionError(f"preso em {h.mode}")


# ------------------------------------------------------------ melhoria de HP
def hub_no_progresso(tmp_path, coins: int):
    h = novo_jogo(tmp_path)
    h.save.progress["estreia_vencida"] = True
    h.save.coins = coins
    h.click(("pen_btn", "progresso"))
    assert h.mode == "progresso"
    return h


def test_comprar_hp_gasta_moedas_sobe_o_nivel_e_grava(tmp_path):
    h = hub_no_progresso(tmp_path, 20)
    clicar(h, LPr.buy_button())
    assert (h.save.coins, h.save.progress["hp_level"]) == (14, 1)
    lido = salvo(tmp_path, h)
    assert (lido.coins, lido.progress["hp_level"]) == (14, 1)
    assert "28" in h.toast.text


def test_comprar_hp_sem_moedas_nao_muda_nada_e_avisa(tmp_path):
    h = hub_no_progresso(tmp_path, 5)
    clicar(h, LPr.buy_button())
    assert (h.save.coins, h.save.progress["hp_level"]) == (5, 0)
    assert h.toast is not None and h.mode == "progresso"


def test_comprar_hp_antes_da_estreia_e_recusado(tmp_path):
    h = novo_jogo(tmp_path)
    h.save.coins = 50
    h.click(("pen_btn", "progresso"))
    clicar(h, LPr.buy_button())
    assert (h.save.coins, h.save.progress["hp_level"]) == (50, 0)


# ------------------------------------------------------------ tutorial
def test_entendi_marca_a_frase_e_ela_nao_volta_na_mesma_run(tmp_path):
    h = novo_jogo(tmp_path)
    iniciar_estreia(h)
    assert h.rc.run.tutorial and h.tutorial.current(h) == "mapa"
    clicar(h, LPr.tutorial_buttons("map")["tut_ok"])
    assert h.tutorial.current(h) is None
    assert "mapa" in h.save.settings["tutorial"]["seen"] and not h.save.settings["tutorial"]["skipped"]


def test_o_tutorial_vai_para_o_save_e_repete_ate_vencer_a_estreia(tmp_path):
    h = novo_jogo(tmp_path)
    iniciar_estreia(h)
    clicar(h, LPr.tutorial_buttons("map")["tut_ok"])
    abandonar(h)
    assert salvo(tmp_path, h).settings["tutorial"]["skipped"] is False
    iniciar_estreia(h)
    assert h.rc.run.tutorial and h.tutorial.current(h) == "mapa"


def test_pular_tutorial_vale_para_as_proximas_estreias_e_fica_no_save(tmp_path):
    h = novo_jogo(tmp_path)
    iniciar_estreia(h)
    clicar(h, LPr.tutorial_buttons("map")["tut_skip"])
    assert h.tutorial.current(h) is None
    abandonar(h)
    assert salvo(tmp_path, h).settings["tutorial"]["skipped"] is True
    reaberto = new_hub(tmp_path / "save.json", SEED)
    reaberto.click(("menu", "continue"))
    iniciar_estreia(reaberto)
    assert not reaberto.rc.run.tutorial and reaberto.tutorial.current(reaberto) is None


def test_depois_de_vencer_a_estreia_nao_ha_mais_tutorial(tmp_path):
    h = novo_jogo(tmp_path)
    iniciar_estreia(h)
    vencer_estreia(h)
    assert h.save.progress["estreia_vencida"]
    while h.notices:
        clicar(h, LPr.notice_buttons()["notice_ok"])
    if h.mode == "resultado":
        h.click(("result_back",))
    iniciar_estreia(h)
    assert not h.rc.run.tutorial and h.tutorial.current(h) is None


# ------------------------------------------------------------ aviso de marcos
@pytest.mark.parametrize("botao,destino", [("notice_all", "progresso"), ("notice_ok", None)])
def test_aviso_de_marcos_leva_ao_progresso_ou_so_fecha(tmp_path, botao, destino):
    h = novo_jogo(tmp_path)
    iniciar_estreia(h)
    vencer_estreia(h)
    assert "vencer-estreia" in h.notices and h.notice_open()
    antes = h.mode
    clicar(h, LPr.notice_buttons()[botao])
    assert h.notices == [] and h.mode == (destino or antes)


# ------------------------------------------------------------ truque trancado
def test_colecao_mostra_truque_trancado_com_o_jeito_de_liberar(tmp_path):
    h = novo_jogo(tmp_path)
    h.click(("pen_btn", "colecao"))
    trancados = h.col.locked_tricks()
    assert len(h.col.trick_cards()) == 2 and len(trancados) == 2
    assert sum(t == "TRUQUE TRANCADO" for t in draw_texts(h)) == 2
    for k, (nome, como) in enumerate(trancados):
        ui = UIState()
        ui.mouse = LH.trick_rect(2 + k).center
        textos = draw_texts(h, ui)
        assert has_text(textos, nome) and has_text(textos, "Libera:", como)


def test_truques_liberados_pelos_marcos_deixam_de_aparecer_trancados(tmp_path):
    h = novo_jogo(tmp_path)
    h.save.progress["milestones"] = ["camada-5", "chegar-a-chefe"]
    h.click(("pen_btn", "colecao"))
    assert h.col.locked_tricks() == [] and len(h.col.trick_cards()) == 4
    assert "TRUQUE TRANCADO" not in draw_texts(h)
