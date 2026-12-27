"""Compoe e sintetiza a musica do duelo em 3 camadas (base, percussao, tensao).

Composicao e sintese proprias, sem amostras de terceiros. Ferramenta de desenvolvimento
(numpy, soundfile, pyloudnorm; o venv de ferramentas do Piper ja tem os tres):

    G:\\Gamedev\\_ferramentas\\piper-venv\\Scripts\\python.exe assets\\tools\\gerar_musica.py   # a do jogo (v2 A)
    ... gerar_musica.py --versao v1    # a calma anterior, em _candidatos/musica-v1/
    ... gerar_musica.py --versao v2    # as duas propostas (A e B), em _candidatos/musica-v2/

As tres camadas tem exatamente o mesmo numero de amostras e sao ciclicas: notas, filtros
e reverberacao "dao a volta" do fim para o comeco, entao o laco nao tem emenda.
Do jogo (v2 A, escolhida pelo Renatho): re menor, 135 BPM com swing, 40 compassos (A A B A B),
perseguicao no beco. v1: 105 BPM, gato na ponta dos pes. v2 B: 140 BPM reto, ska de beco.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

AUDIO = Path(__file__).resolve().parents[1] / "audio"
MUSICA = AUDIO / "music"
PREVIA = AUDIO / "_candidatos" / "musica" / "previa_camadas.ogg"

SR = 44100
BPM = 105
TEMPO = SR * 60 // BPM  # 25200 amostras por tempo, inteiro
COMPASSO = 4 * TEMPO
COMPASSOS = 32
N = COMPASSOS * COMPASSO  # ~73,1 s
SWING = 2 / 3  # posicao do contratempo dentro do tempo
ALVOS = {"base": -22.0, "percussao": -26.0, "tensao": -25.5}  # LUFS; as 3 juntas ~ -19,5
PICO = 0.85

rng = np.random.default_rng(1)


def andamento(bpm: int, compassos: int) -> None:
    """Troca o andamento e o tamanho do laco usados por todas as funcoes."""
    global TEMPO, COMPASSO, N
    assert SR * 60 % bpm == 0, "o tempo precisa ter um numero inteiro de amostras"
    TEMPO = SR * 60 // bpm
    COMPASSO = 4 * TEMPO
    N = compassos * COMPASSO


def hz(nota: int) -> float:
    return 440.0 * 2 ** ((nota - 69) / 12)


def somar(buf: np.ndarray, som: np.ndarray, tempo: float, pan: float = 0.0, ganho: float = 1.0) -> None:
    """Soma um som mono no buffer estereo circular, no tempo dado (em tempos)."""
    idx = (int(round(tempo * TEMPO)) + np.arange(som.size)) % N
    ang = (pan + 1) * np.pi / 4
    buf[idx, 0] += som * np.cos(ang) * ganho
    buf[idx, 1] += som * np.sin(ang) * ganho


def envelope(n: int, ataque: float, soltura: float) -> np.ndarray:
    e = np.ones(n)
    a, r = min(int(ataque * SR), n), min(int(soltura * SR), n)
    e[:a] *= np.linspace(0, 1, a)
    e[n - r :] *= np.linspace(1, 0, r)
    return e


def parciais(nota: int, dur: float, lista: list[tuple[float, float, float]],
             ataque: float = 0.005, soltura: float = 0.04, vibrato: float = 0.0) -> np.ndarray:
    """Sintese aditiva: lista de (multiplo, amplitude, decaimento por segundo)."""
    t = np.arange(int(dur * SR)) / SR
    fase = 2 * np.pi * hz(nota) * t
    if vibrato:
        fase = fase + vibrato * np.clip(t / 0.3, 0, 1) * np.sin(2 * np.pi * 5.2 * t)
    y = sum(a * np.exp(-d * t) * np.sin(m * fase) for m, a, d in lista if m * hz(nota) < SR / 2.2)
    return y * envelope(t.size, ataque, soltura)


def baixo(nota: int) -> np.ndarray:
    return parciais(nota, 0.55, [(1, 1.0, 4), (2, 0.5, 7), (3, 0.25, 11), (4, 0.1, 16)], 0.008, 0.08)


def pizz(nota: int) -> np.ndarray:
    return parciais(nota, 0.35, [(1, 1.0, 11), (2, 0.4, 16), (3, 0.3, 22), (5, 0.1, 30)], 0.003)


def clarinete(nota: int, dur: float) -> np.ndarray:
    return parciais(nota, dur, [(1, 1.0, 0.6), (3, 0.35, 0.9), (5, 0.14, 1.5), (7, 0.05, 2)], 0.025, 0.07, 0.25)


def vibrafone(nota: int, dur: float) -> np.ndarray:
    return parciais(nota, dur, [(1, 1.0, 2.2), (4, 0.22, 6), (10, 0.04, 14)], 0.004, 0.15)


def cordas(nota: int, dur: float, tremolo: float) -> np.ndarray:
    lista = [(k, 1 / k**1.3, 0.0) for k in range(1, 9)]
    y = parciais(nota, dur, lista, 0.18, 0.25, 0.3) + parciais(nota + 0.08, dur, lista, 0.18, 0.25)
    t = np.arange(y.size) / SR
    return y * (1 - 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * tremolo * t)))


def ruido(dur: float, grave: float, agudo: float, decai: float) -> np.ndarray:
    n = int(dur * SR)
    espec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    espec[(f < grave) | (f > agudo)] = 0
    y = np.fft.irfft(espec, n)
    y /= np.max(np.abs(y))
    return y * np.exp(-decai * np.arange(n) / SR) * envelope(n, 0.001, 0.01)


def bumbo(f0: float = 100.0, f1: float = 46.0, dur: float = 0.3) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    fase = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-30 * t)) / SR
    return np.sin(fase) * np.exp(-11 * t) * envelope(t.size, 0.002, 0.03)


def bloco(f: float) -> np.ndarray:
    t = np.arange(int(0.09 * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.4 * t)) * np.exp(-55 * t) * envelope(t.size, 0.001, 0.01)


def tampa_de_lixo() -> np.ndarray:
    t = np.arange(int(0.9 * SR)) / SR
    y = sum(np.sin(2 * np.pi * f * t + i) * np.exp(-(5 + i) * t) for i, f in enumerate([317, 523, 811, 1187, 1741, 2633]))
    return (y / 4 + 0.5 * ruido(0.9, 2000, 7000, 14)) * envelope(t.size, 0.001, 0.05)


# acordes: (fundamental do baixo, notas do acorde)
Dm = (38, [62, 65, 69])
Gm = (43, [62, 67, 70])
A7 = (45, [61, 64, 67])
Bb = (46, [62, 65, 70])
Em = (40, [62, 67, 70])  # Em7(b5)
PARTE_A = [Dm, Dm, Gm, A7, Dm, Bb, Em, A7]
PARTE_B = [Gm, Gm, Dm, Dm, Bb, Bb, Em, A7]
HARMONIA = PARTE_A + PARTE_A + PARTE_B + PARTE_A

# melodia por compasso: (tempo, nota, duracao em tempos)
S = SWING
TEMA = [
    [(0, 69, .3), (S, 70, .3), (1, 69, .4), (2, 65, .4), (3, 62, .7)],
    [(1 + S, 61, .25), (2, 62, .3), (2 + S, 65, .3), (3, 69, .7)],
    [(0, 70, .3), (S, 69, .3), (1, 67, .4), (2, 70, .4), (3, 74, .7)],
    [(0, 73, 1.4), (2, 69, .4), (3, 64, .4)],
    [(0, 69, .3), (S, 70, .3), (1, 69, .4), (2, 74, .4), (3, 69, .7)],
    [(0, 65, .3), (S, 70, .3), (1, 74, .9), (3, 72, .3), (3 + S, 70, .3)],
    [(0, 70, .4), (1, 67, .4), (2, 64, .4), (3, 61, .7)],
    [(0, 64, .3), (S, 65, .3), (1, 64, .3), (1 + S, 61, .3), (2, 57, .9)],
]
PONTE = [
    [(0, 74, 2.5), (3, 70, .8)], [(0, 67, 2.0), (2 + S, 69, .3), (3, 70, .8)],
    [(0, 69, 2.5), (3, 65, .8)], [(0, 62, 3.0)],
    [(0, 74, 1.5), (2, 77, 1.5)], [(0, 74, 1.5), (2, 70, 1.5)],
    [(0, 70, 1.5), (2, 67, 1.5)], [(0, 69, 1.0), (1, 68, 1.0), (2, 69, .4), (3, 73, .4)],
]
FRASES = [TEMA, TEMA, PONTE, TEMA]


def camada_base() -> np.ndarray:
    buf = np.zeros((N, 2))
    for c, (raiz, notas) in enumerate(HARMONIA):
        t0 = 4 * c
        prox = HARMONIA[(c + 1) % COMPASSOS][0]
        terca = raiz + (notas[0] - raiz + 24) % 12
        quinta = raiz + 7 if raiz != 40 else raiz + 6
        for i, n in enumerate([raiz, terca, quinta, prox + 1]):  # baixo andando, aproximacao cromatica
            somar(buf, baixo(n), t0 + i, ganho=0.55 if i in (0, 2) else 0.45)
        for tempo in (1, 3):  # acordes curtos no contratempo
            for i, n in enumerate(notas):
                somar(buf, pizz(n), t0 + tempo, pan=-0.45 + 0.1 * i, ganho=0.13)
        secao, i = divmod(c, 8)
        if secao == 0 and i % 2:  # primeira volta mais vazia: so respostas
            continue
        for tempo, nota, dur in FRASES[secao][i]:
            voz = vibrafone(nota, dur * 0.57 + 0.4) if FRASES[secao] is PONTE else clarinete(nota, dur * 0.57)
            somar(buf, voz, t0 + tempo, pan=0.25, ganho=0.22)
    return buf


def camada_percussao() -> np.ndarray:
    buf = np.zeros((N, 2))
    for c in range(COMPASSOS):
        t0 = 4 * c
        for tempo in range(4):
            somar(buf, ruido(0.05, 6000, 12000, 80), t0 + tempo, pan=0.35, ganho=0.16)
            somar(buf, ruido(0.04, 6000, 12000, 110), t0 + tempo + S, pan=0.35, ganho=0.08)
        for tempo in (0, 2):
            somar(buf, bumbo(), t0 + tempo, ganho=0.8)
        for tempo in (1, 3):  # vassourinha
            somar(buf, ruido(0.22, 900, 6500, 16), t0 + tempo, pan=-0.15, ganho=0.3)
        if c % 2:
            somar(buf, bloco(930), t0 + 2 + S, pan=-0.6, ganho=0.3)
            somar(buf, bloco(700), t0 + 3 + S, pan=-0.6, ganho=0.25)
        if c % 8 == 7:  # virada com tampa de lixeira
            for k, f in enumerate([620, 740, 880]):
                somar(buf, bloco(f), t0 + 2 + k * (1 / 3), pan=0.5, ganho=0.3)
            somar(buf, tampa_de_lixo(), t0 + 3, pan=0.55, ganho=0.22)
    return buf


def camada_tensao() -> np.ndarray:
    buf = np.zeros((N, 2))
    seg = TEMPO / SR
    for c, (raiz, notas) in enumerate(HARMONIA):
        t0 = 4 * c
        degrau = c % 8  # sobe a cada 8 compassos
        forca = 0.55 + 0.45 * degrau / 7
        oitava = 12 if degrau >= 4 else 0
        for i, n in enumerate((notas[0], notas[2])):
            somar(buf, cordas(n + oitava, 4 * seg + 0.2, 7 + degrau * 0.6), t0, pan=(-0.5, 0.5)[i], ganho=0.07 * forca)
        base = raiz + 24
        for k in range(8):  # ostinato nervoso em colcheias retas
            somar(buf, pizz(base + (0, 1, 0, 1, 0, 1, 3, 1)[k]), t0 + k * 0.5, pan=0.15, ganho=0.16 * forca)
        somar(buf, bumbo(95, hz(raiz), 0.45), t0, ganho=0.55 * forca)
        somar(buf, bumbo(95, hz(raiz), 0.45), t0 + 0.5, ganho=0.35 * forca)  # coracao
        if degrau == 7:
            for k in range(12):  # rufo crescente antes da proxima frase
                somar(buf, bumbo(110, 73, 0.2), t0 + 2 + k / 6, ganho=0.12 + 0.03 * k)
    return buf


def reverberar(buf: np.ndarray, ganho: float) -> np.ndarray:
    """Beco: cauda curta por convolucao circular (mantem o laco sem emenda) e passa-altas."""
    n = int(1.1 * SR)
    r = np.random.default_rng(2)
    f = np.fft.rfftfreq(N, 1 / SR)
    saida = np.empty_like(buf)
    for canal in range(2):
        ir = r.standard_normal(n) * np.exp(-5.5 * np.arange(n) / SR)
        ir[: int(0.012 * SR)] = 0
        ir /= np.sqrt(np.sum(ir**2))
        resposta = ganho * np.fft.rfft(ir, N)
        resposta[(f < 150) | (f > 4500)] = 0
        espec = np.fft.rfft(buf[:, canal]) * (1 + resposta)
        espec[f < 30] = 0
        saida[:, canal] = np.fft.irfft(espec, N)
    return saida


def limitar(x: np.ndarray, pico: float) -> np.ndarray:
    joelho = pico * 0.7
    a = np.abs(x)
    return np.where(a > joelho, np.sign(x) * (joelho + (pico - joelho) * np.tanh((a - joelho) / (pico - joelho))), x)


def normalizar(x: np.ndarray, alvo: float, pico: float = PICO) -> np.ndarray:
    medidor = pyln.Meter(SR)
    ganho = 1.0
    for _ in range(3):
        ganho *= 10 ** ((alvo - medidor.integrated_loudness(limitar(x * ganho, pico))) / 20)
    return limitar(x * ganho, pico)


def gravar(destino: Path, x: np.ndarray) -> None:
    """Escreve OGG em blocos (o libsndfile pode cair com um bloco Vorbis muito grande)."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    with sf.SoundFile(destino, "w", SR, 2, format="OGG", subtype="VORBIS") as f:
        for i in range(0, len(x), SR):
            f.write(x[i : i + SR])


