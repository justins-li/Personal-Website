"""
Draw the mirrored lens of the swim goggles in blender/parts/swim_gear.py.

  python blender/tools/make_swim_gear.py      (needs Pillow and numpy)

Writes blender/textures/swim_gear_lens.png. The room's lighting is baked as
diffuse light only, so a mirror coating cannot shine by itself: its look is
painted here instead. A dark blue-grey lens, lighter at the top where it would
reflect the room, with one soft streak of light across it.
"""
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "blender", "textures")

W, H = 256, 160


def rgb(value):
    value = value.lstrip("#")
    return np.array([int(value[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def lens():
    y, x = np.mgrid[0:H, 0:W].astype(np.float64)
    u, v = x / (W - 1), y / (H - 1)          # v = 0 is the top of the image

    # Top to bottom: steel blue down to a near-black navy.
    top, mid, low = rgb("#46628a"), rgb("#1f3152"), rgb("#0c1422")
    t = v[..., None]
    img = np.where(t < 0.45, top + (mid - top) * (t / 0.45), mid + (low - mid) * ((t - 0.45) / 0.55))

    # A soft streak of reflected light, running down to the right.
    d = (v - 0.30) - 0.22 * (u - 0.5)
    streak = np.exp(-(d / 0.085) ** 2) * 0.42
    # A second, fainter one lower down.
    d2 = (v - 0.62) - 0.22 * (u - 0.5)
    streak += np.exp(-(d2 / 0.04) ** 2) * 0.12
    img = img + (rgb("#a9c4e6") - img) * streak[..., None]

    # Darker toward the rim, where the lens curves away.
    r = np.hypot((u - 0.5) / 0.5, (v - 0.5) / 0.5)
    img *= (1.0 - 0.30 * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None]

    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(1.2))
    out.save(os.path.join(OUT, "swim_gear_lens.png"))


if __name__ == "__main__":
    lens()
    print("wrote swim_gear_lens.png")
