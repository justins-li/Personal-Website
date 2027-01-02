"""
Draw the textures of the other things on the desk (parts/desk_more.py).

  python blender/tools/make_desk_more.py      (needs Pillow)

Writes, into blender/textures/:
  desk_more_calendar.png   the page showing on the flip calendar: a coral header, the days of the
                           week, a month of 30 days with one day ringed in pen
  desk_more_atlas.png      everything else, as tiles of one 512 px sheet (keep TILES in step with
                           TILES in blender/parts/desk_more.py):
                             spine_a, spine_b, spine_c   the spines of the three stacked books
                             cover                       the front cover of the top book
                             display                     the calculator's display
                             card                        the key card on the key ring
                             label                       the label on the file holder

Nothing on them names anything: the "titles" are rows of bars, the card has no name and no
school on it, and the only characters are the calendar's numbers and day letters and the
digits on the calculator.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")
FONTS = "/mnt/c/Windows/Fonts" if os.path.isdir("/mnt/c/Windows/Fonts") else "C:/Windows/Fonts"
S = 3                            # supersampling

# left, top, right, bottom, in pixels of the finished 512 px atlas
TILES = dict(
    spine_a=(0, 0, 512, 64),
    spine_b=(0, 64, 512, 112),
    spine_c=(0, 112, 512, 168),
    cover=(0, 176, 256, 376),
    display=(264, 176, 424, 232),
    card=(264, 240, 424, 496),
    label=(0, 384, 128, 440),
)


def font(name, size):
    try:
        return ImageFont.truetype(os.path.join(FONTS, name), size)
    except OSError:
        return ImageFont.load_default(size)


def bars(d, rng, x, y, width, height, colour, words=None):
    """A line of 'words': rounded bars of uneven length, from x to at most x + width."""
    end = x + width
    count = 0
    while x < end - height * 1.5 and (words is None or count < words):
        w = min(rng.uniform(1.8, 5.5) * height, end - x)
        d.rounded_rectangle([x, y, x + w, y + height], radius=height * 0.3, fill=colour)
        x += w + height * 0.8
        count += 1


# ---- calendar ------------------------------------------------------------------------
def calendar():
    w, h = 464 * S, 512 * S
    paper, ink, grey, coral = (244, 241, 233), (44, 46, 52), (150, 150, 152), (217, 104, 79)
    img = Image.new("RGB", (w, h), paper)
    d = ImageDraw.Draw(img)
    rng = random.Random(3)

    head = int(h * 0.215)
    d.rectangle([0, 0, w, head], fill=coral)
    # punched holes for the wire along the top edge, a sun, and the month as a bar
    for i in range(12):
        cx = w / 2 + (i - 5.5) * w * 0.0824
        d.rounded_rectangle([cx - 5 * S, 7 * S, cx + 5 * S, 21 * S], radius=3 * S, fill=(96, 44, 34))
    sx, sy, sr = 74 * S, 68 * S, 17 * S
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=paper)
    for k in range(10):
        a = 2 * math.pi * k / 10
        d.line([sx + math.cos(a) * sr * 1.35, sy + math.sin(a) * sr * 1.35, sx + math.cos(a) * sr * 1.85, sy + math.sin(a) * sr * 1.85],
               fill=paper, width=4 * S)
    d.rounded_rectangle([126 * S, 50 * S, 330 * S, 84 * S], radius=8 * S, fill=paper)
    d.rounded_rectangle([352 * S, 58 * S, 420 * S, 78 * S], radius=6 * S, fill=(240, 190, 172))

    cols, rows = 7, 5
    left, right = 26 * S, w - 26 * S
    cell = (right - left) / cols
    top = head + 52 * S
    pitch = (h - top - 18 * S) / rows
    f_day = font("arialbd.ttf", 19 * S)
    for c, letter in enumerate("SMTWTFS"):
        cx = left + cell * (c + 0.5)
        d.text((cx - d.textlength(letter, font=f_day) / 2, head + 16 * S), letter, font=f_day, fill=coral if c in (0, 6) else grey)
    d.line([left, top - 6 * S, right, top - 6 * S], fill=grey, width=2 * S)
    f_num = font("arialbd.ttf", 30 * S)
    first = 2                                    # the 1st falls on a Tuesday
    for day in range(1, 31):
        slot = first + day - 1
        c, r = slot % cols, slot // cols
        cx, cy = left + cell * (c + 0.5), top + pitch * (r + 0.5)
        text = str(day)
        d.text((cx - d.textlength(text, font=f_num) / 2, cy - 19 * S), text, font=f_num, fill=coral if c in (0, 6) else ink)
        if day in (9, 24):                       # a note under two of the days
            bars(d, rng, cx - cell * 0.32, cy + 19 * S, cell * 0.64, 5 * S, (130, 150, 190), words=2)
        if day == 17:                            # ringed in pen, not quite closed
            ring = []
            for i in range(64):
                a = -2.2 + i * 2.25 * math.pi / 63
                rr = 1 + 0.06 * math.sin(3 * a)
                ring.append((cx + math.cos(a) * cell * 0.40 * rr, cy - 2 * S + math.sin(a) * pitch * 0.36 * rr))
            d.line(ring, fill=(32, 58, 140), width=5 * S, joint="curve")
    for r in range(1, rows):
        y = top + pitch * r
        d.line([left, y, right, y], fill=(222, 218, 208), width=S)
    img.resize((w // S, h // S), Image.LANCZOS).save(os.path.join(OUT, "desk_more_calendar.png"))


# ---- atlas tiles -----------------------------------------------------------------------
def spine(size, base, ink, accent, emblem, seed):
    """A book's spine lying on its side: bands at both ends, an emblem, the title and the author as bars."""
    w, h = size
    img = Image.new("RGB", size, base)
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for x0 in (0.035, 0.945):
        d.rectangle([w * x0, 0, w * (x0 + 0.012), h], fill=accent)
        d.rectangle([w * (x0 + 0.018), 0, w * (x0 + 0.022), h], fill=accent)
    cx, cy, r = w * 0.115, h / 2, h * 0.27
    if emblem == "ring":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=accent, width=max(2, int(h * 0.07)))
        d.ellipse([cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3], fill=accent)
    elif emblem == "diamond":
        d.polygon([(cx - r, cy), (cx, cy - r), (cx + r, cy), (cx, cy + r)], fill=accent)
    else:
        for k in range(3):
            d.rectangle([cx - r + k * r * 0.8, cy + r - (k + 1) * r * 0.62, cx - r + k * r * 0.8 + r * 0.5, cy + r], fill=accent)
    bars(d, rng, w * 0.20, h * 0.30, w * 0.50, h * 0.40, ink, words=3)
    bars(d, rng, w * 0.76, h * 0.40, w * 0.15, h * 0.20, accent, words=2)
    return img


