"""
Draws the texture of the running shoes' upper -> blender/textures/shoes_upper.png

The upper in blender/parts/shoes.py is one sheet of mesh, laid out like this:

  u (left to right)   along the shoe, toe to heel: u = distance from the toe / LENGTH
  v (bottom to top)   around it: the lateral wall from the sole up (0 .. V_WALL),
                      the top (V_WALL .. 1 - V_WALL), the medial wall back down.

Forward of the ankle opening the "top" is the toe box and the strip under the
laces (the tongue); behind it the same strip dives into the shoe, so there it is
the collar, the lining and the insole. The numbers below repeat the ones in the
part; change them together.

The white / black colourway: white knit, black eyestay, silver reflective bars.
No maker's mark anywhere.

Run with a Python that has Pillow and numpy.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "blender", "textures", "shoes_upper.png")

LENGTH = 0.290
V_WALL = 9 / 26                       # the wall takes 9 of the sheet's 26 steps on each side
THROAT = 0.0865                       # where the lacing starts, metres from the toe
OPENING = 0.185                       # where the ankle opening starts
EYELETS = [0.093 + 0.0152 * i for i in range(6)]

W, H = 1536, 768
SS = 2                                # drawn at twice the size, then reduced

WHITE = (244, 244, 240)
KNIT_DARK = (228, 228, 224)
OVERLAY = (228, 229, 229)
SEAM = (186, 188, 190)
HOLE = (176, 178, 180)
HOLE_BIG = (138, 141, 145)
BLACK = (23, 23, 25)
SILVER = (150, 156, 164)
COLLAR = (239, 239, 236)
LINING = (208, 209, 210)
INSOLE = (36, 37, 40)
TAPE = (196, 198, 200)
WELT = (208, 209, 208)


def px(x):
    """Metres from the toe -> pixel column."""
    return x / LENGTH * W * SS


def row(v):
    """v (0 at the bottom of the sheet) -> pixel row."""
    return (1.0 - v) * H * SS


def wall_rows(w, side):
    """Height up a wall (0 at the sole, 1 at the eyestay) -> pixel row, for the lateral (0) or medial (1) wall."""
    return row(w * V_WALL) if side == 0 else row(1.0 - w * V_WALL)


def main():
    rng = np.random.default_rng(41)
    img = Image.new("RGB", (W * SS, H * SS), WHITE)
    d = ImageDraw.Draw(img)

    # Knit: fine ribs running along the shoe on the walls and the toe box.
    for y in range(0, H * SS, 7):
        d.line([(0, y), (W * SS, y)], fill=KNIT_DARK, width=2)
    for x in range(0, W * SS, 11):
        d.line([(x, 0), (x, H * SS)], fill=(238, 238, 234), width=1)

    for side in (0, 1):
        # Open-mesh panel on the side: a parallelogram that leans back, with bigger holes.
        def front(w):
            return 0.100 + 0.045 * w

        def rear(w):
            return 0.188 + 0.045 * w

        corners = [(px(front(0.10)), wall_rows(0.10, side)), (px(rear(0.10)), wall_rows(0.10, side)),
                   (px(rear(0.76)), wall_rows(0.76, side)), (px(front(0.76)), wall_rows(0.76, side))]
        d.polygon(corners, fill=(238, 238, 235))
        step = 30
        r = 8.0
        k = 0
        w = 0.15
        while w < 0.73:
            y = wall_rows(w, side)
            x = px(front(w)) + 18 + (step / 2 if k % 2 else 0)
            while x < px(rear(w)) - 14:
                d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=HOLE_BIG)
                x += step
            w += 0.098
            k += 1
        d.line(corners + [corners[0]], fill=SEAM, width=3)

        # Smooth overlay round the heel, with a seam where it meets the knit.
        def heel_edge(w):
            return 0.233 + 0.030 * w ** 1.7      # curved, like a heel counter

        poly = [(px(heel_edge(w)), wall_rows(w, side)) for w in np.linspace(0, 0.80, 12)]
        poly += [(W * SS, wall_rows(0.80, side)), (W * SS, wall_rows(0.0, side))]
        d.polygon(poly, fill=OVERLAY)
        d.line(poly[:12], fill=SEAM, width=3)

        # Padded collar above a seam, from the top eyelet round to the heel.
        band = [(px(0.176), wall_rows(0.80, side)), (W * SS, wall_rows(0.80, side)), (W * SS, wall_rows(1.0, side)), (px(0.176), wall_rows(1.0, side))]
        d.polygon(band, fill=COLLAR)
        d.line(band[:2], fill=SEAM, width=3)

        # Reflective bars: one low on the heel, one on the toe.
        for x0, x1, w0, w1 in ((0.239, 0.263, 0.075, 0.125), (0.013, 0.036, 0.16, 0.23)):
            d.rounded_rectangle([px(x0), min(wall_rows(w0, side), wall_rows(w1, side)), px(x1), max(wall_rows(w0, side), wall_rows(w1, side))],
                                radius=4, fill=SILVER)

        # Welt: a soft grey line where the upper tucks into the sole, so the two
        # whites read as separate pieces. About 1.5 mm of it shows above the foam;
        # the wall is taller at the heel, so there the band is a smaller share of it.
        welt = [(0.0, 0.22), (0.01, 0.20), (0.02, 0.14), (0.035, 0.105), (0.05, 0.09), (0.18, 0.085),
                (0.228, 0.08), (0.25, 0.055), (0.268, 0.04), (0.29, 0.045)]
        d.polygon([(px(x), wall_rows(0.0, side)) for x, _ in welt] + [(px(x), wall_rows(w, side)) for x, w in reversed(welt)], fill=WELT)

        # Eyestay: a black band along the lacing, scalloped round each eyelet.
        y_edge = wall_rows(1.0, side)
        y_low = wall_rows(0.93, side)
        d.polygon([(px(THROAT - 0.004), y_edge), (px(EYELETS[-1] + 0.006), y_edge), (px(EYELETS[-1] + 0.006), y_low), (px(THROAT - 0.001), y_low)], fill=BLACK)
        for x in EYELETS:
            rx = px(0.0046) - px(0)
            yc = wall_rows(0.92, side)
            ry = abs(wall_rows(0.10, 0) - wall_rows(0.0, 0))
            d.ellipse([px(x) - rx, yc - ry, px(x) + rx, yc + ry], fill=BLACK)
        # ... and its edge on the tongue side.
        inner = row(V_WALL + 0.014) if side == 0 else row(1.0 - V_WALL - 0.014)
        d.rectangle([px(THROAT - 0.004), min(y_edge, inner), px(EYELETS[-1] + 0.006), max(y_edge, inner)], fill=BLACK)

    # Toe box: small vent holes over the top and shoulders.
    step = 24
    k = 0
    v = 0.17
    while v < 0.83:
        y = row(v)
        x = px(0.024) + (step / 2 if k % 2 else 0)
        while x < px(0.084):
            xm = x / (W * SS) * LENGTH
            inside = ((xm - 0.054) / 0.034) ** 2 + ((v - 0.5) / 0.36) ** 2 < 1.0
            if inside:
                d.ellipse([x - 4.6, y - 4.6, x + 4.6, y + 4.6], fill=HOLE)
            x += step
        v += 0.027
        k += 1

    # Toe cap: a smooth overlay round the very front.
    d.rectangle([0, 0, px(0.0105), H * SS], fill=OVERLAY)
    d.line([(px(0.0105), 0), (px(0.0105), H * SS)], fill=SEAM, width=3)

    # Tongue, under the laces: plain, a little smoother than the knit, with faint cross ribs.
    t0, t1 = row(V_WALL + 0.014), row(1.0 - V_WALL - 0.014)
    d.rectangle([px(THROAT), min(t0, t1), px(OPENING), max(t0, t1)], fill=(241, 241, 238))
    x = px(THROAT) + 10
    while x < px(OPENING):
        d.line([(x, min(t0, t1)), (x, max(t0, t1))], fill=(232, 232, 229), width=2)
        x += 14
    # The front of the throat, where the tongue is stitched in.
    d.line([(px(THROAT), min(t0, t1)), (px(THROAT), max(t0, t1))], fill=(120, 121, 123), width=5)

    # Inside the ankle opening: collar fabric at the rim, lining below it, the insole at the bottom.
    x0 = px(OPENING)
    for v0, v1, colour in ((V_WALL, 0.395, COLLAR), (0.395, 0.452, LINING), (0.452, 0.548, INSOLE), (0.548, 0.605, LINING), (0.605, 1 - V_WALL, COLLAR)):
        d.rectangle([x0, row(v1), W * SS, row(v0)], fill=colour)

    # Webbing tape up the back of the heel (the pull tab is its top end).
    d.rectangle([px(0.2752), 0, W * SS, H * SS], fill=TAPE)

    img = img.resize((W, H), Image.LANCZOS)

    # A little grain so the white is not dead flat.
    a = np.asarray(img).astype(np.float32)
    grain = rng.normal(0.0, 1.6, a.shape[:2])[:, :, None]
    a = np.clip(a + grain, 0, 255).astype(np.uint8)
    img = Image.fromarray(a).filter(ImageFilter.GaussianBlur(0.4))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
