"""
Draw the two texture sheets for the college essentials in blender/parts/shelf_a.py.

  python blender/tools/make_shelf_a.py      (needs Pillow)

  shelf_a_prints.png   opaque printed faces: the noodle cup sleeve, the wipes
                       label, the tissue box, the granola bar box and the
                       toiletry labels
  shelf_a_decals.png   see-through lettering: the small lines on the fragrance
                       bottles, the hair clay band, handwriting

Every design is made up: no real brand names or logos. The cells below are in
pixels (left, top, right, bottom) and are repeated in shelf_a.py, which maps
each label onto its cell. Wrap-around labels have their front in the middle.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "blender", "textures")
FONTS = "/mnt/c/Windows/Fonts" if os.path.isdir("/mnt/c/Windows/Fonts") else "C:/Windows/Fonts"

PRINTS = {
    "noodle": (0, 0, 640, 200),
    "wipes": (0, 200, 640, 520),
    "tissue_side": (0, 520, 640, 760),
    "tissue_top": (0, 760, 512, 1024),
    "spray": (512, 760, 640, 1024),
    "bars": (640, 0, 1024, 512),
    "lotion": (640, 512, 832, 800),
    "deo": (832, 512, 1024, 800),
    "shampoo": (640, 800, 832, 1024),
    "wash": (832, 800, 1024, 1024),
}
DECAL_CELL = (256, 128)      # the decal sheet is a grid of cells this size
DECALS = ["edt_white", "edp_silver", "edt_black", "edt_gold", "homme_grey", "edt_small", "clay", "bin", "note", "charger"]


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size))


def centred(d, cx, y, text, f, fill, spacing=0):
    """Draw text centred on cx, optionally letter-spaced. Returns the y below it."""
    if spacing:
        widths = [d.textlength(ch, font=f) for ch in text]
        x = cx - (sum(widths) + spacing * (len(text) - 1)) / 2
        for ch, w in zip(text, widths):
            d.text((x, y), ch, font=f, fill=fill)
            x += w + spacing
    else:
        d.text((cx - d.textlength(text, font=f) / 2, y), text, font=f, fill=fill)
    return y + f.getbbox("Hg")[3]


def fine_print(d, x, y, w, lines, size, fill, rng):
    """Rows of tiny strokes that read as small print from a distance."""
    for _ in range(lines):
        xx = x
        while xx < x + w - 6:
            step = rng.randint(6, 22)
            d.line((xx, y, min(xx + step, x + w), y), fill=fill, width=max(1, size // 4))
            xx += step + rng.randint(3, 6)
        y += size
    return y


def cell_image(rect, colour):
    return Image.new("RGB", (rect[2] - rect[0], rect[3] - rect[1]), colour)


# ---- opaque prints -------------------------------------------------------------
def noodle(rng):
    # The design repeats twice around the cup, so the name reads from any side.
    # One repeat is centred on the strip (the front); the other is split across its ends.
    W, H = 320, 200
    tile = Image.new("RGB", (W, H), "#f6f1e4")
    d = ImageDraw.Draw(tile)
    # A warm band that swells behind the name, between two thin lines.
    pts = [(x, 62 - 12 * math.exp(-((x - W / 2) / 70) ** 2)) for x in range(0, W + 1, 8)]
    pts += [(x, 150 + 10 * math.exp(-((x - W / 2) / 70) ** 2)) for x in range(W, -1, -8)]
    d.polygon(pts, fill="#d8432a")
    d.rectangle((0, 12, W, 18), fill="#e9a927")
    d.rectangle((0, 182, W, 188), fill="#e9a927")
    centred(d, W / 2, 68, "RAMEN CUP", font("impact.ttf", 42), "#fff6dc", spacing=2)
    centred(d, W / 2, 122, "CHICKEN FLAVOR", font("arialbd.ttf", 13), "#fff6dc", spacing=2)
    centred(d, W / 2, 28, "READY IN 3 MINUTES", font("arialbd.ttf", 11), "#9a3a1e", spacing=1)
    for x0 in (8, W - 58):
        fine_print(d, x0, 84, 50, 5, 10, "#f0b9a6", rng)
    img = Image.new("RGB", (2 * W, H))
    img.paste(tile, (W // 2, 0))
    img.paste(tile.crop((W // 2, 0, W, H)), (0, 0))
    img.paste(tile.crop((0, 0, W // 2, H)), (W + W // 2, 0))
    return img


def wipes(rng):
    W, H = 640, 320
    img = Image.new("RGB", (W, H), "#f7f8f6")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 44), fill="#118a8f")
    d.rectangle((0, H - 30, W, H), fill="#118a8f")
    d.rectangle((0, 44, W, 52), fill="#9bd84b")
    # A round splash behind the name.
    d.ellipse((W / 2 - 150, 62, W / 2 + 150, 262), fill="#dff2ee")
    d.arc((W / 2 - 150, 62, W / 2 + 150, 262), 200, 340, fill="#118a8f", width=5)
    y = centred(d, W / 2, 96, "DISINFECTING", font("arialbd.ttf", 34), "#0c5f66", spacing=2)
    y = centred(d, W / 2, y + 2, "WIPES", font("impact.ttf", 66), "#0c5f66", spacing=6)
    centred(d, W / 2, y + 10, "FRESH SCENT", font("arialbd.ttf", 17), "#5a9a1f", spacing=4)
    centred(d, W / 2, 12, "KILLS 99.9% OF GERMS", font("arialbd.ttf", 17), "#ffffff", spacing=3)
    centred(d, W / 2, H - 25, "75 WET WIPES", font("arialbd.ttf", 16), "#ffffff", spacing=3)
    for x0 in (20, W - 140):
        d.text((x0, 70), "DIRECTIONS", font=font("arialbd.ttf", 12), fill="#0c5f66")
        fine_print(d, x0, 92, 120, 15, 11, "#8aa5a6", rng)
    return img


def leaves(d, W, H, rng, colours, count):
    """Loose leaf shapes, for the tissue box."""
    for _ in range(count):
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        a = rng.uniform(0, math.pi)
        length, width = rng.uniform(28, 60), rng.uniform(9, 18)
        pts = []
        for i in range(13):
            t = i / 12
            pts.append((t * length - length / 2, math.sin(t * math.pi) * width))
        for i in range(12, -1, -1):
            t = i / 12
            pts.append((t * length - length / 2, -math.sin(t * math.pi) * width))
        pts = [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
        d.polygon(pts, fill=rng.choice(colours))


def tissue_side(rng):
    W, H = 640, 240
    img = Image.new("RGB", (W, H), "#d3e1ea")
    d = ImageDraw.Draw(img)
    leaves(d, W, H, rng, ["#a9c6d8", "#8fb3cb", "#e6eef3", "#b9d2e0", "#7199b6"], 46)
    d.rounded_rectangle((W / 2 - 118, H / 2 - 40, W / 2 + 118, H / 2 + 40), 12, fill="#ffffff")
    y = centred(d, W / 2, H / 2 - 32, "SOFT TISSUES", font("georgiab.ttf", 26), "#3d6582", spacing=2)
    centred(d, W / 2, y + 8, "2-PLY  ·  160 COUNT", font("arialbd.ttf", 13), "#4f7590", spacing=2)
    return img


def tissue_top(rng):
    W, H = 512, 264
    img = Image.new("RGB", (W, H), "#d3e1ea")
    d = ImageDraw.Draw(img)
    leaves(d, W, H, rng, ["#a9c6d8", "#8fb3cb", "#e6eef3", "#b9d2e0", "#7199b6"], 40)
    # The opening: a white plastic film with a slit.
    d.ellipse((W / 2 - 150, H / 2 - 62, W / 2 + 150, H / 2 + 62), fill="#f4f6f7", outline="#aac0cf", width=3)
    d.ellipse((W / 2 - 118, H / 2 - 18, W / 2 + 118, H / 2 + 18), fill="#6f7d86")
    return img


def spray(rng):
    W, H = 128, 264
    img = Image.new("RGB", (W, H), "#15171a")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 40, W, 46), fill="#d4402f")
    d.rectangle((0, H - 44, W, H - 40), fill="#d4402f")
    # The words run up the can.
    strip = Image.new("RGB", (170, 70), "#15171a")
    ds = ImageDraw.Draw(strip)
    centred(ds, 85, 2, "BODY SPRAY", font("impact.ttf", 30), "#f2f2f0", spacing=2)
    centred(ds, 85, 42, "MIDNIGHT  ·  48H", font("arialbd.ttf", 12), "#d4402f", spacing=2)
    strip = strip.rotate(90, expand=True)
    img.paste(strip, (W // 2 - strip.width // 2, 50))
    return img


def bars(rng):
    W, H = 384, 512
    img = Image.new("RGB", (W, H), "#3f7d3a")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 64), fill="#2c5f2a")
    centred(d, W / 2, 20, "WHOLE GRAIN", font("arialbd.ttf", 20), "#f3e7bf", spacing=5)
    d.ellipse((30, 84, W - 30, 252), fill="#f6edd0")
    y = centred(d, W / 2, 104, "OAT &", font("georgiab.ttf", 40), "#7a4a16")
    y = centred(d, W / 2, y + 2, "HONEY", font("georgiab.ttf", 54), "#b9731a")
    centred(d, W / 2, 262, "CRUNCHY GRANOLA BARS", font("arialbd.ttf", 21), "#f6edd0", spacing=2)
    # Two bars, drawn as oat-speckled slabs.
    for k, (cx, cy, a) in enumerate(((150, 386, -14), (236, 410, 8))):
        slab = Image.new("RGBA", (230, 74), (0, 0, 0, 0))
        dsl = ImageDraw.Draw(slab)
        dsl.rounded_rectangle((2, 2, 227, 71), 10, fill="#c98a3a", outline="#8f5a1c", width=3)
        for _ in range(240):
            x, yy = rng.uniform(10, 220), rng.uniform(8, 66)
            r = rng.uniform(2, 5)
            dsl.ellipse((x - r, yy - r * 0.7, x + r, yy + r * 0.7), fill=rng.choice(["#e6bd6e", "#f0d595", "#b57726", "#dba955"]))
        slab = slab.rotate(a, expand=True, resample=Image.BICUBIC)
        img.paste(slab, (cx - slab.width // 2, cy - slab.height // 2), slab)
    d.ellipse((W - 108, 300, W - 18, 390), fill="#e9a927", outline="#f6edd0", width=3)
    centred(d, W - 63, 318, "12", font("impact.ttf", 34), "#2c5f2a")
    centred(d, W - 63, 356, "BARS", font("arialbd.ttf", 14), "#2c5f2a", spacing=1)
    centred(d, W / 2, H - 34, "NET WT 8.9 OZ (253 g)", font("arial.ttf", 13), "#d7e6c9", spacing=1)
    return img


def lotion(rng):
    W, H = 192, 288
    img = Image.new("RGB", (W, H), "#f1ece0")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 10), fill="#2f6b9a")
    d.rectangle((24, 58, W - 24, 61), fill="#2f6b9a")
    centred(d, W / 2, 26, "DAILY", font("arialbd.ttf", 19), "#2f6b9a", spacing=7)
    y = centred(d, W / 2, 74, "Moisturizing", font("georgiai.ttf", 28), "#1f3f5c")
    y = centred(d, W / 2, y + 2, "LOTION", font("arialbd.ttf", 34), "#1f3f5c", spacing=4)
    centred(d, W / 2, y + 16, "for dry skin", font("georgiai.ttf", 17), "#5b7890")
    d.rounded_rectangle((26, 206, W - 26, 236), 14, fill="#2f6b9a")
    centred(d, W / 2, 212, "FRAGRANCE FREE", font("arialbd.ttf", 11), "#ffffff", spacing=1)
    centred(d, W / 2, H - 28, "16 FL OZ (473 mL)", font("arial.ttf", 12), "#5b7890")
    return img


def deo(rng):
    W, H = 192, 288
    img = Image.new("RGB", (W, H), "#26364c")       # the stick's own colour, so the label has no visible edge
    d = ImageDraw.Draw(img)
    pts = [(0, 96), (W, 56), (W, 84), (0, 124)]
    d.polygon(pts, fill="#3fb6d8")
    centred(d, W / 2, 18, "SPORT", font("impact.ttf", 40), "#f2f4f6", spacing=4)
    y = centred(d, W / 2, 138, "DEODORANT", font("arialbd.ttf", 22), "#f2f4f6", spacing=2)
    centred(d, W / 2, y + 12, "COOL FRESH", font("arialbd.ttf", 15), "#3fb6d8", spacing=3)
    d.rounded_rectangle((58, 214, W - 58, 246), 6, outline="#f2f4f6", width=2)
    centred(d, W / 2, 220, "48H", font("arialbd.ttf", 18), "#f2f4f6", spacing=2)
    centred(d, W / 2, H - 26, "NET WT 2.7 OZ", font("arial.ttf", 11), "#9fb0c4")
    return img


def shampoo(rng):
    W, H = 192, 224
    img = Image.new("RGB", (W, H), "#f4f4ef")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 34), fill="#1f6e52")
    centred(d, W / 2, 8, "2 IN 1", font("impact.ttf", 20), "#f4f4ef", spacing=3)
    y = centred(d, W / 2, 50, "SHAMPOO", font("arialbd.ttf", 26), "#1f6e52", spacing=1)
    y = centred(d, W / 2, y + 4, "+ CONDITIONER", font("arialbd.ttf", 16), "#1f6e52", spacing=1)
    d.ellipse((W / 2 - 26, 122, W / 2 + 26, 174), fill="#9ed36a")
    centred(d, W / 2, 138, "MINT", font("arialbd.ttf", 15), "#1f6e52")
    centred(d, W / 2, H - 30, "13.5 FL OZ", font("arial.ttf", 12), "#6b8b7e")
    return img


def wash(rng):
    W, H = 192, 224
    img = Image.new("RGB", (W, H), "#2a64b0")
    d = ImageDraw.Draw(img)
    for k in range(3):
        y0 = 150 + k * 18
        pts = [(x, y0 + 7 * math.sin(x / 15 + k)) for x in range(0, W + 1, 4)]
        d.line(pts, fill="#7fc1ee", width=4)
    y = centred(d, W / 2, 22, "BODY", font("impact.ttf", 44), "#ffffff", spacing=3)
    y = centred(d, W / 2, y + 2, "WASH", font("impact.ttf", 44), "#ffffff", spacing=3)
    centred(d, W / 2, y + 8, "OCEAN MINT", font("arialbd.ttf", 14), "#bfe2f8", spacing=3)
    centred(d, W / 2, H - 22, "18 FL OZ", font("arial.ttf", 11), "#bfe2f8")
    return img


# ---- see-through lettering --------------------------------------------------------
def two_lines(top, bottom, colour, face="arialbd.ttf", size=17, spacing=4, rule=True):
    W, H = DECAL_CELL
    img = Image.new("RGBA", (W, H), colour + (0,))
    d = ImageDraw.Draw(img)
    y = centred(d, W / 2, 26, top, font(face, size), colour + (255,), spacing=spacing)
    if rule:
        d.line((W / 2 - 34, y + 12, W / 2 + 34, y + 12), fill=colour + (255,), width=2)
    centred(d, W / 2, y + 24, bottom, font(face, size - 1), colour + (255,), spacing=spacing - 1)
    return img


def clay():
    W, H = DECAL_CELL
    img = Image.new("RGBA", (W, H), (201, 166, 112, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 14, W, H - 14), fill=(201, 166, 112, 255))
    d.rectangle((0, 20, W, 22), fill=(40, 32, 22, 255))
    d.rectangle((0, H - 23, W, H - 21), fill=(40, 32, 22, 255))
    y = centred(d, W / 2, 30, "MATTE CLAY", font("impact.ttf", 34), (40, 32, 22, 255), spacing=3)
    centred(d, W / 2, y + 6, "STRONG HOLD  ·  85 g", font("arialbd.ttf", 13), (40, 32, 22, 255), spacing=2)
    return img


def handwriting(lines, colour, size=30):
    W, H = DECAL_CELL
    img = Image.new("RGBA", (W, H), colour + (0,))
    d = ImageDraw.Draw(img)
    f = font("segoepr.ttf", size)
    y = (H - len(lines) * size * 1.25) / 2 - 4
    for line in lines:
        centred(d, W / 2, y, line, f, colour + (255,))
        y += size * 1.25
    return img


def charger(rng):
    W, H = DECAL_CELL
    img = Image.new("RGBA", (W, H), (150, 150, 150, 0))
    d = ImageDraw.Draw(img)
    centred(d, W / 2, 16, "20W USB-C POWER ADAPTER", font("arial.ttf", 13), (150, 150, 150, 255), spacing=1)
    fine_print(d, 40, 44, 176, 5, 12, (165, 165, 165, 255), rng)
    return img


def main():
    rng = random.Random(7)
    sheet = Image.new("RGB", (1024, 1024), "#808080")
    makers = dict(noodle=noodle, wipes=wipes, tissue_side=tissue_side, tissue_top=tissue_top, spray=spray, bars=bars,
                  lotion=lotion, deo=deo, shampoo=shampoo, wash=wash)
    for name, rect in PRINTS.items():
        img = makers[name](rng)
        assert img.size == (rect[2] - rect[0], rect[3] - rect[1]), name
        sheet.paste(img, rect[:2])
    sheet.save(os.path.join(OUT, "shelf_a_prints.png"))
    print("wrote shelf_a_prints.png", sheet.size)

    cw, ch = DECAL_CELL
    decals = Image.new("RGBA", (cw * 4, ch * 4), (255, 255, 255, 0))
    made = {
        "edt_white": two_lines("EAU DE TOILETTE", "100 ml", (238, 240, 244)),
        "edp_silver": two_lines("EAU DE PARFUM", "100 ml", (206, 210, 216)),
        "edt_black": two_lines("EAU DE TOILETTE", "POUR HOMME", (34, 36, 40)),
        "edt_gold": two_lines("EAU DE TOILETTE", "100 ml", (224, 196, 128)),
        "homme_grey": two_lines("POUR HOMME", "EAU DE TOILETTE", (70, 78, 88)),
        "edt_small": two_lines("EAU DE TOILETTE", "100 ml", (226, 228, 232), rule=False),
        "clay": clay(),
        "bin": handwriting(["cables + misc"], (52, 56, 70), 30),
        "note": handwriting(["pset 6 due fri!", "call mom"], (40, 52, 110), 26),
        "charger": charger(rng),
    }
    for i, name in enumerate(DECALS):
        decals.paste(made[name], ((i % 4) * cw, (i // 4) * ch))
    decals.save(os.path.join(OUT, "shelf_a_decals.png"))
    print("wrote shelf_a_decals.png", decals.size)


if __name__ == "__main__":
    main()
