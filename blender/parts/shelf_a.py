"""
What stands on the bookshelf's first inner shelf: it is full from end to end.

  spot "plaque"   a clear award plaque for hospital volunteering (glass block
                  on a dark base, the logo and etched wording on its front)
  decoration      left of the plaque, six fragrance bottles on and in front of
                  two paperbacks, a diffuser and a lidded fabric box; behind the
                  plaque, folded and rolled towels; right of it, three supplement
                  containers, a hair clay jar, a tub of wipes and a lotion pump.
                  Further left (outside the opening view): a lint roller and a
                  body spray, a shower caddy, a desk clock, a deodorant stick, a
                  phone charger, a mug of pens, sticky notes, a box of granola
                  bars, a tissue box and four cups of instant noodles.

The fragrance bottles follow the shapes and colours of well-known ones, but
carry no names or marks: only "EAU DE TOILETTE" and the like. They are painted
opaque, because the bake has no glass.

The supplement labels, book covers, clock face and the plaque's wording are
drawn by blender/tools/make_labels.py; everything else printed is on two sheets
drawn by blender/tools/make_shelf_a.py (shelf_a_prints.png, shelf_a_decals.png).
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector

TEX = "blender/textures/"

# Where each design sits on the two sheets, in pixels (left, top, right, bottom).
# Keep in step with blender/tools/make_shelf_a.py.
PRINT_SHEET = (1024, 1024)
PRINTS = {
    "noodle": (0, 0, 640, 200),
    "wipes": (0, 200, 640, 520),
    "tissue_side": (0, 520, 640, 760),
    "tissue_top": (0, 760, 512, 1024),
    "spray": (512, 760, 640, 1024),
    "bars": (640, 0, 1024, 512),
    "lotion": (640, 512, 832, 800),
    "deo": (832, 512, 1024, 800),
    "shampoo": (640, 800, 832, 1024),
    "wash": (832, 800, 1024, 1024),
}
DECAL_SHEET = (1024, 512)
DECAL_NAMES = ["edt_white", "edp_silver", "edt_black", "edt_gold", "homme_grey", "edt_small", "clay", "bin", "note", "charger"]
DECALS = {name: ((i % 4) * 256, (i // 4) * 128, (i % 4) * 256 + 256, (i // 4) * 128 + 128) for i, name in enumerate(DECAL_NAMES)}


def placer(cx, cy, cz, rz):
    """Local (x, y, z) of something standing at (cx, cy, cz), turned rz about Z -> room coordinates."""
    m = Matrix.Rotation(rz, 4, "Z")

    def at(x=0.0, y=0.0, z=0.0):
        v = m @ Vector((x, y, z))
        return (cx + v.x, cy + v.y, cz + v.z)
    return at


def ribbed_cap(kit, name, radius, height, ribs, depth, location, rotation=(0, 0, 0), skirt=0.0):
    """A screw cap with grip ribs around its side, open underneath, origin at its bottom centre."""
    bm = bmesh.new()
    steps = ribs * 4
    levels = [(0.0, 0.0, True), (height - 0.0034, 0.0, True), (height - 0.0022, 0.0007, False), (height - 0.0006, 0.0022, False), (height, 0.0042, False)]
    if skirt:
        levels = [(0.0, -skirt, False), (0.0016, -skirt, False), (0.0024, 0.0, True)] + levels[1:]
    rings = []
    for z, inset, rib in levels:
        ring = []
        for i in range(steps):
            a = 2 * math.pi * i / steps
            r = radius - inset - (depth if rib and i % 4 >= 2 else 0.0)
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm, location, rotation)


def container(kit, name, at, rz, body_profile, body_mat, cap_args, cap_mat, label_r, label_h, label_z, label_tex, steps=56):
    """A lathed tub or bottle with a ribbed cap and a wrap-around label."""
    body = kit.lathe(name + "_body", body_profile, steps=steps, location=at(), rotation=(0, 0, rz))
    kit.add(body, material=body_mat, smooth=40)
    cap = ribbed_cap(kit, name + "_cap", location=at(z=cap_args.pop("z")), rotation=(0, 0, rz), **cap_args)
    kit.add(cap, material=cap_mat, smooth=50)
    label = kit.wrap_patch(name + "_label", label_r, 2 * math.pi * label_r * 0.992, label_h, at(z=label_z), facing=rz, steps=48)
    kit.add(label, material=kit.mat(name + "_label", "#ffffff", 0.42, image_path=TEX + label_tex), smooth=60)


def book(kit, name, at, rz, size, cover_hex, spine_tex, cover_tex=None):
    """A paperback lying flat with its spine toward the viewer. Origin: bottom centre."""
    w, d, t = size
    cover = kit.box(name + "_cover", (w, d, t), at(z=t / 2), (0, 0, rz))
    kit.add(cover, material=kit.mat(name + "_cover", cover_hex, 0.55), bevel=0.0007, bevel_segments=1)
    # The page block shows on the three sides away from the spine, just inside the covers.
    pages = kit.box(name + "_pages", (w - 0.003, d - 0.004, t - 0.0016), at(y=0.0045, z=t / 2), (0, 0, rz))
    pages.scale = (1.0, 1.0, 1.0)
    kit.add(pages, material=kit.mat("shelf_a_paper", "#efe8d8", 0.9))
    # Cut the cover back so the pages read: three thin cream strips would cost more than this overlap.
    for side, dx in (("l", -1), ("r", 1)):
        edge = kit.box(f"{name}_edge_{side}", (0.0006, d - 0.004, t - 0.0018), at(x=dx * (w / 2 + 0.0001), y=0.002, z=t / 2), (0, 0, rz))
        kit.add(edge, material=kit.mat("shelf_a_paper", "#efe8d8", 0.9))
    spine = kit.quad(name + "_spine", w - 0.002, t - 0.0016, at(y=-d / 2 - 0.0003, z=t / 2), (0, 0, rz))
    kit.add(spine, material=kit.mat(name + "_spine", "#ffffff", 0.55, image_path=TEX + spine_tex))
    if cover_tex:
        top = kit.quad(name + "_front", w - 0.0016, d - 0.0016, at(z=t + 0.0003), (-math.pi / 2, 0, rz))
        kit.add(top, material=kit.mat(name + "_front", "#ffffff", 0.5, image_path=TEX + cover_tex))


# ---- shapes and labels the essentials share ------------------------------------
def rrect(hw, hd, r, n):
    """A rounded rectangle seen from above, counter-clockwise: half-width, half-depth, corner radius, segments per corner."""
    r = min(r, hw - 0.0002, hd - 0.0002)
    pts = []
    for cx, cy, a0 in ((hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180), (hw - r, -hd + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def loft(kit, name, levels, location, rz=0.0, n=3):
    """
    A bottle or block with a rounded-rectangle cross-section. `levels` are
    (height, half-width, half-depth, corner radius) from the bottom up; the
    shape is closed top and bottom. Origin: bottom centre.
    """
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    rings = [[bm.verts.new((x, y, z)) for x, y in rrect(hw, hd, r, n)] for z, hw, hd, r in levels]
    count = len(rings[0])
    z_lo = levels[0][0]
    span = (levels[-1][0] - z_lo) or 1.0
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        v0, v1 = (levels[k][0] - z_lo) / span, (levels[k + 1][0] - z_lo) / span
        for i in range(count):
            j = (i + 1) % count
            face = bm.faces.new([a[i], a[j], b[j], b[i]])
            for loop, u, v in zip(face.loops, (i / count, (i + 1) / count, (i + 1) / count, i / count), (v0, v0, v1, v1)):
                loop[uv].uv = (u, v)
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        face = bm.faces.new(list(reversed(ring)) if flip else ring)
        for loop in face.loops:
            loop[uv].uv = (0.5, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm, location, (0, 0, rz))


def tube(kit, name, path, radius, sides=6):
    """A round cord or handle following `path` (room coordinates), closed at both ends."""
    bm = bmesh.new()
    pts = [Vector(p) for p in path]
    rings = []
    side = None
    for k, p in enumerate(pts):
        along = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        if side is None:
            side = Vector((0, 0, 1)) if abs(along.z) < 0.9 else Vector((1, 0, 0))
        side = (side - along * side.dot(along)).normalized()
        other = along.cross(side)
        rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * i / sides) + other * math.sin(2 * math.pi * i / sides)) * radius) for i in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def banded(obj, materials, breaks):
    """Several materials up one object: faces whose centre is above breaks[i] (local z) take materials[i + 1]."""
    obj.data.materials.clear()
    for m in materials:
        obj.data.materials.append(m)
    for poly in obj.data.polygons:
        poly.material_index = sum(1 for b in breaks if poly.center.z > b)
    return obj


def to_cell(obj, rect, sheet):
    """Move an object's 0..1 UVs onto one cell of a texture sheet (a pixel inside its edge, so neighbours do not bleed in)."""
    x0, y0, x1, y1 = rect[0] + 1, rect[1] + 1, rect[2] - 1, rect[3] - 1
    for loop in obj.data.uv_layers["UVMap"].data:
        u, v = loop.uv
        loop.uv = ((x0 + u * (x1 - x0)) / sheet[0], 1.0 - (y1 - v * (y1 - y0)) / sheet[1])
    return obj


