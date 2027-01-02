"""
Greenery and small things that are only decoration.

On top of the bookshelf, left of the lane the books slide along (x < -1.29):
a leafy plant with round, heart-based leaves on thin stems; a spiky tuft of
blades standing on a stack of notebooks; a trailing pothos whose vines hang
over the shelf's front-left corner; and a candle in an amber jar.
Behind that lane at the right, a small framed print leans on the wall, and in
the back-right corner stands a second pothos in a terracotta pot: its vines
hang over the shelf's right edge into the gap between the shelf and the desk,
one of them coming to rest on the desk, and one runs forward along the edge
and spills over the front-right corner.
On the floor left of the bookshelf stands a tall snake plant in a terracotta pot.

Nothing here may stand in the books' lane: x from -1.28 to -0.49, y < 0.19.
The textures come from blender/tools/make_plants.py. Deterministic.
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector

UP = Vector((0, 0, 1))


def pot(kit, name, location, r_base, r_top, height, steps=48, material=None):
    wall = [(0.0, 0.0025), (r_base - 0.006, 0.0025), (r_base - 0.004, 0.0), (r_base - 0.0015, 0.0), (r_base, 0.002),
            (r_top, height - 0.011), (r_top + 0.0022, height - 0.0095), (r_top + 0.0026, height - 0.0015), (r_top + 0.0018, height),
            (r_top - 0.0022, height), (r_top - 0.003, height - 0.0012), (r_top - 0.0034, height - 0.016)]
    body = kit.lathe(name + "_pot", wall, steps=steps, location=location, cap=False)
    kit.add(body, material=material or kit.mat("plants_ceramic", "#f4f2ec", 0.3, coat=0.3), smooth=50)
    r = r_top - 0.0034
    soil = kit.lathe(name + "_soil", [(0.0, height - 0.0095), (r * 0.5, height - 0.0105), (r * 0.85, height - 0.012), (r, height - 0.0135)],
                     steps=steps // 2, location=location, cap=False)
    kit.add(soil, material=kit.mat("plants_soil", "#2a1f17", 0.95), smooth=60)
    return height - 0.011       # the soil's surface


def tube(bm, points, r0, r1, sides=5):
    """A thin tapering stem through `points`."""
    rings = []
    n = len(points)
    for k, p in enumerate(points):
        t = (points[min(k + 1, n - 1)] - points[max(k - 1, 0)]).normalized()
        a = t.cross(Vector((1, 0, 0)))
        if a.length < 1e-4:
            a = t.cross(Vector((0, 1, 0)))
        a.normalize()
        b = t.cross(a)
        r = r0 + (r1 - r0) * k / (n - 1)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * i / sides) + b * math.sin(2 * math.pi * i / sides)) * r) for i in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(rings[-1])


def round_leaf(bm, centre, tip, normal, radius, cup, rng, sectors=20, rings=3):
    """
    A roundish leaf with a small point at the tip and a notch at the base,
    cupped like a shallow dish and creased a little along its midrib.
    `tip` is the unit direction from base to tip, `normal` the upper face.
    Returns the point where the stem joins (just inside the notch).
    """
    side = normal.cross(tip).normalized()
    wob = [rng.uniform(-0.02, 0.02) for _ in range(sectors)]
    droop = rng.uniform(0.05, 0.3)

    def surf(rho, phi, k):
        rim = radius * (0.93 + 0.07 * math.cos(phi))
        rim *= 1 + 0.16 * math.exp(-(phi / 0.32) ** 2)                          # the point
        rim *= 1 - 0.34 * math.exp(-((math.pi - abs(phi)) / 0.34) ** 2)         # the notch
        rim *= 1 + wob[k % sectors]
        x, y = rho * rim * math.cos(phi), rho * rim * math.sin(phi)
        z = cup * radius * rho * rho - 0.10 * radius * (1 - abs(math.sin(phi))) * rho + 0.03 * radius * abs(y) / radius
        z -= droop * radius * max(0.0, x / radius) ** 2                          # the tip dips
        return centre + tip * x + side * y + normal * z

    mid = bm.verts.new(surf(0.0, 0.0, 0))
    loops = []
    for ring in range(1, rings + 1):
        rho = (ring / rings) ** 0.8
        loops.append([bm.verts.new(surf(rho, -math.pi + 2 * math.pi * k / sectors, k)) for k in range(sectors)])
    for k in range(sectors):
        j = (k + 1) % sectors
        bm.faces.new([mid, loops[0][k], loops[0][j]])
        for a, b in zip(loops, loops[1:]):
            bm.faces.new([a[k], b[k], b[j], a[j]])
    return surf(0.55, math.pi, 0)


def blade(bm, base, out, length, width, lean, bend, twist, segments=9):
    """A grass-like blade: a tapering strip folded in a shallow V, arching outward as it rises."""
    side0 = UP.cross(out).normalized()
    p = base.copy()
    prev = None
    step = length / segments
    for k in range(segments + 1):
        s = k / segments
        theta = lean + bend * s * s
        direction = out * math.sin(theta) + UP * math.cos(theta)
        back = out * math.cos(theta) - UP * math.sin(theta)       # the blade's outer face looks this way
        side = Matrix.Rotation(twist * s, 3, direction) @ side0
        w = width * (1 - s ** 1.8) * (0.55 + 0.45 * min(1.0, s * 5)) + 0.0003
        fold = back * (w * 0.32)
        row = [bm.verts.new(p - side * w + fold), bm.verts.new(p), bm.verts.new(p + side * w + fold)]
        if prev:
            for i in range(2):
                bm.faces.new([prev[i], prev[i + 1], row[i + 1], row[i]])
        prev = row
        p = p + direction * step


def finish(kit, bm, name, location, material, thickness):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = kit.obj_from_bmesh(name, bm, location)
    if thickness:
        mod = obj.modifiers.new("Solidify", "SOLIDIFY")
        mod.thickness = thickness
        mod.offset = 0.0
    kit.add(obj, material=material, smooth=70)
    return obj


# ---- where things stand (x, y) -------------------------------------------------
LEAFY = (-1.43, 0.13)          # shelf top
NOTEBOOKS = (-1.655, 0.207)    # shelf top, against the wall; the spiky plant stands on them
SPIKY = (-1.635, 0.212)
POTHOS = (-1.718, 0.028)       # shelf top, front-left corner
CANDLE = (-1.585, 0.022)       # shelf top, at the front
PRINT_X = -0.62                # shelf top, leaning on the wall behind the books' lane
POTHOS_R = (-0.481, 0.243)     # shelf top, back-right corner, behind the books' lane
SNAKE = (-2.05, 0.05)          # on the floor, left of the bookshelf


def place(objs, m):
    """Move objects built in their own frame into the room."""
    for o in objs:
        o.data.transform(m @ o.matrix_basis)
        o.matrix_basis = Matrix.Identity(4)
        o.data.update()


def spline(ctrl, n):
    """n + 1 points along a smooth curve through the control points (Catmull-Rom)."""
    pts = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    spans = len(ctrl) - 1
    out = []
    for k in range(n + 1):
        t = k / n * spans
        i = min(int(t), spans - 1)
        u = t - i
        p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
        out.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    return out


def heart_rows(base, direction, normal, length, width, curl, fold):
    """
    The outline of a pothos leaf: heart-shaped, folded a little along its
    midrib, its tip curling down. `direction` runs from the stalk to the tip,
    `normal` is the upper face. Returns rows of three points (edge, midrib,
    edge) from the stalk to the tip.
    """
    side = normal.cross(direction).normalized()
    normal = direction.cross(side).normalized()
    profile = [(0.0, 0.34), (0.10, 0.82), (0.24, 1.0), (0.42, 0.93), (0.60, 0.72), (0.77, 0.45), (0.90, 0.2), (1.0, 0.02)]
    rows = []
    for s, k in profile:
        w = width / 2 * k
        mid = base + direction * (length * s) - normal * (curl * length * s * s)
        # the two lobes sweep back past the stalk
        back = direction * (-0.13 * length * max(0.0, 1 - s / 0.24))
        lift = normal * (fold * w)
        rows.append((mid - side * w + lift + back, mid, mid + side * w + lift + back))
    return rows


def heart_leaf(bm, rows):
    """A pothos leaf from the rows `heart_rows` gives."""
    prev = None
    for points in rows:
        row = [bm.verts.new(p) for p in points]
        if prev:
            for i in range(2):
                bm.faces.new([prev[i], prev[i + 1], row[i + 1], row[i]])
        prev = row


def sword(bm, uv, base, out, face, length, width, lean, curve, twist, phase):
    """
    A snake-plant leaf: a stiff, upright sword, widest below the middle and
    ending in a point, channelled near its foot and twisting as it rises.
    `out` is the way it leans, `face` the way its inner face looks at the foot.
    """
    table = [(0.0, 0.46), (0.12, 0.72), (0.3, 0.95), (0.45, 1.0), (0.65, 0.9), (0.8, 0.68), (0.9, 0.42), (0.96, 0.2), (1.0, 0.03)]
    stations = 12
    prev = None
    for k in range(stations + 1):
        s = 1 - (1 - k / stations) ** 1.25            # closer together toward the tip
        for (s0, w0), (s1, w1) in zip(table, table[1:]):
            if s <= s1:
                w = w0 + (w1 - w0) * (s - s0) / (s1 - s0)
                break
        w *= width / 2 * (1 + 0.035 * math.sin(s * 19 + phase))
        f = Matrix.Rotation(twist * s, 3, "Z") @ face
        side = UP.cross(f).normalized()
        mid = base + UP * (length * s) + out * (length * (lean * s + curve * s * s))
        cup = 0.42 * (1 - s) ** 2 + 0.10
        row = []
        for u in (-1.0, -0.5, 0.0, 0.5, 1.0):
            v = bm.verts.new(mid + side * (u * w) + f * (cup * w * u * u))
            row.append((v, ((u + 1) / 2, s * length / 0.70)))
        if prev:
            for i in range(4):
                face_ = bm.faces.new([prev[i][0], prev[i + 1][0], row[i + 1][0], row[i][0]])
                for loop, (_, t) in zip(face_.loops, (prev[i], prev[i + 1], row[i + 1], row[i])):
                    loop[uv].uv = t
        prev = row


def build(kit):
    top = kit.SHELF["top"]
    leafy(kit, top)
    spiky(kit, notebooks(kit, top))
    pothos(kit, top)
    pothos_right(kit, top)
    candle(kit, top)
    framed_print(kit, top)
    snake_plant(kit)


def leafy(kit, top):
    """The leafy one, in a white pot."""
    green_a = kit.mat("plants_green_a", "#356f36", 0.42)
    green_b = kit.mat("plants_green_b", "#5b9a44", 0.42)
    stem_mat = kit.mat("plants_stem", "#7a9a52", 0.55)

    rng = random.Random(2030)
    loc = (LEAFY[0], LEAFY[1], top)
    soil_z = pot(kit, "plants_leafy", loc, 0.034, 0.045, 0.082)
    stems, leaves_a, leaves_b = bmesh.new(), bmesh.new(), bmesh.new()
    count = 30
    for i in range(count):
        tier = i / (count - 1)                       # 0 = low outer leaves, 1 = the young ones at the top
        az = i * 2.39996 + rng.uniform(-0.25, 0.25)  # golden angle, so leaves do not stack
        out = Vector((math.cos(az), math.sin(az), 0))
        reach = 0.082 - 0.062 * tier + rng.uniform(-0.008, 0.008)
        rise = 0.022 + 0.104 * tier ** 0.8 + rng.uniform(-0.006, 0.008)
        radius = (0.027 - 0.011 * tier) * rng.uniform(0.85, 1.12)
        # The leaf faces up and outward; low leaves tip further over the pot's edge.
        pitch = math.radians(58 - 38 * tier + rng.uniform(-10, 10))
        tip = (out * math.cos(pitch * 0.55) - UP * math.sin(pitch * 0.55)).normalized()
        side = UP.cross(out)
        normal = Matrix.Rotation(rng.uniform(-0.3, 0.3), 3, tip) @ tip.cross(side).normalized()
        if normal.z < 0:
            normal = -normal
        centre = Vector((0, 0, soil_z)) + out * reach + UP * rise
        target = leaves_b if (tier > 0.62 or rng.random() < 0.15) else leaves_a
        join = round_leaf(target, centre, tip, normal, radius, rng.uniform(0.10, 0.24), rng)
        # Stem: up out of the soil, then arching over to the leaf.
        p0 = Vector((0, 0, soil_z - 0.002)) + out * rng.uniform(0.002, 0.013)
        p1 = p0 + UP * (rise * rng.uniform(0.75, 1.0) + 0.012) + out * reach * 0.25
        pts = [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + join * t * t for t in (k / 8 for k in range(9))]
        tube(stems, pts, 0.0013, 0.0008)
    finish(kit, stems, "plants_leafy_stems", loc, stem_mat, 0)
    finish(kit, leaves_a, "plants_leafy_leaves_a", loc, green_a, 0.0006)
    finish(kit, leaves_b, "plants_leafy_leaves_b", loc, green_b, 0.0006)


def spiky(kit, spiky_z):
    """The tuft of blades; it stands on the notebooks."""
    rng = random.Random(110)
    loc = (SPIKY[0], SPIKY[1], spiky_z)
    soil_z = pot(kit, "plants_spiky", loc, 0.028, 0.036, 0.066)
    blades_a, blades_b = bmesh.new(), bmesh.new()
    count = 54
    for i in range(count):
        ring = (i / (count - 1)) ** 0.7              # 0 = centre (tall, upright), 1 = outer (short, splayed)
        az = i * 2.39996 + rng.uniform(-0.2, 0.2)
        out = Vector((math.cos(az), math.sin(az), 0))
        base = Vector((0, 0, soil_z - 0.003)) + out * (0.003 + 0.017 * ring)
        length = (0.118 - 0.052 * ring) * rng.uniform(0.86, 1.08)
        lean = math.radians(3 + 24 * ring + rng.uniform(-3, 5))
        bend = math.radians(6 + 40 * ring + rng.uniform(-6, 12))
        width = rng.uniform(0.0034, 0.0050)
        blade(blades_b if rng.random() < 0.35 else blades_a, base, out, length, width, lean, bend, rng.uniform(-0.5, 0.5))
    finish(kit, blades_a, "plants_spiky_blades_a", loc, kit.mat("plants_green_c", "#3d7a3c", 0.5), 0.0005)
    finish(kit, blades_b, "plants_spiky_blades_b", loc, kit.mat("plants_green_d", "#63a04a", 0.5), 0.0005)


def notebooks(kit, top):
    """Three notebooks lying in a loose stack, fore-edges to the viewer. Returns the height of the stack's top."""
    paper = kit.mat("plants_notebook_paper", "#efe9da", 0.85)
    band = kit.mat("plants_notebook_band", "#101011", 0.6)
    # length (along X), width, thickness, cover colour, turned by (radians), offset (x, y), elastic band
    stack = [
        (0.210, 0.148, 0.015, "#18181a", 0.000, (0.000, 0.000), True),
        (0.205, 0.144, 0.012, "#b98a5a", -0.050, (0.004, -0.003), False),
        (0.190, 0.134, 0.013, "#7a2f2a", 0.035, (-0.006, 0.002), False),
    ]
    board = 0.0016
    z = top
    for i, (length, width, thick, colour, turn, (ox, oy), elastic) in enumerate(stack):
        name = f"plants_notebook_{i}"
        cover = kit.mat(f"plants_notebook_cover_{i}", colour, 0.55, sheen=0.1)
        parts = [
            kit.box(name + "_back", (length, width, board), (0, 0, board / 2)),
            kit.box(name + "_front", (length, width, board), (0, 0, thick - board / 2)),
            kit.box(name + "_spine", (length, board, thick - 2 * board), (0, width / 2 - board / 2, thick / 2)),
        ]
        for p in parts:
            kit.add(p, material=cover, bevel=0.0006, bevel_segments=1)
        pages = kit.box(name + "_pages", (length - 0.005, width - 0.004, thick - 2 * board), (0, -0.0008, thick / 2))
        kit.add(pages, material=paper)
        parts.append(pages)
        if elastic:
            # the elastic wraps the fore-edge and the top; it must not dip below the shelf the notebook lies on
            strap = kit.box(name + "_elastic", (0.007, width + 0.0012, thick + 0.0004), (length / 2 - 0.022, 0, thick / 2 + 0.0004))
            kit.add(strap, material=band)
            parts.append(strap)
        place(parts, Matrix.Translation((NOTEBOOKS[0] + ox, NOTEBOOKS[1] + oy, z)) @ Matrix.Rotation(turn, 4, "Z"))
        z += thick + 0.0002
    return z