def cover(size):
    """The top book's front cover: a frame, a rising-sun emblem and a title in bars."""
    w, h = size
    base, cream, gold = (45, 90, 69), (236, 226, 200), (214, 170, 84)
    img = Image.new("RGB", size, base)
    d = ImageDraw.Draw(img)
    rng = random.Random(11)
    m = int(h * 0.06)
    d.rectangle([m, m, w - m, h - m], outline=cream, width=2 * S)
    cx, cy = w * 0.5, h * 0.50
    for k, r in enumerate((0.30, 0.235, 0.17)):
        rr = h * r
        d.pieslice([cx - rr, cy - rr, cx + rr, cy + rr], 180, 360, fill=(gold, base, gold)[k])
    d.rectangle([cx - h * 0.36, cy, cx + h * 0.36, cy + 2 * S], fill=cream)
    bars(d, rng, w * 0.24, h * 0.62, w * 0.52, h * 0.075, cream, words=3)
    bars(d, rng, w * 0.36, h * 0.77, w * 0.30, h * 0.04, gold, words=2)
    return img


def display(size):
    """The calculator's display: dark digits on grey-green glass."""
    w, h = size
    img = Image.new("RGB", size, (167, 180, 160))
    d = ImageDraw.Draw(img)
    f = font("consolab.ttf", int(h * 0.62))
    text = "3.14159"
    d.text((w * 0.94 - d.textlength(text, font=f), h * 0.22), text, font=f, fill=(36, 46, 40))
    d.rectangle([w * 0.05, h * 0.12, w * 0.12, h * 0.19], fill=(36, 46, 40))
    return img