def printed(kit, obj, cell):
    """Register a label that shows one of the opaque prints."""
    to_cell(obj, PRINTS[cell], PRINT_SHEET)
    return kit.add(obj, material=kit.mat("shelf_a_prints", "#ffffff", 0.45, image_path=TEX + "shelf_a_prints.png"), smooth=60)


def lettered(kit, obj, cell):
    """Register a label that shows one of the see-through letterings."""
    to_cell(obj, DECALS[cell], DECAL_SHEET)
    return kit.add(obj, material=kit.mat("shelf_a_decals", "#ffffff", 0.4, image_path=TEX + "shelf_a_decals.png", alpha=True), smooth=60)


def flat_quad(kit, name, width, depth, location, rz):
    """A label lying flat, reading upright from the front."""
    return kit.quad(name, width, depth, location, (-math.pi / 2, 0, rz))


def stick(kit, name, base, tip, profile, steps):
    """A lathed pen or pencil standing from `base` toward `tip` (room coordinates)."""
    lean = Vector((0, 0, 1)).rotation_difference((Vector(tip) - Vector(base)).normalized()).to_euler()
    return kit.lathe(name, profile, steps=steps, location=base, rotation=lean)


# ---- the fragrance bottles ---------------------------------------------------------
def glass(kit, name, colour, rough=0.12):
    """Painted glass: a deep colour under a clear coat."""
    return kit.mat(name, colour, rough, coat=0.7)


