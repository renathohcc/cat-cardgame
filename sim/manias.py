"""Medicao das manias (E1.3): duelos IA vs IA deterministicos por seed.

Uso: python -m sim.manias --duelos 4000 --seed 1 --jobs 10 --saida sim/manias_resultado.md

Cenarios (A x B; quem comeca alterna; raca, sexo, natureza e IV pelos pesos reais, cada lado
com o seu sorteio):
  solo     12 gatos com a mania X  x  12 gatos sem mania
  realista 4 gatos com X + 8 com mania sorteada  x  12 com mania sorteada
  duelo    12 com X  x  12 com Y
  dupla    6 com X + 6 com Y  x  12 sem mania
Duas politicas de posicao: "ia" (a IA do core, que nao escolhe o slot pensando na mania) e
"posiciona" (mesma IA, mas o slot do gato segue `melhor_slot`, so no simulador).
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import Cat, Content, load_content, neighbor_slots, roll_cat  # noqa: E402
from core.ai import choose_action  # noqa: E402
from core.duel import apply_action, is_over, new_duel  # noqa: E402
from core.types import DeckSpec, ManiaTriggered, PlayCat  # noqa: E402
from sim import run as R  # noqa: E402

POLITICAS = ("ia", "posiciona")


def _mania(fc) -> str | None:
    return None if fc is None else fc.card.mania


def _valor_campo(campo: list, frente: list) -> int:
    """Quanto as manias de posicao rendem num arranjo do campo (heuristica do simulador)."""
    total = 0
    for slot, fc in enumerate(campo):
        mania = _mania(fc)
        if mania is None:
            continue
        viz = sum(campo[i] is not None for i in neighbor_slots(slot, len(campo)))
        if mania == "carente":
            total += 4 if viz == 2 else 0
        elif mania == "antissocial":
            total += 4 if viz == 0 else 0
        elif mania == "amassa-paozinho":
            total += 2 * viz
        elif mania == "territorial":
            total += 3 if frente[slot] is not None else 0
    return total


def melhor_slot(duel, acao: PlayCat) -> PlayCat:
    """Troca so o slot da jogada: o que mais rende para as manias; empate = o da IA."""
    eu = duel.sides[duel.turn_side]
    outro = duel.sides["enemy" if duel.turn_side == "player" else "player"].field
    carta = eu.hand[acao.hand_index]
    livres = [i for i, fc in enumerate(eu.field) if fc is None]

    def nota(slot: int) -> tuple[int, bool]:
        campo = list(eu.field)
        campo[slot] = type("G", (), {"card": carta})()
        extra = 0
        viz = sum(eu.field[i] is not None for i in neighbor_slots(slot, len(campo)))
        if carta.mania == "miado-das-tres":
            extra = 2 * viz
        elif carta.mania == "derruba-copos":
            extra = 4 if outro[slot] is not None else 0
        return _valor_campo(campo, outro) + extra, slot == acao.slot

    return replace(acao, slot=max(livres, key=nota))


def jogar(content: Content, rng: Random, a: list[Cat], b: list[Cat], a_first: bool,
          politica: str) -> tuple[str | None, int, bool, int]:
    """(vencedor, turnos somados, houve impasse, gatilhos de mania)."""
    duel = new_duel(content, rng, DeckSpec(a), DeckSpec(b), a_first)
    acoes = 0
    while is_over(duel) is None:
        total = sum(s.turns_taken for s in duel.sides.values())
        acoes += 1
        if total >= R.TURN_CAP or acoes > R.MAX_ACTIONS:
            return None, total, False, 0
        acao = choose_action(duel, duel.turn_side, rng)
        if politica == "posiciona" and isinstance(acao, PlayCat):
            acao = melhor_slot(duel, acao)
        apply_action(duel, acao)
    total = sum(s.turns_taken for s in duel.sides.values())
    return (is_over(duel), total, any(type(e).__name__ == "Deadlock" for e in duel.log),
            sum(isinstance(e, ManiaTriggered) for e in duel.log))


def montar(content: Content, rng: Random, receita: tuple) -> list[Cat]:
    """Receita: tupla de (mania | None | "sorteio", quantidade)."""
    manias = [m for m, q in receita for _ in range(q)]
    out = []
    for i, mania in enumerate(manias):
        gato = replace(roll_cat(content, rng), id=f"g-{i}")
        if mania != "sorteio":
            gato.mania = mania
        out.append(gato)
    return out


def receitas(cenario: str, chave: tuple) -> tuple[tuple, tuple]:
    misto = (("sorteio", 12),)
    nada = ((None, 12),)
    if cenario == "solo":
        return ((chave[0], 12),), nada
    if cenario == "realista":
        return ((chave[0], 4), ("sorteio", 8)), misto
    if cenario == "duelo":
        return ((chave[0], 12),), ((chave[1], 12),)
    return ((chave[0], 6), (chave[1], 6)), nada


def medir(tarefa: tuple) -> tuple[tuple, dict]:
    cenario, chave, politica, seed, n = tarefa
    content = load_content(ROOT / "data")
    rng = Random(f"{seed}/{cenario}/{chave}")      # mesma seed de decks nas duas politicas
    ra, rb = receitas(cenario, chave)
    out = {"w": 0, "n": 0, "turnos": 0, "impasses": 0, "gatilhos": 0, "jogos": 0}
    for t in range(n):
        a, b = montar(content, rng, ra), montar(content, rng, rb)
        vencedor, turnos, impasse, gat = jogar(content, rng, a, b, t % 2 == 0, politica)
        out["jogos"] += 1
        out["turnos"] += turnos
        out["impasses"] += impasse
        out["gatilhos"] += gat
        if vencedor:
            out["n"] += 1
            out["w"] += vencedor == "player"
    return (cenario, chave, politica), out


def tarefas(manias: list[str], seed: int, n: int) -> list[tuple]:
    out = []
    for pol in POLITICAS:
        out += [("solo", (None,), pol, seed, n)]
        out += [("solo", (m,), pol, seed, n) for m in manias]
        out += [("realista", (m,), pol, seed, n) for m in manias]
    for x, y in combinations(manias, 2):
        out.append(("duelo", (x, y), "posiciona", seed, n // 4))
        out.append(("dupla", (x, y), "posiciona", seed, n // 4))
    out += [("dupla", (x, x), "posiciona", seed, n // 4) for x in manias]
    return out


def _taxa(d: dict) -> float:
    return d["w"] / d["n"] if d["n"] else float("nan")


def _ic(d: dict) -> str:
    lo, hi = R.wilson(d["w"], d["n"])
    return f"{100 * lo:.1f} a {100 * hi:.1f}"


def relatorio(content: Content, res: dict, seed: int, n: int) -> str:
    manias = list(content.manias)
    nome = {m: content.manias[m]["nome"] for m in manias}
    L = [f"# Manias: medicao (seed {seed}, {n} duelos por celula solo/realista, {n // 4} por par)\n",
         "IA simples dos dois lados, sem cartas de efeito nem Espiritos, 12 gatos por deck, quem "
         "comeca alterna. Vitoria = do lado com a mania. Os numeros valem para esta IA, nao para "
         "um jogador humano.\n",
         "## 1. Cada mania sozinha\n",
         "| Mania | Solo, IA (IC 95%) | Solo, posiciona (IC 95%) | Realista, IA | Realista, posiciona "
         "| Turnos (solo pos.) | Gatilhos por duelo |", "|---|---|---|---|---|---|---|"]
    base = res[("solo", (None,), "posiciona")]
    for m in sorted(manias, key=lambda m: -_taxa(res[("solo", (m,), "posiciona")])):
        si, sp = res[("solo", (m,), "ia")], res[("solo", (m,), "posiciona")]
        ri, rp = res[("realista", (m,), "ia")], res[("realista", (m,), "posiciona")]
        L.append(f"| {nome[m]} | {R.pct(_taxa(si))} ({_ic(si)}) | {R.pct(_taxa(sp))} ({_ic(sp)}) | "
                 f"{R.pct(_taxa(ri))} | {R.pct(_taxa(rp))} | {sp['turnos'] / sp['jogos']:.1f} | "
                 f"{sp['gatilhos'] / sp['jogos']:.1f} |")
    ci = res[("solo", (None,), "ia")]
    L.append(f"| (controle: sem mania) | {R.pct(_taxa(ci))} | {R.pct(_taxa(base))} | - | - | "
             f"{base['turnos'] / base['jogos']:.1f} | 0 |")

    placar = {m: [0, 0] for m in manias}
    pares = []
    for x, y in combinations(manias, 2):
        d = res[("duelo", (x, y), "posiciona")]
        placar[x][0] += d["w"]
        placar[x][1] += d["n"]
        placar[y][0] += d["n"] - d["w"]
        placar[y][1] += d["n"]
        pares.append((max(_taxa(d), 1 - _taxa(d)), *((x, y) if _taxa(d) >= .5 else (y, x))))
    L += ["\n## 2. Mania contra mania (12 x 12, posiciona)\n", "| Mania | Media contra as outras 11 |",
          "|---|---|"]
    L += [f"| {nome[m]} | {R.pct(w / q)} |" for m, (w, q) in
          sorted(placar.items(), key=lambda kv: -kv[1][0] / kv[1][1])]
    L += ["\n10 confrontos mais desiguais:\n", "| Vence | Perde | Taxa |", "|---|---|---|"]
    L += [f"| {nome[a]} | {nome[b]} | {R.pct(t)} |" for t, a, b in sorted(pares, reverse=True)[:10]]

    solo = {m: _taxa(res[("dupla", (m, m), "posiciona")]) for m in manias}
    duplas = []
    for x, y in combinations(manias, 2):
        t = _taxa(res[("dupla", (x, y), "posiciona")])
        duplas.append((t, t - (solo[x] + solo[y]) / 2, x, y))
    cab = ["| Par | Vitoria x sem mania | Acima da media das duas sozinhas (pontos) |", "|---|---|---|"]
    linha = lambda d: f"| {nome[d[2]]} + {nome[d[3]]} | {R.pct(d[0])} | {100 * d[1]:+.1f} |"  # noqa: E731
    L += ["\n## 3. Pares (6 + 6 contra deck sem mania, posiciona)\n", "10 pares mais fortes:\n", *cab]
    L += [linha(d) for d in sorted(duplas, reverse=True)[:10]]
    L += ["\n10 pares com mais sinergia:\n", *cab]
    L += [linha(d) for d in sorted(duplas, key=lambda d: -d[1])[:10]]
    L += ["\n5 pares mais fracos:\n", *cab]
    L += [linha(d) for d in sorted(duplas)[:5]]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sim.manias")
    ap.add_argument("--duelos", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--saida", type=Path, default=ROOT / "sim" / "manias_resultado.md")
    a = ap.parse_args(argv)
    content = load_content(ROOT / "data")
    lista = tarefas(list(content.manias), a.seed, a.duelos)
    if a.jobs > 1:
        with ProcessPoolExecutor(a.jobs) as ex:
            res = dict(ex.map(medir, lista))
    else:
        res = dict(map(medir, lista))
    texto = relatorio(content, res, a.seed, a.duelos)
    a.saida.write_text(texto, encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
