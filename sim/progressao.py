"""Metas da progressao (E1.9, especificacao 2026-12-25, secao 5). SO MEDE: data/ e core/ nao mudam.

Uso:
  py -m sim.progressao metas --runs 2000 --seed 1 --jobs 12 [--jogadores planejador simples]
  py -m sim.progressao metas --runs 1000 --var "nome:chave=valor,chave=valor" [--var ...]
  py -m sim.progressao carreira --carreiras 300 --runs-por-carreira 20 --jobs 12 [--var ...]
  py -m sim.progressao chaves

`--var` troca numeros so em memoria (ver CHAVES). Deterministico por seed; as variantes usam as
mesmas seeds de run (comparacao pareada).

Perfis (a especificacao nao fixa o resto; escolhas do simulador):
- estreia / estreia-tutorial: jogo novo, 8 melhores dos 12 (ATK*HP), HP base (ou estreia.run_hp,
  se os dados tiverem), pools iniciais. O tutorial deixa escolher o descanso na camada 2 (o
  planejador escolhe) e poe um gato com mania na mao do 2o duelo (emprestado da colecao se o deck
  nao tiver).
- liga-inicial: a mesma colecao, Estreia vencida, na Liga.
- 5-runs: melhoria nivel 2 (HP 32 na tabela da secao 8); 3 gatos IV 3/3 e 5 iniciais; 6 manias sorteadas no deck; 3 truques (marcos
  vencer-estreia, primeira-elite, camada-5).
- 10-runs: melhoria nivel 4 (HP 40); 6 gatos com cada IV em 3..5 e manias escolhidas entre as fortes, 2 iniciais;
  4 truques e todos os marcos.
Jogadores (sim.hp_persistente): "planejador" busca em feixe no turno e prefere descanso no mapa;
"simples" usa a IA do core e o mapa ao acaso. Draft e coleira ao acaso; o inimigo e sempre a IA
simples. Raca e natureza dos gatos sorteadas.
"""
from __future__ import annotations

import argparse
import copy
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from random import Random
from statistics import mean, median

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import (Cat, Content, advance_after_run, available_cats, buy_hp_upgrade,  # noqa: E402
                  can_buy_hp_upgrade, close_run, create_adoption, default_progress, load_content,
                  new_game, new_run, new_run_from_save, roll_cat, roll_mania, run_earnings,
                  set_deck)
from sim import balanceamento as B  # noqa: E402
from sim import economia as E  # noqa: E402
from sim import hp_persistente as H  # noqa: E402
from sim.run import wilson, with_iv  # noqa: E402

Var = tuple[tuple[str, int], ...]

PERFIS = ("estreia", "estreia-tutorial", "liga-inicial", "5-runs", "10-runs")
MARCOS_5 = ("vencer-estreia", "primeira-elite", "camada-5")
MANIAS_FORTES = ("sete-vidas", "miado-das-tres", "derruba-copos", "antissocial", "carente",
                 "territorial")

CHAVES = {
    "tonho_estreia": "HP do Lider do Tonho na Estreia",
    "irmaos_estreia": "HP do Lider dos Irmaos (final) na Estreia",
    "comum_liga": "HP do Lider dos comuns na Liga",
    "elite_liga": "HP do Lider da Berenice",
    "chefe_liga": "HP do Lider da Madame Fifi",
    "chefe_iv": "soma ao IV (ATK e HP) dos gatos da Fifi (ex.: -1)",
    "comum_iv": "soma ao IV dos gatos dos comuns (Tonho e Irmaos, Estreia e Liga)",
    "elite_iv": "soma ao IV dos gatos da Berenice",
    "camadas": "numero de camadas do mapa da Liga",
    "hp_base": "HP do Lider sem melhoria",
    "cura": "cura do descanso",
    "hp_bonus": "soma ao HP de todas as melhorias (precos iguais)",
    "hp_estreia": "estreia.run_hp (HP do Lider na Estreia; vale o maior entre ele e o das melhorias)",
    "hp_5": "HP do Lider do perfil 5-runs (padrao: nivel 2)",
    "hp_10": "HP do Lider do perfil 10-runs (padrao: nivel 4)",
    "iv_ini_min": "IV minimo dos gatos iniciais",
    "iv_ini_max": "IV maximo dos gatos iniciais",
    "manias_ini": "quantos dos 12 gatos iniciais tem mania",
}


