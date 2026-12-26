"""UI da progressao (E1.9): comprar HP, tutorial (ENTENDI, PULAR, estado no save), VER PROGRESSO e
truque trancado. Headless; clica nos retangulos como o jogador e confere o estado pelo `core`."""
from __future__ import annotations

from random import Random

import pytest

from core import read_save
from ui_eco_helpers import SEED, draw_texts, game_content, has_text, new_hub  # SDL antes do pygame
import pygame

from ui import font
from ui import layout as LD
from ui import layout_breed as LB
from ui import layout_hub as LH
from ui import layout_progress as LPr
from ui import layout_run as LR
from ui import scenes_hub as SH
from ui.render import UIState
from ui.theme import H, W
from ui.tutorial import Tutorial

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


# ------------------------------------------------------------ caixa do tutorial: nao tampa nada clicavel
CONTEXTOS = ("map", "duel", "draft", "adocao", "criatorio")
# frase de data/progression.json -> contexto da tela em que aparece
FRASES = {"mapa": "map", "draft": "draft", "adocao": "adocao", "breed": "criatorio",
          "duelo_1.energia": "duel", "duelo_1.jogar_gato": "duel", "duelo_1.atacar": "duel",
          "duelo_2.vizinhanca": "duel", "duelo_2.manias": "duel"}
LADOS = ("player", "enemy")


def clicaveis(ctx: str) -> dict[str, object]:
    """Tudo o que se clica em cada tela (o mapa tambem depende da seed, ver o teste proprio)."""
    if ctx == "map":
        return {"abandonar": LR.abandon_rect(), "hp do lider": LR.leader_hp_rect()}
    if ctx == "duel":
        out = {f"slot {s} {n}": LD.slot_rect(s, n) for s in LADOS for n in range(5)}
        out.update({f"lider {s}": LD.leader_rect(s) for s in LADOS})
        out["passar"] = LD.pass_rect()
        out.update({f"mao {i}/{n}": LD.hand_hit_rect(i, n) for n in range(1, 11) for i in range(n)})
        return out
    if ctx == "draft":
        out = {"pular": LR.draft_skip_rect()}
        out.update({f"carta {i}": LR.draft_card_rect(i, 3) for i in range(3)})
        out.update({f"escolher {i}": LR.draft_pick_rect(i, 3) for i in range(3)})
        return out
    if ctx == "adocao":
        out = {f"carta {i}": LH.adopt_card(i) for i in range(4)}
        out.update(LH.adopt_nav())
        return out
    out = {f"linha {s} {i}": LB.row_rect(s, i) for s in "MF" for i in range(LB.ROWS)}
    out.update({f"rolar {s} {d}": LB.scroll_button(s, d) for s in "MF" for d in (-1, 1)})
    out.update({f"racao {i}": LB.ration_chip(i) for i in range(4)})
    out.update({f"escolha {i}": LB.choice_chip(i) for i in range(2)})
    out.update({f"cancelar {i}": LB.cancel_button(i) for i in range(3)})
    out.update(LB.action_buttons())
    return out


@pytest.mark.parametrize("ctx", CONTEXTOS)
def test_caixa_do_tutorial_nao_sobrepoe_nada_clicavel(ctx):
    caixa = LPr.tutorial_rect(ctx)
    assert pygame.Rect(0, 0, W, H).contains(caixa)
    assert [n for n, r in clicaveis(ctx).items() if caixa.colliderect(r)] == []


def test_caixa_do_tutorial_no_mapa_nao_sobrepoe_nenhum_no():
    caixa = LPr.tutorial_rect("map")
    for seed in range(40):
        hub, _ = SH.make(seed, "tutorial_mapa")
        nos = hub.rc.node_rects()
        assert hub.rc.screen == "map" and nos
        assert [i for i, r in nos if caixa.colliderect(r.inflate(8, 8))] == [], seed


@pytest.mark.parametrize("ctx", CONTEXTOS)
def test_botoes_do_tutorial_ficam_dentro_da_caixa_sem_se_sobrepor(ctx):
    caixa, b = LPr.tutorial_rect(ctx), LPr.tutorial_buttons(ctx)
    assert set(b) == {"tut_ok", "tut_skip"}
    assert caixa.contains(b["tut_ok"]) and caixa.contains(b["tut_skip"])
    assert not b["tut_ok"].colliderect(b["tut_skip"])
    texto = LPr.tutorial_text_rect(ctx)
    assert caixa.contains(texto) and not any(texto.colliderect(r) for r in b.values())


@pytest.mark.parametrize("chave", sorted(FRASES))
def test_cada_frase_do_tutorial_cabe_na_caixa(chave):
    pygame.init()
    texto = Tutorial(game_content()).text(chave)
    area = LPr.tutorial_text_rect(FRASES[chave])
    linhas = font.wrap(texto, area.w)
    assert texto and linhas
    assert len(linhas) * 17 <= area.h, (chave, linhas)
    assert all(font.width(ln) <= area.w for ln in linhas), (chave, linhas)


def test_todas_as_frases_do_tutorial_estao_cobertas():
    def chaves(no, prefixo=""):
        for k, v in no.items():
            yield from chaves(v, f"{prefixo}{k}.") if isinstance(v, dict) else [prefixo + k]

    assert set(chaves(Tutorial(game_content()).texts)) == set(FRASES)


def test_tutorial_da_adocao_some_com_o_painel_de_vaga_aberto():
    hub, _ = SH.make(SEED, "tutorial_adocao")
    assert hub.tutorial.current(hub) == "adocao"
    hub.adopt.room_for = hub.adopt.cats()[0].id
    assert hub.tutorial.current(hub) is None
