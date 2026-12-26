"""E1.5b/E1.7: alavancas de dificuldade, ajustes de manias e peso do IV. SO MEDE: nada em data/ ou core/ muda.

Uso:
  py -m sim.dificuldade ver VARIANTE [VARIANTE...] --runs 1000 --jobs 11   (exploracao, so vitoria)
  py -m sim.dificuldade completo --jobs 11        (regrava sim/dificuldade_resultado.md)
  py -m sim.dificuldade lista

  py -m sim.dificuldade jogo --jobs 11            (regrava sim/jogo_real_resultado.md: o jogo atual)
  py -m sim.dificuldade iv --jobs 11              (regrava sim/iv_peso_resultado.md: peso do IV)

VARIANTE = nomes de `OPS` unidos por "+" (ex.: "manias3+chefe_hp20+descanso16"); "base" = o jogo atual
(pacote C, mais Antissocial +1/+1 e Sete vidas perdendo 2 ATK, desde o E1.7b). "pre_c" volta aos dados
anteriores ao C e as manias antigas, e e o ponto de partida das alavancas, combinacoes e pacotes do
E1.5b; "manias_antigas" volta so as duas manias (o jogo medido no E1.7a). Alavancas de dados definem
valores absolutos (aplicar de novo nao soma); so `bat_iv1` e `elite_iv1` somam, sobre IVs que o C nao
mudou. Cada variante vale so em memoria: copia do Content (dados) e, para a regra de Dorminhoco, troca
da propriedade do core SO neste processo, desfeita na saida de `aplicada`.
`verificar` prova, em cada processo, que toda sobrescrita teve efeito antes de qualquer medida.

Vitoria da run: jogador com time de IV sorteado, draft ao acaso, inimigo sempre com a IA simples.
"Bom draft": cada carta e avaliada antes (quanto uma copia muda a vitoria de um deck sorteado contra
os inimigos da run, IA simples); o jogador pega a de maior nota e pula se nenhuma ajuda.
"""
from __future__ import annotations

import argparse
import copy
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core.duel as D  # noqa: E402
from core import (Cat, Content, cat_stats, load_content, new_run, player_deck_size,  # noqa: E402
                  player_tricks, roll_cat)
from core.duel import (apply_action, build_duel_for_tests, card_from_effect,  # noqa: E402
                       card_from_special, new_duel_vs_enemy)
from core.run import draft_pool  # noqa: E402
from core.types import Attack, DeckSpec, FieldCat  # noqa: E402
from sim import balanceamento as B  # noqa: E402
from sim import etapa1 as E  # noqa: E402
from sim import hp_persistente as H  # noqa: E402
from sim import manias as S  # noqa: E402
from sim.run import wilson, with_iv  # noqa: E402

CHEFE, ELITE = "madame-fifi-pelucia", "berenice-da-matilha"
TONHO, IRMAOS = "tonho-sem-sorte", "irmaos-pimenta"
DORM_ATK, SETE_PERDA = 3, 2
TRUQUES_ETAPA1 = ("arranhao-certeiro", "lambida-curativa", "rugido-de-guerra", "petisco-surpresa")


# ------------------------------------------------------------------ alavancas (dados)
def _inimigo(c: Content, eid: str) -> dict:
    return c.enemies[eid]


def _lider(eid: str, hp: int):
    def op(c: Content) -> None:
        _inimigo(c, eid)["lider_hp"] = hp
    return op


def _iv(eid: str, delta: int):
    def op(c: Content) -> None:
        for e in _inimigo(c, eid)["deck"]:
            for k in ("iv_atk", "iv_hp"):
                if k in e:
                    e[k] = max(1, e[k] + delta)
    return op


# IVs do chefe antes do pacote C (GDD: Siames e Sphynx 5/5)
IVS_CHEFE_ORIGINAIS = {"persa": 4, "maine-coon": 4, "siames": 5, "sphynx": 5}


def _iv_chefe(menos: int):
    """IVs do chefe = originais - `menos`, qualquer que seja o valor atual nos dados."""
    def op(c: Content) -> None:
        for e in _inimigo(c, CHEFE)["deck"]:
            if "iv_atk" in e:
                e["iv_atk"] = e["iv_hp"] = IVS_CHEFE_ORIGINAIS[e["carta"]] - menos
    return op


def _hp_run(hp: int):
    def op(c: Content) -> None:
        c.rules["run_hp"]["leader_hp"] = hp
    return op


def _sem_mania(eid: str, manter: tuple[str, ...] = ()):
    def op(c: Content) -> None:
        for e in _inimigo(c, eid)["deck"]:
            if e["carta"] not in manter:
                e.pop("mania", None)
    return op


def _tirar(eid: str, *cartas: str):
    """Tira 1 copia de cada carta citada."""
    def op(c: Content) -> None:
        deck = _inimigo(c, eid)["deck"]
        for cid in cartas:
            e = next(x for x in deck if x["carta"] == cid and x["qtd"] > 0)
            e["qtd"] -= 1
        _inimigo(c, eid)["deck"] = [x for x in deck if x["qtd"] > 0]
    return op


def _sem_regra(c: Content) -> None:
    _inimigo(c, CHEFE)["regra_propria"] = None


def _descanso(hp: int):
    def op(c: Content) -> None:
        c.rules["run_hp"]["rest_heal"] = hp
    return op


def _deck12(c: Content) -> None:
    c.rules["player_deck"] = {"cats": 12, "tricks": []}


def _varios(*ops):
    def op(c: Content) -> None:
        for f in ops:
            f(c)
    return op


