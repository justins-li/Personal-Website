"""
The water bottle on the right of the desk: a 24 oz insulated stainless-steel
bottle in an all-black colourway, with the club's logo in silver on its front.
Spot "bottle".

The shape is the one everybody knows from the lecture hall:
  - a straight powder-coated body, 79 mm across, with a slightly narrower
    band at the base (for cup holders) and a small rounded shoulder;
  - a two-part lid 63 mm tall: a collar band the width of the body, and on it
    a dome that is round-shouldered at the back and cut away at the front;
  - in that cut-away, the flip cover over the spout: a tall rounded block
    hinged near the middle of the lid, its top sloping up toward the front;
  - the carry loop, folded down: a band that hangs from the hinge, runs
    diagonally down both sides of the cover and hooks over the push button
    at the front, which is how it locks;
  - the square grey push button on the front of the dome, under the loop.

Unbranded on purpose: no maker's wordmark anywhere. The only mark is the club
decal (blender/textures/bottle_hdag_silver.png, drawn by tools/make_bottle.py).

Measurements are metres. Lid parts are written in "lid space": the origin on
the bottle's axis at the top of the body, the button toward -Y.
"""
import math

import bmesh
from mathutils import Matrix

X, Y = 0.372, 0.12        # the bottle's axis on the desk
TURN = 0.10              # the logo is turned a touch about Z; it faces the viewer
LID_TURN = 0.62          # the lid screws on wherever it lands: the button faces the viewer's right-front

R = 0.0396               # body radius (3.12 in across)
BODY_H = 0.2083          # body height; with the lid the bottle is 0.2713 (10.68 in)
BASE_R = R - 0.0011      # the narrower band at the base
LOGO_W = 0.045           # the decal's width along the curve
LOGO_ASPECT = 746 / 768  # height / width of bottle_hdag_silver.png
LOGO_Z = 0.132           # its middle: upper-middle of the body

# ---- lid ----------------------------------------------------------------------
COLLAR_TOP = 0.0126
DOME_R = R - 0.0008
SHOULDER_Z = 0.0310      # where the dome's back starts to curve in
SHOULDER_A, SHOULDER_B = 0.0240, 0.0232     # the shoulder's quarter-ellipse: inward, upward
DOME_TOP_R = 0.0100      # the dome's surface stops here; the rest is under the cover

# The flip cover's outline seen from above: a rounded block (superellipse), set toward the front.
COVER_YC, COVER_A, COVER_B, COVER_N = -0.0105, 0.0262, 0.0233, 2.4
COVER_TOP = 0.0630       # height of its top at the front edge; it slopes down toward the hinge
HINGE_Y = 0.0020         # the loop's pivots and the hinge pin sit about here

# The carry loop, folded down around the cover.
LOOP_T = 0.0042          # thickness
LOOP_GAP = 0.0005        # between loop and cover


def loft(kit, name, rings, location=(0, 0, 0), rotation=(0, 0, 0), closed=True, cap0=True, cap1=True):
    """Skin a list of rings (each a list of (x, y, z), same count). `closed` joins each ring's ends."""
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    span = n if closed else n - 1
    for k in range(len(vr) - 1):
        for i in range(span):
            j = (i + 1) % n
            face = bm.faces.new([vr[k][i], vr[k][j], vr[k + 1][j], vr[k + 1][i]])
            us = (i / span, (i + 1) / span, (i + 1) / span, i / span)
            vs = (k, k, k + 1, k + 1)
            for loop, u, v in zip(face.loops, us, vs):
                loop[uv].uv = (u, v / (len(vr) - 1))
    for ring, on in ((vr[0], cap0), (vr[-1], cap1)):
        if on and closed:
            face = bm.faces.new(ring)
            for loop in face.loops:
                loop[uv].uv = (0.5, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm, location, rotation)


