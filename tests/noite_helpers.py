"""Atalho dos testes de interface que nao sao sobre a Primeira Noite.

NOVO JOGO (e CONTINUAR de um save sem a Estreia vencida) abre a noite. Esses testes querem o
save que tinham antes, ja no cercado: a noite e descartada SEM premios (sem moedas, adocao nem
marcos) e o save fica como o de quem ja passou por ela. A noite em si e testada em
`test_noite_core.py` e `test_noite_ui.py`."""
from __future__ import annotations

from random import Random


def sair_da_noite(h) -> None:
    """Se o hub esta na noite, vai para o cercado sem premios; fora dela nao faz nada."""
    if h.mode != "noite":
        return
    h.night = None
    h.save.first_night = None
    h.save.progress["estreia_vencida"] = True
    h.persist()
    h.enter_pen()


# ------------------------------------------------------------------ jogo da noite pela API do core
def jogar_duelo_da_noite(content, night_duel, rng, trick=None, *, seguir_licoes: bool = True,
                         observar=None) -> str | None:
    """Joga um duelo da noite ate o fim. Com `seguir_licoes`, faz o que a licao atual pede (e so
    isso no 1o duelo); sem licao, joga como o jogador simples (IA do core). Devolve o vencedor.
    `observar(lado, acao, night_duel)` e chamado antes de cada acao."""
    from core import lesson_actions
    from core.ai import choose_action
    from core.duel import apply_action
    from core.types import EndTurn
    duel, i = night_duel.duel, 0
    for _ in range(600):
        if duel.winner is not None:
            break
        side = duel.turn_side
        if side == "enemy":
            action = night_duel.rival_action(rng)
        else:
            action = None
            if seguir_licoes and i < len(night_duel.lessons):
                acts = lesson_actions(night_duel, night_duel.lessons[i], trick)
                if acts:
                    action = acts[0]
                    if i + 1 < len(night_duel.lessons) or night_duel.index:
                        i += 1
            if action is None:
                action = EndTurn() if night_duel.index == 0 else choose_action(duel, "player", rng)
        if observar:
            observar(side, action, night_duel)
        apply_action(duel, action)
    return duel.winner


def avancar_noite(content, save, ate: str, seed: int = 1, truque: int = 0, nome: str = "Paçoca"):
    """Leva o save ate o passo `ate`: "nome", "duelo-1", "truque", "duelo-2", "final" ou
    "festa". Os duelos anteriores sao decididos a favor do jogador (so o fluxo interessa)."""
    from core import (night_begin, night_create_duel, night_finish_duel, night_pick_trick,
                      night_set_name, night_tricks)
    rng = Random(seed)
    night_begin(content, save)
    if ate == "nome":
        return save
    night_set_name(content, save, nome)
    for passo in ("duelo-1", "truque", "duelo-2", "final", "festa"):
        if ate == passo:
            return save
        if passo == "truque":
            night_pick_trick(content, save, night_tricks(content)[truque].ref)
        else:
            vencer(content, save, rng)
    raise AssertionError(f"passo desconhecido: {ate}")


def vencer(content, save, rng):
    from core import night_create_duel, night_finish_duel
    nd = night_create_duel(content, save, rng)
    nd.duel.winner = "player"
    return night_finish_duel(content, save, nd, rng)


def perder(content, save, rng):
    from core import night_create_duel, night_finish_duel
    nd = night_create_duel(content, save, rng)
    nd.duel.winner = "enemy"
    return night_finish_duel(content, save, nd, rng)