def _mapa(camadas: int):
    def op(c: Content) -> None:
        c.run["mapgen"]["layers"] = camadas
    return op


def _antissocial(c: Content) -> None:
    c.manias["antissocial"]["params"] = {"atk": 1, "hp": 1}


def _sete(c: Content) -> None:
    c.manias["sete-vidas"]["params"].update(atk_perda=SETE_PERDA, atk_min=1)


def _manias_antigas(c: Content) -> None:
    """Antes do E1.7b: Antissocial +2/+2 e Sete vidas sem perder ATK (perda 0, so em memoria)."""
    c.manias["antissocial"]["params"] = {"atk": 2, "hp": 2}
    c.manias["sete-vidas"]["params"].update(atk_perda=0, atk_min=1)


def _peso_iv(atk: int, hp: int):
    def op(c: Content) -> None:
        c.rules["stats"].update(atk_iv_divisor=atk, hp_iv_divisor=hp)
    return op


def _nada(c: Content) -> None:
    return None


def _pre_c(c: Content) -> None:
    """Dados de antes do pacote C (E1.7a), inclusive as manias antigas."""
    _varios(_manias_antigas, _hp_run(20), _descanso(8), _lider(TONHO, 20), _lider(IRMAOS, 20), _lider(ELITE, 22),
            _iv_chefe(0))(c)


# nome: (descricao, funcao sobre a copia do Content)
OPS: dict[str, tuple[str, object]] = {
    "base": ("jogo atual", _nada),
    "pre_c": ("dados de antes do pacote C", _pre_c),
    "manias_antigas": ("jogo atual com as manias de antes do E1.7b", _manias_antigas),
    "sete": ("Sete vidas volta com -2 ATK (minimo 1)", _sete),
    "anti": ("Antissocial +1/+1 (era +2/+2)", _antissocial),
    "dorm": ("Dorminhoco +3 em todos os ataques depois de acordar", _nada),
    "manias3": ("os tres ajustes de manias juntos", _varios(_sete, _antissocial)),
    "chefe_hp20": ("Lider do chefe 25 -> 20", _lider(CHEFE, 20)),
    "chefe_hp15": ("Lider do chefe 25 -> 15", _lider(CHEFE, 15)),
    "chefe_iv0": ("IVs originais do chefe (-0)", _iv_chefe(0)),
    "chefe_iv1": ("IVs originais do chefe -1", _iv_chefe(1)),
    "chefe_iv2": ("IVs originais do chefe -2", _iv_chefe(2)),
    "chefe_mania2": ("chefe com mania so no Siames e no Sphynx", _sem_mania(CHEFE, ("siames", "sphynx"))),
    "chefe_mania0": ("chefe sem manias", _sem_mania(CHEFE)),
    "chefe_sem_banho": ("chefe sem a regra Banho de Espuma", _sem_regra),
    "chefe_deck10": ("chefe com 10 cartas (-1 Persa, -1 Maine Coon)", _tirar(CHEFE, "persa", "maine-coon")),
    "chefe_deck8": ("chefe sem as 4 cartas de efeito (8 cartas)",
                    _tirar(CHEFE, "pelo-de-aco", "soneca-no-sol", "lambida-curativa", "bote-no-lider")),
    "elite_hp18": ("Lider da elite 18", _lider(ELITE, 18)),
    "elite_iv1": ("IVs da elite -1", _iv(ELITE, -1)),
    "elite_mania0": ("elite sem manias", _sem_mania(ELITE)),
    "elite_deck10": ("elite com 10 cartas (-1 Vira-lata, -1 Maine Coon)", _tirar(ELITE, "vira-lata", "maine-coon")),
    "descanso12": ("descanso cura 12", _descanso(12)),
    "descanso16": ("descanso cura 16", _descanso(16)),
    "hp25": ("Lider do jogador 25", _hp_run(25)),
    "hp30": ("Lider do jogador 30", _hp_run(30)),
    "deck12": ("deck do jogador 12 gatos + 0 truques", _deck12),
    # fora da lista pedida: as batalhas comuns sao onde a maioria das runs morre
    "bat_iv1": ("IVs das duas batalhas comuns -1", _varios(_iv(TONHO, -1), _iv(IRMAOS, -1))),
    "bat_hp16": ("Lider das batalhas comuns 16", _varios(_lider(TONHO, 16), _lider(IRMAOS, 16))),
    "bat_hp12": ("Lider das batalhas comuns 12", _varios(_lider(TONHO, 12), _lider(IRMAOS, 12))),
    "irmaos_hp14": ("Lider dos Irmaos Pimenta 20 -> 14", _lider(IRMAOS, 14)),
    "irmaos_deck10": ("Irmaos Pimenta com 10 cartas (-1 Siames, -1 Vira-lata)", _tirar(IRMAOS, "siames", "vira-lata")),
    "irmaos_sem_magia": ("Irmaos Pimenta sem as 3 cartas de efeito",
                         _tirar(IRMAOS, "bote-no-lider", "rugido-de-guerra", "arranhao-certeiro")),
    "mapa6": ("mapa com 6 camadas (era 8)", _mapa(6)),
    "cura_vitoria4": ("REGRA NOVA: o Lider cura 4 depois de cada vitoria", _nada),
    "cura_vitoria8": ("REGRA NOVA: o Lider cura 8 depois de cada vitoria", _nada),
    "hp35": ("Lider do jogador 35", _hp_run(35)),
    "hp40": ("Lider do jogador 40", _hp_run(40)),
}