def colognes(kit, z0, riser):
    """Six bottles: three on the shelf in front, three behind them on the paperbacks (`riser` is the books' height)."""
    black = kit.mat("shelf_a_cap_black", "#101012", 0.2, coat=0.5)
    silver = kit.mat("shelf_a_silver", "#b1b5ba", 0.25)

    # 1. A round midnight-blue flask with heavy shoulders and a black magnetic cap.
    at = placer(-1.096, 0.004, z0, 0.0)
    R = 0.032
    body = kit.lathe("shelf_a_cologne_round", [(0.0, 0.001), (R - 0.006, 0.001), (R - 0.004, 0.0), (R - 0.0015, 0.0004), (R, 0.003), (R, 0.066), (R - 0.0012, 0.074),
                                               (R - 0.005, 0.081), (R - 0.011, 0.0865), (R - 0.018, 0.0895), (0.0115, 0.0905), (0.0115, 0.0925)], steps=28, location=at())
    kit.add(body, material=glass(kit, "shelf_a_cologne_midnight", "#0e1a36"), smooth=40)
    ring = kit.lathe("shelf_a_cologne_round_ring", [(0.0115, 0.0925), (0.0128, 0.0925), (0.0128, 0.0945), (0.0, 0.0945)], steps=20, location=at(), cap=False)
    kit.add(ring, material=silver, smooth=40)
    cap = kit.lathe("shelf_a_cologne_round_cap", [(0.0155, 0.0945), (0.0155, 0.1215), (0.0148, 0.1228), (0.0135, 0.1232), (0.0, 0.1232)], steps=24, location=at(), cap=False)
    kit.add(cap, material=black, smooth=40)
    lettered(kit, kit.wrap_patch("shelf_a_cologne_round_text", R + 0.0003, 0.046, 0.023, at(z=0.044), steps=8), "edt_white")

    # 2. A square-shouldered blue-black block with a square black cap on a silver collar.
    rz = -0.08
    at = placer(-1.018, 0.008, z0, rz)
    hw, hd = 0.037, 0.017
    body = loft(kit, "shelf_a_cologne_block", [(0.0, hw - 0.0015, hd - 0.0015, 0.003), (0.0015, hw, hd, 0.004), (0.0895, hw, hd, 0.004), (0.0915, hw - 0.002, hd - 0.002, 0.003)], at(), rz)
    kit.add(body, material=glass(kit, "shelf_a_cologne_blueblack", "#0a1230", 0.1), smooth=40)
    collar = loft(kit, "shelf_a_cologne_block_collar", [(0.0915, 0.0125, 0.0125, 0.002), (0.0955, 0.0125, 0.0125, 0.002)], at(), rz, n=2)
    kit.add(collar, material=silver, smooth=40)
    cap = loft(kit, "shelf_a_cologne_block_cap", [(0.0955, 0.0148, 0.0148, 0.003), (0.1185, 0.0148, 0.0148, 0.003), (0.1198, 0.0135, 0.0135, 0.002)], at(), rz, n=2)
    kit.add(cap, material=black, smooth=40)
    lettered(kit, kit.quad("shelf_a_cologne_block_text", 0.046, 0.023, at(y=-hd - 0.0003, z=0.050), (0, 0, rz)), "edp_silver")

    # 3. A turquoise block with a plain round boss on its front and a chunky gold-toned cap.
    rz = 0.10
    at = placer(-0.934, 0.006, z0, rz)
    hw, hd = 0.036, 0.021
    teal = glass(kit, "shelf_a_cologne_turquoise", "#14a6ad")
    gold = kit.mat("shelf_a_gold", "#b99a5c", 0.3)
    body = loft(kit, "shelf_a_cologne_teal", [(0.0, hw - 0.0015, hd - 0.0015, 0.003), (0.0015, hw, hd, 0.004), (0.0895, hw, hd, 0.004), (0.092, hw - 0.0025, hd - 0.0025, 0.003)], at(), rz)
    kit.add(body, material=teal, smooth=40)
    boss = kit.lathe("shelf_a_cologne_teal_boss", [(0.0125, 0.0), (0.0125, 0.0008), (0.0112, 0.0018), (0.0, 0.0018)], steps=20, location=at(y=-hd, z=0.060), rotation=(math.pi / 2, 0, rz), cap=False)
    kit.add(boss, material=teal, smooth=40)
    collar = loft(kit, "shelf_a_cologne_teal_collar", [(0.092, 0.015, 0.015, 0.003), (0.0965, 0.015, 0.015, 0.003)], at(), rz, n=2)
    kit.add(collar, material=gold, smooth=40)
    cap = loft(kit, "shelf_a_cologne_teal_cap", [(0.0965, 0.018, 0.018, 0.004), (0.126, 0.018, 0.018, 0.004), (0.128, 0.016, 0.016, 0.003)], at(), rz, n=2)
    kit.add(cap, material=gold, smooth=40)
    lettered(kit, kit.quad("shelf_a_cologne_teal_text", 0.046, 0.023, at(y=-hd - 0.0003, z=0.028), (0, 0, rz)), "edt_gold")

    # 4. A tall clear rectangle of pale blue scent, its shoulder wrapped in silver, with a silver cap.
    rz = 0.06
    at = placer(-1.078, 0.120, z0 + riser, rz)
    hw, hd = 0.026, 0.017
    body = loft(kit, "shelf_a_cologne_tall", [(0.0, hw - 0.0015, hd - 0.0015, 0.003), (0.0015, hw, hd, 0.004), (0.079, hw, hd, 0.004)], at(), rz)
    kit.add(body, material=glass(kit, "shelf_a_cologne_paleblue", "#a4c2dc"), smooth=40)
    sleeve = loft(kit, "shelf_a_cologne_tall_sleeve", [(0.079, hw + 0.0004, hd + 0.0004, 0.0042), (0.1105, hw + 0.0004, hd + 0.0004, 0.0042), (0.112, hw - 0.001, hd - 0.001, 0.003)], at(), rz)
    kit.add(sleeve, material=silver, smooth=40)
    cap = loft(kit, "shelf_a_cologne_tall_cap", [(0.112, 0.0135, 0.0125, 0.0025), (0.1465, 0.0135, 0.0125, 0.0025), (0.148, 0.0122, 0.0112, 0.002)], at(), rz, n=2)
    kit.add(cap, material=kit.mat("shelf_a_cap_pale", "#cfd2d5", 0.3), smooth=40)
    lettered(kit, kit.quad("shelf_a_cologne_tall_text", 0.040, 0.020, at(y=-hd - 0.0003, z=0.040), (0, 0, rz)), "homme_grey")

    # 5. A frosted bottle with soft shoulders and a brushed round cap.
    rz = -0.05
    at = placer(-1.013, 0.122, z0 + riser, rz)
    hw, hd = 0.031, 0.018
    body = loft(kit, "shelf_a_cologne_frost", [(0.0, hw - 0.002, hd - 0.002, 0.006), (0.002, hw, hd, 0.008), (0.086, hw, hd, 0.008), (0.093, hw - 0.003, hd - 0.002, 0.008),
                                               (0.098, hw - 0.011, hd - 0.006, 0.007), (0.1005, 0.0115, 0.0105, 0.006)], at(), rz, n=4)
    kit.add(body, material=kit.mat("shelf_a_cologne_frost", "#e4e7e4", 0.5), smooth=50)
    cap = kit.lathe("shelf_a_cologne_frost_cap", [(0.0135, 0.1005), (0.0135, 0.1075), (0.0128, 0.1079), (0.0135, 0.1083), (0.0135, 0.1385), (0.0128, 0.1398), (0.0, 0.1398)], steps=24, location=at(), cap=False)
    kit.add(cap, material=kit.mat("shelf_a_brushed", "#a9aaa7", 0.38), smooth=40)
    lettered(kit, kit.quad("shelf_a_cologne_frost_text", 0.042, 0.021, at(y=-hd - 0.0003, z=0.048), (0, 0, rz)), "edt_black")

    # 6. A gunmetal block crossed by one red line, with a matching cap.
    rz = 0.12
    at = placer(-0.950, 0.118, z0 + riser, rz)
    hw, hd = 0.0275, 0.016
    gun = kit.mat("shelf_a_cologne_gunmetal", "#464a50", 0.28, coat=0.3)
    body = loft(kit, "shelf_a_cologne_grey", [(0.0, hw - 0.002, hd - 0.002, 0.005), (0.002, hw, hd, 0.006), (0.098, hw, hd, 0.006), (0.1005, hw - 0.003, hd - 0.003, 0.005)], at(), rz)
    kit.add(body, material=gun, smooth=40)
    line = loft(kit, "shelf_a_cologne_grey_line", [(0.066, hw + 0.0003, hd + 0.0003, 0.0062), (0.0685, hw + 0.0003, hd + 0.0003, 0.0062)], at(), rz)
    kit.add(line, material=kit.mat("shelf_a_red_line", "#c2181f", 0.35), smooth=40)
    cap = loft(kit, "shelf_a_cologne_grey_cap", [(0.1005, 0.0135, 0.012, 0.003), (0.1285, 0.0135, 0.012, 0.003), (0.130, 0.012, 0.0105, 0.002)], at(), rz, n=2)
    kit.add(cap, material=kit.mat("shelf_a_cap_steel", "#8b8e92", 0.3), smooth=40)
    lettered(kit, kit.quad("shelf_a_cologne_grey_text", 0.040, 0.020, at(y=-hd - 0.0003, z=0.084), (0, 0, rz)), "edt_small")


# ---- college essentials ----------------------------------------------------------------
def fabric_box(kit, at, rz):
    """A lidded storage box covered in oatmeal fabric, with a label holder on its front."""
    w, d, h, lid = 0.236, 0.090, 0.168, 0.032
    cloth = kit.mat("shelf_a_box_cloth", "#b9ad98", 0.95, sheen=0.3)
    body = kit.box("shelf_a_box", (w, d, h), at(z=h / 2), (0, 0, rz))
    kit.add(body, material=cloth, bevel=0.003, bevel_segments=2, smooth=40)
    top = kit.box("shelf_a_box_lid", (w + 0.005, d + 0.004, lid), at(z=h + lid / 2 - 0.004), (0, 0, rz))
    kit.add(top, material=kit.mat("shelf_a_box_lid", "#a89c87", 0.95, sheen=0.3), bevel=0.003, bevel_segments=2, smooth=40)
    frame = kit.box("shelf_a_box_frame", (0.066, 0.0016, 0.030), at(y=-d / 2 - 0.0006, z=0.128), (0, 0, rz))
    kit.add(frame, material=kit.mat("shelf_a_brass", "#8f7a52", 0.35), bevel=0.0004, bevel_segments=1)
    card = kit.quad("shelf_a_box_card", 0.058, 0.022, at(y=-d / 2 - 0.0017, z=0.128), (0, 0, rz))
    kit.add(card, material=kit.mat("shelf_a_card", "#f4f1e8", 0.8))
    lettered(kit, kit.quad("shelf_a_box_word", 0.052, 0.026, at(y=-d / 2 - 0.0020, z=0.128), (0, 0, rz)), "bin")


