"""
Cut the artwork on the back of Justin's phone case out of his photo of it
(reference/photos/phone-case.heic, git-ignored) for the phone on the desk
(parts/desk_more.py): the picture inside the case's black bumper, upright.

Needs Pillow and pillow-heif. Writes blender/textures/desk_more_phone.png.
"""
import os

import pillow_heif
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, "reference", "photos", "phone-case.heic")
OUT = os.path.join(ROOT, "blender", "textures", "desk_more_phone.png")

# The picture inside the bumper, in the photo's pixels (the photo is 1093 x 2076, taken straight on).
BOX = (74, 42, 1023, 2035)
SIZE = (512, 1075)

pillow_heif.register_heif_opener()
photo = ImageOps.exif_transpose(Image.open(SOURCE)).convert("RGB")
photo.crop(BOX).resize(SIZE, Image.LANCZOS).save(OUT)
print("wrote", OUT)
