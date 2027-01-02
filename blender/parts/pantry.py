"""
The tea and coffee stash along the back of the bookshelf's lower shelf.
Decoration, not clickable.

Left half: three tea-bag cartons stacked flat (the top one open, with the
envelopes showing under its lid), and a round tea tin standing on a fourth
carton set on end, a loose envelope left on its lid. Right half: three coffee
bags, a kraft tin-tie bag, a matte black pouch with a sealed top, and a navy
bag that is half used and rolled down.

Swim gear and running shoes stand in front of all this, so only what rises
above about z = -0.18 shows from the front: the labels sit high on purpose.
The website's opening camera stands well to the right (x = -0.23), so the
shelf's right side panel hides whatever is at the back right of about
x = -0.49: the row is packed toward the left to keep the navy bag's label
clear of it.

Every printed face comes from one sheet, blender/textures/pantry_atlas.png,
drawn by blender/tools/make_pantry.py. REGIONS below is the same table as in
that script: change both together. The designs are made up, with no real
brands on them.
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector

ATLAS = "blender/textures/pantry_atlas.png"
SHEET = (2048, 1776)
# name: (left, top, width, height) in sheet pixels.
REGIONS = {
    "green_front": (16, 16, 750, 450),
    "cham_front": (782, 16, 750, 450),
    "earl_front": (16, 482, 750, 450),
    "mint_front": (782, 482, 750, 450),
    "green_top": (16, 948, 750, 390),
    "inside": (782, 948, 750, 390),
    "tin": (16, 1354, 900, 396),
    "sachet": (932, 1354, 360, 396),
    "espresso": (1548, 16, 432, 600),
    "house": (1548, 632, 396, 456),
    "origin": (1548, 1104, 396, 456),
}

FLOOR = -0.29            # the lower shelf's surface
LIFT = 0.0003            # how far a print floats above the surface it is on
CARTON = (0.125, 0.065, 0.075)   # a 20-bag carton: length, depth, height


class Prints:
    """Collects every printed face into one mesh, so they share one material."""

    def __init__(self, kit):
        self.bm = bmesh.new()
        self.uv = kit.uv_layer(self.bm)

    def grid(self, pts, region, sub=(0.0, 0.0, 1.0, 1.0), st=None):
        """
        A sheet through pts[row][column] (rows from the bottom of the picture
        up, columns from its left). `sub` picks part of the region as
        (s0, t0, s1, t1); `st` gives each point its own place in the picture.
        """
        left, top, w, h = REGIONS[region]
        rows, cols = len(pts), len(pts[0])
        verts = [[self.bm.verts.new(p) for p in row] for row in pts]

        def uv(j, i):
            s, t = st[j][i] if st else (i / (cols - 1), j / (rows - 1))
            s = sub[0] + (sub[2] - sub[0]) * s
            t = sub[1] + (sub[3] - sub[1]) * t
            return ((left + s * w) / SHEET[0], 1.0 - (top + (1.0 - t) * h) / SHEET[1])

        for j in range(rows - 1):
            for i in range(cols - 1):
                face = self.bm.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
                for loop, (jj, ii) in zip(face.loops, ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))):
                    loop[self.uv].uv = uv(jj, ii)

    def quad(self, origin, u, v, region, sub=(0.0, 0.0, 1.0, 1.0)):
        """A flat print: `origin` is the picture's bottom-left corner, `u` and `v` its bottom and left edges."""
        o, u, v = Vector(origin), Vector(u), Vector(v)
        self.grid([[o, o + u], [o + v, o + u + v]], region, sub)


