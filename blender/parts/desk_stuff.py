"""
The stationery on the desk, kept tidy around the computer. All decoration.

  back-left, behind the mug     a black wire-mesh pencil cup (pencils, two pens, scissors)
  between laptop and keyboard   pads of sticky notes, with one note stuck to the desk
                                and a few paper clips beside them
  right of the monitor's stand  a ceramic cup (highlighters, markers) at the monitor's corner, by the
                                printed draft; an eraser and a USB stick squared up beside it
  the right end                 a weighted tape dispenser in front of the textbooks, and two loose
                                rolls of tape under the lamp

Each thing is modelled in its own frame (x across, y away from the viewer, z up
from the desk) and then turned and moved into the room. What stands in the cups
is placed by trial: each pencil leans from the cup's floor against its rim, and
a lean is kept only if it touches nothing already standing. `keep_clear` checks
everything against what other parts put on the desk. The textures come from
blender/tools/make_desk_stuff.py.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import papers

N = "desk_stuff_"
TEX = "blender/textures/desk_stuff_"

# ---- where things stand: x, y in metres, then a turn about Z in degrees ------------------
MESH_CUP = (-0.283, 0.160)
CERAMIC_CUP = (0.957, 0.049)        # just in front of the monitor's right-hand corner
DISPENSER = (1.151, -0.266, 0)      # its cutter to the left
ROLLS = (0.990, 0.212, 23)          # under the lamp, behind the monitor's right-hand corner
PADS = (0.300, -0.225, 0)           # the yellow pad; the pink one lies on it, a little askew
BLUE_PAD = (0.3125, -0.160, 0)
NOTE = (0.215, -0.240, 186)
ERASER = (0.8745, 0.066, 0)         # in front of the calculator, its left end in line with the USB stick's
USB = (0.8725, 0.040, 0)
CLIPS = ((0.246, -0.161, 86), (0.258, -0.158, 93), (0.270, -0.162, 89))     # side by side, left of the blue pad

# What stands in a cup may lean no further than its box: x0, x1, y0, y1, and the height of its top.
MESH_CUP_BOX = (-0.350, -0.245, 0.095, 0.250, 0.21)
CERAMIC_CUP_BOX = (0.900, 0.995, -0.015, 0.085, 0.16)
CAMERA = (-0.23, -1.766)            # where the website's camera stands: what leans in a cup is spread out across its view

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
NEIGHBOURS = ("desk_more_", "papers_", "bottle_")                   # other parts' things, where they are in the scene
ON_PAPER = ()                       # what lies on the draft on purpose


# ---- helpers ----------------------------------------------------------------------
def place(obj, m):
    """Move an object's mesh (the object itself stays at the origin)."""
    obj.data.transform(m)
    obj.data.update()
    return obj


