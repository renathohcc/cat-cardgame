"""Taxa de vitoria da run com HP do Lider persistente x recomecando cheio (so medicao).

Uso: python -m sim.hp_persistente --runs 1000 --seed 1 [--jobs 12]

Jogadores simulados (o inimigo usa sempre a IA simples de `core.ai`):
  simples    : IA do core; no e draft ao acaso; descanso de `tratar_descanso`.
  planejador : busca em feixe as jogadas do turno (so API publica do core, em copia do duelo);
               no mapa prefere descanso e evita elite; descanso e draft como o simples.
"cheio" = o Lider volta ao maximo antes de cada duelo (comportamento anterior). As quatro
combinacoes usam as mesmas seeds de run (comparacao pareada). data/ nunca e alterado.
"""
from __future__ import annotations

import argparse
import copy
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import load_content, new_run  # noqa: E402
from core.ai import choose_action  # noqa: E402
from core.duel import apply_action, legal_actions  # noqa: E402
from core.types import EndTurn  # noqa: E402
from sim import balanceamento as B  # noqa: E402
from sim.run import MAX_ACTIONS, TURN_CAP, wilson  # noqa: E402

BEAM, DEPTH = 6, 10
JOGADORES, MODOS = ("simples", "planejador"), ("persistente", "cheio")


# ------------------------------------------------------------ planejador
def clonar(d):
    """Copia do duelo barata o bastante para a busca (cartas e conteudo sao compartilhados)."""
    c = copy.copy(d)
    c.sides = {}
    for k, s in d.sides.items():
        n = copy.copy(s)
        n.deck, n.hand = list(s.deck), list(s.hand)
        n.field = [copy.copy(f) if f is not None else None for f in s.field]
        c.sides[k] = n
    c.log = []
    c.rng = Random()
    c.rng.setstate(d.rng.getstate())
    c.stall_base = dict(d.stall_base) if d.stall_base else d.stall_base
    return c


def avaliar(d, side: str) -> float:
    if d.winner is not None:
        return 1e6 if d.winner == side else -1e6
    me, op = d.sides[side], d.sides["enemy" if side == "player" else "player"]
    mine = [f for f in me.field if f is not None]
    theirs = [f for f in op.field if f is not None]
    v = sum(2 * f.atk + f.hp + ("provocar" in f.keywords) for f in mine)
    v -= 1.2 * sum(2 * f.atk + f.hp + ("provocar" in f.keywords) for f in theirs)
    v += 1.5 * me.leader_hp - 1.5 * op.leader_hp + 0.5 * len(me.hand)
    ameaca = sum(f.atk for f in theirs)
    if ameaca >= me.leader_hp and not any("provocar" in f.keywords for f in mine):
        v -= 200
    return v


def planejar(d) -> list:
    """Melhor sequencia de acoes do turno atual (sem o EndTurn)."""
    side = d.turn_side
    melhor, plano = avaliar(d, side), []
    feixe = [(melhor, [], d)]
    for _ in range(DEPTH):
        prox = []
        for _, seq, estado in feixe:
            for a in legal_actions(estado):
                if isinstance(a, EndTurn):
                    continue
                c = clonar(estado)
                apply_action(c, a)
                v = avaliar(c, side)
                prox.append((v, seq + [a], c))
        if not prox:
            break
        prox.sort(key=lambda x: -x[0])
        feixe = prox[:BEAM]
        if feixe[0][0] > melhor:
            melhor, plano = feixe[0][0], feixe[0][1]
        if melhor >= 1e6:
            break
    return plano


def jogar_duelo(duel, rng: Random, jogador: str) -> str | None:
    acoes = 0
    while duel.winner is None:
        turnos = sum(s.turns_taken for s in duel.sides.values())
        if turnos >= TURN_CAP or acoes > MAX_ACTIONS:
            return None
        if jogador == "planejador" and duel.turn_side == "player":
            for a in planejar(duel):
                apply_action(duel, a)
                acoes += 1
                if duel.winner is not None:
                    break
            if duel.winner is None:
                apply_action(duel, EndTurn())
        else:
            apply_action(duel, choose_action(duel, duel.turn_side, rng))
        acoes += 1
    return duel.winner


