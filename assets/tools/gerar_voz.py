"""Gera as falas dos rivais com o Piper (TTS local) a partir de um arquivo JSON.

Ferramenta de desenvolvimento: roda no venv proprio do Piper, fora do repositorio
(piper-tts, numpy, scipy, soundfile, pyloudnorm). O jogo so usa os OGG gerados.

    G:\\Gamedev\\_ferramentas\\piper-venv\\Scripts\\python.exe assets\\tools\\gerar_voz.py
    ... gerar_voz.py --jogo    # 14 falas (textos antigos) em _candidatos/; o jogo usa importar_voz.py

As vozes ficam em <pasta>/<voz>/pt_BR-<voz>-medium.onnx (ver --vozes).
"""

from __future__ import annotations

import argparse
import json
from fractions import Fraction
from pathlib import Path

import numpy as np
import onnxruntime
import pyloudnorm as pyln
import soundfile as sf
from piper import PiperVoice, SynthesisConfig
from scipy.signal import resample_poly

ASSETS = Path(__file__).resolve().parents[1]
FALAS = ASSETS / "tools" / "voz_tonho.json"
SAIDA = ASSETS / "audio" / "_candidatos" / "voz-tonho"
VOZES = ASSETS.parents[1] / "_ferramentas" / "piper-voices"

LUFS = -16.0  # mesmo alvo dos efeitos (build_audio.py)
PEAK = 0.84  # ~ -1.5 dB, margem para o overshoot do Vorbis
SILENCIO_DB = -42.0  # relativo ao pico
MARGEM_S = 0.015
SEED = 7


def sintetizar(voz_dir: Path, voz: str, texto: str, ajuste: dict) -> tuple[np.ndarray, int]:
    """Sintetiza uma fala e aplica o tom (reamostragem, desloca tambem os formantes)."""
    onnxruntime.set_seed(SEED)  # vale para a sessao criada a seguir
    modelo = PiperVoice.load(voz_dir / voz / f"pt_BR-{voz}-medium.onnx")
    fator = 2 ** (ajuste["semitons"] / 12)
    config = SynthesisConfig(
        length_scale=ajuste["duracao"] * fator,  # compensa o encurtamento do tom
        noise_scale=ajuste["noise_scale"],
        noise_w_scale=ajuste["noise_w"],
    )
    blocos = list(modelo.synthesize(texto, config))
    audio = np.concatenate([b.audio_float_array for b in blocos]).astype(np.float64)
    razao = Fraction(1 / fator).limit_denominator(1000)
    return resample_poly(audio, razao.numerator, razao.denominator), blocos[0].sample_rate


def aparar(x: np.ndarray, sr: int) -> np.ndarray:
    """Corta o silencio das pontas e aplica fades curtos."""
    fortes = np.flatnonzero(np.abs(x) > np.max(np.abs(x)) * 10 ** (SILENCIO_DB / 20))
    margem = int(sr * MARGEM_S)
    y = x[max(fortes[0] - margem, 0) : fortes[-1] + margem].copy()
    rampa = np.linspace(0.0, 1.0, int(sr * 0.008))
    y[: rampa.size] *= rampa
    y[-rampa.size :] *= rampa[::-1]
    return y


def limitar(x: np.ndarray) -> np.ndarray:
    """Limitador suave: so age acima de 70% do pico permitido."""
    if np.max(np.abs(x)) <= PEAK:
        return x
    joelho = PEAK * 0.7
    a = np.abs(x)
    comprimido = joelho + (PEAK - joelho) * np.tanh((a - joelho) / (PEAK - joelho))
    return np.where(a > joelho, np.sign(x) * comprimido, x)


def normalizar(x: np.ndarray, sr: int) -> np.ndarray:
    """Leva a fala ao LUFS alvo; repete porque o limitador tira um pouco do volume."""
    medidor = pyln.Meter(sr)
    ganho = 1.0
    for _ in range(3):
        y = limitar(x * ganho)
        pad = np.pad(y, (0, max(int(sr * 0.5) - y.size, 0)))
        ganho *= 10 ** ((LUFS - medidor.integrated_loudness(pad)) / 20)
    return limitar(x * ganho)


def gravar(destino: Path, x: np.ndarray, sr: int) -> None:
    """Grava OGG; se o pico decodificado passar de 0,95 (overshoot do Vorbis), reduz e regrava."""
    for _ in range(4):
        sf.write(destino, x, sr, format="OGG", subtype="VORBIS")
        pico = np.max(np.abs(sf.read(destino)[0]))
        if pico < 0.95:
            return
        x = x * (0.9 / pico)


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--falas", type=Path, default=FALAS)
    args.add_argument("--saida", type=Path, default=SAIDA)
    args.add_argument("--vozes", type=Path, default=VOZES)
    args.add_argument("--variacoes", nargs="*", help="ex.: A C (padrao: todas)")
    args.add_argument("--todas", action="store_true", help="todas as falas, nao so a amostra")
    args.add_argument("--jogo", action="store_true", help="as falas do jogo, na variacao escolhida")
    op = args.parse_args()

    dados = json.loads(op.falas.read_text(encoding="utf-8"))
    if op.jogo:
        op.todas, op.variacoes = True, [dados["variacao_do_jogo"]]
        op.saida = SAIDA.parent / f"voz-piper-{dados['personagem']}"  # o jogo usa o ElevenLabs
    nomes = {k: k for k in dados["falas"]} if op.todas else dados["amostra"]
    op.saida.mkdir(parents=True, exist_ok=True)
    for letra in op.variacoes or dados["variacoes"]:
        var = dados["variacoes"][letra]
        for chave, nome in nomes.items():
            momento = chave.rsplit("_", 1)[0]
            ajuste = var["base"] | var["momentos"].get(momento, {})
            audio, sr = sintetizar(op.vozes, var["voz"], dados["falas"][chave], ajuste)
            audio = normalizar(aparar(audio, sr), sr)
            destino = op.saida / (f"{nome}.ogg" if op.jogo else f"{letra}-{nome}.ogg")
            gravar(destino, audio, sr)
            print(f"{destino.name}: {audio.size / sr:.2f}s {destino.stat().st_size} bytes")


if __name__ == "__main__":
    main()
