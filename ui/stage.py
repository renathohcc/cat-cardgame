"""Palco do duelo (etapa A): leitura de `data/stage.json`, niveis de golpe, falas e camadas de
musica. Puro (sem pygame) e so de apresentacao: le o estado/eventos, nunca decide regra.

Arquivo ausente ou invalido cai nos padroes (sem falas, limiares de fabrica).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from random import Random
from typing import Any, Callable

PATH = Path(__file__).resolve().parent.parent / "data" / "stage.json"
AUDIO_DIR = PATH.parent.parent / "assets" / "audio"
LEVELS = ("leve", "medio", "forte", "final")
ALWAYS = ("entrada", "vitoria", "derrota")     # fora do limite de vozes por turno
QUEUED = ("vitoria", "derrota")                # esperam o balao atual terminar

_current: dict | None = None


def load(path: Path | str | None = None) -> dict:
    try:
        data = json.loads(Path(path or PATH).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def current() -> dict:
    global _current
    if _current is None:
        _current = load()
    return _current


def rival_cfg(enemy_id: str | None) -> dict | None:
    """Configuracao do rival no palco, ou None (usa o retrato atual, sem falas)."""
    return current().get("rivais", {}).get(enemy_id or "")


def scenario(enemy_id: str | None) -> str:
    return (rival_cfg(enemy_id) or {}).get("cenario") or current().get("cenario_padrao", "beco")


def breed_cfg(breed: str | None) -> dict:
    """Apresentacao da raca no duelo (`racas`): efeito, miado, movimento, espelhar."""
    return current().get("racas", {}).get(breed or "", {})


def hit_level(damage: int, final: bool) -> str:
    """leve / medio / forte pelos limiares de `golpes`; `final` = derruba o Lider."""
    if final:
        return "final"
    g = current().get("golpes", {})
    if damage <= g.get("leve_ate", 2):
        return "leve"
    return "medio" if damage <= g.get("medio_ate", 4) else "forte"


def is_desperate(hp: int, hp_max: int, pct: int | None = None) -> bool:
    if pct is None:
        pct = current().get("desesperado_ate_pct", 30)
    return bool(hp_max) and hp * 100 <= hp_max * pct


def sequence_label(n: int) -> str | None:
    """"DUPLO!", "TRIPLO!"; acima do ultimo, repete o ultimo."""
    seq = current().get("sequencia", {})
    keys = sorted(int(k) for k in seq if str(k).isdigit())
    if not keys or n < keys[0]:
        return None
    return seq[str(max(k for k in keys if k <= n))]


def music_cfg() -> dict:
    return current().get("musica", {})


def rival_layers(enemy_id: str | None) -> dict[str, str] | None:
    """Camadas proprias do rival (`rivais.<id>.musica.camadas`), so com os tres arquivos
    presentes; senao None (vale a musica global)."""
    files = ((rival_cfg(enemy_id) or {}).get("musica") or {}).get("camadas") or {}
    if not {"base", "percussao", "tensao"} <= set(files):
        return None
    if not all((AUDIO_DIR / files[k]).is_file() for k in ("base", "percussao", "tensao")):
        return None
    return files


def rival_intro(enemy_id: str | None) -> str:
    """Introducao da trilha (`rivais.<id>.musica.intro`), so junto das camadas proprias e com o
    arquivo presente; senao ""."""
    if rival_layers(enemy_id) is None:
        return ""
    rel = rival_cfg(enemy_id)["musica"].get("intro") or ""
    return rel if rel and (AUDIO_DIR / rel).is_file() else ""


def layer_files(enemy_id: str | None = None) -> list[str]:
    files = list((rival_layers(enemy_id) or music_cfg().get("camadas") or {}).values())
    intro = rival_intro(enemy_id)
    return files + [intro] if intro else files


def music_layers(turn: int, leaders: list[tuple[int, int]],
                 enemy_id: str | None = None) -> list[tuple[str, float]]:
    """[(arquivo, ganho)] das camadas: base sempre, percussao a partir do turno configurado,
    tensao com algum Lider em perigo. Vazio se nao ha camadas no stage.json."""
    cfg = music_cfg()
    files = rival_layers(enemy_id) or cfg.get("camadas") or {}
    if not {"base", "percussao", "tensao"} <= set(files):
        return []
    drums = turn >= cfg.get("percussao_a_partir_do_turno", 3)
    tense = any(is_desperate(hp, mx, cfg.get("tensao_lider_ate_pct", 30)) for hp, mx in leaders)
    return [(files["base"], 1.0), (files["percussao"], 1.0 if drums else 0.0),
            (files["tensao"], 1.0 if tense else 0.0)]


def duck() -> float:
    return float(music_cfg().get("duck_na_voz", 0.4))


@dataclass
class Balloon:
    moment: str
    text: str
    expression: str
    audio: str
    left: float
    parts: tuple = ()          # [{"voz", "texto"}] quando a fala tem duas vozes


def night_line(enemy_id: str | None, moment: str, seconds: float = 4.0) -> Balloon | None:
    """Fala da Primeira Noite (`rivais.<id>.falas_noite`), ou None."""
    spec = (rival_cfg(enemy_id) or {}).get("falas_noite", {}).get(moment)
    if not spec or not spec.get("linhas"):
        return None
    line = spec["linhas"][0]
    return Balloon(moment, line["texto"], spec.get("expressao", "normal"), line.get("audio", ""), seconds,
                   tuple(line.get("partes", ())))


class VoiceDirector:
    """Quem fala o que e quando. Sorteios com o `Random` injetado."""

    def __init__(self, cfg: dict | None, rng: Random, duration: float,
                 length: Callable[[str], float] | None = None) -> None:
        """`duration` e o minimo do balao; `length(audio)` da a duracao real do som (0 sem som)."""
        self.length = length
        self.cfg = cfg or {}
        self.rng = rng
        self.duration = duration
        self.balloon: Balloon | None = None
        self.queued: Balloon | None = None
        self.turn_voices = 0
        self._last: dict[str, str] = {}
        self._spent: set[str] = set()

    def new_turn(self) -> None:
        self.turn_voices = 0

    def trigger(self, moment: str) -> Balloon | None:
        """Tenta a fala de `moment`. Devolve o balao que COMECA agora (ou None)."""
        spec = self.cfg.get("falas", {}).get(moment)
        if not spec or not spec.get("linhas") or moment in self._spent:
            return None
        if moment not in QUEUED and self.balloon is not None and self.balloon.moment in QUEUED:
            return None                              # nada corta a fala de vitoria/derrota
        limited = moment not in ALWAYS
        if limited and self.turn_voices >= self.cfg.get("max_vozes_por_turno", 1):
            return None
        chance = spec.get("chance", 1.0)
        if chance < 1.0 and self.rng.random() >= chance:
            return None
        lines = spec["linhas"]
        options = [ln for ln in lines if ln["texto"] != self._last.get(moment)] or lines
        line = self.rng.choice(options)
        self._last[moment] = line["texto"]
        if spec.get("uma_vez"):
            self._spent.add(moment)
        if limited:
            self.turn_voices += 1
        got = Balloon(moment, line["texto"], spec.get("expressao", "normal"), line.get("audio", ""),
                      self._time_for(line.get("audio", "")), tuple(line.get("partes", ())))
        if moment in QUEUED and self.balloon is not None:
            self.queued = got
            return None
        self.balloon = got
        return got

    def _time_for(self, rel: str) -> float:
        """O balao (e com ele o duck e a fila) dura o som inteiro, no minimo `duration`."""
        real = self.length(rel) if self.length is not None and rel else 0.0
        return max(self.duration, real)

    def update(self, dt: float) -> Balloon | None:
        """Anda o balao; devolve o da fila quando ele comeca."""
        if self.balloon is not None:
            self.balloon.left -= dt
            if self.balloon.left <= 0:
                self.balloon = None
        if self.balloon is None and self.queued is not None:
            self.balloon, self.queued = self.queued, None
            return self.balloon
        return None


def breed_of(card: Any) -> str | None:
    return getattr(card, "breed", None)
