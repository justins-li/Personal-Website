"""
Everything that hangs on the wall: six posters (decoration), the felt pennant
(spot "pennant"), the race medal on its hook (spot "medal") and the ultimate
disc (spot "frisbee").

The website opens on the band of wall above the desk, so the three clickable
things hang there, side by side and below z = 0.715: the pennant over the
laptop, then the medal, then the disc. Nothing else hangs in that band. The
posters sit above it and to its sides: the owner's album cover over the
pennant, his Snoopy poster right of the disc, and four botanical prints.
Nothing hangs behind the coat stand (x = 1.49 to 1.69).

The textures come from blender/tools/make_wall_art.py: it draws the pennant to
match the owner's photo of his own, enlarges the two poster images he supplied,
and paints the medal and its ribbon. The botanical prints are the public-domain
plates in public/wall/.

Tilts are given as on the website: positive turns an item counter-clockwise as
the viewer sees it, which is a negative turn about Blender's +Y.
"""
import math

import bmesh
from mathutils import Vector

TEX = "blender/textures/"

# (name, image, centre x, centre z, width, height, tilt, roughness, corner that has come away)
POSTERS = [
    # above the left end of the bookshelf, lower than the rest
    ("orange", "public/wall/orange.jpg", -1.565, 0.94, 0.40, 0.533, -0.012, 0.85, (1, 1)),
    ("squash", "public/wall/squash.jpg", -0.835, 0.965, 0.45, 0.60, 0.016, 0.85, (-1, 1)),
    # the album cover, square, above the pennant
    ("album", TEX + "poster_album.png", -0.05, 0.865, 0.40, 0.40, -0.01, 0.5, (1, 1)),
    ("poppy", "public/wall/poppy.jpg", 0.55, 0.955, 0.39, 0.52, 0.012, 0.85, (1, 1)),
    ("lily", "public/wall/lily.jpg", 1.08, 1.105, 0.31, 0.413, -0.018, 0.85, (-1, 1)),
    # the Snoopy poster (450 : 680), right of the disc: tilted as it is, it spans x = 0.85 to 1.30 with its foot at z = 0.12
    ("snoopy", TEX + "poster_snoopy.png", 1.075, 0.4592, 0.448, 0.677, 0.003, 0.5, (1, 1)),
]

# The pennant's hoist is at x = -0.40 and its point near x = +0.30; it keeps the
# proportions of the texture (2048 : 808). The lamp's arm passes below it.
PENNANT = dict(x=-0.05, z=0.515, w=0.70, h=0.276, tilt=-0.035)
MEDAL = dict(x=0.38, top=0.670, bottom=0.292, R=0.05)
DISC = dict(x=0.60, z=0.535, r=0.15)

# The medal's relief, shared with tools/make_wall_art.py (u right, v up, 0..1 across 2R).
MEDAL_BUILDINGS = [(0.215, 0.275, 0.09), (0.285, 0.345, 0.17), (0.355, 0.41, 0.12), (0.42, 0.50, 0.25),
                   (0.51, 0.565, 0.15), (0.575, 0.64, 0.21), (0.65, 0.705, 0.13), (0.715, 0.785, 0.08)]
MEDAL_BASE = 0.50
MEDAL_BAND = (0.355, 0.485)


# ---- helpers ----------------------------------------------------------------
def _solidify(obj, thickness, offset=-1.0):
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = offset
    return mod


def _grid(kit, name, rows, location=(0, 0, 0), rotation=(0, 0, 0)):
    """A sheet through `rows`, each a list of (position, (u, v)); every row has the same length."""
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    verts = [[bm.verts.new(p) for p, _ in row] for row in rows]
    for j in range(len(rows) - 1):
        for i in range(len(rows[j]) - 1):
            corners = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            try:
                face = bm.faces.new([verts[a][b] for a, b in corners])
            except ValueError:
                continue
            for loop, (a, b) in zip(face.loops, corners):
                loop[uv].uv = rows[a][b][1]
    return kit.obj_from_bmesh(name, bm, location, rotation)


