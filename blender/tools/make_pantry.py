"""
Draw the printed faces used by blender/parts/pantry.py: tea cartons, a tea
tin's label, a tea-bag sachet and three coffee-bag labels.

  python blender/tools/make_pantry.py      (needs Pillow)

Writes one sheet, blender/textures/pantry_atlas.png, with every design on it.
REGIONS says where each one sits; blender/parts/pantry.py has the same table,
so change both together. Every design is made up: no real brand names or logos.

Each design is drawn in millimetres at twice the final size and scaled down,
which smooths the edges of the shapes.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "blender", "textures")
FONTS = "/mnt/c/Windows/Fonts" if os.path.isdir("/mnt/c/Windows/Fonts") else "C:/Windows/Fonts"

PX = 6                   # pixels per millimetre on the sheet
S = PX * 2               # pixels per millimetre while drawing
SHEET = (2048, 1776)
GUTTER = 8               # each design's edge colours are spread this far around it

# name: (left, top, width, height) in sheet pixels. Sizes are millimetres x PX.
REGIONS = {
    "green_front": (16, 16, 750, 450),       # carton fronts, 125 x 75 mm
    "cham_front": (782, 16, 750, 450),
    "earl_front": (16, 482, 750, 450),
    "mint_front": (782, 482, 750, 450),
    "green_top": (16, 948, 750, 390),        # carton lid, 125 x 65 mm
    "inside": (782, 948, 750, 390),          # looking down into the open carton
    "tin": (16, 1354, 900, 396),             # tea tin label, 150 x 66 mm
    "sachet": (932, 1354, 360, 396),         # tea-bag envelope, 60 x 66 mm
    "espresso": (1548, 16, 432, 600),        # print on the black pouch, 72 x 100 mm
    "house": (1548, 632, 396, 456),          # label on the kraft bag, 66 x 76 mm
    "origin": (1548, 1104, 396, 456),        # label on the navy bag, 66 x 76 mm
}

LOREM = ("lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore "
         "magna aliqua ut enim ad minim veniam quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo").split()


# ---- drawing helpers (all lengths in millimetres) ----------------------------

def canvas(name, bg):
    _, _, w, h = REGIONS[name]
    img = Image.new("RGB", (w * 2, h * 2), bg)
    return img, ImageDraw.Draw(img), w / PX, h / PX


def font(name, mm):
    return ImageFont.truetype(os.path.join(FONTS, name), max(6, int(round(mm * S))))


def text(d, x, y, s, f, fill, align="c", track=0.0):
    """Text with its baseline at y. `align` is 'l', 'c' or 'r' about x; `track` adds space between letters."""
    gap = track * S
    widths = [d.textlength(ch, font=f) for ch in s]
    total = sum(widths) + gap * (len(s) - 1)
    px = x * S - (total / 2 if align == "c" else total if align == "r" else 0)
    if not track:
        d.text((px, y * S), s, font=f, fill=fill, anchor="ls")
        return total / S
    for ch, w in zip(s, widths):
        d.text((px, y * S), ch, font=f, fill=fill, anchor="ls")
        px += w + gap
    return total / S


def rect(d, x0, y0, x1, y1, fill=None, outline=None, width=0.0, radius=0.0):
    box = (x0 * S, y0 * S, x1 * S, y1 * S)
    w = max(1, int(round(width * S))) if outline else 0
    if radius:
        d.rounded_rectangle(box, radius=radius * S, fill=fill, outline=outline, width=w)
    else:
        d.rectangle(box, fill=fill, outline=outline, width=w)


def disc(d, cx, cy, r, fill=None, outline=None, width=0.0, ry=None):
    ry = r if ry is None else ry
    w = max(1, int(round(width * S))) if outline else 0
    d.ellipse(((cx - r) * S, (cy - ry) * S, (cx + r) * S, (cy + ry) * S), fill=fill, outline=outline, width=w)


def line(d, pts, fill, width):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, int(round(width * S))), joint="curve")


def poly(d, pts, fill):
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill)


def turned(pts, cx, cy, angle):
    """Points given about the origin, turned `angle` degrees (clockwise on the page) and moved to (cx, cy)."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