def previa(camadas: dict[str, np.ndarray]) -> np.ndarray:
    """Base (8 compassos), +percussao (8), +tensao (16) e 4 compassos apos a volta do laco."""
    total = N + 4 * COMPASSO
    mix = np.zeros((total, 2))
    for nome, inicio in (("base", 0), ("percussao", 8), ("tensao", 16)):  # compassos
        x = np.resize(camadas[nome], (total, 2)).copy()
        ini = inicio * COMPASSO
        x[:ini] = 0
        if ini:
            x[ini : ini + TEMPO] *= np.linspace(0, 1, TEMPO)[:, None]
        mix += x
    mix[-COMPASSO:] *= np.linspace(1, 0, COMPASSO)[:, None]
    return mix


# ---------------------------------------------------------------- v2: propostas energicas

# (fundamental do baixo, notas do acorde, terca do baixo)
def acorde(raiz: int, notas: list[int], menor: bool) -> tuple[int, list[int], int]:
    return raiz, notas, raiz + (3 if menor else 4)


def serra(nota: int, dur: float, decai: float = 1.2, vibrato: float = 0.2) -> np.ndarray:
    """Metal/sax: muitos harmonicos."""
    lista = [(k, 1 / k, decai + 0.25 * k) for k in range(1, 13)]
    return parciais(nota, dur, lista, 0.012, 0.04, vibrato) + 0.6 * parciais(nota + 0.1, dur, lista, 0.012, 0.04)