def towels(kit, at):
    """Three bath towels, each folded in half so its two round-edged layers show."""
    t = 0.054
    half = t / 2
    for i, (colour, dx, dy, turn, w) in enumerate((("#2b3950", 0.0, 0.0, 0.0, 0.230), ("#33445e", -0.002, -0.002, 0.018, 0.226), ("#2b3950", 0.002, -0.001, -0.012, 0.228))):
        cloth = kit.mat(f"shelf_a_towel_{i}", colour, 0.95, sheen=0.5)
        # The upper layer is a touch shorter and set back, as the top half of a fold is; each layer is 1 mm thicker than its share, so it presses into the one above.
        for k, (short, back) in enumerate(((0.0, 0.0), (0.004, 0.003))):
            layer = kit.box(f"shelf_a_towel_{i}_{k}", (w - short, 0.122 - back, half + 0.001), at(x=dx, y=dy + back / 2, z=t * i + half * (k + 0.5) + 0.0005), (0, 0, turn))
            kit.add(layer, material=cloth, bevel=0.0115, bevel_segments=3, smooth=60)


def wipes(kit, at):
    """A tub of disinfecting wipes with a flip lid."""
    r = 0.041
    body = kit.lathe("shelf_a_wipes", [(0.0, 0.002), (r - 0.006, 0.002), (r - 0.004, 0.0), (r - 0.001, 0.0005), (r, 0.003), (r, 0.169), (r - 0.0015, 0.171)], steps=32, location=at(), cap=False)
    kit.add(body, material=kit.mat("shelf_a_hdpe", "#f1f0eb", 0.42), smooth=40)
    teal = kit.mat("shelf_a_wipes_lid", "#118a8f", 0.4)
    lid = kit.lathe("shelf_a_wipes_lid", [(r + 0.001, 0.169), (r + 0.001, 0.185), (r - 0.001, 0.1885), (r - 0.008, 0.190), (0.0, 0.190)], steps=32, location=at(), cap=False)
    kit.add(lid, material=teal, smooth=40)
    flap = loft(kit, "shelf_a_wipes_flap", [(0.190, 0.019, 0.013, 0.012), (0.1925, 0.019, 0.013, 0.012), (0.1932, 0.018, 0.012, 0.011)], at(), 0.3, n=3)
    kit.add(flap, material=teal, smooth=40)
    label = kit.wrap_patch("shelf_a_wipes_label", r + 0.0003, 2 * math.pi * r * 0.985, 0.128, at(z=0.088), steps=32)
    printed(kit, label, "wipes")


def lotion(kit, at, rz):
    """A pump bottle of hand lotion."""
    r = 0.032
    body = kit.lathe("shelf_a_lotion", [(0.0, 0.002), (r - 0.006, 0.002), (r - 0.004, 0.0), (r - 0.001, 0.0005), (r, 0.003), (r, 0.118), (r - 0.002, 0.128), (r - 0.008, 0.136),
                                        (r - 0.016, 0.141), (0.0125, 0.143), (0.0125, 0.147)], steps=28, location=at(), cap=False)
    kit.add(body, material=kit.mat("shelf_a_lotion", "#f1ece0", 0.4), smooth=40)
    pump_mat = kit.mat("shelf_a_pump", "#2f6b9a", 0.4)
    pump = kit.lathe("shelf_a_lotion_pump", [(0.0145, 0.146), (0.0145, 0.158), (0.012, 0.160), (0.0045, 0.161), (0.0045, 0.178), (0.0, 0.178)], steps=20, location=at(), cap=False)
    kit.add(pump, material=pump_mat, smooth=40)
    head = loft(kit, "shelf_a_lotion_head", [(0.176, 0.010, 0.010, 0.006), (0.1865, 0.010, 0.010, 0.006), (0.188, 0.0085, 0.0085, 0.005)], at(), rz, n=3)
    kit.add(head, material=pump_mat, smooth=40)
    spout = kit.box("shelf_a_lotion_spout", (0.008, 0.030, 0.006), at(y=-0.020, z=0.1825), (-0.18, 0, rz))
    kit.add(spout, material=pump_mat, bevel=0.0015, bevel_segments=2, smooth=40)
    printed(kit, kit.wrap_patch("shelf_a_lotion_label", r + 0.0003, 0.066, 0.099, at(z=0.066), facing=rz * 0.3, steps=12), "lotion")


def lint_roller(kit, at):
    """A lint roller standing on its end."""
    blue = kit.mat("shelf_a_roller_handle", "#2b62a8", 0.45)
    core = kit.lathe("shelf_a_roller", [(0.0, 0.0), (0.0245, 0.0), (0.0245, 0.004), (0.006, 0.004), (0.006, 0.102), (0.021, 0.102), (0.021, 0.106), (0.009, 0.111), (0.008, 0.122),
                                       (0.0125, 0.136), (0.014, 0.160), (0.013, 0.205), (0.0105, 0.222), (0.005, 0.229), (0.0, 0.230)], steps=32, location=at(), cap=False)
    kit.add(core, material=blue, smooth=40)
    paper = kit.lathe("shelf_a_roller_paper", [(0.008, 0.004), (0.0255, 0.004), (0.0255, 0.102), (0.008, 0.102)], steps=32, location=at(), cap=False)
    kit.add(paper, material=kit.mat("shelf_a_roller_paper", "#f3f1ea", 0.3), smooth=40)


def body_spray(kit, at):
    """A black aerosol can with its cap on."""
    r = 0.0225
    can = kit.lathe("shelf_a_spray", [(0.0, 0.002), (r - 0.0045, 0.002), (r - 0.002, 0.0), (r, 0.002), (r, 0.139), (r - 0.001, 0.142)], steps=24, location=at(), cap=False)
    kit.add(can, material=kit.mat("shelf_a_spray", "#15171a", 0.3), smooth=40)
    cap = kit.lathe("shelf_a_spray_cap", [(r + 0.0003, 0.141), (r + 0.0003, 0.180), (r - 0.0015, 0.1845), (r - 0.0065, 0.186), (0.0, 0.186)], steps=24, location=at(), cap=False)
    kit.add(cap, material=kit.mat("shelf_a_spray_cap", "#3a3d42", 0.4), smooth=40)
    printed(kit, kit.wrap_patch("shelf_a_spray_label", r + 0.0003, 0.045, 0.093, at(z=0.074), steps=10), "spray")