def leaf(d, cx, cy, length, width, angle, fill, vein=None):
    """A pointed leaf with its stalk end at (cx, cy), growing along `angle`."""
    n = 14
    top = [(length * i / n, -width / 2 * math.sin(math.pi * i / n) ** 0.8) for i in range(n + 1)]
    pts = top + [(x, -y) for x, y in reversed(top)]
    poly(d, turned(pts, cx, cy, angle), fill)
    if vein:
        line(d, turned([(0, 0), (length * 0.92, 0)], cx, cy, angle), vein, width * 0.06)


def daisy(d, cx, cy, r, turn=0.0, petal="#ffffff", eye="#e8a21c", petals=13):
    for i in range(petals):
        a = turn + 360 * i / petals
        pts = [(r * 0.28 + r * 0.72 * t / 8, r * 0.13 * math.sin(math.pi * t / 8) ** 0.6) for t in range(9)]
        pts += [(x, -y) for x, y in reversed(pts)]
        poly(d, turned(pts, cx, cy, a), petal)
    disc(d, cx, cy, r * 0.33, fill=eye)
    disc(d, cx - r * 0.07, cy - r * 0.07, r * 0.16, fill="#f3bd3a")


def bean(d, cx, cy, r, angle, fill, slit):
    """A coffee bean: an oval with a curved slit."""
    n = 28
    pts = [(r * math.cos(2 * math.pi * i / n), r * 0.68 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    poly(d, turned(pts, cx, cy, angle), fill)
    curve = [(-r * 0.86 + 1.72 * r * i / 12, r * 0.16 * math.sin(2 * math.pi * i / 12)) for i in range(13)]
    line(d, turned(curve, cx, cy, angle), slit, r * 0.13)


def greek(d, x, y, w, lines, f, fill, rng, gap, align="l"):
    """A block of small filler print: `lines` lines within width `w`, first baseline at y."""
    for _ in range(lines):
        s = ""
        while True:
            word = rng.choice(LOREM)
            if d.textlength((s + " " + word).strip(), font=f) > w * S:
                break
            s = (s + " " + word).strip()
        text(d, x + (w / 2 if align == "c" else 0), y, s, f, fill, align)
        y += gap
    return y


def barcode(d, x, y, w, h, rng):
    rect(d, x - 0.8, y - 0.8, x + w + 0.8, y + h + 0.8, fill="#ffffff")
    cx = x
    while cx < x + w:
        bar = rng.choice([0.25, 0.25, 0.5, 0.75])
        rect(d, cx, y, min(cx + bar, x + w), y + h, fill="#111111")
        cx += bar + rng.choice([0.25, 0.25, 0.5])


def speckle(img, rng, amount, dark=14, light=10):
    """Faint paper grain, so a flat field does not look like plastic."""
    px = img.load()
    for _ in range(amount):
        x, y = rng.randrange(img.width), rng.randrange(img.height)
        r, g, b = px[x, y]
        k = rng.choice([-dark, light])
        px[x, y] = (max(0, min(255, r + k)), max(0, min(255, g + k)), max(0, min(255, b + k)))


# ---- tea cartons (125 x 75 mm fronts) ----------------------------------------

def carton_band(d, w, h, band, ink, count="20 TEA BAGS", weight="NET WT 1.4 OZ (40 g)"):
    """The strip along the bottom of every carton front."""
    rect(d, 0, h - 11, w, h, fill=band)
    text(d, 6, h - 3.6, count, font("GILB____.TTF", 5.0), ink, "l", 0.35)
    text(d, w - 6, h - 3.9, weight, font("GIL_____.TTF", 3.4), ink, "r", 0.15)


def green_front():
    img, d, w, h = canvas("green_front", "#5c9440")
    rng = random.Random(3)
    # A lighter sweep of colour behind the leaves on the right.
    disc(d, 108, 30, 46, fill="#6ea64a", ry=52)
    disc(d, 116, 24, 30, fill="#82b957", ry=36)
    # Tea sprig: a stem with leaves in two greens.
    stem = [(122, 66), (112, 50), (104, 36), (99, 22), (97, 10)]
    line(d, stem, "#2f5a22", 0.9)
    for (x, y), a, ln, col in (((112, 50), -160, 19, "#2f6b27"), ((112, 50), -20, 15, "#3d7d2d"), ((104, 36), -150, 21, "#37752a"),
                                ((104, 36), -35, 16, "#2f6b27"), ((99, 22), -140, 17, "#3d7d2d"), ((99, 22), -50, 14, "#37752a"),
                                ((97, 10), -95, 12, "#4a8f34")):
        leaf(d, x, y, ln, ln * 0.42, a, col, vein="#a6cf78")
    # Cream panel with the name.
    rect(d, 7, 9, 84, 57, fill="#f6f1dc", radius=4)
    rect(d, 9, 11, 82, 55, outline="#5c9440", width=0.45, radius=3)
    text(d, 45.5, 20, "PURE  &  SIMPLE", font("GIL_____.TTF", 3.6), "#5c9440", "c", 0.7)
    text(d, 45.5, 36.5, "GREEN", font("georgiab.ttf", 16.5), "#24511d", "c", 0.8)
    text(d, 45.5, 48, "TEA", font("georgiab.ttf", 11), "#24511d", "c", 4.0)
    line(d, [(14, 44.5), (24, 44.5)], "#5c9440", 0.5)
    line(d, [(67, 44.5), (77, 44.5)], "#5c9440", 0.5)
    text(d, 45.5, 53, "smooth, grassy, lightly sweet", font("georgiai.ttf", 3.4), "#5a6b3a", "c")
    carton_band(d, w, h, "#24511d", "#f6f1dc")
    # Round seal of our own: a leaf in a ring.
    disc(d, 14, 8, 5.2, fill="#24511d")
    disc(d, 14, 8, 4.4, outline="#f6f1dc", width=0.3)
    leaf(d, 11.4, 9.8, 6.4, 3.0, -38, "#f6f1dc")
    speckle(img, rng, 9000, 8, 6)
    return img


def cham_front():
    img, d, w, h = canvas("cham_front", "#efc84e")
    rng = random.Random(5)
    disc(d, 104, 34, 44, fill="#f4d468", ry=48)
    for x, y, r, t in ((100, 24, 15, 8), (115, 47, 11.5, 20), (88, 48, 9, 3), (119, 14, 7.5, 14), (79, 12, 6, 0)):
        daisy(d, x, y, r, t)
    for x, y, a in ((97, 56, -70), (108, 60, -110), (122, 30, 170)):
        leaf(d, x, y, 9, 2.6, a, "#6f9a3c")
    rect(d, 7, 12, 72, 55, fill="#fffaf0", radius=2.5)
    rect(d, 7, 12, 72, 20.5, fill="#7a4a1c", radius=2.5)
    rect(d, 7, 17, 72, 20.5, fill="#7a4a1c")
    text(d, 39.5, 18.4, "HERBAL TEA", font("GILB____.TTF", 4.2), "#fffaf0", "c", 0.9)
    text(d, 39.5, 35.5, "CHAMOMILE", font("BOD_B.TTF", 9.8), "#6a3d12", "c", 0.2)
    line(d, [(14, 39.5), (65, 39.5)], "#e0a92e", 0.5)
    text(d, 39.5, 45.5, "CAFFEINE FREE", font("GILB____.TTF", 4.0), "#b07a12", "c", 0.8)
    text(d, 39.5, 51.5, "calming, floral, honey-sweet", font("georgiai.ttf", 3.3), "#7a6a4c", "c")
    carton_band(d, w, h, "#7a4a1c", "#fff4d6", weight="NET WT 1.0 OZ (28 g)")
    speckle(img, rng, 9000, 8, 6)
    return img


def earl_front():
    img, d, w, h = canvas("earl_front", "#45547f")
    rng = random.Random(7)
    # Fine diagonal pinstripes.
    for i in range(-20, 60):
        line(d, [(i * 4, 0), (i * 4 + h, h)], "#4c5c8a", 0.5)
    # A bergamot with two leaves, right of the panel.
    disc(d, 106, 36, 14.5, fill="#d9b13c")
    disc(d, 102, 31, 9, fill="#e6c456")
    disc(d, 106, 36, 14.5, outline="#a8842a", width=0.5)
    disc(d, 106, 22.5, 1.5, fill="#6b5a22")
    leaf(d, 106, 22, 15, 6.5, -28, "#3f7a3a", vein="#9cc48a")
    leaf(d, 106, 22, 11, 5, -150, "#4c8a46", vein="#9cc48a")
    rect(d, 7, 9, 84, 57, fill="#f4efe2")
    rect(d, 8.6, 10.6, 82.4, 55.4, outline="#45547f", width=0.35)
    rect(d, 9.8, 11.8, 81.2, 54.2, outline="#b99a4a", width=0.35)
    text(d, 45.5, 21, "CLASSIC  BLACK  TEA", font("GIL_____.TTF", 3.5), "#45547f", "c", 0.6)
    text(d, 45.5, 38.5, "EARL GREY", font("BOD_B.TTF", 11.6), "#27325a", "c", 0.25)
    line(d, [(18, 43), (73, 43)], "#b99a4a", 0.45)
    text(d, 45.5, 49.5, "WITH OIL OF BERGAMOT", font("GILB____.TTF", 3.5), "#8a6f2a", "c", 0.6)
    carton_band(d, w, h, "#27325a", "#f4efe2", weight="NET WT 1.4 OZ (40 g)")
    speckle(img, rng, 9000, 8, 6)
    return img


def mint_front():
    img, d, w, h = canvas("mint_front", "#2f9c8a")
    rng = random.Random(9)
    for i in range(-10, 30):
        poly(d, [(i * 9, 0), (i * 9 + 4.5, 0), (i * 9 + 4.5 + h * 0.5, h), (i * 9 + h * 0.5, h)], "#38a896")
    for (x, y), a, ln in (((104, 40), -120, 24), ((104, 40), -60, 20), ((104, 40), -170, 16), ((104, 40), -15, 14)):
        leaf(d, x, y, ln, ln * 0.5, a, "#1f6e5c", vein="#8fd6c4")
    line(d, [(104, 40), (108, 60)], "#1f6e5c", 1.0)
    rect(d, 7, 12, 78, 55, fill="#ffffff", radius=6)
    text(d, 42.5, 22, "HERBAL TEA", font("GILB____.TTF", 4.0), "#2f9c8a", "c", 0.9)
    text(d, 42.5, 37.5, "PEPPERMINT", font("GILB____.TTF", 9.4), "#14524a", "c", 0.15)
    text(d, 42.5, 46, "CAFFEINE FREE", font("GILB____.TTF", 3.8), "#c2412d", "c", 0.8)
    text(d, 42.5, 51.5, "cool, bright, refreshing", font("georgiai.ttf", 3.3), "#5a7a72", "c")
    carton_band(d, w, h, "#14524a", "#ffffff", weight="NET WT 1.1 OZ (32 g)")
    speckle(img, rng, 9000, 8, 6)
    return img


def green_top():
    img, d, w, h = canvas("green_top", "#5c9440")
    rng = random.Random(11)
    rect(d, 0, 0, w, 9, fill="#24511d")
    text(d, 6, 6.4, "GREEN TEA", font("georgiab.ttf", 5.2), "#f6f1dc", "l", 0.5)
    text(d, w - 6, 6.2, "20 TEA BAGS", font("GILB____.TTF", 3.8), "#f6f1dc", "r", 0.5)
    text(d, 8, 19, "HOW TO BREW", font("GILB____.TTF", 4.0), "#f6f1dc", "l", 0.6)
    f = font("GIL_____.TTF", 3.2)
    for i, s in enumerate(("1  Heat fresh water to just under a boil, 175 °F.", "2  Pour over one tea bag.", "3  Steep 2 to 3 minutes. Enjoy.")):
        text(d, 8, 26 + i * 5, s, f, "#eef3df", "l")
    greek(d, 8, 45, 62, 3, font("GIL_____.TTF", 2.4), "#cfe0b4", rng, 3.4)
    # Cup seen from above with a leaf beside it.
    disc(d, 100, 34, 14, fill="#f6f1dc")
    disc(d, 100, 34, 11.5, fill="#c9b35a")
    disc(d, 97, 31, 6, fill="#d6c26e")
    disc(d, 117, 34, 4.2, outline="#f6f1dc", width=1.6)
    leaf(d, 80, 52, 12, 4.8, -30, "#2f6b27", vein="#a6cf78")
    # Thumb cut at the front edge, where the lid lifts.
    disc(d, w / 2, h + 1.0, 8, fill="#467a30", ry=5)
    text(d, w / 2, h - 6.2, "LIFT HERE", font("GILB____.TTF", 2.6), "#f6f1dc", "c", 0.5)
    speckle(img, rng, 8000, 8, 6)
    return img


def inside():
    """Looking down into the open carton: two rows of tea-bag envelopes on edge."""
    img, d, w, h = canvas("inside", "#4a3f30")
    rng = random.Random(13)
    rect(d, 0, 0, w, h, outline="#b7a98c", width=1.0)
    rect(d, 1, 1, w - 1, h - 1, outline="#8f8268", width=0.8)
    for row, x0 in enumerate((3.0, 64.0)):
        y = 4.0
        while y < h - 5:
            t = rng.uniform(1.6, 2.4)
            lean = rng.uniform(-0.5, 0.5)
            shade = rng.choice(["#e9f0dd", "#dfe9cf", "#f3f6ea", "#d3e0c0"])
            poly(d, [(x0, y), (x0 + 58, y + lean), (x0 + 58, y + lean + t), (x0, y + t)], shade)
            rect(d, x0 + 18, y + 0.3, x0 + 40, y + t - 0.3, fill="#5c9440")
            y += t + rng.uniform(0.5, 1.1)
    return img


def sachet():
    img, d, w, h = canvas("sachet", "#f1f4e6")
    rng = random.Random(15)
    # Crimped seals along the top and bottom.
    for y0 in (0.0, h - 5.0):
        rect(d, 0, y0, w, y0 + 5.0, fill="#e2e8d2")
        for i in range(int(w / 1.2) + 1):
            line(d, [(i * 1.2, y0 + 0.4), (i * 1.2, y0 + 4.6)], "#cdd6b8", 0.35)
    rect(d, 0, 5.0, w, 19, fill="#5c9440")
    text(d, w / 2, 14.6, "GREEN TEA", font("georgiab.ttf", 6.4), "#f6f1dc", "c", 0.5)
    for a, ln, col in ((-150, 17, "#2f6b27"), (-30, 17, "#3d7d2d"), (-90, 15, "#4a8f34")):
        leaf(d, w / 2, 46, ln, ln * 0.42, a, col, vein="#a6cf78")
    text(d, w / 2, 53.5, "ONE TEA BAG", font("GILB____.TTF", 3.2), "#24511d", "c", 0.6)
    text(d, w / 2, 58.5, "steep 2 to 3 minutes", font("georgiai.ttf", 2.8), "#5a6b3a", "c")
    speckle(img, rng, 5000, 8, 5)
    return img


# ---- the tea tin's label (150 x 66 mm, front panel in the middle) -------------

def tin():
    img, d, w, h = canvas("tin", "#f0e4c4")
    rng = random.Random(17)
    gold, red = "#b08a32", "#7a1c22"
    rect(d, 0, 0, w, 3.2, fill=red)
    rect(d, 0, h - 3.2, w, h, fill=red)
    rect(d, 0, 4.0, w, 4.6, fill=gold)
    rect(d, 0, h - 4.6, w, h - 4.0, fill=gold)
    cx = w / 2
    # Front panel: a teapot of our own over the name.
    rect(d, cx - 36, 7, cx + 36, h - 7, outline=gold, width=0.4)
    rect(d, cx - 34.8, 8.2, cx + 34.8, h - 8.2, outline=red, width=0.3)
    py = 19.5
    disc(d, cx, py, 9.2, fill=red, ry=6.6)                                  # body
    poly(d, [(cx + 7.5, py + 2.5), (cx + 15.5, py - 5.5), (cx + 17, py - 4.4), (cx + 11, py + 4.4), (cx + 7, py + 4.5)], red)   # spout
    disc(d, cx - 10.2, py - 0.3, 4.4, outline=red, width=1.3, ry=4.8)       # handle
    rect(d, cx - 5.6, py - 7.8, cx + 5.6, py - 6.2, fill=red, radius=0.7)   # lid
    disc(d, cx, py - 9.0, 1.4, fill=red)
    rect(d, cx - 6.4, py + 5.6, cx + 6.4, py + 6.9, fill=red, radius=0.5)   # foot
    disc(d, cx - 3.2, py - 2.2, 2.6, fill="#93343a", ry=1.6)                # shine
    for dx in (17.2, 19.4):
        line(d, [(cx + dx, py - 7.0), (cx + dx + 0.9, py - 8.4), (cx + dx + 0.1, py - 9.6)], gold, 0.45)   # steam
    text(d, cx, 39.5, "ENGLISH", font("BOD_B.TTF", 9.4), red, "c", 0.9)
    text(d, cx, 48.5, "BREAKFAST", font("BOD_B.TTF", 8.2), red, "c", 0.55)
    line(d, [(cx - 26, 51), (cx - 4, 51)], gold, 0.4)
    line(d, [(cx + 4, 51), (cx + 26, 51)], gold, 0.4)
    poly(d, [(cx, 49.7), (cx + 1.5, 51), (cx, 52.3), (cx - 1.5, 51)], gold)
    text(d, cx, 56.6, "LOOSE LEAF BLACK TEA", font("GILB____.TTF", 3.3), "#3a2a20", "c", 0.7)
    # Side panels.
    f_h, f_s = font("GILB____.TTF", 3.2), font("GIL_____.TTF", 2.8)
    text(d, 20, 15, "TO BREW", f_h, red, "c", 0.6)
    for i, s in enumerate(("1 teaspoon per cup", "boiling water, 212 °F", "steep 4 minutes", "milk or lemon to taste")):
        text(d, 20, 21.5 + i * 4.6, s, f_s, "#3a2a20", "c")
    line(d, [(8, 41.5), (32, 41.5)], gold, 0.35)
    text(d, 20, 47.5, "NET WT 3.5 OZ", f_h, red, "c", 0.4)
    text(d, 20, 52.5, "(100 g)", f_s, "#3a2a20", "c")
    text(d, w - 20, 15, "A BRISK BLEND", f_h, red, "c", 0.5)
    greek(d, w - 33, 21.5, 26, 5, f_s, "#3a2a20", rng, 4.4, "c")
    barcode(d, w - 31, 45, 22, 9, rng)
    speckle(img, rng, 12000, 8, 5)
    return img


# ---- coffee ------------------------------------------------------------------

BAG_BLACK = "#161617"    # the same colour as the black pouch in pantry.py, so the print's edges vanish


def espresso():
    """Printed straight onto the matte black pouch: cream and copper ink."""
    img, d, w, h = canvas("espresso", BAG_BLACK)
    cream, copper = "#efe2c4", "#d2763a"
    cx = w / 2
    # Emblem: a bean in a ring of rays.
    ey = 15.5
    for i in range(32):
        a = 2 * math.pi * i / 32
        r0, r1 = 11.6, (13.4 if i % 2 else 14.4)
        line(d, [(cx + r0 * math.cos(a), ey + r0 * math.sin(a)), (cx + r1 * math.cos(a), ey + r1 * math.sin(a))], copper, 0.45)
    disc(d, cx, ey, 10.6, outline=cream, width=0.55)
    bean(d, cx, ey, 7.0, -55, cream, BAG_BLACK)
    text(d, cx, 44.5, "ESPRESSO", font("GILLUBCD.TTF", 12.6), cream, "c", 0.45)
    text(d, cx, 53.0, "BLEND", font("GILB____.TTF", 6.4), copper, "c", 4.2)
    rect(d, 6, 56.6, w - 6, 64.2, fill=copper)
    text(d, cx, 62.1, "DARK ROAST  ·  WHOLE BEAN", font("GILB____.TTF", 3.1), BAG_BLACK, "c", 0.25)
    # Roast meter: five dots, all filled.
    text(d, 8, 71.6, "ROAST", font("GILB____.TTF", 3.0), cream, "l", 0.5)
    for i in range(5):
        disc(d, 25.5 + i * 5.4, 70.5, 1.9, fill=copper if i < 5 else None, outline=cream, width=0.35)
    text(d, w - 8, 71.6, "BOLD", font("GILB____.TTF", 3.0), cream, "r", 0.5)
    line(d, [(8, 75.5), (w - 8, 75.5)], cream, 0.25)
    text(d, cx, 80.8, "TASTING NOTES", font("GILB____.TTF", 2.8), copper, "c", 0.6)
    text(d, cx, 85.8, "dark chocolate · toasted walnut · molasses", font("georgiai.ttf", 3.0), cream, "c")
    line(d, [(8, 88.8), (w - 8, 88.8)], cream, 0.25)
    text(d, cx, 95.2, "NET WT 12 OZ (340 g)", font("GILB____.TTF", 3.6), cream, "c", 0.5)
    return img


def house():
    """Paper label stuck on the kraft bag."""
    img, d, w, h = canvas("house", "#f4eddc")
    rng = random.Random(21)
    rust, ink = "#c2582c", "#2c2320"
    rect(d, 1.6, 1.6, w - 1.6, h - 1.6, outline=ink, width=0.45)
    rect(d, 1.6, 1.6, w - 1.6, 11.5, fill=rust)
    text(d, w / 2, 8.6, "MEDIUM ROAST", font("GILB____.TTF", 5.4), "#fff4e0", "c", 0.9)
    # Sunrise over two hills.
    cx, cy = w / 2, 31.5
    for i in range(9):
        a = math.pi + math.pi * (i + 0.5) / 9
        line(d, [(cx + 8.6 * math.cos(a), cy + 8.6 * math.sin(a)), (cx + 12.2 * math.cos(a), cy + 12.2 * math.sin(a))], rust, 0.7)
    d.pieslice(((cx - 7) * S, (cy - 7) * S, (cx + 7) * S, (cy + 7) * S), 180, 360, fill="#e49a2e")
    poly(d, [(cx - 19, cy), (cx - 8, cy - 7.5), (cx - 1, cy - 2), (cx + 2, cy)], ink)
    poly(d, [(cx - 4, cy), (cx + 8.5, cy - 10), (cx + 20, cy)], "#4a3a32")
    poly(d, [(cx + 8.5, cy - 10), (cx + 5.8, cy - 7.8), (cx + 8.2, cy - 6.6), (cx + 10.2, cy - 8), (cx + 11.8, cy - 7.1)], "#f4eddc")
    line(d, [(cx - 22, cy + 0.3), (cx + 22, cy + 0.3)], ink, 0.6)
    text(d, w / 2, 46.5, "HOUSE", font("ROCKB.TTF", 11.6), ink, "c", 1.0)
    text(d, w / 2, 55.6, "BLEND", font("ROCKB.TTF", 8.2), ink, "c", 3.4)
    line(d, [(8, 58.8), (w - 8, 58.8)], rust, 0.5)
    text(d, w / 2, 64.0, "WHOLE BEAN  ·  12 OZ", font("GILB____.TTF", 3.9), rust, "c", 0.55)
    text(d, w / 2, 68.8, "caramel · almond · cocoa", font("georgiai.ttf", 3.1), ink, "c")
    text(d, w / 2, 72.6, "NET WT 12 OZ (340 g)", font("GIL_____.TTF", 2.3), "#6a5a50", "c", 0.3)
    speckle(img, rng, 6000, 8, 5)
    return img


def origin():
    """Paper label on the navy bag. Only its top shows over the shoes, so the name is up there."""
    img, d, w, h = canvas("origin", "#f2ead6")
    rng = random.Random(23)
    navy, cherry = "#1d2a4a", "#c0392b"
    rect(d, 0, 0, w, 9.5, fill="#e8b23a")
    text(d, w / 2, 7.0, "LIGHT ROAST", font("GILB____.TTF", 5.2), navy, "c", 1.0)
    text(d, w / 2, 21.5, "SINGLE", font("BOD_B.TTF", 11.4), navy, "c", 1.3)
    text(d, w / 2, 31.0, "ORIGIN", font("BOD_B.TTF", 11.4), navy, "c", 1.3)
    line(d, [(8, 34.2), (w - 8, 34.2)], navy, 0.4)
    text(d, w / 2, 39.4, "GROUND COFFEE  ·  12 OZ", font("GILB____.TTF", 3.5), cherry, "c", 0.5)
    # A coffee branch with cherries.
    line(d, [(10, 61), (24, 55), (40, 52.5), (56, 53)], "#5a4630", 0.8)
    for (x, y), a, ln in (((16, 58.5), -115, 12), ((26, 54.6), 70, 11), ((34, 53.2), -100, 13), ((44, 52.6), 65, 11), ((54, 53), -60, 12)):
        leaf(d, x, y, ln, ln * 0.4, a, "#3f7a3a", vein="#a6cf8a")
    for x, y in ((21, 58.6), (23.6, 60.2), (38.5, 55.6), (41.2, 56.6), (49, 50.2)):
        disc(d, x, y, 1.9, fill=cherry)
        disc(d, x - 0.5, y - 0.6, 0.6, fill="#e0675a")
    text(d, w / 2, 68.0, "blueberry · jasmine · honey", font("georgiai.ttf", 3.2), navy, "c")
    text(d, w / 2, 72.6, "NET WT 12 OZ (340 g)", font("GIL_____.TTF", 2.4), "#5a5a66", "c", 0.3)
    speckle(img, rng, 6000, 8, 5)
    return img


def main():
    sheet = Image.new("RGB", SHEET, "#808080")
    designs = dict(green_front=green_front, cham_front=cham_front, earl_front=earl_front, mint_front=mint_front,
                   green_top=green_top, inside=inside, tin=tin, sachet=sachet, espresso=espresso, house=house, origin=origin)
    for name, (x, y, w, h) in REGIONS.items():
        art = designs[name]().resize((w, h), Image.LANCZOS)
        # Spread the edge pixels into the gutter so neighbours never bleed in when the texture is shrunk.
        padded = Image.new("RGB", (w + 2 * GUTTER, h + 2 * GUTTER))
        padded.paste(art.resize((w + 2 * GUTTER, h + 2 * GUTTER), Image.NEAREST), (0, 0))
        padded.paste(art.crop((0, 0, 1, h)).resize((GUTTER, h)), (0, GUTTER))
        padded.paste(art.crop((w - 1, 0, w, h)).resize((GUTTER, h)), (w + GUTTER, GUTTER))
        padded.paste(art.crop((0, 0, w, 1)).resize((w, GUTTER)), (GUTTER, 0))
        padded.paste(art.crop((0, h - 1, w, h)).resize((w, GUTTER)), (GUTTER, h + GUTTER))
        padded.paste(art, (GUTTER, GUTTER))
        sheet.paste(padded, (x - GUTTER, y - GUTTER))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "pantry_atlas.png")
    sheet.save(path, optimize=True)
    print("wrote", path, sheet.size)


if __name__ == "__main__":
    main()