def quadrada(nota: int, dur: float, decai: float = 1.0) -> np.ndarray:
    lista = [(k, 1 / k, decai) for k in (1, 3, 5, 7, 9, 11)]
    return parciais(nota, dur, lista, 0.004, 0.03, 0.15)


def baixo_forte(nota: int, dur: float) -> np.ndarray:
    lista = [(1, 1.0, 2), (2, 0.8, 4), (3, 0.5, 6), (4, 0.35, 9), (5, 0.2, 12), (6, 0.12, 16)]
    return np.tanh(1.3 * parciais(nota, dur, lista, 0.004, 0.03))


def chute() -> np.ndarray:
    return np.tanh(2.2 * bumbo(160, 52, 0.28)) + 0.25 * np.pad(ruido(0.012, 1500, 6000, 200), (0, int(0.28 * SR) - int(0.012 * SR)))


def caixa() -> np.ndarray:
    corpo = parciais(55, 0.18, [(1, 1.0, 22), (1.6, 0.6, 28)], 0.001, 0.02)
    chiado = ruido(0.18, 1500, 9000, 24)
    return 0.6 * corpo + chiado[: corpo.size]


def palma() -> np.ndarray:
    y = ruido(0.16, 900, 5000, 30)
    for atraso in (0.009, 0.019):
        a = int(atraso * SR)
        y[a:] += 0.7 * y[:-a]
    return y / 2


