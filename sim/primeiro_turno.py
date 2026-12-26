"""E0.2: compensacao do primeiro turno vazio (D1), em memoria (nunca edita data/).

Uso: python -m sim.primeiro_turno --duelos 8000 --seed 1

Amostragem pareada: o duelo i usa os mesmos decks, o mesmo seed de duelo e o mesmo
jogador inicial em todas as variantes. Decks mistos pelos pesos reais, sem cartas de efeito.
"""
from __future__ import annotations

import argparse
import copy
import sys
import time
from dataclasses import dataclass, replace
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import Content, load_content  # noqa: E402
from core.ai import choose_action  # noqa: E402
from core.duel import apply_action, is_over, legal_actions, new_duel  # noqa: E402
from core.types import DeckSpec, EndTurn  # noqa: E402
from sim import run as R  # noqa: E402


@dataclass(frozen=True)
class Caso:
    nome: str
    energia_primeiro: int
    cartas_extras: int  # para quem nao comeca
    bonus_turnos: int = 0          # turnos em que o 2o ganha +1 de energia (emulado)
    custos: tuple[tuple[str, int], ...] = ()


CASOS = [
    Caso("0 atual (energia 1, sem carta)", 1, 0),
    Caso("1 energia 2 + 1 carta ao 2o", 2, 1),
    Caso("2 energia 2 + 2 cartas ao 2o", 2, 2),
    Caso("3 energia 2 sem compensacao", 2, 0),
]

# Fora do pedido: alternativas para alcancar as duas metas (--explorar).
EXPLORAR = [
    *[Caso(f"E{k} energia 2; 2o +1 energia nos {k} primeiros turnos", 2, 0, bonus_turnos=k)
      for k in (1, 2, 3, 4, 5, 6)],
    Caso("V energia 1; Vira-lata custo 1", 1, 0, custos=(("vira-lata", 1),)),
    Caso("P energia 1; Persa custo 1", 1, 0, custos=(("persa", 1),)),
    Caso("VP energia 1; Vira-lata e Persa custo 1", 1, 0, custos=(("vira-lata", 1), ("persa", 1))),
]


def load_retry(tries: int = 5) -> Content:
    for i in range(tries):
        try:
            return load_content(ROOT / "data")
        except Exception:  # noqa: BLE001 - data/ pode estar sendo escrito por outro agente
            if i == tries - 1:
                raise
            time.sleep(2)
    raise AssertionError("inalcancavel")


def apply_case(content: Content, caso: Caso) -> Content:
    """Copia em memoria; data/ fica intacto."""
    rules = copy.deepcopy(content.rules)
    rules["duel"]["first_player_energy_start"] = caso.energia_primeiro
    breeds = copy.deepcopy(content.breeds)
    for breed, custo in caso.custos:
        breeds[breed]["custo"] = custo
    return replace(content, rules=rules, breeds=breeds)


@dataclass
class Medida:
    n: int = 0
    decididos: int = 0
    vit_primeiro: int = 0
    vazio_primeiro: int = 0
    vazio_segundo: int = 0
    turnos_segundo: int = 0   # duelos em que o 2o chegou a ter o 1o turno
    turnos: int = 0
    impasses_ou_teto: int = 0


def play(content: Content, caso: Caso, decks: tuple, duel_seed: str,
         player_first: bool, m: Medida) -> None:
    rng = Random(duel_seed)
    duel = new_duel(content, rng, DeckSpec(decks[0]), DeckSpec(decks[1]), player_first)
    first = duel.first_side
    second = "enemy" if first == "player" else "player"
    st = duel.sides[second]
    for _ in range(caso.cartas_extras):
        if st.deck and len(st.hand) < content.rules["duel"]["hand_max"]:
            st.hand.append(st.deck.pop(0))
    seen: set[str] = set()
    actions = 0
    while is_over(duel) is None:
        side = duel.turn_side
        if side not in seen:  # inicio do 1o turno deste lado
            seen.add(side)
            empty = all(isinstance(a, EndTurn) for a in legal_actions(duel))
            if side == first:
                m.vazio_primeiro += empty
            else:
                m.vazio_segundo += empty
                m.turnos_segundo += 1
        actions += 1
        if sum(s.turns_taken for s in duel.sides.values()) >= R.TURN_CAP or actions > R.MAX_ACTIONS:
            break
        apply_action(duel, choose_action(duel, side, rng))
        if caso.bonus_turnos and duel.turn_side != side and is_over(duel) is None:
            R.apply_handicap_turn(duel, {"second_turn1_energy_bonus": 1,
                                         "second_bonus_turns": caso.bonus_turnos},
                                  content.rules["duel"]["energy_cap"])
    m.n += 1
    m.turnos += sum(s.turns_taken for s in duel.sides.values())
    winner = is_over(duel)
    if winner is None:
        m.impasses_ou_teto += 1
        return
    m.decididos += 1
    m.vit_primeiro += winner == first


def medir(content: Content, seed: int, n: int,
          casos: list[Caso]) -> list[tuple[Caso, Medida]]:
    out = [(c, Medida()) for c in casos]
    contents = [apply_case(content, c) for c in casos]
    for i in range(n):
        deck_rng = Random(f"{seed}:decks:{i}")
        decks = (R.deck_of(content, deck_rng), R.deck_of(content, deck_rng))
        for (caso, m), c in zip(out, contents):
            play(c, caso, decks, f"{seed}:duelo:{i}", i % 2 == 0, m)
    return out


def tabela(res: list[tuple[Caso, Medida]]) -> str:
    out = ["| Variante | Quem comeca vence | IC 95% | 1o turno vazio: quem comeca | 1o turno vazio: 2o "
           "| 1os turnos vazios (ambos) | Turnos medios | Sem vencedor |", "|---" * 8 + "|"]
    for c, m in res:
        lo, hi = R.wilson(m.vit_primeiro, m.decididos)
        total = (m.vazio_primeiro + m.vazio_segundo) / (m.n + m.turnos_segundo)
        out.append(
            f"| {c.nome} | {R.pct(m.vit_primeiro / m.decididos)} | {R.pct(lo)} a {R.pct(hi)} | "
            f"{R.pct(m.vazio_primeiro / m.n)} | {R.pct(m.vazio_segundo / m.turnos_segundo)} | "
            f"{R.pct(total)} | {m.turnos / m.n:.1f} | {m.impasses_ou_teto} |")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sim.primeiro_turno")
    ap.add_argument("--duelos", type=int, default=8000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--explorar", action="store_true", help="mede tambem as alternativas")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    content = load_retry()
    custos = {b["nome"]: b["custo"] for b in content.breeds.values()}
    print(f"seed {args.seed}, {args.duelos} duelos por variante; custos {custos}")
    casos = CASOS + EXPLORAR if args.explorar else CASOS
    print(tabela(medir(content, args.seed, args.duelos, casos)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
