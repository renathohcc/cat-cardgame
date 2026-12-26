"""Paleta e constantes visuais (placeholders). Trocar aqui para re-colorir tudo."""
from __future__ import annotations

# Resolucao interna do jogo (decisao T8.2: 960x540, 16:9, arte nativa 96x96). UNICO lugar.
W, H = 960, 540

# Fonte: a fonte bitmap assets/fonts/chaoscats_16/32 (ui/font.py) e a padrao; sem os arquivos cai na 5x7.
# FONT_FILE abaixo e um override opcional (TTF/OTF). None = nenhum.
# (antes: None = fonte pixel 5x7 embutida) Para usar uma fonte TTF/OTF, ponha o arquivo
# em assets/fonts/ e escreva o nome aqui (FONT_PX = tamanho nativo em px). So muda aqui.
FONT_FILE: str | None = None
FONT_PX = 16

C = {
    "bg": (24, 28, 44),
    "panel": (34, 40, 62),
    "panel_edge": (70, 80, 112),
    "text": (236, 236, 244),
    "dim": (140, 148, 172),
    "dark": (14, 16, 26),
    "slot": (30, 36, 56),
    "slot_edge": (58, 66, 96),
    "card": (52, 58, 86),
    "card_enemy": (74, 52, 64),
    "card_edge": (110, 120, 156),
    "cost": (60, 120, 230),
    "atk": (214, 70, 64),
    "hp": (70, 180, 90),
    "star_on": (255, 214, 64),
    "star_off": (72, 76, 100),
    "ready": (96, 255, 120),
    "select": (255, 255, 255),
    "target": (255, 84, 84),
    "drop": (96, 220, 255),
    "taunt": (232, 184, 48),
    "player": (96, 200, 255),
    "enemy": (255, 120, 120),
    "good": (96, 230, 120),
    "bad": (255, 96, 96),
    "warn": (255, 200, 64),
    "button": (60, 170, 90),
    "button_hot": (110, 240, 130),
    "button_off": (60, 66, 90),
    "male": (110, 170, 255),
    "female": (255, 140, 200),
    "effect": (166, 110, 236),       # cartas de efeito
    "effect_bg": (52, 42, 88),
    "special": (236, 204, 96),       # Espiritos
    "special_bg": (68, 60, 40),
    "buff": (255, 214, 64),
    "energy": (140, 200, 255),
    # tabuleiro do duelo (provisorio: a arte final substitui o fundo)
    "board_top": (30, 36, 58),
    "board_bot": (20, 24, 40),
    "board_band": (38, 46, 72),
    "gem_hp": (214, 60, 70),
    "gem_energy": (90, 190, 255),
}

BREED_COLOR = {
    "vira-lata": (150, 120, 84),
    "siames": (196, 176, 140),
    "persa": (210, 210, 224),
    "sphynx": (230, 150, 150),
    "maine-coon": (176, 112, 64),
}
DEFAULT_BREED_COLOR = (150, 150, 170)

KEYWORD_COLOR = {
    "provocar": (232, 184, 48),
    "investida": (240, 110, 60),
    "primeira-patada": (170, 110, 240),
    "robusto": (70, 190, 100),
}
KEYWORD_LONG = {"provocar": "PROVOCAR", "investida": "INVESTIDA",
                "primeira-patada": "1A PATADA", "robusto": "ROBUSTO"}
KEYWORD_SHORT = {"provocar": "PROV", "investida": "INVE", "primeira-patada": "1PAT",
                 "robusto": "ROBU"}

# Badges da carta de duelo: letra curta por keyword (o texto completo vai para o tooltip)
KEYWORD_BADGE = {"provocar": "P", "investida": "I", "primeira-patada": "1", "robusto": "R"}
# Efeitos / Espirito: letra e cor por tipo de acao
EFFECT_BADGE = {"dano": ("D", (255, 96, 96)), "cura": ("C", (96, 230, 120)),
                "buff_atk": ("A", (255, 214, 64)), "comprar": ("+", (140, 200, 255)),
                "energia": ("E", (140, 200, 255))}
# Fundo da janela de arte da carta (jogador, inimigo, Espirito, efeito)
ART_BG = {"card": (38, 44, 68), "enemy": (60, 42, 52), "special": (54, 48, 32), "effect": (42, 34, 74)}

NATURE_COLOR = {"calmo": (120, 190, 255), "bravo": (255, 150, 90), "agitado": (255, 100, 160)}

# Manias: cor do azulejo do icone e do destaque (C["mania"] = sem cor propria)
C["mania"] = (200, 200, 214)
C["box"] = (196, 146, 86)           # Fa de caixa
MANIA_COLOR = {
    "derruba-copos": (120, 200, 230), "carente": (255, 130, 170), "antissocial": (170, 176, 196),
    "dorminhoco": (150, 150, 240), "ladrao-de-sache": (240, 170, 80), "ciumento": (150, 214, 90),
    "sete-vidas": (240, 110, 100), "zoomies": (255, 220, 80), "amassa-paozinho": (236, 188, 140),
    "territorial": (214, 120, 220), "fa-de-caixa": (196, 146, 86), "miado-das-tres": (110, 210, 190),
}

# Coleiras: cor do icone provisorio e do destaque
COLLAR_COLOR = {
    "guizo": (240, 200, 70), "tachinhas": (170, 180, 196), "plaquinha-de-prata": (200, 212, 228),
    "lacinho": (255, 120, 170), "cone-da-vergonha": (170, 214, 232), "antipulgas": (110, 214, 130),
    "peitoral": (206, 140, 90), "coleira-neon": (80, 240, 220),
}

# Mini-run: cor, nome curto e nome longo de cada tipo de no
NODE_COLOR = {"batalha": (230, 96, 90), "elite": (190, 110, 255),
              "descanso": (96, 220, 140), "chefe": (255, 214, 64)}
NODE_NAME = {"batalha": "BATALHA", "elite": "ELITE", "descanso": "DESCANSO", "chefe": "CHEFE"}
NODE_LONG = {"batalha": "Batalha", "elite": "Elite", "descanso": "Descanso", "chefe": "Chefe"}
