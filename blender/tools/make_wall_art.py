"""
Draw the textures for the things on the wall (blender/parts/wall_art.py):

  pennant.png          the face of the maroon felt pennant, drawn to match the
                       owner's photo of his own (reference/wall/pennant-photo.png)
  poster_album.png     the owner's album cover (reference/wall/album.jpg), enlarged
  poster_snoopy.png    the owner's poster (reference/wall/snoopy.jpeg), enlarged
  medal_ribbon.png     the orange finisher's ribbon
  medal_face.png       the hexagonal medal, shaded as a relief

The two posters are the owner's own images, only made bigger: nothing in them
is redrawn. `reference/` is not in git, so they are skipped when it is missing.

Needs Pillow and numpy:  python blender/tools/make_wall_art.py
"""
import math
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "blender", "textures")
REF = os.path.join(ROOT, "reference", "wall")
FONTS = next(p for p in ("/mnt/c/Windows/Fonts", "C:/Windows/Fonts") if os.path.isdir(p))
rng = np.random.default_rng(2030)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size))


def rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def noise(w, h, blur=0.0, scale=1):
    """Noise in -1..1, optionally coarser (`scale`) and blurred."""
    a = rng.normal(0, 1, (h // scale + 1, w // scale + 1)).astype(np.float32)
    img = Image.fromarray(np.uint8(np.clip(a * 40 + 128, 0, 255)))
    if scale > 1:
        img = img.resize((w, h), Image.BICUBIC)
    else:
        img = img.crop((0, 0, w, h))
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    out = np.asarray(img, dtype=np.float32) / 128 - 1
    return out / (out.std() + 1e-6) / 3


def to_image(a):
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)))


def text_mask(size, text, fnt, gap=0, squeeze=1.0):
    """White text on black, tightly cropped: letters placed one at a time, then squeezed sideways."""
    widths = [fnt.getlength(c) + gap for c in text]
    w = int(sum(widths)) + 8
    asc, desc = fnt.getmetrics()
    img = Image.new("L", (w, asc + desc + 8), 0)
    d = ImageDraw.Draw(img)
    x = 4
    for c, cw in zip(text, widths):
        d.text((x, 4), c, font=fnt, fill=255)
        x += cw
    img = img.crop(img.getbbox())
    if squeeze != 1.0:
        img = img.resize((max(1, int(img.width * squeeze)), img.height), Image.LANCZOS)
    return img


def fit(mask, width=None, height=None):
    if width and height:
        return mask.resize((int(width), int(height)), Image.LANCZOS)
    if width:
        return mask.resize((int(width), int(mask.height * width / mask.width)), Image.LANCZOS)
    return mask.resize((int(mask.width * height / mask.height), int(height)), Image.LANCZOS)


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print("wrote", name, img.size)


# ---- pennant ----------------------------------------------------------------
# Where things are on the pennant, measured on the owner's photo after laying it
# over the texture (2048 x 808: hoist on the left, point at the middle of the
# right edge). Pennant lettering fans toward the point: each line of type has
# its own top and foot line, given as (height at x = 730, slope), and every
# letter its own left and right edge. The H stands a little taller than the rest.
SEAL = dict(x=424, y=415, r=252)
WORD = dict(font="BERNHC.TTF", top=(201.5, 0.163), foot=(478.0, -0.0746), bolder=6,
            letters=[("H", 728, 838, 12), ("A", 850, 960, 0), ("R", 977, 1081, 0), ("V", 1089, 1195, 0),
                     ("A", 1200, 1295, 0), ("R", 1313, 1407, 0), ("D", 1431, 1528, 0), (".", 1536, 1551, 0)])
YEAR = dict(font="BOOKOSB.TTF", top=(489.5, -0.077), foot=(639.0, -0.2), bolder=8,
            letters=[("2", 724, 822, 0), ("0", 834, 926, 0), ("3", 938, 1026, 0), ("0", 1040, 1130, 0)])
TYPE_FROM = 730


