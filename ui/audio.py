"""Audio da UI: efeitos por cue, musica por contexto, volumes, mudo e preferencias.

Pensado para a UI chamar so `audio.sfx("ui_click")` / `audio.music("duelo")`:
  - o `AudioManager` le `data/audio.json`, escolhe variacoes com um `random.Random` injetado,
    aplica cooldown por cue com relogio injetavel e cuida da troca de musica (fade);
  - o mixer fica atras de um `Backend`: `PygameBackend` (real, init protegido) ou `NullBackend`
    (silencio). Sem dispositivo de audio, sem arquivo ou com qualquer erro, tudo vira no-op;
  - o gerenciador padrao do modulo e silencioso (testes/capturas); os apps instalam o real
    com `setup()`. Nada de threads; a troca de musica anda em `update()` (chamado por quadro).
Variaveis de ambiente: CHAOSCATS_AUDIO=off (sem audio) | fail (simula falha do mixer).
"""
from __future__ import annotations

import json
import os
import random
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from ui import stage, timing

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data" / "audio.json"
AUDIO_DIR = ROOT / "assets" / "audio"
PREFS_NAME = "prefs.json"
# Pasta unica das preferencias (a mesma do save padrao do jogo), em todos os modos.
PREFS_DIR = ROOT / "saves"
RETRY_MS = 2000
VOLUME_STEP = 0.1
FADE_MS = 600
FADE_OUT_MS = 300
RESERVED_CHANNELS = 4               # 0..2 camadas de musica, 3 voz (efeitos nao os roubam)
VOICE_CHANNEL = 3


def _clamp(v: float) -> float:
    return max(0.0, min(1.0, float(v)))


# ------------------------------------------------------------------ backends
class Backend(Protocol):
    available: bool

    def load_sound(self, path: Path) -> Any | None: ...
    def play_sound(self, sound: Any, volume: float) -> None: ...
    def music_start(self, path: Path, loop: bool, volume: float, fade_ms: int) -> bool: ...
    def music_stop(self) -> None: ...
    def music_set_volume(self, volume: float) -> None: ...


class NullBackend:
    """Silencio total: nada carrega, nada toca."""
    available = False

    def load_sound(self, path: Path) -> Any | None:
        return None

    def play_sound(self, sound: Any, volume: float) -> None:
        return None

    def music_start(self, path: Path, loop: bool, volume: float, fade_ms: int) -> bool:
        return False

    def music_stop(self) -> None:
        return None

    def music_set_volume(self, volume: float) -> None:
        return None


