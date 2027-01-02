"""
Draw the silver club mark for the water bottle (blender/parts/bottle.py).

  python blender/tools/make_bottle.py        # needs Pillow and numpy

Reads public/stickers/hdag.png (the club's logo, supplied by Justin: a black
mark on a white sticker) and writes blender/textures/bottle_hdag_silver.png:
the mark alone, in a light brushed silver on a transparent ground, the way a
logo is laser-engraved or silver-printed on a black bottle. The sticker's
white field is dropped, so the black bottle shows through the mark's gaps.
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, "public", "stickers", "hdag.png")
OUT = os.path.join(ROOT, "blender", "textures", "bottle_hdag_silver.png")

SCALE = 2                # upscale, so the curved edges stay clean in the close-up
MARGIN = 8               # transparent pixels kept around the mark (source pixels)
SILVER_TOP = (232, 234, 238)
SILVER_BOTTOM = (186, 190, 197)


def smoothstep(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def main():
    src = np.asarray(Image.open(SOURCE).convert("RGBA")).astype(np.float32) / 255.0
    lum = src[..., :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    # The mark is what is dark and opaque in the sticker.
    mark = src[..., 3] * (1.0 - lum)

    ys, xs = np.nonzero(mark > 0.5)
    y0, y1 = max(ys.min() - MARGIN, 0), min(ys.max() + 1 + MARGIN, mark.shape[0])
    x0, x1 = max(xs.min() - MARGIN, 0), min(xs.max() + 1 + MARGIN, mark.shape[1])
    mark = mark[y0:y1, x0:x1]

    h, w = mark.shape
    big = Image.fromarray((mark * 255).astype(np.uint8)).resize((w * SCALE, h * SCALE), Image.LANCZOS)
    alpha = smoothstep(np.asarray(big).astype(np.float32) / 255.0, 0.30, 0.70)
    H, W = alpha.shape

    # Brushed silver: lighter at the top, with faint vertical streaks.
    rng = np.random.default_rng(7)
    t = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    t = t * t * (3.0 - 2.0 * t)
    top, bottom = np.array(SILVER_TOP, np.float32), np.array(SILVER_BOTTOM, np.float32)
    rgb = top[None, None, :] * (1.0 - t[..., None]) + bottom[None, None, :] * t[..., None]
    rgb = np.repeat(rgb, W, axis=1)
    streaks = rng.normal(0.0, 1.0, W).astype(np.float32)
    kernel = np.ones(3, np.float32) / 3.0
    streaks = np.convolve(streaks, kernel, mode="same") * 5.0
    band = np.sin(np.linspace(0.0, 3.0 * np.pi, W, dtype=np.float32)) * 3.0     # a slow sheen across the mark
    rgb = np.clip(rgb + (streaks + band)[None, :, None], 0, 255)

    out = np.dstack([rgb, alpha[..., None] * 255.0]).astype(np.uint8)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(out, "RGBA").save(OUT, optimize=True)
    print(f"wrote {OUT}  {W} x {H}  height/width = {H / W:.4f}")


if __name__ == "__main__":
    main()