def taper(src, size, left, right, top, foot, cap0, cap1):
    """
    Lay the mask `src` between the columns `left` and `right` of a black image
    of `size`, with its rows cap0..cap1 (a capital letter's top and foot)
    stretched to run from the line `top` to the line `foot`, each given as
    (height at `left`, slope). So a letter shrinks toward the pennant's point.
    """
    w, h = size
    a = np.asarray(src, dtype=np.float32)
    sh, sw = a.shape
    xs = np.arange(int(left), int(right) + 1, dtype=np.float32)
    fx = np.clip((xs - left) / (right - left) * (sw - 1), 0, sw - 1.001)[None, :]
    y0 = top[0] + top[1] * (xs - left)
    y1 = foot[0] + foot[1] * (xs - left)
    ys = np.arange(h, dtype=np.float32)[:, None]
    fy = cap0 + (ys - y0[None, :]) / (y1 - y0)[None, :] * (cap1 - cap0)
    inside = (fy >= 0) & (fy <= sh - 1.001)
    fy = np.clip(fy, 0, sh - 1.001)
    ix, iy = fx.astype(np.int32), fy.astype(np.int32)
    ax, ay = fx - ix, fy - iy
    ix = np.broadcast_to(ix, fy.shape)
    ax = np.broadcast_to(ax, fy.shape)
    val = (a[iy, ix] * (1 - ax) * (1 - ay) + a[iy, ix + 1] * ax * (1 - ay)
           + a[iy + 1, ix] * (1 - ax) * ay + a[iy + 1, ix + 1] * ax * ay) * inside
    out = np.zeros((h, w), dtype=np.float32)
    out[:, int(left):int(left) + len(xs)] = val
    return to_image(out).convert("L")


def glyph(c, fnt, bolder=0):
    """One character as a mask cropped to its ink sideways, plus the rows of a capital's top and foot."""
    cap = -fnt.getbbox("H", anchor="ls")[1]
    pad = int(cap * 0.3)
    img = Image.new("L", (int(fnt.getlength(c)) + 2 * pad, cap + 2 * pad), 0)
    ImageDraw.Draw(img).text((pad, pad + cap), c, font=fnt, fill=255, anchor="ls")
    if bolder:
        img = img.filter(ImageFilter.MaxFilter(2 * bolder + 1))
    box = img.getbbox()
    return img.crop((box[0], 0, box[2], img.height)), pad, pad + cap


def set_type(ink, line, S):
    """Print one line of tapering type (WORD or YEAR) onto the mask `ink`."""
    fnt = font(line["font"], 620)
    for c, left, right, taller in line["letters"]:
        mask, cap0, cap1 = glyph(c, fnt, line["bolder"])
        top = ((line["top"][0] + line["top"][1] * (left - TYPE_FROM) - taller) * S, line["top"][1])
        foot = ((line["foot"][0] + line["foot"][1] * (left - TYPE_FROM)) * S, line["foot"][1])
        ink = ImageChops.lighter(ink, taper(mask, ink.size, left * S, right * S, top, foot, cap0, cap1))
    return ink