class PygameBackend:
    """pygame.mixer com init protegido: se falhar, `available` fica False e tudo e no-op."""

    def __init__(self) -> None:
        self.available = False
        self._pg: Any = None
        self.disabled = os.environ.get("CHAOSCATS_AUDIO", "").lower() == "off"
        self.try_init()

    def try_init(self) -> bool:
        """(Re)tenta iniciar o mixer; nunca levanta. Devolve `available`."""
        if self.available:
            return True
        mode = os.environ.get("CHAOSCATS_AUDIO", "").lower()
        try:
            if mode == "off":
                self.disabled = True
                return False
            if mode == "fail":
                raise RuntimeError("falha de mixer simulada")
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self._pg = pygame
            self.available = bool(pygame.mixer.get_init())
        except Exception:  # noqa: BLE001 - sem dispositivo/driver: o jogo segue mudo
            self.available = False
        return self.available

    def load_sound(self, path: Path) -> Any | None:
        if not self.available or not path.is_file():
            return None
        try:
            return self._pg.mixer.Sound(str(path))
        except Exception:  # noqa: BLE001
            return None

    def play_sound(self, sound: Any, volume: float) -> None:
        try:
            sound.set_volume(_clamp(volume))
            sound.play()
        except Exception:  # noqa: BLE001
            pass

    def music_start(self, path: Path, loop: bool, volume: float, fade_ms: int) -> bool:
        if not self.available or not path.is_file():
            return False
        try:
            m = self._pg.mixer.music
            m.load(str(path))
            m.set_volume(_clamp(volume))
            m.play(-1 if loop else 0, 0.0, fade_ms)
            return True
        except Exception:  # noqa: BLE001
            return False

    def music_stop(self) -> None:
        if self.available:
            try:
                self._pg.mixer.music.stop()
            except Exception:  # noqa: BLE001
                pass

    def music_set_volume(self, volume: float) -> None:
        if self.available:
            try:
                self._pg.mixer.music.set_volume(_clamp(volume))
            except Exception:  # noqa: BLE001
                pass

    # -------------------------------------------------- canais reservados (camadas e voz)
    def _channel(self, i: int) -> Any:
        mx = self._pg.mixer
        if mx.get_num_channels() < 16:
            mx.set_num_channels(16)
        mx.set_reserved(RESERVED_CHANNELS)
        return mx.Channel(i)

    def layers_start(self, sounds: list, volumes: list[float], intro: Any = None) -> bool:
        """Toca as camadas em laco, cada uma num canal, disparadas juntas (sincronizadas).

        Com `intro`: ela toca uma vez no canal da base e os outros dois tocam um silencio do mesmo
        tamanho; cada canal tem a sua camada na fila (`Channel.queue`, emenda sem silencio) e
        `layers_keep` repoe a fila a cada quadro, o que faz o laco."""
        if not self.available or any(s is None for s in sounds):
            return False
        try:
            channels = [self._channel(i) for i in range(len(sounds))]
            for ch, vol in zip(channels, volumes):
                self._halt(ch)
                ch.set_volume(_clamp(vol))
            if intro is None:
                for ch, snd in zip(channels, sounds):
                    ch.play(snd, loops=-1)
            else:
                pad = self._pg.mixer.Sound(buffer=bytes(len(intro.get_raw())))
                for i, (ch, snd) in enumerate(zip(channels, sounds)):
                    ch.play(intro if i == 0 else pad)
                    ch.queue(snd)
            for ch, vol in zip(channels, volumes):    # play() repoe o volume do canal
                ch.set_volume(_clamp(vol))
            return True
        except Exception:  # noqa: BLE001
            return False

    @staticmethod
    def _halt(channel: Any) -> None:
        """`stop()` num canal com fila comeca o som da fila: para duas vezes."""
        channel.stop()
        channel.stop()

    def layers_keep(self, sounds: list) -> bool:
        """Laco das camadas depois de uma introducao: repoe a fila. Se o jogo ficou parado e a
        fila secou, religa as tres juntas em laco e devolve False (nao precisa mais chamar)."""
        try:
            channels = [self._pg.mixer.Channel(i) for i in range(len(sounds))]
            if not all(ch.get_busy() for ch in channels):
                for ch in channels:
                    self._halt(ch)
                for ch, snd in zip(channels, sounds):
                    volume = ch.get_volume()
                    ch.play(snd, loops=-1)
                    ch.set_volume(volume)
                return False
            for ch, snd in zip(channels, sounds):
                if ch.get_queue() is None:
                    ch.queue(snd)
        except Exception:  # noqa: BLE001
            return False
        return True

    def layers_set_volume(self, volumes: list[float]) -> None:
        try:
            for i, vol in enumerate(volumes):
                self._pg.mixer.Channel(i).set_volume(_clamp(vol))
        except Exception:  # noqa: BLE001
            pass

    def layers_stop(self) -> None:
        try:
            for i in range(VOICE_CHANNEL):
                self._halt(self._pg.mixer.Channel(i))
        except Exception:  # noqa: BLE001
            pass

    def length(self, sound: Any) -> float:
        try:
            return float(sound.get_length())
        except Exception:  # noqa: BLE001
            return 0.0

    def play_voice(self, sound: Any, volume: float) -> None:
        try:
            ch = self._channel(VOICE_CHANNEL)
            ch.play(sound)                 # a fala nova corta a anterior
            ch.set_volume(_clamp(volume))
        except Exception:  # noqa: BLE001
            pass

    def pitched(self, sound: Any, factor: float) -> Any:
        """Copia do som reamostrada (mais aguda e curta). Falhou: devolve o original."""
        try:
            from array import array
            _, fmt, channels = self._pg.mixer.get_init()
            if fmt not in (-16, 32784):
                return sound
            src = array("h")
            src.frombytes(sound.get_raw())
            frames = len(src) // channels
            out = array("h")
            for k in range(int(frames / factor)):
                j = int(k * factor) * channels
                out.extend(src[j:j + channels])
            return self._pg.mixer.Sound(buffer=out.tobytes())
        except Exception:  # noqa: BLE001
            return sound


