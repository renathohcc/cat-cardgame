"""Metas da Primeira Noite (especificacao 2026-12-27-etapa-b, secao 3). SO MEDE: data/ nao muda.

Uso: py -m sim.noite [--noites 4000] [--seed 1] [--saida sim/noite_resultado.md]

Jogadores:
- simples: segue a licao quando ha uma; sem licao, joga com a IA do core.
- novato p, "sem passar a toa": a cada acao, com chance p, sorteia uma acao legal (ou ignora a
  licao) em vez de acertar; so passa ao acaso quando nao resta outra acao (a confirmacao "ha
  jogadas" da UI segura o passar por engano).
- novato p, "passa a toa": igual, mas o sorteio inclui passar o turno.
No duelo 1 a interface so aceita a acao da licao, entao o novato nao erra ali enquanto a licao
espera. O truque e sorteado. O time e fixo (IV, raca e natureza nao variam), por isso o relatorio
nao quebra por raca, IV ou natureza.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from random import Random
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import (Content, lesson_actions, load_content, new_game, night_begin,  # noqa: E402
                  night_create_duel, night_finish_duel, night_pick_trick, night_set_name,
                  night_tricks)
from core.ai import choose_action  # noqa: E402
from core.duel import apply_action, legal_actions  # noqa: E402
from core.types import EndTurn  # noqa: E402
from sim.run import wilson  # noqa: E402

MAX_TENTATIVAS = 10
MAX_ACOES = 800


@dataclass(frozen=True)
class Jogador:
    nome: str
    erro: float = 0.0
    passa: bool = False


JOGADORES = (Jogador("simples"), Jogador("novato 25%, sem passar a toa", 0.25),
             Jogador("novato 50%, sem passar a toa", 0.5), Jogador("novato 25%, passa a toa", 0.25, True),
             Jogador("novato 50%, passa a toa", 0.5, True), Jogador("ao acaso, sem passar a toa", 1.0))


@dataclass
class Noite:
    truque: str
    duelo_1: bool          # venceu de primeira
    duelo_2: bool
    tentativas_final: int | None      # None = nao venceu em MAX_TENTATIVAS
    turnos: tuple[float, float, float]


def jogar_duelo(night_duel, jogador: Jogador, rng: Random, trick: str | None) -> tuple[bool, int]:
    """(venceu, turnos do jogador)."""
    duel, i = night_duel.duel, 0
    for _ in range(MAX_ACOES):
        if duel.winner is not None:
            break
        if duel.turn_side == "enemy":
            apply_action(duel, night_duel.rival_action(rng))
            continue
        certas = (lesson_actions(night_duel, night_duel.lessons[i], trick)
                  if i < len(night_duel.lessons) else [])
        erra = rng.random() < jogador.erro and not (night_duel.index == 0 and certas)
        if erra:
            opcoes = legal_actions(duel)
            if not jogador.passa:
                opcoes = [a for a in opcoes if not isinstance(a, EndTurn)] or opcoes
            action = rng.choice(opcoes)
        elif certas:
            action = certas[0]
        elif night_duel.index == 0:
            action = EndTurn()
        else:
            action = choose_action(duel, "player", rng)
        if action in certas and (i + 1 < len(night_duel.lessons) or night_duel.index):
            i += 1
        apply_action(duel, action)
    return duel.winner == "player", duel.sides["player"].turns_taken


def jogar_noite(content: Content, jogador: Jogador, seed: str) -> Noite:
    rng = Random(seed)
    save = new_game(content, Random(f"{seed}/save"))
    night_begin(content, save)
    night_set_name(content, save, "Paçoca")
    primeira, turnos, tentativas_final, truque = [], [], None, ""
    for indice in range(3):
        if save.first_night.step == "truque":
            truque = rng.choice(night_tricks(content)).ref
            night_pick_trick(content, save, truque)
        for tentativa in range(1, MAX_TENTATIVAS + 1):
            nd = night_create_duel(content, save, rng)
            venceu, n = jogar_duelo(nd, jogador, rng, save.first_night.trick)
            if tentativa == 1:
                primeira.append(venceu)
                turnos.append(n)
            night_finish_duel(content, save, nd, rng)
            if venceu:
                break
        if indice == 2 and venceu:
            tentativas_final = tentativa
        if not venceu:
            break
    while len(primeira) < 3:
        primeira.append(False)
        turnos.append(0)
    return Noite(truque, primeira[0], primeira[1], tentativas_final, tuple(turnos))


def taxa(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.1f}% ({100 * lo:.1f} a {100 * hi:.1f})"


def resumo(noites: list[Noite]) -> dict[str, int]:
    final = [x.tentativas_final for x in noites]
    return {"duelo 1": sum(x.duelo_1 for x in noites), "duelo 2": sum(x.duelo_2 for x in noites),
            **{f"final em {k}": sum(t is not None and t <= k for t in final) for k in (1, 3, MAX_TENTATIVAS)}}


def medir(content: Content, jogador: Jogador, n: int, seed: int) -> list[Noite]:
    return [jogar_noite(content, jogador, f"{seed}/{jogador.nome}/{i}") for i in range(n)]


def construir(n: int, seed: int) -> str:
    content = load_content(ROOT / "data")
    out = [f"# Primeira Noite: metas ({n} noites por jogador, seed {seed})", "",
           "Metas (jogador simples): duelo 1 100%; duelo 2 >= 98%; final 75% de primeira e >= 98% "
           "com ate 2 revanches (3 tentativas). Entre parenteses, intervalo de 95%.", "",
           "| Jogador | Duelo 1 | Duelo 2 de primeira | Final de primeira | Final ate 2 revanches "
           f"| Final ate {MAX_TENTATIVAS} tentativas | Turnos (1/2/final) |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    cinco = ["", "## Risco do criterio \"5 de 5 novatos vencem a final\"", "",
             "Chance de os 5 vencerem (taxa individual elevada a 5), conforme quantas vezes cada um "
             "aceita tentar.", "", "| Jogador | sem revanche | ate 2 revanches | ate "
             f"{MAX_TENTATIVAS} tentativas |", "| --- | --- | --- | --- |"]
    truques = ["", "## Por truque (jogador simples e novato 50%)", "",
               "| Jogador | Truque | Noites | Duelo 2 | Final de primeira | Final ate 2 revanches |",
               "| --- | --- | --- | --- | --- | --- |"]
    for j in JOGADORES:
        noites = medir(content, j, n, seed)
        r = resumo(noites)
        turnos = "/".join(f"{mean(x.turnos[i] for x in noites):.1f}" for i in range(3))
        out.append(f"| {j.nome} | " + " | ".join(taxa(r[k], n) for k in r) + f" | {turnos} |")
        cinco.append(f"| {j.nome} | " + " | ".join(
            f"{100 * (r[f'final em {k}'] / n) ** 5:.1f}%" for k in (1, 3, MAX_TENTATIVAS)) + " |")
        if j.nome in ("simples", "novato 50%, sem passar a toa"):
            for t in sorted({x.truque for x in noites}):
                grupo = [x for x in noites if x.truque == t]
                g = resumo(grupo)
                truques.append(f"| {j.nome} | {t} | {len(grupo)} | " + " | ".join(
                    taxa(g[k], len(grupo)) for k in ("duelo 2", "final em 1", "final em 3")) + " |")
    return "\n".join(out + cinco + truques) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sim.noite", description="Metas da Primeira Noite")
    ap.add_argument("--noites", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--saida", default=None)
    args = ap.parse_args(argv)
    texto = construir(args.noites, args.seed)
    if args.saida:
        Path(args.saida).write_text(texto, encoding="utf-8")
    sys.stdout.buffer.write(texto.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
