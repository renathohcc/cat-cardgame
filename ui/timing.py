"""Tempos e intensidades das animacoes do duelo, lidos de `data/ui_timing.json`.

Unica fonte de duracoes, amplitudes e escalas da UI. Le o JSON uma vez; valor faltando ou
invalido cai no padrao (`DEFAULTS`, igual ao arquivo), arquivo ausente usa so os padroes.
Sem pygame, sem RNG, sem threads (compativel com pygbag). Para testes: `Timing(dict)` ou
`use(Timing(...))`, e o `Controller` aceita `timing=`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PATH = Path(__file__).resolve().parent.parent / "data" / "ui_timing.json"

DEFAULTS: dict[str, Any] = {
    "beats": {"Attacked": 0.34, "CatPlayed": 0.4, "EffectPlayed": 0.4, "result": 0.55,
              "heal": 0.45, "buff": 0.45, "turn": 0.4, "Deadlock": 2.6, "deadhit": 0.6,
              "DuelEnded": 0.3, "default": 0.3},
    "lunge": {"duration": 0.25, "reach": 0.85},
    "hitstop": {"normal": 0.05, "lethal": 0.08, "leader": 0.07},
    "shake": {"leader_hit": {"amplitude": 2, "duration": 0.18},
              "lethal": {"amplitude": 5, "duration": 0.25}},
    "damage_number": {"pop_scale": 2.0, "pop_time": 0.12, "rise": 36, "life": 0.95,
                      "big_threshold": 5, "big_scale": 3},
    "poof": {"particles": 14, "life": 0.5, "speed": 60},
    "hand": {"draw_slide": 0.25, "play_arc": 0.3, "hover_lift": 14, "hover_scale": 1.25,
             "hover_spread": 10},
    "breathing": {"amplitude": 1, "period": 2.4},
    "turn_banner": {"duration": 0.9},
    "energy": {"gem_stagger": 0.06},
    "fade": {"scene": 0.2},
    "boss_intro": {"duration": 2.4},
    "economy": {"unlock_fade": 0.4, "unlock_fx_hold": 0.15, "sign_pulse_period": 1.4, "hud_flash": 0.9,
                "seal_time": 2.6, "seal_pop": 0.35, "seal_fade": 0.4, "goal_fill": 0.9, "coin_tick": 0.5,
                "area_toast": 3.0},
    "golpe": {
        "leve": {"recuo": 3, "investida": 0.22, "pausa": 0.04, "tremor_amplitude": 0, "tremor_duracao": 0.0,
                 "empurrao": 0},
        "medio": {"recuo": 6, "investida": 0.25, "pausa": 0.07, "tremor_amplitude": 2, "tremor_duracao": 0.15,
                  "empurrao": 3},
        "forte": {"recuo": 10, "investida": 0.3, "pausa": 0.14, "tremor_amplitude": 5, "tremor_duracao": 0.28,
                  "empurrao": 10},
        "final": {"recuo": 12, "investida": 0.35, "pausa": 0.2, "tremor_amplitude": 6, "tremor_duracao": 0.4,
                  "empurrao": 16, "camera_lenta_fator": 0.35, "camera_lenta_duracao": 1.2},
    },
    "mania": {"atraso": 0.2},
    "turno_rival": {"alvo": 3.0, "aceleracao_max": 2.5, "espera_fracao": 0.4,
                    "beats": {"turn": 0.6, "CatPlayed": 0.7, "EffectPlayed": 0.7, "result": 0.4},
                    "golpes_que_param": {"leve": 0, "medio": 0, "forte": 1, "final": 1}},
    "duelo": {"dado": 2.6, "espera_ia": 0.5},
    "palco": {"numero_intervalo": 0.35, "rosto_atingido": 1.2, "plateia": 0.9},
    "impacto": {"garra_atraso": 0.08, "poeira_atraso": 0.12, "explosao_atraso": 0.15, "explosao_escala": 2,
                "empurrao_duracao": 0.25},
    "estilos": {"impulso_fracao": 0.6,
                "sumico": {"salta_em": 0.4, "volta_em": 0.75, "some_de": 0.2, "some_ate": 0.45},
                "mergulho": {"altura": 40}},
    "audio": {"voz_volume": 0.9, "camada_fade": 0.8, "tom_sequencia": {"2": 1.12, "3": 1.26}},
    "balao": {"duracao": 2.2},
    "texto_sequencia": {"duracao": 1.2},
    "enemy_speed": {"options": {"1x": 1.0, "2x": 0.5, "rapido": 0.2}, "default": "1x"},
}

_POSITIVE = {("breathing", "period"), ("boss_intro", "duration"), ("economy", "unlock_fade"),
             ("economy", "sign_pulse_period"), ("economy", "seal_time"), ("economy", "goal_fill"),
             ("golpe", "final", "camera_lenta_fator"), ("turno_rival", "alvo"),
             ("turno_rival", "aceleracao_max"), ("audio", "camada_fade"), ("audio", "tom_sequencia", "2"),
             ("audio", "tom_sequencia", "3")}          # precisam ser > 0
_UNIT = {("lunge", "reach"), ("audio", "voz_volume"), ("estilos", "impulso_fracao")} | {
    ("estilos", "sumico", k) for k in ("salta_em", "volta_em", "some_de", "some_ate")}          # 0..1


class Section:
    """Bloco do JSON com acesso por atributo (`t.lunge.duration`) e por chave (`t.beats["x"]`)."""

    def __init__(self, data: dict) -> None:
        self._d = data

    def __getattr__(self, name: str) -> Any:
        try:
            v = self._d[name]
        except KeyError:
            raise AttributeError(name) from None
        return Section(v) if isinstance(v, dict) else v

    def __getitem__(self, key: str) -> Any:
        v = self._d[key]
        return Section(v) if isinstance(v, dict) else v

    def get(self, key: str, default: Any = None) -> Any:
        return self._d.get(key, default)

    def as_dict(self) -> dict:
        return self._d


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _ok(path: tuple[str, ...], default: Any, v: Any) -> bool:
    if not _num(v) or v < 0:
        return False
    if path in _POSITIVE and v <= 0:
        return False
    if path in _UNIT and v > 1:
        return False
    if isinstance(default, int) and not isinstance(default, bool):
        return v == int(v)
    return True


def _merge(default: dict, raw: Any, path: tuple[str, ...] = ()) -> dict:
    """Copia de `default` trocando por `raw` so o que for valido (sem erro, sem chave nova)."""
    out: dict = {}
    for k, d in default.items():
        v = raw.get(k) if isinstance(raw, dict) else None
        if isinstance(d, dict) and k != "options":
            out[k] = _merge(d, v, path + (k,))
        elif k == "options":
            ok = isinstance(v, dict) and v and all(_num(x) and x > 0 for x in v.values())
            out[k] = dict(v) if ok else dict(d)
        elif k == "default" and path == ("enemy_speed",):
            out[k] = v if isinstance(v, str) else d
        else:
            out[k] = (float(v) if isinstance(d, float) else v) if v is not None and _ok(path + (k,), d, v) else d
    if path == ("enemy_speed",) and out["default"] not in out["options"]:
        out["default"] = next(iter(out["options"]))
    return out


class Timing(Section):
    def __init__(self, raw: dict | None = None) -> None:
        super().__init__(_merge(DEFAULTS, raw or {}))


def load(path: Path | str | None = None) -> Timing:
    """Le e valida o JSON; qualquer falha (arquivo, JSON, tipo) devolve os padroes."""
    try:
        raw = json.loads(Path(path or PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}
    return Timing(raw if isinstance(raw, dict) else {})


_current: Timing | None = None


def current() -> Timing:
    global _current
    if _current is None:
        _current = load()
    return _current


def use(timing: Timing | None) -> None:
    """Troca o Timing global (None = recarrega do arquivo na proxima leitura). Para testes."""
    global _current
    _current = timing
