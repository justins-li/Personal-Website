"""
The CREL working-paper draft on the desk, right of the mouse: a fanned stack of
US-letter sheets held by a black binder clip at the top-left, with a pen lying
across it.

Modelled in the page's frame (x across the page, y up the page toward its top,
z up from the desk) and then turned and moved into the room. The page textures
come from blender/tools/make_paper.py.
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector

PW, PH = 0.2159, 0.2794      # US letter
SHEETS = 8
GAP = 0.00014                # between sheets
TOP = 0.0002 + (SHEETS - 1) * GAP     # height of the top sheet's face (desk_more.py lays a highlighter on it)
CENTRE = (0.917, -0.150)     # right of the mouse, in front of the monitor's right half
TURN = 0.0                   # squared to the desk's front edge; the sheets under the first still fan a little


def sheet(kit, name, z, segments=(1, 1), curl=None):
    """A flat sheet in the x-y plane, UVs 0..1 with the page's top at +y. `curl(x, y)` adds height."""
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    sx, sy = segments
    grid = []
    for j in range(sy + 1):
        row = []
        for i in range(sx + 1):
            x, y = (i / sx - 0.5) * PW, (j / sy - 0.5) * PH
            row.append(bm.verts.new((x, y, z + (curl(x, y) if curl else 0.0))))
        grid.append(row)
    for j in range(sy):
        for i in range(sx):
            f = bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
            for loop, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[uv].uv = (a / sx, b / sy)
    return kit.obj_from_bmesh(name, bm)