def caddy(kit, at, rz):
    """An open shower caddy holding shampoo, body wash, toothpaste and a toothbrush."""
    w, d, h, wall = 0.155, 0.120, 0.085, 0.003
    plastic = kit.mat("shelf_a_caddy", "#8fa3b5", 0.5)
    sides = [("floor", (w, d, wall), dict(z=wall / 2)),
             ("front", (w, wall, h), dict(y=-d / 2 + wall / 2, z=h / 2)), ("back", (w, wall, h), dict(y=d / 2 - wall / 2, z=h / 2)),
             ("left", (wall, d - 2 * wall, h), dict(x=-w / 2 + wall / 2, z=h / 2)), ("right", (wall, d - 2 * wall, h), dict(x=w / 2 - wall / 2, z=h / 2))]
    for tag, size, where in sides:
        kit.add(kit.box("shelf_a_caddy_" + tag, size, at(**where), (0, 0, rz)), material=plastic, bevel=0.001, bevel_segments=1)

    # Shampoo: a flat white bottle with a green flip cap.
    bx, by = -0.040, 0.020
    hw, hd = 0.028, 0.017
    bottle = loft(kit, "shelf_a_shampoo", [(wall, hw - 0.002, hd - 0.002, 0.010), (wall + 0.003, hw, hd, 0.012), (0.150, hw, hd, 0.012), (0.160, hw - 0.004, hd - 0.003, 0.011),
                                           (0.166, 0.013, 0.012, 0.010)], at(x=bx, y=by), rz)
    kit.add(bottle, material=kit.mat("shelf_a_shampoo", "#f4f4ef", 0.4), smooth=50)
    cap = loft(kit, "shelf_a_shampoo_cap", [(0.166, 0.0145, 0.0135, 0.011), (0.186, 0.0145, 0.0135, 0.011), (0.1875, 0.013, 0.012, 0.010)], at(x=bx, y=by), rz)
    kit.add(cap, material=kit.mat("shelf_a_shampoo_cap", "#1f6e52", 0.4), smooth=50)
    printed(kit, kit.quad("shelf_a_shampoo_label", 0.046, 0.0537, at(x=bx, y=by - hd - 0.0003, z=0.119), (0, 0, rz)), "shampoo")

    # Body wash: a blue bottle standing on its wide white cap.
    bx, by = 0.030, 0.026
    hw, hd = 0.030, 0.019
    cap = loft(kit, "shelf_a_wash_cap", [(wall, hw - 0.003, hd - 0.003, 0.012), (wall + 0.002, hw - 0.002, hd - 0.002, 0.013), (0.024, hw - 0.002, hd - 0.002, 0.013)], at(x=bx, y=by), rz)
    kit.add(cap, material=kit.mat("shelf_a_hdpe", "#f1f0eb", 0.42), smooth=50)
    bottle = loft(kit, "shelf_a_wash", [(0.024, hw, hd, 0.014), (0.162, hw, hd, 0.014), (0.175, hw - 0.003, hd - 0.003, 0.012), (0.181, hw - 0.010, hd - 0.008, 0.008)], at(x=bx, y=by), rz)
    kit.add(bottle, material=kit.mat("shelf_a_wash", "#2a64b0", 0.35), smooth=50)
    printed(kit, kit.quad("shelf_a_wash_label", 0.046, 0.0537, at(x=bx, y=by - hd - 0.0003, z=0.120), (0, 0, rz)), "wash")

    # Toothpaste, standing on its cap in the front corner.
    bx, by = 0.051, -0.030
    cap = kit.lathe("shelf_a_paste_cap", [(0.0, wall), (0.011, wall), (0.0115, wall + 0.002), (0.0115, 0.017), (0.0, 0.017)], steps=16, location=at(x=bx, y=by), cap=False)
    kit.add(cap, material=kit.mat("shelf_a_paste_cap", "#d23b34", 0.4), smooth=40)
    tube_ = loft(kit, "shelf_a_paste", [(0.017, 0.0125, 0.0125, 0.012), (0.030, 0.0165, 0.0150, 0.013), (0.100, 0.0195, 0.0075, 0.006), (0.140, 0.0210, 0.0014, 0.001),
                                        (0.148, 0.0210, 0.0012, 0.001)], at(x=bx, y=by), rz + 0.25)
    banded(tube_, [kit.mat("shelf_a_paste", "#f3f3f1", 0.35), kit.mat("shelf_a_paste_print", "#2e8fb0", 0.35), kit.mat("shelf_a_paste", "#f3f3f1", 0.35)], [0.101, 0.141])
    kit.add(tube_, smooth=50)

    # A toothbrush leaning on the front wall.
    lean = 0.17
    axis = Vector((0.0, -math.sin(lean), math.cos(lean)))
    foot = Vector((-0.058, -0.038, wall + 0.001))
    mid = foot + axis * 0.0925
    handle = kit.box("shelf_a_brush", (0.011, 0.005, 0.185), at(mid.x, mid.y, mid.z), (lean, 0, rz))
    kit.add(handle, material=kit.mat("shelf_a_brush", "#f08a24", 0.4), bevel=0.002, bevel_segments=2, smooth=40)
    head = foot + axis * 0.170 + Vector((0.0, -0.0062, 0.0))
    bristles = kit.box("shelf_a_brush_bristles", (0.009, 0.0085, 0.024), at(head.x, head.y, head.z), (lean, 0, rz))
    kit.add(bristles, material=kit.mat("shelf_a_bristles", "#f6f6f2", 0.9), bevel=0.0008, bevel_segments=1)


