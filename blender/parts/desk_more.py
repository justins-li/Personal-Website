"""
The rest of what lies on the desk, kept tidy around the computer (the laptop, and the monitor,
keyboard and cables of desk_setup.py). All decoration.

  left of the laptop     a mug of coffee on a felt coaster, and at the front a closed notebook
                         with a phone lying face down on it and a pen beside the phone; an
                         earbud case by the notebook
  between the laptop     a flip calendar at the back, beside the laptop's screen, and a running
  and the monitor        watch laid face up with its band opened out flat, beside the laptop; the
                         website paints the time on its display (the material marked `live`)
  right of the keyboard  the mouse, and on the printed draft of papers.py a highlighter; a small
                         succulent at the foot of the monitor's stand, and a calculator put away
                         under the monitor's right-hand end
  the right end          three textbooks lying in a stack with headphones standing on them, and
                         behind them, in front of the lamp, a file holder of folders

Each thing is modelled in its own frame (x across, y away from the viewer, z up from the desk)
and then turned and moved into the room. The website's camera stands low and well to the left
of the right end, so the books show it their spines. `keep_clear` checks everything against
what other parts put on the desk. The textures come from blender/tools/make_desk_more.py.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import papers

N = "desk_more_"
TEX = "blender/textures/desk_more_"

# ---- where things stand: x, y in metres, then a turn about Z in degrees ----------------
COASTER = (-0.296, 0.030)
MUG_HANDLE = -55                     # which way the mug's handle points
CALENDAR = (0.282, 0.212, 0)         # it shows right of the laptop's screen
NOTEBOOK = (-0.250, -0.200, -90)     # squared to the desk, its spine away from the viewer
PHONE = (0.004, 0.018, 94)           # on the notebook, in the notebook's frame
PEN = (-0.080, -0.043, 0)            # beside the phone, in the notebook's frame: its tip, and the way it lies from there
MOUSE = (0.755, -0.168, 4)
EARBUDS = (-0.125, -0.258, 8)
CALCULATOR = (0.884, 0.1675, 0)
HIGHLIGHTER = (0.0975, -0.035, 90)   # in the draft's right margin, in the page's frame: its foot, and the way it lies from there
WATCH = (0.283, 0.025, -7)           # the middle of its case; the turn swings 12 o'clock from the wall toward the bottle, so that it reads from the viewer's left
SUCCULENT = (0.757, 0.000)           # at the foot of the monitor's stand
BOOKS = (1.151, -0.1025, -90)         # the spines face left, toward the viewer's side of the desk
HEADPHONES = (0.000, 0.000, -60, 0.0004)     # on the books, from the top book's centre
HOLDER = (1.128, 0.084, -90)         # in front of the lamp, its low front toward whoever sits at the keyboard

# ---- what nothing here may touch (metres) -------------------------------------------------
# The desk, less a margin; behind y = CABLES[0][2] its back edge belongs to the cables.
X0, X1, Y0, Y1 = -0.350, 1.250, -0.298, 0.290
GAP = 0.015                          # kept clear of the monitor, the keyboard, the bottle and the lamp
LAPTOP_GAP, LAPTOP_LID = 0.02, 0.08  # kept clear of the laptop (kit.LAPTOP); how far its open lid leans back
MONITOR = dict(head=(0.425, 0.975, 0.100, 0.165), under=0.05,       # x0, x1, y0, y1 of its head; how tall a thing under it may be
               plate=(0.57, 0.83, 0.06, 0.27))                      # its stand's base plate
KEYBOARD = (0.37, 0.71, -0.235, -0.085)
CABLES = ((-0.20, 1.27, 0.255, 0.295),                              # along the back of the desk
          (0.40, 0.70, -0.085, 0.100))                              # from the keyboard to the monitor
CABLE_LEFT = (-0.24, 0.0, -0.05)     # the laptop's cable leaves its left side and goes round behind it: nothing between these x, behind this y
BOTTLE = (0.372, 0.12, 0.04)
LAMP = dict(base=(1.19, 0.21, 0.06),                                # x, y, radius
            bar=(0.92, 1.27, 0.20, 0.265), under=0.20,              # its light bar hangs at z = 0.36: what stands under it is lit hard, so nothing tall
            cable=(1.23, 0.23))                                     # right of this x and behind this y lies its cable
LEAF = (-0.31, 0.195, 0.06)          # a leaf of the trailing plant lies on the desk left of this x, behind this y, below this z
PAPER = dict(x=papers.CENTRE[0], y=papers.CENTRE[1], w=0.236, d=0.300, turn=papers.TURN)    # the draft, with room for its fanned sheets
NEIGHBOURS = ("desk_stuff_", "papers_", "bottle_")                  # other parts' things, where they are in the scene
ON_PAPER = (N + "highlighter",)      # what lies on the draft on purpose

# the tiles of desk_more_atlas.png: left, top, right, bottom in pixels of 512
TILES = dict(
    spine_a=(0, 0, 512, 64),
    spine_b=(0, 64, 512, 112),
    spine_c=(0, 112, 512, 168),
    cover=(0, 176, 256, 376),
    display=(264, 176, 424, 232),
    label=(0, 384, 128, 440),
)


def tile(key):
    """A tile's corner UVs (u0, v0, u1, v1), pulled in a little so that its neighbours do not bleed in."""
    x0, y0, x1, y1 = TILES[key]
    e = 0.75
    return ((x0 + e) / 512, 1 - (y1 - e) / 512, (x1 - e) / 512, 1 - (y0 + e) / 512)


# ---- helpers ----------------------------------------------------------------------
def place(obj, m):
    """Move an object's mesh (the object itself stays at the origin)."""
    obj.data.transform(m)
    obj.data.update()
    return obj


def block(kit, name, size, m):
    """A box of `size`, its centre where `m` puts the origin."""
    return place(kit.box(name, size), m)


