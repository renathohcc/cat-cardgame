"""Simulador de dificuldade (E1.5b, E1.7a): cada variante em memoria tem de fazer efeito e se desfazer."""
from __future__ import annotations

import copy

import pytest

import core.duel as D
from core import load_content
from core.types import FieldCat
from sim import dificuldade as F


@pytest.mark.parametrize("variante", [*F.OPS, *F.PACOTES.values(), *F.COMBOS])
def test_alavanca_tem_efeito(variante):
    F.verificar(variante)


def test_regras_trocadas_sao_desfeitas_ao_sair():
    hit, nap = D._hit_cat, FieldCat.nap_bonus_ready
    with F.aplicada("manias3"):
        assert FieldCat.nap_bonus_ready is not nap
        assert D._hit_cat is hit          # Sete vidas ja e regra do core: nao se troca mais
    assert D._hit_cat is hit and FieldCat.nap_bonus_ready is nap


def test_variante_nao_altera_o_conteudo_carregado():
    antes = load_content(F.ROOT / "data")
    base = F.conteudo("base")
    copia = copy.deepcopy((base.enemies, base.rules, base.manias, base.run))
    F.conteudo("manias3+chefe_iv2+descanso16+deck12+mapa6")
    novo = load_content(F.ROOT / "data")
    assert (novo.enemies, novo.rules, novo.manias, novo.run) == (antes.enemies, antes.rules, antes.manias, antes.run)
    assert (base.enemies, base.rules, base.manias, base.run) == copia


def test_run_e_deterministica_por_seed():
    with F.aplicada("manias3"):
        a = F.jogar_run("manias3", 1, 0, "planejador", "sorteado", "acaso", {})
        b = F.jogar_run("manias3", 1, 0, "planejador", "sorteado", "acaso", {})
    assert a == b


def test_alavanca_desconhecida_e_recusada():
    with pytest.raises(ValueError):
        F.partes("nao-existe")


def _numeros(c) -> tuple:
    """HP do Lider (run e inimigos), cura do descanso e IVs do chefe."""
    return (c.rules["run_hp"]["leader_hp"], c.rules["run_hp"]["rest_heal"],
            tuple(c.enemies[e]["lider_hp"] for e in (F.TONHO, F.IRMAOS, F.ELITE, F.CHEFE)),
            {e["carta"]: (e["iv_atk"], e["iv_hp"]) for e in c.enemies[F.CHEFE]["deck"] if "iv_atk" in e})


ORIGINAIS = {"persa": (4, 4), "maine-coon": (4, 4), "siames": (5, 5), "sphynx": (5, 5)}


def test_pre_c_volta_aos_numeros_de_antes_do_pacote():
    assert _numeros(F.conteudo("pre_c")) == (20, 8, (20, 20, 22, 25), ORIGINAIS)


def test_variante_chefe_menos_0_so_troca_os_ivs_do_chefe():
    base, v = F.conteudo("base"), F.conteudo("chefe_iv0")
    assert _numeros(v) == (*_numeros(base)[:3], ORIGINAIS)
    assert v.rules == base.rules


@pytest.mark.parametrize("variante", ["base", "chefe_iv2", "chefe_iv2+chefe_iv2", F.PACOTES["C"]])
def test_ivs_menos_2_nao_sao_aplicados_duas_vezes(variante):
    assert _numeros(F.conteudo(variante))[3] == {k: (a - 2, h - 2) for k, (a, h) in ORIGINAIS.items()}


def test_pacote_c_refeito_de_antes_bate_com_o_jogo_atual_menos_as_manias():
    base, c = F.conteudo("base"), F.conteudo(F.PACOTES["C"])
    assert (c.enemies, c.rules, c.run, c.manias) == (base.enemies, base.rules, base.run, base.manias)


@pytest.mark.parametrize("variante", ["base", "sete", "sete+sete", "base+sete+anti", "manias3",
                                      F.PACOTES["C"]])
def test_ajustes_ja_aprovados_nao_sao_aplicados_duas_vezes(variante):
    with F.aplicada(variante) as c:
        s = F._sonda_manias(c)
    assert (s["sete_perda"], s["anti_atk"], s["anti_hp"]) == (2, 1, 1)


@pytest.mark.parametrize("variante", ["manias_antigas", "pre_c"])
def test_referencia_antiga_tem_antissocial_2_e_sete_vidas_sem_perda(variante):
    with F.aplicada(variante) as c:
        s = F._sonda_manias(c)
    assert (s["sete_perda"], s["anti_atk"], s["anti_hp"]) == (0, 2, 2)


@pytest.mark.parametrize("variante", list(F.PESOS_IV))
def test_peso_do_iv_so_muda_os_divisores(variante):
    base, v = F.conteudo("base"), F.conteudo(variante)
    a, h = F.PESOS_IV[variante]
    assert v.rules["stats"] == {**base.rules["stats"], "atk_iv_divisor": a, "hp_iv_divisor": h}
    assert (v.enemies, v.manias, v.run) == (base.enemies, base.manias, base.run)
    assert (base.rules["stats"]["atk_iv_divisor"], base.rules["stats"]["hp_iv_divisor"]) == (3, 2)
