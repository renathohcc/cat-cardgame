"""Etapa A: monta o palco do duelo a partir das fontes PixelLab (assets/stage/_src e _proposta/tonho/_raw).
Saidas: assets/rivals/tonho-sem-sorte/, assets/stage/ (beco, estados, golpes) e a previa do palco.
Uso: python assets/tools/build_stage.py"""
import json
import random
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

ASSETS = Path(__file__).resolve().parents[1]
ROOT = ASSETS.parent
STAGE, SRC = ASSETS / "stage", ASSETS / "stage" / "_src"
BECO = STAGE / "beco"
RIVAL = ASSETS / "rivals" / "tonho-sem-sorte"
PREVIEW = ASSETS / "_proposta" / "palco" / "preview_palco.png"
OUT = "#040201"
CLEAR = (0, 0, 0, 0)

sys.dont_write_bytecode = True
sys.path.insert(0, str(ASSETS / "_proposta" / "tonho"))
sys.path.insert(0, str(ROOT))
import build_busto as busto  # noqa: E402
from ui import layout  # noqa: E402  (so para a previa)

CLOUD_X = 26        # nuvem mais para dentro: o busto e desenhado com x negativo na coluna
RIVAL_POS = (-22, 122)


def src(name):
    return Image.open(SRC / f"{name}.png").convert("RGBA")