def pothos(kit, top):
    """A trailing pothos in a blue-grey glazed pot; its vines hang over the shelf's front-left corner."""
    rng = random.Random(41)
    loc = Vector((POTHOS[0], POTHOS[1], top))
    soil_z = pot(kit, "plants_pothos", tuple(loc), 0.037, 0.048, 0.086, steps=40,
                 material=kit.mat("plants_pot_glaze", "#566c7c", 0.32, coat=0.3))
    # the vines: control points relative to the pot, the way the hanging part's leaves face, and the leaves' scale
    front = Vector((0.0, -1.0, 0.25)).normalized()
    corner = Vector((-0.6, -0.75, 0.2)).normalized()
    trails = [
        ([(-0.005, -0.010, soil_z), (-0.020, -0.030, soil_z + 0.030), (-0.040, -0.055, 0.074), (-0.058, -0.074, 0.018),
          (-0.066, -0.084, -0.050), (-0.069, -0.083, -0.130), (-0.066, -0.082, -0.215)], front, 1.0),
        ([(-0.010, 0.000, soil_z), (-0.035, -0.010, soil_z + 0.032), (-0.065, -0.032, 0.070), (-0.090, -0.054, 0.014),
          (-0.098, -0.068, -0.060), (-0.100, -0.074, -0.170), (-0.098, -0.077, -0.290), (-0.101, -0.075, -0.370)], corner, 1.0),
        ([(0.005, -0.012, soil_z), (0.000, -0.035, soil_z + 0.030), (-0.008, -0.060, 0.070), (-0.015, -0.078, 0.012),
          (-0.018, -0.083, -0.055)], front, 1.0),
        # this one lies on the shelf, in the gap between the candle and the notebooks; its leaves are
        # young and small, so that they fit the gap
        ([(0.010, 0.005, soil_z), (0.030, 0.018, soil_z + 0.030), (0.055, 0.034, 0.070), (0.078, 0.050, 0.014),
          (0.112, 0.062, 0.006), (0.160, 0.066, 0.006), (0.200, 0.058, 0.006)], UP, 0.66),
    ]
    trailing(kit, "plants_pothos", loc, soil_z, rng, trails)


