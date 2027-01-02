"""
The computer setup on the desk, after reference/photos/desk-setup.jpg: everything in it but the
laptop, which the website draws itself. All decoration.

  the monitor    a 24-inch monitor right of the laptop, switched off: a thin-bezelled head on a
                 neck and a flat base plate, with a round charging pad on the plate. No maker's
                 mark anywhere.
  the keyboard   a compact mechanical keyboard in front of the monitor: a black case with its
                 keys sunk in a well, six rows of sculpted caps (grey letters, darker modifiers,
                 a teal Enter, pastel arrows, a patterned Esc), a small display and a knob in
                 its top-right corner. Its legends are one sheet, drawn by
                 blender/tools/make_desk_setup.py.
  the cables     laptop to monitor (an elbow plug in the laptop's left side, round behind the
                 laptop and along the back of the desk), keyboard to monitor, the charging
                 pad's lead, and the monitor's power cable along the back of the desk, over its
                 right end and down to the floor. They plug into the underside of the monitor's
                 back, as monitors have it.

Each thing is modelled in its own frame (x across, y away from the viewer, z up from the desk)
and then moved into the room. `keep_clear` checks where everything ended up.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

N = "desk_setup_"
TEX = "blender/textures/desk_setup_"

# ---- the monitor ------------------------------------------------------------------------
MON_X, MON_FRONT = 0.70, 0.100       # the middle of the screen, and the plane of its glass
HEAD_W, HEAD_Z0, HEAD_Z1 = 0.544, 0.064, 0.388
HEAD_T = 0.0105                      # the slab the screen is set in
BEZEL, CHIN = 0.0021, 0.0175         # the plastic round the glass: top and sides, and below
HOUSING_Y = 0.150                    # the back of the housing behind the slab
PORT_Y, PORT_Z = 0.135, 0.115        # the sockets look down from the housing's underside
PLATE = dict(x0=0.578, x1=0.822, y0=0.072, y1=0.262, t=0.006)
NECK = dict(hw=0.034, y0=0.203, y1=0.231, top=0.288)
PAD = (0.762, 0.102)                 # the charging pad on the plate
# where each cable meets the monitor (x of its socket)
PORT_KEYBOARD, PORT_LAPTOP, PORT_PAD, PORT_POWER = 0.612, 0.645, 0.762, 0.800

# ---- the keyboard -------------------------------------------------------------------------
KB_X, KB_Y = 0.54, -0.16             # the middle of its case
KB_W, KB_D = 0.336, 0.124
KB_FOOT = 0.0015                     # it stands on rubber feet this tall
KB_FRONT = 0.0185                    # height of the case's rim at the front
KB_TILT = 6.0                        # degrees the rim, and with it the keys, rises toward the back
KB_WELL = 0.0045                     # how far below the rim the keys' bed lies
KB_PORT = -0.070                     # its socket, from the middle of the back face
PITCH = 0.018                        # from key to key (a little under the usual 19 mm, to fit the desk)

# ---- shared with tools/make_desk_setup.py -----------------------------------------------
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
# -------------------------------------------------------------------------------------------

# A cap, in metres: the gap between neighbours, how far its top is set in from its foot at the
# sides, front and back, and the rounding of the top's edge. (The sheet's TOP_LESS and TOP_DEPTH
# follow from these: 1 + 2 * 2.6 + 2 * 0.4 = 7.0 mm and 17 - 2.6 - 1.4 - 2 * 0.4 = 12.2 mm.)
CAP_GAP, CAP_IN, CAP_IN_FRONT, CAP_IN_BACK, CAP_EDGE = 0.001, 0.0026, 0.0026, 0.0014, 0.0004
CAP_FOOT = -0.0005               # the caps' feet, from the rim
CAP_DISH = 0.00045
# the sculpting of each row: height of the top at its middle, and degrees it faces the typist
ROW_SHAPE = ((0.0082, 9.0), (0.0082, 9.0), (0.0069, 5.0), (0.0062, 1.0), (0.0066, -6.0), (0.0066, -6.0))

# ---- the cables ---------------------------------------------------------------------------
R_CABLE, R_POWER, R_LEAD = 0.00225, 0.0026, 0.0016
LAPTOP_PORT = 0.25               # the plug sits this far along the laptop's left side, from its back corner
LAPTOP_BASE = 0.0085             # the height of the laptop's base as the website draws it
LAPTOP_LID = 0.075               # how far back the open lid leans at its top
BOTTLE = (0.372, 0.12, 0.045)
# what the cables may use (the brief's corridors)
LEFT_LIMIT = -0.225              # the laptop's cable stays right of this
BACK_STRIP = (0.255, 0.29)       # behind the laptop, as far as the stand
POWER_STRIP = (0.275, 0.29)      # right of the stand, behind the file holder and the lamp
STAND_ZONE = (0.57, 0.83, 0.06, 0.275)
KEYBOARD_ZONE = (0.37, 0.71, -0.235, -0.085)
KEYBOARD_RUN = (0.40, 0.70, -0.085, 0.10)


# ---- helpers ----------------------------------------------------------------------
def place(obj, m):
    """Move an object's mesh (the object itself stays at the origin)."""
    obj.data.transform(m)
    obj.data.update()
    return obj