def parse_var(texto: str) -> tuple[str, Var]:
    nome, _, resto = texto.partition(":")
    pares = []
    for item in filter(None, resto.split(",")):
        k, v = item.split("=")
        if k not in CHAVES:
            raise ValueError(f"chave desconhecida: {k}")
        pares.append((k, int(v)))
    return nome, tuple(pares)


@lru_cache(maxsize=None)
def conteudo(var: Var = ()) -> Content:
    c = load_content(ROOT / "data")
    v = dict(var)
    rules, enemies, prog = copy.deepcopy((c.rules, c.enemies, c.progression))
    for chave, eid in (("tonho_estreia", "tonho-sem-sorte"), ("irmaos_estreia", "irmaos-pimenta")):
        if chave in v:
            prog["estreia"]["leader_hp"][eid] = v[chave]
    for en in enemies.values():
        chave = {"batalha": "comum_liga", "elite": "elite_liga", "chefe": "chefe_liga"}[en["tipo"]]
        if chave in v:
            en["lider_hp"] = v[chave]
        delta = v.get({"batalha": "comum_iv", "elite": "elite_iv", "chefe": "chefe_iv"}[en["tipo"]], 0)
        for carta in en["deck"]:
            for k in ("iv_atk", "iv_hp"):
                if delta and k in carta:
                    carta[k] = max(1, min(5, carta[k] + delta))
    if "hp_base" in v:
        rules["run_hp"]["leader_hp"] = v["hp_base"]
    if "hp_estreia" in v:
        prog["estreia"]["run_hp"] = v["hp_estreia"]
    for nivel in prog["hp_upgrades"]:
        nivel["hp"] += v.get("hp_bonus", 0)
    if "cura" in v:
        rules["run_hp"]["rest_heal"] = v["cura"]
    if "manias_ini" in v:
        prog["start"]["cats_with_mania"] = v["manias_ini"]
    if "iv_ini_max" in v:
        prog["start"]["iv_max"] = v["iv_ini_max"]
    run = copy.deepcopy(c.run)
    if "camadas" in v:
        run["mapgen"]["layers"] = v["camadas"]
    return replace(c, rules=rules, enemies=enemies, progression=prog, run=run)


# ------------------------------------------------------------ perfis
def colecao_inicial(content: Content, var: Var, rng: Random) -> list[Cat]:
    cats = new_game(content, rng).cats
    piso = dict(var).get("iv_ini_min")
    if piso:
        teto = content.progression["start"]["iv_max"]
        cats = [with_iv(c, max(c.iv_atk, piso) if teto >= piso else piso,
                        max(c.iv_hp, piso) if teto >= piso else piso) for c in cats]
    return cats


def melhorado(content: Content, rng: Random, n: int, iv: tuple[int, int]) -> list[Cat]:
    return [replace(with_iv(roll_cat(content, rng), rng.randint(*iv), rng.randint(*iv)),
                    id=f"novo-{i}", mania=None) for i in range(n)]


def montar(content: Content, var: Var, perfil: str, rng: Random) -> tuple[list[Cat], dict, str]:
    """(deck de 8, progress, estagio, reserva de gatos com mania para o tutorial)."""
    iniciais = colecao_inicial(content, var, rng)
    progress = default_progress()
    estagio = "liga"
    if perfil.startswith("estreia"):
        deck = B.escolher_deck(content, iniciais)
        usados = {c.id for c in deck}
        return deck, progress, "estreia", [c for c in iniciais if c.mania and c.id not in usados]
    progress.update(estreia_vencida=True, milestones=["vencer-estreia"], runs_completed=1)
    if perfil == "liga-inicial":
        return B.escolher_deck(content, iniciais), progress, estagio, []
    melhores = sorted(B.escolher_deck(content, iniciais), key=lambda c: -(c.iv_atk * c.iv_hp))
    if perfil == "5-runs":
        deck = melhorado(content, rng, 3, (3, 3)) + melhores[:5]
        com_mania = set(rng.sample(range(8), 6))
        deck = [replace(c, mania=(c.mania or roll_mania(content, rng)) if i in com_mania else None)
                for i, c in enumerate(deck)]
        progress.update(hp_level=2, milestones=list(MARCOS_5), runs_completed=5)
    else:
        novos = [replace(c, mania=m) for c, m in
                 zip(melhorado(content, rng, 6, (3, 5)), MANIAS_FORTES)]
        deck = novos + melhores[:2]
        progress.update(hp_level=4, runs_completed=10,
                        milestones=[m["id"] for m in content.progression["milestones"]])
    return [replace(c, id=f"p-{i}") for i, c in enumerate(deck)], progress, estagio, []


