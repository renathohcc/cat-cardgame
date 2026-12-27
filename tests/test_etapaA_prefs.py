"""Etapa A: `volume_voz` e `reduzir_efeitos` salvos nas preferencias e respeitados; forca do
golpe crescendo com o nivel."""
from __future__ import annotations

import asyncio
import json
from random import Random

import pygame
import pytest

from duel_helpers import fc, load
from etapaA_helpers import DT, Mixer, assentar, atacar, cena, passar
from ui import audio, layout_opts as LO
from ui.audio import AudioManager
from ui.controller import Controller
from ui.options import Options, OptionsScreen
from ui.render import UIState, draw_frame
from ui.theme import H, W

FALA = "voz/tonho/entrada_1.ogg"


@pytest.fixture(scope="module")
def content():
    return load()


@pytest.fixture(autouse=True)
def som(monkeypatch):
    be = Mixer()
    monkeypatch.setattr(audio, "_current", AudioManager(be, audio.load_catalog(), rng=Random(0)))
    monkeypatch.delenv("CHAOSCATS_AUDIO", raising=False)
    return be


def gerente(path, be=None) -> AudioManager:
    return audio.install(AudioManager(be or Mixer(), audio.load_catalog(), rng=Random(0), prefs_path=path))


def ler(p) -> dict:
    return json.loads(p.read_text("utf-8"))


# ------------------------------------------------------------------ volume da voz
def test_volume_da_voz_comeca_em_90_por_cento(tmp_path):
    be = Mixer()
    m = gerente(tmp_path / "prefs.json", be)
    assert m.volume_of("voz") == pytest.approx(0.9)
    assert m.voice(FALA) is True
    assert be.voices == [("entrada_1.ogg", pytest.approx(0.9))]


def test_volume_da_voz_e_gravado_relido_e_usado(tmp_path):
    p = tmp_path / "prefs.json"
    m = gerente(p)
    m.set_volume("voz", 0.3)
    assert m.save_prefs()
    assert ler(p)["volume_voz"] == pytest.approx(0.3)
    be = Mixer()
    novo = gerente(p, be)
    assert novo.volume_of("voz") == pytest.approx(0.3)
    novo.voice(FALA)
    assert be.voices[0][1] == pytest.approx(0.3)


@pytest.mark.parametrize("cru,esperado", [(5, 1.0), (-1, 0.0), ("alto", 0.9), (True, 0.9), (None, 0.9)])
def test_volume_de_voz_invalido_ou_fora_da_faixa_nas_prefs(tmp_path, cru, esperado):
    p = tmp_path / "prefs.json"
    p.write_text(json.dumps({"version": 1, "volume_voz": cru}), "utf-8")
    assert gerente(p).volume_of("voz") == pytest.approx(esperado)


@pytest.mark.parametrize("como", ["zero", "mudo"])
def test_voz_no_zero_ou_mudo_nao_toca(tmp_path, como):
    be = Mixer()
    m = gerente(tmp_path / "prefs.json", be)
    if como == "zero":
        m.set_volume("voz", 0.0)
    else:
        m.toggle_mute()
    assert m.voice(FALA) is False and be.voices == []


def test_voz_nao_mexe_na_musica_nem_nos_efeitos(tmp_path):
    m = gerente(tmp_path / "prefs.json")
    antes = (m.volume_of("musica"), m.volume_of("efeitos"))
    m.set_volume("voz", 0.1)
    assert (m.volume_of("musica"), m.volume_of("efeitos")) == antes


def test_menu_de_opcoes_tem_a_linha_voz_e_ajusta(tmp_path):
    p = tmp_path / "prefs.json"
    m = gerente(p)
    tela = OptionsScreen(Options(p))
    assert "voz" in LO.ROWS and "voz" in LO.VOL_ROWS
    tela.click(("opt_vol", "voz", -1))
    assert m.volume_of("voz") == pytest.approx(0.8)
    tela.click(("opt_vol_set", "voz", 0.5))
    assert m.volume_of("voz") == pytest.approx(0.5)
    tela.focus = LO.ROWS.index("voz")
    tela.key(pygame.K_LEFT)
    assert m.volume_of("voz") == pytest.approx(0.4)


# ------------------------------------------------------------------ reduzir efeitos: prefs
def test_reduzir_efeitos_comeca_desligado(tmp_path):
    o = Options(tmp_path / "prefs.json")
    ui = UIState()
    o.apply(ui)
    assert o.reduce is False and ui.reduce_effects is False


def test_reduzir_efeitos_e_gravado_relido_e_aplicado(tmp_path):
    p = tmp_path / "prefs.json"
    Options(p).set_reduce(True)
    assert ler(p)["reduzir_efeitos"] is True
    ui = UIState()
    Options(p).apply(ui)
    assert ui.reduce_effects is True


def test_as_duas_prefs_novas_convivem_com_as_antigas(tmp_path):
    p = tmp_path / "prefs.json"
    m = gerente(p)
    m.set_volume("voz", 0.2)
    m.set_volume("musica", 0.4)
    m.save_prefs()
    Options(p).set_reduce(True)
    Options(p).set_speed("2x")
    m.save_prefs()
    raw = ler(p)
    assert (raw["volume_voz"], raw["music"], raw["reduzir_efeitos"], raw["enemy_speed"]) == (0.2, 0.4, True, "2x")


