"""Etapa B: arte da Primeira Noite a partir das fontes PixelLab (_proposta/pimenta/_raw e stage/_src).
Saidas: assets/rivals/irmaos-pimenta/, assets/stage/telhado/, assets/stage/noite/ e a previa.
Uso: python assets/tools/build_noite.py"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_stage as bs  # noqa: E402

PROP = bs.ASSETS / "_proposta" / "pimenta"
RIVAL = bs.ASSETS / "rivals" / "irmaos-pimenta"
ROOF = bs.STAGE / "telhado"
NIGHT = bs.STAGE / "noite"
SRC = bs.SRC / "noite"
PICK = {"normal": "cand_B", "provocando": "prov1", "atingido": "ating1", "desesperado": "desesp1"}
CUT = 36                          # linhas do ceu tiradas para a mureta ficar acima da mao
MOON_BOX = (348, 4, 384, 40)      # lua na fonte 480x272
MOON_TO = (108, 1)                # nova posicao (ja cortada), visivel entre o turno e a placa
PARAPET_Y = 274                   # topo da mureta em 960x540
ROOF_SEATS = [(806, PARAPET_Y - 40), (846, PARAPET_Y - 40), (880, PARAPET_Y - 40), (914, PARAPET_Y - 40)]


def load(path):
    return Image.open(path).convert("RGBA")


def rival():
    RIVAL.mkdir(parents=True, exist_ok=True)
    for pose, name in PICK.items():
        bs.hard_alpha(load(PROP / "_raw" / f"{name}.png")).save(RIVAL / f"{pose}.png")


# ---------------------------------------------------------------- telhado
def move_moon(src, cut):
    """A lua sairia no corte: copia so os pixels claros para o alto a esquerda."""
    patch = src.crop(MOON_BOX)
    mask = patch.convert("L").point(lambda v: 255 if v >= 105 else 0)
    cut.paste(patch, MOON_TO, mask)


def background():
    roof = bs.src("bg_telhado")
    cut = Image.new("RGBA", (480, 272 - CUT), "#0f1222")
    cut.paste(roof.crop((0, CUT, 480, 272)), (0, 0))
    cut.paste(cut.crop((150, 0, 234, 30)).transpose(Image.FLIP_LEFT_RIGHT), (324, 0))   # apaga o halo
    move_moon(roof, cut)
    bg = Image.new("RGBA", (960, 540), "#0f1222")
    bg.paste(cut.resize((960, (272 - CUT) * 2), Image.NEAREST), (0, 0))
    bs.veil(bg, (160, 62, 799, 381), (10, 10, 26), 80, 8)
    bs.veil(bg, (164, 66, 795, 377), (10, 10, 26), 45, 6)
    d = ImageDraw.Draw(bg)
    d.rectangle((634, 56, 800, 61), fill="#3a2c48", outline=bs.OUT)   # viga da plateia
    d.line((636, 57, 798, 57), fill="#6b5478")
    for x in (646, 786):
        d.rectangle((x, 62, x + 4, 70), fill="#2a2038", outline=bs.OUT)
    board = load(bs.ASSETS / "board" / "final" / "board_noturno.png")
    for box in ((373, 0, 629, 66), (373, 317, 629, 382), (0, 382, 960, 540)):
        bg.paste(board.crop(box), box[:2])
    for box in ((6, 6, 155, 45), (6, 50, 155, 99), (802, 6, 955, 85)):
        bs.veil(bg, box, (12, 13, 30), 190, 4)
        ImageDraw.Draw(bg).rounded_rectangle(box, radius=4, outline="#3a3a66")
    ROOF.mkdir(parents=True, exist_ok=True)
    bg.convert("RGB").save(ROOF / "fundo.png")


def crowd():
    """Mesmos 8 gatos do beco, sentados na mureta (direita) e na viga (alto)."""
    cats, meta = bs.sheet_frames(bs.BECO, "plateia")
    frames = [(key, cats[key]) for key in meta["sprites"]]
    seats = [{"gato": name, "x": x, "y": y}
             for name, (x, y) in zip(meta["gatos"], ROOF_SEATS + bs.TOP_LEDGE)]
    bs.save_sheet(ROOF, "plateia", frames, 4, {"gatos": meta["gatos"], "lugares": seats})


# ---------------------------------------------------------------- noite
def jump():
    frames = [(f"pulo_{i}", bs.hard_alpha(load(SRC / f"pulo_{i}.png"))) for i in range(13)]
    names = [n for n, _ in frames]
    bs.save_sheet(NIGHT, "pulo", frames, 5, {"anims": {"pulo": {
        "frames": names, "ms": 70, "loop": False,
        "no_ar": [4, 9],          # quadros em que a interface desloca o gato
        "olha_para": "direita"}}})


def fingertip(im):
    x0, y0, x1, _ = im.getbbox()
    alpha = im.getchannel("A")
    xs = [x for x in range(x0, x1) if alpha.getpixel((x, y0 + 1))]
    return [xs[len(xs) // 2], y0 + 1]


def hand():
    base = bs.hard_alpha(load(SRC / "mao.png"))
    tip = fingertip(base)
    canvas = Image.new("RGBA", (80, 80), bs.CLEAR)
    origin = (8, 10)
    point = [tip[0] + origin[0], tip[1] + origin[1]]

    def frame(press, radius):
        im = canvas.copy()
        if radius:
            d = ImageDraw.Draw(im)
            box = (point[0] - radius, point[1] - radius, point[0] + radius, point[1] + radius)
            d.ellipse(box, outline=bs.OUT, width=4)
            d.ellipse((box[0] + 1, box[1] + 1, box[2] - 1, box[3] - 1), outline="#ffd75e", width=2)
        im.alpha_composite(base, (origin[0], origin[1] + press))
        return im

    frames = [("mao_solta", frame(0, 0)), ("mao_aperta", frame(2, 7)), ("mao_segura", frame(2, 10))]
    bs.save_sheet(NIGHT, "mao", frames, 3, {
        "ponta": point,           # pixel do quadro que fica sobre o alvo
        "anims": {"apertar": {"frames": ["mao_solta", "mao_aperta", "mao_segura"], "ms": 160, "loop": False}}})


def trophy():
    bs.hard_alpha(load(SRC / "taca.png")).save(NIGHT / "taca.png")


# ---------------------------------------------------------------- previa
def duel(pose, reacting, x):
    im = load(ROOF / "fundo.png")
    cats, meta = bs.sheet_frames(ROOF, "plateia")
    for seat in meta["lugares"]:
        im.alpha_composite(cats[f"{seat['gato']}_{'reagindo' if reacting else 'parado'}"],
                           (seat["x"], seat["y"]))
    layer = Image.new("RGBA", im.size, bs.CLEAR)
    layer.paste(load(RIVAL / f"{pose}.png"), (x, bs.RIVAL_POS[1]))
    im.alpha_composite(layer.crop((0, 0, 960, 382)), (0, 0))
    d = ImageDraw.Draw(im)
    for side in ("enemy", "player"):
        for n in range(5):
            r = bs.layout.slot_rect(side, n)
            d.rounded_rectangle((r.x, r.y, r.right - 1, r.bottom - 1), 6, outline="#e9dcc0", width=2)
    r = bs.layout.pass_rect()
    d.rounded_rectangle((r.x, r.y, r.right - 1, r.bottom - 1), 4, outline="#d8b45c")
    d.text((r.x + 8, r.y + 6), "FIM DE TURNO", fill="#e4ded2")
    return im


def preview():
    out = Image.new("RGBA", (960, 1900), "#1c1a24")
    d = ImageDraw.Draw(out)
    for i, pose in enumerate(PICK):
        x = i * 240 + 20
        d.text((x, 4), pose, fill="#e4ded2")
        out.alpha_composite(load(RIVAL / f"{pose}.png"), (x, 20))
    out.alpha_composite(duel("normal", False, bs.RIVAL_POS[0]), (0, 290))
    out.alpha_composite(duel("atingido", True, -6), (0, 838))
    d.text((300, 296), "bustos em x=-22 (igual ao Tonho)", fill="#ffd75e")
    d.text((300, 844), "bustos em x=-6", fill="#ffd75e")
    frames, _ = bs.sheet_frames(NIGHT, "pulo")
    for i, key in enumerate(frames):
        out.alpha_composite(frames[key], (i % 9 * 104 + 8, 1396 + i // 9 * 100))
    hands, _ = bs.sheet_frames(NIGHT, "mao")
    for i, key in enumerate(hands):
        out.alpha_composite(hands[key].resize((160, 160), Image.NEAREST), (20 + i * 170, 1610))
    cup = load(NIGHT / "taca.png")
    out.alpha_composite(cup.resize((192, 192), Image.NEAREST), (560, 1600))
    out.alpha_composite(cup, (780, 1660))
    out.convert("RGB").save(PROP / "preview_etapa_b.png")


if __name__ == "__main__":
    NIGHT.mkdir(parents=True, exist_ok=True)
    rival()
    background()
    crowd()
    jump()
    hand()
    trophy()
    preview()
    print("ok")
