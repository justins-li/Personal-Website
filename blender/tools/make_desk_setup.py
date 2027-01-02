"""
Draw the legends of the keyboard on the desk (parts/desk_setup.py).

  python blender/tools/make_desk_setup.py      (needs Pillow)

Writes blender/textures/desk_setup_keys.png, 1024 x 512:

  the top 384 px   the key tops, laid out as the keyboard is seen from above: 18 key units
                   across, 6 rows of 64 px. Each key has the cell its width gives it, filled
                   with the key's colour; the flat top of the cap takes the cell less a margin
                   of MARGIN all round, so that a neighbour's colour never bleeds onto it.
  the bottom 128 px one square of each key colour, in the order of COLOURS: the sides of the
                   caps are pinned to the middle of theirs.

KEYS, COLOURS, MARGIN and the size of a cap's top must stay in step with parts/desk_setup.py.

Nothing on it is anybody's mark: the legends are letters, digits, words and plain arrows, the
two system keys carry a diamond and a little list, and the escape key is a harlequin pattern.
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")
FONTS = "/mnt/c/Windows/Fonts" if os.path.isdir("/mnt/c/Windows/Fonts") else "C:/Windows/Fonts"

# ---- shared with parts/desk_setup.py ---------------------------------------------------
# One list per row, from the function row down. A key is (legend, width in key units, colour);
# a bare number is a gap of that many units.
KEYS = [
    [("esc", 1, "art"), 0.25, ("F1", 1, "a"), ("F2", 1, "a"), ("F3", 1, "a"), ("F4", 1, "a"), 0.25,
     ("F5", 1, "m"), ("F6", 1, "m"), ("F7", 1, "m"), ("F8", 1, "m"), 0.25,
     ("F9", 1, "a"), ("F10", 1, "a"), ("F11", 1, "a"), ("F12", 1, "a"), 0.25, ("Print", 1, "m")],
    [("~ `", 1, "a"), ("! 1", 1, "a"), ("@ 2", 1, "a"), ("# 3", 1, "a"), ("$ 4", 1, "a"), ("% 5", 1, "a"), ("^ 6", 1, "a"),
     ("& 7", 1, "a"), ("* 8", 1, "a"), ("( 9", 1, "a"), (") 0", 1, "a"), ("_ -", 1, "a"), ("+ =", 1, "a"), ("back", 2, "m"),
     ("Insert", 1, "m"), ("Home", 1, "m"), ("PgUp", 1, "m")],
    [("Tab", 1.5, "m"), ("Q", 1, "a"), ("W", 1, "a"), ("E", 1, "a"), ("R", 1, "a"), ("T", 1, "a"), ("Y", 1, "a"), ("U", 1, "a"),
     ("I", 1, "a"), ("O", 1, "a"), ("P", 1, "a"), ("{ [", 1, "a"), ("} ]", 1, "a"), ("| \\", 1.5, "m"),
     ("Delete", 1, "m"), ("End", 1, "m"), ("PgDn", 1, "m")],
    [("Caps lock", 1.75, "m"), ("A", 1, "a"), ("S", 1, "a"), ("D", 1, "a"), ("F", 1, "a"), ("G", 1, "a"), ("H", 1, "a"), ("J", 1, "a"),
     ("K", 1, "a"), ("L", 1, "a"), (": ;", 1, "a"), ("\" '", 1, "a"), ("enter", 2.25, "teal")],
    [("shift", 2.25, "m"), ("Z", 1, "a"), ("X", 1, "a"), ("C", 1, "a"), ("V", 1, "a"), ("B", 1, "a"), ("N", 1, "a"), ("M", 1, "a"),
     ("< ,", 1, "a"), ("> .", 1, "a"), ("? /", 1, "a"), ("shift", 2.75, "m"), 1.0, ("up", 1, "pink")],
    [("Control", 1.25, "m"), ("super", 1.25, "m"), ("Alt", 1.25, "m"), ("", 6.25, "a"), ("Alt", 1.25, "m"), ("Fn", 1.25, "m"),
     ("menu", 1.25, "m"), ("Control", 1.25, "m"), ("left", 1, "lilac"), ("down", 1, "yellow"), ("right", 1, "blue")],
]
# the key colours, in the order of their squares along the bottom of the sheet
COLOURS = dict(a="#e3e2de", m="#d3d2ce", teal="#8ccfc4", pink="#f0b3bb", lilac="#dbb5dd", yellow="#eedc8c", blue="#a7d3df", art="#172523")
COLS, ROW_PX, SHEET = 18, 64, (1024, 512)
MARGIN = 0.1                     # of a one-unit cell, on every side of a cap's top
PITCH = 18.0                     # mm from key to key
TOP_LESS, TOP_DEPTH = 7.0, 12.2  # a cap's flat top is its width in mm less TOP_LESS, by TOP_DEPTH
# -------------------------------------------------------------------------------------------

S = 4                            # supersampling of the sheet
K = 24                           # pixels per mm when a legend is drawn
PALE, RED, DARK = (233, 231, 225), (226, 98, 108), (70, 70, 80)


def rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def font(mm, weight="SemiBold SemiCondensed"):
    """Bahnschrift (a plain DIN face) with capitals about 0.7 * mm tall."""
    size = round(mm * K)
    try:
        f = ImageFont.truetype(os.path.join(FONTS, "bahnschrift.ttf"), size)
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
        return f
    except OSError:
        try:
            return ImageFont.truetype(os.path.join(FONTS, "arialbd.ttf"), size)
        except OSError:
            return ImageFont.load_default(size)


def text(d, xy, s, f, ink, anchor="mm"):
    d.text((xy[0] * K, xy[1] * K), s, font=f, fill=ink, anchor=anchor)


def arrow(d, cx, cy, size, heading, ink, width=0.55):
    """A plain arrow: a stem and a head, `size` mm long, pointing along `heading` ('up', 'left', ...)."""
    dx, dy = dict(up=(0, -1), down=(0, 1), left=(-1, 0), right=(1, 0))[heading]
    px, py = -dy, dx
    h = size / 2
    tip = (cx + dx * h, cy + dy * h)
    tail = (cx - dx * h, cy - dy * h)
    neck = (cx + dx * (h - size * 0.42), cy + dy * (h - size * 0.42))
    d.line([(tail[0] * K, tail[1] * K), (neck[0] * K, neck[1] * K)], fill=ink, width=round(width * K))
    wing = size * 0.36
    d.polygon([(tip[0] * K, tip[1] * K), ((neck[0] + px * wing) * K, (neck[1] + py * wing) * K),
               ((neck[0] - px * wing) * K, (neck[1] - py * wing) * K)], fill=ink)


def legend(label, colour, w, h):
    """The top of one cap, w x h mm, as an image K pixels to the mm."""
    base = rgb(COLOURS[colour])
    img = Image.new("RGB", (round(w * K), round(h * K)), base)
    d = ImageDraw.Draw(img)
    ink = PALE if colour == "art" else DARK
    left = 1.1                                           # where the words start

    if label == "":
        pass
    elif label == "esc":                                 # a harlequin of teal on black
        a, b = 2.75, 3.05                                # a lozenge's width and height; they touch at their points
        teal = rgb("#6fd0c2")
        for j in range(-3, 4):
            for i in range(-3, 4):
                cx, cy = w / 2 + i * a, h / 2 + j * b
                d.polygon([(cx * K, (cy - b / 2) * K), ((cx + a / 2) * K, cy * K), (cx * K, (cy + b / 2) * K), ((cx - a / 2) * K, cy * K)], fill=teal)
        rim = 0.7
        d.rectangle([0, 0, img.width, rim * K], fill=base)
        d.rectangle([0, img.height - rim * K, img.width, img.height], fill=base)
        d.rectangle([0, 0, rim * K, img.height], fill=base)
        d.rectangle([img.width - rim * K, 0, img.width, img.height], fill=base)
    elif label in ("up", "down", "left", "right"):
        arrow(d, w / 2, h / 2, 5.2, label, ink, 0.8)
    elif label == "back":
        arrow(d, left + 1.6, h * 0.33, 3.2, "left", ink)
        text(d, (left + 4.2, h * 0.33), "Backspace", font(3.0), ink, "lm")
    elif label == "enter":
        arrow(d, left + 2.1, h * 0.36, 4.2, "left", ink)
        d.line([((left + 4.2) * K, (h * 0.36 - 1.7) * K), ((left + 4.2) * K, h * 0.36 * K)], fill=ink, width=round(0.55 * K))
        text(d, (left + 5.6, h * 0.36), "Enter", font(3.3), ink, "lm")
    elif label == "shift":                               # an outlined arrow, then the word
        cx, cy, s = left + 1.7, h * 0.36, 1.7
        pts = [(cx, cy - s), (cx + s, cy), (cx + s * 0.45, cy), (cx + s * 0.45, cy + s), (cx - s * 0.45, cy + s), (cx - s * 0.45, cy), (cx - s, cy)]
        d.line([(x * K, y * K) for x, y in pts + pts[:1]], fill=ink, width=round(0.42 * K), joint="curve")
        text(d, (left + 4.6, h * 0.36), "Shift", font(3.0), ink, "lm")
    elif label == "super":                               # a diamond
        cx, cy, s = w / 2, h * 0.42, 2.1
        pts = [(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)]
        d.line([(x * K, y * K) for x, y in pts + pts[:1]], fill=RED, width=round(0.5 * K), joint="curve")
    elif label == "menu":                                # a little list
        cx, cy = w / 2, h * 0.42
        for k in (-1, 0, 1):
            d.line([((cx - 1.9) * K, (cy + k * 1.25) * K), ((cx + 1.9) * K, (cy + k * 1.25) * K)], fill=RED, width=round(0.5 * K))
    elif len(label) == 1:                                # a letter
        text(d, (w * 0.42, h * 0.43), label, font(6.4), ink)
    elif len(label) == 3 and label[1] == " ":            # two signs, the shifted one above
        for sign, y, size in ((label[0], 0.27, 4.3), (label[2], 0.70, 4.5)):
            text(d, (w * 0.40, h * y), sign, font(size + (0.9 if sign in "`'\",.;:^~-_" else 0.0)), ink)
    elif label[0] == "F" and label[1:].isdigit():
        text(d, (w * 0.45, h * 0.38), label, font(3.7), ink)
    elif w < 13:                                         # a word on a one-unit key
        text(d, (w / 2, h * 0.36), label, font(2.9, "SemiBold Condensed"), ink)
    else:                                                # a word on a wide key, at its left
        text(d, (left, h * 0.34), label, font(3.0), RED if label == "Tab" else ink, "lm")
    return img


def sheet():
    big = Image.new("RGB", (SHEET[0] * S, SHEET[1] * S), (0, 0, 0))
    d = ImageDraw.Draw(big)
    unit = SHEET[0] / COLS                               # pixels of the sheet to a key unit
    count = 0
    for r, row in enumerate(KEYS):
        u = 0.0
        for item in row:
            if not isinstance(item, tuple):
                u += item
                continue
            label, width, colour = item
            x0, x1, y0, y1 = u * unit, (u + width) * unit, r * ROW_PX, (r + 1) * ROW_PX
            d.rectangle([round(x0 * S), round(y0 * S), round(x1 * S) - 1, round(y1 * S) - 1], fill=rgb(COLOURS[colour]))
            box = [round((x0 + MARGIN * unit) * S), round((y0 + MARGIN * ROW_PX) * S), round((x1 - MARGIN * unit) * S), round((y1 - MARGIN * ROW_PX) * S)]
            top = legend(label, colour, width * PITCH - TOP_LESS, TOP_DEPTH)
            big.paste(top.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS), (box[0], box[1]))
            u += width
            count += 1
        assert u <= COLS + 1e-6, f"row {r} is {u} units wide"
    side = SHEET[0] // len(COLOURS)
    for i, colour in enumerate(COLOURS.values()):
        d.rectangle([i * side * S, len(KEYS) * ROW_PX * S, (i + 1) * side * S - 1, SHEET[1] * S - 1], fill=rgb(colour))
    path = os.path.join(OUT, "desk_setup_keys.png")
    big.resize(SHEET, Image.LANCZOS).save(path, optimize=True)
    print("wrote", path, f"({count} keys)")


if __name__ == "__main__":
    sheet()