def slab(kit, name, size, matrix, centre=(0, 0, 0), tilt=0.0):
    """A box of `size` centred on `centre` in the frame `matrix`, tipped `tilt` radians about its own X axis."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    m = matrix @ Matrix.Translation(centre) @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def frame(x, y, z, turn):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z")


# ---- tea ---------------------------------------------------------------------

def carton(kit, prints, name, x, y, z, turn, colour, front, on_end=False):
    """
    A tea-bag carton with its middle at (x, y) and its underside at z. Lying
    flat, its long printed face is to the viewer; `on_end` stands it on a short
    end, so the same face reads bottom to top. Returns its frame and size.
    """
    length, depth, height = CARTON
    size = (height, depth, length) if on_end else (length, depth, height)
    m = frame(x, y, z, turn)
    box = slab(kit, name, size, m, (0, 0, size[2] / 2))
    kit.add(box, material=kit.mat(name, colour, 0.55), bevel=0.0008, smooth=40)
    e = 0.0009           # the print stops just short of the rounded edges
    fy = -size[1] / 2 - LIFT
    if on_end:
        prints.quad(m @ Vector((size[0] / 2 - e, fy, e)), m.to_3x3() @ Vector((0, 0, size[2] - 2 * e)),
                    m.to_3x3() @ Vector((-(size[0] - 2 * e), 0, 0)), front)
    else:
        prints.quad(m @ Vector((-size[0] / 2 + e, fy, e)), m.to_3x3() @ Vector((size[0] - 2 * e, 0, 0)),
                    m.to_3x3() @ Vector((0, 0, size[2] - 2 * e)), front)
    return m, size


def open_lid(kit, prints, m, size, colour):
    """The top carton's lid, hinged at the back and propped open by the envelopes standing in the box."""
    length, depth, height = size
    rot = m.to_3x3()
    card = kit.mat("pantry_card_inner", "#cdc6b4", 0.8)
    angle = math.radians(21)
    c, s = math.cos(angle), math.sin(angle)
    thick = 0.0007
    e = 0.0009
    # Looking down into the box.
    prints.quad(m @ Vector((-length / 2 + e, -depth / 2 + e, height + LIFT)), rot @ Vector((length - 2 * e, 0, 0)),
                rot @ Vector((0, depth - 2 * e, 0)), "inside")
    # The lid: a card hinged along the back top edge.
    hinge = m @ Matrix.Translation((0, depth / 2, height)) @ Matrix.Rotation(-angle, 4, "X")
    lid = slab(kit, "pantry_green_lid", (length, depth, thick), hinge, (0, -depth / 2, thick / 2))
    kit.add(lid, material=card)
    prints.quad(hinge @ Vector((-length / 2, -depth, thick + LIFT)), hinge.to_3x3() @ Vector((length, 0, 0)),
                hinge.to_3x3() @ Vector((0, depth, 0)), "green_top")
    # The tuck flap hanging from the lid's front edge, printed side out.
    flap = slab(kit, "pantry_green_flap", (length - 0.004, thick, 0.014), hinge, (0, -depth - thick / 2, -0.007 + thick), tilt=math.radians(-8))
    kit.add(flap, material=kit.mat("pantry_green_carton", colour, 0.55))
    # Tops of the envelopes standing in the box, in two rows.
    rng = random.Random(4)
    tall = 0.066
    for row, x0 in enumerate((-0.0605, 0.0005)):
        for k in range(4):
            y = -depth / 2 + 0.006 + k * 0.0125 + rng.uniform(-0.002, 0.002)
            limit = (depth / 2 - y) * s / c - 0.003          # stay under the lid
            up = min(rng.uniform(0.007, 0.016), limit)
            if up < 0.004:
                continue
            lean = rng.uniform(-0.003, 0.003)
            dx = rng.uniform(-0.0015, 0.0015)
            skew = rng.uniform(-0.0012, 0.0012)
            prints.quad(m @ Vector((x0 + dx, y, height + LIFT)), rot @ Vector((0.060, 0, skew)), rot @ Vector((0, lean, up)),
                        "sachet", sub=(0.0, 1.0 - up / tall, 1.0, 1.0))