def tissue_box(kit, at, rz):
    """A flat box of tissues with one pulled up through the slot."""
    w, d, h = 0.225, 0.115, 0.080
    box_ = kit.box("shelf_a_tissues", (w, d, h), at(z=h / 2), (0, 0, rz))
    kit.add(box_, material=kit.mat("shelf_a_tissues", "#d3e1ea", 0.6), bevel=0.001, bevel_segments=1)
    printed(kit, kit.quad("shelf_a_tissues_front", w - 0.003, h - 0.003, at(y=-d / 2 - 0.0003, z=h / 2), (0, 0, rz)), "tissue_side")
    printed(kit, flat_quad(kit, "shelf_a_tissues_top", w - 0.003, d - 0.003, at(z=h + 0.0003), rz), "tissue_top")
    # The tissue: a soft, wavy tuft, wide along the slot.
    rng = random.Random(3)
    bm = bmesh.new()
    steps = 12
    rings = []
    for r, z in ((0.022, 0.0), (0.026, 0.011), (0.031, 0.024), (0.022, 0.036), (0.009, 0.044)):
        ring = []
        for i in range(steps):
            a = 2 * math.pi * i / steps
            rr = r * (1 + 0.28 * math.sin(3 * a + z * 90)) * rng.uniform(0.86, 1.14)
            ring.append(bm.verts.new((1.55 * rr * math.cos(a), 0.40 * rr * math.sin(a), z * rng.uniform(0.9, 1.1))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new([a[i], a[j], b[j], b[i]])
    tip = bm.verts.new((0.005, 0.0, 0.049))
    for i in range(steps):
        bm.faces.new([rings[-1][i], rings[-1][(i + 1) % steps], tip])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tuft = kit.obj_from_bmesh("shelf_a_tissue", bm, at(z=h), (0, 0, rz))
    kit.add(tuft, material=kit.mat("shelf_a_tissue", "#fbfbf7", 0.95), smooth=70)


def noodle_cup(kit, name, at, rz):
    """A sealed cup of instant noodles: a foam cup with a printed sleeve and a foil lid. Origin: bottom centre."""
    cup = kit.lathe(name, [(0.0, 0.003), (0.029, 0.003), (0.031, 0.0), (0.0335, 0.0), (0.0342, 0.003), (0.0452, 0.094), (0.0468, 0.095), (0.0478, 0.0975), (0.0478, 0.1005),
                           (0.0466, 0.102), (0.044, 0.1025), (0.0, 0.1032)], steps=24, location=at(), cap=False)
    kit.add(cup, material=kit.mat("shelf_a_foam", "#f6f1e4", 0.7), smooth=40)
    # The sleeve's print starts at +X, so spin it until its middle faces the front, turned `rz`. The spin is
    # put into both meshes (not the objects), which keeps their facets lined up and their bounding boxes true.
    sleeve = kit.lathe(name + "_sleeve", [(0.0349, 0.007), (0.0450, 0.0905)], steps=24, location=at(), cap=False)
    for part in (cup, sleeve):
        part.data.transform(Matrix.Rotation(rz + math.pi / 2, 4, "Z"))
    printed(kit, sleeve, "noodle")


def mug_of_pens(kit, at):
    """A crimson mug holding pencils, pens and a highlighter."""
    crimson = kit.mat("shelf_a_mug", "#8c1c2b", 0.25, coat=0.4)
    r, h, inner, floor = 0.040, 0.095, 0.0365, 0.008
    mug = kit.lathe("shelf_a_mug", [(0.0, 0.003), (r - 0.006, 0.003), (r - 0.004, 0.0), (r - 0.002, 0.0), (r, 0.003), (r, h - 0.003), (r - 0.001, h - 0.0005), (r - 0.00175, h),
                                    (inner + 0.0005, h - 0.0008), (inner, h - 0.003), (inner, floor), (0.0, floor)], steps=28, location=at(), cap=False)
    kit.add(mug, material=crimson, smooth=40)
    turn = math.radians(30)
    arc = []
    for i in range(9):
        t = math.radians(-90 + 180 * i / 8)
        out = r - 0.0025 + 0.024 * math.cos(t)
        arc.append(at(x=out * math.cos(turn), y=out * math.sin(turn), z=0.049 + 0.028 * math.sin(t)))
    kit.add(tube(kit, "shelf_a_mug_handle", arc, 0.0048, sides=6), material=crimson, smooth=60)

    yellow = kit.mat("shelf_a_pencil", "#e9b224", 0.5)
    ferrule = kit.mat("shelf_a_brushed", "#a9aaa7", 0.38)
    eraser = kit.mat("shelf_a_eraser", "#e48b96", 0.8)
    dark = kit.mat("shelf_a_dark", "#1a1a1a", 0.8)

    def pencil(length):
        return [(0.0, 0.0), (0.0035, 0.0), (0.0035, length), (0.0038, length), (0.0038, length + 0.012), (0.0034, length + 0.012), (0.0034, length + 0.021),
                (0.0024, length + 0.0225), (0.0, length + 0.0225)], [length - 0.0005, length + 0.0115]

    def pen(radius, length, cap):
        return [(0.0, 0.0), (radius * 0.45, 0.0), (radius, 0.010), (radius, length - cap), (radius + 0.0007, length - cap), (radius + 0.0007, length - 0.002),
                (radius * 0.6, length), (0.0, length)], [length - cap - 0.0005]

    things = [("pencil_a", pencil(0.158), 6, [yellow, ferrule, eraser]),
              ("pen_blue", pen(0.0042, 0.148, 0.045), 8, [kit.mat("shelf_a_pen_blue", "#2346a0", 0.35), kit.mat("shelf_a_pen_blue_cap", "#17306f", 0.35)]),
              ("highlighter", pen(0.0072, 0.128, 0.040), 10, [kit.mat("shelf_a_highlighter", "#d6ee3c", 0.45), dark]),
              ("pencil_b", pencil(0.128), 6, [yellow, ferrule, eraser]),
              ("pen_black", pen(0.0042, 0.150, 0.030), 8, [dark, kit.mat("shelf_a_pen_grip", "#6d7075", 0.4)])]
    for i, (tag, (profile, breaks), steps, mats) in enumerate(things):
        radius = max(p[0] for p in profile)
        a = math.radians(i * 72 + 25)
        b = a + math.radians(110)
        rim = inner - radius - 0.0012
        foot = at(x=0.020 * math.cos(a), y=0.020 * math.sin(a), z=floor + 0.002)
        lip = at(x=rim * math.cos(b), y=rim * math.sin(b), z=h)
        obj = stick(kit, "shelf_a_" + tag, foot, lip, profile, steps)
        banded(obj, mats, breaks)
        kit.add(obj, smooth=40)


def sticky_notes(kit, at, rz):
    """Two pads of sticky notes, the top one with a reminder on it."""
    pad = kit.box("shelf_a_notes", (0.076, 0.076, 0.022), at(z=0.011), (0, 0, rz))
    kit.add(pad, material=kit.mat("shelf_a_notes", "#f3df5c", 0.8), bevel=0.0005, bevel_segments=1)
    pink = kit.box("shelf_a_notes_pink", (0.076, 0.076, 0.010), at(x=0.004, y=0.003, z=0.027), (0, 0, rz + 0.22))
    kit.add(pink, material=kit.mat("shelf_a_notes_pink", "#f2a0bd", 0.8), bevel=0.0005, bevel_segments=1)
    lettered(kit, flat_quad(kit, "shelf_a_notes_words", 0.064, 0.032, at(x=0.004, y=0.003, z=0.0323), rz + 0.22), "note")


def deodorant(kit, at, rz):
    """An oval deodorant stick: a dial at the foot, a dark body and a domed cap."""
    hw, hd = 0.031, 0.0165
    r = hd - 0.0005
    dial = loft(kit, "shelf_a_deo_dial", [(0.0, hw - 0.004, hd - 0.0035, r - 0.0035), (0.001, hw - 0.003, hd - 0.0025, r - 0.0025), (0.009, hw - 0.003, hd - 0.0025, r - 0.0025)], at(), rz, n=4)
    kit.add(dial, material=kit.mat("shelf_a_dark", "#1a1a1a", 0.8), smooth=50)
    body = loft(kit, "shelf_a_deo", [(0.009, hw - 0.001, hd - 0.001, r - 0.001), (0.0105, hw, hd, r), (0.098, hw, hd, r)], at(), rz, n=4)
    kit.add(body, material=kit.mat("shelf_a_deo", "#26364c", 0.4), smooth=50)
    cap = loft(kit, "shelf_a_deo_cap", [(0.098, hw + 0.0004, hd + 0.0004, r + 0.0004), (0.131, hw + 0.0004, hd + 0.0004, r + 0.0004), (0.139, hw - 0.002, hd - 0.0015, r - 0.0015),
                                        (0.1435, hw - 0.007, hd - 0.0055, r - 0.0055), (0.1455, hw - 0.015, hd - 0.0105, r - 0.0105)], at(), rz, n=4)
    kit.add(cap, material=kit.mat("shelf_a_deo_cap", "#3fb6d8", 0.4), smooth=50)
    printed(kit, kit.quad("shelf_a_deo_label", 0.030, 0.045, at(y=-hd - 0.0003, z=0.055), (0, 0, rz)), "deo")


def hair_clay(kit, at):
    """A short black jar of hair clay with a kraft label."""
    black = kit.mat("shelf_a_jar", "#161617", 0.3, coat=0.3)
    jar = kit.lathe("shelf_a_jar", [(0.0, 0.001), (0.029, 0.001), (0.031, 0.0), (0.033, 0.0005), (0.034, 0.003), (0.034, 0.029), (0.032, 0.031)], steps=32, location=at(), cap=False)
    kit.add(jar, material=black, smooth=40)
    lid = kit.lathe("shelf_a_jar_lid", [(0.0352, 0.0295), (0.0352, 0.046), (0.0338, 0.0485), (0.030, 0.0495), (0.0, 0.0495)], steps=32, location=at(), cap=False)
    kit.add(lid, material=kit.mat("shelf_a_jar_lid", "#232325", 0.6), smooth=40)
    lettered(kit, kit.wrap_patch("shelf_a_jar_label", 0.0343, 0.050, 0.025, at(z=0.0155), steps=10), "clay")


def charger(kit, at, coil):
    """A white phone charger with its cable wound into a flat coil beside it. `coil` is the coil's centre (x, y, z)."""
    white = kit.mat("shelf_a_charger", "#f2f2ef", 0.3)
    brick = kit.box("shelf_a_charger", (0.043, 0.043, 0.028), at(z=0.014))
    kit.add(brick, material=white, bevel=0.004, bevel_segments=3, smooth=40)
    lettered(kit, flat_quad(kit, "shelf_a_charger_print", 0.034, 0.017, at(z=0.0283), 0.0), "charger")
    plug = kit.box("shelf_a_charger_plug", (0.010, 0.008, 0.005), at(x=0.0265, y=0.007, z=0.014))
    kit.add(plug, material=white, bevel=0.001, bevel_segments=1)
    cx, cy, cz = coil
    cr = 0.0017
    start = Vector(at(x=0.0315, y=0.007, z=0.014))
    path = [start, start + Vector((0.006, 0.002, -0.002)), start + Vector((0.011, 0.001, -0.008))]
    turns, per = 2.5, 22
    for i in range(int(turns * per) + 1):
        a = math.pi + 2 * math.pi * i / per
        r = 0.031 - 0.0038 * i / per
        path.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), cz + cr)))
    kit.add(tube(kit, "shelf_a_charger_cable", path, cr, sides=5), material=white, smooth=60)
    end = path[-1]
    tip = kit.box("shelf_a_charger_tip", (0.006, 0.013, 0.0042), (end.x, end.y + 0.006, cz + 0.0021))
    kit.add(tip, material=white, bevel=0.001, bevel_segments=1)


