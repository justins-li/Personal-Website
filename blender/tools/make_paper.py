"""
Draw the pages of the CREL working-paper draft that lies on the desk.

  python blender/tools/make_paper.py      (needs Pillow)

Writes blender/textures/papers_page1.png and papers_page2.png. Only the header,
title and headings are real words; authors and body text are greeked bars.
"""
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")
FONTS = "/mnt/c/Windows/Fonts" if os.path.isdir("/mnt/c/Windows/Fonts") else "C:/Windows/Fonts"

S = 2                      # supersampling
W, H = 1024 * S, 1325 * S
PAPER = (250, 249, 245)
INK = (34, 34, 38)
GREY = (122, 122, 128)
LIGHT = (176, 176, 182)
MARGIN = 96 * S
GUTTER = 34 * S
COL_W = (W - 2 * MARGIN - GUTTER) // 2


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size * S)


def greek_line(d, rng, x, y, width, height=3 * S, colour=GREY, fill=1.0):
    """One line of 'text': word-sized bars separated by spaces."""
    end = x + width * fill
    while x < end - 8 * S:
        w = rng.randint(9, 46) * S
        w = min(w, end - x)
        d.rectangle([x, y, x + w, y + height], fill=colour)
        x += w + 6 * S


def paragraph(d, rng, x, y, width, lines, lead=11 * S, indent=True, colour=GREY):
    for i in range(lines):
        off = 14 * S if (indent and i == 0) else 0
        last = i == lines - 1
        greek_line(d, rng, x + off, y, width - off, fill=rng.uniform(0.35, 0.8) if last else 1.0, colour=colour)
        y += lead
    return y + 5 * S


def heading(d, x, y, text):
    d.text((x, y), text, font=font("timesbd.ttf", 17), fill=INK)
    return y + 27 * S


def chart(d, rng, x, y, w, h):
    """A small line chart: axes, ticks, two series and a shaded band."""
    x0, y0, x1, y1 = x + 26 * S, y + 6 * S, x + w - 6 * S, y + h - 22 * S
    d.line([x0, y0, x0, y1, x1, y1], fill=INK, width=S + 1)
    for i in range(5):
        ty = y1 - (y1 - y0) * i / 4
        d.line([x0 - 5 * S, ty, x0, ty], fill=INK, width=S)
        d.rectangle([x0 - 22 * S, ty - S, x0 - 9 * S, ty + S], fill=LIGHT)
        if i:
            d.line([x0 + S, ty, x1, ty], fill=(228, 228, 230), width=S)
    n = 9
    for i in range(n):
        tx = x0 + (x1 - x0) * i / (n - 1)
        d.line([tx, y1, tx, y1 + 5 * S], fill=INK, width=S)
    a = [0.2, 0.26, 0.31, 0.42, 0.55, 0.61, 0.72, 0.78, 0.86]
    b = [0.18, 0.2, 0.24, 0.27, 0.33, 0.34, 0.4, 0.43, 0.47]
    pts = lambda s: [(x0 + (x1 - x0) * i / (n - 1), y1 - (y1 - y0) * v) for i, v in enumerate(s)]
    band = [(px, py - 12 * S) for px, py in pts(a)] + [(px, py + 12 * S) for px, py in reversed(pts(a))]
    d.polygon(band, fill=(222, 228, 240))
    d.line(pts(a), fill=(40, 70, 140), width=2 * S + 1, joint="curve")
    d.line(pts(b), fill=(170, 60, 50), width=2 * S, joint="curve")
    for px, py in pts(a):
        d.ellipse([px - 3 * S, py - 3 * S, px + 3 * S, py + 3 * S], fill=(40, 70, 140))
    # exclusivity-expiry marker
    mx = x0 + (x1 - x0) * 0.62
    for yy in range(int(y0), int(y1), 8 * S):
        d.line([mx, yy, mx, yy + 4 * S], fill=GREY, width=S)
    d.rectangle([x0 + (x1 - x0) * 0.3, y1 + 12 * S, x0 + (x1 - x0) * 0.7, y1 + 15 * S], fill=LIGHT)


def table(d, rng, x, y, w, rows=6, cols=4):
    rh = 15 * S
    d.line([x, y, x + w, y], fill=INK, width=S + 1)
    cw = w / cols
    for r in range(rows):
        cy = y + 7 * S + r * rh
        for c in range(cols):
            cx = x + c * cw + 4 * S
            bar = cw * (0.72 if c == 0 else rng.uniform(0.3, 0.5))
            d.rectangle([cx, cy, cx + bar, cy + 3 * S], fill=INK if r == 0 else GREY)
        if r == 0:
            d.line([x, cy + 9 * S, x + w, cy + 9 * S], fill=INK, width=S)
    end = y + 7 * S + rows * rh
    d.line([x, end, x + w, end], fill=INK, width=S + 1)
    return end + 8 * S


def caption(d, rng, x, y, w, label):
    d.text((x, y), label, font=font("timesbd.ttf", 12), fill=INK)
    lw = d.textlength(label, font=font("timesbd.ttf", 12))
    greek_line(d, rng, x + lw + 8 * S, y + 7 * S, w - lw - 8 * S, colour=GREY, fill=0.9)
    return y + 24 * S


def page_number(d, n):
    f = font("times.ttf", 14)
    d.text((W / 2 - d.textlength(str(n), font=f) / 2, H - 70 * S), str(n), font=f, fill=INK)