def _planar_uv(obj, cx, cz, size):
    """UVs from where each vertex is on the wall: a square of `size` centred on (cx, cz)."""
    mesh = obj.data
    layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        co = obj.matrix_basis @ mesh.vertices[loop.vertex_index].co
        layer.data[loop.index].uv = ((co.x - cx) / size + 0.5, (co.z - cz) / size + 0.5)


def _torus(kit, name, major, minor, location, rotation=(0, 0, 0), seg=28, ring=8):
    """A ring whose axis is Y (so it is seen as a circle from the front) before `rotation`."""
    rows = []
    for j in range(seg + 1):
        a = 2 * math.pi * j / seg
        row = []
        for i in range(ring + 1):
            b = 2 * math.pi * i / ring
            r = major + minor * math.cos(b)
            row.append(((r * math.cos(a), minor * math.sin(b), r * math.sin(a)), (0.5, 0.5)))
        rows.append(row)
    obj = _grid(kit, name, rows, location, rotation)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


# ---- posters ----------------------------------------------------------------
def build_posters(kit):
    for n, (name, image, cx, cz, w, h, tilt, rough, corner) in enumerate(POSTERS):
        sx, sz = 14, 18
        rows = []
        for j in range(sz + 1):
            row = []
            for i in range(sx + 1):
                u, v = i / sx, j / sz
                x, z = (u - 0.5) * w, (v - 0.5) * h
                # Paper stuck flat to the wall, so it casts no shadow on it: it only bows
                # and ripples by a fraction of a millimetre, and one corner has barely come away.
                bow = 0.0005 * math.sin(math.pi * u) * math.sin(math.pi * v)
                ripple = 0.0003 * math.sin(u * 7.3 + n * 1.7) * math.sin(v * 5.1 + n * 0.9)
                d = math.hypot(x - corner[0] * w / 2, z - corner[1] * h / 2)
                lift = 0.0016 * max(0.0, 1 - d / 0.09) ** 2
                row.append(((x, -(0.0012 + bow + abs(ripple) + lift), z), (u, v)))
            rows.append(row)
        sheet = _grid(kit, "wall_poster_" + name, rows, (cx, kit.WALL_Y, cz), (0, -tilt, 0))
        _solidify(sheet, 0.0004)
        kit.add(sheet, group="objects", material=kit.mat("wall_paper_" + name, "#ffffff", rough, image_path=image), smooth=60)


# ---- pennant ----------------------------------------------------------------
def build_pennant(kit):
    P = PENNANT
    w, h = P["w"], P["h"]
    place = (P["x"], kit.WALL_Y, P["z"])
    turn = (0, -P["tilt"], 0)
    felt = kit.mat("wall_pennant_felt", "#7b1628", 1.0, image_path=TEX + "pennant.png", sheen=0.4)

    def strip(name, u0, u1, cols, lift, grow=0.0):
        """Part of the triangle between u0 and u1 (0 = hoist, 1 = point), `lift` metres off the felt."""
        rows = [[], [], []]
        for i in range(cols + 1):
            u = u0 + (u1 - u0) * i / cols
            half = h / 2 * (1 - u) + grow
            # Felt is stiff but never dead flat: a slow wave, and the point stands off the wall.
            y = -(0.0026 + lift + 0.0012 * math.sin(u * 5.0 + 0.6) + 0.004 * u * u)
            for k, s in enumerate((-1, 0, 1)):
                rows[k].append((((u - 0.5) * w, y - 0.0006 * (1 - abs(s)), s * half), (max(u, 0.003), 0.5 + s * 0.5 * (1 - u))))
        return _grid(kit, name, rows, place, turn)

    body = strip("wall_pennant", 0.0, 0.992, 30, 0.0)
    _solidify(body, 0.002)
    kit.add(body, group="objects", spot="pennant", material=felt, smooth=60)
    # The sewn band is a second layer of felt folded over the hoist.
    band = strip("wall_pennant_band", -0.002, 0.045, 2, 0.0021, grow=0.0008)
    _solidify(band, 0.0012)
    kit.add(band, group="objects", spot="pennant", material=felt, smooth=60)

    # Two ties at the hoist corners, hanging away from the band.
    cream = kit.mat("wall_pennant_tie", "#ece2cd", 1.0, sheen=0.4)
    c, s = math.cos(-P["tilt"]), math.sin(-P["tilt"])
    for side, name, angle in ((1, "top", 0.42), (-1, "bottom", 0.3)):
        # Sewn in under the band's corner, lying on the wall and pointing away from the felt.
        reach = 0.042
        lx = -w / 2 + 0.006 - math.cos(angle) * (reach / 2 - 0.004)
        lz = side * (h / 2 - 0.009 + math.sin(angle) * (reach / 2 - 0.004))
        x = P["x"] + lx * c + lz * s          # turned by the pennant's tilt about Y
        z = P["z"] - lx * s + lz * c
        tie = kit.box("wall_pennant_tie_" + name, (reach, 0.0012, 0.009), (x, kit.WALL_Y - 0.0012, z), (0, -P["tilt"] + side * angle, 0))
        kit.add(tie, group="objects", spot="pennant", material=cream, bevel=0.0004)