def pothos_right(kit, top):
    """
    A second pothos, in a straight terracotta pot on a saucer in the shelf's
    back-right corner. Its vines hang over the shelf's right edge into the gap
    between the shelf and the desk; the tail of one rests on the desk's left
    edge. Another runs forward along the shelf's right edge and spills over
    the front-right corner.
    """
    S, D = kit.SHELF, kit.DESK
    rng = random.Random(2031)
    loc = Vector((POTHOS_R[0], POTHOS_R[1], top))
    clay = kit.mat("plants_terracotta", "#b5623c", 0.85)
    lift = 0.0045
    saucer = kit.lathe("plants_pothos_r_saucer", [(0.0, 0.0), (0.040, 0.0), (0.0445, 0.0035), (0.0465, 0.0085), (0.0462, 0.0095),
                                                 (0.0450, 0.0095), (0.0432, lift), (0.0, lift)], steps=28, location=tuple(loc), cap=False)
    kit.add(saucer, material=clay, smooth=50)
    soil_z = lift + pot(kit, "plants_pothos_r", (loc.x, loc.y, top + lift), 0.0385, 0.042, 0.076, steps=32, material=clay)

    def clear(p):
        """May a leaf reach this point (room coordinates)? Keeps the plant out of the furniture, the wall and its neighbours."""
        m = 0.0015
        x, y, z = p
        if y > kit.WALL_Y - 0.003:
            return False
        if x < S["x1"] + m and y > S["y0"] - m and z < top + m:            # the shelf, and whatever stands in it
            return False
        if x > D["x0"] - m and y > D["y0"] - m and z < D["top"] + m:       # the desk
            return False
        if z > top and x < -0.492 and y < 0.192:                           # the lane the books slide along
            return False
        if z > top and x < PRINT_X + 0.086 and y > 0.235:                  # the framed print
            return False
        if x > -0.41 and z > 0.37:                                         # the pennant on the wall
            return False
        return x < -0.31                                                   # the view of the desk

    def rel(*points):
        return [(x - loc.x, y - loc.y, z - top) for x, y, z in points]

    rim = top + soil_z                       # the soil, in room coordinates
    gap = Vector((0.3, -1.0, 0.2)).normalized()
    front = Vector((0.15, -1.0, 0.25)).normalized()
    desk = D["top"] - top
    trails = [
        # over the right edge beside the pot and straight down the gap, past the desk top
        (rel((-0.474, 0.238, rim), (-0.456, 0.232, rim + 0.029), (-0.436, 0.226, rim + 0.017), (-0.421, 0.220, 0.370),
             (-0.416, 0.214, 0.280), (-0.413, 0.208, 0.170), (-0.410, 0.203, 0.070), (-0.407, 0.200, -0.010),
             (-0.405, 0.198, -0.095)), gap, 0.95, dict(step=0.02)),
        # down the gap by the wall; its tail has been laid on the desk's left edge
        (rel((-0.476, 0.250, rim), (-0.462, 0.262, rim + 0.029), (-0.443, 0.272, rim + 0.017), (-0.424, 0.277, 0.372),
             (-0.417, 0.277, 0.290), (-0.411, 0.273, 0.190), (-0.403, 0.267, 0.095), (-0.391, 0.259, 0.032),
             (-0.373, 0.251, 0.0075), (-0.352, 0.244, 0.0042), (-0.333, 0.241, 0.004), (-0.321, 0.244, 0.004)),
         gap, 0.9, dict(step=0.02, land=desk)),
        # forward along the shelf's right edge, over the front-right corner and down past the desk top
        (rel((-0.478, 0.232, rim), (-0.472, 0.214, rim + 0.029), (-0.466, 0.195, rim + 0.016), (-0.460, 0.178, 0.346),
             (-0.457, 0.150, 0.3332), (-0.460, 0.100, 0.333), (-0.454, 0.040, 0.333), (-0.449, -0.008, 0.3332),
             (-0.441, -0.036, 0.3365), (-0.431, -0.050, 0.332), (-0.424, -0.057, 0.308), (-0.420, -0.061, 0.240),
             (-0.417, -0.063, 0.150), (-0.414, -0.065, 0.050), (-0.412, -0.063, -0.050), (-0.414, -0.064, -0.140),
             (-0.411, -0.062, -0.215)), front, 0.9, dict(step=0.02, spacing=(0.031, 0.043))),
        # a short young one over the right edge, halfway along
        (rel((-0.474, 0.236, rim), (-0.460, 0.216, rim + 0.029), (-0.446, 0.200, rim + 0.017), (-0.436, 0.180, 0.348),
             (-0.430, 0.155, 0.3355), (-0.420, 0.130, 0.320), (-0.414, 0.118, 0.260), (-0.410, 0.112, 0.180),
             (-0.408, 0.108, 0.110)), gap, 0.72, dict(step=0.02)),
    ]
    trailing(kit, "plants_pothos_r", loc, soil_z, rng, trails, mound=14, clear=clear)