def tea_tin(kit, prints, x, y, z, turn):
    """A round slip-lid tea tin, 75 mm across and 100 mm tall, with a wrap-around paper label."""
    r = 0.0375
    body = kit.lathe("pantry_tin", [(0.0, 0.0012), (r - 0.004, 0.0012), (r - 0.003, 0.0), (r - 0.0009, 0.0), (r, 0.0009), (r, 0.0800)],
                     steps=40, location=(x, y, z), cap=False)
    kit.add(body, material=kit.mat("pantry_tin_red", "#7a1c22", 0.35), smooth=40)
    rl = r + 0.0009
    lid = kit.lathe("pantry_tin_lid", [(rl, 0.0790), (rl + 0.0004, 0.0800), (rl, 0.0812), (rl, 0.0972), (rl - 0.0006, 0.0990), (rl - 0.0018, 0.1000),
                                       (rl - 0.0040, 0.1000), (rl - 0.0052, 0.0988), (0.0, 0.0988)],
                    steps=40, location=(x, y, z), cap=False)
    kit.add(lid, material=kit.mat("pantry_tin_lid", "#b39650", 0.32), smooth=40)
    # The label: 150 mm of the tin's 236 mm girth, its front panel facing the viewer.
    rp = r + LIFT
    arc = 0.150 / r
    steps = 26
    cols = []
    for i in range(steps + 1):
        a = -math.pi / 2 - arc / 2 + arc * i / steps + turn
        cols.append((x + rp * math.cos(a), y + rp * math.sin(a)))
    z0, z1 = z + 0.0070, z + 0.0730
    prints.grid([[Vector((cx, cy, zz)) for cx, cy in cols] for zz in (z0, z1)], "tin")
    # A loose tea-bag envelope left lying on the lid, puffed a little by the bag inside.
    a = 0.2
    u = Vector((math.cos(a), math.sin(a), 0.0)) * 0.060
    v = Vector((-math.sin(a), math.cos(a), 0.0)) * 0.066
    corner = Vector((x + 0.003, y - 0.004, z + 0.1000 + LIFT)) - u / 2 - v / 2
    n = 4
    prints.grid([[corner + u * (i / n) + v * (j / n) + Vector((0, 0, 0.0022 * math.sin(math.pi * i / n) * math.sin(math.pi * j / n)))
                  for i in range(n + 1)] for j in range(n + 1)], "sachet")


# ---- coffee ------------------------------------------------------------------

