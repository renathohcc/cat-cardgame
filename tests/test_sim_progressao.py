"""Simulador das metas da progressao (sim.progressao): perfis, variantes em memoria e determinismo."""
from __future__ import annotations

from random import Random

import pytest

from core import load_content
from sim import progressao as P

VAR = P.parse_var("x:irmaos_estreia=10,chefe_iv=-2,hp_bonus=4,iv_ini_max=3")[1]


def _perfil(perfil: str, var=()):
    return P.montar(P.conteudo(var), var, perfil, Random(f"t/{perfil}"))


@pytest.mark.parametrize("perfil", P.PERFIS)
def test_perfil_monta_deck_de_8_no_estagio_certo(perfil):
    deck, progress, estagio, reserva = _perfil(perfil)
    assert len(deck) == 8 and len({c.id for c in deck}) == 8
    assert estagio == ("estreia" if perfil.startswith("estreia") else "liga")
    assert progress["estreia_vencida"] is (estagio == "liga")


def test_perfis_seguem_a_secao_5_da_especificacao():
    deck, progress, _, _ = _perfil("5-runs")
    assert progress["hp_level"] == 2 and sum(c.mania is not None for c in deck) == 6
    assert sum((c.iv_atk, c.iv_hp) == (3, 3) for c in deck) == 3
    deck, progress, _, _ = _perfil("10-runs")
    assert progress["hp_level"] == 4
    assert sum(min(c.iv_atk, c.iv_hp) >= 3 for c in deck) == 6


def test_hp_estreia_entra_nos_dados_em_memoria():
    assert P.conteudo((("hp_estreia", 32),)).progression["estreia"]["run_hp"] == 32


def test_tutorial_do_simulador_pode_descansar_na_camada_2():
    deck, progress, estagio, reserva = _perfil("estreia-tutorial")
    assert all(c.mania and c.id not in {g.id for g in deck} for c in reserva)
    run = P.new_run(P.conteudo(), Random(1), deck, stage=estagio, progress=progress, tutorial=True,
                    reserve=reserva)
    assert "descanso" in {n["tipo"] for n in run.map_layers()[1]["nodes"]}


def test_variante_vale_so_em_memoria():
    antes = load_content(P.ROOT / "data")
    v = P.conteudo(VAR)
    assert v.progression["estreia"]["leader_hp"]["irmaos-pimenta"] == 10
    assert v.progression["start"]["iv_max"] == 3
    assert [u["hp"] for u in v.progression["hp_upgrades"]] == [
        u["hp"] + 4 for u in antes.progression["hp_upgrades"]]
    depois = load_content(P.ROOT / "data")
    assert (depois.progression, depois.enemies, depois.rules, depois.run) == (
        antes.progression, antes.enemies, antes.rules, antes.run)


def test_chave_desconhecida_e_recusada():
    with pytest.raises(ValueError):
        P.parse_var("x:nao_existe=1")


@pytest.mark.parametrize("perfil", ["estreia-tutorial", "10-runs"])
def test_run_do_simulador_e_deterministica_por_seed(perfil):
    a = P.uma_run((), perfil, "planejador", 1, 0)
    assert a == P.uma_run((), perfil, "planejador", 1, 0)


def test_carreira_comeca_na_estreia_e_e_deterministica():
    a = P.carreira((), "simples", 1, 0, 4)
    assert a == P.carreira((), "simples", 1, 0, 4)
    assert a[0]["estagio"] == "estreia" and a[0]["hp"] == 20
