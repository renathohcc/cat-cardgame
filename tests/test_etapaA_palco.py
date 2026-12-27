"""Etapa A: regras de apresentacao puras (ui.stage): falas, niveis de golpe, desespero,
sequencia e camadas de musica."""
from __future__ import annotations

from random import Random

import pytest

from etapaA_helpers import TONHO, Fixo
from ui import stage

CFG = stage.rival_cfg(TONHO)
DUR = 2.2


def diretor(rng=None, cfg=CFG):
    return stage.VoiceDirector(cfg, rng or Random(7), DUR)


def calar(d) -> None:
    d.update(DUR + 0.1)


def textos(momento: str) -> set[str]:
    return {ln["texto"] for ln in CFG["falas"][momento]["linhas"]}


# ------------------------------------------------------------------ chances
@pytest.mark.parametrize("momento", ["carta_forte", "perde_gato"])
@pytest.mark.parametrize("sorteio,fala", [(0.0, True), (0.32, True), (0.33, False), (0.99, False)])
def test_fala_de_um_em_tres_respeita_o_sorteio_injetado(momento, sorteio, fala):
    got = diretor(Fixo(sorteio)).trigger(momento)
    assert (got is not None) is fala


@pytest.mark.parametrize("momento", ["carta_forte", "perde_gato"])
def test_um_em_tres_sai_perto_de_um_terco_com_seed_fixa(momento):
    d, n = diretor(Random(11)), 0
    for _ in range(3000):
        d.new_turn()
        n += d.trigger(momento) is not None
    assert 0.29 < n / 3000 < 0.37


@pytest.mark.parametrize("momento", ["entrada", "golpe_no_lider", "lider_em_perigo", "golpe_final",
                                     "vitoria", "derrota"])
def test_momentos_de_sempre_falam_mesmo_com_o_pior_sorteio(momento):
    got = diretor(Fixo(0.999999)).trigger(momento)
    assert got is not None and got.text in textos(momento)


def test_mesma_seed_mesmas_falas():
    def rodar():
        d, out = diretor(Random(3)), []
        for i in range(60):
            d.new_turn()
            got = d.trigger(("carta_forte", "perde_gato", "golpe_no_lider")[i % 3])
            out.append(got and got.text)
        return out

    assert rodar() == rodar()


# ------------------------------------------------------------------ limite por turno
def test_no_maximo_uma_voz_por_turno():
    d = diretor()
    assert d.trigger("golpe_no_lider")
    calar(d)
    for momento in ("golpe_no_lider", "carta_forte", "perde_gato", "lider_em_perigo", "golpe_final"):
        d.rng = Fixo(0.0)
        assert d.trigger(momento) is None, momento
    d.new_turn()
    assert d.trigger("golpe_no_lider")


def test_entrada_vitoria_e_derrota_ficam_fora_do_limite():
    d = diretor()
    assert d.trigger("entrada")
    calar(d)
    assert d.trigger("golpe_no_lider"), "a entrada nao pode gastar a voz do turno"
    calar(d)
    assert d.trigger("vitoria")
    calar(d)
    assert d.trigger("derrota")


def test_sorteio_perdido_nao_gasta_a_voz_do_turno():
    d = diretor(Fixo(0.9))
    assert d.trigger("carta_forte") is None
    assert d.trigger("golpe_no_lider")


# ------------------------------------------------------------------ sem repetir e uma vez
@pytest.mark.parametrize("momento", ["entrada", "carta_forte", "golpe_no_lider", "perde_gato", "golpe_final"])
def test_nunca_repete_a_ultima_linha_do_momento(momento):
    d = diretor(Random(5))
    if CFG["falas"][momento]["chance"] < 1:
        cfg = {**CFG, "falas": {momento: {**CFG["falas"][momento], "chance": 1.0}}}
        d = diretor(Random(5), cfg)
    ditas = []
    for _ in range(50):
        d.new_turn()
        calar(d)
        ditas.append(d.trigger(momento).text)
    assert all(a != b for a, b in zip(ditas, ditas[1:]))
    assert set(ditas) == textos(momento)


def test_falas_de_uma_linha_podem_repetir():
    d = diretor()
    a = d.trigger("vitoria").text
    calar(d)
    assert d.trigger("vitoria").text == a