# peso do IV: nome -> (atk_iv_divisor, hp_iv_divisor). Divisor 5 = IV sem efeito (IVs vao de 1 a 5).
# O atual e (3, 2). Vale para os dois lados (os gatos dos inimigos tambem tem IV).
PESOS_IV = {"iv_a3h3": (3, 3), "iv_a3h4": (3, 4), "iv_a3h5": (3, 5), "iv_a4h4": (4, 4),
            "iv_a5h2": (5, 2), "iv_a5h3": (5, 3), "iv_a5h5": (5, 5)}
OPS.update({k: (f"IV: divisor de ATK {a}, de HP {h}", _peso_iv(a, h)) for k, (a, h) in PESOS_IV.items()})
HP_JOGADOR = {"hp25": 25, "hp30": 30, "hp35": 35, "hp40": 40}
CURA_VITORIA = {"cura_vitoria4": 4, "cura_vitoria8": 8}
MANIAS_OPS = ("sete", "anti", "dorm", "manias3")


def partes(var: str) -> list[str]:
    nomes = var.split("+")
    for n in nomes:
        if n not in OPS:
            raise ValueError(f"alavanca desconhecida: {n}")
    return nomes


def cura_vitoria(var: str) -> int:
    return sum(CURA_VITORIA.get(n, 0) for n in partes(var))


def curar(run, quanto: int) -> None:
    if quanto and run.status != "finished":
        run.leader_hp = min(run.leader_hp_max, run.leader_hp + quanto)


def hp_jogador(var: str) -> int | None:
    return next((HP_JOGADOR[n] for n in partes(var) if n in HP_JOGADOR), None)


def _copia(c: Content) -> Content:
    return replace(c, enemies=copy.deepcopy(c.enemies), rules=copy.deepcopy(c.rules),
                   manias=copy.deepcopy(c.manias), run=copy.deepcopy(c.run))


def congelar_base(c: Content) -> None:
    """A "base" deste simulador e o jogo da etapa 1 (pacote C), anterior a progressao (E1.9): HP do
    Lider 40 e descanso 16, Lideres 12/12/18/25, chefe IVs -2, 4 truques e nada bloqueado. Assim as
    medicoes historicas continuam reproduziveis; a progressao e medida em `sim.progressao`."""
    _varios(_hp_run(40), _descanso(16), _lider(TONHO, 12), _lider(IRMAOS, 12), _lider(ELITE, 18),
            _lider(CHEFE, 25), _iv_chefe(2))(c)
    c.rules["player_deck"] = {"cats": 8, "tricks": list(TRUQUES_ETAPA1)}
    object.__setattr__(c, "progression", None)


@lru_cache(maxsize=None)
def conteudo(var: str) -> Content:
    c = _copia(load_content(ROOT / "data"))
    congelar_base(c)
    for nome in partes(var):
        OPS[nome][1](c)
    return c


# ------------------------------------------------------------------ alavancas (regras)
_NAP_ORIGINAL = FieldCat.nap_bonus_ready


@contextmanager
def aplicada(var: str):
    """Conteudo da variante, com a regra de Dorminhoco trocada enquanto durar o bloco."""
    nomes = set(partes(var))
    try:
        if nomes & {"dorm", "manias3"}:
            FieldCat.nap_bonus_ready = property(lambda fc: fc.napped and not fc.asleep)
        yield conteudo(var)
    finally:
        FieldCat.nap_bonus_ready = _NAP_ORIGINAL


def _gato(c: Content, mania: str, iv: int = 3) -> Cat:
    return Cat(id=f"v-{mania}-{iv}", breed="maine-coon", sex="F", nature="calmo", iv_atk=iv, iv_hp=iv,
               mania=mania)


def _sonda_manias(c: Content) -> dict[str, int]:
    """Numeros observados em cenarios fixos (dependem das regras trocadas no momento)."""
    forte = _gato(c, None, 5)
    d = build_duel_for_tests(c, player_field={0: _gato(c, "sete-vidas")}, enemy_field={0: forte})
    d.sides["player"].field[0].hp = 1
    d.sides["player"].field[0].atk = 9          # folga sobre o piso, qualquer que seja o peso do IV
    atk0 = d.sides["player"].field[0].atk
    apply_action(d, Attack(0, ("slot", 0)))
    perda = atk0 - d.sides["player"].field[0].atk

    d = build_duel_for_tests(c, player_field={0: _gato(c, "dorminhoco")})
    fc = d.sides["player"].field[0]
    fc.asleep, fc.ready, fc.nap_bonus_used = False, True, True     # ja acordou e ja atacou 1 vez
    antes = d.sides["enemy"].leader_hp
    apply_action(d, Attack(0, ("leader",)))
    bonus = antes - d.sides["enemy"].leader_hp - fc.atk

    d = build_duel_for_tests(c, player_field={0: _gato(c, "antissocial")})
    fc = d.sides["player"].field[0]
    return {"sete_perda": perda, "dorm_2o_ataque": bonus,
            "anti_atk": fc.atk - fc.card.atk, "anti_hp": fc.hp_max - fc.card.hp}


