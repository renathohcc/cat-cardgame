"""Leva ao jogo as falas geradas fora (ElevenLabs): MP3 -> OGG mono aparado e normalizado.

Ferramenta de desenvolvimento, no mesmo venv do gerar_voz.py:

    G:\\Gamedev\\_ferramentas\\piper-venv\\Scripts\\python.exe assets\\tools\\importar_voz.py

Le assets/audio/_candidatos/voz-eleven/<momento>_<n>.mp3 (fora do git) e grava
assets/audio/voz/tonho/<momento>_<n>.ogg. So corta as pontas; pausas, risos e suspiros ficam.
"""

from __future__ import annotations

import numpy as np
import soundfile as sf

from gerar_voz import ASSETS, gravar, normalizar

ORIGEM = ASSETS / "audio" / "_candidatos" / "voz-eleven"
DESTINO = ASSETS / "audio" / "voz" / "tonho"
SILENCIO_DB = -55.0  # relativo ao pico: baixo para nao comer respiracao
MARGEM_S = 0.04


def aparar(x: np.ndarray, sr: int) -> np.ndarray:
    """Corta o silencio das pontas; o fade final tambem disfarca arquivo que acaba com som."""
    fortes = np.flatnonzero(np.abs(x) > np.max(np.abs(x)) * 10 ** (SILENCIO_DB / 20))
    margem = int(sr * MARGEM_S)
    y = x[max(fortes[0] - margem, 0) : fortes[-1] + margem].copy()
    entra, sai = int(sr * 0.005), int(sr * 0.03)
    y[:entra] *= np.linspace(0.0, 1.0, entra)
    y[-sai:] *= np.linspace(1.0, 0.0, sai)
    return y


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    for origem in sorted(ORIGEM.glob("*.mp3")):
        audio, sr = sf.read(origem, always_2d=True)
        audio = normalizar(aparar(audio.mean(axis=1), sr), sr)
        destino = DESTINO / f"{origem.stem}.ogg"
        gravar(destino, audio, sr)
        print(f"{destino.name}: {audio.size / sr:.2f}s")


if __name__ == "__main__":
    main()
