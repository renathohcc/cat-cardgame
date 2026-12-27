"""Etapa A: balao, musica abaixada e fila acompanham a duracao real do audio da fala, com
`balao.duracao` como minimo."""
from __future__ import annotations

from random import Random

import pytest

from duel_helpers import load
from etapaA_helpers import DT, ROOT, TONHO, Mixer, cena, passar
from ui import audio, stage
from ui.audio import AudioManager, PygameBackend

CFG = stage.rival_cfg(TONHO)
MINIMO = 2.2
FALAS = [ln["audio"] for f in CFG["falas"].values() for ln in f["linhas"]]


@pytest.fixture(scope="module")
def content():
    return load()


class MixerComDuracao(Mixer):
    def __init__(self, segundos: float) -> None:
        super().__init__()
        self.segundos = segundos

    def length(self, sound) -> float:
        return self.segundos


def instalar(monkeypatch, be) -> None:
    monkeypatch.setattr(audio, "_current", AudioManager(be, audio.load_catalog(), rng=Random(0)))
    monkeypatch.delenv("CHAOSCATS_AUDIO", raising=False)


# ------------------------------------------------------------------ no diretor de voz
@pytest.mark.parametrize("real,esperado", [(0.0, MINIMO), (0.5, MINIMO), (MINIMO, MINIMO), (4.7, 4.7)])
def test_balao_dura_o_som_inteiro_com_o_minimo(real, esperado):
    d = stage.VoiceDirector(CFG, Random(1), MINIMO, lambda _rel: real)
    d.trigger("entrada")
    d.update(esperado - 0.01)
    assert d.balloon is not None
    d.update(0.02)
    assert d.balloon is None


def test_vitoria_espera_a_fala_longa_acabar_e_nada_corta_a_vitoria():
    duracoes = {"golpe_final": 5.0, "vitoria": 4.0}
    d = stage.VoiceDirector(CFG, Random(1), MINIMO,
                            lambda rel: duracoes.get(rel.rsplit("/", 1)[1].rsplit("_", 1)[0], 0.0))
    d.trigger("golpe_final")
    assert d.trigger("vitoria") is None
    assert d.update(4.9) is None and d.balloon.moment == "golpe_final"
    assert d.update(0.2).moment == "vitoria"
    d.new_turn()
    assert d.trigger("golpe_no_lider") is None
    d.update(3.9)
    assert d.balloon.moment == "vitoria"


# ------------------------------------------------------------------ no duelo
@pytest.mark.parametrize("real", [0.4, 5.0])
def test_balao_e_musica_abaixada_acompanham_o_audio_no_duelo(content, monkeypatch, real):
    be = MixerComDuracao(real)
    instalar(monkeypatch, be)
    c = cena(content)
    dura = max(MINIMO, real)

    def quadros(seg: float) -> None:
        for _ in range(round(seg / DT)):
            c.update(DT)
            audio.scene_music("duelo", c)
            audio.update(DT)

    quadros(dura - 0.2)
    assert c.balloon is not None
    abaixada = be.layer_volumes[0]
    quadros(0.4)
    assert c.balloon is None
    assert abaixada == pytest.approx(be.layer_volumes[0] * stage.duck(), abs=0.001)


def test_sem_como_medir_o_som_vale_o_minimo(content, monkeypatch):
    instalar(monkeypatch, Mixer())                  # backend sem `length`
    c = cena(content)
    passar(c, c.timing.balao.duracao - 0.1)
    assert c.balloon is not None
    passar(c, 0.2)
    assert c.balloon is None


# ------------------------------------------------------------------ arquivos reais
def test_as_14_falas_reais_tem_duracao_medida_pelo_mixer(monkeypatch):
    import pygame
    be = PygameBackend()
    if not be.try_init():
        pytest.skip("sem mixer de audio")
    try:
        m = AudioManager(be, audio.load_catalog(), ROOT / "assets" / "audio", Random(0))
        duracoes = {rel: m.voice_length(rel) for rel in FALAS}
        assert len(duracoes) == 14
        assert all(0.3 < s < 10 for s in duracoes.values()), duracoes
        assert m.voice_length("voz/tonho/nao_existe.ogg") == 0.0
    finally:
        pygame.mixer.quit()