# ------------------------------------------------------------------ catalogo e prefs
def load_catalog(path: Path = CATALOG_PATH) -> dict:
    """Le data/audio.json; qualquer problema vira catalogo vazio (jogo mudo)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def read_prefs(path: Path | None) -> dict:
    """Leitura tolerante: ausente/corrompido/valores invalidos -> {} (usa os padroes)."""
    if path is None:
        return {}
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    if not isinstance(raw, dict):
        return {}
    out: dict = {}
    for key in ("music", "sfx"):
        v = raw.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v:
            out[key] = _clamp(v)
    if isinstance(raw.get("muted"), bool):
        out["muted"] = raw["muted"]
    v = raw.get("volume_voz")
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v:
        out["volume_voz"] = _clamp(v)
    return out


def read_raw_prefs(path: Path | None) -> dict:
    """Conteudo bruto do prefs.json (dict) ou {}: base para as chaves que nao sao de audio."""
    if path is None:
        return {}
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    return raw if isinstance(raw, dict) else {}


def write_prefs(path: Path | None, prefs: dict) -> bool:
    """Escrita atomica (tmp + replace). Mescla com o arquivo existente (preserva as chaves de
    outras telas, ex.: opcoes). Devolve False se nao deu (sem derrubar o jogo)."""
    if path is None:
        return False
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        merged = {**read_raw_prefs(path), "version": 1, **prefs}
        tmp.write_text(json.dumps(merged, indent=2), encoding="utf-8")
        os.replace(tmp, path)
        return True
    except Exception:  # noqa: BLE001
        return False


def default_clock_ms() -> float:
    return time.monotonic() * 1000.0


# ------------------------------------------------------------------ gerenciador
class AudioManager:
    def __init__(self, backend: Backend | None = None, catalog: dict | None = None,
                 audio_dir: Path = AUDIO_DIR, rng: random.Random | None = None,
                 clock_ms: Callable[[], float] = default_clock_ms,
                 prefs_path: Path | None = None,
                 prefs_fallbacks: tuple[Path, ...] = ()) -> None:
        self.backend: Backend = backend or NullBackend()
        self.catalog = load_catalog() if catalog is None else catalog
        self.audio_dir = Path(audio_dir)
        self.rng = rng or random.Random()
        self.clock_ms = clock_ms
        self.prefs_path = Path(prefs_path) if prefs_path is not None else None
        vols = self.catalog.get("volumes", {})
        self.default_music = _clamp(vols.get("musica", 0.7))
        self.default_sfx = _clamp(vols.get("efeitos", 0.8))
        self.music_volume = self.default_music
        self.sfx_volume = self.default_sfx
        self.muted = False
        self.voice_volume = timing.current().audio.voz_volume
        self._voice_saved = False                   # so grava a chave se ja existia ou mudou
        self.voice_requests: list[str] = []
        self.duck = 1.0                             # musica abaixada enquanto o rival fala
        self.layers_on = False
        self._layer_files: list[str] = []
        self._layer_queue: list | None = None      # camadas em fila depois de uma introducao
        self._layer_token: Any = None              # duelo que ligou as camadas
        self._layer_targets: list[float] = []
        self._layer_gains: list[float] = []
        self._pitched: dict[tuple[str, int], Any] = {}
        self.requests: Counter[str] = Counter()     # cues pedidos (mesmo em cooldown/silencio)
        self.total_requests = 0
        self.context: str | None = None
        self.track: str | None = None               # faixa alvo
        self.playing: str | None = None             # faixa realmente tocando
        self._last_ms: dict[str, float] = {}
        self._cache: dict[str, Any | None] = {}
        self._fade_out_until: float | None = None   # musica atual sumindo antes de trocar
        self._last_retry_ms: float | None = None
        prefs: dict = {}
        if self.prefs_path is None or not self.prefs_path.is_file():
            for old in prefs_fallbacks:         # caminho antigo: so leitura
                prefs = read_prefs(old)
                if prefs:
                    break
        else:
            prefs = read_prefs(self.prefs_path)
        self.apply_prefs(prefs)

    # -------------------------------------------------------------- mixer tardio
    def retry_backend(self) -> bool:
        """Tenta iniciar o mixer (ex.: navegador so libera audio apos um gesto).
        Limitado a 1 tentativa a cada RETRY_MS; ao iniciar, retoma a musica do contexto."""
        be = self.backend
        if be.available or getattr(be, "disabled", True) or not hasattr(be, "try_init"):
            return False
        now = self.clock_ms()
        if self._last_retry_ms is not None and now - self._last_retry_ms < RETRY_MS:
            return False
        self._last_retry_ms = now
        if not be.try_init():
            return False
        self._cache.clear()
        self.stop_layers()                  # o proximo quadro religa as camadas
        if self.track is not None and self._fade_out_until is None:
            self._start_track()
        return True

    # -------------------------------------------------------------- prefs
    def apply_prefs(self, prefs: dict) -> None:
        self.music_volume = prefs.get("music", self.music_volume)
        self.sfx_volume = prefs.get("sfx", self.sfx_volume)
        self.muted = prefs.get("muted", self.muted)
        if "volume_voz" in prefs:
            self.voice_volume, self._voice_saved = prefs["volume_voz"], True
        self._apply_music_volume()

    def save_prefs(self) -> bool:
        data = {"music": round(self.music_volume, 2), "sfx": round(self.sfx_volume, 2), "muted": self.muted}
        if self._voice_saved:
            data["volume_voz"] = round(self.voice_volume, 2)
        return write_prefs(self.prefs_path, data)

    # -------------------------------------------------------------- volumes
    def volume_of(self, which: str) -> float:
        if which == "voz":
            return self.voice_volume
        return self.music_volume if which == "musica" else self.sfx_volume

    def set_volume(self, which: str, value: float) -> None:
        v = round(_clamp(value), 2)
        if which == "musica":
            self.music_volume = v
        elif which == "voz":
            self.voice_volume, self._voice_saved = v, True
        else:
            self.sfx_volume = v
        self._apply_music_volume()
        self.save_prefs()

    def adjust_volume(self, which: str, steps: int) -> float:
        """Soma `steps` passos de 10% (arredonda para o multiplo de 10%)."""
        cur = round(self.volume_of(which) / VOLUME_STEP)
        self.set_volume(which, (cur + steps) * VOLUME_STEP)
        return self.volume_of(which)

    def set_muted(self, muted: bool) -> None:
        self.muted = bool(muted)
        self._apply_music_volume()
        self.save_prefs()

    def toggle_mute(self) -> bool:
        self.set_muted(not self.muted)
        return self.muted

    def _track_volume(self) -> float:
        if self.muted:
            return 0.0
        base = self.catalog.get("music", {}).get(self.playing or "", {}).get("volume", 1.0)
        return _clamp(self.music_volume * base * self.duck)

    def _apply_music_volume(self) -> None:
        if self.layers_on:
            self._apply_layers()
        elif self._fade_out_until is None:
            self.backend.music_set_volume(self._track_volume())

    # -------------------------------------------------------------- efeitos
    def _sound(self, rel: str) -> Any | None:
        if rel not in self._cache:
            self._cache[rel] = self.backend.load_sound(self.audio_dir / rel)
        return self._cache[rel]

    def play(self, cue: str, step: int = 1) -> bool:
        """Toca o cue (variacao sorteada). Devolve True se mandou tocar de fato. `step` > 1 sobe
        o tom (sequencia de derrotas)."""
        self.requests[cue] += 1
        self.total_requests += 1
        spec = self.catalog.get("sfx", {}).get(cue)
        if not spec or not spec.get("files"):
            return False
        now = self.clock_ms()
        cd = spec.get("cooldown_ms", 0)
        last = self._last_ms.get(cue)
        if cd and step == 1 and last is not None and now - last < cd:
            return False
        self._last_ms[cue] = now
        files = list(spec["files"])
        first = self.rng.randrange(len(files))
        if self.muted or not self.backend.available:
            return False
        for rel in files[first:] + files[:first]:       # se a variacao falta, tenta a outra
            snd = self._sound(rel)
            if snd is not None:
                if step > 1 and hasattr(self.backend, "pitched"):
                    # sequencia de derrotas: o som sobe de tom
                    tones = timing.current().audio.tom_sequencia.as_dict()
                    key = (rel, min(step, max(int(k) for k in tones)))
                    if key not in self._pitched:
                        self._pitched[key] = self.backend.pitched(snd, tones[str(key[1])])
                    snd = self._pitched[key]
                self.backend.play_sound(snd, self.sfx_volume * _clamp(spec.get("volume", 1.0)))
                return True
        return False

    # -------------------------------------------------------------- voz
    def voice(self, rel: str) -> bool:
        """Toca uma fala gravada (`assets/audio/<rel>`) no canal da voz."""
        self.voice_requests.append(rel)
        if self.muted or not rel or not self.backend.available or self.voice_volume <= 0:
            return False
        snd = self._sound(rel)
        if snd is None:
            return False
        play = getattr(self.backend, "play_voice", self.backend.play_sound)
        play(snd, self.voice_volume)
        return True

    def voice_length(self, rel: str) -> float:
        """Duracao (s) da fala gravada; 0 sem mixer, sem arquivo ou sem como medir."""
        if not rel or not self.backend.available or not hasattr(self.backend, "length"):
            return 0.0
        snd = self._sound(rel)
        return self.backend.length(snd) if snd is not None else 0.0

    # -------------------------------------------------------------- camadas
    def preload_step(self, enemy_id: str | None = None) -> bool:
        """Carrega UMA camada ainda nao carregada (chamar fora do duelo, um passo por quadro):
        decodificar as tres na entrada do duelo trava o navegador. False = nada a fazer."""
        if not self.backend.available or not hasattr(self.backend, "layers_start"):
            return False
        for rel in stage.layer_files(enemy_id):
            if rel not in self._cache:
                self._sound(rel)
                return True
        return False

    def play_layers(self, context: str, layers: list[tuple[str, float]], intro: str = "",
                    token: Any = None) -> bool:
        """Musica em camadas sincronizadas: [(arquivo, ganho)]. Chamar a cada quadro com os
        ganhos atuais. False = indisponivel (use a faixa do contexto). `intro` toca uma vez antes
        do laco, de novo a cada `token` (duelo) diferente."""
        if not layers or not self.backend.available or not hasattr(self.backend, "layers_start"):
            return False
        targets = [g for _, g in layers]
        if self.layers_on and (self._layer_files != [rel for rel, _ in layers]
                               or intro and token is not self._layer_token):
            self.stop_layers()                  # outro rival, ou novo duelo com introducao
        if not self.layers_on:
            sounds = [self._sound(rel) for rel, _ in layers]
            if any(s is None for s in sounds):
                return False
            self.backend.music_stop()
            self._fade_out_until = None
            self._layer_gains = list(targets)
            start = [0.0 if self.muted else self.music_volume * g * self.duck for g in targets]
            opening = self._sound(intro) if intro else None
            extra = {} if opening is None else {"intro": opening}
            if not self.backend.layers_start(sounds, start, **extra):
                return False
            self._layer_queue = sounds if opening is not None else None
            self._layer_token = token
            self.layers_on = True
            self._layer_files = [rel for rel, _ in layers]
            self.playing = None
            self.track = "camadas"
        self.context = context
        self._layer_targets = targets
        return True

    def _apply_layers(self) -> None:
        base = 0.0 if self.muted else self.music_volume * self.duck
        self.backend.layers_set_volume([_clamp(base * g) for g in self._layer_gains])

    def stop_layers(self) -> None:
        if self.layers_on:
            self.layers_on = False
            self._layer_queue = self._layer_token = None
            self.backend.layers_stop()
            self.track = None

    def cut_music(self) -> None:
        """Golpe final: a musica para na hora (volta no proximo contexto pedido)."""
        if self.layers_on or self.track is not None:
            self.stop_music()

    def set_duck(self, value: float) -> None:
        if value != self.duck:
            self.duck = value
            self._apply_music_volume()

    # -------------------------------------------------------------- musica
    def music_for(self, context: str) -> str | None:
        return self.catalog.get("contexts", {}).get(context)

    def set_context(self, context: str) -> None:
        """Pede a musica do contexto. Mesma faixa ja tocando/pedida: nao faz nada."""
        self.stop_layers()
        self.context = context
        track = self.music_for(context)
        if track is None or track == self.track:
            return
        self.track = track
        if self.playing is None:
            self._start_track()
        elif self._fade_out_until is None:
            self._fade_out_until = self.clock_ms() + FADE_OUT_MS

    def _start_track(self) -> None:
        self._fade_out_until = None
        spec = self.catalog.get("music", {}).get(self.track or "")
        self.playing = None
        if not spec:
            return
        self.playing = self.track
        ok = self.backend.music_start(self.audio_dir / spec["file"], bool(spec.get("loop", True)),
                                      self._track_volume(), FADE_MS)
        if not ok:
            self.playing = None

    def stop_music(self) -> None:
        self.stop_layers()
        self.track = self.playing = self.context = None
        self._fade_out_until = None
        self.backend.music_stop()

    def update(self, dt: float = 0.0) -> None:
        """Anda a troca de musica (fade-out da atual, depois fade-in da nova) e as camadas."""
        if self.layers_on:
            step = max(0.0, dt) / timing.current().audio.camada_fade
            self._layer_gains = [min(t, g + step) if t > g else max(t, g - step)
                                 for g, t in zip(self._layer_gains, self._layer_targets)]
            self._apply_layers()
            if self._layer_queue is not None and not self.backend.layers_keep(self._layer_queue):
                self._layer_queue = None
            return
        if self._fade_out_until is None:
            return
        left = self._fade_out_until - self.clock_ms()
        if left > 0:
            frac = left / FADE_OUT_MS
            self.backend.music_set_volume(self._track_volume() * frac)
            return
        self.backend.music_stop()
        self.playing = None
        self._start_track()


# ------------------------------------------------------------------ gerenciador global
_current: AudioManager = AudioManager()


def manager() -> AudioManager:
    return _current


def install(mgr: AudioManager) -> AudioManager:
    global _current
    _current = mgr
    return mgr


def setup(prefs_dir: Path | str | None = PREFS_DIR,
          legacy_dirs: tuple[Path | str, ...] = ()) -> AudioManager:
    """Instala o gerenciador real (mixer protegido); prefs em `<prefs_dir>/prefs.json`
    (padrao: PREFS_DIR, igual em todos os modos). `legacy_dirs`: pastas antigas lidas se faltar."""
    path = Path(prefs_dir) / PREFS_NAME if prefs_dir is not None else None
    old = tuple(Path(d) / PREFS_NAME for d in legacy_dirs)
    return install(AudioManager(PygameBackend(), prefs_path=path, prefs_fallbacks=old))


def on_event(ev: Any) -> None:
    """Chamar para cada evento pygame: no 1o clique/tecla (e a cada ~2 s) tenta o mixer de novo."""
    if getattr(ev, "type", None) in _GESTURES:
        _current.retry_backend()


_GESTURES = {1025, 768, 1792}   # MOUSEBUTTONDOWN, KEYDOWN, FINGERDOWN


def sfx(cue: str) -> None:
    _current.play(cue)


def music(context: str) -> None:
    _current.set_context(context)


def update(dt: float = 0.0) -> None:
    _current.update(dt)


def voice(rel: str) -> None:
    _current.voice(rel)


def voice_length(rel: str) -> float:
    return _current.voice_length(rel)


def scene_music(context: str, duel: Any = None) -> None:
    """Musica do quadro. `duel` = Controller do duelo na tela: o comum usa as camadas do
    stage.json (chefe mantem a faixa propria), abaixa na fala e corta no golpe final."""
    mgr = _current
    if duel is None:
        mgr.preload_step()
        mgr.set_duck(1.0)
        mgr.set_context(context)
        return
    if duel.music_cut:
        mgr.cut_music()
        return
    mgr.set_duck(stage.duck() if duel.balloon is not None else 1.0)
    own = stage.rival_layers(duel.enemy_id) is not None
    if context == "duelo" or own or duel.night:
        sh = duel.shown
        layers = stage.music_layers(max(sh.me.turns_taken, sh.opponent.turns_taken),
                                    [(sh.me.leader_hp, sh.me.leader_hp_max),
                                     (sh.opponent.leader_hp, sh.opponent.leader_hp_max)],
                                    duel.enemy_id)
        if mgr.play_layers(context, layers, stage.rival_intro(duel.enemy_id), duel):
            return
    mgr.set_context(context)


# ------------------------------------------------------------------ hover
NO_HOVER = {"pen_floor", "pen_obj", "pen_cat", "row", "slot", "hand", "leader", "none", "scroll", "night_lawn"}


class HoverSound:
    """Toca ui_hover quando o mouse passa a apontar para outro botao."""

    def __init__(self) -> None:
        self.last: tuple | None = None

    def update(self, elem: tuple | None) -> None:
        if elem == self.last:
            return
        self.last = elem
        if elem is not None and elem[0] not in NO_HOVER:
            sfx("ui_hover")


def handle_key(key: int, typing: bool = False) -> bool:
    """Tecla M alterna o mudo (exceto digitando texto). Recebe o codigo da tecla (pygame.K_m = 109)."""
    if key == 109 and not typing:
        _current.toggle_mute()
        return True
    return False
