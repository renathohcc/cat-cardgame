"""Leva ao jogo as falas geradas fora (ElevenLabs): MP3 -> OGG mono aparado e normalizado.

Ferramenta de desenvolvimento, no mesmo venv do gerar_voz.py:

    G:\\Gamedev\\_ferramentas\\piper-venv\\Scripts\\python.exe assets\\tools\\importar_voz.py

Le de assets/audio/_candidatos/voz-eleven/ (fora do git):
    <momento>_<n>.mp3           -> assets/audio/voz/tonho/<momento>_<n>.ogg
    pimenta/<momento>_<n>.mp3   -> assets/audio/voz/irmaos-pimenta/<momento>_<n>.ogg
    pimenta/..._a.mp3 e _b.mp3  -> um OGG so: a, pausa curta, b (os de JUNTOS tocam ao mesmo tempo)
Falas que ja estao no jogo NAO sao regravadas (as aprovadas ficam iguais); para refazer
alguma, use --forcar <nome> [...]. So corta as pontas; pausas, risos e suspiros ficam.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf

from gerar_voz import ASSETS, gravar, normalizar

ORIGEM = ASSETS / "audio" / "_candidatos" / "voz-eleven"
VOZ = ASSETS / "audio" / "voz"
SILENCIO_DB = -55.0  # relativo ao pico: baixo para nao comer respiracao
INICIO_FALA_DB = -30.0  # onde a fala comeca de fato, para alinhar as duas vozes de JUNTOS
MARGEM_S = 0.04
PAUSA_S = 0.14  # entre os dois irmaos; com as margens das pontas da ~0,22 s
JUNTOS = {"golpe_final_1"}


def aparar(x: np.ndarray, sr: int) -> np.ndarray:
    """Corta o silencio das pontas; o fade final tambem disfarca arquivo que acaba com som."""
    fortes = np.flatnonzero(np.abs(x) > np.max(np.abs(x)) * 10 ** (SILENCIO_DB / 20))
    margem = int(sr * MARGEM_S)
    y = x[max(fortes[0] - margem, 0) : fortes[-1] + margem].copy()
    entra, sai = int(sr * 0.005), int(sr * 0.03)
    y[:entra] *= np.linspace(0.0, 1.0, entra)
    y[-sai:] *= np.linspace(1.0, 0.0, sai)
    return y


def ler(origem: Path) -> tuple[np.ndarray, int]:
    """Uma gravacao mono, aparada e no volume alvo (o mesmo para as duas vozes)."""
    audio, sr = sf.read(origem, always_2d=True)
    return normalizar(aparar(audio.mean(axis=1), sr), sr), sr


def alinhar(partes: list[np.ndarray], sr: int) -> np.ndarray:
    """Mistura as vozes com o inicio da fala no mesmo instante."""
    inicios = [int(np.argmax(np.abs(p) > np.max(np.abs(p)) * 10 ** (INICIO_FALA_DB / 20))) for p in partes]
    ate = max(inicios)
    atrasadas = [np.pad(p, (ate - i, 0)) for p, i in zip(partes, inicios)]
    total = max(p.size for p in atrasadas)
    return sum(np.pad(p, (0, total - p.size)) for p in atrasadas)


def montar(nome: str, origens: list[Path]) -> tuple[np.ndarray, int]:
    lidas = [ler(o) for o in origens]
    sr = lidas[0][1]
    assert all(s == sr for _, s in lidas), f"{nome}: taxas diferentes"
    partes = [a for a, _ in lidas]
    if len(partes) == 1:
        return partes[0], sr
    if nome in JUNTOS:
        return normalizar(alinhar(partes, sr), sr), sr
    pausa = np.zeros(int(sr * PAUSA_S))
    return normalizar(np.concatenate([partes[0], pausa, partes[1]]), sr), sr


def falas(pasta: Path) -> dict[str, list[Path]]:
    """{nome do OGG: [MP3, ...]} de uma pasta, juntando os pares _a/_b."""
    grupos: dict[str, list[Path]] = {}
    for origem in sorted(pasta.glob("*.mp3")):
        nome = origem.stem[:-2] if origem.stem.endswith(("_a", "_b")) else origem.stem
        grupos.setdefault(nome, []).append(origem)
    return grupos


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--forcar", nargs="*", default=[], help="nomes a regravar, ex.: irmaos-pimenta/entrada_1")
    op = args.parse_args()
    for personagem, origem in (("tonho", ORIGEM), ("irmaos-pimenta", ORIGEM / "pimenta")):
        destino_dir = VOZ / personagem
        destino_dir.mkdir(parents=True, exist_ok=True)
        for nome, origens in falas(origem).items():
            destino = destino_dir / f"{nome}.ogg"
            if destino.exists() and f"{personagem}/{nome}" not in op.forcar:
                continue
            audio, sr = montar(nome, origens)
            gravar(destino, audio, sr)
            print(f"{personagem}/{destino.name}: {audio.size / sr:.2f}s ({len(origens)} parte(s))")


if __name__ == "__main__":
    main()