# ------------------------------------------------------------ jogar
def jogar(run, base: str, jogador: str) -> dict:
    escolhas = Random(f"{base}/escolhas")
    duelos, chefe, caiu = 0, False, None
    while run.status != "finished":
        if run.status == "map":
            run.choose_node(H.escolher_no(run, escolhas, jogador))
        elif run.status == "duel":
            duelos += 1
            tipo, inimigo = run.node["tipo"], run.node["inimigo"]
            chefe |= tipo == "chefe"
            d = run.start_duel(Random(f"{base}/duelo/{duelos}"))
            if H.jogar_duelo(d, Random(f"{base}/ia/{duelos}"), jogador) is None:
                run.abandon()
            else:
                run.finish_duel(d)
            if run.status == "finished" and run.result != "vitoria":
                caiu = inimigo
        elif run.status == "rest":
            B.tratar_descanso(run)
        elif run.status == "collar":
            run.pick_collar(escolhas.randrange(len(run.collar_options)))
        else:
            run.pick_draft(escolhas.randrange(len(run.draft_options)))
    return {"vitoria": run.result == "vitoria", "nos": run.nodes_cleared, "chefe": chefe,
            "caiu": caiu}


def uma_run(var: Var, perfil: str, jogador: str, seed: int, i: int) -> dict:
    content = conteudo(var)
    base = f"prog/{seed}/{perfil}/{i}"
    deck, progress, estagio, reserva = montar(content, var, perfil, Random(base))
    hp = dict(var).get({"5-runs": "hp_5", "10-runs": "hp_10"}.get(perfil, ""))
    run = new_run(content, Random(f"{base}/run"), deck, stage=estagio, progress=progress,
                  tutorial=perfil == "estreia-tutorial", reserve=reserva)
    if hp:
        run.leader_hp = run.leader_hp_max = hp
    out = jogar(run, base, jogador)
    out["moedas"] = sum(v for _, v in run_earnings(content, run, False))
    return out


def _run_tarefa(a: tuple) -> dict:
    return uma_run(*a)


def medir(var: Var, perfil: str, jogador: str, seed: int, runs: int, ex=None) -> list[dict]:
    tarefas = [(var, perfil, jogador, seed, i) for i in range(runs)]
    if ex is None:
        return [_run_tarefa(t) for t in tarefas]
    return list(ex.map(_run_tarefa, tarefas, chunksize=4))


def resumo(rs: list[dict]) -> dict:
    n = len(rs)
    k = sum(r["vitoria"] for r in rs)
    lo, hi = wilson(k, n)
    return {"n": n, "vitoria": k / n, "lo": lo, "hi": hi,
            "nos": mean(r["nos"] for r in rs), "chefe": sum(r["chefe"] for r in rs) / n,
            "moedas": mean(r["moedas"] for r in rs)}


def tabela_metas(variantes: list[tuple[str, Var]], perfis, jogadores, seed, runs, jobs) -> str:
    md = ["| Variante | Perfil | Jogador | Vitoria | IC 95% | Nos vencidos | Chegou a final/chefe "
          "| Moedas por run |", "|---|---|---|---|---|---|---|---|"]
    print("\n".join(md), flush=True)
    with ProcessPoolExecutor(jobs) as ex:
        for nome, var in variantes:
            for perfil in perfis:
                for jogador in jogadores:
                    r = resumo(medir(var, perfil, jogador, seed, runs, ex))
                    md.append(f"| {nome} | {perfil} | {jogador} | {100 * r['vitoria']:.1f}% "
                              f"| {100 * r['lo']:.1f} a {100 * r['hi']:.1f} | {r['nos']:.2f} "
                              f"| {100 * r['chefe']:.1f}% | {r['moedas']:.1f} |")
                    print(md[-1], flush=True)
    return "\n".join(md)