def build(kit):
    z0 = kit.SHELF["shelf_a"]

    # ---- the plaque ---------------------------------------------------------
    rz = 0.14
    at = placer(-0.78, 0.08, z0, rz)
    base_h = 0.018
    W, H, T, cut = 0.13, 0.18, 0.02, 0.022
    base = kit.box("shelf_a_plaque_base", (0.152, 0.058, base_h), at(z=base_h / 2), (0, 0, rz))
    kit.add(base, spot="plaque", material=kit.mat("shelf_a_plaque_base", "#121214", 0.22, coat=0.4), bevel=0.0025, bevel_segments=2, smooth=40)
    plate = kit.box("shelf_a_plaque_plate", (0.062, 0.0012, 0.0085), at(y=-0.029 - 0.0005, z=base_h / 2), (0, 0, rz))
    kit.add(plate, spot="plaque", material=kit.mat("shelf_a_plaque_plate", "#b9b6ae", 0.3), bevel=0.0003, bevel_segments=1)
    outline = [(-W / 2, 0.0), (W / 2, 0.0), (W / 2, H - cut), (W / 2 - cut, H), (-W / 2 + cut, H), (-W / 2, H - cut)]
    block = kit.extrude_outline("shelf_a_plaque_glass", outline, T, at(z=base_h), (0, 0, rz))
    kit.add(block, spot="plaque", realtime=True, bevel=0.0035, bevel_segments=1,
            material=kit.mat("plaque_glass", "#e8f4f6", rough=0.05, transmission=1.0, realtime=True))
    logo_w = 0.08
    logo_h = logo_w * 722 / 628
    logo = kit.quad("shelf_a_plaque_logo", logo_w, logo_h, at(y=-T / 2 - 0.0003, z=base_h + 0.108), (0, 0, rz))
    kit.add(logo, spot="plaque", material=kit.mat("shelf_a_plaque_logo", "#ffffff", 0.3, image_path="public/stickers/iuhealth.png", alpha=True))
    text_w = 0.098
    text = kit.quad("shelf_a_plaque_text", text_w, text_w * 260 / 900, at(y=-T / 2 - 0.0003, z=base_h + 0.036), (0, 0, rz))
    kit.add(text, spot="plaque", material=kit.mat("shelf_a_plaque_text", "#ffffff", 0.6, image_path=TEX + "plaque_text.png", alpha=True))

    # ---- right of the plaque: supplements, hair clay, wipes and lotion ---------
    white = kit.mat("shelf_a_hdpe", "#f1f0eb", 0.42)
    r = 0.047
    container(kit, "shelf_a_tub", placer(-0.618, 0.105, z0, 0.0), -0.18,
              [(0.0, 0.002), (r - 0.008, 0.002), (r - 0.006, 0.0), (r - 0.003, 0.0), (r - 0.0008, 0.0012), (r, 0.004), (r, 0.094), (r - 0.0006, 0.097),
               (r - 0.0025, 0.1), (r - 0.005, 0.1015), (r - 0.005, 0.105)],
              white, dict(z=0.1005, radius=r + 0.0012, height=0.0245, ribs=56, depth=0.0009, skirt=0.0008),
              kit.mat("shelf_a_tub_cap", "#14284f", 0.4), r + 0.0003, 0.082, 0.050, "label_tub.png")

    r = 0.030
    shoulder = [(r - 0.0002, 0.100), (r - 0.0014, 0.105), (r - 0.0038, 0.1095), (r - 0.0066, 0.113), (r - 0.0082, 0.1155), (r - 0.0082, 0.122)]
    container(kit, "shelf_a_gummy", placer(-0.527, 0.125, z0, 0.0), 0.12,
              [(0.0, 0.0025), (r - 0.007, 0.0025), (r - 0.005, 0.0), (r - 0.003, 0.0), (r - 0.0008, 0.001), (r, 0.0035), (r, 0.013), (r - 0.0008, 0.0142),
               (r - 0.0008, 0.0945), (r, 0.0957)] + shoulder,
              kit.mat("shelf_a_gummy_body", "#e7781b", 0.28, coat=0.3), dict(z=0.117, radius=r - 0.0062, height=0.024, ribs=44, depth=0.0008),
              white, r - 0.0005, 0.078, 0.0545, "label_gummies.png")

    r = 0.024
    container(kit, "shelf_a_multi", placer(-0.550, 0.020, z0, 0.0), -0.3,
              [(0.0, 0.002), (r - 0.006, 0.002), (r - 0.004, 0.0), (r - 0.002, 0.0), (r, 0.002), (r, 0.047), (r - 0.001, 0.0495), (r - 0.003, 0.051), (r - 0.003, 0.054)],
              white, dict(z=0.0505, radius=r + 0.0006, height=0.016, ribs=36, depth=0.0007),
              kit.mat("shelf_a_multi_cap", "#1d4a30", 0.42), r + 0.0003, 0.036, 0.0265, "label_multi.png", steps=48)

    hair_clay(kit, placer(-0.493, 0.045, z0, 0.0))
    wipes(kit, placer(-0.607, 0.228, z0, 0.0))
    lotion(kit, placer(-0.511, 0.240, z0, -0.35), -0.35)

    # ---- behind the plaque: towels, dark so the etched wording reads --------
    towels(kit, placer(-0.779, 0.221, z0, 0.0))

    # ---- left of the plaque: the fragrances ---------------------------------
    # Two paperbacks make a step, so the back row of bottles shows over the front row.
    book(kit, "shelf_a_book_b", placer(-1.012, 0.115, z0, 0.03), 0.03, (0.21, 0.14, 0.026), "#b5432f", "book_spine_bottom.png")
    book(kit, "shelf_a_book_t", placer(-1.016, 0.111, z0 + 0.026, -0.05), -0.05, (0.197, 0.127, 0.018), "#20465c", "book_spine_top.png", "book_cover_top.png")
    colognes(kit, z0, 0.0446)      # the books' height, plus the cover print lying on the top one
    fabric_box(kit, placer(-1.017, 0.240, z0, 0.0), 0.0)

    # A white ceramic diffuser: a rounded cone with a mist hole, on a wood-tone foot.
    at = placer(-1.180, 0.085, z0, 0.0)
    profile = [(0.0, 0.006), (0.040, 0.006)]
    n = 18
    for i in range(n + 1):
        t = i / n
        radius = 0.0455 * (1 - 0.70 * t ** 1.55) + 0.003 * math.sin(math.pi * min(t * 3.0, 1.0))   # a teardrop: full low down, drawn in to a spout
        profile.append((radius, 0.008 + 0.098 * t))
    profile += [(0.0125, 0.1078), (0.0105, 0.1085), (0.0085, 0.1078), (0.0075, 0.100), (0.0, 0.100)]
    body = kit.lathe("shelf_a_diffuser", profile, steps=56, location=at(), cap=False)
    kit.add(body, material=kit.mat("shelf_a_ceramic", "#f3f1ec", 0.35), smooth=50)
    foot = kit.lathe("shelf_a_diffuser_foot", [(0.0, 0.0), (0.041, 0.0), (0.043, 0.0015), (0.043, 0.0065), (0.041, 0.008), (0.0, 0.008)], steps=56, location=at(), cap=False)
    kit.add(foot, material=kit.mat("shelf_a_diffuser_foot", "#b58a5a", 0.6), smooth=40)
    hole = kit.lathe("shelf_a_diffuser_hole", [(0.0, 0.0), (0.0078, 0.0)], steps=16, location=at(z=0.1035), cap=False)
    kit.add(hole, material=kit.mat("shelf_a_dark", "#1a1a1a", 0.8))

    body_spray(kit, placer(-1.162, 0.245, z0, 0.0))
    lint_roller(kit, placer(-1.212, 0.240, z0, 0.0))

    # ---- the far left, outside the opening view -----------------------------
    caddy(kit, placer(-1.3225, 0.215, z0, 0.03), 0.03)

    # A round desk clock on two feet, facing the viewer.
    rz = 0.2
    cr = 0.047
    at = placer(-1.290, 0.090, z0, rz)
    face_z = 0.030      # depth of the face from the clock's back
    case = kit.lathe("shelf_a_clock_case", [(0.0, 0.0), (cr - 0.008, 0.0), (cr - 0.003, 0.002), (cr, 0.006), (cr, 0.032), (cr - 0.001, 0.0345), (cr - 0.003, 0.0355),
                                            (cr - 0.005, 0.0345), (cr - 0.0055, face_z), (0.0, face_z)],
                     steps=64, location=at(y=0.018, z=cr + 0.003), rotation=(math.pi / 2, 0, rz))
    kit.add(case, material=kit.mat("shelf_a_clock_case", "#6f978c", 0.45), smooth=40)
    face = kit.quad("shelf_a_clock_face", 2 * (cr - 0.0056), 2 * (cr - 0.0056), at(y=0.018 - face_z - 0.0003, z=cr + 0.003), (0, 0, rz))
    kit.add(face, material=kit.mat("shelf_a_clock_face", "#ffffff", 0.55, image_path=TEX + "clock_face.png", alpha=True))
    for side in (-1, 1):
        foot = kit.lathe(f"shelf_a_clock_foot_{'l' if side < 0 else 'r'}", [(0.0, 0.0), (0.0042, 0.0), (0.0048, 0.001), (0.0036, 0.016), (0.0, 0.016)], steps=16,
                         location=at(x=side * 0.034, y=0.0, z=0.002), rotation=(0, -side * 0.5, rz), cap=False)
        kit.add(foot, material=kit.mat("shelf_a_clock_case", "#6f978c", 0.45), smooth=40)
    knob = kit.lathe("shelf_a_clock_knob", [(0.0, 0.0), (0.006, 0.0), (0.006, 0.004), (0.005, 0.005), (0.0, 0.005)], steps=16,
                     location=at(y=0.018, z=2 * cr + 0.0025), rotation=(0, 0, rz), cap=False)
    kit.add(knob, material=kit.mat("shelf_a_clock_knob", "#c9c6bd", 0.3), smooth=40)

    charger(kit, placer(-1.345, -0.003, z0, 0.0), (-1.275, 0.005, z0))
    deodorant(kit, placer(-1.385, 0.060, z0, -0.12), -0.12)
    sticky_notes(kit, placer(-1.475, 0.021, z0, 0.1), 0.1)
    mug_of_pens(kit, placer(-1.487, 0.115, z0, 0.0))

    # A box of granola bars standing against the back.
    rz = 0.06
    at = placer(-1.478, 0.248, z0, rz)
    carton = kit.box("shelf_a_bars", (0.150, 0.052, 0.198), at(z=0.099), (0, 0, rz))
    kit.add(carton, material=kit.mat("shelf_a_bars", "#3f7d3a", 0.55), bevel=0.0008, bevel_segments=1)
    printed(kit, kit.quad("shelf_a_bars_front", 0.1475, 0.1965, at(y=-0.026 - 0.0003, z=0.099), (0, 0, rz)), "bars")

    tissue_box(kit, placer(-1.652, 0.085, z0, 0.04), 0.04)
    for i, (x, y, level, turn) in enumerate(((-1.716, 0.230, 0, 0.3), (-1.717, 0.231, 1, -0.5), (-1.613, 0.235, 0, -0.2), (-1.612, 0.233, 1, 0.45))):
        noodle_cup(kit, f"shelf_a_noodles_{i}", placer(x, y, z0 + level * 0.1032, 0.0), turn)