def pennant_ink(W, H, S=2):
    """Everything printed in white on the pennant, as one mask `S` times the texture's size."""
    w, h = W * S, H * S
    ink = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(ink)
    cx, cy, R = SEAL["x"] * S, SEAL["y"] * S, SEAL["r"] * S

    def polar(r, deg):
        """A point of the seal: `r` in seal radii from its centre, `deg` degrees round from its foot (positive = to the right)."""
        a = math.radians(deg)
        return (cx + r * R * math.sin(a), cy + r * R * math.cos(a))

    def sector(r0, r1, a0, a1, fill):
        n = max(2, int(abs(a1 - a0) / 1.5))
        pts = [polar(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        pts += [polar(r0, a1 + (a0 - a1) * i / n) for i in range(n + 1)]
        d.polygon(pts, fill=fill)

    def dot(at, radius, fill=255):
        d.ellipse((at[0] - radius * R, at[1] - radius * R, at[0] + radius * R, at[1] + radius * R), fill=fill)

    def leaf(at, along, length, half):
        """A plump leaf from `at`, lying along the unit vector `along`; its midrib is left unprinted."""
        one, other = [], []
        for i in range(15):
            t = i / 14
            k = half * math.sin(math.pi * t ** 0.8) ** 0.62
            px, py = at[0] + along[0] * length * t, at[1] + along[1] * length * t
            one.append((px - along[1] * k, py + along[0] * k))
            other.append((px + along[1] * k, py - along[0] * k))
        d.polygon(one + other[::-1], fill=255)
        d.line([(at[0] + along[0] * length * 0.38, at[1] + along[1] * length * 0.38),
                (at[0] + along[0] * length * 0.8, at[1] + along[1] * length * 0.8)], fill=0, width=max(1, int(R * 0.013)))

    # The wreath: a ring of leaves in two branches that climb from the ribbon's
    # ends and meet at the top, packed close so the ring reads as lace.
    stem, step, first = 0.882, 6.2, 70.0
    count = int((178 - first) / step)
    for side in (-1, 1):
        d.line([polar(stem, side * a) for a in range(int(first) - 1, 181, 2)], fill=255, width=int(R * 0.026))
        for i in range(count + 1):
            for shift, out, length, half, lean in ((0.0, 1, 0.215, 0.046, 46), (0.5, -1, 0.18, 0.041, 42)):
                deg = first + (i + shift) * step
                if deg > 177:
                    continue
                a = math.radians(side * deg)
                radial = (math.sin(a), math.cos(a))
                climb = (side * math.cos(a), -side * math.sin(a))
                lean = math.radians(lean)
                along = (climb[0] * math.cos(lean) + out * radial[0] * math.sin(lean),
                         climb[1] * math.cos(lean) + out * radial[1] * math.sin(lean))
                leaf(polar(stem, side * deg), along, length * R, half * R)
    for r, deg, size in ((0.985, 180, 0.05), (0.93, 180, 0.045), (0.915, 174.2, 0.036), (0.915, 185.8, 0.036)):   # the knot where they meet
        dot(polar(r, deg), size)

    # The Harvard arms: a shield with three open books reading VE, RI, TAS.
    sx, sy = cx, cy + 0.1 * R
    def shield(k):
        half, top, straight = 0.6 * R * k, -0.825 * R * k, -0.16 * R * k
        pts = [(sx - half, sy + top), (sx + half, sy + top), (sx + half, sy + straight)]
        a, b, c = (sx + half, sy + straight), (sx + 0.53 * R * k, sy + 0.34 * R * k), (sx, sy + 0.86 * R * k)
        for i in range(1, 17):      # right curve down to the point
            t = i / 16
            pts.append(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * c[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1]))
        for x, y in reversed(pts[3:-1]):
            pts.append((2 * sx - x, y))
        pts.append((sx - half, sy + straight))
        return pts
    d.polygon(shield(1.05), fill=0)         # the shield lies over the wreath
    d.polygon(shield(1.0), fill=255)
    d.polygon(shield(0.91), fill=0)
    letters = font("georgiab.ttf", 400)
    for (dx, dy, bw, bh), (left, right) in zip(((-0.28, -0.39, 0.225, 0.152), (0.28, -0.39, 0.225, 0.152), (0, 0.155, 0.285, 0.168)), (("V", "E"), ("R", "I"), ("TA", "S"))):
        bx, by, bw, bh = cx + dx * R, cy + dy * R, bw * R, bh * R
        gutter = R * 0.008
        for side, text in ((-1, left), (1, right)):        # two pages, bowed at the top and bottom
            page = [(bx + side * gutter, by - bh * 0.86)]
            for i in range(0, 9):
                t = i / 8
                page.append((bx + side * (gutter + bw * t), by - bh * (0.86 + 0.14 * math.sin(math.pi * t) + 0.14 * t)))
            for i in range(8, -1, -1):
                t = i / 8
                page.append((bx + side * (gutter + bw * t), by + bh * (1.0 - 0.16 * math.sin(math.pi * t) - 0.1 * t)))
            d.polygon(page, fill=255)
            # the letters are left unprinted, so the felt shows through them
            word = fit(text_mask(None, text, letters, gap=10), width=bw * (0.78 if len(text) > 1 else 0.56), height=bh * 1.12)
            mx = bx + side * (gutter + bw * 0.5)
            ink.paste(0, (int(mx - word.width / 2), int(by - bh * 0.02 - word.height / 2)), word)
        # the cover shows as a rim under the pages, and a clasp at each fore-edge
        d.line([(bx - bw - gutter, by + bh * 1.13), (bx, by + bh * 1.21), (bx + bw + gutter, by + bh * 1.13)], fill=255, width=max(1, int(R * 0.022)), joint="curve")
        for side in (-1, 1):
            ex = bx + side * (bw + gutter + R * 0.016)
            d.rectangle((ex - R * 0.01, by - bh * 0.35, ex + R * 0.012, by + bh * 0.3), fill=255)

    # The ribbon across the seal's foot, its ends folded back, with the name cut out of it.
    r0, r1, reach = 0.775, 1.01, 57.5
    sector(r0 - 0.03, r1 + 0.035, -reach - 2.5, reach + 2.5, 0)
    sector(r0, r1, -reach, reach, 255)
    for side in (-1, 1):
        a0, a1 = side * (reach + 2.0), side * (reach + 11.0)
        sector(r0 + 0.005, r1 - 0.015, side * reach, a1 + side * 1.5, 0)
        d.polygon([polar(r1 - 0.045, a0), polar(r1 - 0.045, a1), polar((r0 + r1) / 2, a1 - side * 3.6), polar(r0 + 0.035, a1), polar(r0 + 0.035, a0)], fill=255)
    name = font("georgiab.ttf", int(R * 0.235))
    box = name.getbbox("H", anchor="ms")
    for i, c in enumerate("HARVARD"):
        deg = (i - 3) * 11.4
        tile = Image.new("L", (int(R * 0.5), int(R * 0.5)), 0)
        ImageDraw.Draw(tile).text((tile.width / 2, tile.height / 2 + (box[3] - box[1]) / 2), c, font=name, fill=255, anchor="ms")
        tile = tile.rotate(deg, Image.BICUBIC)
        px, py = polar((r0 + r1) / 2 - 0.003, deg)
        ink.paste(0, (int(px - tile.width / 2), int(py - tile.height / 2)), tile)

    # The words: heavy condensed capitals and a full stop, the year in a bold slab face.
    return set_type(set_type(ink, WORD, S), YEAR, S)


def pennant(W=2048, H=808):
    ink = pennant_ink(W, H).resize((W, H), Image.LANCZOS)
    a = np.asarray(ink, dtype=np.float32) / 255

    # Felt: fine speckle, soft blotches and a scatter of short fibres.
    fibres = Image.new("L", (W, H), 128)
    fd = ImageDraw.Draw(fibres)
    for _ in range(26000):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        ang, ln = rng.uniform(0, math.pi), rng.uniform(4, 13)
        fd.line((x, y, x + math.cos(ang) * ln, y + math.sin(ang) * ln), fill=int(128 + rng.choice((-1, 1)) * rng.uniform(14, 44)), width=1)
    fib = (np.asarray(fibres.filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float32) - 128) / 128
    tex = noise(W, H) * 0.20 + noise(W, H, 1.2) * 0.12 + noise(W, H, 0, 24) * 0.05 + fib * 0.55

    def felt(colour, amount):
        base = np.array(rgb(colour), dtype=np.float32)
        return base[None, None, :] * (1 + tex[..., None] * amount)
    body = felt("#7b1628", 1.0)
    # Screen-printed ink sits on the fibres: a little felt shows through it.
    cover = a * np.clip(0.94 + noise(W, H, 0.7) * 0.16 + fib * 0.25, 0.55, 1.0)
    img = body * (1 - cover[..., None]) + felt("#f3ecde", 0.32) * cover[..., None]
    # The sewn band along the hoist, its stitching and the shadow it casts.
    bw = int(W * 0.045)
    img[:, :bw] = felt("#ece2cd", 0.42)[:, :bw]
    img[:, bw:bw + 5] *= np.linspace(0.62, 1.0, 5)[None, :, None]
    out = to_image(img)
    d = ImageDraw.Draw(out)
    for y in range(6, H, 15):
        d.line((bw - 15, y, bw - 15, y + 8), fill=rgb("#c9bda2"), width=3)
        d.line((bw - 13, y, bw - 13, y + 8), fill=rgb("#faf4e6"), width=1)
    save(out, "pennant.png")


# ---- medal ribbon -----------------------------------------------------------
def ribbon(W=320, H=1760):
    # Drawn lying on its side (H long, W tall), then turned so the words read bottom to top.
    x = np.linspace(0, 1, W, dtype=np.float32)[:, None]       # across the ribbon
    t = np.linspace(0, 1, H, dtype=np.float32)[None, :]       # along it, 0 = bottom end
    c0, c1, c2 = (np.array(rgb(c), dtype=np.float32) for c in ("#ee8e33", "#fbb560", "#f0932f"))
    k = np.abs(x - 0.5) * 2
    across = np.where((x < 0.5)[..., None], c1 + (c0 - c1) * (k ** 1.6)[..., None], c1 + (c2 - c1) * (k ** 1.6)[..., None])
    img = np.repeat(across, H, axis=1)
    # Satin: fine lengthwise threads, a soft sheen that drifts along the length.
    threads = rng.normal(0, 1, (W, 1)).astype(np.float32) * 0.022
    sheen = 0.05 * np.sin(t * 9.0 + 0.6) + 0.03 * np.sin(t * 23.0 + x * 3.0)
    img = img * (1 + threads[..., None] + sheen[..., None] + noise(H, W)[..., None] * 0.05)
    # Woven edges.
    edge = np.clip(1 - np.minimum(x, 1 - x) / 0.035, 0, 1)
    img *= (1 - 0.16 * edge)[..., None]
    # The top end fades to pale, as on the real ribbon.
    fade = np.clip((t - 0.80) / 0.16, 0, 1) ** 1.3
    img = img * (1 - fade[..., None] * 0.85) + np.array(rgb("#f4efe6"), dtype=np.float32) * fade[..., None] * 0.85
    out = to_image(img)
    dark = rgb("#20252b")
    centre = H * 0.455
    for text, fnt, size, gap, y in (("CAMBRIDGE", "arialbd.ttf", 0.15, 0.09, 0.29), ("HALF MARATHON + 5K", "ariblk.ttf", 0.185, 0.03, 0.62)):
        m = text_mask(None, text, font(fnt, 400), gap=400 * gap)
        m = fit(m, height=W * size)
        out.paste(Image.new("RGB", m.size, dark), (int(centre - m.width / 2), int(W * y - m.height / 2)), m)
    out = out.rotate(90, expand=True)
    save(out, "medal_ribbon.png")


# ---- medal face -------------------------------------------------------------
# Layout shared with blender/parts/wall_art.py (u right, v up, 0..1 across 2R).
MEDAL_BUILDINGS = [(0.215, 0.275, 0.09), (0.285, 0.345, 0.17), (0.355, 0.41, 0.12), (0.42, 0.50, 0.25),
                   (0.51, 0.565, 0.15), (0.575, 0.64, 0.21), (0.65, 0.705, 0.13), (0.715, 0.785, 0.08)]
MEDAL_BASE = 0.50
MEDAL_BAND = (0.355, 0.485)


def hexagon(scale, n=1024, round_px=0):
    pts = [(n / 2 + n / 2 * scale * math.cos(math.radians(90 + 60 * i)), n / 2 - n / 2 * scale * math.sin(math.radians(90 + 60 * i))) for i in range(6)]
    img = Image.new("L", (n, n), 0)
    ImageDraw.Draw(img).polygon(pts, fill=255)
    if round_px:
        img = img.filter(ImageFilter.GaussianBlur(round_px)).point(lambda p: 255 if p > 127 else 0)
    return img


def medal(N=1024):
    S = 2
    n = N * S
    f = lambda img: np.asarray(img.filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32) / 255
    outer = f(hexagon(1.0, n, 0))
    inner = hexagon(0.895, n, 18)
    floor = f(inner)
    height = 1.0 - floor * 0.75                                # rim 1.0, floor 0.25
    px = lambda u: u * n
    py = lambda v: (1 - v) * n

    raised = Image.new("L", (n, n), 0)                         # skyline, band, small words
    d = ImageDraw.Draw(raised)
    for u0, u1, tall in MEDAL_BUILDINGS:
        d.rectangle((px(u0), py(MEDAL_BASE + tall), px(u1), py(MEDAL_BASE)), fill=255)
    d.polygon([(px(0.445), py(0.75)), (px(0.46), py(0.80)), (px(0.475), py(0.75))], fill=255)   # a spire
    d.rectangle((px(0.457), py(0.86), px(0.463), py(0.79)), fill=255)
    d.polygon([(px(0.575), py(0.71)), (px(0.6075), py(0.745)), (px(0.64), py(0.71))], fill=255)  # a gable
    d.rectangle((px(0.05), py(MEDAL_BAND[1]), px(0.95), py(MEDAL_BAND[0])), fill=255)
    # A bridge of arches over water, under the band.
    d.rectangle((px(0.2), py(0.305), px(0.8), py(0.285)), fill=255)
    for i in range(6):
        cx = 0.25 + i * 0.1
        d.rectangle((px(cx - 0.012), py(0.285), px(cx + 0.012), py(0.225)), fill=255)
    for i in range(5):
        cx = 0.3 + i * 0.1
        d.pieslice((px(cx - 0.04), py(0.29), px(cx + 0.04), py(0.235)), 180, 360, fill=0)
        d.arc((px(cx - 0.04), py(0.288), px(cx + 0.04), py(0.235)), 180, 360, fill=255, width=int(n * 0.007))
    for row, v in enumerate((0.195, 0.165, 0.135)):
        half = 0.27 - row * 0.055
        pts = [(px(0.5 - half + i * 0.004), py(v + 0.006 * math.sin(i * 0.9 + row))) for i in range(int(half * 2 / 0.004) + 1)]
        d.line(pts, fill=255, width=int(n * 0.006))
    words = fit(text_mask(None, "HALF MARATHON", font("arialbd.ttf", 300), gap=30), width=n * 0.30)
    sunk = Image.new("L", (n, n), 0)                            # letters cut into the band, windows
    name = fit(text_mask(None, "CAMBRIDGE", font("ariblk.ttf", 400), gap=16), width=n * 0.60, height=n * 0.078)
    sunk.paste(name, (int(n / 2 - name.width / 2), int(py(sum(MEDAL_BAND) / 2) - name.height / 2)), name)
    sd = ImageDraw.Draw(sunk)
    for u0, u1, tall in MEDAL_BUILDINGS:
        cols = max(2, int((u1 - u0) / 0.02))
        for r in range(int(tall / 0.03)):
            for c in range(cols):
                wu = u0 + (c + 0.5) * (u1 - u0) / cols
                wv = MEDAL_BASE + tall - 0.025 - r * 0.03
                if wv > MEDAL_BASE + 0.012:
                    sd.rectangle((px(wu - 0.0045), py(wv + 0.008), px(wu + 0.0045), py(wv - 0.008)), fill=255)
    up = f(raised) * floor
    down = f(sunk)
    height = height + up * 0.5 - down * 0.32
    height = np.asarray(Image.fromarray(np.uint8(np.clip(height, 0, 1.3) * 190)).filter(ImageFilter.GaussianBlur(2.2)), dtype=np.float32) / 190

    gy, gx = np.gradient(height)
    lit = (gx + gy) * 34.0                                      # light from the upper left
    soft = np.asarray(Image.fromarray(np.uint8(np.clip(height, 0, 1.3) * 190)).filter(ImageFilter.GaussianBlur(14)), dtype=np.float32) / 190
    cavity = np.clip(soft - height, 0, 1)                       # grime gathers beside raised parts
    grey = 0.30 + 0.36 * height + lit - cavity * 0.55
    grey += noise(n, n, 0, 40) * 0.05 + noise(n, n, 1.0) * 0.035   # patina and a cast texture
    # Brushed highlights on the flat raised parts.
    grey += np.clip(height - 0.62, 0, 1) * (rng.normal(0, 1, (n, 1)).astype(np.float32) * 0.03)
    grey = np.clip(grey, 0.06, 0.98)
    tint = np.array([0.965, 1.0, 1.035], dtype=np.float32) * 255
    img = grey[..., None] * tint
    # Outside the hexagon: the plain metal colour, for the medal's edge.
    edge = np.array(rgb("#8f989f"), dtype=np.float32)
    img = img * outer[..., None] + edge * (1 - outer[..., None])
    save(to_image(img).resize((N, N), Image.LANCZOS), "medal_face.png")


# ---- the owner's posters ----------------------------------------------------
def soften(a, reach, spread, keep):
    """
    Light noise reduction that keeps edges (a bilateral filter): each pixel
    becomes the average of its neighbours within `reach` pixels, counting near
    ones more (`spread`) and ones of a different colour hardly at all (`keep`,
    in grey levels). It irons out JPEG blocks in flat areas and leaves lines alone.
    """
    h, w = a.shape[:2]
    padded = np.pad(a, ((reach, reach), (reach, reach), (0, 0)), mode="edge")
    total = np.zeros_like(a)
    weight = np.zeros((h, w, 1), dtype=np.float32)
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            other = padded[reach + dy:reach + dy + h, reach + dx:reach + dx + w]
            k = np.exp(-(dx * dx + dy * dy) / (2 * spread ** 2) - ((other - a) ** 2).sum(axis=2, keepdims=True) / (2 * keep ** 2))
            total += other * k
            weight += k
    return total / weight


def blur(a, sigma):
    """A Gaussian blur of a float image, along each axis in turn."""
    reach = max(1, int(sigma * 3))
    bell = np.exp(-np.arange(-reach, reach + 1, dtype=np.float32) ** 2 / (2 * sigma ** 2))
    bell /= bell.sum()
    h, w = a.shape[:2]
    out = np.pad(a, ((reach, reach), (reach, reach)) + ((0, 0),) * (a.ndim - 2), mode="edge")
    out = sum(out[i:i + h] * k for i, k in enumerate(bell))
    return sum(out[:, i:i + w] * k for i, k in enumerate(bell))


def enlarge(source, name, size, reach, spread, keep, sharpen, flat=None):
    """
    Make one of the owner's images bigger, cleanly: soften, enlarge smoothly,
    sharpen gently. Nothing is redrawn.

    flat  (blur, low, high) for a heavily compressed image: where the picture
          has no edges (a clear sky) it is blurred by `blur` pixels, which
          irons out the JPEG's 8-pixel blocks; where the brightness changes by
          more than `high` grey levels a pixel it is left as it was, and
          between `low` and `high` the two are mixed.
    """
    path = os.path.join(REF, source)
    if not os.path.exists(path):
        print("skipped", name, "(no", path + ")")
        return
    src = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
    a = soften(src, reach, spread, keep)
    if flat:
        sigma, low, high = flat
        gy, gx = np.gradient(blur(src.mean(axis=2), 1.2))
        edges = np.clip((np.hypot(gx, gy) - low) / (high - low), 0, 1)
        edges = blur(np.clip(np.maximum(edges, blur(edges, 1.0) * 1.5), 0, 1), 1.0)[..., None]   # a margin around each edge
        a = blur(src, sigma) * (1 - edges) + a * edges
    # Enlarge each channel as floating point, so smooth skies do not band.
    big = np.stack([np.asarray(Image.fromarray(a[..., c], mode="F").resize(size, Image.BICUBIC)) for c in range(3)], axis=2)
    radius, amount = sharpen
    if amount:
        big = big + (big - blur(big, radius)) * amount      # an unsharp mask
    # The faintest print grain, which also hides the steps of an 8-bit gradient.
    big = big + noise(size[0], size[1])[..., None] * 2.4
    save(to_image(big + 0.5), name)


def album():
    enlarge("album.jpg", "poster_album.png", (1024, 1024), reach=3, spread=1.3, keep=9.0, sharpen=(4.0, 0.4), flat=(2.5, 1.8, 6.0))


def snoopy():
    enlarge("snoopy.jpeg", "poster_snoopy.png", (900, 1360), reach=2, spread=0.9, keep=10.0, sharpen=(1.6, 0.45))


if __name__ == "__main__":
    import sys
    every = dict(pennant=pennant, ribbon=ribbon, medal=medal, album=album, snoopy=snoopy)
    for key in sys.argv[1:] or every:       # name the ones to redraw, or none for all of them
        every[key]()