def test_lider_em_perigo_uma_vez_por_duelo():
    d = diretor()
    assert d.trigger("lider_em_perigo")
    for _ in range(5):
        calar(d)
        d.new_turn()
        assert d.trigger("lider_em_perigo") is None
    assert diretor().trigger("lider_em_perigo"), "outro duelo volta a falar"


# ------------------------------------------------------------------ balao e fila
def test_balao_some_depois_da_duracao():
    d = diretor()
    d.trigger("entrada")
    d.update(DUR - 0.01)
    assert d.balloon is not None
    d.update(0.02)
    assert d.balloon is None


@pytest.mark.parametrize("fim", ["vitoria", "derrota"])
def test_vitoria_e_derrota_esperam_o_balao_atual_e_depois_saem(fim):
    d = diretor()
    primeiro = d.trigger("golpe_final")
    assert d.trigger(fim) is None
    assert d.balloon.text == primeiro.text
    depois = d.update(DUR + 0.1)
    assert depois is not None and depois.text in textos(fim)
    assert d.balloon.text == depois.text


@pytest.mark.parametrize("cfg", [None, {}, {"falas": {}}])
def test_rival_sem_falas_fica_calado(cfg):
    d = stage.VoiceDirector(cfg, Random(1), DUR)
    for momento in CFG["falas"]:
        assert d.trigger(momento) is None
    assert d.balloon is None


@pytest.mark.parametrize("rival", ["berenice-da-matilha", None, "nao-existe"])
def test_rival_sem_palco_usa_o_beco(rival):
    assert stage.rival_cfg(rival) is None
    assert stage.scenario(rival) == "beco"


def test_os_irmaos_pimenta_tem_palco_proprio_no_telhado():
    assert stage.rival_cfg("irmaos-pimenta") is not None
    assert stage.scenario("irmaos-pimenta") == "telhado"


# ------------------------------------------------------------------ niveis de golpe
@pytest.mark.parametrize("dano,nivel", [(1, "leve"), (2, "leve"), (3, "medio"), (4, "medio"),
                                        (5, "forte"), (12, "forte")])
def test_nivel_do_golpe_nos_limites(dano, nivel):
    assert stage.hit_level(dano, False) == nivel


@pytest.mark.parametrize("dano", [1, 2, 4, 5, 20])
def test_golpe_que_derruba_o_lider_e_final_com_qualquer_dano(dano):
    assert stage.hit_level(dano, True) == "final"


# ------------------------------------------------------------------ desespero e sequencia
@pytest.mark.parametrize("hp,hp_max,sim", [(6, 20, True), (7, 20, False), (3, 10, True), (4, 10, False),
                                           (9, 30, True), (10, 30, False), (4, 14, True), (5, 14, False),
                                           (20, 20, False), (1, 20, True)])
def test_desesperado_com_30_por_cento_ou_menos(hp, hp_max, sim):
    assert stage.is_desperate(hp, hp_max) is sim


@pytest.mark.parametrize("n,texto", [(0, None), (1, None), (2, "DUPLO!"), (3, "TRIPLO!"), (5, "TRIPLO!")])
def test_texto_de_derrotas_seguidas(n, texto):
    assert stage.sequence_label(n) == texto


# ------------------------------------------------------------------ camadas
def ganhos(turno, lideres=((20, 20), (20, 20))) -> dict[str, float]:
    return {arq.split("_")[-1].removesuffix(".ogg"): g for arq, g in stage.music_layers(turno, list(lideres))}


@pytest.mark.parametrize("turno,percussao", [(1, 0.0), (2, 0.0), (3, 1.0), (8, 1.0)])
def test_percussao_entra_no_terceiro_turno(turno, percussao):
    g = ganhos(turno)
    assert g == {"base": 1.0, "percussao": percussao, "tensao": 0.0}


@pytest.mark.parametrize("lideres", [[(6, 20), (20, 20)], [(20, 20), (6, 20)], [(3, 10), (20, 20)]])
def test_tensao_com_qualquer_lider_em_perigo_mesmo_no_turno_1(lideres):
    assert ganhos(1, lideres)["tensao"] == 1.0


def test_tensao_fora_com_lider_acima_de_30_por_cento():
    assert ganhos(5, [(7, 20), (20, 20)])["tensao"] == 0.0