def prato(dur: float = 1.4) -> np.ndarray:
    return ruido(dur, 3500, 14000, 3.2)


A = {
    "bpm": 135, "swing": 0.63,
    "a": [acorde(38, [62, 65, 69], True), acorde(38, [62, 65, 69], True), acorde(43, [62, 67, 70], True),
          acorde(38, [62, 65, 69], True), acorde(45, [61, 64, 67], False), acorde(45, [61, 64, 67], False),
          acorde(38, [62, 65, 69], True), acorde(45, [61, 64, 67], False)],
    "b": [acorde(43, [62, 67, 70], True), acorde(43, [62, 67, 70], True), acorde(38, [62, 65, 69], True),
          acorde(38, [62, 65, 69], True), acorde(46, [62, 65, 70], False), acorde(45, [61, 64, 67], False),
          acorde(38, [62, 65, 69], True), acorde(45, [61, 64, 67], False)],
    "voz": serra, "ganho_voz": 0.31,
}
B = {
    "bpm": 140, "swing": 0.5,
    "a": [acorde(40, [64, 67, 71], True), acorde(40, [64, 67, 71], True), acorde(36, [64, 67, 72], False),
          acorde(35, [63, 66, 69], False), acorde(40, [64, 67, 71], True), acorde(45, [64, 69, 72], True),
          acorde(35, [63, 66, 69], False), acorde(40, [64, 67, 71], True)],
    "b": [acorde(45, [64, 69, 72], True), acorde(45, [64, 69, 72], True), acorde(40, [64, 67, 71], True),
          acorde(40, [64, 67, 71], True), acorde(36, [64, 67, 72], False), acorde(35, [63, 66, 69], False),
          acorde(40, [64, 67, 71], True), acorde(35, [63, 66, 69], False)],
    "voz": quadrada, "ganho_voz": 0.33,
}

