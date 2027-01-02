"""
Draw the labels and printed faces used by blender/parts/shelf_a.py.

  python blender/tools/make_labels.py      (needs Pillow)

Writes PNGs into blender/textures/. Every design is made up: no real brand
names or logos. Wrap-around labels are drawn with the front panel in the
middle of the image, because the seam of a wrapped label is at the back.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "blender", "textures")
FONTS = "/mnt/c/Windows/Fonts" if os.path.isdir("/mnt/c/Windows/Fonts") else "C:/Windows/Fonts"

LOREM = ("lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore "
         "magna aliqua ut enim ad minim veniam quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo").split()


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def centred(d, cx, y, text, f, fill, spacing=0):
    """Draw text centred on cx, optionally letter-spaced. Returns the y below it."""
    if spacing:
        widths = [d.textlength(ch, font=f) for ch in text]
        x = cx - (sum(widths) + spacing * (len(text) - 1)) / 2
        for ch, w in zip(text, widths):
            d.text((x, y), ch, font=f, fill=fill)
            x += w + spacing
    else:
        d.text((cx - d.textlength(text, font=f) / 2, y), text, font=f, fill=fill)
    box = f.getbbox("Hg")
    return y + box[3]


def greek(d, x, y, w, lines, f, fill, rng, gap=None):
    """A block of small filler text, `lines` lines within width `w`."""
    gap = gap or int(f.size * 1.25)
    for _ in range(lines):
        line = ""
        while True:
            word = rng.choice(LOREM)
            if d.textlength(line + " " + word, font=f) > w:
                break
            line = (line + " " + word).strip()
        d.text((x, y), line, font=f, fill=fill)
        y += gap
    return y


def facts_panel(d, x, y, w, h, rng, ink, title="Supplement Facts"):
    """A boxed nutrition-style table (generic)."""
    d.rectangle((x, y, x + w, y + h), outline=ink, width=3)
    f_t = font("arialbd.ttf", int(min(h * 0.10, w * 0.105)))
    d.text((x + 8, y + 4), title, font=f_t, fill=ink)
    yy = y + int(h * 0.15)
    d.rectangle((x + 6, yy, x + w - 6, yy + 5), fill=ink)
    f_s = font("arial.ttf", max(9, int(h * 0.055)))
    yy += 10
    rows = ["Serving size", "Servings per container", "Amount per serving", "Calories", "Total carbohydrate", "Vitamin C", "Vitamin D", "Zinc", "Sodium"]
    for row in rows:
        if yy + f_s.size + 4 > y + h - 6:
            break
        d.text((x + 8, yy), row, font=f_s, fill=ink)
        val = f"{rng.choice([1, 2, 5, 10, 15, 25, 90, 120])}{rng.choice([' g', ' mg', ' mcg', '%'])}"
        d.text((x + w - 8 - d.textlength(val, font=f_s), yy), val, font=f_s, fill=ink)
        yy += f_s.size + 3
        d.line((x + 6, yy, x + w - 6, yy), fill=ink, width=1)
        yy += 3


def barcode(d, x, y, w, h, rng):
    d.rectangle((x - 6, y - 6, x + w + 6, y + h + 6), fill="#ffffff")
    cx = x
    while cx < x + w:
        bw = rng.choice([2, 2, 3, 4, 6])
        if rng.random() < 0.55:
            d.rectangle((cx, y, min(cx + bw, x + w) - 1, y + h), fill="#111111")
        cx += bw


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print("wrote", name, img.size)


# ---- the wide tub: CREATINE ------------------------------------------------
def tub():
    rng = random.Random(11)
    W, H = 1440, 400
    navy, teal, white = "#14284f", "#19b5b0", "#f5f7fa"
    img = Image.new("RGB", (W, H), navy)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 16), fill=teal)
    d.rectangle((0, H - 34, W, H), fill=teal)
    cx = W // 2
    # front panel
    d.ellipse((cx - 44, 30, cx + 44, 118), outline=white, width=6)          # a made-up mark: a ring with a bar
    d.rectangle((cx - 26, 68, cx + 26, 80), fill=teal)
    centred(d, cx, 126, "PURE MICRONIZED", font("arialbd.ttf", 22), teal, spacing=5)
    centred(d, cx, 152, "CREATINE", font("impact.ttf", 118), white, spacing=3)
    centred(d, cx, 282, "MONOHYDRATE POWDER", font("arialbd.ttf", 27), white, spacing=4)
    d.rounded_rectangle((cx - 190, 322, cx + 190, 358), radius=18, fill=teal)
    centred(d, cx, 327, "5 g PER SERVING  ·  UNFLAVORED", font("arialbd.ttf", 19), navy)
    centred(d, cx, H - 30, "NET WT 16 OZ (454 g)   DIETARY SUPPLEMENT", font("arialbd.ttf", 18), navy, spacing=1)
    # side panels
    facts_panel(d, cx + 330, 34, 300, 318, rng, white)
    f_s = font("arial.ttf", 15)
    d.text((cx - 640, 36), "SUGGESTED USE", font=font("arialbd.ttf", 20), fill=teal)
    y = greek(d, cx - 640, 66, 300, 6, f_s, white, rng)
    d.text((cx - 640, y + 10), "WARNING", font=font("arialbd.ttf", 20), fill=teal)
    greek(d, cx - 640, y + 40, 300, 3, f_s, white, rng)
    barcode(d, cx - 640, 300, 150, 44, rng)
    save(img, "label_tub.png")


# ---- the orange bottle: VITAMIN C GUMMIES ----------------------------------
def gummies():
    rng = random.Random(23)
    W, H = 1024, 370
    cream, orange, deep, green = "#fff6e6", "#f28a1c", "#c9560a", "#3f8f3a"
    img = Image.new("RGB", (W, H), cream)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 26), fill=orange)
    d.rectangle((0, H - 42, W, H), fill=orange)
    cx = W // 2
    centred(d, cx, 38, "IMMUNE SUPPORT", font("arialbd.ttf", 21), green, spacing=5)
    centred(d, cx, 62, "VITAMIN C", font("impact.ttf", 92), deep, spacing=2)
    centred(d, cx, 168, "GUMMIES", font("arialbd.ttf", 50), orange, spacing=10)
    # orange slices
    for ox, oy, r in ((cx - 190, 250, 44), (cx + 190, 250, 44), (cx - 100, 272, 30), (cx + 100, 272, 30)):
        d.ellipse((ox - r, oy - r, ox + r, oy + r), fill=orange, outline=deep, width=3)
        d.ellipse((ox - r + 7, oy - r + 7, ox + r - 7, oy + r - 7), fill="#ffc36b")
        for k in range(8):
            a = math.pi * k / 4
            d.line((ox, oy, ox + (r - 8) * math.cos(a), oy + (r - 8) * math.sin(a)), fill=cream, width=3)
        d.ellipse((ox - 5, oy - 5, ox + 5, oy + 5), fill=cream)
    d.rounded_rectangle((cx - 64, 236, cx + 64, 306), radius=14, fill=green)
    centred(d, cx, 238, "250 mg", font("arialbd.ttf", 30), cream)
    centred(d, cx, 272, "per gummy", font("arial.ttf", 22), cream)
    centred(d, cx, H - 36, "60 GUMMIES  ·  ORANGE FLAVOR", font("arialbd.ttf", 22), cream, spacing=1)
    facts_panel(d, cx + 280, 40, 210, 280, rng, "#3a2a1a")
    f_s = font("arial.ttf", 13)
    d.text((cx - 490, 40), "DIRECTIONS", font=font("arialbd.ttf", 17), fill=deep)
    y = greek(d, cx - 490, 64, 210, 6, f_s, "#3a2a1a", rng)
    d.text((cx - 490, y + 8), "INGREDIENTS", font=font("arialbd.ttf", 17), fill=deep)
    greek(d, cx - 490, y + 32, 210, 3, f_s, "#3a2a1a", rng)
    barcode(d, cx - 490, 268, 120, 40, rng)
    save(img, "label_gummies.png")


# ---- the small jar: DAILY MULTI --------------------------------------------
def multi():
    rng = random.Random(37)
    W, H = 1024, 250
    green, dark, white, lime = "#2f7d4f", "#173d28", "#f7f9f4", "#c8e05a"
    img = Image.new("RGB", (W, H), white)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, H), fill=white)
    cx = W // 2
    d.rectangle((cx - 210, 0, cx + 210, H), fill=green)
    d.rectangle((cx - 210, H - 44, cx + 210, H), fill=dark)
    centred(d, cx, 14, "ONE A DAY", font("arialbd.ttf", 19), lime, spacing=6)
    centred(d, cx, 38, "DAILY", font("impact.ttf", 78), white, spacing=4)
    centred(d, cx, 124, "MULTI", font("impact.ttf", 78), lime, spacing=4)
    centred(d, cx, H - 36, "90 TABLETS", font("arialbd.ttf", 23), white, spacing=3)
    facts_panel(d, cx + 240, 16, 250, 216, rng, dark)
    f_s = font("arial.ttf", 13)
    d.text((cx - 490, 16), "COMPLETE MULTIVITAMIN", font=font("arialbd.ttf", 16), fill=green)
    greek(d, cx - 490, 40, 250, 8, f_s, dark, rng)
    barcode(d, cx - 490, 188, 120, 36, rng)
    save(img, "label_multi.png")


# ---- paperbacks ------------------------------------------------------------
def books():
    rng = random.Random(5)
    # Top book: cover drawn upright (portrait), then turned so the spine is at the bottom of the image.
    W, H = 520, 800
    cover = Image.new("RGB", (W, H), "#e9dcc3")
    d = ImageDraw.Draw(cover)
    d.rectangle((0, 0, W, H), fill="#20465c")
    for k in range(7):                       # layered hills
        y0 = 380 + k * 58
        col = tuple(int(a + (b - a) * k / 6) for a, b in zip((232, 160, 84), (36, 50, 66)))
        pts = [(0, H)] + [(x, y0 + 26 * math.sin(x / (60 + 9 * k) + k * 1.7)) for x in range(0, W + 1, 10)] + [(W, H)]
        d.polygon(pts, fill=col)
    d.ellipse((70, 250, 160, 340), fill="#f3c77a")
    centred(d, W // 2, 60, "THE LONG", font("georgiab.ttf", 58), "#f4ead6", spacing=4)
    centred(d, W // 2, 128, "WAY HOME", font("georgiab.ttf", 58), "#f4ead6", spacing=4)
    centred(d, W // 2, 300, "a novel", font("georgiai.ttf", 26), "#f4ead6")
    centred(d, W // 2, H - 70, "M. A. HOLLIS", font("georgia.ttf", 30), "#f4ead6", spacing=5)
    save(cover.rotate(90, expand=True), "book_cover_top.png")

    def spine(name, size, bg, ink, title, author, mark):
        img = Image.new("RGB", size, bg)
        d = ImageDraw.Draw(img)
        w, h = size
        f = font("georgiab.ttf", int(h * 0.40))
        d.text((int(w * 0.11), int(h * 0.26)), title, font=f, fill=ink)
        f2 = font("georgia.ttf", int(h * 0.30))
        d.text((w - int(w * 0.05) - d.textlength(author, font=f2), int(h * 0.33)), author, font=f2, fill=ink)
        d.rectangle((int(w * 0.03), int(h * 0.2), int(w * 0.03) + int(h * 0.6), int(h * 0.8)), fill=mark)
        save(img, name)

    spine("book_spine_top.png", (800, 72), "#20465c", "#f4ead6", "THE LONG WAY HOME", "HOLLIS", "#e8a054")
    spine("book_spine_bottom.png", (840, 104), "#b5432f", "#f7efe2", "PLAIN STATISTICS", "R. OKAFOR", "#f7efe2")


# ---- the desk clock's face -------------------------------------------------
def clock():
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    d.ellipse((4, 4, S - 4, S - 4), fill="#f6f3ea")
    f = font("arialbd.ttf", 54)
    for n in range(1, 13):
        a = math.radians(n * 30 - 90)
        x, y = c + 190 * math.cos(a), c + 190 * math.sin(a)
        t = str(n)
        box = d.textbbox((0, 0), t, font=f)
        d.text((x - (box[2] + box[0]) / 2, y - (box[3] + box[1]) / 2), t, font=f, fill="#1c1c1e")
    for m in range(60):
        a = math.radians(m * 6)
        r0 = 236 if m % 5 else 228
        d.line((c + r0 * math.cos(a), c + r0 * math.sin(a), c + 246 * math.cos(a), c + 246 * math.sin(a)), fill="#1c1c1e", width=3 if m % 5 else 6)

    def hand(angle_deg, length, width, fill):
        a = math.radians(angle_deg - 90)
        d.line((c - 28 * math.cos(a), c - 28 * math.sin(a), c + length * math.cos(a), c + length * math.sin(a)), fill=fill, width=width)

    hand(10 * 30 + 4, 120, 14, "#1c1c1e")      # 10:08
    hand(8 * 6, 178, 9, "#1c1c1e")
    hand(36 * 6, 196, 3, "#c6392c")
    d.ellipse((c - 13, c - 13, c + 13, c + 13), fill="#1c1c1e")
    d.ellipse((c - 5, c - 5, c + 5, c + 5), fill="#c6392c")
    save(img, "clock_face.png")


# ---- the etched wording on the plaque --------------------------------------
def plaque():
    W, H = 900, 260
    img = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    ink = (255, 255, 255, 235)
    d.line((W / 2 - 170, 14, W / 2 + 170, 14), fill=ink, width=3)
    y = centred(d, W / 2, 34, "VOLUNTEER SERVICE AWARD", font("georgiab.ttf", 46), ink, spacing=2)
    y = centred(d, W / 2, y + 26, "presented in grateful recognition of", font("georgiai.ttf", 36), ink)
    y = centred(d, W / 2, y + 10, "dedicated service to patients and families", font("georgiai.ttf", 36), ink)
    d.line((W / 2 - 170, y + 40, W / 2 + 170, y + 40), fill=ink, width=3)
    save(img, "plaque_text.png")


if __name__ == "__main__":
    tub()
    gummies()
    multi()
    books()
    clock()
    plaque()