def test_menu_de_opcoes_liga_e_desliga_reduzir_efeitos(tmp_path):
    p = tmp_path / "prefs.json"
    tela = OptionsScreen(Options(p))
    tela.click(("opt_reduce",))
    assert Options(p).reduce is True
    tela.click(("opt_reduce",))
    assert Options(p).reduce is False


def test_linhas_das_opcoes_e_botao_voltar_cabem_na_tela_sem_se_sobrepor():
    linhas = [LO.row_y(i) for i in range(len(LO.ROWS))]
    assert all(b - a >= LO.BTN_H for a, b in zip(linhas, linhas[1:]))
    assert pygame.Rect(0, 0, W, H).contains(LO.panel()) and LO.panel().contains(LO.back_rect())


def test_o_loop_do_duelo_leva_reduzir_efeitos_das_prefs_ao_controlador(monkeypatch, prefs_dir):
    from ui.app import run
    (prefs_dir / "prefs.json").write_text(json.dumps({"version": 1, "reduzir_efeitos": True}), "utf-8")
    vistos, frames = [], [0]
    real_flip, real_update = pygame.display.flip, Controller.update

    def update(self, dt):
        vistos.append(self.reduce_effects)
        real_update(self, dt)

    def flip():
        real_flip()
        frames[0] += 1
        if frames[0] >= 4:
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    monkeypatch.setattr(Controller, "update", update)
    monkeypatch.setattr(pygame.display, "flip", flip)
    asyncio.run(run(1, None))
    assert vistos and all(vistos)


# ------------------------------------------------------------------ reduzir efeitos: na tela
def golpe(content, dano: int, reduzir: bool, hp: int = 40):
    """Ataca o Lider e devolve (controlador no quadro do impacto)."""
    c = cena(content, player_field={0: fc(dano, 9)}, enemy_leader_hp=hp)
    c.reduce_effects = reduzir
    passar(c, c.timing.balao.duracao + 0.2)
    atacar(c)
    for _ in range(600):
        c.update(DT)
        if any(f.kind == "float" and f.age >= 0 for f in c.fx):
            return c
    raise AssertionError("sem impacto")


def quadro(c, reduzir: bool) -> bytes:
    surf, ui = pygame.Surface((W, H)), UIState()
    ui.reduce_effects = reduzir
    draw_frame(surf, c, ui)
    return pygame.image.tobytes(surf, "RGB")


@pytest.mark.parametrize("reduzir,treme", [(False, True), (True, False)])
def test_reduzir_efeitos_desliga_o_tremor(content, reduzir, treme):
    pygame.init()
    c = golpe(content, 6, reduzir)
    c.shake, c.shake_age = (12, 1.0), 0.0
    mudou = False
    for idade in (0.01, 0.05, 0.09, 0.13):
        c.shake_age = idade
        com = quadro(c, reduzir)
        guardado, c.shake = c.shake, None
        mudou |= com != quadro(c, reduzir)
        c.shake = guardado
    assert mudou is treme


@pytest.mark.parametrize("reduzir,clarao", [(False, True), (True, False)])
def test_reduzir_efeitos_desliga_o_clarao(content, reduzir, clarao):
    pygame.init()
    c = golpe(content, 6, reduzir)
    c.shake = None
    assert any(f.kind == "flash" for f in c.fx)
    com = quadro(c, reduzir)
    c.fx = [f for f in c.fx if f.kind != "flash"]
    assert (com != quadro(c, reduzir)) is clarao


@pytest.mark.parametrize("reduzir", [False, True])
def test_reduzir_efeitos_no_golpe_final_sem_camera_lenta_nem_explosao(content, reduzir):
    c = cena(content, player_field={0: fc(5, 9)}, enemy_leader_hp=3)
    c.reduce_effects = reduzir
    atacar(c)
    lento, explosao = [], []

    def cada(k):
        lento.append(k.slow_t > 0)
        explosao.append(any(f.kind == "golpe" and f.color == "explosao" for f in k.fx))

    assentar(c, cada=cada)
    assert any(lento) is (not reduzir)
    assert any(explosao) is (not reduzir)
    assert c.music_cut, "a musica corta de qualquer jeito (nao e efeito visual)"


# ------------------------------------------------------------------ forca por nivel
def forca(content, dano: int, hp: int = 40) -> tuple[float, float]:
    c = golpe(content, dano, False, hp)
    return (c.shake[0] if c.shake else 0.0), c.hitstop_t


def test_tremor_cresce_com_o_nivel_do_golpe_no_lider(content):
    leve, medio, forte = (forca(content, d)[0] for d in (2, 4, 5))
    assert leve <= medio < forte, (leve, medio, forte)


def test_golpe_forte_pausa_mais_que_o_leve_e_o_medio(content):
    leve, medio, forte = (forca(content, d)[1] for d in (2, 4, 5))
    assert forte > max(leve, medio)
