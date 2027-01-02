"""
Draw the textures blender/parts/plants.py uses.

  python blender/tools/make_plants.py      (needs Pillow and numpy)

Writes, into blender/textures/:
  plants_snake_leaf.png     one snake-plant leaf: dark green with pale wavy cross
                            bands and yellow margins (u across the leaf, v along it)
  plants_print.png          the small framed print on the bookshelf: hills at dusk
                            inside a white mount (our own drawing)
  plants_candle_label.png   the paper label on the candle jar (generic words)
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")
FONTS = "/mnt/c/Windows/Fonts" if os.path.isdir("/mnt/c/Windows/Fonts") else "C:/Windows/Fonts"


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size))


def wobble(rng, n, lo, hi):
    """A smooth random function of one variable: a sum of n sines."""
    terms = [(rng.uniform(lo, hi), rng.uniform(0, 2 * math.pi), rng.uniform(0.4, 1.0)) for _ in range(n)]
    total = sum(a for _, _, a in terms)
    return lambda x: sum(a * np.sin(f * x + p) for f, p, a in terms) / total


def snake_leaf():
    w, h = 96, 768
    rng = random.Random(7)
    u = np.linspace(0, 1, w)[None, :]
    v = np.linspace(0, 1, h)[:, None]
    dark, pale, edge = np.array(rgb("#264f30")), np.array(rgb("#7d9f74")), np.array(rgb("#d3c66c"))
    # cross bands: stripes along the leaf whose position wanders across it
    wander = wobble(rng, 5, 3, 17)
    drift = wobble(rng, 4, 20, 70)
    phase = v * 150 + 2.6 * wander(u * 6 + v * 9) + 1.5 * drift(v * 6.28) + 1.2 * np.sin(u * 9 + v * 40)
    band = np.clip((np.sin(phase) - 0.25) * 2.2, 0, 1)
    band *= 0.55 + 0.45 * np.clip(wobble(rng, 4, 5, 30)(v * 6.28 + u * 2) + 0.6, 0, 1)
    rng_np = np.random.default_rng(7)
    band = np.clip(band + rng_np.normal(0, 0.06, (h, w)), 0, 1)[..., None]
    img = dark * (1 - band * 0.62) + pale * band * 0.62
    # a slightly darker midrib
    rib = np.exp(-((u - 0.5) / 0.05) ** 2)[..., None]
    img = img * (1 - 0.12 * rib)
    # yellow margins with a soft, slightly uneven inner edge
    width = 0.105 + 0.02 * wobble(rng, 3, 10, 40)(v * 6.28)
    margin = np.clip((width - np.minimum(u, 1 - u)) / 0.03, 0, 1)[..., None]
    img = img * (1 - margin) + edge * margin
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(OUT, "plants_snake_leaf.png"), optimize=True)
    print("wrote plants_snake_leaf.png", (w, h))


def print_hills():
    """Ranges of hills under a low sun, in flat colours, inside a white mount."""
    S = 2
    w, h = 136 * 4 * S, 184 * 4 * S          # the sheet behind the frame: 136 x 184 mm
    mm = 4 * S
    im = Image.new("RGB", (w, h), rgb("#f4f1ea"))
    x0, y0, x1, y1 = 22 * mm, 24 * mm, w - 22 * mm, h - 28 * mm
    pw, ph = x1 - x0, y1 - y0
    # sky: peach at the horizon, deepening upward
    t = np.linspace(0, 1, ph)[:, None, None]
    top, low = np.array(rgb("#e8896a")), np.array(rgb("#f8d9a0"))
    sky = (top * (1 - t) ** 1.3 + low * (1 - (1 - t) ** 1.3)).astype(np.uint8).repeat(pw, axis=1)
    pic = Image.fromarray(sky)
    d = ImageDraw.Draw(pic)
    sx, sy, sr = pw * 0.64, ph * 0.40, pw * 0.13
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=rgb("#fdf3d3"))
    rng = random.Random(21)
    ranges = [(0.50, 0.10, "#d98a78"), (0.58, 0.09, "#b96f78"), (0.67, 0.08, "#86597a"), (0.77, 0.07, "#4f4470"), (0.88, 0.05, "#2b2f55")]
    for base, amp, colour in ranges:
        f = wobble(rng, 5, 1.0, 5.5)
        xs = np.arange(0, pw + 8, 8)
        pts = [(float(x), float(ph * (base - amp * f(x / pw * 6.28)))) for x in xs]
        d.polygon(pts + [(pw, ph), (0, ph)], fill=rgb(colour))
    # a few birds
    for bx, by, bs in ((0.26, 0.24, 1.0), (0.33, 0.20, 0.75), (0.21, 0.30, 0.6)):
        cx, cy, r = pw * bx, ph * by, pw * 0.022 * bs
        d.arc([cx - 2 * r, cy - r, cx, cy + r], 200, 340, fill=rgb("#4f4470"), width=int(1.2 * mm * bs) or 1)
        d.arc([cx, cy - r, cx + 2 * r, cy + r], 200, 340, fill=rgb("#4f4470"), width=int(1.2 * mm * bs) or 1)
    im.paste(pic, (x0, y0))
    d = ImageDraw.Draw(im)
    # the mount's bevelled window: a thin shaded line round the picture
    d.rectangle([x0 - mm * 0.6, y0 - mm * 0.6, x1 + mm * 0.6, y1 + mm * 0.6], outline=rgb("#cfcabc"), width=int(mm * 0.6))
    # a pencilled edition line under the picture, as on a hand-pulled print
    f = font("segoesc.ttf", 3.4 * mm)
    d.text((x0, y1 + 3.5 * mm), "12 / 50", font=f, fill=rgb("#8c877c"))
    label = "dusk, the ridge"
    d.text((x1 - d.textlength(label, font=f), y1 + 3.5 * mm), label, font=f, fill=rgb("#8c877c"))
    im = im.resize((w // S, h // S), Image.LANCZOS)
    im.save(os.path.join(OUT, "plants_print.png"), optimize=True)
    print("wrote plants_print.png", im.size)


def candle_label():
    S = 3
    w, h = 58 * 6 * S, 40 * 6 * S            # 58 x 40 mm
    mm = 6 * S
    im = Image.new("RGB", (w, h), rgb("#efe8d8"))
    d = ImageDraw.Draw(im)
    ink = rgb("#2b2723")
    d.rectangle([2 * mm, 2 * mm, w - 2 * mm, h - 2 * mm], outline=ink, width=int(0.35 * mm))
    d.rectangle([2.9 * mm, 2.9 * mm, w - 2.9 * mm, h - 2.9 * mm], outline=ink, width=int(0.15 * mm) or 1)

    def centred(text, y, f, spacing=0.0):
        total = sum(d.textlength(ch, font=f) + spacing for ch in text) - spacing
        x = (w - total) / 2
        for ch in text:
            d.text((x, y), ch, font=f, fill=ink)
            x += d.textlength(ch, font=f) + spacing

    centred("No. 04", 6.5 * mm, font("georgiai.ttf", 4.2 * mm))
    centred("CEDAR", 12.5 * mm, font("georgiab.ttf", 9 * mm), 1.2 * mm)
    centred("& SAGE", 22.5 * mm, font("georgia.ttf", 5.2 * mm), 0.9 * mm)
    d.line([(20 * mm, 30.2 * mm), (w - 20 * mm, 30.2 * mm)], fill=ink, width=int(0.2 * mm))
    centred("SOY CANDLE  ·  200 g", 31.6 * mm, font("bahnschrift.ttf", 3.2 * mm), 0.45 * mm)
    im = im.filter(ImageFilter.GaussianBlur(0.6)).resize((w // S, h // S), Image.LANCZOS)
    im.save(os.path.join(OUT, "plants_candle_label.png"), optimize=True)
    print("wrote plants_candle_label.png", im.size)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    snake_leaf()
    print_hills()
    candle_label()