# melodias: por compasso, (tempo, nota, duracao em tempos); "c" = contratempo (vira o swing)
c_ = 0.5
# A: pergunta curta e saltitante, resposta com escorregao cromatico
A["tema"] = [
    [(0, 74, .4), (c_, 74, .3), (1, 77, .4), (2, 81, .5), (2 + c_, 80, .3), (3, 81, .7)],
    [(0 + c_, 77, .4), (1, 74, .4), (2, 69, .5), (3, 73, .3), (3 + c_, 74, .3)],
    [(0, 79, .4), (c_, 79, .3), (1, 82, .4), (2, 86, .5), (2 + c_, 85, .3), (3, 86, .7)],
    [(0 + c_, 81, .4), (1, 77, .4), (2, 74, 1.2)],
    [(0, 81, .4), (c_, 80, .3), (1, 79, .4), (1 + c_, 78, .3), (2, 79, .5), (3, 76, .7)],
    [(0, 73, .4), (c_, 76, .3), (1, 79, .4), (2, 82, .9), (3 + c_, 81, .3)],
    [(0, 77, .4), (c_, 76, .3), (1, 74, .4), (1 + c_, 77, .3), (2, 81, .5), (3, 74, .5)],
    [(0, 73, .5), (1, 76, .5), (2, 81, .4), (3, 69, .4)],
]
A["ponte"] = [
    [(0, 82, .9), (1 + c_, 79, .4), (2, 82, .4), (3, 86, .8)], [(0 + c_, 85, .3), (1, 86, .4), (2, 82, .5), (3, 79, .8)],
    [(0, 81, .9), (1 + c_, 77, .4), (2, 81, .4), (3, 86, .8)], [(0 + c_, 85, .3), (1, 86, .4), (2, 81, 1.4)],
    [(0, 82, .4), (c_, 82, .3), (1, 82, .4), (2, 86, .9), (3, 82, .5)], [(0, 81, .4), (c_, 81, .3), (1, 81, .4), (2, 85, .9), (3, 81, .5)],
    [(0, 86, .4), (c_, 84, .3), (1, 82, .4), (1 + c_, 81, .3), (2, 79, .4), (2 + c_, 77, .3), (3, 76, .4), (3 + c_, 74, .3)],
    [(0, 73, .9), (2, 69, .3), (2 + c_, 71, .3), (3, 72, .3), (3 + c_, 73, .3)],
]
# B: riff de colcheias insistentes, de desenho animado
B["tema"] = [
    [(0, 76, .35), (c_, 76, .35), (1 + c_, 79, .35), (2, 76, .35), (3, 83, .4), (3 + c_, 82, .35)],
    [(0, 83, .8), (1 + c_, 79, .35), (2, 76, .8)],
    [(0, 76, .35), (c_, 76, .35), (1 + c_, 79, .35), (2, 84, .5), (3, 79, .5)],
    [(0, 78, .35), (c_, 81, .35), (1, 87, .8), (2 + c_, 83, .35), (3, 81, .35), (3 + c_, 78, .35)],
    [(0, 76, .35), (c_, 76, .35), (1 + c_, 79, .35), (2, 76, .35), (3, 83, .4), (3 + c_, 88, .35)],
    [(0, 88, .5), (1, 84, .35), (1 + c_, 81, .35), (2, 84, .8)],
    [(0, 83, .35), (c_, 82, .35), (1, 81, .35), (1 + c_, 80, .35), (2, 81, .35), (2 + c_, 78, .35), (3, 75, .6)],
    [(0, 76, .8), (2, 71, .3), (3, 76, .3)],
]
B["ponte"] = [
    [(0, 81, .8), (1, 84, .8), (2, 88, 1.6)], [(c_, 86, .35), (1, 84, .8), (2 + c_, 83, .35), (3, 81, .8)],
    [(0, 79, .8), (1, 83, .8), (2, 88, 1.6)], [(c_, 86, .35), (1, 83, .8), (2 + c_, 81, .35), (3, 79, .8)],
    [(0, 76, .35), (c_, 79, .35), (1, 84, .35), (1 + c_, 88, .35), (2, 84, .35), (3, 79, .35)],
    [(0, 75, .35), (c_, 78, .35), (1, 83, .35), (1 + c_, 87, .35), (2, 83, .35), (3, 78, .35)],
    [(0, 88, .35), (c_, 86, .35), (1, 84, .35), (1 + c_, 83, .35), (2, 81, .35), (2 + c_, 79, .35), (3, 78, .35), (3 + c_, 76, .35)],
    [(0, 75, .8), (2, 83, .3), (2 + c_, 83, .3), (3, 83, .3)],
]
FORMA_V2 = ["a", "a", "b", "a", "b"]  # 40 compassos