# ---- medal ------------------------------------------------------------------
def _hex_outline(R, soften=0.09):
    """A hexagon with a point at the top and slightly rounded corners, as (x, z) points, counter-clockwise."""
    corners = [Vector((R * math.cos(math.radians(90 + 60 * i)), R * math.sin(math.radians(90 + 60 * i)))) for i in range(6)]
    pts = []
    for i, p in enumerate(corners):
        a = p + (corners[i - 1] - p) * soften
        b = p + (corners[(i + 1) % 6] - p) * soften
        for t in (0.0, 1 / 3, 2 / 3, 1.0):
            pts.append((1 - t) ** 2 * a + 2 * t * (1 - t) * p + t * t * b)
    return pts


def build_medal(kit):
    M = MEDAL
    cx, R = M["x"], M["R"]
    wall = kit.WALL_Y
    mz = M["bottom"] + R                      # the medal's centre
    silver = kit.mat("wall_medal_silver", "#8f989f", 0.3)
    face_mat = kit.mat("wall_medal_face", "#8f989f", 0.32, image_path=TEX + "medal_face.png")

    # The medal: rings of the hexagon from the back to the recessed face.
    outline = _hex_outline(R)
    rings = [(0.965, 0.0), (1.0, 0.0007), (1.0, 0.0043), (0.975, 0.005), (0.915, 0.005), (0.895, 0.0038)]
    bm = bmesh.new()
    loops = [[bm.verts.new((p.x * s, -d, p.y * s)) for p in outline] for s, d in rings]
    n = len(outline)
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    back = wall - 0.0016
    body = kit.obj_from_bmesh("wall_medal", bm, (cx, back, mz))
    _planar_uv(body, cx, mz, 2 * R)
    kit.add(body, group="objects", spot="medal", material=face_mat, smooth=25)

    # Relief standing up from the recessed face: the skyline, the name band and the bridge deck.
    floor = back - 0.0038
    def block(name, u0, u1, v0, v1, rise):
        size = ((u1 - u0) * 2 * R, rise, (v1 - v0) * 2 * R)
        at = (cx + ((u0 + u1) / 2 - 0.5) * 2 * R, floor - rise / 2 + 0.0001, mz + ((v0 + v1) / 2 - 0.5) * 2 * R)
        b = kit.box(name, size, at)
        _planar_uv(b, cx, mz, 2 * R)
        return b
    parts = [block("wall_medal_b%d" % i, u0, u1, MEDAL_BASE, MEDAL_BASE + tall, 0.0009) for i, (u0, u1, tall) in enumerate(MEDAL_BUILDINGS)]
    parts.append(block("wall_medal_band", 0.105, 0.895, MEDAL_BAND[0], MEDAL_BAND[1], 0.0007))
    parts.append(block("wall_medal_deck", 0.2, 0.8, 0.285, 0.305, 0.0006))
    relief = kit.join(parts, "wall_medal_relief")
    kit.add(relief, group="objects", spot="medal", material=face_mat)

    # A lug on the top corner and the split ring through it.
    lug_z = mz + R + 0.0022
    lug = _torus(kit, "wall_medal_lug", 0.0042, 0.0015, (cx, back - 0.0025, lug_z), seg=24, ring=8)
    kit.add(lug, group="objects", spot="medal", material=silver, smooth=60)
    ring_z = lug_z + 0.0085
    ring = _torus(kit, "wall_medal_ring", 0.0062, 0.0008, (cx, back - 0.0025, ring_z), rotation=(0, 0, math.radians(28)), seg=28, ring=6)
    kit.add(ring, group="objects", spot="medal", material=silver, smooth=60)

    # The adhesive hook: a plate on the wall, an arm and its upturned tip.
    top = M["top"]
    plastic = kit.mat("wall_medal_hook", "#f4f2ec", 0.35)
    arm_z = top - 0.024
    plate = kit.box("wall_medal_hook_plate", (0.024, 0.003, 0.036), (cx, wall - 0.0015, top - 0.018))
    kit.add(plate, group="objects", spot="medal", material=plastic, bevel=0.0012, bevel_segments=3)
    arm = kit.box("wall_medal_hook_arm", (0.007, 0.0125, 0.0045), (cx, wall - 0.003 - 0.006, arm_z))
    tip = kit.box("wall_medal_hook_tip", (0.007, 0.0032, 0.0105), (cx, wall - 0.0138, arm_z + 0.003))
    for o in (arm, tip):
        o.modifiers.new("Bevel", "BEVEL").width = 0.001
    hook = kit.join([arm, tip], "wall_medal_hook")
    kit.add(hook, group="objects", spot="medal", material=plastic, smooth=40)

    # The ribbon: one strip that rises from the ring, crosses the arm edge-on and
    # comes back down, so two layers hang flat on each other and gather at the hook.
    width = 0.056
    z_tip = ring_z + 0.001                      # the sewn point, inside the ring
    z_vee = z_tip + 0.036                       # where the point starts
    z_flat = arm_z - 0.075                      # below this the ribbon lies flat
    a_x, a_z = 0.0043, 0.0029                   # half-size of the curve over the arm
    y_arm = wall - 0.0078
    cross = 10
    total = (arm_z + a_z) - z_tip

    def row(side, z=None, theta=None):
        """One row across the ribbon. side -1 = front layer (left of the arm), +1 = back layer."""
        y_low = wall - (0.0058 if side < 0 else 0.0028)
        if theta is not None:                   # over the arm
            centre = Vector((cx + side * a_x * math.sin(theta), y_arm, arm_z + a_z * math.cos(theta)))
            normal = Vector((side * math.sin(theta), 0, math.cos(theta)))
            across = Vector((0, 1, 0))
            k, crop, zz = 0.16, 1.0, centre.z
        else:
            s = min(1.0, max(0.0, (arm_z - z) / (arm_z - z_flat)))     # 0 at the arm, 1 where it lies flat
            e = s * s * (3 - 2 * s)
            phi = e * math.pi / 2
            across = Vector((-math.sin(phi), math.cos(phi), 0))
            normal = Vector((side * math.cos(phi), side * math.sin(phi), 0))
            q = min(1.0, max(0.0, (z - z_tip) / (z_flat - z_tip)))
            drift = -side * 0.0035 * math.sin(math.pi * q) * (1 if s >= 1 else e)
            centre = Vector((cx + side * a_x * (1 - e) + drift, y_arm + (y_low - y_arm) * e, z))
            k = 0.16 + 0.84 * e
            crop = 1.0 if z >= z_vee else 0.16 + 0.84 * (z - z_tip) / (z_vee - z_tip)
            zz = z
        v = (zz - z_tip) / total
        out = []
        for i in range(cross + 1):
            t = i / cross - 0.5
            pleat = (1 - k) * 0.0018 * (0.5 + 0.5 * math.sin(t * 2 * math.pi * 3.5 + side))
            p = centre + across * (t * width * k * crop) + normal * pleat
            p.y = min(p.y, wall - 0.0012)
            out.append(((p.x, p.y, p.z), (0.5 - t * crop, v)))
        return out

    def heights():
        zs = [z_tip + (z_vee - z_tip) * i / 4 for i in range(4)]
        zs += [z_vee + (z_flat - z_vee) * i / 8 for i in range(8)]
        zs += [z_flat + (arm_z - z_flat) * i / 18 for i in range(19)]
        return zs
    rows = [row(-1, z=z) for z in heights()]
    rows += [row(-1, theta=math.pi / 2 * (1 - i / 5)) for i in range(1, 5)]
    rows += [row(1, theta=math.pi / 2 * i / 5) for i in range(0, 5)]
    rows += [row(1, z=z) for z in reversed(heights())]
    ribbon = _grid(kit, "wall_medal_ribbon", rows)
    _solidify(ribbon, 0.0004, offset=0.0)
    satin = kit.mat("wall_medal_satin", "#f5a24a", 0.42, image_path=TEX + "medal_ribbon.png", sheen=0.3)
    kit.add(ribbon, group="objects", spot="medal", material=satin, smooth=70)