def tube(kit, name, pts, radius, sides=6):
    """A round wire through 3D points (open), with a steady cross-section."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    pts = [Vector(p) for p in pts]
    rings = []
    up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = t.cross(up)
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side.normalize()
        nrm = side.cross(t).normalized()
        rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * k / sides) + nrm * math.sin(2 * math.pi * k / sides)) * radius) for k in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            l = (k + 1) % sides
            bm.faces.new([a[k], a[l], b[l], b[k]])
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def strip(kit, name, profile, thick, width):
    """Sheet metal: a (y, z) polyline given thickness `thick` and extruded `width` along x, centred."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    pts = [Vector(p) for p in profile]
    a_side, b_side = [], []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = Vector((-t.y, t.x))
        a_side.append(p + nrm * thick / 2)
        b_side.append(p - nrm * thick / 2)
    ring = a_side + list(reversed(b_side))
    left = [bm.verts.new((-width / 2, q.x, q.y)) for q in ring]
    right = [bm.verts.new((width / 2, q.x, q.y)) for q in ring]
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([left[i], left[j], right[j], right[i]])
    bm.faces.new(left)
    bm.faces.new(list(reversed(right)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def build(kit):
    rng = random.Random(11)
    paper = kit.mat("papers_paper", "#f4f2ea", 0.9)
    page1 = kit.mat("papers_page1", "#f4f2ea", 0.88, image_path="blender/textures/papers_page1.png")
    page2 = kit.mat("papers_page2", "#f4f2ea", 0.88, image_path="blender/textures/papers_page2.png")
    black = kit.mat("papers_clip_black", "#111113", 0.38)
    wire = kit.mat("papers_clip_wire", "#c3c6cb", 0.22)
    parts = []

    def reg(obj, material, smooth=None, bevel=None):
        kit.add(obj, group="objects", material=material, smooth=smooth, bevel=bevel)
        parts.append(obj)
        return obj

    # the clip grips the top edge near the left corner; the sheets fan about it
    clip_x = -PW / 2 + 0.03
    pivot = Vector((clip_x, PH / 2 - 0.006, 0))

    def fan(obj, angle, slip=(0.0, 0.0)):
        m = (Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-pivot)
             @ Matrix.Translation((slip[0], slip[1], 0)))
        obj.data.transform(m)

    # ---- the sheets, bottom to top ---------------------------------------------
    angles = [math.radians(a) for a in (-1.1, 2.1, -0.5, 1.3, 0.4, -1.7)]
    for i in range(SHEETS - 2):
        s = sheet(kit, f"papers_sheet_{i}", 0.0002 + i * GAP)
        fan(s, angles[i], (rng.uniform(-0.0012, 0.0012), rng.uniform(-0.0008, 0.0008)))
        reg(s, paper)
    # page 2 shows along the right and bottom edges
    z2 = 0.0002 + (SHEETS - 2) * GAP
    s2 = sheet(kit, "papers_page2", z2, segments=(4, 4))
    fan(s2, math.radians(3.1))
    reg(s2, page2)

    # the top sheet: its lower-right corner has curled up from being thumbed
    z1 = z2 + GAP
    corner = Vector((PW / 2, -PH / 2))

    def curl(x, y):
        # distance past a diagonal line 7.5 cm in from the corner
        d = (Vector((x, y)) - corner).dot(Vector((1, -1)).normalized()) + 0.075
        lift = 0.0 if d <= 0 else 1.9 * d * d
        # the sheet also bows very slightly off the stack toward its free (bottom) edge
        return lift + 0.0009 * max(0.0, (PH / 2 - 0.02 - y) / PH) ** 2

    s1 = sheet(kit, "papers_page1", z1, segments=(14, 18), curl=curl)
    reg(s1, page1, smooth=60)
    top_z = z1

    # ---- binder clip --------------------------------------------------------------
    edge = PH / 2                      # the paper's top edge
    back = edge + 0.0022               # the clip's spine, just past the edge
    jaw = 0.0135                       # how far the jaws reach onto the page
    hgt = 0.0082                       # spine height
    lip = back - jaw
    profile = [
        (lip - 0.0012, top_z + 0.0016),        # rolled lip, turned up
        (lip, top_z + 0.0007),
        (lip + 0.0015, top_z + 0.0009),
        (back - 0.0012, hgt - 0.0002),
        (back - 0.0002, hgt - 0.0008),
        (back, hgt - 0.0022),
        (back, 0.0004),
    ]
    body = strip(kit, "papers_clip", profile, 0.0005, 0.019)
    body.data.transform(Matrix.Translation((clip_x, 0, 0)))
    reg(body, black, smooth=50)
    # wire handle folded flat onto the page
    hz = top_z + 0.0013
    hw, hl = 0.0072, 0.021
    loop = [(-hw, lip - 0.0008, top_z + 0.0022), (-hw, lip - 0.003, hz)]
    for k in range(9):
        a = math.pi * k / 8
        loop.append((-0.0052 * math.cos(a), lip - hl + 0.005 - 0.005 * math.sin(a), hz))
    loop += [(hw, lip - 0.003, hz), (hw, lip - 0.0008, top_z + 0.0022)]
    handle = tube(kit, "papers_clip_handle", loop, 0.00055, sides=6)
    handle.data.transform(Matrix.Translation((clip_x, 0, 0)))
    reg(handle, wire, smooth=60)
    # the other handle, folded back over the clip's spine and resting on the desk behind it
    rest = [(-hw, back - 0.001, hgt + 0.0003), (-hw, back + 0.004, hgt - 0.0012)]
    for k in range(9):
        a = math.pi * k / 8
        rest.append((-0.0052 * math.cos(a), back + 0.0135 + 0.005 * math.sin(a), 0.0022 - 0.0016 * math.sin(a)))
    rest += [(hw, back + 0.004, hgt - 0.0012), (hw, back - 0.001, hgt + 0.0003)]
    handle2 = tube(kit, "papers_clip_handle_back", rest, 0.00055, sides=6)
    handle2.data.transform(Matrix.Translation((clip_x, 0, 0)))
    reg(handle2, wire, smooth=60)

    # ---- pen, lying across the lower left of the page --------------------------------
    r = 0.0052
    barrel_m = kit.mat("papers_pen_barrel", "#1b2540", 0.28, coat=0.3)
    grip_m = kit.mat("papers_pen_grip", "#232327", 0.85)
    chrome = kit.mat("papers_pen_chrome", "#c9ccd1", 0.2)
    pen_m = (Matrix.Translation((-0.040, -0.078, top_z + 0.0003 + r + 0.0006))
             @ Matrix.Rotation(math.radians(33), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    # along the pen's own z axis: tip at 0, clicker at 0.145
    pieces = [
        ("tip", chrome, [(0, 0.0), (0.0006, 0.0), (0.0011, 0.003), (0.0032, 0.012), (0.0036, 0.0125), (0.0046, 0.019), (0, 0.019)]),
        ("grip", grip_m, [(0, 0.019), (0.0050, 0.019), (0.0055, 0.021), (0.0053, 0.036), (0.0056, 0.052), (0.0056, 0.054), (0, 0.054)]),
        ("barrel", barrel_m, [(0, 0.054), (r, 0.054), (r, 0.128), (0.0049, 0.131), (0, 0.131)]),
        ("band", chrome, [(0, 0.131), (0.0050, 0.131), (0.0050, 0.135), (0.0036, 0.1355), (0, 0.1355)]),
        ("clicker", chrome, [(0, 0.1355), (0.0031, 0.1355), (0.0031, 0.144), (0.0026, 0.145), (0, 0.145)]),
    ]
    for tag, material, prof in pieces:
        part = kit.lathe(f"papers_pen_{tag}", prof, steps=16)
        part.data.transform(pen_m @ Matrix.Translation((0, 0, -0.0725)))
        reg(part, material, smooth=50)
    # pocket clip, on the pen's upper side (local -x is up once the pen lies down)
    clip = kit.box("papers_pen_clip", (0.0012, 0.0032, 0.04), (-(r + 0.0016), 0, 0.113 - 0.0725))
    clip.data.transform(pen_m @ clip.matrix_basis)
    clip.matrix_basis = Matrix.Identity(4)
    reg(clip, chrome, bevel=0.0004)
    post = kit.box("papers_pen_clip_post", (0.0028, 0.0032, 0.004), (-(r + 0.0008), 0, 0.131 - 0.0725))
    post.data.transform(pen_m @ post.matrix_basis)
    post.matrix_basis = Matrix.Identity(4)
    reg(post, chrome, bevel=0.0004)

    # ---- onto the desk ---------------------------------------------------------------
    place = Matrix.Translation((CENTRE[0], CENTRE[1], kit.DESK["top"])) @ Matrix.Rotation(TURN, 4, "Z")
    for obj in parts:
        obj.data.transform(place)
        obj.data.update()