def card(size):
    """A key card, its punched end at the top: a coral band, a blank portrait, bars and a bar code."""
    w, h = size
    img = Image.new("RGB", size, (243, 241, 234))
    d = ImageDraw.Draw(img)
    rng = random.Random(5)
    d.rectangle([0, h * 0.13, w, h * 0.33], fill=(201, 92, 70))
    bars(d, rng, w * 0.12, h * 0.19, w * 0.7, h * 0.05, (246, 236, 226), words=2)
    d.rounded_rectangle([w * 0.37, h * 0.035, w * 0.63, h * 0.075], radius=h * 0.02, fill=(60, 56, 52))
    # the portrait: a grey panel with a head and shoulders
    px0, py0, px1, py1 = w * 0.12, h * 0.40, w * 0.50, h * 0.72
    d.rounded_rectangle([px0, py0, px1, py1], radius=w * 0.03, fill=(203, 206, 208))
    pcx = (px0 + px1) / 2
    pr = (px1 - px0) * 0.2
    d.ellipse([pcx - pr, py0 + pr * 0.9, pcx + pr, py0 + pr * 2.9], fill=(146, 151, 156))
    d.pieslice([px0 + pr * 0.5, py0 + pr * 3.3, px1 - pr * 0.5, py1 + pr * 2.6], 180, 360, fill=(146, 151, 156))
    for k in range(4):
        bars(d, rng, w * 0.58, h * (0.42 + 0.075 * k), w * 0.32, h * 0.028, (70, 74, 82) if k == 0 else (150, 152, 156), words=1)
    x = w * 0.14
    while x < w * 0.86:                            # bar code
        bw = rng.choice((1, 1, 2, 3)) * w * 0.008
        d.rectangle([x, h * 0.80, x + bw, h * 0.92], fill=(40, 42, 46))
        x += bw + rng.choice((1, 2, 3)) * w * 0.008
    return img


def label(size):
    """The label slipped into the front of the file holder."""
    w, h = size
    img = Image.new("RGB", size, (240, 234, 218))
    d = ImageDraw.Draw(img)
    rng = random.Random(8)
    d.rectangle([0, 0, w - 1, h - 1], outline=(120, 112, 98), width=2 * S)
    bars(d, rng, w * 0.12, h * 0.26, w * 0.76, h * 0.2, (52, 58, 84), words=2)
    bars(d, rng, w * 0.12, h * 0.60, w * 0.6, h * 0.12, (150, 146, 138), words=3)
    return img


def atlas():
    sheet = Image.new("RGB", (512 * S, 512 * S), (128, 128, 128))

    def size(key):
        x0, y0, x1, y1 = TILES[key]
        return ((x1 - x0) * S, (y1 - y0) * S)

    tiles = dict(
        spine_a=spine(size("spine_a"), (36, 58, 92), (236, 228, 208), (214, 170, 84), "ring", 1),
        spine_b=spine(size("spine_b"), (230, 221, 198), (52, 50, 48), (168, 64, 48), "bars", 2),
        spine_c=spine(size("spine_c"), (45, 90, 69), (236, 226, 200), (214, 170, 84), "diamond", 4),
        cover=cover(size("cover")),
        display=display(size("display")),
        card=card(size("card")),
        label=label(size("label")),
    )
    for key, img in tiles.items():
        sheet.paste(img, (TILES[key][0] * S, TILES[key][1] * S))
    sheet.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "desk_more_atlas.png"))


if __name__ == "__main__":
    calendar()
    atlas()
    print("wrote desk_more_calendar.png, desk_more_atlas.png")