# ---- frisbee ----------------------------------------------------------------
def build_frisbee(kit):
    D = DISC
    r = D["r"]
    top = 0.0345                                 # the disc's height at this size
    # Profile as (radius, height above the wall), from the centre of the top plate
    # out over the flight rings and the shoulder, down the rim and back up inside.
    profile = [(0.0, top), (0.100, top)]
    for i in range(5):                           # flight rings: low ridges on the flat
        a = 0.1035 + i * 0.0046
        profile += [(a, top), (a + 0.0007, top + 0.0006), (a + 0.0019, top + 0.0006), (a + 0.0026, top)]
    sh_r, sh_z = 0.0235, 0.0205                  # the shoulder: a quarter ellipse
    for i in range(0, 13):
        a = math.pi / 2 * i / 12
        profile.append((r - sh_r + sh_r * math.sin(a), top - sh_z + sh_z * math.cos(a)))
    profile += [(r - 0.0006, 0.006), (r - 0.0016, 0.002), (r - 0.003, 0.0004), (r - 0.0048, 0.0), (r - 0.0064, 0.0008),
                (r - 0.0072, 0.003), (r - 0.0078, 0.012)]
    in_r, in_z = 0.019, 0.0165                   # the inside of the shoulder
    for i in range(12, -1, -1):
        a = math.pi / 2 * i / 12
        profile.append((r - 0.0078 - in_r + in_r * math.sin(a), top - 0.0022 - in_z + in_z * math.cos(a)))
    profile.append((0.0, top - 0.0022))
    wall = kit.WALL_Y - 0.0004
    disc = kit.lathe("wall_frisbee", list(reversed(profile)), steps=96, location=(D["x"], wall, D["z"]), rotation=(math.pi / 2, 0, 0))
    kit.add(disc, group="objects", spot="frisbee", material=kit.mat("wall_frisbee_plastic", "#f7f5ef", 0.4), smooth=50)
    crest = kit.quad("wall_frisbee_crest", 0.16, 0.16, (D["x"], wall - top - 0.0003, D["z"]), (0, 0.06, 0))
    kit.add(crest, group="objects", spot="frisbee", material=kit.mat("wall_frisbee_crest", "#ffffff", 0.5, image_path="public/stickers/ultimate.png", alpha=True))


def build(kit):
    build_posters(kit)
    build_pennant(kit)
    build_medal(kit)
    build_frisbee(kit)
