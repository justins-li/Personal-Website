"""
Draw the textures of the small things on the right of the desk (parts/desk_stuff.py).

  python blender/tools/make_desk_stuff.py      (needs Pillow and numpy)

Writes, into blender/textures/:
  desk_stuff_mesh.png    one tile of the wire-mesh pencil cup (black wires, holes cut out by alpha)
  desk_stuff_notes.png   sticky-note faces, four tiles: yellow with a scribbled list (top left),
                         pink with a scribble (top right), blue with a doodle (bottom left),
                         plain yellow (bottom right)
  desk_stuff_washi.png   the pattern on the roll of washi tape (tiles around the roll)

The "handwriting" is a random cursive-looking squiggle: it has no letters and says nothing.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")


# ---- wire mesh ---------------------------------------------------------------
def mesh():
    n = 128                      # one tile holds 2 x 2 diamonds
    pitch = n / 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64) + 0.5
    half = 5.4                   # half the wire's width, in pixels across the wire
    per = pitch / math.sqrt(2)   # distance between parallel wires

    def wires(t):
        d = np.abs((t / math.sqrt(2) + per / 2) % per - per / 2)      # distance to the nearest wire
        return d

    d1, d2 = wires(xx + yy), wires(xx - yy)
    cover = np.clip(half + 0.5 - np.minimum(d1, d2), 0, 1)
    # a wire is round: lighter along its middle, and one set passes over the other
    shade = 26 + 30 * np.clip(1 - np.minimum(d1, d2) / half, 0, 1) ** 2
    rgba = np.zeros((n, n, 4), np.uint8)
    rgba[..., 0] = shade
    rgba[..., 1] = shade
    rgba[..., 2] = shade + 3
    rgba[..., 3] = np.round(cover * 255)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, "desk_stuff_mesh.png"))


# ---- sticky notes --------------------------------------------------------------
S = 3                            # supersampling
T = 512                          # one tile


def squiggle(rng, x, y, width, height):
    """Points of one cursive-looking 'word' starting at (x, y) on the baseline."""
    # A looping cycloid, like a row of joined-up e's and l's: each loop gets its own
    # height (some tall, some dropping below the line) and its own fatness.
    pts = []
    n = max(2, int(width / (height * 0.7)))           # loops
    pitch = width / n
    tall = [rng.choice((0.55, 0.6, 0.7, 0.7, 1.0, 1.7, 1.9)) * rng.uniform(0.85, 1.1) for _ in range(n)]
    drop = [rng.random() < 0.14 for _ in range(n)]
    fat = [rng.uniform(0.1, 0.75) for _ in range(n)]
    steps = 18
    for k in range(n):
        for i in range(steps + (1 if k == n - 1 else 0)):
            th = 2 * math.pi * i / steps
            px = x + pitch * (k + th / (2 * math.pi)) - pitch * fat[k] * math.sin(th) + height * 0.25 * (1 - math.cos(th)) / 2 * tall[k]
            lift = (1 - math.cos(th)) / 2 * height * tall[k]
            py = y + lift * 0.8 if drop[k] else y - lift
            pts.append((px, py))
    return pts


def stroke(d, pts, colour, width):
    d.line(pts, fill=colour, width=width, joint="curve")
    r = width / 2
    for px, py in (pts[0], pts[-1]):
        d.ellipse([px - r, py - r, px + r, py + r], fill=colour)


def scribble_line(d, rng, x, y, width, height, colour, pen):
    end = x + width
    while x < end - height * 1.5:
        w = min(rng.uniform(1.6, 5.0) * height, end - x)
        stroke(d, squiggle(rng, x, y + rng.uniform(-1, 1) * height * 0.08, w, height), colour, pen)
        x += w + height * rng.uniform(0.7, 1.1)


def paper(colour, rng):
    """A note's face: the colour, a hair darker toward the glued edge, with faint fibre noise."""
    n = T * S
    base = np.empty((n, n, 3), np.float64)
    base[:] = colour
    ramp = np.linspace(0.975, 1.0, n)[:, None, None]          # top (glued) edge a little darker
    noise = np.random.default_rng(rng.randint(0, 10 ** 6)).normal(0, 1.6, (n // 6, n // 6, 1))
    noise = np.asarray(Image.fromarray(np.uint8(np.clip(noise[..., 0] * 8 + 128, 0, 255))).resize((n, n), Image.BICUBIC), np.float64)
    base = base * ramp + (noise[..., None] - 128) / 8
    return Image.fromarray(np.uint8(np.clip(base, 0, 255)), "RGB")


def note_list(rng):
    """Yellow: a short to-do list, boxes down the left, two of them ticked."""
    img = paper((247, 228, 112), rng)
    d = ImageDraw.Draw(img)
    ink = (34, 48, 120)
    pen = 5 * S
    h = 30 * S
    y = 118 * S
    stroke(d, squiggle(rng, 70 * S, 78 * S, 230 * S, 40 * S), ink, pen + S)          # a heading
    d.line([66 * S, 92 * S, 318 * S, 88 * S], fill=ink, width=pen - S)                # underlined
    for row in range(5):
        y += 66 * S
        bx, by, bs = 62 * S, y - 28 * S, 28 * S
        jit = [rng.uniform(-2, 2) * S for _ in range(8)]
        box = [(bx + jit[0], by + jit[1]), (bx + bs + jit[2], by + jit[3]), (bx + bs + jit[4], by + bs + jit[5]), (bx + jit[6], by + bs + jit[7])]
        d.line(box + [box[0]], fill=ink, width=pen - S, joint="curve")
        if row in (0, 2):
            stroke(d, [(bx + 4 * S, by + 12 * S), (bx + 12 * S, by + 24 * S), (bx + 36 * S, by - 12 * S)], ink, pen)
        scribble_line(d, rng, 116 * S, y, rng.uniform(210, 330) * S, h, ink, pen)
    return img


def note_scribble(rng):
    """Pink: three lines and a circled word."""
    img = paper((246, 146, 184), rng)
    d = ImageDraw.Draw(img)
    ink = (38, 38, 44)
    pen = 5 * S
    y = 150 * S
    for row in range(3):
        scribble_line(d, rng, 70 * S, y, rng.uniform(250, 370) * S, 34 * S, ink, pen)
        y += 84 * S
    cx, cy, rx, ry = 330 * S, 420 * S, 98 * S, 40 * S
    stroke(d, squiggle(rng, cx - 62 * S, cy + 14 * S, 124 * S, 30 * S), ink, pen)
    ring = [(cx + rx * math.cos(a) * (1 + 0.05 * math.sin(3 * a)), cy + ry * math.sin(a)) for a in [i * 2.2 * math.pi / 60 - 2.4 for i in range(61)]]
    stroke(d, ring, ink, pen - S)
    return img


def note_doodle(rng):
    """Blue: an arrow, a star and one scribbled line."""
    img = paper((150, 206, 236), rng)
    d = ImageDraw.Draw(img)
    ink = (30, 34, 44)
    pen = 6 * S
    scribble_line(d, rng, 80 * S, 190 * S, 340 * S, 44 * S, ink, pen)
    stroke(d, [(90 * S, 330 * S), (180 * S, 318 * S), (290 * S, 326 * S)], ink, pen)           # arrow
    stroke(d, [(258 * S, 300 * S), (292 * S, 326 * S), (262 * S, 356 * S)], ink, pen)
    star = []
    for i in range(6):
        a = -math.pi / 2 + i * 4 * math.pi / 5
        star.append((390 * S + 52 * S * math.cos(a), 332 * S + 52 * S * math.sin(a)))
    stroke(d, star, ink, pen - S)
    return img


def notes():
    rng = random.Random(7)
    sheet = Image.new("RGB", (2 * T * S, 2 * T * S))
    sheet.paste(note_list(rng), (0, 0))
    sheet.paste(note_scribble(rng), (T * S, 0))
    sheet.paste(note_doodle(rng), (0, T * S))
    sheet.paste(paper((247, 228, 112), rng), (T * S, T * S))
    sheet.resize((2 * T, 2 * T), Image.LANCZOS).save(os.path.join(OUT, "desk_stuff_notes.png"))


# ---- washi tape ----------------------------------------------------------------
def washi():
    # Once around the roll (129 mm) by the tape's width (14 mm): 20 stripes, so it tiles.
    w, h = 480 * S, 48 * S
    img = Image.new("RGB", (w, h), (226, 112, 92))               # coral
    d = ImageDraw.Draw(img)
    step = 24 * S
    for i in range(-3, w // step + 3):                            # cream diagonal stripes
        x = i * step
        d.polygon([(x, h), (x + 9 * S, h), (x + 9 * S + h, 0), (x + h, 0)], fill=(246, 232, 210))
    d.rectangle([0, 0, w, 3 * S], fill=(210, 98, 80))
    d.rectangle([0, h - 3 * S, w, h], fill=(210, 98, 80))
    img.resize((w // S, h // S), Image.LANCZOS).save(os.path.join(OUT, "desk_stuff_washi.png"))


if __name__ == "__main__":
    mesh()
    notes()
    washi()
    print("wrote desk_stuff_mesh.png, desk_stuff_notes.png, desk_stuff_washi.png")
