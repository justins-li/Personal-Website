"""
Draw what is printed on the books on top of the bookshelf: every spine, the
front cover of the Multivariable Calculus textbook, and a page-edge texture.

  python blender/tools/make_spines.py      (needs Pillow and numpy)

Writes blender/textures/books_spine_<key>.png, books_cover_multivar.png and
books_pages.png. The titles are subject names and the authors are invented;
there are no publishers or logos. Keep BOOKS in step with ROW in
blender/parts/books.py (same keys, thickness and height in mm, cover colour).
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")
FONTS = "/mnt/c/Windows/Fonts" if os.path.isdir("/mnt/c/Windows/Fonts") else "C:/Windows/Fonts"
PX = 4      # pixels per millimetre
S = 2       # supersampling
U = PX * S  # one millimetre on the working canvas

TEAL = "#0e4552"    # the Multivariable Calculus book's cloth

# key, thickness mm, height mm, spine colour, ink, accent, title, font, emblem, course book (large title)
BOOKS = [
    ("ml", 31, 250, "#2b2f36", "#f1ede2", "#e07a3a", "MACHINE LEARNING", "bahnschrift.ttf", "net", False),
    ("linalg", 27, 228, "#6e1f24", "#f0e6cf", "#d9c79a", "LINEAR ALGEBRA", "arialbd.ttf", "grid", False),
    ("micro", 38, 236, "#c99a2e", "#1f1d1a", "#1f1d1a", "MICROECONOMICS", "georgiab.ttf", "bars", False),
    ("stat110", 38, 242, "#1d3f86", "#ffffff", "#6fb4f0", "STAT 110", "arialbd.ttf", "bell", True),
    ("chinesebx", 30, 236, "#6b1a1f", "#f6ecd6", "#e2bd6e", "CHINESE Bx", "georgiab.ttf", "hanzi", True),
    ("multivar", 40, 245, TEAL, "#f8f3e6", "#f4a73f", "MULTIVARIABLE CALCULUS", "georgiab.ttf", "contours", True),
    ("algorithms", 25, 212, "#24482f", "#efe7d0", "#d8b75a", "ALGORITHMS", "bahnschrift.ttf", "nodes", False),
    ("analysis", 30, 240, "#efe5cc", "#2a2a2e", "#9c2b2b", "REAL ANALYSIS", "timesbd.ttf", "circle", False),
    ("writing", 20, 222, "#4a6a8a", "#f3efe6", "#f3efe6", "ACADEMIC WRITING", "georgiab.ttf", "diamond", False),
]


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size))


def emblem(d, kind, cx, cy, r, ink, accent):
    """A small device near the foot of the spine, inside a circle of radius r."""
    if kind == "diamond":
        d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], outline=accent, width=3 * S)
        d.ellipse([cx - r * 0.25, cy - r * 0.25, cx + r * 0.25, cy + r * 0.25], fill=accent)
    elif kind == "grid":
        s = r * 0.8
        for i in range(3):
            for j in range(3):
                x, y = cx + (i - 1) * s * 0.8, cy + (j - 1) * s * 0.8
                d.rectangle([x - s * 0.25, y - s * 0.25, x + s * 0.25, y + s * 0.25], fill=accent if i == j else ink)
    elif kind == "circle":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=accent, width=3 * S)
        d.arc([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55], 200, 40, fill=ink, width=3 * S)
    elif kind == "nodes":
        pts = [(cx, cy - r), (cx - r * 0.8, cy + r * 0.1), (cx + r * 0.8, cy + r * 0.1), (cx, cy + r)]
        for a, b in ((0, 1), (0, 2), (1, 3), (2, 3), (1, 2)):
            d.line([pts[a], pts[b]], fill=ink, width=2 * S)
        for p in pts:
            d.ellipse([p[0] - r * 0.22, p[1] - r * 0.22, p[0] + r * 0.22, p[1] + r * 0.22], fill=accent)
    elif kind == "net":
        # three layers of dots, every dot joined to the next layer
        layers = [[(cx + (i - (n - 1) / 2) * r * 0.62, cy + (k - 1) * r * 0.85) for i in range(n)] for k, n in enumerate((2, 3, 2))]
        for a, b in zip(layers, layers[1:]):
            for p in a:
                for q in b:
                    d.line([p, q], fill=ink, width=S)
        for layer in layers:
            for p in layer:
                d.ellipse([p[0] - r * 0.17, p[1] - r * 0.17, p[0] + r * 0.17, p[1] + r * 0.17], fill=accent)
    elif kind == "bars":
        for i, hgt in enumerate((0.5, 0.9, 0.65, 1.2)):
            x = cx + (i - 1.5) * r * 0.5
            d.rectangle([x - r * 0.17, cy + r * 0.6 - hgt * r, x + r * 0.17, cy + r * 0.6], fill=ink)
    elif kind == "bell":
        # a bell curve over its axis
        pts = [(cx + t * r * 1.15, cy + r * 0.55 - 1.25 * r * math.exp(-(t * 2.3) ** 2)) for t in (k / 24 - 1 for k in range(49))]
        d.polygon(pts + [(cx + r * 1.15, cy + r * 0.55), (cx - r * 1.15, cy + r * 0.55)], fill=accent)
        d.line([(cx - r * 1.25, cy + r * 0.62), (cx + r * 1.25, cy + r * 0.62)], fill=ink, width=2 * S)
    elif kind == "contours":
        # level curves round a summit
        for k, (s, c) in enumerate(((1.0, accent), (0.68, accent), (0.38, ink))):
            dx = r * 0.12 * k
            d.ellipse([cx - r * 1.15 * s + dx, cy - r * 0.85 * s, cx + r * 1.15 * s + dx, cy + r * 0.85 * s], outline=c, width=3 * S)
    elif kind == "hanzi":
        # "Chinese language", upright, one character above the other
        f = font("msyhbd.ttc", r * 1.5)
        for k, ch in enumerate("中文"):
            box = d.textbbox((0, 0), ch, font=f)
            y = cy + (k - 0.5) * r * 1.75
            d.text((cx - (box[0] + box[2]) / 2, y - (box[1] + box[3]) / 2), ch, font=f, fill=accent)


def cloth(im, seed, amount=7):
    """Faint noise, so a printed surface is not a flat fill."""
    rng = np.random.default_rng(seed)
    a = np.asarray(im).astype(np.int16)
    a += rng.integers(-amount, amount + 1, size=a.shape[:2] + (1,), dtype=np.int16) * (rng.random(a.shape[:2] + (1,)) < 0.35)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def spine(i, book):
    key, t, h, cover, ink, accent, title, fontname, kind, course = book
    w, hh = t * U, h * U
    cover, ink, accent = rgb(cover), rgb(ink), rgb(accent)
    im = Image.new("RGB", (w, hh), cover)
    d = ImageDraw.Draw(im)
    # bands at head and tail
    for y0, y1 in ((12 * U, 14 * U), (16 * U, 16.8 * U), (hh - 14 * U, hh - 12 * U), (hh - 16.8 * U, hh - 16 * U)):
        d.rectangle([0, y0, w, y1], fill=accent)
    # emblem near the tail
    r = min(t * 0.3, 9) * U
    tall = r * 1.9 if kind == "hanzi" else r
    ey = hh - 24 * U - tall
    emblem(d, kind, w / 2, ey, r, ink, accent)
    # near the head: the authors on the book whose cover names them, otherwise a small volume mark
    top = 30 * U
    if key == "multivar":
        f = font("bahnschrift.ttf", 5.4 * U)
        for k, name in enumerate(("MARSH", "ANAND")):
            d.text((w / 2 - d.textlength(name, font=f) / 2, (21 + k * 6.6) * U), name, font=f, fill=accent)
        top = 40 * U
    else:
        d.rectangle([w / 2 - 3 * U, 22 * U, w / 2 + 3 * U, 22.8 * U], fill=ink)
    # title, reading from head to tail; the course books' titles are as large as the spine allows
    bottom = ey - tall - (7 if course else 10) * U
    room = bottom - top
    words = title.split(" ")
    lines = [title]
    if len(words) > 1 and t >= 40:
        lines = [words[0], " ".join(words[1:])]
    size = int(t * U * ((0.62 if course else 0.42) if len(lines) == 1 else (0.37 if course else 0.3)))
    while True:
        f = font(fontname, size)
        if max(d.textlength(line, font=f) for line in lines) <= room or size < 8:
            break
        size -= 2
    strip = Image.new("RGBA", (int(room), w), (0, 0, 0, 0))
    sd = ImageDraw.Draw(strip)
    asc, desc = f.getmetrics()
    lh = asc + desc * 0.4
    total = lh * len(lines)
    for k, line in enumerate(lines):
        tw = sd.textlength(line, font=f)
        sd.text(((room - tw) / 2, (w - total) / 2 + k * lh), line, font=f, fill=ink + (255,))
    strip = strip.transpose(Image.ROTATE_270)
    im.paste(strip, (0, int(top)), strip)
    im = cloth(im, i).resize((w // S, hh // S), Image.LANCZOS)
    name = f"books_spine_{key}.png"
    im.save(os.path.join(OUT, name), optimize=True)
    print("wrote", name, im.size)


# ---- the Multivariable Calculus front cover -------------------------------------
def heat(v):
    """0..1 -> a warm colour ramp: plum, magenta, orange, pale yellow."""
    stops = [(0.0, (62, 28, 92)), (0.3, (150, 40, 110)), (0.55, (226, 88, 72)), (0.8, (246, 160, 60)), (1.0, (252, 226, 140))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if v <= b:
            k = (v - a) / (b - a)
            return tuple(int(ca[i] + (cb[i] - ca[i]) * k) for i in range(3))
    return stops[-1][1]


def surface(x, y):
    """The function the cover illustrates: a summit, a hollow and a saddle between them."""
    return (1.05 * np.exp(-((x - 0.75) ** 2 + (y - 0.55) ** 2) / 0.55)
            - 0.75 * np.exp(-((x + 0.85) ** 2 + (y + 0.75) ** 2) / 0.6)
            + 0.45 * np.exp(-((x + 0.9) ** 2 + (y - 1.0) ** 2) / 0.4)
            + 0.07 * (x * x - y * y))


def cover_multivar():
    """
    The front board: the title, a surface z = f(x, y) drawn as a coloured mesh
    above its own contour map, and the authors. Drawn for a board 155 mm wide
    and 244 mm tall.
    """
    wmm, hmm = 155, 244
    w, h = wmm * U, hmm * U
    top_c, bot_c = np.array(rgb(TEAL)), np.array((9, 50, 61))
    grad = np.linspace(0, 1, h)[:, None, None]
    im = Image.fromarray((top_c * (1 - grad) + bot_c * grad).astype(np.uint8).repeat(w, axis=1))
    d = ImageDraw.Draw(im, "RGBA")
    cream, gold = rgb("#f8f3e6"), rgb("#f4a73f")
    left = 14 * U

    # a band of graph paper behind the figure
    g0, g1 = 88 * U, 206 * U
    for k in range(0, wmm + 1, 5):
        d.line([(k * U, g0), (k * U, g1)], fill=(255, 255, 255, 13), width=S)
    for k in range(88, 207, 5):
        d.line([(0, k * U), (w, k * U)], fill=(255, 255, 255, 13), width=S)

    # edition line and title
    f = font("bahnschrift.ttf", 5.2 * U)
    x = left
    for ch in "THIRD EDITION":
        d.text((x, 19 * U), ch, font=f, fill=gold)
        x += d.textlength(ch, font=f) + 1.1 * U
    size = 24 * U
    while d.textlength("Multivariable", font=font("georgiab.ttf", size)) > w - 2 * left:
        size -= 2
    f = font("georgiab.ttf", size)
    d.text((left - 0.02 * size, 28 * U), "Multivariable", font=f, fill=cream)
    d.text((left - 0.02 * size, 28 * U + size * 1.12), "Calculus", font=f, fill=cream)
    rule = 28 * U + size * 2.55
    d.rectangle([left, rule, left + 34 * U, rule + 1.1 * U], fill=gold)

    # the figure: axonometric view of the surface over the square [-2, 2] x [-2, 2]
    cx, cy = w * 0.5, 146 * U
    kx, ky, kz = 16.2 * U, 7.2 * U, 25 * U
    floor = -1.55

    def proj(px, py, pz):
        return (cx + (px - py) * kx, cy + (px + py) * ky - pz * kz)

    # contour map on the floor: filled cells, then level curves
    n = 64
    xs = np.linspace(-2, 2, n + 1)
    zz = surface(xs[:, None], xs[None, :])
    lo, hi = zz.min(), zz.max()
    order = sorted(((i, j) for i in range(n) for j in range(n)), key=lambda c: c[0] + c[1])
    for i, j in order:
        v = (zz[i:i + 2, j:j + 2].mean() - lo) / (hi - lo)
        c = heat(v)
        c = tuple(int(c[k] * 0.42 + bot_c[k] * 0.58) for k in range(3))
        quad = [proj(xs[a], xs[b], floor) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        d.polygon(quad, fill=c)
    for level in np.linspace(lo, hi, 13)[1:-1]:
        c = heat((level - lo) / (hi - lo)) + (235,)
        for i in range(n):
            for j in range(n):
                corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                cuts = []
                for (a0, b0), (a1, b1) in zip(corners, corners[1:] + corners[:1]):
                    z0, z1 = zz[a0, b0], zz[a1, b1]
                    if (z0 < level) != (z1 < level):
                        k = (level - z0) / (z1 - z0)
                        cuts.append(proj(xs[a0] + (xs[a1] - xs[a0]) * k, xs[b0] + (xs[b1] - xs[b0]) * k, floor))
                for a, b in zip(cuts[0::2], cuts[1::2]):
                    d.line([a, b], fill=c, width=int(1.4 * S))
    rim = [proj(a, b, floor) for a, b in ((-2, -2), (2, -2), (2, 2), (-2, 2))]
    d.line(rim + rim[:1], fill=cream + (150,), width=S)

    # the surface itself, far cells first
    m = 26
    gs = np.linspace(-2, 2, m + 1)
    gz = surface(gs[:, None], gs[None, :])
    for i, j in sorted(((i, j) for i in range(m) for j in range(m)), key=lambda c: c[0] + c[1]):
        cell = gz[i:i + 2, j:j + 2]
        v = (cell.mean() - lo) / (hi - lo)
        # shade by slope so the form reads: faces tilted toward the upper left are lighter
        slope = (cell[1, 0] - cell[0, 0]) + (cell[0, 1] - cell[0, 0])
        shade = max(0.72, min(1.18, 1.0 - slope * 1.6))
        c = tuple(max(0, min(255, int(ch * shade))) for ch in heat(v))
        quad = [proj(gs[a], gs[b], gz[a, b]) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        d.polygon(quad, fill=c + (255,), outline=(40, 18, 50, 255))
        d.line(quad + quad[:1], fill=(40, 18, 50, 255), width=S)

    # axes labels, as in a textbook figure
    f = font("georgiai.ttf", 6.2 * U)
    for label, at in (("x", proj(2.2, -1.75, floor)), ("y", proj(-1.75, 2.2, floor))):
        box = d.textbbox((0, 0), label, font=f)
        d.text((at[0] - (box[0] + box[2]) / 2, at[1] - (box[1] + box[3]) / 2), label, font=f, fill=cream + (230,))
    f = font("georgiai.ttf", 5.6 * U)
    d.text((left, 206 * U), "z = f (x, y)", font=f, fill=cream + (215,))

    # authors (invented)
    d.rectangle([left, 220 * U, w - left, 220.5 * U], fill=cream + (120,))
    names = "ELEANOR R. MARSH  ·  DAVID K. ANAND"
    size = 6.4 * U
    while sum(d.textlength(ch, font=font("bahnschrift.ttf", size)) + 0.5 * U for ch in names) > w - 2 * left:
        size -= 1
    f = font("bahnschrift.ttf", size)
    x = left
    for ch in names:
        d.text((x, 225 * U), ch, font=f, fill=cream)
        x += d.textlength(ch, font=f) + 0.5 * U
    im = cloth(im.convert("RGB"), 40, 4).resize((w // S, h // S), Image.LANCZOS)
    im.save(os.path.join(OUT, "books_cover_multivar.png"), optimize=True)
    print("wrote books_cover_multivar.png", im.size)


def pages():
    """Page edges: fine lines running down the image, varying across it."""
    rng = random.Random(3)
    w, h = 128, 32
    im = Image.new("RGB", (w, h), (236, 228, 208))
    px = im.load()
    for x in range(w):
        k = rng.randint(-16, 6)
        for y in range(h):
            j = k + rng.randint(-2, 2)
            px[x, y] = (236 + j, 228 + j, 208 + j)
    im.save(os.path.join(OUT, "books_pages.png"))
    print("wrote books_pages.png", im.size)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, book in enumerate(BOOKS):
        spine(i, book)
    cover_multivar()
    pages()