def at(x, y, turn=0.0, z=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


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


def sheet(kit, name, size, tile=None, segments=(1, 1), curl=None):
    """
    A square note lying flat, its glued edge at +y. `tile` (column, row) picks its
    face from the 2 x 2 sheet of note faces; `curl(x, y)` lifts it off what it lies on.
    """
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    sx, sy = segments
    col, row = tile or (1, 1)
    e = 0.006                                   # keep clear of the neighbouring tiles
    u0, u1 = col / 2 + e, (col + 1) / 2 - e
    v0, v1 = 1 - (row + 1) / 2 + e, 1 - row / 2 - e
    grid = []
    for j in range(sy + 1):
        line = []
        for i in range(sx + 1):
            x, y = (i / sx - 0.5) * size, (j / sy - 0.5) * size
            line.append(bm.verts.new((x, y, curl(x, y) if curl else 0.0)))
        grid.append(line)
    for j in range(sy):
        for i in range(sx):
            f = bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
            for loop, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[uv].uv = (u0 + (u1 - u0) * a / sx, v0 + (v1 - v0) * b / sy)
    return kit.obj_from_bmesh(name, bm)


def flatten(kit, obj, area=1e-3):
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


def seg_dist(p1, q1, p2, q2):
    """Shortest distance between two line segments."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1.dot(d1), d2.dot(d2), d2.dot(r)
    b, c = d1.dot(d2), d1.dot(r)
    den = a * e - b * b
    s = min(max((b * f - c * e) / den, 0.0), 1.0) if den > 1e-12 else 0.0
    t = (b * s + f) / e
    if t < 0.0:
        t, s = 0.0, min(max(-c / a, 0.0), 1.0)
    elif t > 1.0:
        t, s = 1.0, min(max((b - c) / a, 0.0), 1.0)
    return ((p1 + d1 * s) - (p2 + d2 * t)).length


def stand(bottom, direction, roll=0.0):
    """The matrix that stands a thing modelled along +z on `bottom`, leaning along `direction`."""
    z = direction.normalized()
    ref = Vector((math.cos(roll), math.sin(roll), 0.0))
    x = (ref - z * ref.dot(z)).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = bottom
    return m


def lean(rng, cup, radius, length, taken, spread, box):
    """
    Try to find a lean for a stick in a cup: its foot on the cup's floor, its side
    against the rim, its top inside `box` (x0, x1, y0, y1, top) and the whole of it clear
    of everything in `taken` (which it then joins). cup = (x, y, inner radius, floor z, rim z).
    `spread` is how far round from opposite its foot it may rest on the rim, in
    radians: small makes it lean right across the cup, pi lets it stand nearly upright.
    Returns its foot and direction, or None.
    """
    cx, cy, inner, z0, z1 = cup
    bx0, bx1, by0, by1, bz1 = box
    for _ in range(1500):
        ab = rng.uniform(0, 2 * math.pi)
        rb = (inner - radius - 0.001) * math.sqrt(rng.uniform(0.1, 1.0))
        ar = ab + math.pi + rng.uniform(-spread, spread)
        bottom = Vector((cx + rb * math.cos(ab), cy + rb * math.sin(ab), z0))
        rim = Vector((cx + (inner - radius) * math.cos(ar), cy + (inner - radius) * math.sin(ar), z1))
        d = (rim - bottom).normalized()
        bottom.z += radius * math.hypot(d.x, d.y)            # the low edge of its end rests on the floor
        top = bottom + d * length
        if not (bx0 + radius < top.x < bx1 - radius and by0 + radius < top.y < by1 - radius and top.z < bz1 - 0.004):
            continue
        if any(seg_dist(bottom, top, a, b) < radius + r + 0.0007 for a, b, r in taken):
            continue
        taken.append((bottom, top, radius))
        return bottom, d
    return None


def fill(cup, sticks, taken, seed, spread, box, others=()):
    """
    Lean every stick (radius, length) in the cup, inside `box`. One unlucky early lean
    can leave no room for the last stick, so whole arrangements are tried; of those that
    fit, the one whose tops (and the points in `others`) are spread widest across the
    viewer's line of sight is kept, so that nothing stands hidden behind its neighbour.
    Returns a (foot, direction, roll) per stick and adds them to `taken`.
    """
    # The camera does not stand straight in front of the cup: what is 1 m further back shows this much to the side.
    sight = (cup[0] - CAMERA[0]) / (cup[1] - CAMERA[1])

    def across(p):
        return p.x - sight * p.y

    best = None
    for attempt in range(600):
        rng = random.Random(seed * 1000 + attempt)
        trial = list(taken)
        found = []
        for radius, length in sticks:
            got = lean(rng, cup, radius, length, trial, spread, box)
            if got is None:
                break
            found.append((got[0], got[1], rng.uniform(0, 2 * math.pi)))
        else:
            tops = sorted([across(top) for _, top, _ in trial[len(taken):]] + [across(p) for p in others])
            gap = min(b - a for a, b in zip(tops, tops[1:]))
            if best is None or gap > best[0]:
                best = (gap, trial, found)
    if best is None:
        raise RuntimeError(f"desk_stuff: the cup at {cup[0]}, {cup[1]} is too full")
    taken[:] = best[1]
    return best[2]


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
        raise RuntimeError("desk_stuff: " + ", ".join(f"{name} is {why}" for name, why in sorted(wrong.items())))


# ---- things that stand in the cups (modelled along +z, foot at z = 0) ------------------
def pencil(length, paint, ferrule, eraser, wood, lead):
    """A hexagonal pencil, point up: eraser, crimped ferrule, painted body, sharpened cone."""
    return [
        ("eraser", eraser, [(0, 0), (0.0027, 0), (0.0033, 0.0007), (0.0033, 0.0075)], 10, 40, True),
        ("ferrule", ferrule, [(0.0038, 0.0065), (0.0038, 0.0105), (0.0035, 0.011), (0.0038, 0.0115), (0.0038, 0.015),
                              (0.0035, 0.0155), (0.0038, 0.016), (0.0038, 0.0205)], 10, 40, False),
        ("body", paint, [(0.0039, 0.0205), (0.0039, length - 0.021)], 6, None, True),
        ("cone", wood, [(0.0036, length - 0.021), (0.0012, length - 0.0055)], 10, 40, False),
        ("lead", lead, [(0.0012, length - 0.0055), (0.00025, length), (0, length)], 10, 40, False),
    ]


def stick_pen(plastic, barrel):
    """A capped stick pen, cap up. 0.150 long."""
    return [
        ("plug", plastic, [(0, 0), (0.0031, 0), (0.0036, 0.0008), (0.0036, 0.004)], 12, 40, True),
        ("barrel", barrel, [(0.0037, 0.004), (0.0037, 0.092)], 12, 40, False),
        ("cap", plastic, [(0.0037, 0.090), (0.0046, 0.090), (0.0047, 0.092), (0.0045, 0.140), (0.0037, 0.1485),
                          (0.002, 0.150), (0, 0.150)], 12, 40, False),
    ]


def click_pen(barrel, grip, chrome):
    """A retractable pen, tip down. 0.145 long."""
    r = 0.0052
    return [
        ("tip", chrome, [(0, 0.0), (0.0006, 0.0), (0.0011, 0.003), (0.0032, 0.012), (0.0036, 0.0125), (0.0046, 0.019), (0, 0.019)], 12, 40, False),
        ("grip", grip, [(0, 0.019), (0.0050, 0.019), (0.0055, 0.021), (0.0053, 0.036), (0.0056, 0.052), (0.0056, 0.054), (0, 0.054)], 12, 40, False),
        ("barrel", barrel, [(0, 0.054), (r, 0.054), (r, 0.128), (0.0049, 0.131), (0, 0.131)], 12, 40, False),
        ("band", chrome, [(0, 0.131), (0.0050, 0.131), (0.0050, 0.135), (0.0036, 0.1355), (0, 0.1355)], 12, 40, False),
        ("clicker", chrome, [(0, 0.1355), (0.0031, 0.1355), (0.0031, 0.144), (0.0026, 0.145), (0, 0.145)], 12, 40, False),
    ]


def highlighter(ink, black):
    """A chunky highlighter, cap up. 0.122 long; squashed to an oval when built."""
    return [
        ("body", ink, [(0, 0), (0.0072, 0), (0.0086, 0.0018), (0.0098, 0.02), (0.0098, 0.074), (0.0092, 0.076)], 16, 40, False),
        ("ring", black, [(0.0092, 0.076), (0.0092, 0.0792)], 16, 40, False),
        ("cap", ink, [(0.0092, 0.079), (0.0101, 0.079), (0.0101, 0.112), (0.0094, 0.119), (0.0075, 0.122), (0, 0.122)], 16, 40, False),
    ]


def marker(barrel, cap):
    """A round marker, cap up. 0.135 long."""
    return [
        ("plug", cap, [(0, 0), (0.0066, 0), (0.0072, 0.001), (0.0072, 0.006)], 16, 40, False),
        ("barrel", barrel, [(0.0072, 0.006), (0.0078, 0.006), (0.0078, 0.086), (0.0072, 0.088), (0.0072, 0.092)], 16, 40, False),
        ("cap", cap, [(0.0072, 0.092), (0.0082, 0.092), (0.0082, 0.128), (0.0076, 0.133), (0.006, 0.135), (0, 0.135)], 16, 40, False),
    ]


def build(kit):
    top = kit.DESK["top"]

    def reg(obj, material, smooth=None, bevel=None):
        return kit.add(obj, group="objects", material=material, smooth=smooth, bevel=bevel)

    def mat(tag, colour, rough=0.6, **more):
        return kit.mat("desk_stuff_" + tag, colour, rough, **more)

    black = mat("black", "#141416", 0.42)
    steel = mat("steel", "#b4b8bd", 0.26)
    chrome = mat("chrome", "#c9ccd1", 0.2)

    def stick(name, pieces, m, squash=1.0, flip=None, clip=None):
        """Build a pen or pencil from lathed pieces and stand it with `m`. `flip` (its length) turns it end for end."""
        pre = Matrix.Diagonal((1, squash, 1, 1))
        if flip:
            pre = Matrix.Translation((0, 0, flip)) @ Matrix.Rotation(math.pi, 4, "X") @ pre
        objs = []
        for tag, material, profile, steps, smooth, cap in pieces:
            o = kit.lathe(f"desk_stuff_{name}_{tag}", profile, steps=steps, cap=cap)
            objs.append(reg(place(o, m @ pre), material, smooth=smooth))
        if clip:
            material, size, where = clip
            o = kit.box(f"desk_stuff_{name}_clip", size)
            objs.append(reg(place(o, m @ pre @ Matrix.Translation(where)), material))
        return kit.join(objs, "desk_stuff_" + name)

    taken = []                                   # (foot, top, radius) of everything standing in the cups

    # ==== wire-mesh pencil cup =========================================================
    cx, cy = MESH_CUP
    here = at(cx, cy, z=top)
    reg(place(kit.lathe("desk_stuff_mesh_cup_base", [(0, 0.003), (0.038, 0.003), (0.038, 0.007), (0.0404, 0.007), (0.0406, 0.0062),
                                                    (0.0406, 0.001), (0.0396, 0), (0, 0)], steps=48), here), black, smooth=40)
    ring = [(0.0396 + 0.0022 * math.cos(a), 0.0985 + 0.0022 * math.sin(a)) for a in [2 * math.pi * k / 8 for k in range(9)]]
    reg(place(kit.lathe("desk_stuff_mesh_cup_rim", ring, steps=48, cap=False), here), black, smooth=60)
    # the wall: a plain cylinder whose texture is the mesh, holes cut out by alpha
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    steps, r, za, zb = 48, 0.0393, 0.0068, 0.0975
    tiles_u, tiles_v = 36, 13
    cols = [(bm.verts.new((r * math.cos(2 * math.pi * i / steps), r * math.sin(2 * math.pi * i / steps), za)),
             bm.verts.new((r * math.cos(2 * math.pi * i / steps), r * math.sin(2 * math.pi * i / steps), zb))) for i in range(steps)]
    for i in range(steps):
        j = (i + 1) % steps
        f = bm.faces.new([cols[i][0], cols[j][0], cols[j][1], cols[i][1]])
        for loop, (u, v) in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))):
            loop[uv].uv = (u / steps * tiles_u, v * tiles_v)
    wall = kit.obj_from_bmesh("desk_stuff_mesh_cup_wall", bm)
    reg(place(wall, here), mat("mesh", "#1b1b1e", 0.45, image_path=TEX + "mesh.png", alpha=True), smooth=60)
    mesh_cup = (cx, cy, 0.0374, top + 0.003, top + 0.0985)

    # scissors, points down, leaning on the front of the rim with their handles to the viewer
    foot = Vector((cx + 0.004, cy + 0.008, top + 0.0035))
    rest = Vector((cx - 0.002, cy - 0.0334, top + 0.0985))
    m = stand(foot, rest - foot)
    red = mat("scissors_red", "#c4342c", 0.45)
    parts = []
    blade = [(0.0, 0.0), (0.0036, 0.100), (-0.001, 0.106), (-0.0075, 0.098), (-0.0008, 0.002)]
    for tag, sx, y in (("a", 1, -0.0008), ("b", -1, 0.0008)):
        pts = [(sx * px, pz) for px, pz in blade]
        if sx < 0:
            pts.reverse()
        o = kit.extrude_outline("desk_stuff_scissors_blade_" + tag, pts, 0.0014)
        parts.append(reg(place(o, m @ Matrix.Translation((0, y, 0))), steel))
    screw = kit.lathe("desk_stuff_scissors_screw", [(0.0034, 0.0), (0.003, 0.0008), (0, 0.001)], steps=10)
    parts.append(reg(place(screw, m @ Matrix.Translation((0, -0.0015, 0.096)) @ Matrix.Rotation(math.pi / 2, 4, "X")), chrome, smooth=40))
    for tag, sx, centre, ra, rb, tilt in (("finger", 1, (0.0195, 0.147), 0.0125, 0.0235, -0.2), ("thumb", -1, (-0.0165, 0.141), 0.0105, 0.0135, 0.16)):
        loop = []
        for k in range(24):
            a = 2 * math.pi * k / 24
            px, pz = ra * math.cos(a), rb * math.sin(a)
            loop.append((centre[0] + px * math.cos(tilt) - pz * math.sin(tilt), 0.0, centre[1] + px * math.sin(tilt) + pz * math.cos(tilt)))
        o = tube(kit, "desk_stuff_scissors_" + tag, loop, 0.0034, 0.0042, sides=8, up=(0, 1, 0), closed=True)
        parts.append(reg(place(o, m), red, smooth=60))
        low = min(loop, key=lambda p: p[2] + abs(p[0]) * 0.8)            # where the shank meets the loop
        shank = tube(kit, "desk_stuff_scissors_shank_" + tag, [(sx * 0.002, 0, 0.100), (sx * 0.005, 0, 0.111), low], 0.0036, 0.0042, sides=8, up=(0, 1, 0))
        parts.append(reg(place(shank, m), red, smooth=60))
    kit.join(parts, "desk_stuff_scissors")
    zdir = (rest - foot).normalized()
    xdir = Vector((m[0][0], m[1][0], m[2][0]))
    pivot, crown = foot + zdir * 0.098, foot + zdir * 0.172
    taken.append((foot, pivot, 0.0085))
    taken.append((pivot, crown + xdir * 0.021, 0.014))
    taken.append((pivot, crown - xdir * 0.018, 0.012))

    yellow = mat("pencil_yellow", "#e8b01c", 0.42)
    green = mat("pencil_green", "#1f5d41", 0.42)
    wood = mat("pencil_wood", "#d9b88a", 0.8)
    lead = mat("pencil_lead", "#38383b", 0.5)
    eraser = mat("pencil_eraser", "#d98b86", 0.85)
    brass = mat("pencil_ferrule", "#b9a468", 0.3)
    alu = mat("pencil_ferrule_silver", "#a9adb2", 0.3)
    blue = mat("pen_blue", "#1c3f94", 0.35)
    clear = mat("pen_barrel", "#e2e4e3", 0.3)
    sticks = (
        ("pencil_a", 0.0042, 0.178, pencil(0.178, yellow, brass, eraser, wood, lead), {}),
        ("pen_stick", 0.0048, 0.150, stick_pen(blue, clear), dict(clip=(blue, (0.0028, 0.0012, 0.038), (0, -0.0054, 0.121)))),
        ("pencil_b", 0.0042, 0.164, pencil(0.164, yellow, brass, eraser, wood, lead), dict(flip=0.164)),
        ("pen_click", 0.0056, 0.145, click_pen(mat("pen_black", "#1d1d20", 0.3, coat=0.3), mat("pen_grip", "#2a2a2e", 0.85), chrome),
         dict(clip=(chrome, (0.0032, 0.0012, 0.04), (0, -0.0066, 0.113)))),
        ("pencil_c", 0.0042, 0.150, pencil(0.150, green, alu, eraser, wood, lead), {}),
        ("pencil_d", 0.0042, 0.171, pencil(0.171, wood, alu, mat("pencil_eraser_white", "#e9e6df", 0.85), wood, lead), dict(flip=0.171)),
    )
    leans = fill(mesh_cup, [(s[1], s[2]) for s in sticks], taken, seed=1, spread=2.2, box=MESH_CUP_BOX,
                 others=(crown + xdir * 0.021, crown - xdir * 0.018))
    for (name, radius, length, pieces, extra), (foot, d, roll) in zip(sticks, leans):
        stick(name, pieces, stand(foot, d, roll), **extra)

    # ==== ceramic cup ===================================================================
    cx, cy = CERAMIC_CUP
    here = at(cx, cy, z=top)
    H = 0.085
    dip = 0.027                                   # the glaze stops here; below it the cup is dipped blue
    R = 0.036
    outer_low = [(0, 0.0012), (R - 0.006, 0.0012), (R - 0.0055, 0.0), (R - 0.004, 0.0), (R - 0.0015, 0.0015), (R, 0.006), (R, dip)]
    rest_of = [(R, dip), (R, H - 0.003), (R - 0.0006, H - 0.0008), (R - 0.0018, H), (R - 0.0032, H - 0.0008), (R - 0.0038, H - 0.003),
               (R - 0.0042, 0.009), (R - 0.006, 0.0065), (0, 0.006)]
    reg(place(kit.lathe("desk_stuff_cup_dip", outer_low, steps=48, cap=False), here), mat("cup_dip", "#3f5f7d", 0.4, coat=0.3), smooth=40)
    reg(place(kit.lathe("desk_stuff_cup_glaze", rest_of, steps=48, cap=False), here), mat("cup_glaze", "#ebe5d8", 0.35, coat=0.4), smooth=40)
    cup = (cx, cy, R - 0.005, top + 0.006, top + H - 0.002)

    hl = 0.62                                     # highlighters are oval
    sticks = (
        ("hl_yellow", 0.0088, 0.122, highlighter(mat("hl_yellow", "#e4ea2c", 0.45), black), dict(squash=hl)),
        ("marker_black", 0.0084, 0.135, marker(mat("marker_black", "#1c1c1f", 0.4), mat("marker_grey", "#6d7076", 0.4)), {}),
        ("hl_pink", 0.0088, 0.122, highlighter(mat("hl_pink", "#f7549b", 0.45), black), dict(squash=hl)),
        ("marker_blue", 0.0084, 0.135, marker(mat("marker_white", "#ecebe6", 0.35), mat("marker_blue", "#2456b8", 0.4)), {}),
        ("hl_green", 0.0088, 0.122, highlighter(mat("hl_green", "#5fd64a", 0.45), black), dict(squash=hl)),
    )
    leans = fill(cup, [(s[1], s[2]) for s in sticks], taken, seed=1, spread=math.pi, box=CERAMIC_CUP_BOX)
    for (name, radius, length, pieces, extra), (foot, d, roll) in zip(sticks, leans):
        stick(name, pieces, stand(foot, d, roll), **extra)

    # ==== tape dispenser ===================================================================
    # Modelled with its nose (the cutter) at u = 0 and its back at u = 0.148; u runs along x.
    here = at(*DISPENSER, top) @ Matrix.Translation((-0.074, 0, 0))
    body = mat("dispenser", "#4f6d6b", 0.42, coat=0.25)
    b = 0.0015                                    # the rubber pad it stands on
    hub_u, hub_z = 0.100, 0.0475
    notch = [(hub_u + 0.0048 * math.cos(a), hub_z + 0.0048 * math.sin(a)) for a in [-math.pi * k / 6 for k in range(7)]]
    side = ([(0.006, b), (0.142, b), (0.146, b + 0.002), (0.148, b + 0.006), (0.148, 0.033), (0.1465, 0.040), (0.142, 0.046),
             (0.135, 0.051), (0.126, 0.054), (0.116, 0.055), (hub_u + 0.0048, 0.055)]
            + notch
            + [(hub_u - 0.0048, 0.0548), (0.088, 0.0535), (0.078, 0.050), (0.066, 0.0445), (0.054, 0.039), (0.042, 0.0345),
               (0.030, 0.033), (0.020, 0.035), (0.011, 0.040), (0.0045, 0.0445), (0.0015, 0.0445), (0.0, 0.042), (0.0005, 0.034),
               (0.003, 0.012), (0.004, b + 0.003)])
    under = [(hub_u + 0.0305 * math.cos(a), hub_z + 0.0305 * math.sin(a)) for a in [math.radians(-15 - 15 * k) for k in range(11)]]
    floor = ([(0.006, b), (0.142, b), (0.146, b + 0.002), (0.147, b + 0.006), (0.147, 0.030), (0.144, 0.037), (0.137, 0.040)]
             + under
             + [(0.062, 0.038), (0.052, 0.0355), (0.042, 0.032), (0.030, 0.0305), (0.020, 0.0325), (0.011, 0.0375), (0.0045, 0.042),
                (0.0018, 0.042), (0.0005, 0.040), (0.001, 0.034), (0.0035, 0.012), (0.0045, b + 0.003)])
    parts = []
    for tag, y in (("near", -0.0215), ("far", 0.0215)):
        o = kit.extrude_outline("desk_stuff_dispenser_wall_" + tag, side, 0.017)
        parts.append(flatten(kit, reg(place(o, here @ Matrix.Translation((0, y, 0))), body, smooth=40, bevel=0.0012)))
    o = kit.extrude_outline("desk_stuff_dispenser_floor", floor, 0.028)
    parts.append(reg(place(o, here), body, smooth=40))
    o = kit.box("desk_stuff_dispenser_pad", (0.140, 0.056, b))
    parts.append(reg(place(o, here @ Matrix.Translation((0.074, 0, b / 2))), mat("rubber", "#121213", 0.9)))
    # the roll on its hub; the lathe's axis is turned to lie across the dispenser
    across = here @ Matrix.Translation((hub_u, 0, hub_z)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    tape = mat("tape", "#ebe7d6", 0.28, coat=0.4)
    roll_r = 0.027
    o = kit.lathe("desk_stuff_dispenser_roll", [(0.0135, -0.0095), (roll_r, -0.0095), (roll_r, 0.0095), (0.0135, 0.0095), (0.0135, -0.0095)], steps=40, cap=False)
    parts.append(reg(place(o, across), tape, smooth=40))
    o = kit.lathe("desk_stuff_dispenser_hub", [(0, -0.0085), (0.0105, -0.0085), (0.0115, -0.010), (0.0134, -0.010), (0.0134, 0.010),
                                              (0.0115, 0.010), (0.0105, 0.0085), (0, 0.0085)], steps=32)
    hub = mat("hub", "#2b2d30", 0.4)
    parts.append(reg(place(o, across), hub, smooth=40))
    o = kit.lathe("desk_stuff_dispenser_axle", [(0, -0.0295), (0.0040, -0.0295), (0.0045, -0.029), (0.0045, 0.029), (0.0040, 0.0295), (0, 0.0295)], steps=12)
    parts.append(reg(place(o, across), hub, smooth=40))
    # the serrated cutter on the nose, and the tape pulled from the top of the roll down onto it
    edge, base = Vector((-0.0012, 0.0478)), Vector((0.0003, 0.039))
    tooth = (base - edge).normalized() * 0.0013
    bm = bmesh.new()
    kit.uv_layer(bm)
    teeth, width = 11, 0.022
    rows = []
    for i in range(2 * teeth + 1):
        y = -width / 2 + width * i / (2 * teeth)
        tip = edge if i % 2 == 0 else edge + tooth
        rows.append((bm.verts.new((base.x, y, base.y)), bm.verts.new((tip.x, y, tip.y))))
    for a, c in zip(rows, rows[1:]):
        bm.faces.new([a[0], c[0], c[1], a[1]])
    parts.append(reg(place(kit.obj_from_bmesh("desk_stuff_dispenser_cutter", bm), here), steel))
    centre = Vector((hub_u, hub_z))
    to_hub = centre - edge
    reach = math.sqrt(to_hub.length_squared - roll_r ** 2)
    angle = math.atan2(to_hub.y, to_hub.x) + math.asin(roll_r / to_hub.length)
    leave = edge + Vector((math.cos(angle), math.sin(angle))) * reach        # where the tape leaves the roll
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    f = bm.faces.new([bm.verts.new((edge.x, -0.0095, edge.y + 0.0002)), bm.verts.new((leave.x, -0.0095, leave.y)),
                      bm.verts.new((leave.x, 0.0095, leave.y)), bm.verts.new((edge.x, 0.0095, edge.y + 0.0002))])
    for loop, st in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = st
    parts.append(reg(place(kit.obj_from_bmesh("desk_stuff_dispenser_tape", bm), here), tape))
    kit.join(parts, "desk_stuff_dispenser")

    # ==== two loose rolls: masking tape lying flat, washi tape askew on top of it =================
    rx, ry, rturn = ROLLS
    here = at(rx, ry, rturn, top)
    card = mat("tape_core", "#a38360", 0.85)
    parts = []
    o = kit.lathe("desk_stuff_masking_core", [(0.0185, 0), (0.0205, 0), (0.0205, 0.018), (0.0185, 0.018), (0.0185, 0)], steps=40, cap=False)
    parts.append(reg(place(o, here), card, smooth=40))
    o = kit.lathe("desk_stuff_masking_tape", [(0.0205, 0.0004), (0.029, 0.0004), (0.029, 0.0176), (0.0205, 0.0176), (0.0205, 0.0004)], steps=40, cap=False)
    parts.append(reg(place(o, here), mat("masking", "#e2d1a0", 0.75), smooth=40))
    kit.join(parts, "desk_stuff_masking")
    here = at(rx + 0.005, ry - 0.004, rturn + 52, top + 0.018)
    parts = []
    o = kit.lathe("desk_stuff_washi_core", [(0.0125, 0), (0.014, 0), (0.014, 0.015), (0.0125, 0.015), (0.0125, 0)], steps=40, cap=False)
    parts.append(reg(place(o, here), mat("washi_core", "#efece4", 0.85), smooth=40))
    o = kit.lathe("desk_stuff_washi_tape", [(0.014, 0.0004), (0.0205, 0.0004), (0.0205, 0.0146), (0.014, 0.0146), (0.014, 0.0004)], steps=40, cap=False)
    parts.append(reg(place(o, here), mat("washi_side", "#e6a892", 0.8), smooth=40))
    o = kit.lathe("desk_stuff_washi_face", [(0.0207, 0.0006), (0.0207, 0.0144)], steps=40, cap=False)
    parts.append(reg(place(o, here), mat("washi", "#e2705c", 0.75, image_path=TEX + "washi.png"), smooth=60))
    kit.join(parts, "desk_stuff_washi")

    # ==== sticky notes ==========================================================================
    notes = mat("notes", "#f7e470", 0.9, image_path=TEX + "notes.png")
    paper = dict(yellow=mat("note_yellow", "#f7e470", 0.9), pink=mat("note_pink", "#f692b8", 0.9), blue=mat("note_blue", "#96ceec", 0.9))

    def pad(name, size, slabs, colour, m, tile, curl=None, segments=(1, 1)):
        """A pad: a few slabs of sheets, each slipped a little about the glued edge, and its top sheet."""
        objs, z = [], 0.0
        hinge = Matrix.Translation((0, size / 2, 0))
        for i, (thick, slip, shift) in enumerate(slabs):
            o = kit.box(f"desk_stuff_{name}_{i}", (size, size, thick))
            fan = hinge @ Matrix.Rotation(math.radians(slip), 4, "Z") @ hinge.inverted() @ Matrix.Translation((shift, 0, z + thick / 2))
            objs.append(reg(place(o, m @ fan), paper[colour]))
            z += thick
        o = sheet(kit, f"desk_stuff_{name}_top", size, tile, segments, curl)
        objs.append(reg(place(o, m @ Matrix.Translation((0, 0, z + 0.00015))), notes, smooth=60))
        kit.join(objs, "desk_stuff_" + name)
        return z

    def lifting(size, height, power, corner):
        """A sheet that lifts toward its free edge (-y), more at one corner (`corner` = +1 right, -1 left)."""
        def curl(x, y):
            d = max(0.0, (size / 2 - 0.012 - y) / (size - 0.012))
            return height * d ** power * (1.0 + 0.55 * corner * x / (size / 2))
        return curl

    px, py, pturn = PADS
    yellow_pad = at(px, py, pturn, top)
    h = pad("pad_yellow", 0.076, ((0.0045, 0.0, 0.0), (0.004, 0.9, 0.0004), (0.0045, -0.7, -0.0003)), "yellow", yellow_pad, (1, 1))
    pink_pad = at(px - 0.003, py + 0.005, pturn + 9, top + h + 0.0003)
    pad("pad_pink", 0.076, ((0.004, 0.0, 0.0), (0.0035, -1.1, 0.0003), (0.003, 0.8, -0.0004)), "pink", pink_pad, (1, 0),
        curl=lifting(0.076, 0.0075, 2.6, 1), segments=(8, 10))
    pad("pad_blue", 0.051, ((0.005, 0.0, 0.0), (0.004, 1.2, 0.0003)), "blue", at(*BLUE_PAD, top), (0, 1))
    # One note stuck to the desk. Its glued edge is the one nearer the viewer, so the
    # rest of it curls up facing them (the camera is too low to see a note lying flat).
    o = sheet(kit, "desk_stuff_note", 0.076, (0, 0), (8, 12), lifting(0.076, 0.017, 1.8, -1))
    reg(place(o, at(*NOTE, top + 0.0003)), notes, smooth=60)

    # ==== eraser, USB stick, paper clips ===========================================================
    here = at(*ERASER, top)
    parts = []
    o = kit.box("desk_stuff_eraser_block", (0.044, 0.019, 0.0115))
    parts.append(reg(place(o, here @ Matrix.Translation((0, 0, 0.0061))), mat("eraser", "#f2efe8", 0.85), bevel=0.0016))
    o = kit.box("desk_stuff_eraser_sleeve", (0.026, 0.0198, 0.0123))       # it is the paper sleeve that touches the desk
    parts.append(reg(place(o, here @ Matrix.Translation((0.005, 0, 0.00615))), mat("eraser_sleeve", "#2c5aa4", 0.8), bevel=0.0004))
    kit.join(parts, "desk_stuff_eraser")

    here = at(*USB, top)
    parts = []
    o = kit.box("desk_stuff_usb_body", (0.040, 0.0175, 0.0085))
    parts.append(reg(place(o, here @ Matrix.Translation((0, 0, 0.00425))), mat("usb", "#22262c", 0.4), bevel=0.0016))
    o = kit.box("desk_stuff_usb_plug", (0.013, 0.0122, 0.0046))
    parts.append(reg(place(o, here @ Matrix.Translation((0.0262, 0, 0.00425))), chrome, bevel=0.0004))
    o = kit.box("desk_stuff_usb_slide", (0.012, 0.007, 0.001))
    parts.append(reg(place(o, here @ Matrix.Translation((-0.004, 0, 0.0088))), mat("usb_slide", "#8b9096", 0.4), bevel=0.0003))
    kit.join(parts, "desk_stuff_usb")

    # a paper clip: three straights joined by three U-turns
    def turn_about(centre, radius, a0, a1, n=6):
        return [(centre[0] + radius * math.cos(a0 + (a1 - a0) * k / n), centre[1] + radius * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]

    q = math.pi / 2
    wire = ([(-0.006, 0.00425)] + turn_about((0.0118, 0.0), 0.00425, q, -q)
            + turn_about((-0.0125, -0.00075), 0.0035, -q, -3 * q) + turn_about((0.0075, 0.0004), 0.00235, q, -q) + [(-0.007, -0.00195)])
    for i, (x, y, deg) in enumerate(CLIPS):
        o = tube(kit, f"desk_stuff_clip_{i}", [(px, py, 0.00048) for px, py in wire], 0.00045, sides=5)
        reg(place(o, at(x, y, deg, top)), mat("clip_blue", "#2f6fb5", 0.35) if i == 1 else steel, smooth=60)

    mine = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(N)]
    bpy.context.view_layer.update()
    keep_clear(kit, mine)
    corners = [o.matrix_world @ Vector(c) for o in mine for c in o.bound_box]
    lo = [round(min(c[i] for c in corners), 3) for i in range(3)]
    hi = [round(max(c[i] for c in corners), 3) for i in range(3)]
    print(f"desk_stuff: {len(mine)} objects, {kit.triangles(mine)} triangles, bounds {lo} to {hi}")
