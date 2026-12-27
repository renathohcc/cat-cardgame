"""Primeira Noite (data/primeira_noite.json): a abertura roteirizada que substitui a
Estreia. Puro, RNG injetado.

Passos (`save.first_night.step`): "nome" -> "duelo" (1o) -> "truque" -> "duelo" (um
por vez) -> "festa" -> fim (`save.first_night` volta a None). O estado vai no save; o
duelo em si nao: fechar o jogo recomeca o duelo ou a cena atual."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from random import Random
from typing import Any

from core.adoption import create_adoption, has_pending_adoption
from core.ai import choose_action
from core.breeding import RunAftermath, advance_after_run
from core.content import player_deck_size
from core.duel import (card_from_cat, card_from_effect, card_from_special,
                       enemy_deck_spec, legal_actions, new_duel)
from core.night_check import PLAYER_CAT, TRICK
from core.progression import ESTREIA, estreia_won, run_hp
from core.run import Run
from core.runend import RunSettlement, settle
from core.save import SaveData, format_cat_id, name_max_length, register_dex
from core.types import (Action, Attack, Card, Cat, Content, DeckSpec, Duel, EndTurn,
                        IllegalAction, NightState, PlayCat, PlayEffect, Target)

__all__ = ["NightDuel", "NightResult", "night_available", "night_begin",
           "night_suggested_name", "night_player_cat", "night_set_name", "night_tricks",
           "night_pick_trick", "night_create_duel", "lesson_actions", "night_finish_duel",
           "night_skip", "night_end", "night_texts"]


@dataclass
class NightDuel:
    """Um duelo da noite. `duel` e um Duel comum (apply_action, view, previas)."""
    duel: Duel
    index: int
    id: str
    rival: str                                   # id de data/enemies.json
    lessons: list[dict[str, Any]] = field(default_factory=list)
    script: list[list[dict[str, Any]]] | None = None   # None = IA do rival
    closed: bool = False
    _turn: int = -1          # turno do rival em que o cursor do roteiro esta
    _next: int = 0           # proxima acao do roteiro nesse turno

    def rival_action(self, rng: Random) -> Action:
        """Proxima acao do rival (como `choose_action`): aplique com `apply_action`
        antes de pedir a seguinte. Roteirizado: acao ilegal e pulada e, acabada a
        lista do turno, EndTurn."""
        if self.duel.winner is not None or self.duel.turn_side != "enemy":
            raise ValueError("nao e a vez do rival ou o duelo acabou")
        if self.script is None:
            return choose_action(self.duel, "enemy", rng)
        turn = self.duel.sides["enemy"].turns_taken - 1
        if turn != self._turn:
            self._turn, self._next = turn, 0
        planned = self.script[turn] if turn < len(self.script) else []
        while self._next < len(planned):
            action = _scripted(self.duel, planned[self._next])
            self._next += 1
            if action is not None:
                return action
        return EndTurn()


@dataclass
class NightResult:
    """O que mudou ao fechar um duelo (ou pular a noite). Os tres ultimos campos so
    vem quando os premios sao entregues."""
    won: bool
    settlement: RunSettlement | None = None
    aftermath: RunAftermath | None = None
    cat_id: str | None = None            # o vira-lata na colecao
    replaced: Cat | None = None          # quem saiu do deck (save antigo: segue na colecao)


# ------------------------------------------------------------ consulta
def _cfg(content: Content) -> dict[str, Any]:
    if content.night is None:
        raise ValueError("conteudo sem data/primeira_noite.json")
    return content.night


def night_available(content: Content, save: SaveData) -> bool:
    """O jogo deve mostrar a noite: ja comecada, ou Estreia ainda nao vencida."""
    if content.night is None:
        return False
    return save.first_night is not None or not estreia_won(content, save.progress)


def night_texts(content: Content) -> dict[str, Any]:
    """Falas das cenas (`falas` do JSON)."""
    return copy.deepcopy(_cfg(content).get("falas", {}))


def night_suggested_name(content: Content, rng: Random) -> str:
    return rng.choice(_cfg(content)["gato_do_jogador"]["nomes_sugeridos"])


def night_player_cat(content: Content, name: str | None = None) -> Cat:
    """O vira-lata da noite (id "gato"), para desenhar e para os duelos."""
    return _night_cat(_cfg(content)["gato_do_jogador"], PLAYER_CAT, name)


def night_tricks(content: Content) -> list[Card]:
    """As cartas oferecidas na cena do truque."""
    return [_card(content, c) for c in _cfg(content)["truques_oferecidos"]]


def _night_cat(data: dict[str, Any], cat_id: str, name: str | None) -> Cat:
    return Cat(id=cat_id, breed=data["raca"], sex=data["sexo"].upper(),
               nature=data["nature"], iv_atk=data["iv_atk"], iv_hp=data["iv_hp"],
               name=name, mania=data.get("mania"))


def _card(content: Content, card_id: str) -> Card:
    if card_id in content.specials:
        return card_from_special(content, card_id)
    return card_from_effect(content, card_id)


# ------------------------------------------------------------ passos
def night_begin(content: Content, save: SaveData) -> NightState:
    """Comeca a noite, ou devolve o estado salvo. So um save recem-criado por
    `new_game` (mesmo objeto) troca o gato; lido do arquivo, ninguem e apagado."""
    _cfg(content)
    if save.first_night is None:
        if not night_available(content, save):
            raise IllegalAction("a Primeira Noite nao esta disponivel neste save")
        save.first_night = NightState(new_game=save.created_now)
    return save.first_night


def _need(save: SaveData, step: str, what: str) -> NightState:
    state = save.first_night
    if state is None or state.step != step:
        now = None if state is None else state.step
        raise IllegalAction(f"{what}: noite em '{now}', esperado '{step}'")
    return state


def night_set_name(content: Content, save: SaveData, name: str) -> None:
    """Nomeia o vira-lata (cena 1) e passa ao 1o duelo."""
    state = _need(save, "nome", "night_set_name")
    name = name.strip() if isinstance(name, str) else ""
    limit = name_max_length(content)
    if not 0 < len(name) <= limit:
        raise IllegalAction(f"o nome precisa ter de 1 a {limit} caracteres")
    state.name, state.step = name, "duelo"


def night_pick_trick(content: Content, save: SaveData, trick_id: str) -> None:
    state = _need(save, "truque", "night_pick_trick")
    if trick_id not in _cfg(content)["truques_oferecidos"]:
        raise IllegalAction(f"truque nao oferecido: {trick_id!r}")
    state.trick, state.step = trick_id, "duelo"


def night_end(save: SaveData) -> None:
    """Fim da festa (taca no gramado): a noite sai do save."""
    _need(save, "festa", "night_end")
    save.first_night = None


# ------------------------------------------------------------ duelo
def _arrange(pool: list[tuple[str, Card]], order: list[str] | None, exact: bool,
             rng: Random) -> list[Card]:
    """Deck com `order` no topo. `exact`: so as cartas listadas; senao o resto vem
    embaralhado embaixo. Sem `order`: tudo embaralhado."""
    rest = list(pool)
    top: list[Card] = []
    for key in order or []:
        i = next(i for i, (k, _) in enumerate(rest) if k == key)
        top.append(rest.pop(i)[1])
    if order is not None and exact:
        return top
    rng.shuffle(rest)
    return top + [c for _, c in rest]


def _player_deck(content: Content, state: NightState, index: int,
                 rng: Random) -> list[Card]:
    night = _cfg(content)
    cats = [night_player_cat(content, state.name)]
    cats += [_night_cat(c, c["id"], c.get("nome")) for c in night["time"]]
    pool = [(c.id, card_from_cat(content, c)) for c in cats]
    pool += [(c, _card(content, c)) for c in night["cartas"]]
    order = night["duelos"][index].get("ordem_jogador")
    if index and state.trick is not None:
        pool.append((TRICK, _card(content, state.trick)))
        if order is not None and TRICK not in order:
            order = [TRICK, *order]      # sem posicao marcada: vai na mao inicial
    return _arrange(pool, order, index == 0, rng)


def _rival_deck(content: Content, data: dict[str, Any], index: int,
                rng: Random) -> DeckSpec:
    spec = enemy_deck_spec(content, data["rival"], rng)
    cards = [card_from_cat(content, c) for c in spec.cats] + spec.cards
    pool = [(c.breed or c.ref, c) for c in cards]
    deck = _arrange(pool, data.get("ordem_rival"), index == 0, rng)
    return DeckSpec(cards=deck, leader_hp=data["vida_rival"], rule=spec.rule, ordered=True)


def night_create_duel(content: Content, save: SaveData, rng: Random) -> NightDuel:
    """Cria o duelo atual da noite (de novo a cada revanche ou retomada). O jogador
    sempre comeca, sem dado. `rng` fica sendo o do duelo."""
    state = _need(save, "duelo", "night_create_duel")
    data = _cfg(content)["duelos"][state.duel]
    bonus = data.get("revanche_bonus", 0) * state.defeats.get(data["id"], 0)
    hp = run_hp(content, save.progress, ESTREIA) + bonus
    player = DeckSpec(cards=_player_deck(content, state, state.duel, rng), leader_hp=hp,
                      ordered=True)
    foe = _rival_deck(content, data, state.duel, rng)
    duel = new_duel(content, rng, player, foe, player_first=True)
    return NightDuel(duel=duel, index=state.duel, id=data["id"], rival=data["rival"],
                     lessons=copy.deepcopy(data.get("licoes", [])),
                     script=copy.deepcopy(data.get("roteiro_rival")))


# ------------------------------------------------------------ roteiro e licoes
def _target(value: int | None) -> Target | None:
    if value is None:
        return None
    return ("leader",) if value == -1 else ("slot", value)


def _scripted(duel: Duel, raw: dict[str, Any]) -> Action | None:
    """Acao do roteiro, ou None se ilegal agora."""
    action: Action
    if raw["acao"] == "atacar":
        action = Attack(raw["slot"], _target(raw["alvo"]))
    else:
        hand = duel.sides["enemy"].hand
        index = raw["mao"]
        if not 0 <= index < len(hand):
            return None
        target = _target(raw.get("alvo"))
        if hand[index].kind == "effect":
            action = PlayEffect(index, target or ("leader",))
        else:
            action = PlayCat(index, raw["slot"], target)
    return action if action in legal_actions(duel) else None


def _matches(night_duel: NightDuel, need: dict[str, Any], action: Action,
             trick: str | None) -> bool:
    kind = need["acao"]
    if kind == "passar":
        return isinstance(action, EndTurn)
    if "alvo" in need and getattr(action, "target", None) != _target(need["alvo"]):
        return False
    if kind == "atacar":
        return (isinstance(action, Attack)
                and need.get("slot", action.attacker_slot) == action.attacker_slot)
    if not isinstance(action, (PlayCat, PlayEffect)):
        return False
    wanted = need.get("carta")
    if wanted == TRICK:
        wanted = trick
    hand = night_duel.duel.sides["player"].hand
    if wanted is not None and hand[action.hand_index].ref != wanted:
        return False
    return "slot" not in need or getattr(action, "slot", None) == need["slot"]


def lesson_actions(night_duel: NightDuel, lesson: dict[str, Any],
                   trick: str | None = None) -> list[Action]:
    """Acoes legais que cumprem `lesson["exige"]` (todas as legais se nao exigir
    nada). Lista vazia = a licao nao da para cumprir agora: nao trave o jogador.
    `trick` (save.first_night.trick) resolve `"carta": "truque"`."""
    acts = legal_actions(night_duel.duel)
    need = lesson.get("exige")
    if not need:
        return acts
    return [a for a in acts if _matches(night_duel, need, a, trick)]


# ------------------------------------------------------------ fechamento
def night_finish_duel(content: Content, save: SaveData, night_duel: NightDuel,
                      rng: Random) -> NightResult:
    """Fecha o duelo terminado. Derrota: conta para a revanche e o passo continua o
    mesmo. Vitoria: proximo passo; na final, entrega os premios e vai para "festa"."""
    state = _need(save, "duelo", "night_finish_duel")
    if night_duel.closed or night_duel.index != state.duel:
        raise IllegalAction("night_finish_duel: duelo ja fechado ou de outro passo")
    if night_duel.duel.winner is None:
        raise IllegalAction("night_finish_duel: duelo ainda nao terminou")
    night_duel.closed = True
    if night_duel.duel.winner != "player":
        state.defeats[night_duel.id] = state.defeats.get(night_duel.id, 0) + 1
        return NightResult(won=False)
    if state.duel + 1 >= len(_cfg(content)["duelos"]):
        result = _reward(content, save, state, rng)
        state.step = "festa"
        return result
    state.duel += 1
    if state.trick is None:
        state.step = "truque"
    return NightResult(won=True)


def night_skip(content: Content, save: SaveData, rng: Random) -> NightResult:
    """"Pular" na pausa: encerra a noite com os mesmos premios de vence-la. Sem nome
    escolhido, sorteia um dos sugeridos."""
    state = night_begin(content, save)
    if state.step == "festa":          # premios ja entregues
        night_end(save)
        return NightResult(won=True)
    if state.name is None:
        state.name = night_suggested_name(content, rng)
    result = _reward(content, save, state, rng)
    save.first_night = None
    return result


def _replaced_cat(content: Content, save: SaveData) -> Cat | None:
    """Gato que sai para o vira-lata entrar: do deck, sem mania, de preferencia outro
    vira-lata (o mais antigo)."""
    breed = _cfg(content)["gato_do_jogador"]["raca"]
    by_id = {c.id: c for c in save.cats}
    deck = [by_id[i] for i in save.deck]
    busy = {b[k] for b in save.breeding for k in ("male", "female")}
    pool = [c for c in deck if c.mania is None] or [
        c for c in save.cats
        if c.mania is None and c.stage == "adult" and c.id not in busy] or deck
    return min(pool, key=lambda c: (c.breed != breed, c.id), default=None)


def _add_player_cat(content: Content, save: SaveData, name: str | None,
                    remove_old: bool) -> tuple[Cat, Cat | None]:
    """O vira-lata entra na colecao e no lugar de `old` no deck. `remove_old` (NOVO
    JOGO): `old` sai tambem da colecao; senao fica (a colecao cresce em um)."""
    old = _replaced_cat(content, save)
    cat = night_player_cat(content, name)
    cat.id = format_cat_id(save.next_cat_id)
    save.next_cat_id += 1
    if old is None or not remove_old:
        save.cats.append(cat)
    else:
        save.cats[save.cats.index(old)] = cat
    if old is not None and old.id in save.deck:
        save.deck[save.deck.index(old.id)] = cat.id
    elif len(save.deck) < player_deck_size(content):
        save.deck.append(cat.id)
    elif save.deck:
        save.deck[-1] = cat.id
    register_dex(save, cat)
    return cat, old


def _reward(content: Content, save: SaveData, state: NightState,
            rng: Random) -> NightResult:
    """O mesmo que vencer a Estreia: close_run, advance_after_run, create_adoption."""
    night = _cfg(content)
    duels = len(night["duelos"])
    cat, old = _add_player_cat(content, save, state.name, state.new_game)
    by_id = {c.id: c for c in save.cats}
    run = Run(content, rng, [by_id[i] for i in save.deck], stage=ESTREIA)
    run.status, run.result = "finished", "vitoria"
    run.nodes_cleared, run.wins = duels, {"batalha": duels}
    coins = duels * night["moedas_por_duelo"]
    settlement = settle(content, save, run, [("batalha", coins)] if coins else [])
    aftermath = advance_after_run(content, save, rng, duels)
    if not has_pending_adoption(save):
        create_adoption(content, save, rng, "vitoria", duels)
    return NightResult(won=True, settlement=settlement, aftermath=aftermath,
                       cat_id=cat.id, replaced=old)
