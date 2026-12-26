"""Medicoes da etapa 1 (E1.5): vitoria da run, vantagem do time 5/5 e valor de um bom draft.

Uso: python -m sim.etapa1 --runs 1000 --seed 1 --jobs 9 [--saida arquivo.md]

So mede; data/ nunca e alterado (variantes em copia do Content). Jogadores (`sim.hp_persistente`):
"simples" = IA do core, mapa e draft ao acaso; "planejador" = busca em feixe no turno, prefere
descanso. Coleira da elite escolhida ao acaso. Comparacoes pareadas pelas seeds de run.

Bom draft: cada carta do draft e avaliada antes, em seeds proprias, pelo quanto uma copia dela muda
a vitoria de um deck 8+4 sorteado contra os inimigos da run (IA simples). "bom" pega a de maior nota
(pula se nenhuma ajuda); "acaso" pega qualquer uma; "pular" nunca pega; "ruim" pega a de menor nota.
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

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import Content, load_content, new_run, player_deck_size, player_tricks, roll_cat  # noqa: E402
from core.duel import card_from_effect, card_from_special, new_duel, new_duel_vs_enemy  # noqa: E402
from core.run import draft_pool  # noqa: E402
from core.types import DeckSpec  # noqa: E402
from sim import balanceamento as B  # noqa: E402
from sim import hp_persistente as H  # noqa: E402
from sim.run import wilson, with_iv  # noqa: E402

JOGADORES = H.JOGADORES
DECKS = {"8+4": None, "12+0": {"cats": 12, "tricks": []}}


@lru_cache(maxsize=None)
def conteudo(deck: str) -> Content:
    c = load_content(ROOT / "data")
    if DECKS[deck] is None:
        return c
    rules = copy.deepcopy(c.rules)
    rules["player_deck"] = copy.deepcopy(DECKS[deck])
    return replace(c, rules=rules, progression=None)   # sem progressao, os truques vem de `rules`


def time_de_gatos(content: Content, base: str, perfil: str) -> list:
    """Os mesmos gatos nos dois perfis; "5/5" so troca os IVs."""
    rng = Random(f"{base}/gatos")
    cats = [replace(roll_cat(content, rng), id=f"run-{i}") for i in range(player_deck_size(content))]
    return [with_iv(c, 5, 5) for c in cats] if perfil == "5/5" else cats


def escolher_draft(run, rng: Random, politica: str, notas: dict[str, float]) -> None:
    opcoes = run.draft_options
    if politica == "acaso":
        run.pick_draft(rng.randrange(len(opcoes)))
    elif politica == "pular":
        run.skip_draft()
    elif politica == "bom":
        i = max(range(len(opcoes)), key=lambda k: notas[opcoes[k]])
        if notas[opcoes[i]] <= 0 and run.can_skip_draft:
            run.skip_draft()
        else:
            run.pick_draft(i)
    else:  # ruim
        run.pick_draft(min(range(len(opcoes)), key=lambda k: notas[opcoes[k]]))


def jogar_run(seed: int, i: int, deck: str, jogador: str, modo: str, perfil: str,
              politica: str, notas: dict[str, float]) -> bool:
    content = conteudo(deck)
    base = f"etapa1/{seed}/{i}"
    run = new_run(content, Random(base), time_de_gatos(content, base, perfil))
    escolhas = Random(f"{base}/escolhas")
    duelos = 0
    while run.status != "finished":
        if run.status == "map":
            run.choose_node(H.escolher_no(run, escolhas, jogador))
        elif run.status == "duel":
            duelos += 1
            if modo == "cheio":
                run.leader_hp = run.leader_hp_max
            d = run.start_duel(Random(f"{base}/duelo/{duelos}"))
            if H.jogar_duelo(d, Random(f"{base}/ia/{duelos}"), jogador) is None:
                run.abandon()
            else:
                run.finish_duel(d)
        elif run.status == "rest":
            B.tratar_descanso(run)
        elif run.status == "collar":
            run.pick_collar(escolhas.randrange(len(run.collar_options)))
        else:
            escolher_draft(run, escolhas, politica, notas)
    return run.result == "vitoria"


def _run_tarefa(a: tuple) -> bool:
    return jogar_run(*a)


def _nota_tarefa(a: tuple) -> tuple[str | None, int, int]:
    """Vitorias do deck 8+4 (+ `carta`) contra um inimigo."""
    carta, inimigo, seed, n = a
    c = conteudo("8+4")

    def pronta(cid: str):
        return card_from_special(c, cid) if cid in c.specials else card_from_effect(c, cid)

    wins = 0
    for t in range(n):
        base = f"nota/{seed}/{inimigo}/{t}"
        extras = player_tricks(c) + ([carta] if carta else [])
        deck = DeckSpec(cats=time_de_gatos(c, base, "sorteado"), cards=[pronta(x) for x in extras],
                        leader_hp=c.rules["run_hp"]["leader_hp"])
        d = new_duel_vs_enemy(c, deck, inimigo, Random(base))
        w, _ = B.jogar_duelo(d, Random(f"{base}/ia"))
        wins += w == "player"
    return carta, wins, n


def notas_das_cartas(seed: int, n: int, ex) -> dict[str, float]:
    c = conteudo("8+4")
    cartas = [None, *draft_pool(c)]
    tarefas = [(x, e, seed, n) for x in cartas for e in c.enemies]
    tot: dict[str | None, list[int]] = {x: [0, 0] for x in cartas}
    for carta, w, m in ex.map(_nota_tarefa, tarefas, chunksize=1):
        tot[carta][0] += w
        tot[carta][1] += m
    base = tot[None][0] / tot[None][1]
    return {x: tot[x][0] / tot[x][1] - base for x in cartas if x}


def _primeiro_tarefa(a: tuple) -> tuple[int, int]:
    """(vitorias de quem comeca, duelos decididos) em decks sorteados dos dois lados."""
    deck, seed, ini, fim = a
    c = conteudo(deck)
    wins = total = 0
    for t in range(ini, fim):
        rng = Random(f"primeiro/{seed}/{t}")
        lados = []
        for _ in range(2):
            gatos = [replace(roll_cat(c, rng), id=f"c-{i}") for i in range(player_deck_size(c))]
            lados.append(DeckSpec(cats=gatos, cards=[card_from_effect(c, x) for x in player_tricks(c)]))
        first = t % 2 == 0
        w, _ = B.jogar_duelo(new_duel(c, rng, lados[0], lados[1], first), rng)
        if w is not None:
            total += 1
            wins += (w == "player") == first
    return wins, total


def primeiro(deck: str, seed: int, n: int, ex) -> tuple[int, int]:
    partes = [(deck, seed, i, min(i + 500, n)) for i in range(0, n, 500)]
    res = list(ex.map(_primeiro_tarefa, partes))
    return sum(r[0] for r in res), sum(r[1] for r in res)


def taxa(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.1f}% | {100 * lo:.1f} a {100 * hi:.1f}%"


def construir(runs: int, seed: int, jobs: int, duelos_nota: int, duelos_primeiro: int) -> str:
    md = [f"# Medicoes da etapa 1 (seed {seed}, {runs} runs por linha)\n"]
    with ProcessPoolExecutor(jobs) as ex:
        def linha(deck, jogador, modo, perfil, politica, notas) -> int:
            args = [(seed, i, deck, jogador, modo, perfil, politica, notas) for i in range(runs)]
            return sum(ex.map(_run_tarefa, args, chunksize=5))

        md += ["## Quem comeca (decks sorteados dos dois lados, IA simples)\n",
               "| Deck | Duelos | Quem comeca vence | IC 95% |", "|---|---|---|---|"]
        for deck in DECKS:
            for s in (seed, seed + 1):
                k, n = primeiro(deck, s, duelos_primeiro, ex)
                md.append(f"| {deck}, seed {s} | {n} | {taxa(k, n)} |")

        md += ["\n## Vitoria da run (draft ao acaso)\n",
               "| Jogador | Deck | HP do Lider | Time | Vitoria | IC 95% |", "|---|---|---|---|---|---|"]
        res = {}
        for jogador in JOGADORES:
            for deck in DECKS:
                for modo in H.MODOS:
                    for perfil in ("sorteado", "5/5"):
                        k = linha(deck, jogador, modo, perfil, "acaso", {})
                        res[jogador, deck, modo, perfil] = k
                        md.append(f"| {jogador} | {deck} | {modo} | {perfil} | {taxa(k, runs)} |")

        md += ["\n## Vantagem do time 5/5 sobre o sorteado (pontos; meta 15 a 20)\n",
               "| Jogador | Deck | HP do Lider | Vantagem |", "|---|---|---|---|"]
        for jogador in JOGADORES:
            for deck in DECKS:
                for modo in H.MODOS:
                    d = res[jogador, deck, modo, "5/5"] - res[jogador, deck, modo, "sorteado"]
                    md.append(f"| {jogador} | {deck} | {modo} | {100 * d / runs:+.1f} |")

        notas = notas_das_cartas(seed + 100, duelos_nota, ex)
        md += [f"\n## Notas das cartas do draft ({duelos_nota} duelos por inimigo; pontos)\n",
               "| Carta | Nota |", "|---|---|"]
        md += [f"| {k} | {100 * v:+.1f} |" for k, v in sorted(notas.items(), key=lambda x: -x[1])]

        md += ["\n## Valor do draft (deck 8+4, HP persistente, time sorteado; meta do bom: >= 15)\n",
               "| Jogador | bom | acaso | pular | ruim | bom - acaso | bom - pular | bom - ruim |",
               "|---|---|---|---|---|---|---|---|"]
        for jogador in JOGADORES:
            v = {"acaso": res[jogador, "8+4", "persistente", "sorteado"]}
            for pol in ("bom", "pular", "ruim"):
                v[pol] = linha("8+4", jogador, "persistente", "sorteado", pol, notas)
            p = {k: 100 * x / runs for k, x in v.items()}
            md.append(f"| {jogador} | {p['bom']:.1f}% | {p['acaso']:.1f}% | {p['pular']:.1f}% "
                      f"| {p['ruim']:.1f}% | {p['bom'] - p['acaso']:+.1f} "
                      f"| {p['bom'] - p['pular']:+.1f} | {p['bom'] - p['ruim']:+.1f} |")
    return "\n".join(md) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sim.etapa1")
    ap.add_argument("--runs", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--duelos-nota", type=int, default=1000)
    ap.add_argument("--duelos-primeiro", type=int, default=10000)
    ap.add_argument("--saida", type=Path, default=ROOT / "sim" / "etapa1_resultado.md")
    a = ap.parse_args(argv)
    texto = construir(a.runs, a.seed, a.jobs, a.duelos_nota, a.duelos_primeiro)
    a.saida.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