def compor_v2(estilo: dict) -> dict[str, np.ndarray]:
    sw, voz = estilo["swing"], estilo["voz"]
    seg = TEMPO / SR
    harmonia = [(parte, i, ac) for parte in FORMA_V2 for i, ac in enumerate(estilo[parte])]
    base, perc, tens = (np.zeros((N, 2)) for _ in range(3))
    reto = sw == 0.5

    for c, (parte, i, (raiz, notas, terca)) in enumerate(harmonia):
        t0 = 4 * c
        prox = harmonia[(c + 1) % len(harmonia)][2][0]
        # --- base: bateria, baixo andando, acordes no contratempo e melodia
        for tempo in (0, 2):
            somar(base, chute(), t0 + tempo, ganho=0.8)
        for tempo in (1, 3):
            somar(base, caixa(), t0 + tempo, pan=-0.1, ganho=0.42)
        for tempo in range(4):
            somar(base, ruido(0.05, 6000, 13000, 85), t0 + tempo, pan=0.35, ganho=0.16)
            somar(base, ruido(0.05, 6000, 13000, 95), t0 + tempo + sw, pan=0.35, ganho=0.12)
            for n in notas:
                somar(base, serra(n, 0.45 * seg, 7, 0.0), t0 + tempo + sw, pan=-0.45, ganho=0.05)
        if reto:  # ska: oitavas saltando
            linha = [raiz, raiz + 12, raiz + 7, raiz + 12, terca, raiz + 12, raiz + 7, prox + 1]
            for k, n in enumerate(linha):
                somar(base, baixo_forte(n, 0.46 * seg), t0 + k * 0.5, ganho=0.34 if k % 2 == 0 else 0.26)
        else:  # baixo andando
            for k, n in enumerate([raiz, terca, raiz + 7, prox + 1]):
                somar(base, baixo_forte(n, 0.85 * seg), t0 + k, ganho=0.4)
        frase = estilo["ponte" if parte == "b" else "tema"][i]
        for tempo, nota, dur in frase:
            pos = int(tempo) + (sw if tempo % 1 else 0)
            somar(base, voz(nota - 12, dur * seg), t0 + pos, pan=0.2, ganho=estilo["ganho_voz"])

        # --- percussao (turno 3): bumbo em todos os tempos, palmas, semicolcheias, pratos, lixeira
        for tempo in range(4):
            if tempo in (1, 3):
                somar(perc, chute(), t0 + tempo, ganho=0.7)
                somar(perc, palma(), t0 + tempo, pan=0.15, ganho=0.6)
                somar(perc, caixa(), t0 + tempo, ganho=0.25)
            for k in range(4):
                somar(perc, ruido(0.045, 4500, 11000, 90), t0 + tempo + k / 4, pan=-0.45, ganho=0.2 if k in (0, 2) else 0.12)
            somar(perc, ruido(0.16, 7000, 14000, 20), t0 + tempo + sw, pan=0.5, ganho=0.22)  # chimbal aberto
        for tempo, f in ((0 + sw, 900), (1 + sw, 700), (2.5 if reto else 2 + sw, 900), (3 + sw, 620)):
            somar(perc, bloco(f), t0 + tempo, pan=0.6, ganho=0.35)
        if i == 0:
            somar(perc, prato(), t0, ganho=0.45)
            somar(perc, tampa_de_lixo(), t0, pan=-0.55, ganho=0.3)
        if i in (3, 7):  # virada de tons
            for k, n in enumerate([57, 57, 53, 53, 50, 50, 45, 45]):
                somar(perc, bumbo(hz(n) * 1.5, hz(n), 0.22), t0 + 2 + k / 4, pan=-0.6 + 0.17 * k, ganho=0.3 + 0.05 * k)

        # --- tensao: semicolcheias subindo, cordas uma oitava acima, golpes de metal, sirene na virada
        forca = 0.6 + 0.4 * i / 7
        alta = 12 if i >= 4 else 0
        ciclo = [notas[0], notas[1], notas[2], notas[1]]
        for k in range(16):
            n = ciclo[k % 4] + alta + (12 if k >= 12 else 0)
            somar(tens, quadrada(n, 0.22 * seg, 6), t0 + k / 4, pan=0.55 if k % 2 else -0.55, ganho=0.06 * forca)
        for n in (notas[0] + 12, notas[2] + 12):
            somar(tens, cordas(n + alta // 2, 4 * seg + 0.1, 11 + i), t0, pan=0.0, ganho=0.055 * forca)
        for k in range(8):
            somar(tens, bumbo(100, hz(raiz), 0.2), t0 + k / 2, ganho=0.22 * forca)
        for tempo in (0, 1.5, 3) if i % 2 == 0 else (2, 3.5):
            pos = int(tempo) + (sw if tempo % 1 else 0)
            for n in notas:
                somar(tens, serra(n + 12, 0.35 * seg, 3, 0.0), t0 + pos, pan=0.1, ganho=0.06 * forca)
        if i in (6, 7):  # escalada cromatica de dois compassos antes da volta
            for k in range(8):
                n = 69 + (i - 6) * 8 + k
                somar(tens, serra(n, 0.55 * seg, 1, 0.3), t0 + k / 2, pan=-0.2, ganho=0.07 + 0.006 * k + 0.05 * (i - 6))
        if i == 7:
            for k in range(16):
                somar(tens, caixa(), t0 + 2 + k / 8, pan=0.2, ganho=0.06 + 0.02 * k)
    return {"base": base, "percussao": perc, "tensao": tens}


ALVOS_V2 = {"base": -20.5, "percussao": -22.0, "tensao": -22.5}  # juntas ~ -17 (propostas)
AJUSTE_JOGO_DB = -1.5  # juntas ~ -18,5: folga para falas e efeitos


def gerar_v1(musica: Path, caminho_previa: Path) -> None:
    andamento(105, 32)
    brutas = {"base": camada_base(), "percussao": camada_percussao(), "tensao": camada_tensao()}
    finalizar(brutas, {"base": 0.22, "percussao": 0.14, "tensao": 0.3}, ALVOS, PICO, musica, caminho_previa)


def gerar_proposta(estilo: dict, alvos: dict[str, float], musica: Path, caminho_previa: Path) -> None:
    global rng
    rng = np.random.default_rng(3)
    andamento(estilo["bpm"], 8 * len(FORMA_V2))
    finalizar(compor_v2(estilo), {"base": 0.1, "percussao": 0.12, "tensao": 0.2}, alvos, 0.7, musica, caminho_previa)


def finalizar(brutas: dict[str, np.ndarray], molhado: dict[str, float], alvos: dict[str, float],
              pico: float, musica: Path, caminho_previa: Path) -> None:
    camadas = {k: normalizar(reverberar(v, molhado[k]), alvos[k], pico) for k, v in brutas.items()}
    pico_soma = np.max(np.abs(sum(camadas.values())))
    if pico_soma > 0.9:  # mesmo ganho nas tres para nao mudar o equilibrio
        camadas = {k: v * (0.9 / pico_soma) for k, v in camadas.items()}
    for nome, x in camadas.items():
        gravar(musica / f"duelo_camada_{nome}.ogg", x)
    gravar(caminho_previa, previa(camadas))

    medidor = pyln.Meter(SR)
    soma = 0
    for nome in camadas:
        x, sr = sf.read(musica / f"duelo_camada_{nome}.ogg")
        soma = soma + x
        emenda = np.max(np.abs(x[0] - x[-1]))
        print(f"{nome}: {len(x)} amostras, {sr} Hz, {medidor.integrated_loudness(x):.1f} LUFS, "
              f"pico {np.max(np.abs(x)):.2f}, salto na emenda {emenda:.4f} "
              f"(passo tipico p99.9 {np.percentile(np.abs(np.diff(x, axis=0)), 99.9):.4f}); "
              f"soma ate aqui {medidor.integrated_loudness(soma):.1f} LUFS, pico {np.max(np.abs(soma)):.2f}")


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--versao", choices=["jogo", "v1", "v2"], default="jogo")
    args.add_argument("--saida", type=Path, help="outra pasta de saida (para conferir sem sobrescrever)")
    op = args.parse_args()
    candidatos = AUDIO / "_candidatos"
    if op.versao == "v1":
        pasta = op.saida or candidatos / "musica-v1"
        gerar_v1(pasta, pasta / "previa_camadas.ogg")
    elif op.versao == "v2":
        pasta = op.saida or candidatos / "musica-v2"
        for letra, estilo in (("A", A), ("B", B)):
            print(f"proposta {letra}: {estilo['bpm']} BPM")
            gerar_proposta(estilo, ALVOS_V2, pasta / letra, pasta / f"previa_{letra}.ogg")
    else:
        alvos = {k: v + AJUSTE_JOGO_DB for k, v in ALVOS_V2.items()}
        previa_jogo = op.saida / "previa_camadas.ogg" if op.saida else PREVIA
        gerar_proposta(A, alvos, op.saida or MUSICA, previa_jogo)

if __name__ == "__main__":
    main()