def trailing(kit, name, loc, soil_z, rng, trails, mound=13, clear=None):
    """
    The pothos itself: a mound of leaves over the pot and vines that trail from it.

    loc      the pot's place on the shelf top; everything else is relative to it
    soil_z   the soil's height above `loc`
    trails   one tuple per vine: control points, the way the hanging part's
             leaves face, the leaves' scale and, optionally, a dict of
               step     length of the vine's segments (0.014)
               spacing  range of the distance between leaves ((0.027, 0.037))
               land     height of a surface the vine's tail lies on, where its leaves face up again
    clear    a test of a point in room coordinates. A leaf that would reach a
             point failing it is turned to the vine's other side, then hung
             more steeply, then made smaller, and left out if nothing fits.
             A leaf of the mound is stood up over the pot or turned to
             another side instead. Without it every leaf is kept as first drawn.
    """
    soil = Vector((0, 0, soil_z))
    vines, leaves_a, leaves_b = bmesh.new(), bmesh.new(), bmesh.new()

    def leaf(base, direction, normal, size):
        target = leaves_b if rng.random() < 0.3 else leaves_a
        rows = heart_rows(base, direction.normalized(), normal.normalized(), 0.066 * size, 0.047 * size * rng.uniform(0.9, 1.08),
                          rng.uniform(0.08, 0.28), rng.uniform(0.10, 0.26))
        if clear and not all(clear(loc + p) for row in rows for p in row):
            return False
        heart_leaf(target, rows)
        return True

    # a mound of leaves over the pot, each on its own short stalk
    for i in range(mound):
        for attempt in range(16 if clear else 1):
            az = i * 2.39996 + rng.uniform(-0.3, 0.3) + (attempt // 2) * 0.7
            out = Vector((math.cos(az), math.sin(az), 0))
            reach = rng.uniform(0.018, 0.048)
            rise = rng.uniform(0.022, 0.060) - reach * 0.35
            pitch = math.radians(rng.uniform(5, 42))
            if attempt % 2:                  # no room to lie outward: a young leaf, standing up over the pot
                reach, pitch = reach * 0.5, -pitch - 0.3
            base = soil + out * reach + UP * rise
            direction = out * math.cos(pitch) - UP * math.sin(pitch)
            normal = Matrix.Rotation(rng.uniform(-0.35, 0.35), 3, direction) @ (UP * math.cos(pitch) + out * math.sin(pitch))
            if not leaf(base, direction, normal, rng.uniform(0.78, 1.0)):
                continue
            p0 = soil + out * rng.uniform(0.0, 0.01) - UP * 0.002
            p1 = p0 + UP * (rise + 0.012) + out * reach * 0.3
            tube(vines, [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + base * t * t for t in (k / 5 for k in range(6))], 0.0014, 0.001, sides=4)
            break

    # a leaf as first drawn, then the ways to make one fit: (side, sideways spread, extra droop, size)
    ways = [(1, 0.8, 0.0, 1.0)]
    if clear:
        ways = [(side, spread, droop, k) for k in (1.0, 0.74, 0.55) for spread, droop in ((0.8, 0.0), (0.4, 0.45)) for side in (1, -1)]
    for trail in trails:
        ctrl, facing, scale = trail[:3]
        more = trail[3] if len(trail) > 3 else {}
        ctrl = [Vector(p) for p in ctrl]
        length = sum((b - a).length for a, b in zip(ctrl, ctrl[1:]))
        pts = spline(ctrl, max(10, int(length / more.get("step", 0.014))))
        tube(vines, pts, 0.0019, 0.0011, sides=5)
        lo, hi = more.get("spacing", (0.027, 0.037))
        run, next_leaf, sign = 0.0, 0.055, 1
        for k in range(1, len(pts)):
            run += (pts[k] - pts[k - 1]).length
            if run < next_leaf:
                continue
            next_leaf = run + rng.uniform(lo, hi)
            sign = -sign
            p = pts[k]
            tangent = (pts[min(k + 1, len(pts) - 1)] - pts[k - 1]).normalized()
            hang = max(0.0, min(1.0, (0.02 - p.z) / 0.04))              # 0 on the shelf, 1 once over the edge
            if "land" in more:
                hang *= max(0.0, min(1.0, (p.z - more["land"] - 0.012) / 0.03))
            face = (UP * (1 - hang) + facing * hang).normalized()
            across = tangent.cross(face).normalized()
            for side, spread, droop, shrink in ways:
                turn = sign * side
                direction = tangent * 0.45 + across * (turn * spread) + face * 0.12 - UP * ((0.35 + droop) * hang)
                direction.normalize()
                normal = Matrix.Rotation(rng.uniform(-0.4, 0.4), 3, direction) @ (face - direction * face.dot(direction))
                size = scale * (1.0 - 0.38 * run / length) * rng.uniform(0.88, 1.06) * shrink
                if leaf(p + across * (turn * 0.004) + face * 0.004, direction, normal, size):
                    sign = turn
                    break
    finish(kit, vines, name + "_vines", tuple(loc), kit.mat("plants_pothos_vine", "#6f8f45", 0.55), 0)
    finish(kit, leaves_a, name + "_leaves_a", tuple(loc), kit.mat("plants_pothos_green", "#3f7f35", 0.38), 0.0006)
    finish(kit, leaves_b, name + "_leaves_b", tuple(loc), kit.mat("plants_pothos_lime", "#86b14b", 0.38), 0.0006)


def candle(kit, top):
    """A candle in an amber glass jar with a paper label. The glass is painted: a glossy brown."""
    r, h = 0.037, 0.086
    loc = (CANDLE[0], CANDLE[1], top)
    wall = [(0.0, 0.0015), (r - 0.007, 0.0015), (r - 0.005, 0.0), (r - 0.002, 0.0), (r, 0.0022),
            (r, h - 0.004), (r - 0.0006, h - 0.0012), (r - 0.0018, h), (r - 0.003, h - 0.0008), (r - 0.0034, h - 0.022)]
    jar = kit.lathe("plants_candle_jar", wall, steps=40, location=loc, cap=False)
    kit.add(jar, material=kit.mat("plants_candle_glass", "#6a3812", 0.12, coat=0.6), smooth=50)
    wax = kit.lathe("plants_candle_wax", [(0.0, h - 0.0235), (r * 0.5, h - 0.0238), (r - 0.0045, h - 0.0232), (r - 0.0034, h - 0.0215)],
                    steps=24, location=loc, cap=False)
    kit.add(wax, material=kit.mat("plants_candle_wax", "#efe6d2", 0.45), smooth=60)
    wick = kit.box("plants_candle_wick", (0.0013, 0.0013, 0.009), (loc[0], loc[1], top + h - 0.0235 + 0.0042), (0.12, 0.08, 0))
    kit.add(wick, material=kit.mat("plants_candle_wick", "#1c1815", 0.9))
    label = kit.wrap_patch("plants_candle_label", r + 0.0003, 0.058, 0.040, location=(loc[0], loc[1], top + 0.041), facing=0.2, steps=14)
    kit.add(label, material=kit.mat("plants_candle_label", "#efe8d8", 0.7, image_path="blender/textures/plants_candle_label.png"), smooth=60)


def framed_print(kit, top):
    """A small print in a thin black frame, leaning on the wall behind the lane the books slide along."""
    width, height, bar, depth = 0.160, 0.210, 0.011, 0.016
    lean = math.radians(9)
    wood = kit.mat("plants_frame", "#1b1a18", 0.5)
    parts = []
    for name, size, at in (("top", (width, depth, bar), (0, 0, height - bar / 2)), ("bottom", (width, depth, bar), (0, 0, bar / 2)),
                           ("left", (bar, depth, height - 2 * bar), (-width / 2 + bar / 2, 0, height / 2)),
                           ("right", (bar, depth, height - 2 * bar), (width / 2 - bar / 2, 0, height / 2))):
        b = kit.box("plants_frame_" + name, size, at)
        kit.add(b, material=wood, bevel=0.001)
        parts.append(b)
    back = kit.box("plants_frame_back", (width - 0.004, 0.003, height - 0.004), (0, depth / 2 - 0.0025, height / 2))
    kit.add(back, material=kit.mat("plants_frame_board", "#6d5a46", 0.8))
    sheet = kit.quad("plants_frame_print", width - 2 * bar + 0.002, height - 2 * bar + 0.002, location=(0, -depth / 2 + 0.005, height / 2))
    kit.add(sheet, material=kit.mat("plants_print", "#f4f1ea", 0.55, image_path="blender/textures/plants_print.png"))
    parts += [back, sheet]
    # Its head rests on the wall and its foot stands on the shelf.
    reach = (depth / 2) * math.cos(lean) + height * math.sin(lean)
    place(parts, Matrix.Translation((PRINT_X, kit.WALL_Y - 0.001 - reach, top + (depth / 2) * math.sin(lean)))
          @ Matrix.Rotation(-lean, 4, "X"))


def snake_plant(kit):
    """A tall snake plant in a terracotta pot and saucer, on the floor left of the bookshelf. About 0.9 m tall."""
    rng = random.Random(9)
    loc = (SNAKE[0], SNAKE[1], kit.FLOOR_Z)
    clay = kit.mat("plants_terracotta", "#b5623c", 0.85)
    saucer = kit.lathe("plants_snake_saucer", [(0.0, 0.0), (0.118, 0.0), (0.135, 0.017), (0.135, 0.021), (0.131, 0.021), (0.117, 0.007), (0.0, 0.007)],
                       steps=40, location=loc, cap=False)
    kit.add(saucer, material=clay, smooth=50)
    z0 = 0.007
    wall = [(0.0, z0), (0.098, z0), (0.101, z0 + 0.003), (0.118, z0 + 0.196), (0.128, z0 + 0.198), (0.1295, z0 + 0.201),
            (0.1315, z0 + 0.236), (0.130, z0 + 0.240), (0.122, z0 + 0.240), (0.1205, z0 + 0.236), (0.1185, z0 + 0.212)]
    body = kit.lathe("plants_snake_pot", wall, steps=40, location=loc, cap=False)
    kit.add(body, material=clay, smooth=50)
    soil_z = z0 + 0.217
    soil = kit.lathe("plants_snake_soil", [(0.0, soil_z + 0.003), (0.07, soil_z + 0.002), (0.119, soil_z - 0.003)], steps=24, location=loc, cap=False)
    kit.add(soil, material=kit.mat("plants_soil", "#2a1f17", 0.95), smooth=60)

    leaves = bmesh.new()
    uv = kit.uv_layer(leaves)
    count = 16
    for i in range(count):
        ring = (i / (count - 1)) ** 0.75              # 0 = the tall middle leaves, 1 = the shorter outer ones
        az = i * 2.39996 + rng.uniform(-0.3, 0.3)
        out = Vector((math.cos(az), math.sin(az), 0))
        base = Vector((0, 0, soil_z - 0.004)) + out * (0.008 + 0.062 * ring)
        length = (0.69 - 0.28 * ring) * rng.uniform(0.88, 1.0) if i else 0.69
        if i % 5 == 3:
            length *= 0.62                            # a young leaf
        width = rng.uniform(0.050, 0.066) * (0.8 + 0.2 * length / 0.66)
        face = Matrix.Rotation(rng.uniform(-0.9, 0.9), 3, "Z") @ (-out)
        sword(leaves, uv, base, out, face, length, width, lean=0.03 + 0.20 * ring + rng.uniform(-0.03, 0.04),
              curve=rng.uniform(-0.04, 0.07), twist=rng.uniform(-0.8, 0.8), phase=rng.uniform(0, 6.28))
    finish(kit, leaves, "plants_snake_leaves", loc,
           kit.mat("plants_snake_leaf", "#2f5a36", 0.4, image_path="blender/textures/plants_snake_leaf.png"), 0.0018)