class Bag:
    """
    A filled soft bag. Its outline at each height is a rounded rectangle whose
    half-depth `b` and roundness `n` come from `keys`, a list of
    (height, width factor, b, n) from the base up: boxy on its flat bottom,
    bulging where the coffee sits, pinched flat at the top. Slow ripples on
    the front and back keep it from looking like a box.

    The front is made of straight columns `label_w` wide in all, so a label can
    sit exactly on it: label() copies those points, and build() can print
    straight onto them. `taper` is the height where the bag starts to narrow
    toward its closed top; the film wrinkles from there up.
    """
    FRONT = 12           # faces across the label's width
    AROUND = 30          # faces around the rest of the outline

    def __init__(self, width, keys, label_w, at, turn, seed, taper, lean=0.0, twist=0.0):
        self.width, self.keys, self.label_w, self.taper = width, keys, label_w, taper
        self.base = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(-lean, 4, "X")
        self.turn, self.lean, self.twist = turn, lean, twist
        rng = random.Random(seed)
        self.phase = [rng.uniform(0, 2 * math.pi) for _ in range(12)]    # where each ripple starts, so no two bags match

    def section(self, z):
        keys = self.keys
        z = min(max(z, keys[0][0]), keys[-1][0])
        for (z0, a0, b0, n0), (z1, a1, b1, n1) in zip(keys, keys[1:]):
            if z <= z1:
                t = (z - z0) / (z1 - z0)
                t = t * t * (3 - 2 * t)
                return (self.width / 2 * (a0 + (a1 - a0) * t), b0 + (b1 - b0) * t, n0 + (n1 - n0) * t)

    def ripple(self, x, z, back):
        p = self.phase[4:8] if back else self.phase[0:4]
        # Folds that run in toward the pinched top from both shoulders.
        t = min(max((z - self.taper) / 0.02, 0.0), 1.0)
        folds = 0.0017 * t * t * (3 - 2 * t) * math.sin(2 * math.pi * (abs(x) + 0.55 * z) / 0.026 + self.phase[10 + back])
        return (0.0016 * math.sin(2 * math.pi * x / 0.075 + p[0]) * math.sin(2 * math.pi * z / 0.12 + p[1])
                + 0.0007 * math.sin(2 * math.pi * x / 0.034 + p[2]) * math.sin(2 * math.pi * z / 0.05 + p[3]) + folds)

    def point(self, x, y, z, a, b):
        """Ripple a point of the outline, then twist the bag about its axis."""
        swell = abs(y) / b * min(1.0, z / 0.02) * min(1.0, b / 0.012)
        y += math.copysign(swell * self.ripple(x, z, y > 0), y)
        t = self.twist * z
        c, s = math.cos(t), math.sin(t)
        return Vector((x * c - y * s, x * s + y * c, z))

    def front_y(self, x, z):
        a, b, n = self.section(z)
        return -b * (1.0 - abs(x / a) ** n) ** (1.0 / n)

    def ring(self, z):
        """The outline at height z, in the bag's own frame: the front columns left to right, then round the back."""
        a, b, n = self.section(z)
        half = self.label_w / 2
        pts = []
        for j in range(self.FRONT + 1):
            x = -half + self.label_w * j / self.FRONT
            pts.append(self.point(x, self.front_y(x, z), z, a, b))
        phi = math.acos((half / a) ** (n / 2))
        for k in range(1, self.AROUND):
            th = -phi + (math.pi + 2 * phi) * k / self.AROUND
            c, s = math.cos(th), math.sin(th)
            x = a * math.copysign(abs(c) ** (2 / n), c)
            y = b * math.copysign(abs(s) ** (2 / n), s)
            # The sides wander a little too, each in its own way.
            side = self.phase[8] if x > 0 else self.phase[9]
            x *= 1.0 + 0.016 * math.sin(2 * math.pi * z / 0.10 + side) * (abs(x) / a) ** 4 * min(1.0, z / 0.02)
            pts.append(self.point(x, y, z, a, b))
        return pts

    def build(self, kit, name, rows, material, printed=None):
        """
        Skin the bag through its outlines at the heights in `rows`. `printed`
        is (first row, last row, region, material) for a design printed on the
        film itself: those front faces take the sheet's material.
        """
        bm = bmesh.new()
        uv = kit.uv_layer(bm)
        rings = [[bm.verts.new(self.base @ p) for p in self.ring(z)] for z in rows]
        n = len(rings[0])
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                face = bm.faces.new([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]])
                corners = ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))
                if printed and printed[0] <= k < printed[1] and i < self.FRONT:
                    left, top, w, h = REGIONS[printed[2]]
                    z0, z1 = rows[printed[0]], rows[printed[1]]
                    face.material_index = 1
                    for loop, (ii, kk) in zip(face.loops, corners):
                        s, t = ii / self.FRONT, (rows[kk] - z0) / (z1 - z0)
                        loop[uv].uv = ((left + s * w) / SHEET[0], 1.0 - (top + (1.0 - t) * h) / SHEET[1])
                else:
                    for loop, (ii, kk) in zip(face.loops, corners):
                        loop[uv].uv = (ii / n, kk / (len(rings) - 1))
        for ring in (rings[0], rings[-1]):
            face = bm.faces.new(ring)
            for loop in face.loops:
                loop[uv].uv = (0.5, 0.5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = kit.obj_from_bmesh(name, bm)
        # Two materials are appended by hand: kit.add(material=...) would reset which face uses which.
        obj.data.materials.append(material)
        if printed:
            obj.data.materials.append(printed[3])
        kit.add(obj, smooth=50)
        return obj

    def label(self, prints, rows, region):
        """A print on the front between the first and last of `rows` (which must be rows of the bag itself)."""
        pts, st = [], []
        for z in rows:
            a, b, n = self.section(z)
            half = self.label_w / 2
            row = []
            for j in range(self.FRONT + 1):
                x = -half + self.label_w * j / self.FRONT
                row.append(self.base @ self.point(x, self.front_y(x, z) - LIFT - 0.0001, z, a, b))
            pts.append(row)
            st.append([(j / self.FRONT, (z - rows[0]) / (rows[-1] - rows[0])) for j in range(self.FRONT + 1)])
        prints.grid(pts, region, st=st)

    def top_frame(self, z):
        """A frame on the bag's axis at height z, following its turn, lean and twist."""
        return self.base @ Matrix.Rotation(self.twist * z, 4, "Z") @ Matrix.Translation((0, 0, z))

    def valve(self, kit, name, z, material):
        """The one-way valve: a small button on the front, lying on the bag's slope there."""
        a, b, n = self.section(z)
        p = self.base @ self.point(0.0, self.front_y(0.0, z), z, a, b)
        slope = math.atan2(self.front_y(0.0, z + 0.004) - self.front_y(0.0, z - 0.004), 0.008)
        v = kit.lathe(name, [(0.0, 0.0015), (0.0021, 0.0015), (0.0025, 0.0010), (0.0060, 0.0010), (0.0072, 0.0017), (0.0080, 0.0012), (0.0085, -0.0004)],
                      steps=20, cap=False)
        v.matrix_world = (Matrix.Translation(p) @ Matrix.Rotation(self.turn, 4, "Z")
                          @ Matrix.Rotation(math.pi / 2 - slope - self.lean, 4, "X"))
        kit.add(v, material=material, smooth=50)


def tin_tie(kit, name, m, half, y_front, z, depth, material):
    """A tin tie: a flat strip across the folded top, its two ends bent back round the sides."""
    strip = slab(kit, name, (half * 2 + 0.002, 0.001, 0.0065), m, (0, y_front - 0.0005, z))
    kit.add(strip, material=material, bevel=0.0003, bevel_segments=1)
    for tag, side in (("l", -1), ("r", 1)):
        end = slab(kit, f"{name}_{tag}", (0.001, depth, 0.0065), m, (side * (half + 0.0006), y_front + depth / 2 - 0.001, z + side * 0.0004), tilt=side * 0.05)
        kit.add(end, material=material, bevel=0.0003, bevel_segments=1)


def kraft_bag(kit, prints):
    """A full 12 oz side-gusset bag in kraft paper: top folded over twice and held by a black tin tie."""
    kraft = kit.mat("pantry_kraft", "#b38a59", 0.85)
    width = 0.086
    bag = Bag(width, [(0.000, 0.94, 0.0235, 4.0), (0.004, 1.00, 0.0258, 4.5), (0.050, 1.02, 0.0288, 3.4), (0.110, 1.02, 0.0278, 3.0),
                      (0.150, 1.02, 0.0245, 2.8), (0.175, 1.01, 0.0150, 2.5), (0.190, 1.00, 0.0065, 2.2), (0.198, 1.00, 0.0035, 2.0)],
              label_w=0.062, at=(-0.680, 0.252, FLOOR), turn=0.06, seed=31, taper=0.150, lean=0.012, twist=0.25)
    rows = [0.0, 0.004, 0.030, 0.064, 0.0966, 0.1145, 0.1323, 0.1502, 0.168, 0.180, 0.190, 0.198]
    bag.build(kit, "pantry_kraft_bag", rows, kraft)
    bag.label(prints, rows[4:9], "house")
    bag.valve(kit, "pantry_kraft_valve", 0.1815, kit.mat("pantry_kraft_valve", "#a27b4e", 0.5))
    m = bag.top_frame(0.198)
    half = width / 2 + 0.001
    fold = slab(kit, "pantry_kraft_fold", (half * 2, 0.0080, 0.021), m, (0, -0.0022, 0.0085), tilt=math.radians(7))
    kit.add(fold, material=kraft, bevel=0.003, bevel_segments=3, smooth=50)
    tin_tie(kit, "pantry_kraft_tie", m, half, -0.0076, 0.0105, 0.013, kit.mat("pantry_tie_black", "#1b1a19", 0.5))


def black_pouch(kit, sheet):
    """A flat-bottom pouch in matte black film, printed on the front, with a heat-sealed fin along the top."""
    black = kit.mat("pantry_black", "#161617", 0.6)
    width = 0.088
    bag = Bag(width, [(0.000, 0.94, 0.0225, 5.0), (0.004, 1.00, 0.0245, 5.5), (0.050, 1.015, 0.0268, 4.0), (0.120, 1.01, 0.0255, 3.4),
                      (0.165, 1.01, 0.0205, 3.0), (0.195, 1.01, 0.0090, 2.4), (0.208, 1.01, 0.0022, 2.0)],
              label_w=0.068, at=(-0.597, 0.191, FLOOR), turn=-0.09, seed=37, taper=0.165, lean=0.02, twist=-0.2)
    rows = [0.0, 0.004, 0.030, 0.058, 0.0856, 0.1045, 0.1234, 0.1422, 0.1611, 0.180, 0.190, 0.200, 0.208]
    bag.build(kit, "pantry_black_pouch", rows, black, printed=(4, 9, "espresso", sheet))
    bag.valve(kit, "pantry_black_valve", 0.1915, kit.mat("pantry_black_valve", "#232325", 0.35))
    m = bag.top_frame(0.208)
    width = width * 1.01
    fin = slab(kit, "pantry_black_fin", (width, 0.0016, 0.0155), m, (0, 0, 0.0070))
    kit.add(fin, material=black, bevel=0.0005, bevel_segments=1)
    # The crimp lines of the heat seal.
    for i in range(3):
        rib = slab(kit, f"pantry_black_crimp_{i}", (width - 0.001, 0.0022, 0.0011), m, (0, 0, 0.0040 + i * 0.0034))
        kit.add(rib, material=black, bevel=0.0003, bevel_segments=1)


def navy_bag(kit, prints):
    """A half-used side-gusset bag in navy paper, rolled down to the coffee and held shut by its tin tie."""
    navy = kit.mat("pantry_navy", "#1f2d50", 0.7)
    width = 0.084
    bag = Bag(width, [(0.000, 0.94, 0.0235, 4.0), (0.004, 1.00, 0.0258, 4.5), (0.045, 1.02, 0.0288, 3.4), (0.100, 1.02, 0.0275, 3.0),
                      (0.128, 1.02, 0.0262, 2.8), (0.146, 1.02, 0.0190, 2.5), (0.156, 1.01, 0.0095, 2.2), (0.162, 1.01, 0.0045, 2.0)],
              label_w=0.062, at=(-0.521, 0.252, FLOOR), turn=0.09, seed=43, taper=0.128, lean=-0.015, twist=0.3)
    rows = [0.0, 0.004, 0.030, 0.056, 0.0806, 0.0985, 0.1163, 0.1342, 0.152, 0.158, 0.162]
    bag.build(kit, "pantry_navy_bag", rows, navy)
    bag.label(prints, rows[4:9], "origin")
    # The roll: the emptied top of the bag wound forward into a flattened tube.
    m = bag.top_frame(0.162)
    length = width + 0.004
    r = 0.0105
    roll = kit.lathe("pantry_navy_roll", [(0.0, -length / 2), (r * 0.72, -length / 2), (r * 0.93, -length / 2 + 0.0008), (r, -length / 2 + 0.0022),
                                           (r, length / 2 - 0.0022), (r * 0.93, length / 2 - 0.0008), (r * 0.72, length / 2), (0.0, length / 2)],
                     steps=20, cap=False)
    roll.matrix_world = m @ Matrix.Translation((0, -0.0035, 0.0085)) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Diagonal((1.0, 0.78, 1.0, 1.0))
    kit.add(roll, material=navy, smooth=50)
    tin_tie(kit, "pantry_navy_tie", m, length / 2, -0.0035 - r * 0.78 - 0.0002, 0.0088, 0.015, kit.mat("pantry_tie_cream", "#ddd2b4", 0.6))


def build(kit):
    prints = Prints(kit)

    # Teas: three cartons stacked flat, none quite square to the one below.
    h = CARTON[2]
    carton(kit, prints, "pantry_earl_carton", -0.8745, 0.2470, FLOOR, 0.020, "#45547f", "earl_front")
    carton(kit, prints, "pantry_cham_carton", -0.8760, 0.2425, FLOOR + h, -0.030, "#efc84e", "cham_front")
    m, size = carton(kit, prints, "pantry_green_carton", -0.8730, 0.2455, FLOOR + 2 * h, 0.034, "#5c9440", "green_front")
    open_lid(kit, prints, m, size, "#5c9440")
    # A fourth carton on end, with the tea tin standing on it.
    carton(kit, prints, "pantry_mint_carton", -0.7675, 0.2440, FLOOR, -0.040, "#2f9c8a", "mint_front", on_end=True)
    tea_tin(kit, prints, -0.7668, 0.2425, FLOOR + CARTON[0], 0.10)

    # Coffee: the black pouch stands a little forward of the other two and overlaps them.
    sheet = kit.mat("pantry_print", "#ffffff", 0.6, image_path=ATLAS)
    kraft_bag(kit, prints)
    navy_bag(kit, prints)
    black_pouch(kit, sheet)

    kit.add(kit.obj_from_bmesh("pantry_prints", prints.bm), material=sheet, smooth=40)