@lru_cache(maxsize=None)
def verificar(var: str) -> None:
    """AssertionError se alguma alavanca da variante nao teve efeito."""
    nomes = set(partes(var))
    base = conteudo("base")
    with aplicada(var) as c:
        s = _sonda_manias(c)
        antigas = bool(nomes & {"pre_c", "manias_antigas"})
        novo_sete, novo_anti = nomes & {"sete", "manias3"}, nomes & {"anti", "manias3"}
        assert s["sete_perda"] == (SETE_PERDA if novo_sete or not antigas else 0), (var, s)
        assert s["dorm_2o_ataque"] == (DORM_ATK if nomes & {"dorm", "manias3"} else 0), (var, s)
        assert s["anti_atk"] == s["anti_hp"] == (1 if novo_anti or not antigas else 2), (var, s)
        for nome in nomes & set(PESOS_IV):
            a, h = PESOS_IV[nome]
            fraco, forte = cat_stats(c, _gato(c, None, 1)), cat_stats(c, _gato(c, None, 5))
            assert (forte.atk - fraco.atk, forte.hp - fraco.hp) == (4 // a, 4 // h), (var, nome)
        antes_do_c = conteudo("pre_c")
        for nome in nomes - {"base", "dorm"}:
            if nome in HP_JOGADOR:
                run = nova_run(var, "verificar", "sorteado")
                run.choose_node(run.available_nodes()[0]["id"])
                lado = run.start_duel(Random(1)).sides
                assert lado["player"].leader_hp == HP_JOGADOR[nome], (var, nome)
                assert lado["enemy"].leader_hp == c.enemies[run.node["inimigo"]].get(
                    "lider_hp", c.rules["duel"]["leader_hp"]), (var, nome)
                continue
            if nome in CURA_VITORIA:
                run = nova_run(var, "verificar", "sorteado")
                run.leader_hp = 1
                curar(run, cura_vitoria(var))
                assert run.leader_hp == 1 + cura_vitoria(var), (var, nome)
                continue
            if nome == "mapa6":
                assert len(new_run(c, Random(1)).layers) == 6, (var, nome)
                continue
            # valores absolutos podem coincidir com os atuais: basta mudar os atuais ou os de antes do C
            mudou = False
            for ref in (base, antes_do_c):
                d = _copia(ref)
                OPS[nome][1](d)
                mudou |= (d.enemies, d.rules, d.manias) != (ref.enemies, ref.rules, ref.manias)
            assert mudou, (var, nome)
        for eid in (CHEFE, ELITE):   # o duelo montado reflete os dados alterados
            spec = D.enemy_deck_spec(c, eid, Random(1))
            assert spec.leader_hp == c.enemies[eid].get("lider_hp")
            assert len(spec.cats) + len(spec.cards) == sum(e["qtd"] for e in c.enemies[eid]["deck"])
            assert (spec.rule is None) == (c.enemies[eid].get("regra_propria") is None)
        assert new_run(c, Random(1)).deck_size() == 12
        assert player_deck_size(c) == (12 if "deck12" in nomes else 8)


# ------------------------------------------------------------------ run
def nova_run(var: str, base: str, perfil: str):
    c = conteudo(var)
    run = new_run(c, Random(base), E.time_de_gatos(c, base, perfil))
    return run


def jogar_run(var: str, seed: int, i: int, jogador: str, perfil: str, politica: str,
              notas: dict[str, float]) -> tuple:
    """(venceu, ((camada, tipo, inimigo, venceu, hp_antes), ...)). Chamar dentro de `aplicada(var)`."""
    base = f"etapa1/{seed}/{i}"
    run = nova_run(var, base, perfil)
    escolhas = Random(f"{base}/escolhas")
    duelos = []
    while run.status != "finished":
        if run.status == "map":
            run.choose_node(H.escolher_no(run, escolhas, jogador))
        elif run.status == "duel":
            camada, tipo, inimigo, hp = run.layer + 1, run.node["tipo"], run.node["inimigo"], run.leader_hp
            d = run.start_duel(Random(f"{base}/duelo/{len(duelos) + 1}"))
            w = H.jogar_duelo(d, Random(f"{base}/ia/{len(duelos) + 1}"), jogador)
            duelos.append((camada, tipo, inimigo, w == "player", hp))
            if w is None:
                run.abandon()
            else:
                run.finish_duel(d)
                curar(run, cura_vitoria(var))
        elif run.status == "rest":
            B.tratar_descanso(run)
        elif run.status == "collar":
            run.pick_collar(escolhas.randrange(len(run.collar_options)))
        else:
            E.escolher_draft(run, escolhas, politica, notas)
    return run.result == "vitoria", tuple(duelos)


def _t_runs(a: tuple) -> list:
    var, seed, ini, fim, jogador, perfil, politica, notas = a
    verificar(var)
    with aplicada(var):
        return [jogar_run(var, seed, i, jogador, perfil, politica, notas) for i in range(ini, fim)]


def runs(ex, var: str, n: int, seed: int, jogador: str = "planejador", perfil: str = "sorteado",
         politica: str = "acaso", notas: dict | None = None) -> list:
    args = [(var, seed, i, min(i + 25, n), jogador, perfil, politica, notas or {})
            for i in range(0, n, 25)]
    return [r for bloco in ex.map(_t_runs, args) for r in bloco]


def vitorias(rs: list) -> int:
    return sum(r[0] for r in rs)


def _t_isolado(a: tuple) -> int:
    var, inimigo, jogador, seed, ini, fim = a
    verificar(var)
    wins = 0
    with aplicada(var) as c:
        for t in range(ini, fim):
            base = f"isolado/{seed}/{t}"
            run = nova_run(var, base, "sorteado")
            d = new_duel_vs_enemy(c, run.deck_spec(), inimigo, Random(f"{base}/duelo"))
            wins += H.jogar_duelo(d, Random(f"{base}/ia"), jogador) == "player"
    return wins


def isolado(ex, var: str, inimigo: str, n: int, seed: int, jogador: str = "planejador") -> float:
    args = [(var, inimigo, jogador, seed, i, min(i + 50, n)) for i in range(0, n, 50)]
    return sum(ex.map(_t_isolado, args)) / n


# ------------------------------------------------------------------ notas do draft
def _t_nota(a: tuple) -> tuple[str | None, int, int]:
    var, carta, inimigo, seed, n = a
    verificar(var)
    wins = 0
    with aplicada(var) as c:
        def pronta(cid: str):
            return card_from_special(c, cid) if cid in c.specials else card_from_effect(c, cid)

        for t in range(n):
            base = f"nota/{seed}/{inimigo}/{t}"
            extras = player_tricks(c) + ([carta] if carta else [])
            gatos = E.time_de_gatos(c, base, "sorteado")
            hp = c.rules["run_hp"]["leader_hp"]
            deck = DeckSpec(cats=gatos, cards=[pronta(x) for x in extras], leader_hp=hp, leader_hp_max=hp)
            d = new_duel_vs_enemy(c, deck, inimigo, Random(base))
            w, _ = B.jogar_duelo(d, Random(f"{base}/ia"))
            wins += w == "player"
    return carta, wins, n


def notas(ex, var: str, seed: int, n: int) -> dict[str, float]:
    c = conteudo(var)
    cartas = [None, *draft_pool(c)]
    tot: dict = {x: [0, 0] for x in cartas}
    for carta, w, m in ex.map(_t_nota, [(var, x, e, seed, n) for x in cartas for e in c.enemies]):
        tot[carta][0] += w
        tot[carta][1] += m
    zero = tot[None][0] / tot[None][1]
    return {x: tot[x][0] / tot[x][1] - zero for x in cartas if x}


# ------------------------------------------------------------------ quem comeca
def _t_primeiro(a: tuple) -> tuple[int, int]:
    var, seed, ini, fim = a
    verificar(var)
    wins = total = 0
    with aplicada(var) as c:
        for t in range(ini, fim):
            rng = Random(f"primeiro/{seed}/{t}")
            lados = []
            for _ in range(2):
                gatos = [replace(roll_cat(c, rng), id=f"c-{i}") for i in range(player_deck_size(c))]
                lados.append(DeckSpec(cats=gatos, cards=[card_from_effect(c, x) for x in player_tricks(c)]))
            first = t % 2 == 0
            w, _ = B.jogar_duelo(D.new_duel(c, rng, lados[0], lados[1], first), rng)
            if w is not None:
                total += 1
                wins += (w == "player") == first
    return wins, total


def primeiro(ex, var: str, seed: int, n: int) -> tuple[int, int]:
    res = list(ex.map(_t_primeiro, [(var, seed, i, min(i + 500, n)) for i in range(0, n, 500)]))
    return sum(r[0] for r in res), sum(r[1] for r in res)


# ------------------------------------------------------------------ manias
def _t_mania(a: tuple) -> tuple[tuple, dict]:
    var, tarefa = a
    verificar(var)
    original = S.load_content
    with aplicada(var) as c:
        S.load_content = lambda _dir: c
        try:
            chave, out = S.medir(tarefa)
        finally:
            S.load_content = original
    return (var, *chave), out


ALTERADAS = {"sete-vidas": "sete", "antissocial": "anti", "dorminhoco": "dorm"}
# pares mais fortes da medicao anterior (sim/manias_resultado.md), mais os tres alterados entre si
PARES_FIXOS = [("antissocial", "sete-vidas"), ("antissocial", "territorial"),
               ("sete-vidas", "miado-das-tres"), ("antissocial", "dorminhoco"),
               ("dorminhoco", "sete-vidas")]


def secao_manias(ex, seed: int, n: int) -> list[str]:
    c = conteudo("base")
    manias = list(c.manias)
    nome = {m: c.manias[m]["nome"] for m in manias}
    tarefas = []
    colunas = ("manias_antigas", "base", "manias3")
    for var in colunas:
        for m in ALTERADAS:
            for pol in S.POLITICAS:
                tarefas += [(var, ("solo", (m,), pol, seed, n)), (var, ("realista", (m,), pol, seed, n))]
    pares = [(x, y) for i, x in enumerate(manias) for y in manias[i + 1:]]
    for var in ("manias_antigas", "base"):
        tarefas += [(var, ("dupla", p, "posiciona", seed, n // 4)) for p in pares]
    res = dict(ex.map(_t_mania, tarefas))
    pct = lambda k: 100 * res[k]["w"] / res[k]["n"]  # noqa: E731

    L = [f"## Manias, seed {seed}: antes e agora ({n} duelos por celula, {n // 4} por par; erro ~+-"
         f"{196 * 0.5 / n ** 0.5:.1f} e ~+-{196 * 0.5 / (n // 4) ** 0.5:.1f} pontos; 50% = equilibrio)\n",
         "Deck de 12 gatos dos dois lados, IA simples, sem truques. \"IA\" nao escolhe o slot pela mania; "
         "\"posiciona\" escolhe. \"+ Dorminhoco\" e o ajuste nao aprovado, so para referencia.\n",
         "| Mania | Cenario | Politica | Antes (E1.7a) | Jogo atual | + Dorminhoco |", "|---|---|---|---|---|---|"]
    for m in ALTERADAS:
        for cen, rot in (("solo", "solo (12 x sem mania)"), ("realista", "4 no deck")):
            for pol in S.POLITICAS:
                k = (cen, (m,), pol)
                L.append(f"| {nome[m]} | {rot} | {pol} | " + " | ".join(
                    f"{pct((v, *k)):.1f}%" for v in colunas) + " |")

    def linha(p: tuple) -> str:
        k = ("dupla", p, "posiciona")
        return (f"| {nome[p[0]]} + {nome[p[1]]} | {pct(('manias_antigas', *k)):.1f}% "
                f"| {pct(('base', *k)):.1f}% |")

    ordem = lambda var: sorted(pares, key=lambda p: -pct((var, "dupla", p, "posiciona")))  # noqa: E731
    fixos = [p if p in pares else (p[1], p[0]) for p in PARES_FIXOS]
    cab = ["| Par (6 + 6 contra sem mania, posiciona) | Antes | Agora |", "|---|---|---|"]
    L += ["\n### Pares que eram os mais fortes (e os das manias alteradas)\n", *cab]
    L += [linha(p) for p in dict.fromkeys(ordem("manias_antigas")[:8] + fixos)]
    L += ["\n### 8 pares mais fortes no jogo atual\n", *cab]
    L += [linha(p) for p in ordem("base")[:8]]
    return L


# ------------------------------------------------------------------ relatorio
# Escolhidos depois da varredura (ver as secoes de alavancas e combinacoes).
ALAVANCAS = [n for n in OPS
             if n not in ("base", "pre_c", "manias_antigas", "chefe_iv0", *MANIAS_OPS, *PESOS_IV)]
COMBOS = ["pre_c+manias3+" + x for x in (
    # tudo o que foi pedido, ao maximo (mostra o teto e que o chefe deixa de ser o pior)
    "deck12+hp30+descanso16+chefe_iv2+elite_hp18",
    "hp30+descanso16+chefe_iv2+chefe_deck10+chefe_hp15+elite_hp18+elite_iv1+elite_mania0+elite_deck10",
    "deck12+hp30+chefe_iv2",
    "deck12+hp35+chefe_iv1", "deck12+hp35+chefe_iv2", "deck12+hp35+chefe_deck10",
    "deck12+hp40+chefe_iv1", "deck12+hp40+chefe_deck10",
    "deck12+hp30+bat_hp12+chefe_iv1",
    "deck12+cura_vitoria8+chefe_iv1", "deck12+cura_vitoria8+chefe_deck10",
    "deck12+cura_vitoria8+hp25+chefe_iv1",
    "hp40+cura_vitoria8+chefe_iv1", "hp40+cura_vitoria8+chefe_iv2",
    "hp40+bat_hp12+chefe_iv2+descanso16", "hp40+bat_hp12+chefe_iv2+descanso16+elite_hp18")]
PACOTES: dict[str, str] = {
    "A": "pre_c+manias3+deck12+hp35+chefe_deck10",
    "B": "pre_c+manias3+hp40+cura_vitoria8+chefe_iv1",
    "C": "pre_c+manias3+hp40+bat_hp12+chefe_iv2+descanso16+elite_hp18",
}


def pct_ic(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.1f}% ({100 * lo:.1f} a {100 * hi:.1f})"


def onde_morre(rs: list) -> tuple[Counter, Counter, dict, dict]:
    """(derrotas por camada, derrotas por inimigo, inimigo -> [vitorias, duelos], inimigo -> HP ao chegar)."""
    camada, quem, taxa, hps = Counter(), Counter(), {}, {}
    for venceu, duelos in rs:
        for cam, _tipo, ini, ganhou, hp in duelos:
            t = taxa.setdefault(ini, [0, 0])
            t[0] += ganhou
            t[1] += 1
            hps.setdefault(ini, []).append(hp)
            if not ganhou:
                camada[cam] += 1
                quem[ini] += 1
    return camada, quem, taxa, hps


def secao_varredura(ex, titulo: str, variantes: list[str], n: int, seed: int) -> list[str]:
    ref = vitorias(runs(ex, "pre_c+manias3", n, seed)) / n
    L = [f"## {titulo} ({n} runs por linha, planejador, com os tres ajustes de manias)\n",
         "| Variante | Vitoria da run (IC 95%) | Ganho sobre manias3 (pontos) | Chegou ao chefe | "
         "Venceu o chefe quando chegou |", "|---|---|---|---|---|"]
    for var in variantes:
        rs = runs(ex, var, n, seed)
        v = vitorias(rs)
        chefe = onde_morre(rs)[2].get(CHEFE, [0, 0])
        desc = " / ".join(OPS[x][0] for x in partes(var)
                          if x not in ("pre_c", "manias3")) or OPS["manias3"][0]
        L.append(f"| `{var}`: {desc} | {pct_ic(v, n)} | {100 * (v / n - ref):+.1f} | "
                 f"{100 * chefe[1] / n:.1f}% | {100 * chefe[0] / max(1, chefe[1]):.1f}% |")
        print(L[-1], flush=True)
    return L


JOGO_REAL = {"Jogo real": "base", "Antes do E1.7b (manias antigas)": "manias_antigas"}
PACOTES_E15B = {"Antes do C (sem ajustes)": "pre_c", "Antes do C + manias3": "pre_c+manias3", **PACOTES}


def secao_pacotes(ex, a, lista: dict[str, str]) -> list[str]:
    nomes_ini = {e: conteudo("base").enemies[e]["nome"] for e in conteudo("base").enemies}
    res = {k: runs(ex, v, a.runs_pacote, a.seed) for k, v in lista.items()}
    n = a.runs_pacote
    L = ["## Pacotes\n"] + [f"- **{k}** = `{v}`: " + "; ".join(OPS[x][0] for x in partes(v))
                            for k, v in lista.items()]
    L += [f"\n### Vitoria da run ({n} runs, seed {a.seed}; confirmacao com seed {a.seed + 1})\n",
          "| Pacote | Planejador | Planejador, seed 2 | IA simples |", "|---|---|---|---|"]
    for k, v in lista.items():
        s2 = vitorias(runs(ex, v, n, a.seed + 1))
        simples = vitorias(runs(ex, v, n, a.seed, "simples"))
        L.append(f"| {k} | {pct_ic(vitorias(res[k]), n)} | {100 * s2 / n:.1f}% | {100 * simples / n:.1f}% |")
    L += ["\n### Onde a run morre (% de todas as runs, por camada; planejador)\n",
          "| Pacote | " + " | ".join(f"c{i}" for i in range(1, 9)) + " | venceu |", "|---|" + "---|" * 9]
    for k, rs in res.items():
        cam = onde_morre(rs)[0]
        L.append(f"| {k} | " + " | ".join(f"{100 * cam[i] / n:.1f}" for i in range(1, 9))
                 + f" | {100 * vitorias(rs) / n:.1f} |")
    L += ["\n### Onde a run morre (por inimigo): % das runs que morrem nele / vitoria no duelo quando "
          "chega / HP medio ao chegar\n",
          "| Pacote | " + " | ".join(nomes_ini.values()) + " |", "|---|" + "---|" * len(nomes_ini)]
    for k, rs in res.items():
        _, quem, taxa, hps = onde_morre(rs)
        L.append(f"| {k} | " + " | ".join(
            f"{100 * quem[e] / n:.1f}% / {100 * taxa[e][0] / taxa[e][1]:.0f}% / {sum(hps[e]) / len(hps[e]):.1f}"
            if e in taxa else "-" for e in nomes_ini) + " |")
    L += [f"\n### Dificuldade intrinseca: duelo isolado, HP cheio, sem draft ({a.duelos_isolado} duelos, "
          "planejador). Menor = mais dificil\n",
          "| Pacote | " + " | ".join(nomes_ini.values()) + " |", "|---|" + "---|" * len(nomes_ini)]
    for k, v in lista.items():
        L.append(f"| {k} | " + " | ".join(
            f"{100 * isolado(ex, v, e, a.duelos_isolado, a.seed):.0f}%" for e in nomes_ini) + " |")

    L += [f"\n### Vantagem do time 5/5 (meta 15 a 20 pontos; {n} runs, HP persistente)\n",
          "| Pacote | Jogador | Sorteado | 5/5 | Vantagem |", "|---|---|---|---|---|"]
    for k, v in lista.items():
        for jog in ("planejador", "simples"):
            s = vitorias(res[k] if jog == "planejador" else runs(ex, v, n, a.seed, jog))
            f = vitorias(runs(ex, v, n, a.seed, jog, "5/5"))
            L.append(f"| {k} | {jog} | {100 * s / n:.1f}% | {100 * f / n:.1f}% | {100 * (f - s) / n:+.1f} |")

    L += [f"\n### Bom draft menos draft ao acaso (meta >= 15; notas com {a.duelos_nota} duelos por inimigo)\n",
          "| Pacote | Jogador | bom | acaso | pular | ruim | bom - acaso |", "|---|---|---|---|---|---|---|"]
    tabelas = {}
    for k, v in lista.items():
        tabelas[k] = notas(ex, v, a.seed + 100, a.duelos_nota)
        for jog in ("planejador", "simples"):
            p = {"acaso": vitorias(res[k] if jog == "planejador" else runs(ex, v, n, a.seed, jog))}
            for pol in ("bom", "pular", "ruim"):
                p[pol] = vitorias(runs(ex, v, n, a.seed, jog, politica=pol, notas=tabelas[k]))
            q = {x: 100 * y / n for x, y in p.items()}
            L.append(f"| {k} | {jog} | {q['bom']:.1f}% | {q['acaso']:.1f}% | {q['pular']:.1f}% | "
                     f"{q['ruim']:.1f}% | {q['bom'] - q['acaso']:+.1f} |")
    primeira = next(iter(lista))
    L += [f"\nNotas das cartas em {primeira} (pontos): " + ", ".join(
        f"{c} {100 * x:+.1f}" for c, x in sorted(tabelas[primeira].items(), key=lambda t: -t[1])) + "."]

    L += [f"\n### Quem comeca (alvo 48 a 55%; {a.duelos_primeiro} duelos espelhados, IA simples)\n",
          "O espelho nao usa inimigos, descanso nem HP extra do jogador: so os ajustes de manias e o "
          "tamanho do deck mudam o numero, entao vale para todos os pacotes.\n",
          "| Manias | Deck | seed 1 | seed 2 |", "|---|---|---|---|"]
    for man, mv in (("jogo atual", "base"), ("antes do E1.7b", "manias_antigas")):
        for deck, v in (("8+4", mv), ("12+0", f"{mv}+deck12")):
            cel = [pct_ic(*primeiro(ex, v, s, a.duelos_primeiro)) for s in (a.seed, a.seed + 1)]
            L.append(f"| {man} | {deck} | " + " | ".join(cel) + " |")
    return L


def completo(a) -> str:
    md = [f"# E1.5b: dificuldade e manias (seed {a.seed})\n",
          "Gerado por `py -m sim.dificuldade completo`. So medicao: data/, core/ e ui/ nao mudam. "
          f"Erro de uma vitoria de run perto de 30%: ~+-{196 * (0.21 / a.runs) ** 0.5:.1f} pontos com "
          f"{a.runs} runs, ~+-{196 * (0.21 / a.runs_pacote) ** 0.5:.1f} com {a.runs_pacote}.\n"]
    with ProcessPoolExecutor(a.jobs) as ex:
        base = runs(ex, "pre_c", a.runs, a.seed)
        md += [f"Referencia sem nenhum ajuste (`pre_c`, {a.runs} runs, planejador): "
               f"{pct_ic(vitorias(base), a.runs)}.\n"]
        def gravar() -> None:
            a.saida.write_text("\n".join(md) + "\n", encoding="utf-8")

        md += secao_varredura(ex, "Alavancas isoladas", ["pre_c+manias3"]
                              + [f"pre_c+manias3+{x}" for x in ALAVANCAS],
                              a.runs, a.seed) + [""]
        gravar()
        md += secao_varredura(ex, "Combinacoes", COMBOS, a.runs, a.seed) + [""]
        gravar()
        md += secao_pacotes(ex, a, PACOTES_E15B) + [""]
        gravar()
        md += secao_manias(ex, a.seed, a.duelos_mania)
    return "\n".join(md) + "\n"


def jogo_real(a) -> str:
    md = [f"# E1.7b: o jogo real (seed {a.seed}, {a.runs_pacote} runs)\n",
          "Gerado por `py -m sim.dificuldade jogo`. So medicao.\n"]
    with ProcessPoolExecutor(a.jobs) as ex:
        md += secao_pacotes(ex, a, JOGO_REAL) + [""]
        a.saida.write_text("\n".join(md) + "\n", encoding="utf-8")
        for seed in (a.seed, a.seed + 1):
            md += secao_manias(ex, seed, a.duelos_mania) + [""]
    return "\n".join(md) + "\n"


def peso_iv(a) -> str:
    """Vantagem do 5/5 e vitoria da run para cada peso do IV (em memoria, sobre o jogo atual)."""
    n = a.runs_pacote
    md = [f"# E1.7b: peso do IV (seeds {a.seed} e {a.seed + 1}, {n} runs por celula)\n",
          "Gerado por `py -m sim.dificuldade iv`. So medicao: nada em data/ ou core/ muda. Bonus de IV = "
          "(IV - 1) // divisor, nos gatos dos dois lados. Meta da vantagem: 15 a 20 pontos.\n",
          "| Variante (ATK/HP) | Bonus do 5 (ATK/HP) | Jogador | Seed | Sorteado | 5/5 | Vantagem | "
          "Chefe quando chega | Elite quando chega |", "|---|---|---|---|---|---|---|---|---|"]
    with ProcessPoolExecutor(a.jobs) as ex:
        for var in ("base", *PESOS_IV):
            div_a, div_h = PESOS_IV.get(var, (3, 2))
            for jog in ("planejador", "simples"):
                for seed in (a.seed, a.seed + 1):
                    rs = runs(ex, var, n, seed, jog)
                    s, f = vitorias(rs), vitorias(runs(ex, var, n, seed, jog, "5/5"))
                    taxa = onde_morre(rs)[2]
                    chega = [100 * taxa[e][0] / taxa[e][1] if e in taxa else 0 for e in (CHEFE, ELITE)]
                    md.append(f"| `{var}` {div_a}/{div_h} | +{4 // div_a} / +{4 // div_h} | {jog} | {seed} | "
                              f"{100 * s / n:.1f}% | {100 * f / n:.1f}% | {100 * (f - s) / n:+.1f} | "
                              f"{chega[0]:.0f}% | {chega[1]:.0f}% |")
                    print(md[-1], flush=True)
                    a.saida.write_text("\n".join(md) + "\n", encoding="utf-8")
    return "\n".join(md) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sim.dificuldade")
    ap.add_argument("modo", choices=("ver", "completo", "jogo", "iv", "lista"))
    ap.add_argument("variantes", nargs="*")
    ap.add_argument("--runs", type=int, default=1000)
    ap.add_argument("--runs-pacote", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--duelos-isolado", type=int, default=1000)
    ap.add_argument("--duelos-nota", type=int, default=1000)
    ap.add_argument("--duelos-primeiro", type=int, default=10000)
    ap.add_argument("--duelos-mania", type=int, default=4000)
    ap.add_argument("--saida", type=Path, default=None)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.modo == "lista":
        print("\n".join(f"{k}: {v[0]}" for k, v in OPS.items()))
    elif a.modo == "ver":
        with ProcessPoolExecutor(a.jobs) as ex:
            for var in a.variantes:
                rs = runs(ex, var, a.runs, a.seed)
                taxa = onde_morre(rs)[2]
                print(f"{var}: {pct_ic(vitorias(rs), a.runs)} | " + " ".join(
                    f"{e.split('-')[0]} {100 * w / m:.0f}%({100 * m / a.runs:.0f})" for e, (w, m) in taxa.items()),
                    flush=True)
    else:
        nome, gerar = {"jogo": ("jogo_real_resultado.md", jogo_real), "iv": ("iv_peso_resultado.md", peso_iv),
                       "completo": ("dificuldade_resultado.md", completo)}[a.modo]
        a.saida = a.saida or ROOT / "sim" / nome
        texto = gerar(a)
        a.saida.write_text(texto, encoding="utf-8")
        print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