def at(x, y, turn=0.0, z=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def move(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def spin(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def rounded(w, d, r, n=4):
    """The outline of a w x d rectangle with rounded corners, counter-clockwise from its right side."""
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((sx * (w / 2 - r) + r * math.cos(a), sy * (d / 2 - r) + r * math.sin(a)))
    return pts


def slab(kit, name, w, d, h, r, n=4):
    """A plate with rounded corners lying flat: w along x, d along y, from z = 0 up to h."""
    return loft(kit, name, [[(x, y, z) for x, y in rounded(w, d, r, n)] for z in (0.0, h)])


def loft(kit, name, rings, caps=(True, True)):
    """Skin a list of closed rings (each the same number of points) and cap its ends."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    if caps[0]:
        bm.faces.new(list(reversed(vs[0])))
    if caps[1]:
        bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def flat(kit, name, w, d):
    """A rectangle lying flat and facing up."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    bm.faces.new([bm.verts.new((sx * w / 2, sy * d / 2, 0.0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return kit.obj_from_bmesh(name, bm)


def flatten(kit, obj, narrow=0.004):
    """
    Apply an object's bevel, then shade its broad faces flat so that only the rounded edges and
    corners catch the light. A face is broad when none of its edges is as short as `narrow`.
    """
    kit.apply_modifiers(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for f in bm.faces:
        if min(e.calc_length() for e in f.edges) > narrow:
            f.smooth = False
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def frame(origin, axis, wide):
    """A frame at `origin` whose z runs along `axis` and whose x is as near `wide` as that allows."""
    z = Vector(axis).normalized()
    x = Vector(wide)
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


class Maker:
    """What every thing needs to build itself: the kit, and this part's way of registering and of naming materials."""

    def __init__(self, kit):
        self.kit = kit

    def reg(self, obj, material, smooth=None, bevel=None, segments=2):
        return self.kit.add(obj, group="objects", material=material, smooth=smooth, bevel=bevel, bevel_segments=segments)

    def mat(self, tag, colour, rough=0.6, **more):
        return self.kit.mat(N + tag, colour, rough, **more)

    def block(self, name, size, m, material, bevel=None, segments=2):
        """A box of `size`, its centre where `m` puts the origin; its bevel applied and its faces flat."""
        o = self.reg(place(self.kit.box(N + name, size), m), material, smooth=40 if bevel else None, bevel=bevel, segments=segments)
        return flatten(self.kit, o) if bevel else o


# ---- the monitor ------------------------------------------------------------------------
def monitor(k):
    """The head, its housing behind, and the stand: a neck with a hinge, on a flat plate."""
    kit = k.kit
    shell = k.mat("monitor", "#202125", 0.40)
    glass = k.mat("monitor_screen", "#06070b", 0.12, coat=0.5)
    h = HEAD_Z1 - HEAD_Z0
    zc = (HEAD_Z0 + HEAD_Z1) / 2
    lip = 0.0005                                    # the glass stands this proud of the plastic

    parts = [k.block("head", (HEAD_W, HEAD_T - lip, h), move(MON_X, MON_FRONT + lip + (HEAD_T - lip) / 2, zc), shell, bevel=0.0022, segments=3)]
    # the housing behind the slab: its underside is level (the sockets are in it), the rest slopes in
    ring_a = [(MON_X + x, MON_FRONT + HEAD_T - 0.0004, 0.2385 + z) for x, z in rounded(0.46, 0.247, 0.016, 3)]
    ring_b = [(MON_X + x, HOUSING_Y, 0.2225 + z) for x, z in rounded(0.34, 0.215, 0.016, 3)]
    o = k.reg(loft(kit, N + "housing", [ring_a, ring_b], caps=(False, True)), shell, smooth=40, bevel=0.003)
    parts.append(flatten(kit, o, narrow=0.01))
    kit.join(parts, N + "monitor_head")

    sw, sh = HEAD_W - 2 * BEZEL, h - BEZEL - CHIN
    k.block("monitor_screen", (sw, 0.0014, sh), move(MON_X, MON_FRONT + 0.0007, HEAD_Z0 + CHIN + sh / 2), glass, bevel=0.0003, segments=1)
    # the power light at the right of the chin: a pale dot, not lit
    dot = kit.lathe(N + "monitor_light", [(0, 0.0002), (0.0011, 0.0002), (0.0013, 0.0)], steps=12, cap=False)
    k.reg(place(dot, move(MON_X + HEAD_W / 2 - 0.026, MON_FRONT + lip, HEAD_Z0 + CHIN / 2) @ spin("X", 90)), k.mat("monitor_light", "#b9c0ca", 0.3), smooth=40)

    # the stand
    stand = k.mat("monitor_stand", "#222326", 0.38)
    px, py = (PLATE["x0"] + PLATE["x1"]) / 2, (PLATE["y0"] + PLATE["y1"]) / 2
    o = slab(kit, N + "stand_plate", PLATE["x1"] - PLATE["x0"], PLATE["y1"] - PLATE["y0"], PLATE["t"], 0.014, n=5)
    parts = [flatten(kit, k.reg(place(o, move(px, py)), stand, smooth=40, bevel=0.0014))]
    yc, nd = (NECK["y0"] + NECK["y1"]) / 2, NECK["y1"] - NECK["y0"]
    rings = [[(MON_X + x * f, yc + lean + y * f, z) for x, y in rounded(2 * NECK["hw"], nd, 0.007, 3)]
             for z, f, lean in ((PLATE["t"] - 0.001, 1.0, 0.0), (NECK["top"], 0.88, -0.004))]
    parts.append(flatten(kit, k.reg(loft(kit, N + "stand_neck", rings), stand, smooth=40, bevel=0.003)))
    # the arm from the neck to the housing, and the barrel of its tilt hinge
    parts.append(k.block("stand_arm", (0.076, 0.058, 0.064), move(MON_X, HOUSING_Y - 0.002 + 0.029, 0.230), stand, bevel=0.004))
    e, hw, r = 0.002, 0.045, 0.0135
    barrel = kit.lathe(N + "stand_hinge", [(0, -hw), (r - e, -hw), (r, -hw + e), (r, hw - e), (r - e, hw), (0, hw)], steps=20)
    parts.append(k.reg(place(barrel, move(MON_X, 0.1865, 0.230) @ spin("Y", 90)), shell, smooth=40))
    kit.join(parts, N + "monitor_stand")

    # the charging pad: a low black puck with a pale ring let into its top
    here = move(PAD[0], PAD[1], PLATE["t"])
    body = [(0, 0), (0.0268, 0), (0.028, 0.0012), (0.028, 0.0082), (0.0272, 0.0099), (0.0252, 0.0108), (0, 0.0108)]
    parts = [k.reg(place(kit.lathe(N + "pad_body", body, steps=32), here), k.mat("pad", "#18191b", 0.5), smooth=40)]
    ring = kit.lathe(N + "pad_ring", [(0.0118, 0.0110), (0.0124, 0.0112), (0.0176, 0.0112), (0.0182, 0.0110)], steps=32, cap=False)
    parts.append(k.reg(place(ring, here), k.mat("pad_ring", "#a7abb2", 0.35), smooth=40))
    kit.join(parts, N + "pad")


# ---- the keyboard -------------------------------------------------------------------------
def cap_outline(hx, y0, y1, r, m):
    """
    A cap's outline at one level: 14 + 2 m points, counter-clockwise seen from above, from the
    right end of the back edge. Each corner is three points; the long edges carry m stations and
    the short ones one.
    """
    a = hx - r
    xs = [-a + 2 * a * (j + 1) / (m + 1) for j in range(m)]

    def arc(cx, cy, a0):
        return [(cx + r * math.cos(math.radians(a0 + 45 * i)), cy + r * math.sin(math.radians(a0 + 45 * i))) for i in range(3)]

    pts = arc(a, y1 - r, 0) + [(x, y1) for x in reversed(xs)] + arc(-a, y1 - r, 90) + [(-hx, (y0 + y1) / 2)]
    pts += arc(-a, y0 + r, 180) + [(x, y0) for x in xs] + arc(a, y0 + r, 270) + [(hx, (y0 + y1) / 2)]
    return pts, xs


def keycaps(kit, name, board, row_y):
    """
    Every cap, as one mesh. A cap is a foot, two rings that round its shoulder and a top that is
    dished from side to side (the space bar is crowned instead). Its top takes its cell of the
    sheet; every other face is pinned to the square of the cap's colour.
    """
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    unit = 1.0 / COLS
    band = ROW_PX / SHEET[1]
    swatch = {c: ((i + 0.5) / len(COLOURS), (1.0 - len(KEYS) * band) / 2) for i, c in enumerate(COLOURS)}
    count = 0
    for r, row in enumerate(KEYS):
        height, tilt = ROW_SHAPE[r]
        slope = math.tan(math.radians(tilt))
        u = 0.0
        for item in row:
            if not isinstance(item, tuple):
                u += item
                continue
            label, width, colour = item
            cx, cy = (u + width / 2 - COLS / 2) * PITCH, row_y(r)
            hx, hy = (width * PITCH - CAP_GAP) / 2, (PITCH - CAP_GAP) / 2
            tx, ty0, ty1 = hx - CAP_IN, -hy + CAP_IN_FRONT, hy - CAP_IN_BACK        # the top, before its edge is rounded
            tyc = (ty0 + ty1) / 2
            crowned = width > 6
            m = max(1, round(2 * (tx - 0.0014) / 0.011) - 1)

            def level(grow, radius, drop):
                """The outline `grow` outside the top's nominal edge and `drop` below it, following the top's tilt and dish."""
                pts, xs = cap_outline(tx + grow, ty0 - grow, ty1 + grow, radius, m)
                out = []
                for x, y in pts:
                    dish = 0.0 if crowned else CAP_DISH * max(0.0, 1.0 - (x / tx) ** 2)
                    out.append(bm.verts.new((cx + x, cy + y, CAP_FOOT + height - drop - dish + (y - tyc) * slope)))
                return out, xs

            foot = [bm.verts.new((cx + x, cy + y, CAP_FOOT)) for x, y in cap_outline(hx, -hy, hy, 0.001, m)[0]]
            low, _ = level(0.0007, 0.0021, 0.0011)
            high, _ = level(0.00022, 0.0018, 0.00032)
            top, xs = level(-CAP_EDGE, 0.0013, 0.0)
            spine = [bm.verts.new((cx + x, cy + tyc, CAP_FOOT + height + (0.0006 if crowned else -CAP_DISH * (1.0 - (x / tx) ** 2)))) for x in xs]
            if crowned:                               # the ends of a crowned top rise with its spine
                for i in (6 + m, 13 + 2 * m):
                    top[i].co.z += 0.0004

            n = len(foot)
            pin = swatch[colour]
            for a, b in ((foot, low), (low, high), (high, top)):
                for i in range(n):
                    j = (i + 1) % n
                    f = bm.faces.new([a[i], a[j], b[j], b[i]])
                    for loop in f.loops:
                        loop[uv].uv = pin
            # the top: strips either side of the spine, and a fan round each of its ends
            faces = []
            front = [top[10 + m + j] for j in range(m)]
            back = [top[3 + m - 1 - j] for j in range(m)]
            for j in range(m - 1):
                faces.append([front[j], front[j + 1], spine[j + 1], spine[j]])
                faces.append([spine[j], spine[j + 1], back[j + 1], back[j]])
            right = [top[i % n] for i in range(10 + 2 * m - 1, n + 4)]
            left = top[3 + m - 1:10 + m + 1]
            for hub, rim in ((spine[-1], right), (spine[0], left)):
                for p, q in zip(rim, rim[1:]):
                    faces.append([hub, p, q])
            u0, u1 = (u + MARGIN) * unit, (u + width - MARGIN) * unit
            v1, v0 = 1.0 - (r + MARGIN) * band, 1.0 - (r + 1 - MARGIN) * band
            fx, fy0, fy1 = tx - CAP_EDGE, ty0 + CAP_EDGE, ty1 - CAP_EDGE
            for verts in faces:
                f = bm.faces.new(verts)
                for loop in f.loops:
                    x, y = loop.vert.co.x - cx, loop.vert.co.y - cy
                    loop[uv].uv = (u0 + (u1 - u0) * (x + fx) / (2 * fx), v0 + (v1 - v0) * (y - fy0) / (fy1 - fy0))
            u += width
            count += 1
        assert u <= COLS + 1e-6, f"row {r} is {u} units wide"
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(kit.obj_from_bmesh(name, bm), board), count


def keyboard(k):
    """The case, standing on its feet and rising toward the back, and everything set in its top."""
    kit = k.kit
    here = at(KB_X, KB_Y)
    rise = math.tan(math.radians(KB_TILT))
    black = k.mat("keyboard", "#f7f5ef", 0.42)

    def rim(y):
        return KB_FRONT + (y + KB_D / 2) * rise

    # The rim's plane, as a frame: x across, y up the slope from the front edge, z out of it.
    board = here @ move(0, -KB_D / 2, KB_FRONT) @ spin("X", KB_TILT)
    run = KB_D / math.cos(math.radians(KB_TILT))          # the length of the slope
    edge = (run - len(KEYS) * PITCH) / 2                  # from the rim's edge to the first row of keys

    def row_y(r):
        return edge + (len(KEYS) - 0.5 - r) * PITCH

    # the case: walls, a rim, and the well the keys stand in
    well_w = COLS * PITCH + 0.0024
    y0, y1 = (edge - 0.0012) * math.cos(math.radians(KB_TILT)), (run - edge + 0.0012) * math.cos(math.radians(KB_TILT))
    outer = rounded(KB_W, KB_D, 0.007, 5)
    inner = [(x, y - KB_D / 2 + (y0 + y1) / 2) for x, y in rounded(well_w, y1 - y0, 0.0025, 5)]
    bm = bmesh.new()
    kit.uv_layer(bm)
    rings = [[bm.verts.new((x, y, KB_FOOT)) for x, y in outer], [bm.verts.new((x, y, rim(y))) for x, y in outer],
             [bm.verts.new((x, y, rim(y))) for x, y in inner], [bm.verts.new((x, y, rim(y) - KB_WELL)) for x, y in inner]]
    n = len(outer)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(rings[3])
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    case = k.reg(place(kit.obj_from_bmesh(N + "keyboard_case", bm), here), black, smooth=40, bevel=0.0013)
    parts = [flatten(kit, case)]

    rubber = k.mat("rubber", "#0c0c0d", 0.9)
    for tag, sx, sy in (("fl", -1, -1), ("fr", 1, -1), ("bl", -1, 1), ("br", 1, 1)):
        parts.append(k.block("keyboard_foot_" + tag, (0.022, 0.008, KB_FOOT + 0.0004),
                             here @ move(sx * (KB_W / 2 - 0.026), sy * (KB_D / 2 - 0.013), (KB_FOOT + 0.0004) / 2), rubber))

    # where the keys leave off, the top is closed level with the rim
    def cover(tag, u0, u1, r0, r1):
        """A plate over columns u0..u1 of rows r0..r1."""
        w, d = (u1 - u0) * PITCH - 0.0006, (r1 - r0 + 1) * PITCH - 0.0006
        z = -KB_WELL / 2 - 0.0002
        parts.append(k.block("keyboard_cover_" + tag, (w, d, KB_WELL - 0.0004),
                             board @ move(((u0 + u1) / 2 - COLS / 2) * PITCH, (row_y(r0) + row_y(r1)) / 2, z), black, bevel=0.0004, segments=1))

    cover("corner", 15, 18, 0, 0)
    cover("right", 15, 18, 3, 3)
    cover("left_of_up", 15, 16, 4, 4)
    cover("right_of_up", 17, 18, 4, 4)

    # the little display (dark) and the knob, in the corner above the navigation keys
    dx = (16 - COLS / 2) * PITCH
    parts.append(k.block("keyboard_display", (0.0325, 0.0135, 0.0064), board @ move(dx, row_y(0), 0.0030), black, bevel=0.0009))
    o = flat(kit, N + "keyboard_display_glass", 0.0272, 0.0092)
    parts.append(k.reg(place(o, board @ move(dx, row_y(0), 0.0064)), k.mat("keyboard_glass", "#0a0b10", 0.14, coat=0.5)))
    knob = [(0.0079, -0.0004), (0.0081, 0.0008), (0.0078, 0.0096), (0.0072, 0.0106), (0.0058, 0.0110), (0, 0.0110)]
    o = kit.lathe(N + "keyboard_knob", knob, steps=24, cap=False)
    parts.append(k.reg(place(o, board @ move((17.5 - COLS / 2) * PITCH, row_y(0), 0)), k.mat("keyboard_knob", "#c9c8c3", 0.32), smooth=40))
    # the status light right of Enter: a small lens, not lit
    o = slab(kit, N + "keyboard_light", 0.0085, 0.0030, 0.0006, 0.00145, n=3)
    parts.append(k.reg(place(o, board @ move((17.2 - COLS / 2) * PITCH, row_y(3) - 0.0035, -0.0002)), k.mat("keyboard_light", "#8ea4cc", 0.3), smooth=40))
    kit.join(parts, N + "keyboard")

    caps, count = keycaps(kit, N + "keycaps", board, row_y)
    k.reg(caps, k.mat("keys", "#ffffff", 0.45, image_path=TEX + "keys.png"), smooth=50)
    return count


# ---- the cables ---------------------------------------------------------------------------
def spline(points, step=0.0015):
    """A centripetal Catmull-Rom curve through the points, as points about `step` apart."""
    pts = [Vector(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        t0 = 0.0
        t1 = t0 + math.sqrt((p1 - p0).length)
        t2 = t1 + math.sqrt((p2 - p1).length)
        t3 = t2 + math.sqrt((p3 - p2).length)
        n = max(2, int((p2 - p1).length / step))
        for s in range(n):
            t = t1 + (t2 - t1) * s / n
            a1 = p0 * ((t1 - t) / (t1 - t0)) + p1 * ((t - t0) / (t1 - t0))
            a2 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
            a3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
            b1 = a1 * ((t2 - t) / (t2 - t0)) + a2 * ((t - t0) / (t2 - t0))
            b2 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
            out.append(b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1)))
    out.append(pts[-1])
    return out


def thin(curve, tolerance=0.00008, longest=0.06):
    """Drop the points a curve does not need: what is left strays no further than `tolerance` from it."""
    keep = [0]
    i, n = 0, len(curve)
    while i < n - 1:
        j = i + 1
        while j + 1 < n:
            a, ab = curve[i], curve[j + 1] - curve[i]
            if ab.length > longest or any((curve[q] - a).cross(ab).length > tolerance * ab.length for q in range(i + 1, j + 1)):
                break
            j += 1
        keep.append(j)
        i = j
    return [curve[q] for q in keep]


def cable(k, name, points, radius, material, sides=8):
    """A round cable through `points`. Its rings are carried along the curve without twisting."""
    kit = k.kit
    path = thin(spline(points))
    n = len(path)
    tangents = [(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized() for i in range(n)]
    side = tangents[0].cross(Vector((0, 0, 1)))
    if side.length < 1e-4:
        side = tangents[0].cross(Vector((1, 0, 0)))
    bm = bmesh.new()
    kit.uv_layer(bm)
    rings = []
    for i, (p, t) in enumerate(zip(path, tangents)):
        if i:
            side = tangents[i - 1].rotation_difference(t) @ side
        side = (side - t * side.dot(t)).normalized()
        up = t.cross(side)
        rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * s / sides) + up * math.sin(2 * math.pi * s / sides)) * radius) for s in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for s in range(sides):
            j = (s + 1) % sides
            bm.faces.new([a[s], a[j], b[j], b[s]])
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k.reg(kit.obj_from_bmesh(N + name, bm), material, smooth=60)


def relief(k, name, here, length, radius, material, sides=12):
    """A strain relief: a sleeve along the frame's z, tapering to just over the cable's radius. Returns its far end."""
    rings = [[(rr * math.cos(2 * math.pi * (s + 0.5) / sides), rr * math.sin(2 * math.pi * (s + 0.5) / sides), z) for s in range(sides)]
             for z, rr in ((0.0, radius + 0.0012), (length * 0.55, radius + 0.0009), (length, radius + 0.0004))]
    o = k.reg(place(loft(k.kit, N + name, rings), here), material, smooth=50)
    return o, here @ Vector((0, 0, length))


def plug(k, name, base, axis, wide, w, t, length, sleeve, radius, material):
    """
    A moulded plug: its flat end at `base`, its body (w across along `wide`, t thick) running
    `length` along `axis` and drawing in to a strain relief `sleeve` long. Returns the object
    and the point where the cable leaves it.
    """
    here = frame(base, axis, wide)
    rr = radius + 0.0012

    def rect(sw, st, z):
        r = min(sw, st) * 0.3
        pts = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            pts += [(sx * (sw / 2 - r) + r * math.cos(math.radians(a0 + a)), sy * (st / 2 - r) + r * math.sin(math.radians(a0 + a)), z) for a in (0, 45, 90)]
        return pts

    rings = [rect(w, t, 0.0), rect(w, t, length * 0.74), rect(2 * rr + (w - 2 * rr) * 0.42, 2 * rr + (t - 2 * rr) * 0.42, length)]
    body = k.reg(place(loft(k.kit, N + name + "_body", rings), here), material, smooth=50)
    sleeve_obj, end = relief(k, name + "_sleeve", here @ move(0, 0, length - 0.0003), sleeve, radius, material)
    return k.kit.join([body, sleeve_obj], N + name), end


def laptop_frame(kit):
    lap = kit.LAPTOP
    return at(lap["x"], lap["y"], math.degrees(lap["turn"]))


def cables(k):
    kit = k.kit
    black = k.mat("cable", "#161618", 0.5)
    grey = k.mat("cable_grey", "#d6d5d0", 0.5)
    pale = k.mat("cable_pale", "#b9bbbf", 0.5)
    on_desk = R_CABLE + 0.0001
    on_plate = PLATE["t"] + R_CABLE + 0.0001
    down, across = (0, 0, -1), (1, 0, 0)

    # 1. laptop to monitor. An elbow plug in the laptop's left side, so that the cable leaves it
    # toward the back, close along the side; round the back corner, straight back to the wall,
    # along the back of the desk and over the stand's plate up to its socket.
    lap = laptop_frame(kit)
    side = -kit.LAPTOP["w"] / 2
    py = kit.LAPTOP["d"] / 2 - LAPTOP_PORT * kit.LAPTOP["d"]          # the socket, along the side
    pz = LAPTOP_BASE / 2
    body = k.block("laptop_plug_body", (0.0105, 0.018, 0.0056), lap @ move(side - 0.00525, py + 0.00275, pz), black, bevel=0.0012)
    out = side - 0.0065                                               # the cable's line, outside the laptop's side
    sleeve, _ = relief(k, "laptop_plug_sleeve", lap @ move(out, py + 0.0115, pz) @ spin("X", -90), 0.008, R_CABLE, black)
    kit.join([body, sleeve], N + "laptop_plug")
    x = PORT_LAPTOP
    points = [lap @ Vector(p) for p in ((out, py + 0.0190, pz), (out, py + 0.030, pz - 0.0003), (out - 0.0002, py + 0.050, on_desk + 0.0008),
                                        (out - 0.0003, py + 0.068, on_desk))]
    points += [Vector(p) for p in (
        (-0.1668, 0.105, on_desk), (-0.1690, 0.135, on_desk), (-0.1702, 0.168, on_desk), (-0.1695, 0.205, on_desk),
        (-0.1655, 0.2360, on_desk), (-0.1520, 0.2585, on_desk), (-0.1270, 0.2700, on_desk),
        (-0.090, 0.2735, on_desk), (-0.040, 0.2705, on_desk), (0.060, 0.2668, on_desk), (0.160, 0.2690, on_desk),
        (0.260, 0.2735, on_desk), (0.360, 0.2746, on_desk), (0.450, 0.2718, on_desk), (0.530, 0.2700, on_desk),
        (0.582, 0.2702, on_desk + 0.0004), (0.603, 0.2694, 0.0052), (0.6225, 0.2630, on_plate + 0.0003), (0.6385, 0.2480, on_plate),
        (x - 0.0002, 0.2250, on_plate), (x + 0.0006, 0.1950, on_plate), (x, 0.1720, on_plate), (x, 0.1600, on_plate + 0.0004),
        (x, 0.1470, 0.0124), (x, 0.1378, 0.0216), (x, 0.1338, 0.0340), (x, 0.1330, 0.0520), (x, 0.1344, 0.0700))]
    _, end = plug(k, "monitor_plug_laptop", (x, PORT_Y, PORT_Z), down, across, 0.0125, 0.0066, 0.020, 0.010, R_CABLE, black)
    cable(k, "cable_laptop", points + [end + Vector((0, 0, -0.008)), end], R_CABLE, black)

    # 2. keyboard to monitor: out of the back of the case, across the desk in a slack S, onto the
    # plate and up.
    kx, ky = KB_X + KB_PORT, KB_Y + KB_D / 2
    kz = (KB_FOOT + KB_FRONT + KB_D * math.tan(math.radians(KB_TILT))) / 2
    _, start = plug(k, "keyboard_plug", (kx, ky, kz), (0, 1, 0), across, 0.0115, 0.0060, 0.016, 0.009, R_CABLE, grey)
    x2 = PORT_KEYBOARD
    _, end = plug(k, "monitor_plug_keyboard", (x2, PORT_Y, PORT_Z), down, across, 0.0125, 0.0105, 0.020, 0.010, R_CABLE, grey)
    points = [start, start + Vector((0, 0.010, -0.0008)), (kx + 0.003, ky + 0.050, 0.0105), (kx + 0.012, ky + 0.072, 0.0045),
              (0.500, -0.006, on_desk), (0.528, 0.008, on_desk), (0.558, 0.018, on_desk), (0.584, 0.033, on_desk),
              (0.600, 0.050, 0.0040), (0.607, 0.063, 0.0074), (0.6108, 0.075, on_plate + 0.0005), (x2, 0.094, on_plate), (x2, 0.110, on_plate + 0.0004),
              (x2, 0.1235, 0.0124), (x2, 0.1325, 0.0216), (x2, 0.1365, 0.0340), (x2, 0.1372, 0.0520), (x2, 0.1356, 0.0700),
              end + Vector((0, 0, -0.008)), end]
    cable(k, "cable_keyboard", points, R_CABLE, grey)

    # 3. the monitor's power: down onto the plate, back off it and away to the right along the
    # back of the desk, over the desk's end and down to the floor.
    x3 = PORT_POWER
    _, end = plug(k, "monitor_plug_power", (x3, PORT_Y, PORT_Z), down, across, 0.024, 0.016, 0.026, 0.014, R_POWER, black)
    low, rest = PLATE["t"] + R_POWER + 0.0001, R_POWER + 0.0001
    x1, floor = kit.DESK["x1"], kit.FLOOR_Z + R_POWER + 0.0005
    corner = Vector((x1 - 0.0045, 0.0, -0.0045))                       # the centre of the desk top's rounded end
    reach = 0.0045 + R_POWER + 0.0004
    y = 0.2836
    points = [end, end + Vector((0, 0, -0.010)), (x3, 0.1366, 0.0480), (x3, 0.1375, 0.0336), (x3, 0.1410, 0.0208), (x3, 0.1500, 0.0118),
              (x3, 0.1640, low + 0.0003), (x3 + 0.0004, 0.1900, low), (x3 - 0.0003, 0.2200, low), (x3 + 0.0003, 0.2440, low),
              (0.8055, 0.2640, low), (0.8195, 0.2772, 0.0050), (0.8400, 0.2828, 0.0031), (0.8700, 0.2840, rest),
              (0.930, 0.2842, rest), (1.010, 0.2830, rest), (1.090, 0.2841, rest), (1.170, 0.2834, rest), (1.235, y, rest), (1.258, y, rest)]
    points += [(corner.x + reach * math.sin(a), y, corner.z + reach * math.cos(a)) for a in [math.radians(18 * i) for i in range(6)]]
    points += [(x1 + R_POWER + 0.0006, y, -0.030), (x1 + R_POWER + 0.0012, y + 0.0004, -0.300), (x1 + R_POWER + 0.0016, y + 0.0008, -0.620),
               (x1 + R_POWER + 0.0020, y + 0.0010, floor + 0.060), (x1 + 0.0105, y + 0.0012, floor + 0.024), (x1 + 0.0260, y + 0.0014, floor + 0.0055),
               (x1 + 0.0480, y + 0.0016, floor), (x1 + 0.0700, y + 0.0016, floor)]
    cable(k, "cable_power", points, R_POWER, black)

    # 4. the charging pad's lead: out of the back of the pad, and up in a slack loop to its socket.
    x4 = PORT_PAD
    top = PLATE["t"] + 0.0052
    _, start = relief(k, "pad_sleeve", move(PAD[0], PAD[1] + 0.0272, top) @ spin("X", -90), 0.006, R_LEAD, pale, sides=8)
    _, end = plug(k, "monitor_plug_pad", (x4, PORT_Y, PORT_Z), down, across, 0.0150, 0.0075, 0.018, 0.007, R_LEAD, pale)
    lie = PLATE["t"] + R_LEAD + 0.0001
    points = [start, start + Vector((0, 0.006, -0.0004)), (x4 + 0.0004, 0.1520, lie + 0.0006), (x4 + 0.0010, 0.1660, lie), (x4 + 0.0014, 0.1770, 0.0098),
              (x4 + 0.0016, 0.1860, 0.0170), (x4 + 0.0016, 0.1905, 0.0290), (x4 + 0.0012, 0.1860, 0.0440), (x4 + 0.0008, 0.1730, 0.0560),
              (x4 + 0.0004, 0.1560, 0.0650), (x4, 0.1430, 0.0730), (x4, 0.1370, 0.0820), end + Vector((0, 0, -0.005)), end]
    cable(k, "cable_pad", points, R_LEAD, pale, sides=6)


# ---- checks -----------------------------------------------------------------------------
def world_points(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = obj.evaluated_get(deps).to_mesh()
    pts = [obj.matrix_world @ v.co for v in mesh.vertices]
    obj.evaluated_get(deps).to_mesh_clear()
    return pts


def keep_clear(kit, objects):
    """
    Raise if anything has strayed: into the laptop or under its lid, onto the bottle, through
    the desk, out of the room the brief gives it, or (a cable) out of its corridor or into the
    monitor, its stand or the keyboard.
    """
    lap = kit.LAPTOP
    c, s = math.cos(lap["turn"]), math.sin(lap["turn"])
    hw, hd = lap["w"] / 2, lap["d"] / 2
    x1 = kit.DESK["x1"]
    e = 0.0003

    def box(p, zone, grow=0.0):
        return zone[0] - grow <= p.x <= zone[1] + grow and zone[2] - grow <= p.y <= zone[3] + grow

    def stand(p):
        return box(p, STAND_ZONE) and p.z < PORT_Z + e

    def by_the_laptop(p, lx, ly):
        """The cable's way from its plug round the back-left corner and back to the wall."""
        if not (LEFT_LIMIT < p.x < -0.15 and -0.06 < p.y < BACK_STRIP[0]):
            return False
        near = math.hypot(max(abs(lx) - hw, 0.0), max(abs(ly) - hd, 0.0)) < 0.045
        return near or p.y > 0.03

    plate = (PLATE["x0"], PLATE["x1"], PLATE["y0"], PLATE["y1"])
    neck = (MON_X - NECK["hw"], MON_X + NECK["hw"], NECK["y0"] - 0.005, NECK["y1"])
    wrong = {}
    for o in objects:
        name = o.name[len(N):]
        is_cable = name.startswith(("cable_", "laptop_plug", "keyboard_plug", "monitor_plug", "pad_sleeve"))
        for p in world_points(o):
            lx, ly = (p.x - lap["x"]) * c + (p.y - lap["y"]) * s, -(p.x - lap["x"]) * s + (p.y - lap["y"]) * c
            why = None
            if abs(lx) < hw - e and abs(ly) < hd - e and p.z < 0.03:
                why = "in the laptop"
            elif abs(lx) < hw and ly >= hd - e and ly - hd < 0.008 + max(p.z - 0.005, 0.0) * LAPTOP_LID / 0.23 and p.z < 0.27:
                why = "in the way of the laptop's lid"
            elif math.hypot(p.x - BOTTLE[0], p.y - BOTTLE[1]) < BOTTLE[2]:
                why = "on the bottle"
            elif p.z < -0.0002 and p.x < x1 - 0.008:
                why = "through the desk"
            elif not (kit.DESK["y0"] < p.y < kit.DESK["y1"]) or p.x < kit.DESK["x0"] or p.z < kit.FLOOR_Z - e:
                why = "off the desk"
            elif name in ("keyboard", "keycaps") and not (box(p, KEYBOARD_ZONE) and p.z < 0.05):
                why = "out of the keyboard's place"
            elif name in ("monitor_head", "monitor_screen", "monitor_light") and not (
                    0.425 <= p.x <= 0.975 and MON_FRONT - 1e-5 <= p.y <= 0.165 and 0.06 <= p.z <= 0.39):
                why = "out of the monitor's place"
            elif name in ("monitor_stand", "pad") and not (0.57 <= p.x <= 0.83 and 0.06 <= p.y <= 0.27 and p.z < 0.30):
                why = "out of the stand's place"
            elif is_cable:
                if box(p, plate) and p.z < PLATE["t"] - 0.0002:
                    why = "through the stand's plate"
                elif box(p, neck) and p.z > PLATE["t"]:
                    why = "through the stand's neck"
                elif 0.425 <= p.x <= 0.975 and MON_FRONT <= p.y <= HOUSING_Y and p.z > (PORT_Z + e if p.y > MON_FRONT + HEAD_T else HEAD_Z0):
                    why = "in the monitor"
                elif not name.startswith("keyboard_plug") and box(p, KEYBOARD_ZONE):
                    why = "in the keyboard"
                elif "laptop" in name and not (by_the_laptop(p, lx, ly) or stand(p) or
                                               (BACK_STRIP[0] <= p.y <= BACK_STRIP[1] and LEFT_LIMIT < p.x <= 0.62 and p.z < 0.006)):
                    why = "out of its corridor"
                elif "keyboard" in name and not (box(p, KEYBOARD_ZONE) or stand(p) or (box(p, KEYBOARD_RUN) and p.z < 0.03)):
                    why = "out of its corridor"
                elif "power" in name and not (stand(p) or (POWER_STRIP[0] <= p.y <= POWER_STRIP[1] and 0.62 <= p.x and (p.z < 0.012 or p.x > x1 - 0.008))):
                    why = "out of its corridor"
                elif "pad" in name and not stand(p):
                    why = "out of its corridor"
            if why:
                wrong.setdefault(o.name, f"{why} at ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
                break
    if wrong:
        raise RuntimeError("desk_setup: " + "; ".join(f"{name} is {why}" for name, why in sorted(wrong.items())))


def build(kit):
    k = Maker(kit)
    assert kit.DESK["top"] == 0.0, "desk_setup is modelled with the desk top at z = 0"

    monitor(k)
    keys = keyboard(k)
    cables(k)

    mine = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(N)]
    bpy.context.view_layer.update()
    keep_clear(kit, mine)
    corners = [o.matrix_world @ Vector(c) for o in mine for c in o.bound_box]
    lo = [round(min(c[i] for c in corners), 3) for i in range(3)]
    hi = [round(max(c[i] for c in corners), 3) for i in range(3)]
    print(f"desk_setup: {len(mine)} objects, {keys} keys, {kit.triangles(mine)} triangles, bounds {lo} to {hi}")
    for o in sorted(mine, key=lambda o: o.name):
        print(f"  {o.name}: {kit.triangles([o])} triangles")