def page1():
    rng = random.Random(7)
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    f = font("arialbd.ttf", 13)
    # the running head sits on the right: the binder clip grips the top-left corner
    head = "CREL  \u00b7  Working Paper  \u00b7  Draft"
    d.text((W - MARGIN - d.textlength(head, font=f), 58 * S), head, font=f, fill=(96, 96, 102))
    d.line([MARGIN, 82 * S, W - MARGIN, 82 * S], fill=LIGHT, width=S)

    ft = font("timesbd.ttf", 34)
    y = 116 * S
    for line in ("Estimating Deaths from Cost-Related", "Nonadherence During Drug Exclusivity"):
        d.text((W / 2 - d.textlength(line, font=ft) / 2, y), line, font=ft, fill=INK)
        y += 44 * S
    y += 18 * S
    # authors and affiliations: greeked bars, three across
    for k in (-1, 0, 1):
        cx = W / 2 + k * 190 * S
        d.rectangle([cx - 62 * S, y, cx + 62 * S, y + 6 * S], fill=(70, 70, 76))
        d.rectangle([cx - 80 * S, y + 17 * S, cx + 80 * S, y + 20 * S], fill=LIGHT)
        d.rectangle([cx - 50 * S, y + 28 * S, cx + 50 * S, y + 31 * S], fill=LIGHT)
    y += 62 * S

    fa = font("timesbd.ttf", 15)
    d.text((W / 2 - d.textlength("Abstract", font=fa) / 2, y), "Abstract", font=fa, fill=INK)
    y += 28 * S
    y = paragraph(d, rng, MARGIN + 56 * S, y, W - 2 * MARGIN - 112 * S, 9, indent=False)
    y += 4 * S
    d.rectangle([MARGIN + 56 * S, y, MARGIN + 110 * S, y + 3 * S], fill=INK)
    greek_line(d, rng, MARGIN + 120 * S, y, 330 * S, colour=LIGHT)
    y += 30 * S
    top = y

    # left column
    x = MARGIN
    y = heading(d, x, top, "1   Introduction")
    y = paragraph(d, rng, x, y, COL_W, 9, indent=False)
    y = paragraph(d, rng, x, y, COL_W, 11)
    y = paragraph(d, rng, x, y, COL_W, 7)
    y += 8 * S
    y = heading(d, x, y, "2   Data")
    y = paragraph(d, rng, x, y, COL_W, 8, indent=False)
    y += 4 * S
    y = caption(d, rng, x, y, COL_W, "Table 1:")
    y = table(d, rng, x, y, COL_W)
    y = paragraph(d, rng, x, y + 4 * S, COL_W, int((H - 100 * S - y) / (11 * S)) - 1)

    # right column
    x = MARGIN + COL_W + GUTTER
    y = top + 4 * S
    chart(d, rng, x, y, COL_W, 190 * S)
    y += 200 * S
    y = caption(d, rng, x, y, COL_W, "Figure 1:")
    greek_line(d, rng, x, y - 10 * S, COL_W, fill=0.6)
    y += 12 * S
    y = paragraph(d, rng, x, y, COL_W, 6)
    y += 8 * S
    y = heading(d, x, y, "3   Methods")
    y = paragraph(d, rng, x, y, COL_W, 8, indent=False)
    # a displayed equation
    d.rectangle([x + COL_W * 0.2, y + 8 * S, x + COL_W * 0.72, y + 12 * S], fill=(70, 70, 76))
    d.rectangle([x + COL_W * 0.38, y + 20 * S, x + COL_W * 0.6, y + 23 * S], fill=(70, 70, 76))
    d.text((x + COL_W - 22 * S, y + 6 * S), "(1)", font=font("times.ttf", 13), fill=INK)
    y += 42 * S
    y = paragraph(d, rng, x, y, COL_W, 10, indent=False)
    y = paragraph(d, rng, x, y, COL_W, int((H - 100 * S - y) / (11 * S)) - 1)

    page_number(d, 1)
    return im


def page2():
    rng = random.Random(21)
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    d.rectangle([MARGIN, 64 * S, MARGIN + 260 * S, 67 * S], fill=LIGHT)
    d.line([MARGIN, 82 * S, W - MARGIN, 82 * S], fill=LIGHT, width=S)
    for c in range(2):
        x = MARGIN + c * (COL_W + GUTTER)
        y = 108 * S
        if c == 0:
            y = paragraph(d, rng, x, y, COL_W, 12, indent=False)
            y = paragraph(d, rng, x, y, COL_W, 9)
            y = heading(d, x, y + 8 * S, "4   Results")
            y = paragraph(d, rng, x, y, COL_W, 10, indent=False)
            chart(d, rng, x, y + 6 * S, COL_W, 170 * S)
            y += 184 * S
            y = caption(d, rng, x, y, COL_W, "Figure 2:")
        else:
            y = caption(d, rng, x, y, COL_W, "Table 2:")
            y = table(d, rng, x, y, COL_W, rows=9)
            y = paragraph(d, rng, x, y + 6 * S, COL_W, 14)
            y = heading(d, x, y + 8 * S, "5   Discussion")
            y = paragraph(d, rng, x, y, COL_W, 9, indent=False)
        while y < H - 130 * S:
            y = paragraph(d, rng, x, y, COL_W, min(rng.randint(6, 12), int((H - 100 * S - y) / (11 * S))))
    page_number(d, 2)
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, im in (("papers_page1.png", page1()), ("papers_page2.png", page2())):
        im = im.resize((W // S, H // S), Image.LANCZOS)
        im.save(os.path.join(OUT, name), optimize=True)
        print("wrote", name, im.size)
