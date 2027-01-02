"""
The coat stand in the gap right of the desk, with a red swim parka hanging
from its front peg. Decoration: it stands outside the opening view and shows in close-ups.

A swim parka is the long, hooded, fleece-lined coat swimmers wear on deck. It
hangs by its collar, so the shoulders droop, the sleeves hang at its sides and
the hood flops over the top of the stand. Unbranded: no team or maker's mark.
"""
import math

import bmesh
from mathutils import Vector

SX, SY = 1.49, 0.13      # the pole's axis
TOP = 1.0                # top of the pole
PEG_Z = 0.90             # where the upper pegs leave the pole
REACH = 0.085            # how far a peg reaches from the axis


def loft(kit, name, rings, cap0=True, cap1=True):
    """Skin a list of closed rings (each the same number of points), bottom ring first."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    if cap0:
        bm.faces.new(list(reversed(vs[0])))
    if cap1:
        bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def tube(kit, name, pts, radii, sides=10):
    """A round bar through 3D points; `radii` is one radius or one per point."""
    pts = [Vector(p) for p in pts]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(pts)
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = t.cross(Vector((0, 0, 1)))
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side.normalize()
        nrm = side.cross(t).normalized()
        rings.append([p + (side * math.cos(2 * math.pi * k / sides) + nrm * math.sin(2 * math.pi * k / sides)) * radii[i]
                      for k in range(sides)])
    return loft(kit, name, rings)


def lerp(table, z):
    """Piecewise-linear lookup in a table of (z, value...) rows sorted by falling z."""
    for (z0, *v0), (z1, *v1) in zip(table, table[1:]):
        if z0 >= z >= z1:
            t = (z0 - z) / (z0 - z1)
            return [a + (b - a) * t for a, b in zip(v0, v1)]
    return list(table[-1][1:]) if z < table[-1][0] else list(table[0][1:])


def stand(kit):
    wood = kit.mat("stand_wood", "#5a3c27", 0.5)
    floor = kit.FLOOR_Z
    base = kit.lathe("stand_base", [(0.0, 0.0), (0.165, 0.0), (0.17, 0.006), (0.168, 0.02), (0.15, 0.027),
                                    (0.05, 0.034), (0.03, 0.05), (0.0, 0.05)], steps=48, location=(SX, SY, floor))
    kit.add(base, group="furniture", material=wood, smooth=40)
    pole = kit.lathe("stand_pole", [(0.0, 0.0), (0.019, 0.0), (0.017, TOP - floor - 0.02), (0.012, TOP - floor - 0.008),
                                    (0.02, TOP - floor + 0.004), (0.024, TOP - floor + 0.022), (0.017, TOP - floor + 0.042),
                                    (0.0, TOP - floor + 0.047)], steps=24, location=(SX, SY, floor))
    kit.add(pole, group="furniture", material=wood, smooth=40)
    # Two tiers of pegs that sweep out and up, the lower tier turned between the upper ones.
    for tier, (z, turn, reach) in enumerate(((PEG_Z, 0.0, REACH), (PEG_Z - 0.2, math.pi / 4, REACH * 0.85))):
        for k in range(4):
            a = turn + k * math.pi / 2 - math.pi / 2          # the first upper peg points at the viewer
            out = Vector((math.cos(a), math.sin(a), 0))
            pts = [Vector((SX, SY, z)) + out * (reach * t) + Vector((0, 0, 0.05 * t * t)) for t in (0.0, 0.3, 0.6, 0.85, 1.0)]
            peg = tube(kit, f"stand_peg_{tier}{k}", pts, [0.011, 0.0095, 0.0085, 0.009, 0.0105], sides=10)
            kit.add(peg, group="furniture", material=wood, smooth=50)


def parka(kit):
    shell = kit.mat("parka_shell", "#b3121d", 0.55, sheen=0.3)
    fleece = kit.mat("parka_fleece", "#efe9dc", 0.95, sheen=0.5)
    dark = kit.mat("parka_zip", "#1a1a1d", 0.5)
    cuff = kit.mat("parka_cuff", "#161618", 0.9)
    parts = []

    def reg(obj, material, smooth=50):
        kit.add(obj, group="objects", material=material, smooth=smooth)
        parts.append(obj)

    cx = SX
    back = SY - 0.03                       # the coat's back hangs just in front of the pole
    # z, half-width, half-depth, fold depth: gathered at the peg, drooping shoulders, then a long straight fall
    body = [
        (0.945, 0.028, 0.022, 0.0),
        (0.925, 0.062, 0.034, 0.0),
        (0.895, 0.100, 0.046, 0.01),
        (0.860, 0.122, 0.054, 0.02),
        (0.800, 0.130, 0.058, 0.03),
        (0.550, 0.132, 0.060, 0.045),
        (0.200, 0.136, 0.063, 0.06),
        (-0.100, 0.140, 0.066, 0.075),
        (-0.125, 0.139, 0.065, 0.075),
    ]
    FOLDS, PHASE = 7, 0.6

    def surface(z, theta):
        """A point on the coat at height z; theta = -pi/2 is the front."""
        a, b, fold = lerp(body, z)
        wave = 1 + fold * math.sin(FOLDS * theta + PHASE + z * 1.3)
        cy = back - b
        return Vector((cx + a * wave * math.cos(theta), cy + b * wave * math.sin(theta), z))

    steps = 56
    heights = [0.945, 0.935, 0.925, 0.91, 0.895, 0.875, 0.86, 0.83, 0.8, 0.7, 0.55, 0.4, 0.2, 0.05, -0.1, -0.125]
    rings = [[surface(z, 2 * math.pi * i / steps) for i in range(steps)] for z in reversed(heights)]
    reg(loft(kit, "parka_body", rings), shell)

    def front_strip(name, rows, lift):
        """A ribbon lying on the coat's front: rows of (z, half-width)."""
        bm = bmesh.new()
        kit.uv_layer(bm)
        verts = []
        for z, half in rows:
            y = surface(z, -math.pi / 2).y - lift
            verts.append((bm.verts.new((cx - half, y, z)), bm.verts.new((cx + half, y, z))))
        for (a0, a1), (b0, b1) in zip(verts, verts[1:]):
            bm.faces.new([a0, a1, b1, b0])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return kit.obj_from_bmesh(name, bm)

    # the collar lies open at the top and shows the fleece lining
    reg(front_strip("parka_lining", [(0.93, 0.03), (0.915, 0.046), (0.89, 0.04), (0.85, 0.022), (0.79, 0.003)], 0.004), fleece, None)
    # zip and its storm flap down the front
    zs = [0.775, 0.7, 0.55, 0.4, 0.2, 0.05, -0.1, -0.122]
    reg(front_strip("parka_flap", [(z, 0.017) for z in zs], 0.0022), shell, None)
    reg(front_strip("parka_zip", [(z, 0.0035) for z in zs], 0.0034), dark, None)
    pull = kit.box("parka_zip_pull", (0.007, 0.004, 0.022), (cx, surface(0.77, -math.pi / 2).y - 0.006, 0.765))
    reg(pull, dark, None)

    # sleeves hang from the drooped shoulders, a little forward of the body
    for side in (-1, 1):
        path = [(0.875, 0.100, 0.034), (0.82, 0.126, 0.044), (0.70, 0.140, 0.047), (0.50, 0.146, 0.049),
                (0.32, 0.149, 0.050), (0.27, 0.149, 0.046)]
        pts, radii = [], []
        for z, off, r in path:
            pts.append((cx + side * off, back - 0.062 - 0.012 * (0.875 - z), z))
            radii.append(r)
        sleeve = tube(kit, f"parka_sleeve_{'l' if side < 0 else 'r'}", pts, radii, sides=18)
        for v in sleeve.data.vertices:            # flatten front to back, as an empty sleeve hangs
            v.co.y = pts[0][1] + (v.co.y - pts[0][1]) * 0.78
        reg(sleeve, shell)
        z0, off, _ = path[-1]
        y0 = pts[0][1] + (pts[-1][1] - pts[0][1]) * 0.78
        knit = tube(kit, f"parka_cuff_{'l' if side < 0 else 'r'}", [(cx + side * off, y0, z0 + 0.004), (cx + side * off, y0, z0 - 0.045)],
                    [0.04, 0.037], sides=18)
        for v in knit.data.vertices:
            v.co.y = y0 + (v.co.y - y0) * 0.78
        reg(knit, cuff)

    # the hood, flopped over the top of the stand behind the collar
    bm = bmesh.new()
    kit.uv_layer(bm)
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        sag = 0.82 + 0.18 * z                       # fuller at the crown than where it meets the collar
        crease = 1 + 0.035 * math.sin(5 * math.atan2(y, x) + 1.0)
        v.co = Vector((cx + x * 0.128 * sag * crease, SY - 0.005 + y * 0.062 * crease, 0.925 + z * 0.085 - 0.03 * abs(x) ** 1.5))
    reg(kit.obj_from_bmesh("parka_hood", bm), shell)
    return parts


def build(kit):
    stand(kit)
    parka(kit)