def arc(cx, cz, rx, rz, a0, a1, n):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def interp(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / ((x1 - x0) or 1.0)
    return ys[-1]


def spow(v, e):
    return math.copysign(abs(v) ** e, v)


def oval(phi, grow=0.0):
    """Point and outward normal of the cover's outline (grown by `grow`) at parameter `phi` (-90 degrees = front)."""
    a, b, e = COVER_A + grow, COVER_B + grow, 2.0 / COVER_N
    c, s = math.cos(phi), math.sin(phi)
    x, y = a * spow(c, e), b * spow(s, e)
    nx, ny = spow(c, 2.0 - e) / a, spow(s, 2.0 - e) / b
    length = math.hypot(nx, ny) or 1.0
    return (x, COVER_YC + y), (nx / length, ny / length)


def cover_top(y):
    """Height of the cover's top: a gentle slope up to the front, falling faster behind the hinge."""
    front = COVER_YC - COVER_B
    return COVER_TOP - 0.10 * (y - front) - 18.0 * max(0.0, y + 0.004) ** 2


def from_front(x, y):
    """Angle about the axis, 0 at the front (-Y), pi at the back."""
    return math.atan2(abs(x), -y)


def build(kit):
    here = (X, Y, 0.0)
    rot = (0, 0, TURN)
    lid_rot = (0, 0, TURN + LID_TURN)
    z0 = BODY_H                                   # lid space starts here

    powder = kit.mat("bottle_powder", "#19191b", 0.55)
    collar_m = kit.mat("bottle_collar", "#101012", 0.30)
    dome_m = kit.mat("bottle_dome", "#242427", 0.50)
    cover_m = kit.mat("bottle_cover", "#1b1b1e", 0.42)
    loop_m = kit.mat("bottle_loop", "#303034", 0.60)
    button_m = kit.mat("bottle_button", "#676b6f", 0.40)
    recess_m = kit.mat("bottle_recess", "#0a0a0b", 0.50)
    pin_m = kit.mat("bottle_pin", "#505357", 0.35)

    # ---- body: recessed foot, rounded bottom edge, narrower base band, straight wall, small shoulder
    profile = [(0.0, 0.0014), (0.0290, 0.0014), (0.0302, 0.0)]
    profile += arc(BASE_R - 0.0060, 0.0060, 0.0060, 0.0060, -90, 0, 5)
    profile += [(BASE_R + (R - BASE_R) * smooth(i / 6), 0.030 + 0.022 * i / 6) for i in range(7)]
    profile += arc(R - 0.0034, BODY_H - 0.0034, 0.0034, 0.0034, 0, 80, 4)
    profile += [(R - 0.0060, BODY_H)]
    body = kit.lathe("bottle_body", profile, steps=64, location=here, rotation=rot)
    kit.add(body, spot="bottle", material=powder, smooth=40)

    # ---- lid collar: a band the width of the body, over a thin neck
    collar = kit.lathe("bottle_collar", [
        (R - 0.0030, z0 - 0.0006), (R - 0.0030, z0 + 0.0012), (R - 0.0009, z0 + 0.0012), (R - 0.0002, z0 + 0.0016),
        (R, z0 + 0.0024), (R, z0 + COLLAR_TOP - 0.0012), (R - 0.0003, z0 + COLLAR_TOP - 0.0004), (R - 0.0010, z0 + COLLAR_TOP),
        (R - 0.0040, z0 + COLLAR_TOP),
    ], steps=64, location=here, rotation=lid_rot, cap=False)
    kit.add(collar, spot="bottle", material=collar_m, smooth=40)

    # ---- the loop's path: around the cover's front, from one pivot to the other
    grow = LOOP_GAP + LOOP_T / 2
    pivot = math.asin(((HINGE_Y - COVER_YC) / (COVER_B + grow)) ** (COVER_N / 2.0))   # the outline parameter at y = HINGE_Y
    span = math.pi / 2 + pivot
    front_y = COVER_YC - COVER_B - grow

    def loop_at(phi):
        """Centre, outward normal, top height and height of the band at outline parameter `phi`."""
        (px, py), nrm = oval(phi, grow)
        u = min(max((py - front_y) / (HINGE_Y - front_y), 0.0), 1.0)     # 0 at the front, 1 at a pivot
        top = 0.0415 + 0.26 * (py - front_y)
        tall = 0.0150 - 0.0090 * u                            # a wedge: deep at the front where it hooks the button
        return (px, py), nrm, top, tall

    # Where the band's lower edge is, by angle about the axis: the dome is cut away just under it.
    table = []
    for i in range(49):
        (px, py), _, top, tall = loop_at(-math.pi / 2 + span * i / 48)
        table.append((from_front(px, py), top - tall))
    angles, bottoms = [t[0] for t in table], [t[1] for t in table]

    def rim(theta):
        """Height at which the dome's wall stops, `theta` from the front."""
        if theta <= angles[-1]:
            return interp(theta, angles, bottoms) - 0.0006
        return bottoms[-1] - 0.0006 + 0.016 * smooth((theta - angles[-1]) / 0.5)

    # ---- dome: vertical wall, a big round shoulder at the back, cut away under the loop
    wall = [(DOME_R, COLLAR_TOP - 0.0012), (DOME_R, SHOULDER_Z)]
    wall += arc(DOME_R - SHOULDER_A, SHOULDER_Z, SHOULDER_A, SHOULDER_B, 0, 90, 10)[1:]
    wall = [p for p in wall if p[0] > DOME_TOP_R] + [(DOME_TOP_R, SHOULDER_Z + SHOULDER_B + 0.0004)]
    steps, rows = 64, 12
    columns = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        cut = rim(from_front(math.cos(a), math.sin(a)))
        pts = [wall[0]]
        for p, q in zip(wall, wall[1:]):
            if q[1] > cut:                                    # the wall only ever rises
                t = (cut - p[1]) / ((q[1] - p[1]) or 1.0)
                pts.append((p[0] + (q[0] - p[0]) * t, cut))
                break
            pts.append(q)
        lengths = [0.0]
        for p, q in zip(pts, pts[1:]):
            lengths.append(lengths[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        column = [(interp(lengths[-1] * k / (rows - 1), lengths, [p[0] for p in pts]),
                   interp(lengths[-1] * k / (rows - 1), lengths, [p[1] for p in pts])) for k in range(rows)]
        # The ledge the loop rests on, then down out of sight under the cover.
        r_top, z_top = column[-1]
        column += [(r_top * 0.55, z_top), (0.0030, 0.0400)]
        columns.append([(r * math.cos(a), r * math.sin(a), z0 + z) for r, z in column])
    dome = loft(kit, "bottle_dome", [[col[k] for col in columns] for k in range(rows + 2)], here, lid_rot, cap0=False)
    kit.add(dome, spot="bottle", material=dome_m, smooth=38)

    # ---- flip cover: the outline pulled up to a sloping top with a rounded edge
    count = 44
    lean = 0.0024                                             # the walls lean in a little toward the top
    shape = [(0.0, -1.0), (0.0, -0.0230), (lean, -0.0030), (lean + 0.0004, -0.0017), (lean + 0.0012, -0.0007),
             (lean + 0.0028, 0.0), (lean + 0.0110, 0.0)]         # (inset, below the top)
    rings = []
    for inset, drop in shape:
        ring = []
        for i in range(count):
            (px, py), _ = oval(2 * math.pi * i / count, -inset)
            if drop == -1.0:                                  # the skirt, hidden inside the dome
                z = min(rim(from_front(px, py)), SHOULDER_Z + SHOULDER_B) - 0.0040
            else:
                z = cover_top(py) + drop
            ring.append((px, py, z0 + z))
        rings.append(ring)
    cover = loft(kit, "bottle_cover", rings, here, lid_rot, cap0=False)
    kit.add(cover, spot="bottle", material=cover_m, smooth=38)

    # ---- hinge pin: its two ends show as dots on the cover's sides
    half = COVER_A * (1.0 - abs((HINGE_Y - COVER_YC) / COVER_B) ** COVER_N) ** (1.0 / COVER_N) - lean * 0.9 + 0.0005
    pin_z = cover_top(HINGE_Y) - 0.0048
    pin = bmesh.new()
    bmesh.ops.create_cone(pin, cap_ends=True, segments=12, radius1=0.0014, radius2=0.0014, depth=2 * half)
    bmesh.ops.rotate(pin, verts=pin.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
    bmesh.ops.translate(pin, verts=pin.verts, vec=(0, HINGE_Y, z0 + pin_z))
    pin_o = kit.obj_from_bmesh("bottle_pin", pin, here, lid_rot)
    kit.add(pin_o, spot="bottle", material=pin_m, smooth=40)

    # ---- carry loop: a band swept along its path, deep at the front, slim at the pivots
    samples = 40
    half_t = LOOP_T / 2
    rings = []
    for k in range(samples + 1):
        phi = pivot - (math.pi + 2 * pivot) * k / samples     # right pivot -> front -> left pivot
        (px, py), (nx, ny), top, tall = loop_at(phi)
        hh = tall / 2
        c = min(0.0013, hh * 0.45)
        zc = top - hh
        section = [(half_t, -hh + c), (half_t, hh - c), (half_t - c, hh), (-half_t + c, hh),
                   (-half_t, hh - c), (-half_t, -hh + c), (-half_t + c, -hh), (half_t - c, -hh)]
        ring = [(px + nx * dr, py + ny * dr, z0 + zc + dz) for dr, dz in section]
        if k in (0, samples):                                 # round the two ends off behind the pivots
            back = 0.0020
            mid = (px, py + back, z0 + zc + 0.26 * back)
            nose = [(mid[0] + nx * dr * 0.5, mid[1] + ny * dr * 0.5, mid[2] + dz * 0.5) for dr, dz in section]
            rings += [nose, ring] if k == 0 else [ring, nose]
        else:
            rings.append(ring)
    loop = loft(kit, "bottle_loop", rings, here, lid_rot)
    kit.add(loop, spot="bottle", material=loop_m, smooth=50)

    # ---- push button: a square grey key in a dark recess on the dome's front, its top under the loop
    b_top = rim(0.0) + 0.0003
    recess = kit.box("bottle_recess", (0.0186, 0.0030, 0.0122), (0, -DOME_R + 0.0009, z0 + b_top - 0.0061))
    button = kit.box("bottle_button", (0.0150, 0.0040, 0.0096), (0, -DOME_R + 0.0005, z0 + b_top - 0.0052))
    for obj, m, bevel in ((recess, recess_m, 0.0010), (button, button_m, 0.0013)):
        # Built in lid space, then turned with the lid and moved to the bottle's place.
        obj.data.transform(Matrix.Translation(obj.location))
        obj.location, obj.rotation_euler = here, lid_rot
        kit.add(obj, spot="bottle", material=m, bevel=bevel, bevel_segments=2, smooth=40)

    # ---- the club's logo in silver, wrapped on the front of the body
    decal = kit.wrap_patch("bottle_decal", R + 0.0003, LOGO_W, LOGO_W * LOGO_ASPECT, (X, Y, LOGO_Z), facing=TURN, steps=16)
    kit.add(decal, spot="bottle", smooth=60,
            material=kit.mat("bottle_decal_silver", "#ffffff", 0.32, image_path="blender/textures/bottle_hdag_silver.png", alpha=True))

    # Put every part's turn into its mesh, so each bounding box is the part's true extent.
    for obj in (body, collar, dome, cover, pin_o, loop, recess, button, decal):
        obj.data.transform(Matrix.Rotation(obj.rotation_euler.z, 4, "Z"))
        obj.rotation_euler = (0, 0, 0)