def at(x, y, turn=0.0, z=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def move(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def spin(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def lying(x, y, z, heading, roll=0.0):
    """Lays down a thing modelled along +z: its foot at (x, y), its axis z above the desk and pointing along `heading`."""
    return Matrix.Translation((x, y, z)) @ spin("Z", heading) @ spin("Y", 90) @ spin("Z", roll)


def tube(kit, name, pts, rs, rn=None, sides=6, up=(0, 0, 1), closed=False):
    """
    A wire through 3D points. Its section is an ellipse: `rs` across (level with
    the plane whose normal is `up`) and `rn` along `up`. `closed` joins the ends.
    """
    rn = rn or rs
    bm = bmesh.new()
    kit.uv_layer(bm)
    pts = [Vector(p) for p in pts]
    n = len(pts)
    upv = Vector(up)
    rings = []
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        b = pts[(i + 1) % n] if closed else pts[min(i + 1, n - 1)]
        t = (b - a).normalized()
        side = t.cross(upv).normalized()
        nrm = side.cross(t).normalized()
        rings.append([bm.verts.new(p + side * (math.cos(2 * math.pi * k / sides) * rs) + nrm * (math.sin(2 * math.pi * k / sides) * rn))
                      for k in range(sides)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for k in range(sides):
            l = (k + 1) % sides
            bm.faces.new([a[k], a[l], b[l], b[k]])
    if not closed:
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def loft(kit, name, rings):
    """Skin a list of closed rings (each the same number of points) and cap both ends."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(list(reversed(vs[0])))
    bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def blob(kit, name, shape, around=16, rows=10):
    """A sphere pushed into shape: `shape(x, y, z)` takes a point of the unit sphere to where it belongs."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    bmesh.ops.create_uvsphere(bm, u_segments=around, v_segments=rows, radius=1.0)
    for v in bm.verts:
        v.co = Vector(shape(*v.co.normalized()))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def slab(kit, name, w, d, h, r, n=4):
    """A plate with rounded corners lying flat: w along x, d along y, from z = 0 up to h."""
    outline = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            outline.append((sx * (w / 2 - r) + r * math.cos(a), sy * (d / 2 - r) + r * math.sin(a)))
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    lo = [bm.verts.new((x, y, 0.0)) for x, y in outline]
    hi = [bm.verts.new((x, y, h)) for x, y in outline]
    faces = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        faces.append(bm.faces.new([lo[i], lo[j], hi[j], hi[i]]))
    for f in faces:
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x / w + 0.5, loop.vert.co.y / d + 0.5)
    return kit.obj_from_bmesh(name, bm)


def flat(kit, name, w, d, uv=(0.0, 0.0, 1.0, 1.0)):
    """A rectangle lying flat and facing up, its image upright when +y is its top. `uv` = (u0, v0, u1, v1)."""
    bm = bmesh.new()
    layer = kit.uv_layer(bm)
    u0, v0, u1, v1 = uv
    f = bm.faces.new([bm.verts.new((sx * w / 2, sy * d / 2, 0.0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for loop, st in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
        loop[layer].uv = st
    return kit.obj_from_bmesh(name, bm)


def flatten(kit, obj, area=2e-4):
    """Apply an object's bevel, then shade its large faces flat so that only the rounded edges catch the light."""
    kit.apply_modifiers(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for f in bm.faces:
        if f.calc_area() > area:
            f.smooth = False
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def squircle(a, b, n=20, power=2.6):
    """A rounded-square outline of half-sizes a and b."""
    pts = []
    for i in range(n):
        c, s = math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)
        pts.append((math.copysign(abs(c) ** (2 / power), c) * a, math.copysign(abs(s) ** (2 / power), s) * b))
    return pts


def disc(kit, name, radius, steps=48, hole=0.0, spread=False):
    """
    A flat disc facing +z, or a flat ring if `hole` is the radius of what is cut from its middle. `spread` lays its
    bounding square over the whole image: u runs along +x and v along +y, so the image is upright when +y is its top.
    """
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    around = [(math.cos(2 * math.pi * i / steps), math.sin(2 * math.pi * i / steps)) for i in range(steps)]
    rim = [bm.verts.new((radius * c, radius * s, 0.0)) for c, s in around]
    if hole:
        inner = [bm.verts.new((hole * c, hole * s, 0.0)) for c, s in around]
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new([rim[i], rim[j], inner[j], inner[i]])
    else:
        bm.faces.new(rim)
    if spread:
        for f in bm.faces:
            for loop in f.loops:
                loop[uv].uv = (loop.vert.co.x / (2 * radius) + 0.5, loop.vert.co.y / (2 * radius) + 0.5)
    return kit.obj_from_bmesh(name, bm)


def strap(kit, name, stations, ease=0.7):
    """
    A flat band through `stations`, each (its middle, its width, its thickness): it lies level across its width, the
    upper edges of its section are rounded and the lower ones eased, and both ends are capped.
    """
    bm = bmesh.new()
    kit.uv_layer(bm)
    mids = [Vector(p) for p, _, _ in stations]
    last = len(mids) - 1
    rings = []
    for i, (p, (_, w, h)) in enumerate(zip(mids, stations)):
        t = (mids[min(i + 1, last)] - mids[max(i - 1, 0)]).normalized()
        side = t.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(t)
        a, b = w / 2, h / 2
        e = min(ease, 0.6 * a, 0.6 * b)
        i = a - e - min(0.6, 0.3 * a)               # inside this the top is flat, and shaded flat
        half = ((i, b), (a - e, b), (a - 0.3 * e, b - 0.3 * e), (a, b - e), (a, e - b), (a - e, -b))
        rings.append([bm.verts.new(p + side * sx + up * sz) for sx, sz in half + tuple((-sx, sz) for sx, sz in reversed(half))])
    for ra, rb in zip(rings, rings[1:]):
        for j in range(len(ra)):
            l = (j + 1) % len(ra)
            bm.faces.new([ra[j], ra[l], rb[l], rb[j]])
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def patches(kit, name, outlines):
    """Flat marks facing up, all in one object: each of `outlines` is the list of points round one of them."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    for outline in outlines:
        bm.faces.new([bm.verts.new(p) for p in outline])
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    return kit.obj_from_bmesh(name, bm)


class Maker:
    """What every thing needs to build itself: the kit, and this part's way of registering and of naming materials."""

    def __init__(self, kit):
        self.kit = kit

    def reg(self, obj, material, smooth=None, bevel=None):
        return self.kit.add(obj, group="objects", material=material, smooth=smooth, bevel=bevel)

    def mat(self, tag, colour, rough=0.6, **more):
        return self.kit.mat(N + tag, colour, rough, **more)

    def stick(self, name, pieces, m, squash=1.0, clip=None):
        """Build a pen from lathed pieces (tag, material, profile, steps) modelled along +z, and put it where `m` says."""
        pre = Matrix.Diagonal((1, squash, 1, 1))
        objs = []
        for tag, material, profile, steps in pieces:
            o = self.kit.lathe(f"{N}{name}_{tag}", profile, steps=steps, cap=False)
            objs.append(self.reg(place(o, m @ pre), material, smooth=40))
        if clip:
            material, size, where = clip
            o = self.kit.box(f"{N}{name}_clip", size)
            objs.append(self.reg(place(o, m @ pre @ Matrix.Translation(where)), material))
        return self.kit.join(objs, N + name)


# ---- left of the laptop ------------------------------------------------------------------
def mug(k, x, y, handle):
    """A glazed mug of black coffee on a round felt coaster. The handle is modelled at +x."""
    kit = k.kit
    here = at(x, y)
    pad = 0.0042
    o = kit.lathe(N + "coaster", [(0, 0), (0.0485, 0), (0.05, 0.0012), (0.05, 0.003), (0.0485, pad), (0, pad)], steps=36)
    k.reg(place(o, here), k.mat("coaster", "#4b5058", 0.95, sheen=0.3), smooth=40)

    here = at(x, y, handle, pad)
    glaze = k.mat("mug", "#c8674c", 0.35, coat=0.4)
    R, H, fill = 0.041, 0.094, 0.079
    wall = [(0, 0.0014), (R - 0.0075, 0.0014), (R - 0.007, 0), (R - 0.0045, 0), (R - 0.0012, 0.0018), (R, 0.0065), (R, H - 0.003),
            (R - 0.0006, H - 0.0009), (R - 0.0017, H), (R - 0.0029, H - 0.0009), (R - 0.0036, H - 0.003), (R - 0.004, fill - 0.001)]
    parts = [k.reg(place(kit.lathe(N + "mug_wall", wall, steps=40, cap=False), here), glaze, smooth=40)]
    # the paler glaze inside: a thin lining let into the wall above the coffee
    lining = [(R - 0.0035, fill - 0.001), (R - 0.0043, fill - 0.001), (R - 0.0043, H - 0.0035), (R - 0.0035, H - 0.0035), (R - 0.0035, fill - 0.001)]
    parts.append(k.reg(place(kit.lathe(N + "mug_lining", lining, steps=40, cap=False), here), k.mat("mug_inside", "#efe8da", 0.35, coat=0.4), smooth=40))
    coffee = [(0, fill - 0.003), (R - 0.0044, fill - 0.003), (R - 0.0044, fill), (0, fill)]
    parts.append(k.reg(place(kit.lathe(N + "mug_coffee", coffee, steps=40), here), k.mat("coffee", "#33200f", 0.12, coat=0.6), smooth=40))
    # the handle: a C whose ends are let into the wall
    loop = [(R - 0.002 + 0.029 * math.cos(a), 0.0, 0.048 + 0.027 * math.sin(a)) for a in [math.radians(90 - 15 * i) for i in range(13)]]
    o = tube(kit, N + "mug_handle", loop, 0.0045, 0.007, sides=8, up=(0, 1, 0))
    parts.append(k.reg(place(o, here), glaze, smooth=60))
    kit.join(parts, N + "mug")


def calendar(k, x, y, turn):
    """A flip calendar: a tent of dark card, the pages hung over its front on a wire spiral."""
    kit = k.kit
    W, H, half = 0.115, 0.140, 0.034
    L = math.hypot(half, H)
    lean = math.degrees(math.atan2(half, H))
    card = k.mat("calendar_card", "#2b2d31", 0.8)
    here = at(x, y, turn, 0.0003)
    front = move(0, -half / 2, H / 2) @ spin("X", -lean)
    back = move(0, half / 2, H / 2) @ spin("X", lean)
    parts = []
    for tag, m in (("front", front), ("back", back)):
        parts.append(k.reg(place(kit.box(f"{N}calendar_{tag}", (W, 0.002, L)), here @ m), card))
    parts.append(k.reg(block(kit, N + "calendar_base", (W, 2 * half - 0.006, 0.0016), here @ move(0, 0, 0.0008)), card))
    ph = 0.116                                      # the pages, 4 mm short of the top of the card
    hang = move(0, 0, L / 2 - 0.004 - ph / 2)
    o = kit.box(N + "calendar_pages", (W - 0.008, 0.003, ph))
    parts.append(k.reg(place(o, here @ front @ hang @ move(0, -0.0025, 0)), k.mat("paper", "#efe9da", 0.9)))
    o = flat(kit, N + "calendar_page", W - 0.008, ph)
    parts.append(k.reg(place(o, here @ front @ hang @ move(0, -0.0043, 0) @ spin("X", 90)),
                       k.mat("calendar_page", "#f4f1e9", 0.8, image_path=TEX + "calendar.png")))
    wire = k.mat("wire", "#1c1c1f", 0.35)
    r = 0.0078
    for i in range(12):                             # the spiral: one loop through each punched hole
        cx = (i - 5.5) * (W - 0.008) * 0.0824
        loop = [(cx, r * math.cos(2 * math.pi * j / 10), H - 0.001 + r * math.sin(2 * math.pi * j / 10)) for j in range(10)]
        o = tube(kit, f"{N}calendar_loop_{i}", loop, 0.00065, sides=4, up=(1, 0, 0), closed=True)
        parts.append(k.reg(place(o, here), wire, smooth=60))
    kit.join(parts, N + "calendar")


def notebook(k, x, y, turn, phone_at):
    """
    A hardback notebook, closed, its elastic round it and its ribbon hanging out; a phone lies face down on it.
    Returns the notebook's frame and the height of its cover.
    """
    kit = k.kit
    W, D, board, leaves = 0.185, 0.130, 0.0018, 0.0104
    top = 2 * board + leaves
    here = at(x, y, turn)
    cloth = k.mat("notebook", "#d3a030", 0.62)
    parts = []
    for tag, z in (("back", 0.0), ("front", board + leaves)):
        o = k.reg(place(slab(kit, f"{N}notebook_{tag}", W, D, board, 0.005), here @ move(0, 0, z)), cloth, smooth=40, bevel=0.0005)
        parts.append(flatten(kit, o))
    o = kit.box(N + "notebook_spine", (0.0035, D - 0.010, top))
    parts.append(k.reg(place(o, here @ move(-W / 2 + 0.00175, 0, top / 2)), cloth, bevel=0.0008))
    o = slab(kit, N + "notebook_leaves", W - 0.0065, D - 0.005, leaves, 0.003)
    parts.append(k.reg(place(o, here @ move(0.0007, 0, board)), k.mat("paper", "#efe9da", 0.9), smooth=40))
    band = k.mat("elastic", "#1a1a1c", 0.8)
    bx = W / 2 - 0.022
    parts.append(k.reg(place(kit.box(N + "notebook_band", (0.006, D + 0.0008, 0.0005)), here @ move(bx, 0, top + 0.00025)), band))
    for tag, sy in (("near", -1), ("far", 1)):
        o = kit.box(f"{N}notebook_band_{tag}", (0.006, 0.0005, top + 0.0005))
        parts.append(k.reg(place(o, here @ move(bx, sy * (D / 2 + 0.00025), (top + 0.0005) / 2)), band))
    edge = -D / 2
    ribbon = [(-0.034, edge + 0.006, 0.0072), (-0.034, edge - 0.003, 0.0070), (-0.0335, edge - 0.009, 0.0040), (-0.0325, edge - 0.015, 0.0012),
              (-0.031, edge - 0.022, 0.0005), (-0.029, edge - 0.031, 0.0005)]
    o = tube(kit, N + "notebook_ribbon", ribbon, 0.0026, 0.0003, sides=4)
    parts.append(k.reg(place(o, here), k.mat("ribbon", "#c8553f", 0.7), smooth=60))
    kit.join(parts, N + "notebook")

    # the phone: face down, so its case shows. The case is Justin's own (blender/tools/make_phone.py cuts its
    # picture out of his photo): a black bumper round the picture, and a black-rimmed camera window top-left.
    px, py, pturn = phone_at
    here = at(x, y, turn) @ at(px, py, pturn, top + 0.0006)       # it rests on the elastic
    PW, PL, PT = 0.0745, 0.150, 0.0092
    parts = []
    o = k.reg(place(slab(kit, N + "phone_case", PW, PL, PT, 0.0115, n=5), here), k.mat("phone_case", "#121316", 0.42), smooth=40, bevel=0.0014)
    o.modifiers["Bevel"].segments = 3
    parts.append(flatten(kit, o))
    art = k.mat("phone_art", "#ffffff", 0.3, image_path=TEX + "phone.png", coat=0.4)
    o = k.reg(place(slab(kit, N + "phone_art", PW - 0.0064, PL - 0.0064, 0.0004, 0.0088, n=5), here @ move(0, 0, PT - 0.0001)), art, smooth=40)
    parts.append(flatten(kit, o))
    ix, iy = -PW / 2 + 0.0211, PL / 2 - 0.0230
    rim = k.mat("phone_glass", "#0e0f12", 0.18, coat=0.6)
    o = k.reg(place(slab(kit, N + "phone_island", 0.0378, 0.0427, 0.0019, 0.0112, n=5), here @ move(ix, iy, PT)), rim, smooth=40, bevel=0.0005)
    parts.append(flatten(kit, o))
    window = k.mat("phone_window", "#93a9d2", 0.2, coat=0.5)       # the phone's own pale blue, through the window
    o = k.reg(place(slab(kit, N + "phone_window", 0.0288, 0.0337, 0.0003, 0.0078, n=5), here @ move(ix, iy, PT + 0.0018)), window, smooth=40)
    parts.append(flatten(kit, o))
    ring = [(0.0054, 0.0016), (0.0060, 0.0019), (0.0076, 0.0019), (0.0080, 0.0015), (0.0080, 0)]
    eye = [(0, 0.0012), (0.0054, 0.0012), (0.0054, 0.0016)]
    for tag, ly in (("a", 0.0090), ("b", -0.0091)):
        spot = here @ move(ix - 0.0056, iy + ly, PT + 0.0020)
        o = kit.lathe(f"{N}phone_lens_{tag}", ring, steps=20, cap=False)
        parts.append(k.reg(place(o, spot), k.mat("phone_lens", "#aab6d6", 0.25), smooth=40))
        o = kit.lathe(f"{N}phone_eye_{tag}", eye, steps=20, cap=False)
        parts.append(k.reg(place(o, spot), k.mat("phone_eye", "#08090b", 0.1, coat=0.6), smooth=40))
    o = kit.lathe(N + "phone_flash", [(0, 0.0004), (0.0027, 0.0004), (0.0029, 0)], steps=12, cap=False)
    parts.append(k.reg(place(o, here @ move(ix + 0.0058, iy - 0.0004, PT + 0.0020)), k.mat("phone_flash", "#ece6d2", 0.4), smooth=40))
    kit.join(parts, N + "phone")
    return at(x, y, turn), top


def pen(k, x, y, heading, z=0.0):
    """A retractable pen lying on its side, its clip uppermost. 0.1445 long; (x, y) is its tip and z the height of what it lies on."""
    cream = k.mat("pen", "#ece8df", 0.35, coat=0.3)
    coral = k.mat("pen_trim", "#c8553f", 0.4)
    pieces = [
        ("tip", k.mat("steel", "#b9bcc1", 0.25), [(0, 0.0), (0.0006, 0.0), (0.0012, 0.004), (0.0034, 0.013), (0, 0.013)], 12),
        ("grip", k.mat("pen_grip", "#2a2a2e", 0.85), [(0, 0.013), (0.0046, 0.013), (0.005, 0.015), (0.005, 0.050), (0, 0.050)], 12),
        ("barrel", cream, [(0, 0.050), (0.0048, 0.050), (0.0048, 0.128), (0, 0.128)], 12),
        ("button", coral, [(0, 0.128), (0.0048, 0.128), (0.0048, 0.136), (0.0032, 0.1365), (0.0032, 0.1435), (0.0026, 0.1445), (0, 0.1445)], 12),
    ]
    k.stick("pen", pieces, lying(x, y, z + 0.005, heading, roll=-50), clip=(coral, (0.0028, 0.0012, 0.036), (0, -0.0054, 0.112)))


# ---- in front of the laptop ----------------------------------------------------------------
def mouse(k, x, y, turn):
    """A wireless mouse in a bright blue, its buttons (a shade darker) away from the viewer."""
    kit = k.kit
    here = at(x, y, turn)
    foot = 0.0045

    def shell(px, py, pz):
        top = 0.031 * (1.0 - 0.30 * py - 0.12 * py * py)          # highest under the palm, falling to the buttons
        z = foot + (top * pz if pz >= 0 else foot * max(pz * 1.7, -1.0))
        return (0.0295 * px * (1.0 - 0.10 * py), 0.0475 * py, z)

    # One shell cut across where the buttons begin: the palm rest behind the cut, the buttons in front of it.
    cut = 0.0475 * 0.12
    parts = []
    for tag, colour, front in (("shell", "#2a57c9", False), ("buttons", "#2148ab", True)):
        o = blob(kit, N + "mouse_" + tag, shell, around=32, rows=16)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, cut, 0), plane_no=(0, 1, 0),
                               clear_inner=front, clear_outer=not front)
        bm.to_mesh(o.data)
        bm.free()
        parts.append(k.reg(place(o, here), k.mat("mouse" if tag == "shell" else "mouse_buttons", colour, 0.45), smooth=60))
    wy = 0.52
    wz = shell(0, wy, math.sqrt(1 - wy * wy))[2]
    wheel = [(0, -0.003), (0.0066, -0.003), (0.0074, -0.0022), (0.0074, 0.0022), (0.0066, 0.003), (0, 0.003)]
    o = kit.lathe(N + "mouse_wheel", wheel, steps=14)
    parts.append(k.reg(place(o, here @ move(0, 0.0475 * wy, wz - 0.0046) @ spin("Y", 90)), k.mat("mouse_wheel", "#1a3a94", 0.5), smooth=40))
    # the split between the two buttons, from where they begin to the front (the wheel sits in it)
    bm = bmesh.new()
    kit.uv_layer(bm)
    rows = []
    for i in range(19):
        py = 0.13 + 0.84 * i / 18
        px = 0.018
        rows.append([bm.verts.new(Vector(shell(s * px, py, math.sqrt(max(0.0, 1 - py * py - px * px)))) + Vector((0, 0, 0.00025))) for s in (-1, 1)])
    for a, b in zip(rows, rows[1:]):
        bm.faces.new([a[0], a[1], b[1], b[0]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(k.reg(place(kit.obj_from_bmesh(N + "mouse_split", bm), here), k.mat("mouse_split", "#16307c", 0.6)))
    kit.join(parts, N + "mouse")


def earbuds(k, x, y, turn):
    """A white earbud case: a rounded pebble with the seam of its lid."""
    kit = k.kit
    here = at(x, y, turn)

    def pebble(px, py, pz):
        def s(v, e):
            return math.copysign(abs(v) ** e, v)
        return (0.031 * s(px, 0.8), 0.0235 * s(py, 0.8), 0.012 + 0.012 * max(-1.0, min(1.0, s(pz, 0.75) * 1.1)))

    parts = [k.reg(place(blob(kit, N + "earbuds_case", pebble, around=20, rows=10), here), k.mat("earbuds", "#efece5", 0.3, coat=0.4), smooth=60)]
    pz = 0.24
    c = math.sqrt(1 - pz * pz)
    seam = []
    for i in range(24):
        p = Vector(pebble(c * math.cos(2 * math.pi * i / 24), c * math.sin(2 * math.pi * i / 24), pz))
        seam.append((p.x * 1.004, p.y * 1.004, p.z))
    o = tube(kit, N + "earbuds_seam", seam, 0.0004, sides=4, closed=True)
    parts.append(k.reg(place(o, here), k.mat("earbuds_seam", "#a9a69e", 0.5), smooth=60))
    kit.join(parts, N + "earbuds")


# ---- right of the tape and the sticky notes ---------------------------------------------------
def calculator(k, x, y, turn):
    """A scientific calculator: a dark body, a display and five columns of keys."""
    kit = k.kit
    W, D, H = 0.078, 0.155, 0.0105
    here = at(x, y, turn)
    parts = []
    o = k.reg(place(slab(kit, N + "calculator_body", W, D, H, 0.007), here), k.mat("calculator", "#2c2f35", 0.5), smooth=40, bevel=0.0012)
    parts.append(flatten(kit, o))
    o = k.reg(place(slab(kit, N + "calculator_bezel", 0.066, 0.032, 0.0012, 0.003), here @ move(0, 0.053, H)), k.mat("calculator_bezel", "#121316", 0.25, coat=0.4),
              smooth=40)
    parts.append(o)
    atlas = k.mat("atlas", "#ffffff", 0.6, image_path=TEX + "atlas.png")
    parts.append(k.reg(place(flat(kit, N + "calculator_display", 0.056, 0.0196, tile("display")), here @ move(0, 0.053, H + 0.0014)), atlas))
    dark = k.mat("key_dark", "#4b4f56", 0.55)
    light = k.mat("key_light", "#d6d3ca", 0.55)
    grey = k.mat("key_grey", "#8a8e94", 0.55)
    coral = k.mat("key_coral", "#cf6148", 0.55)
    teal = k.mat("key_teal", "#4f7f7b", 0.55)
    rows = [(0.0225, 0.0062, dark), (0.0095, 0.0062, dark)] + [(-0.0075 - 0.0165 * r, 0.0105, None) for r in range(4)]
    for r, (ky, depth, material) in enumerate(rows):
        for c in range(5):
            m = material or (light if c < 3 else grey)
            if r == 2 and c >= 3:
                m = coral                            # delete and clear
            if r == 5 and c == 4:
                m = teal                             # equals
            o = kit.box(f"{N}calculator_key_{r}{c}", (0.0104, depth, 0.0022))
            parts.append(k.reg(place(o, here @ move((c - 2) * 0.0136, ky, H + 0.0011)), m))
    kit.join(parts, N + "calculator")


def highlighter(k, x, y, heading, z=0.0):
    """An orange highlighter lying on its flat side, cap on. 0.122 long; (x, y) is its foot and z the height of what it lies on."""
    ink = k.mat("highlighter", "#f39a2c", 0.45)
    pieces = [
        ("body", ink, [(0, 0), (0.0072, 0), (0.0086, 0.0018), (0.0098, 0.02), (0.0098, 0.074), (0.0092, 0.076)], 16),
        ("ring", k.mat("black", "#141416", 0.42), [(0.0092, 0.076), (0.0092, 0.0792)], 16),
        ("cap", ink, [(0.0092, 0.079), (0.0101, 0.079), (0.0101, 0.112), (0.0094, 0.119), (0.0075, 0.122), (0, 0.122)], 16),
    ]
    squash = 0.62
    k.stick("highlighter", pieces, lying(x, y, z + 0.0101 * squash, heading, roll=90), squash=squash)


def watch(k, x, y, turn):
    """
    A GPS running watch taken off and laid on its back, face up, with its band opened out flat either side of it: a
    light round polymer case with a flat bezel, a knurled dial at 2 o'clock and a button at 4, on a two-piece silicone
    sport band. The shorter strap, with the pin buckle and two keeper loops, leaves the 12 o'clock lugs; the longer,
    tapered one with the rows of holes leaves the 6 o'clock lugs. It carries no maker's name. The website paints the
    time on the display: a disc of its own with the material desk_more_watch_screen (marked `live`), whose UVs spread
    the disc's bounding square over the whole image, u toward 3 o'clock and v toward 12.

    (x, y) is the middle of the case; `turn` swings 12 o'clock from +y. It is modelled in millimetres, in the case's
    frame: its back at z = 0 and its face looking along +z, 12 o'clock at +y and 3 o'clock at +x.
    """
    kit = k.kit
    PIN = (23.2, 2.6)                               # the spring bars, in the case's frame: y either way, z
    THICK = 2.4                                     # the band
    SHORT, LONG = 74.0, 115.0                       # from a spring bar to the buckle's bar, and to the other strap's tip
    DRIFT = 5.0                                     # how far each strap's end has swung sideways: they lie in a slight S
    PITCH = 6.2                                     # between the rows of holes

    polymer = k.mat("watch_case", "#17181a", 0.4)
    dark = k.mat("watch_bezel", "#0f1012", 0.35)
    glass = k.mat("watch_glass", "#08090b", 0.15, coat=0.6)
    grey = k.mat("watch_dial", "#3c3e43", 0.4)
    silicone = k.mat("watch_band", "#1c1d20", 0.6)
    screen = kit.mat("desk_more_watch_screen", "#05070b", 0.15)
    screen["live"] = "watch"                        # the website draws the time on it

    rise = 1.45                                     # it rests on the sensor's bump
    case = move(0, 0, rise)
    made = []                                       # (object, flatten it once it is in metres)

    def put(obj, m, material, smooth=None, bevel=None, flat=False):
        made.append((k.reg(place(obj, m), material, smooth=smooth, bevel=bevel), flat))
        if bevel:
            obj.modifiers["Bevel"].segments = 1
        return obj

    # the case: one turned solid, from the middle of its back round to the glass
    profile = [(0, 0), (15.8, 0), (18.6, 1.7), (20.2, 3.8), (20.8, 5.0), (20.95, 5.3), (20.95, 8.7), (20.8, 9.0), (20.6, 10.2), (19.7, 11.1),
               (19.2, 11.6), (18.8, 11.7), (17.6, 11.7), (17.3, 11.5), (17.3, 11.3), (0, 11.3)]
    skin = [polymer] * 4 + [grey] * 3 + [polymer] * 2 + [dark] * 5 + [glass]    # the paler waist, the bezel, the glass
    o = kit.lathe(N + "watch_case", profile, steps=40, cap=False)
    slots = []
    for m in skin:
        if m not in slots:
            slots.append(m)
            o.data.materials.append(m)
    middles = [((r0 + r1) / 2, (z0 + z1) / 2) for (r0, z0), (r1, z1) in zip(profile, profile[1:])]
    for f in o.data.polygons:
        r, z = math.hypot(f.center.x, f.center.y), f.center.z
        band = min(range(len(middles)), key=lambda i: (middles[i][0] - r) ** 2 + (middles[i][1] - z) ** 2)
        f.material_index = slots.index(skin[band])
    put(o, case, None, smooth=40)
    put(disc(kit, N + "watch_ring", 16.35, hole=16.1), case @ move(0, 0, 11.36), k.mat("watch_ring", "#7d8187", 0.3))       # printed under the glass
    put(disc(kit, N + "watch_screen", 15.24, spread=True), case @ move(0, 0, 11.45), screen)                               # 1.2 inches across
    dome = kit.lathe(N + "watch_sensor", [(0, -1.3), (6.5, -1.3), (9.6, -0.85), (11.5, 0.0)], steps=32, cap=False)
    put(dome, case, k.mat("watch_sensor", "#0b0c0e", 0.15, coat=0.6), smooth=40)
    for i, (wx, wy) in enumerate(((0, 0), (3.7, 0), (-3.7, 0), (0, 3.7), (0, -3.7))):
        put(disc(kit, f"{N}watch_window_{i}", 1.15, steps=10), case @ move(wx, wy, -1.33) @ spin("X", 180), k.mat("watch_window", "#2c3a33", 0.15))

    # four short lugs, falling from the waist to the spring bars
    for tag, sy in (("top", 1), ("bottom", -1)):
        outline = [(sy * ly, lz) for ly, lz in ((11.0, 2.2), (22.0, 0.9), (24.6, 0.9), (26.0, 2.0), (26.0, 3.6), (20.4, 7.6), (11.0, 7.6))]
        for side, sx in (("l", -1), ("r", 1)):
            o = kit.extrude_outline(f"{N}watch_lug_{tag}_{side}", outline if sy > 0 else outline[::-1], 2.9)
            put(o, case @ move(sx * 12.75, 0, 0) @ spin("Z", 90), polymer, smooth=50, bevel=0.0005, flat=True)

    # the dial at 2 o'clock: a knurled wheel on a short stem
    teeth = 16

    def wheel(r_out, r_in, z):
        return [((r_out if j % 2 == 0 else r_in) * math.cos(math.pi * j / teeth), (r_out if j % 2 == 0 else r_in) * math.sin(math.pi * j / teeth), z)
                for j in range(2 * teeth)]

    out = case @ spin("Z", 30) @ move(20.55, 0, 7.1) @ spin("Y", 90)
    o = loft(kit, N + "watch_dial", [wheel(2.9, 2.7, 0.6), wheel(3.4, 3.06, 0.95), wheel(3.4, 3.06, 3.0), wheel(3.1, 2.88, 3.35), wheel(2.6, 2.6, 3.42)])
    put(o, out, grey, smooth=30)
    put(kit.lathe(N + "watch_dial_stem", [(2.1, -0.6), (2.1, 0.7)], steps=12, cap=False), out, dark, smooth=40)
    # the button at 4 o'clock, on a raised pad
    out = case @ spin("Z", -30) @ move(20.45, 0, 7.0) @ spin("Y", 90)
    put(slab(kit, N + "watch_pad", 5.0, 9.0, 0.75, 2.2), out, polymer, smooth=40)
    put(slab(kit, N + "watch_button", 3.4, 7.6, 1.75, 1.6, n=3), out, grey, smooth=40, bevel=0.00035, flat=True)

    # The band. Each strap is followed out from its spring bar: it fills the gap between its lugs, thins and comes
    # down onto the desk within a finger's width, and lies there, swinging a little to one side.
    lie = 0.1 + THICK / 2                           # its middle, where it lies on the desk
    bar_z = rise + PIN[1]

    def ease(u):
        u = min(max(u, 0.0), 1.0)
        return u * u * (3 - 2 * u)

    def along(points, s):
        """The value at s on the line through `points`, each (s, value)."""
        for (s0, v0), (s1, v1) in zip(points, points[1:]):
            if s <= s1:
                return v0 + (v1 - v0) * min(max((s - s0) / (s1 - s0), 0.0), 1.0)
        return points[-1][1]

    def course(sign, drift, reach, lift=None):
        """
        A strap's middle, as a function of how far along it is from its spring bar: `sign` is the way it leaves the
        case along y, `drift` how far sideways it has swung at `reach`, and `lift` = (from, to, how far) raises it.
        Also gives its heading there, in degrees about z from +y.
        """
        def middle(s, above=0.0):
            z = bar_z + (lie - bar_z) * ease((s - 2.0) / 15.0) + (lift[2] * ease((s - lift[0]) / (lift[1] - lift[0])) if lift else 0.0)
            return Vector((drift * (s / reach) ** 2, sign * (PIN[0] + s), z + above))

        def heading(s):
            return math.degrees(math.atan2(-2 * drift * s / reach ** 2 * sign, 1.0)) + (0 if sign > 0 else 180)

        return middle, heading

    nose = [(-2.3, 3.0), (-1.2, 4.4), (1.5, 4.4), (4.0, 3.6), (8.0, 2.6), (11.0, THICK)]       # how thick a strap is where it leaves the lugs
    down = [-2.3, -1.2, 1.5, 4.0, 6.0, 8.0, 11.0, 14.0, 17.0]                                 # and where it is drawn on its way down

    def holes(middle, heading, width, first, rows):
        """Rows of holes across a strap, as dark marks on it: a slot in the middle and a round one either side."""
        marks = []
        for i in range(rows):
            s = first + i * PITCH
            turn_here = spin("Z", heading(s)).to_3x3()

            def mark(points, s=s, turn_here=turn_here):
                return [middle(s + v, THICK / 2 + 0.05) + turn_here @ Vector((u, 0, 0)) for u, v in points]

            marks.append(mark([(cx + 0.9 * math.cos(a), 0.9 * math.sin(a)) for cx, a0 in ((1.7, -90), (-1.7, 90))
                               for a in [math.radians(a0 + 45 * j) for j in range(5)]]))
            for sx in (-1, 1):
                cx = sx * (along(width, s) / 2 - 3.6)
                marks.append(mark([(cx + 1.0 * math.cos(math.pi * j / 4), 1.0 * math.sin(math.pi * j / 4)) for j in range(8)]))
        return marks

    hole = k.mat("watch_band_hole", "#050506", 0.8)

    # the strap with the buckle, from the 12 o'clock lugs: its far end is held off the desk by its keepers and the buckle
    UP = 1.3                                        # the keepers' wall, which that end lies on
    middle, heading = course(1, -DRIFT, SHORT, lift=(38.0, 50.0, UP))
    width = [(-2.3, 22.3), (1.5, 22.3), (4.0, 22.0), (60.0, 20.0)]
    thick = nose + [(SHORT - 3.2, THICK), (SHORT - 1.4, 4.2), (SHORT + 1.0, 4.2), (SHORT + 2.1, 2.8)]       # it ends in a loop round the buckle's bar
    drawn = down + [28.0, 38.0, 40.5, 43.0, 45.5, 48.0, 50.0, 62.0, SHORT - 3.2, SHORT - 1.4, SHORT + 1.0, SHORT + 2.1]
    put(strap(kit, N + "watch_strap_buckle", [(middle(s), along(width, s), along(thick, s)) for s in drawn]), Matrix.Identity(4), silicone, smooth=50)
    put(patches(kit, N + "watch_holes_buckle", holes(middle, heading, width, 18.0, 4)), Matrix.Identity(4), hole)
    # the buckle: a frame hinged on its bar, its far side on the desk, and the pin lying across it
    HALF, LONGER, WIRE = 11.6, 13.5, 1.2
    at_bar = Matrix.Translation(middle(SHORT)) @ spin("Z", heading(SHORT))
    frame = at_bar @ spin("X", -math.degrees(math.asin((lie + UP - 0.1 - WIRE) / LONGER)))
    rim = [(-HALF + 1.5, 0.0), (HALF - 1.5, 0.0)]
    for cx, cy, r, a0 in ((HALF - 1.5, 1.5, 1.5, -90), (HALF - 3.2, LONGER - 3.2, 3.2, 0), (-HALF + 3.2, LONGER - 3.2, 3.2, 90), (-HALF + 1.5, 1.5, 1.5, 180)):
        rim += [(cx + r * math.cos(math.radians(a0 + a)), cy + r * math.sin(math.radians(a0 + a))) for a in (30, 60, 90)]
    o = tube(kit, N + "watch_buckle", [(px, py, 0.0) for px, py in rim[:-1]], WIRE, WIRE * 0.9, sides=6, closed=True)
    put(o, frame, grey, smooth=60)
    o = kit.box(N + "watch_buckle_pin", (2.0, LONGER + 2.4, 1.4))
    put(o, frame @ move(0, -0.6, 1.0) @ spin("X", 3.8) @ move(0, (LONGER + 2.4) / 2, 0), grey, bevel=0.0004)
    # two keeper loops, standing open: one by the buckle, one that has slid down the strap and sits a little askew
    hoop = []
    hw, lo, hi, r = 11.2, 0.1 + UP / 2, 0.1 + UP + 4.2 + UP / 2, 1.6
    for cx, cz, a0 in ((hw - r, lo + r, -90), (hw - r, hi - r, 0), (-hw + r, hi - r, 90), (-hw + r, lo + r, 180)):
        hoop += [(cx + r * math.cos(math.radians(a0 + a)), 0.0, cz + r * math.sin(math.radians(a0 + a))) for a in (0, 45, 90)]
    for tag, s, askew in (("fixed", SHORT - 8.5, 0.0), ("free", SHORT - 20.0, 5.0)):
        spot = middle(s)
        o = tube(kit, f"{N}watch_keeper_{tag}", hoop, UP / 2, 2.2, sides=6, up=(0, 1, 0), closed=True)
        put(o, move(spot.x, spot.y, 0) @ spin("Z", heading(s) + askew), silicone, smooth=60)

    # the strap with the holes, from the 6 o'clock lugs: it narrows to a round tip
    tip = 9.0                                       # the tip's radius
    middle, heading = course(-1, DRIFT, LONG)
    width = [(-2.3, 22.3), (1.5, 22.3), (4.0, 22.0), (LONG - tip, 2 * tip)]
    stations = [(middle(s), along(width, s), along(nose, s)) for s in down + [30.0, 45.0, 60.0, 75.0, 90.0, LONG - tip]]
    stations += [(middle(LONG - tip + tip * math.sin(a)), 2 * tip * math.cos(a), THICK) for a in [math.radians(v) for v in (25, 45, 62, 76, 85)]]
    put(strap(kit, N + "watch_strap_holes", stations), Matrix.Identity(4), silicone, smooth=50)
    put(patches(kit, N + "watch_holes", holes(middle, heading, width, 26.0, 13)), Matrix.Identity(4), hole)

    # lay all of it where it belongs, in metres
    here = at(x, y, turn) @ Matrix.Scale(0.001, 4)
    parts = []
    for o, flat in made:
        place(o, here)
        if flat:
            flatten(kit, o, area=3e-6)
        if o.name != N + "watch_screen":
            parts.append(o)
    kit.join(parts, N + "watch")


def succulent(k, x, y):
    """A small rosette succulent in a cream pot on its saucer."""
    kit = k.kit
    here = at(x, y)
    clay = k.mat("pot", "#e9e3d5", 0.5, coat=0.2)
    saucer = [(0, 0), (0.036, 0), (0.040, 0.004), (0.040, 0.008), (0.0385, 0.008), (0.036, 0.004), (0, 0.004)]
    k.reg(place(kit.lathe(N + "succulent_saucer", saucer, steps=36), here), clay, smooth=40)
    pot = [(0, 0.004), (0.0255, 0.004), (0.027, 0.0055), (0.0355, 0.054), (0.0375, 0.054), (0.0375, 0.066), (0.0355, 0.066), (0.034, 0.057)]
    k.reg(place(kit.lathe(N + "succulent_pot", pot, steps=36, cap=False), here), clay, smooth=40)
    soil = [(0, 0.055), (0.0338, 0.055), (0.0338, 0.0605), (0.02, 0.0615), (0, 0.062)]
    k.reg(place(kit.lathe(N + "succulent_soil", soil, steps=24), here), k.mat("soil", "#3a2c22", 0.95), smooth=40)

    def leaf(name, length, width, thick):
        """A fat pointed leaf along +z; its upper face looks along -x and it curls that way toward the tip."""
        rings = []
        for t, w, h in ((0.0, 0.35, 0.55), (0.28, 0.8, 0.9), (0.62, 1.0, 1.0), (0.88, 0.6, 0.7), (1.0, 0.06, 0.12)):
            curl = -0.18 * length * t * t
            rings.append([(curl + h * thick / 2 * math.cos(2 * math.pi * i / 6) * (0.6 if math.cos(2 * math.pi * i / 6) < 0 else 1.0),
                           w * width / 2 * math.sin(2 * math.pi * i / 6), length * t) for i in range(6)])
        return loft(kit, name, rings)

    outer = k.mat("succulent", "#6f9a86", 0.6)
    inner = k.mat("succulent_heart", "#9cbd9c", 0.6)
    parts = []
    # rings of leaves: how many, length, how far they rise from lying flat, where they spring from, colour
    for r, (count, length, rise, root, z, material) in enumerate(((8, 0.036, 18, 0.006, 0.0648, outer), (7, 0.030, 40, 0.004, 0.067, outer),
                                                                 (5, 0.023, 60, 0.002, 0.069, inner), (3, 0.015, 78, 0.0005, 0.070, inner))):
        for i in range(count):
            around = 360 * i / count + 23 * r
            o = leaf(f"{N}succulent_leaf_{r}{i}", length, length * 0.48, length * 0.2)
            parts.append(k.reg(place(o, here @ move(0, 0, z) @ spin("Z", around) @ move(root, 0, 0) @ spin("Y", 90 - rise)), material, smooth=50))
    kit.join(parts, N + "succulent_leaves")


# ---- the right end ------------------------------------------------------------------------
def books(k, x, y, turn):
    """Three textbooks lying in a stack, spines along -y before they are turned. Returns the top book's frame and size."""
    kit = k.kit
    atlas = k.mat("atlas", "#ffffff", 0.6, image_path=TEX + "atlas.png")
    paper = k.mat("paper", "#efe9da", 0.9)
    board = 0.003
    z = 0.0
    # length, depth, thickness, cloth, spine tile, cover tile, where its centre lies from the stack's, its own turn
    for tag, L, D, T, cloth, spine, cover, dx, dy, skew in (("a", 0.245, 0.195, 0.044, "#243a5c", "spine_a", None, 0.0, 0.0, 0.0),
                                                         ("b", 0.235, 0.185, 0.030, "#e6ddc6", "spine_b", None, -0.004, 0.003, 4.0),
                                                         ("c", 0.215, 0.165, 0.036, "#2d5a45", "spine_c", "cover", -0.006, -0.004, -3.0)):
        here = at(x + dx, y + dy, turn + skew, z)
        m = k.mat("book_" + tag, cloth, 0.6)
        parts = []
        for side, cz in (("back", board / 2), ("front", T - board / 2)):
            o = kit.box(f"{N}book_{tag}_{side}", (L, D - board, board))
            parts.append(k.reg(place(o, here @ move(0, board / 2, cz)), m, bevel=0.0008))
        o = kit.box(f"{N}book_{tag}_spine", (L, board, T))
        parts.append(k.reg(place(o, here @ move(0, -D / 2 + board / 2, T / 2)), m, bevel=0.0008))
        o = kit.box(f"{N}book_{tag}_leaves", (L - 0.008, D - board - 0.004, T - 2 * board))
        parts.append(k.reg(place(o, here @ move(0, (board - 0.004) / 2, T / 2)), paper))
        o = flat(kit, f"{N}book_{tag}_title", L - 0.006, T - 0.004, tile(spine))
        parts.append(k.reg(place(o, here @ move(0, -D / 2 - 0.0003, T / 2) @ spin("X", 90)), atlas))
        if cover:
            o = flat(kit, f"{N}book_{tag}_cover", L - 0.008, D - board - 0.008, tile(cover))
            parts.append(k.reg(place(o, here @ move(0, board / 2, T + 0.0003)), atlas))
        kit.join(parts, N + "book_" + tag)
        z += T
    return here @ move(0, 0, T), (L, D)


def headphones(k, here):
    """Over-ear headphones standing on their cups. Modelled with the band arching over x = 0 and the front at -y."""
    kit = k.kit
    shell = k.mat("headphones", "#2e3a46", 0.5)
    soft = k.mat("headphones_pad", "#1b1c1f", 0.85, sheen=0.3)
    steel = k.mat("steel", "#b9bcc1", 0.25)
    hy, hz = 0.036, 0.046                           # half-sizes of a cup
    parts = []
    for tag, s in (("l", -1), ("r", 1)):
        rings = [[(s * cx, py * f, hz + pz * f) for py, pz in squircle(hy, hz)] for cx, f in ((0.068, 0.92), (0.070, 1.0), (0.086, 1.0), (0.092, 0.9), (0.095, 0.6))]
        parts.append(k.reg(place(loft(kit, f"{N}headphones_cup_{tag}", rings), here), shell, smooth=50))
        rings = [[(s * cx, py * f, hz + pz * f) for py, pz in squircle(hy, hz)] for cx, f in ((0.050, 0.78), (0.053, 0.93), (0.064, 0.97), (0.068, 0.9))]
        parts.append(k.reg(place(loft(kit, f"{N}headphones_cushion_{tag}", rings), here), soft, smooth=50))
        o = block(kit, f"{N}headphones_slider_{tag}", (0.007, 0.016, 0.025), here @ move(s * 0.083, 0, 2 * hz + 0.0055))      # from inside the cup up to the band
        parts.append(k.reg(o, steel, bevel=0.0012))
    base, reach, rise = 2 * hz + 0.018, 0.083, 0.066
    arc = [(reach * math.cos(a), 0.0, base + rise * math.sin(a)) for a in [math.radians(9 * i) for i in range(21)]]
    parts.append(k.reg(place(tube(kit, N + "headphones_band", arc, 0.004, 0.014, sides=8, up=(0, 1, 0)), here), shell, smooth=60))
    arc = [((reach - 0.0075) * math.cos(a), 0.0, base + (rise - 0.0075) * math.sin(a)) for a in [math.radians(50 + 10 * i) for i in range(9)]]
    parts.append(k.reg(place(tube(kit, N + "headphones_band_pad", arc, 0.005, 0.0125, sides=8, up=(0, 1, 0)), here), soft, smooth=60))
    kit.join(parts, N + "headphones")


def holder(k, x, y, turn):
    """A file holder, its low front toward the viewer, with folders leaning to the right in it."""
    kit = k.kit
    W, D, HB, HF, t = 0.100, 0.240, 0.250, 0.105, 0.003
    here = at(x, y, turn)
    body = k.mat("holder", "#6d8b83", 0.7)
    parts = []
    side = [(-D / 2, 0), (D / 2, 0), (D / 2, HB), (D / 2 - 0.045, HB), (-D / 2, HF)]
    for tag, s in (("l", -1), ("r", 1)):
        o = kit.extrude_outline(f"{N}holder_side_{tag}", side, t)
        parts.append(k.reg(place(o, here @ move(s * (W / 2 - t / 2), 0, 0) @ spin("Z", 90)), body, bevel=0.0006))
    for tag, size, where in (("back", (W - 2 * t, t, HB), (0, D / 2 - t / 2, HB / 2)), ("front", (W - 2 * t, t, HF), (0, -D / 2 + t / 2, HF / 2)),
                             ("floor", (W - 2 * t, D - 2 * t, t), (0, 0, t / 2))):
        parts.append(k.reg(block(kit, f"{N}holder_{tag}", size, here @ move(*where)), body, bevel=0.0006))
    atlas = k.mat("atlas", "#ffffff", 0.6, image_path=TEX + "atlas.png")
    o = flat(kit, N + "holder_label", 0.054, 0.0236, tile("label"))
    parts.append(k.reg(place(o, here @ move(0, -D / 2 - 0.0003, 0.064) @ spin("X", 90)), atlas))
    kit.join(parts, N + "holder")

    # What stands in it leans against the top of the right side, each thing against the one before.
    lean = 5.0
    manila = k.mat("folder_manila", "#e0c37c", 0.85)
    paper = k.mat("paper", "#efe9da", 0.9)
    # each thing: slabs of (thickness, depth, height, material), right to left, then how far back it stands
    things = (
        ("folder_teal", [(0.004, 0.228, 0.292, k.mat("folder_teal", "#3f6b6c", 0.8))], 0.000),
        ("report", [(0.0035, 0.216, 0.279, k.mat("report", "#f2f0ea", 0.85))], -0.004),
        ("pad", [(0.011, 0.212, 0.272, k.mat("pad", "#27395a", 0.7))], 0.003),
        ("folder_coral", [(0.003, 0.228, 0.288, k.mat("folder_coral", "#cf6148", 0.8))], -0.001),
        ("folder_manila", [(0.0009, 0.230, 0.283, manila), (0.004, 0.216, 0.279, paper), (0.0009, 0.230, 0.295, manila)], 0.001),
    )
    px = (W / 2 - t) - (HB - t) * math.tan(math.radians(lean)) - 0.0004       # where the first thing's foot stands
    parts = []
    for name, slabs, back in things:
        stand = here @ move(px, back, t) @ spin("Y", lean)
        u = 0.0
        for i, (thick, depth, height, material) in enumerate(slabs):
            parts.append(k.reg(block(kit, f"{N}{name}_{i}", (thick, depth, height), stand @ move(u - thick / 2, 0, height / 2)), material))
            u -= thick + 0.0001
        if name == "folder_manila":                   # its tab
            o = block(kit, N + "folder_manila_tab", (0.0009, 0.075, 0.013), stand @ move(u + 0.0001 + 0.00045, 0.055, height + 0.0064))
            parts.append(k.reg(o, manila))
        px += (u - 0.0005) / math.cos(math.radians(lean))
    kit.join(parts, N + "holder_files")


# ---- checks -----------------------------------------------------------------------------
def inside(x, y, box, pad=0.0):
    return box[0] - pad < x < box[1] + pad and box[2] - pad < y < box[3] + pad


def keep_clear(kit, objects):
    """Raise if anything stands off the desk, in it, or on what other parts have put there."""
    lap = kit.LAPTOP
    c, s = math.cos(lap["turn"]), math.sin(lap["turn"])
    pc, ps = math.cos(PAPER["turn"]), math.sin(PAPER["turn"])
    wrong = {}
    for o in objects:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            x, y, z = p
            lx, ly = (x - lap["x"]) * c + (y - lap["y"]) * s, -(x - lap["x"]) * s + (y - lap["y"]) * c
            qx, qy = (x - PAPER["x"]) * pc + (y - PAPER["y"]) * ps, -(x - PAPER["x"]) * ps + (y - PAPER["y"]) * pc
            if not (X0 <= x <= X1 and Y0 <= y <= Y1) or z < -0.0002:
                why = "off the desk"
            elif abs(lx) < lap["w"] / 2 + LAPTOP_GAP and -lap["d"] / 2 - LAPTOP_GAP < ly < lap["d"] / 2 + LAPTOP_LID + LAPTOP_GAP:
                why = "on the laptop"
            elif CABLE_LEFT[0] < x < CABLE_LEFT[1] and y > CABLE_LEFT[2]:
                why = "on the laptop's cable"
            elif any(inside(x, y, strip) for strip in CABLES):
                why = "on the cables"
            elif inside(x, y, MONITOR["head"], GAP) and z > MONITOR["under"]:
                why = "too tall to stand under the monitor"
            elif inside(x, y, MONITOR["plate"], GAP):
                why = "on the monitor's stand"
            elif inside(x, y, KEYBOARD, GAP):
                why = "on the keyboard"
            elif math.hypot(x - BOTTLE[0], y - BOTTLE[1]) < BOTTLE[2] + GAP:
                why = "on the bottle"
            elif math.hypot(x - LAMP["base"][0], y - LAMP["base"][1]) < LAMP["base"][2] + GAP:
                why = "on the lamp"
            elif inside(x, y, LAMP["bar"]) and z > LAMP["under"]:
                why = "too tall to stand under the lamp"
            elif x > LAMP["cable"][0] and y > LAMP["cable"][1]:
                why = "on the lamp's cable"
            elif x < LEAF[0] and y > LEAF[1] and z < LEAF[2]:
                why = "on the plant's leaf"
            elif abs(qx) < PAPER["w"] / 2 and abs(qy) < PAPER["d"] / 2 and o.name not in ON_PAPER:
                why = "on the paper"
            else:
                continue
            wrong.setdefault(o.name, why)
            break
    # What the neighbouring parts have built, if they are in the scene: nothing of ours inside the box round any of theirs.
    theirs = []
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.name.startswith(NEIGHBOURS):
            corners = [o.matrix_world @ Vector(q) for q in o.bound_box]
            theirs.append((o.name, [min(q[i] for q in corners) for i in range(3)], [max(q[i] for q in corners) for i in range(3)]))
    for o in objects:
        if o.name in wrong:
            continue
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            hit = next((name for name, lo, hi in theirs if all(lo[i] < p[i] < hi[i] for i in range(3))
                        and not (o.name in ON_PAPER and name.startswith("papers_"))), None)
            if hit:
                wrong[o.name] = "in " + hit
                break
    if wrong:
        raise RuntimeError("desk_more: " + ", ".join(f"{name} is {why}" for name, why in sorted(wrong.items())))


def build(kit):
    k = Maker(kit)
    top = kit.DESK["top"]
    assert top == 0.0, "desk_more is modelled with the desk top at z = 0"

    mug(k, COASTER[0], COASTER[1], MUG_HANDLE)
    calendar(k, *CALENDAR)
    on_notebook, cover = notebook(k, *NOTEBOOK, PHONE)
    tip = on_notebook @ Vector((PEN[0], PEN[1], 0.0))
    pen(k, tip.x, tip.y, NOTEBOOK[2] + PEN[2], cover)
    mouse(k, *MOUSE)
    earbuds(k, *EARBUDS)
    calculator(k, *CALCULATOR)
    on_page = Matrix.Translation((papers.CENTRE[0], papers.CENTRE[1], 0.0)) @ Matrix.Rotation(papers.TURN, 4, "Z")
    foot = on_page @ Vector((HIGHLIGHTER[0], HIGHLIGHTER[1], 0.0))
    highlighter(k, foot.x, foot.y, math.degrees(papers.TURN) + HIGHLIGHTER[2], papers.TOP + 0.0002)
    watch(k, *WATCH)
    succulent(k, *SUCCULENT)
    on_books, _ = books(k, *BOOKS)
    headphones(k, on_books @ spin("Z", -BOOKS[2]) @ at(*HEADPHONES))
    holder(k, *HOLDER)

    mine = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(N)]
    bpy.context.view_layer.update()
    keep_clear(kit, mine)
    corners = [o.matrix_world @ Vector(c) for o in mine for c in o.bound_box]
    lo = [round(min(c[i] for c in corners), 3) for i in range(3)]
    hi = [round(max(c[i] for c in corners), 3) for i in range(3)]
    print(f"desk_more: {len(mine)} objects, {kit.triangles(mine)} triangles, bounds {lo} to {hi}")
