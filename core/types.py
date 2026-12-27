"""Tipos do core (dataclasses simples, serializaveis)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Stage = Literal["kitten", "adult"]
Sex = Literal["M", "F"]


@dataclass
class Cat:
    id: str
    breed: str
    sex: str
    nature: str
    iv_atk: int
    iv_hp: int
    stage: str = "adult"
    name: str | None = None
    rest_runs_left: int = 0
    runs_as_kitten: int = 0
    generation: int = 1                 # 1 = inicial/adotado; filhote = max(pais) + 1
    parents: list[str] = field(default_factory=list)   # [pai, mae] ou []
    history: dict[str, int] = field(default_factory=lambda: {
        "runs": 0, "duels_won": 0, "bosses_defeated": 0})
    mania: str | None = None            # id de data/manias.json (None = sem manias)


@dataclass
class NightState:
    """Onde o jogador esta na Primeira Noite (vai no save). Ver core/first_night.py."""
    step: str = "nome"              # "nome" | "duelo" | "truque" | "festa"
    duel: int = 0                   # indice do duelo atual em data/primeira_noite.json
    name: str | None = None         # nome do vira-lata
    trick: str | None = None        # truque escolhido
    defeats: dict[str, int] = field(default_factory=dict)   # id do duelo -> derrotas
    new_game: bool = False          # comecou no NOVO JOGO: o gato substituido sai da colecao


@dataclass(frozen=True)
class Stats:
    cost: int
    atk: int
    hp: int


@dataclass
class Content:
    breeds: dict[str, dict[str, Any]]
    natures: dict[str, dict[str, Any]]
    keywords: dict[str, dict[str, Any]]
    rules: dict[str, Any]
    extras: dict[str, Any] = field(default_factory=dict)
    # Fase 3: indexados por id (vazios se o arquivo de data/ nao existir)
    effects: dict[str, dict[str, Any]] = field(default_factory=dict)
    specials: dict[str, dict[str, Any]] = field(default_factory=dict)
    enemies: dict[str, dict[str, Any]] = field(default_factory=dict)
    run: dict[str, Any] | None = None   # data/run.json (None = sem run)
    shop: dict[str, Any] = field(default_factory=dict)   # data/shop.json ({} = sem loja)
    manias: dict[str, dict[str, Any]] = field(default_factory=dict)   # data/manias.json
    collars: dict[str, dict[str, Any]] = field(default_factory=dict)  # data/collars.json
    progression: dict[str, Any] | None = None   # data/progression.json (None = tudo liberado)
    night: dict[str, Any] | None = None   # data/primeira_noite.json (None = sem a noite)


# ---------------------------------------------------------------- duelo
from random import Random  # noqa: E402

Side = Literal["player", "enemy"]
Winner = Side
Target = tuple  # ("slot", n) ou ("leader",)


def other(side: str) -> str:
    return "enemy" if side == "player" else "player"


@dataclass
class Card:
    """Carta em deck/mao. `kind`: "cat" (gato de colecao), "special" (Espirito) ou "effect"."""
    kind: str
    ref: str                       # id do Cat, do Especial ou do efeito (data/)
    name: str
    cost: int
    atk: int = 0
    hp: int = 0
    keywords: tuple[str, ...] = ()
    breed: str | None = None
    # exibicao (None em cartas que nao sao gatos de colecao)
    breed_name: str | None = None
    cat_name: str | None = None    # nome dado ao gato, se houver
    sex: str | None = None
    nature: str | None = None
    iv_atk: int | None = None
    iv_hp: int | None = None
    text: str | None = None        # texto de jogo (efeito/Espirito)
    # acoes: do efeito (kind "effect") ou "ao entrar" (kind "special"); dicts de data/
    actions: tuple[dict[str, Any], ...] = ()
    mania: str | None = None       # so gatos de raca


@dataclass
class DeckSpec:
    """Deck de entrada do duelo: gatos adultos de colecao (`cats`) mais cartas
    prontas (`cards`: Espiritos, efeitos, gatos de raca com IV fixo)."""
    cats: list[Cat] = field(default_factory=list)
    cards: list[Card] = field(default_factory=list)
    leader_hp: int | None = None        # None = rules.duel.leader_hp
    rule: dict[str, Any] | None = None  # regra_propria do chefe
    leader_hp_max: int | None = None    # None = igual ao HP inicial do Lider
    collars: tuple[str, ...] = ()       # coleiras da run (data/collars.json)
    mania_in_hand: bool = False         # tutorial: mao inicial com um gato com mania
    ordered: bool = False               # nao embaralhar: `cats` + `cards` ja na ordem (topo = 0)


@dataclass
class FieldCat:
    card: Card
    atk: int
    hp: int
    hp_max: int
    keywords: tuple[str, ...]
    ready: bool = False            # pode atacar agora
    used_first_strike: bool = False
    attacked: bool = False         # ja atacou neste turno
    atk_bonus_turn: int = 0        # parte de `atk` que expira no fim do turno do dono
    pos_atk: int = 0               # parte de `atk` vinda da posicao (core/board.py)
    pos_hp: int = 0                # parte de `hp_max` vinda da posicao
    hp_deficit: int = 0            # dano escondido pelo piso de 1 HP ao perder HP maximo
    boxed: bool = False            # Fa de caixa: nao pode ser alvo
    napped: bool = False           # Dorminhoco: ja tirou o cochilo
    asleep: bool = False           # Dorminhoco: dormindo neste turno
    nap_bonus_used: bool = False   # Dorminhoco: ja atacou depois de acordar
    revives_used: int = 0          # Sete vidas: quantas vezes ja se salvou
    zoom_atk: int = 0              # parte de `atk` dada por Zoomies
    collar_bonus: tuple[str, ...] = ()   # coleiras que dao HP maximo a este gato agora

    @property
    def nap_bonus_ready(self) -> bool:
        return self.napped and not self.asleep and not self.nap_bonus_used

    @property
    def first_strike_available(self) -> bool:
        return "primeira-patada" in self.keywords and not self.used_first_strike

    @property
    def can_attack(self) -> bool:
        return self.ready


@dataclass
class SideState:
    leader_hp: int
    leader_hp_max: int
    deck: list[Card]               # topo = indice 0
    hand: list[Card]
    field: list[FieldCat | None]
    energy: int = 0
    turns_taken: int = 0
    initial_deck: list[Card] = field(default_factory=list)
    rule: dict[str, Any] | None = None
    collars: tuple[str, ...] = ()
    cats_played_turn: int = 0      # gatos jogados no turno corrente (Guizo)
    cats_played_duel: int = 0      # gatos jogados no duelo (Coleira neon)


# Acoes
@dataclass(frozen=True)
class PlayCat:
    hand_index: int
    slot: int
    target: Target | None = None   # alvo do "ao entrar" (Espiritos), se houver


@dataclass(frozen=True)
class PlayEffect:
    hand_index: int
    target: Target = ("leader",)


@dataclass(frozen=True)
class Attack:
    attacker_slot: int
    target: Target


@dataclass(frozen=True)
class EndTurn:
    pass


Action = PlayCat | PlayEffect | Attack | EndTurn


class IllegalAction(Exception):
    pass


# Eventos
@dataclass(frozen=True)
class DiceRolled:
    first: str


@dataclass(frozen=True)
class DrawSkipped:
    side: str


@dataclass(frozen=True)
class Deadlock:
    powers: dict
    first: str


@dataclass(frozen=True)
class TurnStarted:
    side: str
    turn: int          # n-esimo turno desse lado
    energy: int


@dataclass(frozen=True)
class Drew:
    side: str
    card: Card


@dataclass(frozen=True)
class CatPlayed:
    side: str
    slot: int
    card: Card


@dataclass(frozen=True)
class EffectPlayed:
    side: str
    card: Card
    target: Target


@dataclass(frozen=True)
class Attacked:
    side: str
    attacker_slot: int
    target: Target


@dataclass(frozen=True)
class DamageDealt:
    side: str          # lado do gato que recebeu
    slot: int
    amount: int
    hp_left: int


@dataclass(frozen=True)
class Healed:
    side: str
    slot: int
    amount: int
    hp_left: int


@dataclass(frozen=True)
class LeaderHealed:
    side: str          # lado do Lider curado
    amount: int
    hp_left: int


@dataclass(frozen=True)
class AtkBuffed:
    side: str
    slot: int
    amount: int
    atk: int           # ATK atual depois do bonus
    temporary: bool


@dataclass(frozen=True)
class AtkBuffExpired:
    side: str
    slot: int
    amount: int
    atk: int           # ATK depois de perder o bonus


@dataclass(frozen=True)
class AtkReduced:
    """Perda de ATK ate o fim do duelo (Sete vidas); vem depois do CatSurvived."""
    side: str
    slot: int
    amount: int
    atk: int           # ATK depois da perda


@dataclass(frozen=True)
class PositionChanged:
    """Bonus posicional mudou; os campos sao os valores atuais do gato."""
    side: str
    slot: int
    atk: int
    hp_left: int
    hp_max: int


@dataclass(frozen=True)
class ManiaTriggered:
    """Uma mania agiu (vem antes dos eventos do efeito)."""
    side: str
    slot: int
    mania: str


@dataclass(frozen=True)
class ManiaExpired:
    """Fim de um estado de mania: saiu da caixa (Fa de caixa) ou acordou (Dorminhoco)."""
    side: str
    slot: int
    mania: str


@dataclass(frozen=True)
class CatMoved:
    side: str
    from_slot: int
    to_slot: int


@dataclass(frozen=True)
class CatSurvived:
    """Ia sair e ficou (Sete vidas); vem depois do DamageDealt com hp_left 0."""
    side: str
    slot: int
    hp_left: int


@dataclass(frozen=True)
class CollarTriggered:
    """Uma coleira agiu (vem antes dos eventos do efeito). `slot` None = Lider/mao."""
    side: str
    collar: str
    slot: int | None = None


@dataclass(frozen=True)
class KeywordGained:
    side: str
    slot: int
    keyword: str


@dataclass(frozen=True)
class LeaderMaxChanged:
    side: str
    amount: int
    hp_left: int
    hp_max: int


@dataclass(frozen=True)
class CatDied:
    side: str
    slot: int
    card: Card


@dataclass(frozen=True)
class LeaderDamaged:
    side: str          # lado do Lider ferido
    amount: int
    hp_left: int


@dataclass(frozen=True)
class EnergyChanged:
    side: str
    energy: int


@dataclass(frozen=True)
class DuelEnded:
    winner: str


Event = (DiceRolled | DrawSkipped | Deadlock | TurnStarted | Drew | CatPlayed
         | EffectPlayed | Attacked | DamageDealt | Healed | LeaderHealed | AtkBuffed
         | AtkBuffExpired | AtkReduced | CatDied | PositionChanged
         | ManiaTriggered | ManiaExpired | CatMoved | CatSurvived
         | LeaderDamaged | EnergyChanged | DuelEnded
         | CollarTriggered | KeywordGained | LeaderMaxChanged)


@dataclass
class Duel:
    content: Content
    rng: Random
    sides: dict[str, SideState]
    turn_side: str
    first_side: str
    winner: str | None = None
    log: list = field(default_factory=list)
    # Estagnacao (impasse por janela): ver core/duel.py _stall_tick.
    stall_base: dict[str, int] | None = None   # HP dos Lideres no inicio da janela
    stall_half: int = 0                        # fins de turno desde o inicio da janela
    stall_rounds: int = 0                      # rodadas completas sem violacao
    stall_triggered: bool = False
    position_rules: tuple = ()                 # ver core/board.py


# Previa (T12.1): resultado de uma acao antes de aplica-la, para a UI desenhar.
@dataclass(frozen=True)
class CatPreview:
    """Gato afetado pela acao. `hp_after` >= 0 (0 = morre); `damage`/`heal` somados."""
    side: str
    slot: int
    hp_before: int
    hp_after: int
    atk_before: int
    atk_after: int     # ATK com buffs; vale ate o fim do turno se o buff for temporario
    damage: int = 0
    heal: int = 0
    dies: bool = False


@dataclass(frozen=True)
class LeaderPreview:
    side: str
    hp_before: int
    hp_after: int      # >= 0
    damage: int = 0    # dano bruto (pode passar do HP restante)
    heal: int = 0      # cura efetiva (ja limitada ao HP maximo)


@dataclass(frozen=True)
class Preview:
    """Efeito direto de `action` (sem a resolucao de impasse, que e sorteada).

    `cats`/`leaders` so trazem quem muda; `winner` = quem vence com esta acao;
    `deadlock` = a acao dispara o impasse logo depois (resultado sorteado, nao previsto).
    """
    action: Any
    cats: tuple[CatPreview, ...] = ()
    leaders: tuple[LeaderPreview, ...] = ()
    winner: str | None = None
    deadlock: bool = False

    def cat(self, side: str, slot: int) -> CatPreview | None:
        return next((c for c in self.cats if c.side == side and c.slot == slot), None)

    def leader(self, side: str) -> LeaderPreview | None:
        return next((x for x in self.leaders if x.side == side), None)


@dataclass
class SideView:
    leader_hp: int
    energy: int
    deck_count: int
    hand_count: int
    hand: list[Card] | None        # None para o lado oculto
    field: list[FieldCat | None]
    turns_taken: int
    leader_hp_max: int = 0
    rule: dict[str, Any] | None = None   # regra propria do chefe (exibicao)
    collars: tuple[str, ...] = ()
    hand_costs: list[int] | None = None  # custo efetivo de cada carta de `hand`


@dataclass
class DuelView:
    side: str
    turn_side: str
    winner: str | None
    me: SideView
    opponent: SideView
