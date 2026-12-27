"""Trilha dos Irmaos Pimenta: duas propostas (A e B), em 3 camadas (base, percussao, tensao).

Composicao e sintese proprias, sem amostras de terceiros. Cada irmao e um instrumento: o 1 fica
a esquerda, o 2 a direita, e um entra antes de o outro terminar. Reaproveita as primitivas de
gerar_musica.py (a musica do Tonho) sem altera-lo.

    G:\\Gamedev\\_ferramentas\\piper-venv\\Scripts\\python.exe assets\\tools\\gerar_musica_pimenta.py

Saida: assets/audio/_candidatos/musica-pimenta/{A,B}/duelo_camada_*.ogg, previa_{A,B}.ogg (as tres
juntas desde o inicio) e previa_{A,B}_entrando.ogg (uma camada de cada vez, como no jogo).
    ... gerar_musica_pimenta.py --jogo   # B (escolhida): music/pimenta_camada_* e pimenta_intro.ogg

A: "polca no telhado", 168 BPM, sol maior, xilofone (1) contra kazoo (2), tuba e sanfona.
B: "perseguicao surf", 175 BPM, mi frigio dominante, guitarra (1) contra orgao de parque (2).
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
import gerar_musica as gm  # noqa: E402

SAIDA = gm.AUDIO / "_candidatos" / "musica-pimenta"
FORMA = ["a", "a", "b", "a", "b"]  # 40 compassos
ALVOS = {k: v + gm.AJUSTE_JOGO_DB for k, v in gm.ALVOS_V2.items()}  # mesmo volume da do jogo


# ---------------------------------------------------------------- instrumentos
def xilofone(nota: int, dur: float) -> np.ndarray:
    lista = [(1, 1.0, 9), (3.0, 0.45, 18), (6.2, 0.18, 30)]
    return gm.parciais(nota, dur + 0.12, lista, 0.002, 0.04)


def kazoo(nota: int, dur: float) -> np.ndarray:
    """Nasal e desafinado de proposito: sobe para a nota no ataque."""
    t = np.arange(int((dur + 0.02) * gm.SR)) / gm.SR
    freq = gm.hz(nota) * (1 - 0.06 * np.exp(-28 * t)) * (1 + 0.012 * np.sin(2 * np.pi * 6.5 * t))
    fase = 2 * np.pi * np.cumsum(freq) / gm.SR
    formante = lambda f: 0.25 + np.exp(-(((f - 1500) / 700) ** 2))  # noqa: E731
    y = sum(formante(k * gm.hz(nota)) / k**0.7 * np.sin(k * fase) for k in range(1, 14) if k * gm.hz(nota) < 9000)
    return np.tanh(1.2 * y) * gm.envelope(t.size, 0.012, 0.03) * 0.75


def tuba(nota: int, dur: float) -> np.ndarray:
    lista = [(1, 1.0, 2), (2, 0.6, 4), (3, 0.3, 6), (4, 0.15, 8), (5, 0.08, 10)]
    return gm.parciais(nota, dur, lista, 0.018, 0.05)


def sanfona(nota: int, dur: float) -> np.ndarray:
    lista = [(k, 1 / k**1.1, 1.0) for k in (1, 2, 3, 5, 7)]
    return gm.parciais(nota, dur, lista, 0.008, 0.03) + gm.parciais(nota + 0.14, dur, lista, 0.008, 0.03)


def guitarra(nota: int, dur: float) -> np.ndarray:
    """Corda pincada perto da ponte, com tremulo de amplificador."""
    lista = [(k, np.sin(np.pi * k * 0.13) / k**0.6, 2.5 + 0.9 * k) for k in range(1, 16)]
    y = gm.parciais(nota, dur + 0.08, lista, 0.002, 0.04, 0.25)
    t = np.arange(y.size) / gm.SR
    return np.tanh(2.0 * y) * (1 - 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t))) * 0.8


def orgao(nota: int, dur: float) -> np.ndarray:
    lista = [(1, 1.0, 0.2), (2, 0.7, 0.2), (3, 0.55, 0.3), (4, 0.3, 0.3), (6, 0.2, 0.5), (8, 0.12, 0.6)]
    return gm.parciais(nota, dur, lista, 0.006, 0.025, 0.7) * 0.65


def baixo_surf(nota: int, dur: float) -> np.ndarray:
    lista = [(1, 1.0, 3), (2, 0.7, 6), (3, 0.45, 10), (4, 0.2, 14), (5, 0.1, 20)]
    return np.tanh(1.6 * gm.parciais(nota, dur, lista, 0.003, 0.02))


def telha(f: float) -> np.ndarray:
    """Pancada em telha de zinco."""
    t = np.arange(int(0.35 * gm.SR)) / gm.SR
    y = sum(np.sin(2 * np.pi * f * m * t) * np.exp(-(12 + 5 * i) * t) for i, m in enumerate((1, 2.76, 5.4, 8.9)))
    return (y / 3 + 0.3 * gm.ruido(0.35, 2500, 8000, 40)) * gm.envelope(t.size, 0.001, 0.02)


def sino_de_vaca() -> np.ndarray:
    t = np.arange(int(0.16 * gm.SR)) / gm.SR
    y = np.sign(np.sin(2 * np.pi * 562 * t)) + np.sign(np.sin(2 * np.pi * 845 * t))
    return 0.35 * y * np.exp(-24 * t) * gm.envelope(t.size, 0.001, 0.01)


def tom(nota: int, dur: float = 0.22) -> np.ndarray:
    return gm.bumbo(gm.hz(nota) * 1.5, gm.hz(nota), dur)


# ---------------------------------------------------------------- composicao
def ac(raiz: int, notas: list[int]) -> tuple[int, list[int]]:
    return raiz, notas


def irmaos(*eventos: str) -> list[tuple[float, int, float, int]]:
    """'1:0/79 .5/83' -> (tempo, nota, duracao, irmao). Duracao opcional depois de outra barra."""
    saida = []
    for trecho in eventos:
        quem, notas = trecho.split(":")
        for item in notas.split():
            campos = item.split("/")
            saida.append((float(campos[0]), int(campos[1]), float(campos[2]) if len(campos) > 2 else 0.4, int(quem)))
    return saida


G = ac(43, [59, 62, 67])
D7 = ac(38, [60, 62, 66])
Em = ac(40, [59, 64, 67])
C = ac(36, [60, 64, 67])
Am = ac(45, [60, 64, 69])
B7 = ac(47, [59, 63, 66])

POLCA = {
    "bpm": 168,
    "a": [G, G, D7, D7, D7, D7, G, G],
    "b": [Em, Em, C, C, Am, B7, Em, D7],
    "vozes": {1: (xilofone, -0.6, 0.34), 2: (kazoo, 0.6, 0.17)},
    "tema": [
        irmaos("1:0/79 .5/83 1/86 1.5/83 2/79/.5", "2:2.5/67 3/71 3.5/74"),  # o 2 corta o 1
        irmaos("2:0/74/.9 1/71 1.5/74", "1:1.5/86 2/83 2.5/86 3/91/.8"),
        irmaos("1:0/81 .5/84 1/86 1.5/84 2/81/.5", "2:2.5/66 3/69 3.5/72"),
        irmaos("2:0/72/.9 1/69 1.5/72", "1:1.5/84 2/81 2.5/84 3/90/.8"),
        irmaos("1:0/86 .5/86 2/88 2.5/88", "2:1/74 1.5/74 3/76 3.5/76"),  # bate-boca
        irmaos("1:0/90 .5/88 1/86 2/84 3/81/.8", "2:.5/78 1.5/76 2.5/74 3.5/72"),  # falam juntos
        irmaos("1:0/79 .5/83 1/86 1.5/91 2/90 2.5/86 3/88 3.5/90", "2:0/71 .5/74 1/79 1.5/83 2/81 2.5/78 3/79 3.5/81"),
        irmaos("1:0/91/.3 1/91/.8", "2:0/71/.3 1/71/.8 2.5/74 3/72 3.5/69"),
    ],
    "ponte": [  # o 2 puxa a frase e o 1 nao deixa terminar
        irmaos("2:0/64/.9 1/67/.4 1.5/71/.9 2.5/76/.9", "1:3/88 3.5/87"),
        irmaos("1:0/88 .5/83 1/79 1.5/83 2/88/.5", "2:2.5/71 3/67 3.5/64"),
        irmaos("2:0/67/.9 1/72/.4 1.5/76/.9 2.5/79/.9", "1:3/91 3.5/90"),
        irmaos("1:0/91 .5/88 1/84 1.5/88 2/91/.5", "2:2.5/76 3/72 3.5/67"),
        irmaos("2:0/69 .5/72 1/76/.9", "1:1.5/81 2/84 2.5/88 3/93/.8"),
        irmaos("2:0/71 .5/75 1/78/.9", "1:1.5/83 2/87 2.5/90 3/95/.8"),
        irmaos("1:0/88/.3 1/91/.3 2/95/.3 3/91/.3", "2:.5/76/.3 1.5/79/.3 2.5/83/.3 3.5/79/.3"),
        irmaos("1:0/90 .5/88 1/86 1.5/84 2/81 2.5/78", "2:2/69 2.5/72 3/74 3.5/78"),
    ],
}

E = ac(40, [64, 68, 71])
F = ac(41, [65, 69, 72])
Dm = ac(38, [62, 65, 69])
Am2 = ac(45, [64, 69, 72])

SURF = {
    "bpm": 175,
    "a": [E, E, F, E, E, Dm, F, E],
    "b": [Am2, Am2, E, E, Dm, F, E, E],
    "vozes": {1: (guitarra, -0.55, 0.3), 2: (orgao, 0.55, 0.24)},
    "tema": [  # guitarra em palhetada dupla; o orgao atravessa no fim
        irmaos("1:0/64 .5/64 1/65 1.5/65 2/68 2.5/68", "2:2.5/76/.3 3/77/.3 3.5/80/.9"),
        irmaos("2:0/83/.9 1/80/.4 1.5/77/.4", "1:1.5/71 2/71 2.5/68 3/68 3.5/65"),
        irmaos("1:0/65 .5/65 1/69 1.5/69 2/72 2.5/72", "2:2.5/77/.3 3/81/.3 3.5/84/.9"),
        irmaos("2:0/83/.4 .5/80/.4 1/76/.9", "1:1/64 1.5/65 2/68 2.5/71 3/76/.8"),
        irmaos("1:0/76 .5/74 1/72 1.5/71", "2:2/88 2.5/86 3/84 3.5/83"),
        irmaos("1:0/74 .5/72 1/71 1.5/69", "2:1/81 2/86 2.5/84 3/81 3.5/77"),
        irmaos("1:0/77 .5/76 1/74 1.5/72 2/71 2.5/69 3/68 3.5/65", "2:0/84/.9 1/81/.9 2/80/.9 3/77/.9"),
        irmaos("1:0/64/.3 .5/64/.3 1/76/.8", "2:0/80/.3 .5/80/.3 1/88/.8 2.5/83 3/80 3.5/77"),
    ],
    "ponte": [  # o orgao canta por cima, a guitarra responde correndo
        irmaos("2:0/81/1.4 1.5/84/1.4 3/83/.4 3.5/81/.4", "1:2/69 2.5/72 3/76 3.5/72"),
        irmaos("2:0/88/1.9", "1:1/69 1.5/71 2/72 2.5/74 3/76 3.5/77"),
        irmaos("2:0/80/1.4 1.5/83/1.4 3/81/.4 3.5/80/.4", "1:2/64 2.5/68 3/71 3.5/68"),
        irmaos("2:0/88/.9 1/86/.4 1.5/83/.4", "1:1.5/76 2/74 2.5/72 3/71 3.5/68"),
        irmaos("1:0/62 .5/65 1/69 1.5/74", "2:1.5/81/.4 2/86/.9 3/89/.8"),
        irmaos("1:0/65 .5/69 1/72 1.5/77", "2:1.5/84/.4 2/89/.9 3/93/.8"),
        irmaos("1:0/76/.3 1/77/.3 2/80/.3 3/83/.3", "2:.5/88/.3 1.5/89/.3 2.5/92/.3 3.5/88/.3"),
        irmaos("1:0/76 .5/76 1/76 1.5/76", "2:2/88/.3 2.5/86/.3 3/83/.3 3.5/80/.3"),
    ],
}


def melodia(buf: np.ndarray, estilo: dict, frase: list, t0: float) -> None:
    seg = gm.TEMPO / gm.SR
    for tempo, nota, dur, quem in frase:
        voz, pan, ganho = estilo["vozes"][quem]
        oitava = 0 if voz is xilofone else -12  # o xilofone soa na oitava escrita
        gm.somar(buf, voz(nota + oitava, dur * seg), t0 + tempo, pan=pan, ganho=ganho)


def ritmo_polca(buf: np.ndarray, c: int, raiz: int, notas: list[int]) -> None:
    seg = gm.TEMPO / gm.SR
    t0 = 4 * c
    for tempo in range(4):
        if tempo % 2 == 0:  # um-pa: tuba no tempo, alternando fundamental e quinta
            gm.somar(buf, tuba(raiz if tempo == 0 else raiz - 5, 0.8 * seg), t0 + tempo, ganho=0.6)
            gm.somar(buf, gm.chute(), t0 + tempo, ganho=0.5)
        else:
            gm.somar(buf, tuba(raiz if tempo == 1 else raiz - 5, 0.4 * seg), t0 + tempo + 0.5, ganho=0.25)
            gm.somar(buf, gm.caixa(), t0 + tempo, pan=-0.1, ganho=0.34)
        for n in notas:
            gm.somar(buf, sanfona(n, 0.28 * seg), t0 + tempo + 0.5, pan=-0.15, ganho=0.06)
        gm.somar(buf, gm.ruido(0.04, 6000, 13000, 95), t0 + tempo + 0.5, pan=0.25, ganho=0.12)


def ritmo_surf(buf: np.ndarray, c: int, raiz: int, notas: list[int]) -> None:
    seg = gm.TEMPO / gm.SR
    t0 = 4 * c
    for k in range(8):  # baixo galopando em colcheias
        n = raiz + (0, 0, 12, 0, 7, 0, 12, 7)[k]
        gm.somar(buf, baixo_surf(n, 0.44 * seg), t0 + k * 0.5, ganho=0.38 if k % 2 == 0 else 0.27)
        gm.somar(buf, gm.ruido(0.07, 5000, 12000, 55), t0 + k * 0.5, pan=0.3, ganho=0.12 if k % 2 == 0 else 0.07)
    for tempo in (0, 2, 2.5):
        gm.somar(buf, gm.chute(), t0 + tempo, ganho=0.7)
    for tempo, g in ((1, 0.45), (3, 0.45), (1.5, 0.22)):
        gm.somar(buf, gm.caixa(), t0 + tempo, pan=-0.1, ganho=g)
    for n in notas:
        gm.somar(buf, orgao(n - 12, 0.25 * seg), t0 + 3.5, pan=0.0, ganho=0.05)


def percussao_polca(buf: np.ndarray, c: int, i: int) -> None:
    t0 = 4 * c
    for tempo in range(4):
        gm.somar(buf, gm.palma(), t0 + tempo + 0.5, pan=0.2 if tempo % 2 else -0.2, ganho=0.34)
        for k in range(4):
            gm.somar(buf, gm.ruido(0.04, 4500, 11000, 100), t0 + tempo + k / 4, pan=0.45, ganho=0.15 if k == 0 else 0.08)
    for tempo, f, pan in ((0, 410, -0.6), (1.5, 540, 0.6), (2, 410, -0.6), (3.25, 620, 0.6), (3.5, 620, 0.6)):
        gm.somar(buf, telha(f), t0 + tempo, pan=pan, ganho=0.26)
    for tempo in (0, 1, 2, 3):
        gm.somar(buf, sino_de_vaca(), t0 + tempo, pan=0.35, ganho=0.22)
    if i == 0:
        gm.somar(buf, gm.tampa_de_lixo(), t0, pan=-0.5, ganho=0.32)
    if i in (3, 7):
        for k in range(8):
            gm.somar(buf, gm.bloco(1100 - 70 * k), t0 + 2 + k / 4, pan=-0.6 if k % 2 else 0.6, ganho=0.34)


def percussao_surf(buf: np.ndarray, c: int, i: int) -> None:
    t0 = 4 * c
    for k in range(16):  # pandeiro em semicolcheias
        gm.somar(buf, gm.ruido(0.05, 7000, 14000, 75), t0 + k / 4, pan=0.45, ganho=0.2 if k % 4 == 2 else 0.1)
    for k, n in enumerate([45, 45, 50, 45, 45, 45, 52, 50]):  # tom de chao tribal
        gm.somar(buf, tom(n), t0 + k * 0.5, pan=-0.35, ganho=0.34 if k % 4 == 0 else 0.22)
    for tempo in (1, 3):
        gm.somar(buf, gm.palma(), t0 + tempo, pan=0.15, ganho=0.45)
    gm.somar(buf, telha(480), t0 + 3.5, pan=0.6, ganho=0.3)
    if i in (0, 4):
        gm.somar(buf, gm.prato(), t0, ganho=0.4)
    if i == 7:
        for k in range(16):
            gm.somar(buf, tom(62 - k), t0 + 2 + k / 8, pan=-0.6 + 0.08 * k, ganho=0.2 + 0.015 * k)


def tensao(buf: np.ndarray, estilo: dict, c: int, i: int, raiz: int, notas: list[int]) -> None:
    """Os dois brigam: cada um toma um tempo, em semicolcheias, cada vez mais alto."""
    seg = gm.TEMPO / gm.SR
    t0 = 4 * c
    forca = 0.6 + 0.4 * i / 7
    alta = 12 if i >= 4 else 0
    for k in range(16):
        quem = 1 + (k // 4) % 2
        voz, pan, ganho = estilo["vozes"][quem]
        n = notas[(0, 1, 2, 1)[k % 4] if quem == 1 else (2, 1, 0, 1)[k % 4]] + alta
        gm.somar(buf, voz(n + (12 if voz is xilofone else 0), 0.22 * seg), t0 + k / 4, pan=pan, ganho=ganho * 0.45 * forca)
    for n in (notas[0] + 12, notas[2] + 12):
        gm.somar(buf, gm.cordas(n + (5 if i >= 6 else 0), 4 * seg + 0.1, 10 + i), t0, ganho=0.05 * forca)
    for k in range(8):
        gm.somar(buf, gm.bumbo(105, gm.hz(raiz), 0.18), t0 + k / 2, ganho=(0.3 if k % 2 == 0 else 0.18) * forca)
    if i in (6, 7):  # escalada cromatica antes da volta
        for k in range(8):
            gm.somar(buf, gm.serra(64 + (i - 6) * 8 + k, 0.5 * seg, 1, 0.3), t0 + k / 2, ganho=0.05 + 0.006 * k + 0.04 * (i - 6))


def compor(estilo: dict) -> dict[str, np.ndarray]:
    base, perc, tens = (np.zeros((gm.N, 2)) for _ in range(3))
    ritmo, extra = (ritmo_polca, percussao_polca) if estilo is POLCA else (ritmo_surf, percussao_surf)
    compassos = [(parte, i, acorde) for parte in FORMA for i, acorde in enumerate(estilo[parte])]
    for c, (parte, i, (raiz, notas)) in enumerate(compassos):
        ritmo(base, c, raiz, notas)
        melodia(base, estilo, estilo["ponte" if parte == "b" else "tema"][i], 4 * c)
        extra(perc, c, i)
        tensao(tens, estilo, c, i, raiz, notas)
    return {"base": base, "percussao": perc, "tensao": tens}


# ---------------------------------------------------------------- saida
def gerar(letra: str, estilo: dict, saida: Path) -> None:
    gm.rng = np.random.default_rng(5)
    gm.andamento(estilo["bpm"], 8 * len(FORMA))
    pasta = saida / letra
    gm.finalizar(compor(estilo), {"base": 0.08, "percussao": 0.12, "tensao": 0.18}, ALVOS, 0.7,
                 pasta, saida / f"previa_{letra}_entrando.ogg")
    soma = sum(gm.sf.read(pasta / f"duelo_camada_{n}.ogg")[0] for n in ALVOS)
    juntas = np.resize(soma, (gm.N + 4 * gm.COMPASSO, 2))  # uma volta e 4 compassos, para ouvir o laco
    juntas[-gm.COMPASSO:] *= np.linspace(1, 0, gm.COMPASSO)[:, None]
    gm.gravar(saida / f"previa_{letra}.ogg", juntas)
    print(f"previa_{letra}: {len(juntas) / gm.SR:.1f} s, laco de {gm.N / gm.SR:.1f} s ({gm.N} amostras)")


# ---------------------------------------------------------------- jogo: B escolhida + intro
COMPASSOS_INTRO = 8  # 10,97 s a 175 BPM
INTRO_HARMONIA = [E, E, E, E, Dm, F, E, E]
INTRO_FRASES = [  # os irmaos se provocam, um de cada vez, e acabam falando juntos
    irmaos("1:0/64/.3 .5/65/.3 1/68/.9"),
    irmaos("2:0/76/.3 .5/77/.3 1/80/.9"),
    irmaos("1:0/64 .5/65 1/68 1.5/71 2/68/.8"),
    irmaos("2:0/76 .5/77 1/80 1.5/83 2/80/.6", "1:3/65/.3 3.5/68/.3"),
    irmaos("1:0/64 .5/68 1/71/.8", "2:1.5/77 2/81 2.5/86/.8"),
    irmaos("1:0/65 .5/69 1/72 1.5/69 2/65/.5 3.5/72", "2:1.5/81 2/84 2.5/81 3/77/.8"),
    irmaos("1:0/64 .5/65 1/68 1.5/71 2/72 2.5/74 3/76 3.5/77", "2:.5/80 1.5/83 2.5/84 3.5/86"),
    irmaos("1:0/76/.3 .5/76/.3 1/77/.3 1.5/77/.3 2/80/.3 2.5/80/.3 3/83/.3 3.5/86/.3",
           "2:0/80/.3 .5/80/.3 1/81/.3 1.5/81/.3 2/83/.3 2.5/86/.3 3/88/.3 3.5/92/.3"),
]
EMENDA = int(0.015 * gm.SR)


def ritmo_intro(buf: np.ndarray, c: int, raiz: int, notas: list[int]) -> None:
    """Instrumentos entrando: pandeiro, baixo, bumbo e chimbal, caixa, bateria inteira, virada."""
    seg = gm.TEMPO / gm.SR
    t0 = 4 * c
    if c < 2:
        for tempo in (1, 3):
            gm.somar(buf, gm.ruido(0.05, 7000, 14000, 75), t0 + tempo, pan=0.45, ganho=0.09)
    elif c < 4:
        for tempo in (0, 2):
            gm.somar(buf, baixo_surf(raiz, 1.6 * seg), t0 + tempo, ganho=0.32)
        for tempo in (1, 3):
            gm.somar(buf, gm.bloco(820), t0 + tempo, pan=0.4, ganho=0.2)
            gm.somar(buf, gm.ruido(0.05, 7000, 14000, 75), t0 + tempo + 0.5, pan=0.45, ganho=0.09)
    elif c < 6:
        for tempo in range(4):
            gm.somar(buf, baixo_surf(raiz, 0.8 * seg), t0 + tempo, ganho=0.35)
        for k in range(8):
            gm.somar(buf, gm.ruido(0.07, 5000, 12000, 55), t0 + k * 0.5, pan=0.3, ganho=0.1 if k % 2 == 0 else 0.06)
        for tempo in (0, 2):
            gm.somar(buf, gm.chute(), t0 + tempo, ganho=0.6)
        if c == 5:
            for tempo in (1, 3):
                gm.somar(buf, gm.caixa(), t0 + tempo, pan=-0.1, ganho=0.38)
    elif c == 6:
        ritmo_surf(buf, c, raiz, notas)
    else:  # virada: rufo de caixa que aperta e tons descendo
        for k in range(8):
            gm.somar(buf, baixo_surf(raiz + (0, 0, 12, 0, 7, 0, 12, 7)[k], 0.44 * seg), t0 + k * 0.5, ganho=0.34)
        for tempo in range(4):
            gm.somar(buf, gm.chute(), t0 + tempo, ganho=0.6)
        rufo = [0, 0.5, 1, 1.5] + [2 + k / 4 for k in range(8)]
        for k, tempo in enumerate(rufo):
            gm.somar(buf, gm.caixa(), t0 + tempo, pan=-0.1, ganho=0.18 + 0.022 * k)
        for k, n in enumerate((57, 53, 50, 45)):
            gm.somar(buf, tom(n), t0 + 3 + k / 4, pan=-0.5 + 0.33 * k, ganho=0.36 + 0.04 * k)


def intro(laco: np.ndarray) -> np.ndarray:
    """Intro tocada uma vez. `laco` e a camada base final; a intro usa o mesmo ganho dela."""
    gm.rng = np.random.default_rng(5)
    gm.andamento(SURF["bpm"], 8 * len(FORMA))
    crua = gm.reverberar(compor(SURF)["base"], 0.08)
    ganho = float(np.sum(laco * crua) / np.sum(crua * crua))

    gm.andamento(SURF["bpm"], COMPASSOS_INTRO)
    total, compasso = gm.N, gm.COMPASSO
    gm.N = total + 2 * gm.SR  # folga: nada da intro da a volta para o comeco
    buf = np.zeros((gm.N, 2))
    for c, (raiz, notas) in enumerate(INTRO_HARMONIA):
        ritmo_intro(buf, c, raiz, notas)
        melodia(buf, SURF, INTRO_FRASES[c], 4 * c)
    x = gm.reverberar(buf, 0.08)[:total] * ganho
    crescendo = np.interp(np.arange(total) / compasso, [0, 2, 4, 6, 8], [1.6, 1.3, 1.05, 1.0, 1.0])
    x = gm.limitar(x * crescendo[:, None], 0.7)
    peso = np.linspace(0, 1, EMENDA)[:, None]  # termina no que vem antes da amostra 0 do laco
    x[-EMENDA:] = x[-EMENDA:] * (1 - peso) + laco[-EMENDA:] * peso
    return x


def previa_com_intro(abertura: np.ndarray, camadas: dict[str, np.ndarray]) -> np.ndarray:
    """Intro, base, percussao no 4o compasso do laco (~15 s) e tensao no 17o (~33 s)."""
    gm.andamento(SURF["bpm"], 8 * len(FORMA))
    total = gm.N + 4 * gm.COMPASSO
    mix = np.zeros((total, 2))
    for nome, compasso in (("base", 0), ("percussao", 3), ("tensao", 16)):
        x = np.resize(camadas[nome], (total, 2)).copy()
        ini = compasso * gm.COMPASSO
        x[:ini] = 0
        if ini:
            x[ini : ini + gm.TEMPO] *= np.linspace(0, 1, gm.TEMPO)[:, None]
        mix += x
    mix[-gm.COMPASSO:] *= np.linspace(1, 0, gm.COMPASSO)[:, None]
    return np.concatenate([abertura, mix])


def db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(x**2)) + 1e-12))


def gerar_jogo(candidatos: Path, musica: Path) -> None:
    """Copia as camadas da B (sem recodificar) e cria pimenta_intro.ogg e a previa."""
    musica.mkdir(parents=True, exist_ok=True)
    camadas = {}
    for nome in ALVOS:
        origem = candidatos / "B" / f"duelo_camada_{nome}.ogg"
        destino = musica / f"pimenta_camada_{nome}.ogg"
        shutil.copyfile(origem, destino)
        camadas[nome] = gm.sf.read(destino)[0]
    gm.gravar(musica / "pimenta_intro.ogg", intro(camadas["base"]))
    abertura = gm.sf.read(musica / "pimenta_intro.ogg")[0]
    gm.gravar(candidatos / "previa_B_com_intro.ogg", previa_com_intro(abertura, camadas))

    compasso = gm.COMPASSO
    base = camadas["base"]
    print(f"intro: {len(abertura)} amostras ({len(abertura) / gm.SR:.3f} s), pico {np.max(np.abs(abertura)):.2f}")
    print("volume por compasso (dB):", " ".join(f"{db(abertura[i:i + compasso]):.1f}" for i in range(0, len(abertura), compasso)))
    print("laco, primeiros compassos:", " ".join(f"{db(base[i:i + compasso]):.1f}" for i in range(0, 4 * compasso, compasso)))
    print(f"salto na juncao: {np.max(np.abs(abertura[-1] - base[0])):.4f}; "
          f"na emenda do proprio laco: {np.max(np.abs(base[-1] - base[0])):.4f}")


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--saida", type=Path, default=SAIDA, help="outra pasta (para conferir sem sobrescrever)")
    args.add_argument("--jogo", action="store_true", help="so os arquivos do jogo (B escolhida + intro), a partir das candidatas")
    op = args.parse_args()
    if op.jogo:
        gerar_jogo(op.saida, gm.MUSICA)
        return
    for letra, estilo in (("A", POLCA), ("B", SURF)):
        print(f"proposta {letra}: {estilo['bpm']} BPM")
        gerar(letra, estilo, op.saida)


if __name__ == "__main__":
    main()