# ------------------------------------------------------------ carreira
def carreira(var: Var, jogador: str, seed: int, indice: int, n_runs: int) -> list[dict]:
    """Jogo novo, `n_runs` runs seguidas: adota (gatil cheio doa o mais fraco), compra a melhoria
    de HP assim que da (sem gastar em area, racao ou enfeite) e cruza o melhor casal."""
    content = conteudo(var)
    base = f"carreira/{seed}/{indice}"
    rng = Random(base)
    save = new_game(content, rng)
    log = []
    for i in range(1, n_runs + 1):
        set_deck(content, save, [c.id for c in B.escolher_deck(content, available_cats(save))])
        run = new_run_from_save(content, save, rng)
        hp = run.leader_hp_max
        out = jogar(run, f"{base}/{i}", jogador)
        acerto = close_run(content, save, run)
        advance_after_run(content, save, rng, run.nodes_cleared)
        create_adoption(content, save, rng, run.result, run.nodes_cleared)
        doado = E.tratar_adocao(content, save, E.RunLog(i, run.result, run.nodes_cleared,
                                                        acerto.coins, acerto.first_league_win))
        while can_buy_hp_upgrade(content, save)[0]:
            buy_hp_upgrade(content, save)
        E.iniciar_casais(content, save)
        deck = B.escolher_deck(content, available_cats(save))
        log.append({"estagio": run.stage, "vitoria": out["vitoria"], "hp": hp, "chefe": out["chefe"],
                    "run_moedas": acerto.coins, "doacao": doado, "nivel": save.progress["hp_level"],
                    "iv": mean((c.iv_atk + c.iv_hp) / 2 for c in deck),
                    "iv3": sum((c.iv_atk + c.iv_hp) >= 6 for c in deck),
                    "manias": sum(c.mania is not None for c in deck)})
    return log


def _carreira_tarefa(a: tuple) -> list[dict]:
    return carreira(*a)


def tabela_carreira(nome: str, var: Var, jogador: str, seed: int, n: int, runs: int, jobs: int) -> str:
    with ProcessPoolExecutor(jobs) as ex:
        cs = list(ex.map(_carreira_tarefa, [(var, jogador, seed, i, runs) for i in range(n)]))
    md = [f"### Carreira `{nome}` ({n} jogadores, {jogador}, seed {seed})\n",
          "| Run | Na Liga | Vitoria Estreia | Vitoria Liga | Moedas da run | Doacao | Nivel HP "
          "medio | IV medio do deck | Gatos IV>=3 | Manias no deck | Ja venceu a Liga |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in range(runs):
        linha = [c[i] for c in cs]
        est = [x for x in linha if x["estagio"] == "estreia"]
        liga = [x for x in linha if x["estagio"] == "liga"]
        ja = sum(any(x["estagio"] == "liga" and x["vitoria"] for x in c[:i + 1]) for c in cs)

        def tx(xs):
            return f"{100 * sum(x['vitoria'] for x in xs) / len(xs):.0f}%" if xs else "-"

        def m(k):
            return mean(x[k] for x in linha)

        md.append(f"| {i + 1} | {100 * len(liga) / n:.0f}% | {tx(est)} | {tx(liga)} "
                  f"| {m('run_moedas'):.1f} | {m('doacao'):.1f} | {m('nivel'):.1f} | {m('iv'):.2f} "
                  f"| {m('iv3'):.1f} | {m('manias'):.1f} | {100 * ja / n:.0f}% |")
    for nivel in range(1, 6):
        quando = [next((i + 1 for i, x in enumerate(c) if x["nivel"] >= nivel), None) for c in cs]
        ok = [q for q in quando if q]
        md.append(f"\nNivel {nivel} comprado: {100 * len(ok) / n:.0f}% dos jogadores, mediana na run "
                  f"{median(ok) if ok else '-'}.")
    primeira = [next((i + 1 for i, x in enumerate(c) if x["estagio"] == "liga"), None) for c in cs]
    ok = [q - 1 for q in primeira if q]
    md.append(f"\nEstreia vencida: {100 * len(ok) / n:.0f}% em {runs} runs, mediana de "
              f"{median(ok) if ok else '-'} tentativa(s).")
    return "\n".join(md)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sim.progressao")
    ap.add_argument("modo", choices=("metas", "carreira", "chaves"))
    ap.add_argument("--runs", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--var", action="append", default=[])
    ap.add_argument("--perfis", nargs="+", choices=PERFIS, default=list(PERFIS))
    ap.add_argument("--jogadores", nargs="+", choices=H.JOGADORES, default=["planejador"])
    ap.add_argument("--carreiras", type=int, default=300)
    ap.add_argument("--runs-por-carreira", type=int, default=20)
    a = ap.parse_args(argv)
    if a.modo == "chaves":
        print("\n".join(f"{k}: {v}" for k, v in CHAVES.items()))
        return 0
    variantes = [parse_var(t) for t in a.var] or [("atual", ())]
    if a.modo == "metas":
        tabela_metas(variantes, a.perfis, a.jogadores, a.seed, a.runs, a.jobs)
    else:
        for nome, var in variantes:
            for jogador in a.jogadores:
                print(tabela_carreira(nome, var, jogador, a.seed, a.carreiras,
                                      a.runs_por_carreira, a.jobs), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