def hard_alpha(im):
    im.putalpha(im.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    return im


def save_sheet(folder, name, frames, cols, extra=None):
    """frames: lista de (nome, imagem), todas do mesmo tamanho. Formato dos spritesheets do projeto."""
    w, h = frames[0][1].size
    rows = -(-len(frames) // cols)
    sheet = Image.new("RGBA", (cols * w, rows * h), CLEAR)
    sprites = {}
    for i, (key, im) in enumerate(frames):
        assert im.size == (w, h), (key, im.size)
        x, y = i % cols * w, i // cols * h
        sheet.paste(im, (x, y))
        sprites[key] = {"x": x, "y": y, "w": w, "h": h}
    sheet.save(folder / f"{name}.png")
    meta = {"image": f"{name}.png", "size": list(sheet.size), "sprites": sprites, **(extra or {})}
    (folder / f"{name}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- rival
def rival():
    RIVAL.mkdir(parents=True, exist_ok=True)
    for pose, name in busto.PICK.items():
        im = busto.with_hips(busto.load(name))
        if pose == "normal":
            im = busto.same_duck(im)
        busto.cloud(im, CLOUD_X, 10, .8)
        hard_alpha(im).save(RIVAL / f"{pose}.png")


# ---------------------------------------------------------------- fundo
def veil(im, box, color, alpha, radius=0):
    """Escurece um retangulo com alfa chapado (sem degrade nem dithering)."""
    layer = Image.new("RGBA", im.size, CLEAR)
    ImageDraw.Draw(layer).rounded_rectangle(box, radius=radius, fill=color + (alpha,))
    im.alpha_composite(layer)


def background():
    alley = src("bg_pro")                                   # 480x272
    alley.paste(alley.crop((0, 1, 480, 2)), (0, 0))         # a linha 0 veio clara
    # tira 36 linhas de tijolo (6 fiadas) para o chao e as lixeiras ficarem acima da mao
    cut = Image.new("RGBA", (480, 236))
    cut.paste(alley.crop((0, 0, 480, 132)), (0, 0))
    cut.paste(alley.crop((0, 168, 480, 272)), (0, 132))
    bg = Image.new("RGBA", (960, 540), "#0f1222")
    bg.paste(cut.resize((960, 472), Image.NEAREST), (0, 0))
    # area dos slots: calma e escura
    veil(bg, (160, 62, 799, 381), (10, 10, 26), 80, 8)
    veil(bg, (164, 66, 795, 377), (10, 10, 26), 45, 6)
    # passarela de ferro para a plateia no alto a direita
    d = ImageDraw.Draw(bg)
    d.rectangle((634, 56, 800, 61), fill="#2a2640", outline=OUT)
    d.line((636, 57, 798, 57), fill="#57507a")
    for x in range(644, 800, 38):
        d.line((x, 62, x + 8, 62), fill=OUT)
        d.line((x, 62, x, 68), fill=OUT, width=2)
        d.line((x + 1, 68, x + 8, 62), fill=OUT)
    # pecas fixas do tabuleiro atual: placas dos Lideres e faixa da mao
    board = Image.open(ASSETS / "board" / "final" / "board_noturno.png").convert("RGBA")
    for box in ((373, 0, 629, 66), (373, 317, 629, 382), (0, 382, 960, 540)):
        bg.paste(board.crop(box), box[:2])
    # recortes das colunas (turno, info, baralho inimigo), translucidos
    for box in ((6, 6, 155, 45), (6, 50, 155, 99), (802, 6, 955, 85)):
        veil(bg, box, (12, 13, 30), 190, 4)
        ImageDraw.Draw(bg).rounded_rectangle(box, radius=4, outline="#3a3a66")
    BECO.mkdir(parents=True, exist_ok=True)
    bg.convert("RGB").save(BECO / "fundo.png")


# ---------------------------------------------------------------- plateia
CROWD = [("laranja", 0), ("preto", 2), ("siames", 5), ("fraque", 12),
         ("tricolor", 17), ("azul", 10), ("branco", 3), ("rajado", 11)]
RIGHT_WALL = [(806, 110), (840, 110), (874, 110), (908, 110)]   # sentados no topo do muro (y 150)
TOP_LEDGE = [(634, 17), (674, 17), (714, 17), (754, 17)]        # passarela (y 56)


def night(im):
    """Tinta a plateia para a noite, mantendo o contorno."""
    r, g, b, a = im.split()
    return Image.merge("RGBA", (r.point(lambda v: int(v * .78)), g.point(lambda v: int(v * .74)),
                                b.point(lambda v: int(v * .90)), a))


def crowd():
    frames = []
    for i, (name, n) in enumerate(CROWD):
        frames.append((f"{name}_parado", hard_alpha(night(src(f"cat_{n}")))))
        frames.append((f"{name}_reagindo", hard_alpha(night(src(f"react_{i}")))))
    seats = [{"gato": name, "x": x, "y": y}
             for (name, _), (x, y) in zip(CROWD, RIGHT_WALL + TOP_LEDGE)]
    save_sheet(BECO, "plateia", frames, 4,
               {"gatos": [n for n, _ in CROWD], "lugares": seats})


# ---------------------------------------------------------------- estados
def box_frames():
    """Caixa em quadro 96x96: `caixa` e a frente (por cima do gato), `caixa_fundo` vai por baixo."""
    box = src("box_7")                                      # 96x64, conteudo y 14..54
    rim = [(0, 27), (12, 22), (18, 22), (24, 24), (30, 26), (40, 28), (50, 26), (58, 25),
           (66, 23), (72, 21), (80, 22), (84, 24), (96, 30), (96, 64), (0, 64)]
    front_mask = Image.new("L", box.size, 0)
    ImageDraw.Draw(front_mask).polygon(rim, fill=255)
    out = []
    for key, mask in (("caixa", front_mask), ("caixa_fundo", ImageChops.invert(front_mask))):
        part = Image.new("RGBA", box.size, CLEAR)
        part.paste(box, (0, 0), mask)
        frame = Image.new("RGBA", (96, 96), CLEAR)
        frame.paste(part, (0, 41))
        out.append((key, hard_alpha(frame)))
    return out


def letter_z(d, x, y, s):
    pts = [(x, y), (x + s, y), (x, y + s), (x + s, y + s)]
    d.line(pts, fill=OUT, width=5, joint="curve")
    for dx, dy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        d.rectangle((pts[0][0] + dx, pts[0][1] + dy, pts[0][0] + dx, pts[0][1] + dy), fill=OUT)
    d.line(pts, fill="#c6d8ff", width=2)


def zzz_frames():
    """3 quadros 96x96: os Z sobem no canto superior direito do gato."""
    frames = []
    for f in range(3):
        im = Image.new("RGBA", (96, 96), CLEAR)
        d = ImageDraw.Draw(im)
        for i, (x, y, s) in enumerate(((60, 30, 6), (70, 18, 9), (79, 5, 12))):
            letter_z(d, x, y - (2 if (f + i) % 3 == 0 else 0), s)
        frames.append((f"zzz_{f}", im))
    return [("zzz", frames[1][1])] + frames


def states():
    save_sheet(STAGE, "estados", box_frames() + zzz_frames(), 6,
               {"anims": {"zzz": {"frames": ["zzz_0", "zzz_1", "zzz_2"], "ms": 250, "loop": True}}})


# ---------------------------------------------------------------- golpes
HITS = {  # chave: (efeito, fonte, quadros escolhidos, ms por quadro)
    "vira-lata": ("patada", "patada", (0, 1, 2, 3, 4, 5), 60),
    "maine-coon": ("espada", "espada", (0, 1, 2, 3, 4, 5), 55),
    "persa": ("escudo", "escudo", (0, 2, 3, 4, 5, 6), 60),
    "siames": ("sumico", "sumico", (0, 2, 3, 4, 5, 6), 60),
    "sphynx": ("mergulho", "mergulho", (0, 1, 2, 3, 4, 5), 60),
    "garra": ("garra", "garra", (0, 1, 2, 3, 4, 5), 55),
    "poeira": ("poeira", None, None, 70),
    "explosao": ("explosao", "explosao", (0, 1, 2, 3, 4, 6), 75),
}


def dissolve(im, keep, seed):
    """Apaga blocos 2x2 ao acaso (semente fixa)."""
    rng = random.Random(seed)
    mask = Image.new("L", (im.width // 2, im.height // 2), 0)
    mask.putdata([255 if rng.random() < keep else 0 for _ in range(mask.width * mask.height)])
    out = im.copy()
    out.putalpha(ImageChops.multiply(out.getchannel("A"), mask.resize(im.size, Image.NEAREST)))
    return out


def spread(im, gap):
    """Afasta as duas metades da nuvem."""
    out = Image.new("RGBA", im.size, CLEAR)
    out.alpha_composite(im.crop((0, 0, 48, 96)), (0, 0), (gap, 0))
    out.alpha_composite(im.crop((48, 0, 96, 96)), (48 + gap, 0), (0, 0, 48 - gap, 96))
    return out


def dust_frames():
    small = src("key_poeira_1").resize((60, 60), Image.NEAREST)
    first = Image.new("RGBA", (96, 96), CLEAR)
    first.paste(small, (18, 34))
    a, b = src("key_poeira_1"), src("key_poeira_3")
    return [first, a, b, spread(dissolve(b, .8, 1), 4), spread(dissolve(b, .5, 2), 8),
            spread(dissolve(b, .22, 3), 12)]


def hits():
    frames, anims = [], {}
    for key, (effect, source, picks, ms) in HITS.items():
        ims = dust_frames() if source is None else [src(f"anim_{source}_{i}") for i in picks]
        names = [f"{key}_{i}" for i in range(len(ims))]
        frames += [(n, hard_alpha(im)) for n, im in zip(names, ims)]
        anims[key] = {"efeito": effect, "frames": names, "ms": ms, "loop": False}
    save_sheet(STAGE, "golpes", frames, 6, {"anims": anims})


# ---------------------------------------------------------------- previa
def sheet_frames(folder, name):
    meta = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    sheet = Image.open(folder / meta["image"]).convert("RGBA")
    return {k: sheet.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
            for k, r in meta["sprites"].items()}, meta


def scene(pose, reacting):
    im = Image.open(BECO / "fundo.png").convert("RGBA")
    crowd_im, meta = sheet_frames(BECO, "plateia")
    for seat in meta["lugares"]:
        im.alpha_composite(crowd_im[f"{seat['gato']}_{'reagindo' if reacting else 'parado'}"],
                           (seat["x"], seat["y"]))
    bust = Image.open(RIVAL / f"{pose}.png").convert("RGBA")
    layer = Image.new("RGBA", im.size, CLEAR)
    layer.paste(bust, RIVAL_POS)
    im.alpha_composite(layer.crop((0, 0, 960, 382)), (0, 0))
    cats, cmeta = sheet_frames(ASSETS / "cats96", "spritesheet")
    d = ImageDraw.Draw(im)
    breeds = ["vira-lata", "siames", "persa", "sphynx", "maine-coon"]
    for side, order in (("enemy", breeds[::-1]), ("player", breeds)):
        for n, breed in enumerate(order):
            r = layout.slot_rect(side, n)
            d.rounded_rectangle((r.x, r.y, r.right - 1, r.bottom - 1), 6, fill="#e9dcc0", outline=OUT, width=2)
            d.rectangle((r.x + 4, r.bottom - 26, r.right - 5, r.bottom - 5), fill="#3b2a38")
            pos = (r.centerx - 48, r.y + 2)
            im.alpha_composite(cats[breed], pos)
    for name, rect in (("turno", layout.turn_rect()), ("info", layout.info_rect()),
                       ("FIM DE TURNO", layout.pass_rect())):
        d.rounded_rectangle((rect.x, rect.y, rect.right - 1, rect.bottom - 1), 4, outline="#d8b45c")
        d.text((rect.x + 8, rect.y + 6), name, fill="#e4ded2")
    for i in range(5):
        r = layout.hand_rect(i, 5)
        d.rounded_rectangle((r.x, r.y, r.right - 1, r.bottom - 1), 6, fill="#cbbf9f", outline=OUT, width=2)
    return im, d


def preview():
    st, _ = sheet_frames(STAGE, "estados")
    fx, meta = sheet_frames(STAGE, "golpes")
    calm, _ = scene("normal", False)
    action, d = scene("atingido", True)

    def at(side, n, key):
        r = layout.slot_rect(side, n)
        action.alpha_composite(fx[key], (r.centerx - 48, r.y + 2))

    r = layout.slot_rect("player", 0)
    cats, _ = sheet_frames(ASSETS / "cats96", "spritesheet")
    d.rectangle((r.x + 4, r.y + 2, r.right - 5, r.y + 97), fill="#e9dcc0")
    for im in (st["caixa_fundo"], cats["vira-lata"], st["caixa"]):
        action.alpha_composite(im, (r.centerx - 48, r.y + 2))
    at("enemy", 0, "maine-coon_0")
    at("enemy", 1, "sphynx_1")
    at("enemy", 2, "persa_1")
    at("enemy", 3, "siames_1")
    at("enemy", 4, "vira-lata_0")
    at("player", 1, "garra_1")
    at("player", 2, "poeira_2")
    at("player", 3, "explosao_1")
    r = layout.slot_rect("player", 4)
    action.alpha_composite(st["zzz"], (r.centerx - 48, r.y + 2))

    order = list(meta["anims"])
    strip = Image.new("RGBA", (960, len(order) // 2 * 100 + 110), "#1c1a24")
    sd = ImageDraw.Draw(strip)
    for i, key in enumerate(order):
        x, y = i % 2 * 480, i // 2 * 100
        sd.text((x + 2, y + 2), f"{key}: {meta['anims'][key]['efeito']}", fill="#e4ded2")
        for j, name in enumerate(meta["anims"][key]["frames"]):
            small = fx[name].resize((72, 72), Image.NEAREST)
            strip.alpha_composite(small, (x + j * 78 + 4, y + 20))
    y = len(order) // 2 * 100 + 4
    for i, name in enumerate(("caixa", "caixa_fundo", "zzz_0", "zzz_1", "zzz_2")):
        strip.alpha_composite(st[name], (8 + i * 104, y))
    crowd_im, _ = sheet_frames(BECO, "plateia")
    for i, (name, _) in enumerate(CROWD):
        strip.alpha_composite(crowd_im[f"{name}_parado"], (540 + i * 50, y))
        strip.alpha_composite(crowd_im[f"{name}_reagindo"], (540 + i * 50, y + 50))

    out = Image.new("RGBA", (960, 540 * 2 + 8 + strip.height), "#000000")
    out.paste(calm, (0, 0))
    out.paste(action, (0, 548))
    out.paste(strip, (0, 1088))
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    out.convert("RGB").save(PREVIEW)


if __name__ == "__main__":
    STAGE.mkdir(exist_ok=True)
    rival()
    background()
    crowd()
    states()
    hits()
    preview()
    print("ok")
