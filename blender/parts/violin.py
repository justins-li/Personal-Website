"""
The violin case on the bookshelf's lower shelf: a black half-moon case standing
on its long straight edge, wide (body) end on the left, scroll end on the right.

Everything is modelled in the case's own frame (x along its length, z up from
the edge it stands on, y = 0 the middle of its thickness, the viewer at -y) and
then moved into the room.
"""
import math

import bmesh
from mathutils import Matrix, Vector

LENGTH = 0.79
H_BODY = 0.238        # height at the wide end
H_SCROLL = 0.112      # height at the narrow end
THICK = 0.12
EDGE_R = 0.013        # rounding where the faces meet the sides
FOOT = 0.005
ZIP_Y = -0.018        # the zip sits nearer the lid (front) than the back
CENTRE = (-1.345, 0.10)   # far left: the website's opening view shows only the scroll end


# ---- outline helpers ----------------------------------------------------------
def fillet_outline(corners, seg=math.radians(6), maxlen=0.011):
    """A closed polygon of (x, z, radius) corners, counter-clockwise, with every corner rounded."""
    pts = []
    n = len(corners)
    for i in range(n):
        p0 = Vector(corners[i - 1][:2])
        p = Vector(corners[i][:2])
        p1 = Vector(corners[(i + 1) % n][:2])
        r = corners[i][2]
        d0 = (p - p0).normalized()
        d1 = (p1 - p).normalized()
        turn = math.atan2(d0.x * d1.y - d0.y * d1.x, d0.dot(d1))
        a = p - d0 * r * math.tan(abs(turn) / 2)
        side = 1 if turn > 0 else -1
        c = a + Vector((-d0.y, d0.x)) * r * side
        steps = max(2, int(abs(turn) / seg) + 1, int(abs(turn) * r / maxlen) + 1)
        start = math.atan2(a.y - c.y, a.x - c.x)
        for k in range(steps + 1):
            ang = start + turn * k / steps
            pts.append(Vector((c.x + r * math.cos(ang), c.y + r * math.sin(ang))))
    out = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        out.append(p)
        m = int((q - p).length / maxlen)
        for k in range(1, m + 1):
            out.append(p.lerp(q, k / (m + 1)))
    return out


def normals(outline):
    """Outward normals of a counter-clockwise outline."""
    n = len(outline)
    res = []
    for i in range(n):
        e0 = outline[i] - outline[i - 1]
        e1 = outline[(i + 1) % n] - outline[i]
        v = Vector((e0.y, -e0.x)).normalized() + Vector((e1.y, -e1.x)).normalized()
        res.append(v.normalized())
    return res


def inset(outline, d):
    return [p - n * d for p, n in zip(outline, normals(outline))]