# ------------------------------------------------------------ run
def escolher_no(run, rng: Random, jogador: str) -> str:
    nos = run.available_nodes()
    if jogador == "planejador":
        ordem = {"descanso": 0, "batalha": 1, "elite": 2, "chefe": 3}
        melhor = min(ordem[n["tipo"]] for n in nos)
        nos = [n for n in nos if ordem[n["tipo"]] == melhor]
    return rng.choice(nos)["id"]


def jogar_run(content, seed: int, i: int, jogador: str, modo: str) -> dict:
    """Uma run. Sorteios separados por finalidade, para os dois modos ficarem pareados."""
    base = f"hp/{seed}/{i}"
    run = new_run(content, Random(base))
    escolhas = Random(f"{base}/escolhas")
    duelos, hp_chefe, no_fim = 0, None, "descanso"
    while run.status != "finished":
        if run.status == "map":
            run.choose_node(escolher_no(run, escolhas, jogador))
        elif run.status == "duel":
            duelos += 1
            no_fim = run.node["tipo"]
            if modo == "cheio":
                run.leader_hp = run.leader_hp_max
            if no_fim == "chefe":
                hp_chefe = run.leader_hp
            d = run.start_duel(Random(f"{base}/duelo/{duelos}"))
            if jogar_duelo(d, Random(f"{base}/ia/{duelos}"), jogador) is None:
                run.abandon()
            else:
                run.finish_duel(d)
        elif run.status == "rest":
            B.tratar_descanso(run)
        elif run.status == "collar":
            run.pick_collar(escolhas.randrange(len(run.collar_options)))
        else:
            run.pick_draft(escolhas.randrange(len(run.draft_options)))
    return {"vitoria": run.result == "vitoria", "nos": run.nodes_cleared, "hp_chefe": hp_chefe,
            "caiu_em": None if run.result == "vitoria" else no_fim}


def _tarefa(args: tuple) -> dict:
    seed, i, jogador, modo = args
    return jogar_run(load_content(ROOT / "data"), seed, i, jogador, modo)


def medir(seed: int, runs: int, jobs: int = 1) -> dict[tuple[str, str], list[dict]]:
    tarefas = [(seed, i, j, m) for j in JOGADORES for m in MODOS for i in range(runs)]
    if jobs > 1:
        with ProcessPoolExecutor(jobs) as ex:
            res = list(ex.map(_tarefa, tarefas, chunksize=10))
    else:
        res = [_tarefa(t) for t in tarefas]
    out: dict[tuple[str, str], list[dict]] = {}
    for (_, _, j, m), r in zip(tarefas, res):
        out.setdefault((j, m), []).append(r)
    return out


def tabela(res: dict[tuple[str, str], list[dict]]) -> str:
    linhas = ["| Jogador | HP do Lider | Runs | Vitoria | IC 95% | Nos vencidos | Chegou ao chefe "
              "| HP ao chegar | Venceu o chefe quando chegou | Derrotas em batalha/elite/chefe |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for (j, m), rs in res.items():
        n = len(rs)
        v = sum(r["vitoria"] for r in rs)
        lo, hi = wilson(v, n)
        hps = [r["hp_chefe"] for r in rs if r["hp_chefe"] is not None]
        caiu = Counter(r["caiu_em"] for r in rs if r["caiu_em"])
        linhas.append(
            f"| {j} | {m} | {n} | {100 * v / n:.1f}% | {100 * lo:.1f} a {100 * hi:.1f}% "
            f"| {sum(r['nos'] for r in rs) / n:.2f} | {100 * len(hps) / n:.1f}% "
            f"| {sum(hps) / max(1, len(hps)):.1f} | {100 * v / max(1, len(hps)):.1f}% "
            f"| {caiu['batalha']}/{caiu['elite']}/{caiu['chefe']} |")
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sim.hp_persistente")
    ap.add_argument("--runs", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=1)
    args = ap.parse_args(argv)
    print(f"seed {args.seed}, {args.runs} runs por linha")
    print(tabela(medir(args.seed, args.runs, args.jobs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
