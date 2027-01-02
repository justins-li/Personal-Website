"""
Make the lighter oak the furniture uses: blender/textures/oak_light.jpg, from
public/textures/wood_diff.jpg (Poly Haven oak_veneer_01, CC0). The source is a
little dark and orange next to the pale dorm furniture, so it is brightened,
slightly desaturated and its contrast kept.

  python blender/tools/oak_light.py
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "public", "textures", "wood_diff.jpg")
DST = os.path.join(ROOT, "blender", "textures", "oak_light.jpg")

TARGET = np.array([203.0, 169.0, 124.0])   # mean colour of the result (sRGB)
CONTRAST = 1.0

img = np.asarray(Image.open(SRC).convert("RGB").resize((1024, 1024), Image.LANCZOS)).astype(np.float64)
mean = img.reshape(-1, 3).mean(0)
out = (img - mean) * CONTRAST * (TARGET / mean) + TARGET
os.makedirs(os.path.dirname(DST), exist_ok=True)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(DST, quality=92)
print("wrote", DST, "mean", out.reshape(-1, 3).mean(0).round(1))