def shell(kit, name, outline, rings, cap_back=True, cap_front=True):
    """Loft an outline through `rings` of (y, inset), back to front, and cap the ends."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    loops = []
    for y, d in rings:
        loops.append([bm.verts.new((p.x, y, p.y)) for p in inset(outline, d)])
    n = len(outline)
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    if cap_back:
        bm.faces.new(loops[0])
    if cap_front:
        bm.faces.new(list(reversed(loops[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def sweep(kit, name, path, section, closed=True, y=0.0):
    """
    Sweep a closed `section` of (across, out) points along a path of (x, z)
    points. 'across' is the case's thickness direction, 'out' the path's
    outward normal in the x-z plane.
    """
    bm = bmesh.new()
    kit.uv_layer(bm)
    n = len(path)
    nrm = []
    for i in range(n):
        a = path[i - 1] if (closed or i > 0) else path[i]
        b = path[(i + 1) % n] if (closed or i < n - 1) else path[i]
        t = (b - a).normalized()
        nrm.append(Vector((t.y, -t.x)))
    loops = [[bm.verts.new((p.x + nv.x * w, y + u, p.y + nv.y * w)) for u, w in section] for p, nv in zip(path, nrm)]
    m = len(section)
    for i in range(n if closed else n - 1):
        a, b = loops[i], loops[(i + 1) % n]
        for k in range(m):
            l = (k + 1) % m
            bm.faces.new([a[k], a[l], b[l], b[k]])
    if not closed:
        bm.faces.new(loops[0])
        bm.faces.new(list(reversed(loops[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def circle(r, steps=8):
    return [(r * math.cos(2 * math.pi * i / steps), r * math.sin(2 * math.pi * i / steps)) for i in range(steps)]


def rounded_rect(w, h, r, steps=3):
    """A rounded rectangle section, (across, out), centred on the origin."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(steps + 1):
            a = math.radians(a0 + 90 * k / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def top_at(outline, x):
    """The point on the outline's upper edge above `x`, with the tangent (toward +x) and outward normal there."""
    n = len(outline)
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        if min(a.y, b.y) > 0.07 and min(a.x, b.x) <= x <= max(a.x, b.x) and abs(a.x - b.x) > 1e-9:
            p = a.lerp(b, (x - a.x) / (b.x - a.x))
            t = (b - a).normalized()
            if t.x < 0:
                t = -t
            return p, t, Vector((-t.y, t.x))
    raise ValueError(x)


def frame(p, t, nrm, y=0.0):
    """Matrix taking local (x along the edge, y thickness, z out of the edge) to the case's frame at p."""
    m = Matrix.Identity(4)
    m.col[0][:3] = (t.x, 0, t.y)
    m.col[1][:3] = (0, 1, 0)
    m.col[2][:3] = (nrm.x, 0, nrm.y)
    m.col[3][:3] = (p.x, y, p.y)
    return m


def build(kit):
    L, T = LENGTH, THICK
    fabric = kit.mat("violin_cordura", "#141517", 0.82, sheen=0.35)
    pocket_m = kit.mat("violin_pocket", "#18191c", 0.78, sheen=0.3)
    piping_m = kit.mat("violin_piping", "#08080a", 0.42)
    tape_m = kit.mat("violin_zip_tape", "#0b0b0d", 0.6)
    teeth_m = kit.mat("violin_zip_teeth", "#55585e", 0.35)
    steel = kit.mat("violin_steel", "#b9bcc2", 0.24)
    leather = kit.mat("violin_leather", "#0d0d0e", 0.5)
    rubber = kit.mat("violin_rubber", "#1c1c1d", 0.9)

    parts = []

    def reg(obj, material, smooth=40, bevel=None):
        kit.add(obj, group="objects", spot="violin", material=material, smooth=smooth, bevel=bevel)
        parts.append(obj)
        return obj

    outline = fillet_outline([
        (-L / 2, 0.0, 0.055),
        (L / 2, 0.0, 0.04),
        (L / 2, H_SCROLL, 0.052),
        (-0.14, H_BODY, 0.85),
        (-L / 2, H_BODY, 0.09),
    ])

    # ---- body: two rounded edges, flat faces --------------------------------
    R = EDGE_R
    rings = []
    arc = 6
    for k in range(arc + 1):                       # back edge
        a = math.pi / 2 * k / arc
        rings.append((T / 2 - R + R * math.cos(a), R * (1 - math.sin(a))))
    # a shallow groove where the lid meets the base, under the zip
    rings += [(ZIP_Y + 0.007, 0.0), (ZIP_Y + 0.0055, 0.0012), (ZIP_Y - 0.0055, 0.0012), (ZIP_Y - 0.007, 0.0)]
    for k in range(arc + 1):                       # front edge
        a = math.pi / 2 * k / arc
        rings.append((-(T / 2 - R) - R * math.sin(a), R * (1 - math.cos(a))))
    reg(shell(kit, "violin_body", outline, rings), fabric, smooth=35)

    # ---- piping along both edges ---------------------------------------------
    for tag, sy in (("front", -1), ("back", 1)):
        k = R * (1 - math.sqrt(0.5))
        path = inset(outline, k - 0.0012)
        reg(sweep(kit, f"violin_piping_{tag}", path, circle(0.0026, 6), y=sy * (T / 2 - k + 0.0012)), piping_m, smooth=60)

    # ---- zip around the perimeter: tape in the groove, teeth down its middle --
    tape = [(-0.0052, -0.0006), (0.0052, -0.0006), (0.0052, 0.0003), (-0.0052, 0.0003)]
    reg(sweep(kit, "violin_zip_tape", inset(outline, 0.0012), tape, y=ZIP_Y), tape_m, smooth=None)
    teeth = [(-0.0017, 0.0), (0.0017, 0.0), (0.0017, 0.0011), (-0.0017, 0.0011)]
    reg(sweep(kit, "violin_zip_teeth", inset(outline, 0.0010), teeth, y=ZIP_Y), teeth_m, smooth=None)

    # ---- zip pulls: two sliders meeting near the handle ------------------------
    for i, (x, turn) in enumerate(((0.128, 1), (0.152, -1))):
        p, t, nv = top_at(outline, x)
        m = frame(p, t, nv, ZIP_Y)
        slider = kit.box(f"violin_slider_{i}", (0.011, 0.008, 0.0036), (0, 0, 0.0014))
        slider.data.transform(m)
        reg(slider, steel, smooth=None, bevel=0.0008)
        # the pull tab lies along the zip, then a cord loop
        tab = kit.box(f"violin_pull_{i}", (0.02, 0.0055, 0.0014), (turn * 0.014, -0.0005, 0.0035), rotation=(0, turn * -0.09, 0))
        tab.data.transform(m @ tab.matrix_basis)
        tab.matrix_basis = Matrix.Identity(4)
        reg(tab, steel, smooth=None, bevel=0.0005)
        cord = sweep(kit, f"violin_pull_cord_{i}", [Vector((turn * s, 0.0)) for s in (0.022, 0.03, 0.04, 0.05)],
                     rounded_rect(0.0065, 0.0032, 0.0014, 2), closed=False)
        cord.data.transform(m @ Matrix.Translation((0, -0.0005, 0.0032)))
        reg(cord, leather, smooth=50)

    # ---- handle on the upper edge ---------------------------------------------
    hx = 0.02
    p, t, nv = top_at(outline, hx)
    m = frame(p, t, nv, 0.012)
    half, rise = 0.062, 0.03
    path = []
    steps = 22
    for k in range(steps + 1):
        a = math.pi * k / steps
        c, s = math.cos(a), math.sin(a)
        # a flattened arch: a superellipse, fuller than a half circle
        path.append(Vector((-half * math.copysign(abs(c) ** 0.55, c), rise * s ** 0.5)))
    handle = sweep(kit, "violin_handle", list(reversed(path)), rounded_rect(0.024, 0.0085, 0.0038, 3), closed=False)
    handle.data.transform(m)
    reg(handle, leather, smooth=50)
    # stitching line suggested by a slim raised welt along the grip
    welt = sweep(kit, "violin_handle_welt", [q + Vector((0, 0.0)) for q in reversed(path[4:-4])],
                 [(-0.0085, 0.0042), (0.0085, 0.0042), (0.0085, 0.0052), (-0.0085, 0.0052)], closed=False)
    welt.data.transform(m)
    reg(welt, piping_m, smooth=None)
    for i, sx in enumerate((-1, 1)):
        # steel loop the strap end passes through, on a stitched leather tab
        tabm = m @ Matrix.Translation((sx * half, 0, 0))
        base = kit.box(f"violin_handle_tab_{i}", (0.034, 0.034, 0.003), (sx * 0.004, 0, 0.001))
        base.data.transform(tabm)
        reg(base, leather, smooth=None, bevel=0.0012)
        loop = fillet_outline([(-0.0075, 0.0, 0.002), (0.0075, 0.0, 0.002), (0.0075, 0.011, 0.002), (-0.0075, 0.011, 0.002)], maxlen=0.02)
        ring = sweep(kit, f"violin_handle_loop_{i}", loop, circle(0.0014, 6))
        # the loop stands across the case: turn its plane to face along the edge
        ring.data.transform(tabm @ Matrix.Translation((0, 0, 0.0005)) @ Matrix.Scale(1.9, 4, (1, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
        reg(ring, steel, smooth=60)

    # ---- D-rings for a shoulder strap -------------------------------------------
    d_path = fillet_outline([(-0.011, 0.0, 0.0025), (0.011, 0.0, 0.0025), (0.011, 0.017, 0.0085), (-0.011, 0.017, 0.0085)], maxlen=0.02)
    for i, x in enumerate((-0.275, 0.3)):
        p, t, nv = top_at(outline, x)
        m = frame(p, t, nv, 0.02)
        ring = sweep(kit, f"violin_dring_{i}", d_path, circle(0.0016, 6))
        ring.data.transform(m @ Matrix.Translation((0, 0, 0.0035)) @ Matrix.Rotation(math.radians(-14 if i == 0 else 12), 4, "Y"))
        reg(ring, steel, smooth=60)
        tab = kit.box(f"violin_dring_tab_{i}", (0.03, 0.02, 0.0075), (0, 0, 0.0022))
        tab.data.transform(m)
        reg(tab, leather, smooth=None, bevel=0.002)

    # ---- music pocket on the lid, following the taper ---------------------------
    slope = (H_SCROLL - H_BODY) / (L / 2 + 0.14)
    px0, px1, pz0 = -0.165, 0.285, 0.034
    ztop = lambda x: H_BODY + slope * (x + 0.14) - 0.036
    pocket = fillet_outline([
        (px0, pz0, 0.012), (px1, pz0, 0.012), (px1, ztop(px1), 0.012), (px0, ztop(px0), 0.012),
    ], maxlen=0.02)
    yf = -T / 2
    pr, ph = 0.003, 0.0045
    prings = [(yf + 0.001, -0.0005), (yf - (ph - pr), 0.0)]
    for k in range(1, 4):
        a = math.pi / 2 * k / 3
        prings.append((yf - (ph - pr) - pr * math.sin(a), pr * (1 - math.cos(a))))
    reg(shell(kit, "violin_pocket", pocket, prings, cap_back=False), pocket_m, smooth=40)
    # pocket zip just under its top edge
    a = Vector((px0 + 0.022, ztop(px0 + 0.022) - 0.016))
    b = Vector((px1 - 0.022, ztop(px1 - 0.022) - 0.016))
    d = (b - a).normalized()
    ang = math.atan2(d.y, d.x)
    mid = (a + b) / 2
    zm = Matrix.Translation((mid.x, yf - ph, mid.y)) @ Matrix.Rotation(-ang, 4, "Y")
    length = (b - a).length
    ptape = kit.box("violin_pocket_zip_tape", (length, 0.0012, 0.011), (0, -0.0003, 0))
    ptape.data.transform(zm)
    reg(ptape, tape_m, smooth=None, bevel=0.0004)
    pteeth = kit.box("violin_pocket_zip_teeth", (length - 0.006, 0.0012, 0.0034), (0, -0.0012, 0))
    pteeth.data.transform(zm)
    reg(pteeth, teeth_m, smooth=None)
    pslide = kit.box("violin_pocket_slider", (0.011, 0.0034, 0.0078), (length / 2 - 0.012, -0.002, 0))
    pslide.data.transform(zm)
    reg(pslide, steel, smooth=None, bevel=0.0008)
    ppull = kit.box("violin_pocket_pull", (0.0055, 0.0014, 0.022), (length / 2 - 0.012, -0.0036, -0.014), rotation=(0, 0.25, 0))
    ppull.data.transform(zm @ ppull.matrix_basis)
    ppull.matrix_basis = Matrix.Identity(4)
    reg(ppull, steel, smooth=None, bevel=0.0005)

    # ---- rubber feet on the edge it stands on -----------------------------------
    for i, (x, y) in enumerate(((-0.27, -0.034), (-0.27, 0.034), (0.27, -0.034), (0.27, 0.034))):
        foot = kit.lathe(f"violin_foot_{i}", [(0, -FOOT), (0.0075, -FOOT), (0.0095, -FOOT + 0.0015), (0.0105, 0.001), (0, 0.001)],
                         steps=16, location=(x, y, 0))
        foot.data.transform(foot.matrix_basis)
        foot.matrix_basis = Matrix.Identity(4)
        reg(foot, rubber, smooth=50)

    # ---- the treble-clef sticker on the lid, at the scroll end (the end the opening view shows) ----
    sw = 0.04
    sticker = kit.quad("violin_sticker", sw, sw * 806 / 360)
    sticker.data.transform(Matrix.Translation((0.322, yf - 0.0003, 0.062)) @ Matrix.Rotation(math.radians(-6), 4, "Y"))
    kit.add(sticker, group="objects", spot="violin",
            material=kit.mat("violin_sticker", rough=0.5, image_path="public/stickers/music.png", alpha=True))
    parts.append(sticker)

    # ---- into the room: standing on the lower shelf ------------------------------
    place = Matrix.Translation((CENTRE[0], CENTRE[1], kit.SHELF["shelf_b"] + FOOT))
    for obj in parts:
        obj.data.transform(place)
        obj.data.update()
