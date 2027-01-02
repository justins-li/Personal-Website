"""
Swim gear on the bookshelf's lower shelf: a crimson silicone swim cap dropped
dome up, and a pair of low-profile racing goggles resting across its front
with their split strap thrown back over it. Spot "goggles".

The cap is a soft, slumped dome described by one height function (`cap_height`),
so everything that rests on it (the eye cups, the strap) is placed by asking
that function where the surface is. Unbranded: no maker's mark on anything.
"""
import math

import bmesh
from mathutils import Vector

SHELF_Z = -0.29
SPOT = "goggles"

# ---- the cap -----------------------------------------------------------------
CX, CY = -0.860, 0.055            # middle of the cap's footprint on the shelf
RX, RY_F, RY_B = 0.079, 0.070, 0.073   # half-width, and reach to the front and to the back
SQUARE = 2.5                      # footprint: 2 is an ellipse, more is squarer
H = 0.058                         # height of the crown
PA, PB = 2.4, 2.2                 # profile: flat on top, round shoulders, steep at the rim
LEAN_X, LEAN_Y = -0.07, 0.20      # the crown stands higher at the back left, so the top tips toward the viewer
BEAD_R = 0.0023                   # the rolled rim

# Soft folds pressed into the dome: (from, to, depth, half-width, raised lip),
# positions relative to the middle of the footprint.
CREASES = (
    ((0.014, 0.044), (0.066, -0.006), 0.0052, 0.0068, 0.0022),
    ((-0.064, 0.006), (-0.030, 0.052), 0.0040, 0.0064, 0.0016),
    ((0.026, -0.060), (0.064, -0.030), 0.0040, 0.0062, 0.0020),
    ((0.048, 0.016), (0.074, 0.030), 0.0030, 0.0060, 0.0014),
)

# ---- the goggles -------------------------------------------------------------
GOG_AT = (0.003, -0.054)          # where the nose bridge rests on the cap, relative to its middle
GOG_TILT = math.radians(38)       # the lenses look this far above the horizon
GOG_YAW = math.radians(8)         # and are turned a touch to one side
CUP_U = 0.0325                    # from the nose bridge to the middle of a lens
LENS_A, LENS_B = 0.0222, 0.0152   # half-width and half-height of a lens
GASKET = 0.0138                   # from the lens plane back to the face of the gasket
STRAP_W, STRAP_T = 0.0090, 0.0016


def footprint(theta):
    """Distance from the cap's middle to its rim, in the direction `theta`."""
    c, s = math.cos(theta), math.sin(theta)
    ry = RY_B if s >= 0 else RY_F
    r = (abs(c / RX) ** SQUARE + abs(s / ry) ** SQUARE) ** (-1 / SQUARE)
    # Soft silicone does not hold a clean outline: the rim wanders in and out a little.
    return r * (1.0 - 0.014 + 0.014 * math.sin(3 * theta + 0.6) * math.sin(2 * theta - 0.4) + 0.008 * math.sin(5 * theta + 1.9))


def turn_between(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def rim_lift(theta):
    """The rim does not lie flat all round: it waves up off the shelf in two places."""
    return (0.0050 * math.exp(-(turn_between(theta, -0.80) / 0.30) ** 2)
            + 0.0028 * math.exp(-(turn_between(theta, -2.05) / 0.22) ** 2)
            + 0.0025 * math.exp(-(turn_between(theta, 2.45) / 0.35) ** 2))


def folds(dx, dy):
    """How far the dome is pressed in (negative) or raised at a point, before fading toward the rim."""
    z = -0.0070 * math.exp(-((dx - 0.026) ** 2 + (dy - 0.016) ** 2) / (2 * 0.026 ** 2))   # the slump
    z -= 0.0050 * math.exp(-((dx + 0.052) ** 2 + (dy + 0.040) ** 2) / (2 * 0.016 ** 2))   # a shoulder that has sagged
    z -= 0.0035 * math.exp(-((dx - 0.004) ** 2 + (dy + 0.060) ** 2) / (2 * 0.015 ** 2))   # the front wall, pressed in below the goggles
    for (ax, ay), (bx, by), depth, sigma, lip in CREASES:
        ex, ey = bx - ax, by - ay
        length = math.hypot(ex, ey)
        k = ((dx - ax) * ex + (dy - ay) * ey) / (length * length)
        side = ((dx - ax) * ey - (dy - ay) * ex) / length
        kc = min(1.0, max(0.0, k))
        d = math.hypot(dx - ax - ex * kc, dy - ay - ey * kc)
        d = math.copysign(d, side)
        z += -depth * math.exp(-d * d / (2 * sigma * sigma)) + lip * math.exp(-(d - 2.1 * sigma) ** 2 / (2 * sigma * sigma))
    return z


def dome(dx, dy, theta, t):
    """Height above the shelf at `t` of the way from the middle (0) to the rim (1)."""
    lift = rim_lift(theta)
    if t >= 1.0:
        return lift
    p = (1.0 - t ** PA) ** (1.0 / PB)
    top = H * (1.0 + LEAN_X * dx / RX + LEAN_Y * dy / RY_B)
    z = lift + (top - lift) * p + folds(dx, dy) * (1.0 - t ** 6)
    return max(z, lift)


def cap_height(x, y):
    """Height of the cap above the shelf at a point in the room; 0 beside it."""
    dx, dy = x - CX, y - CY
    theta = math.atan2(dy, dx)
    t = math.hypot(dx, dy) / footprint(theta)
    if t >= 1.03:
        return 0.0
    if t >= 1.0:
        return rim_lift(theta) + 2 * BEAD_R
    z = dome(dx, dy, theta, t)
    if t > 0.965:
        z = max(z, rim_lift(theta) + 2 * BEAD_R)
    return z


def surface(x, y):
    return Vector((x, y, SHELF_Z + cap_height(x, y)))


def surface_normal(x, y, h=0.004):
    gx = (cap_height(x + h, y) - cap_height(x - h, y)) / (2 * h)
    gy = (cap_height(x, y + h) - cap_height(x, y - h)) / (2 * h)
    return Vector((-gx, -gy, 1.0)).normalized()


# ---- mesh helpers ------------------------------------------------------------
def skin(kit, name, rings, closed=True, loop=False, tip0=None, tip1=None, cap0=False, cap1=False, uv_of=None):
    """
    Skin a list of rings (each a list of points in the room, same count).
    `loop` joins the last ring back to the first (a closed tube, such as the
    cap's rim). `tip0` / `tip1` close an end with a fan to one point; `cap0` /
    `cap1` close it with a flat face. `uv_of(point)` gives a point's place in
    an image.
    """
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    span = n if closed else n - 1
    for a, b in list(zip(vr, vr[1:])) + ([(vr[-1], vr[0])] if loop else []):
        for i in range(span):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    for ring, tip in ((vr[0], tip0), (vr[-1], tip1)):
        if tip is not None:
            apex = bm.verts.new(tip)
            for i in range(span):
                bm.faces.new([ring[i], ring[(i + 1) % n], apex])
    for ring, on in ((vr[0], cap0), (vr[-1], cap1)):
        if on:
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            loop[uv].uv = uv_of(co) if uv_of else ((co.x - CX) / 0.2 + 0.5, (co.y - CY) / 0.2 + 0.5)
    return kit.obj_from_bmesh(name, bm)


def block(kit, name, size, centre, ax, ay, az):
    """A box of `size` centred on `centre`, its sides along the unit vectors ax, ay, az."""
    bm = bmesh.new()
    kit.uv_layer(bm)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = centre + ax * (v.co.x * size[0]) + ay * (v.co.y * size[1]) + az * (v.co.z * size[2])
    # The corners have moved, so the cube's stored normals are stale. Work them
    # out again and make sure the faces look outward whichever way the axes
    # run: an inside-out block bakes dark and breaks the spot's outline.
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return kit.obj_from_bmesh(name, bm)


def ribbon(kit, name, points, ups, width, thick, widths=None, thicks=None):
    """A flat band along `points`, its face turned toward `ups` (one per point)."""
    rings = []
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        t = (b - a).normalized()
        lat = ups[i].cross(t).normalized()
        nrm = t.cross(lat).normalized()
        hw = (widths[i] if widths else width) / 2
        ht = (thicks[i] if thicks else thick) / 2
        rings.append([p - lat * hw - nrm * ht, p + lat * hw - nrm * ht, p + lat * hw + nrm * ht, p - lat * hw + nrm * ht])
    return skin(kit, name, rings, cap0=True, cap1=True)


def spline(ctrl, per=10):
    """A smooth curve through the control points (Catmull-Rom)."""
    pts = []
    n = len(ctrl)
    for i in range(n - 1):
        p0, p1, p2, p3 = ctrl[max(i - 1, 0)], ctrl[i], ctrl[i + 1], ctrl[min(i + 2, n - 1)]
        for k in range(per):
            u = k / per
            pts.append(0.5 * ((2 * p1) + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    pts.append(ctrl[-1].copy())
    return pts


def resample(pts, spacing):
    """The same curve as evenly spaced points."""
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    count = max(2, int(round(lengths[-1] / spacing)))
    out, k = [], 0
    for i in range(count + 1):
        s = lengths[-1] * i / count
        while k < len(pts) - 2 and lengths[k + 1] < s:
            k += 1
        seg = (lengths[k + 1] - lengths[k]) or 1.0
        out.append(pts[k].lerp(pts[k + 1], min(1.0, max(0.0, (s - lengths[k]) / seg))))
    return out


def drape(kit, name, start, plan, end, material):
    """
    One band of the strap: from `start` (a point at a buckle), along `plan`
    ((x, y) points relative to the cap's middle), to `end`. It lies on whatever
    is below it, the cap or the shelf, and bridges hollows as a taut band does.
    """
    ctrl = [Vector((start.x, start.y, 0.0))] + [Vector((CX + x, CY + y, 0.0)) for x, y in plan] + [Vector((end.x, end.y, 0.0))]
    pts = resample(spline(ctrl), 0.0045)
    clear = STRAP_T / 2 + 0.0003
    floor = [SHELF_Z + cap_height(p.x, p.y) + clear for p in pts]
    z = list(floor)
    z[0], z[-1] = start.z, end.z
    n = len(pts)
    ends = 8                        # the free span next to each buckle is pulled taut
    for it in range(240):
        for i in range(1, n - 1):
            if it < 8 or i < ends or i >= n - ends:
                z[i] = max(floor[i], 0.5 * (z[i - 1] + z[i + 1]))
    for p, h in zip(pts, z):
        p.z = h
    ups = [surface_normal(p.x, p.y, 0.005) for p in pts]
    # Smooth the facing along the band so it twists gently.
    for _ in range(4):
        ups = [(ups[max(i - 1, 0)] + ups[i] * 2 + ups[min(i + 1, n - 1)]).normalized() for i in range(n)]
    band = ribbon(kit, name, pts, ups, STRAP_W, STRAP_T)
    kit.add(band, spot=SPOT, material=material, smooth=30)
    return pts, ups


# ---- the parts ---------------------------------------------------------------
def build_cap(kit, silicone):
    around, rings_n = 96, 23
    thetas = [2 * math.pi * i / around for i in range(around)]
    rings = []
    for k in range(1, rings_n + 1):
        t = math.sin(0.5 * math.pi * k / rings_n) ** (2.0 / PA)
        ring = []
        for th in thetas:
            r = footprint(th) * t
            dx, dy = r * math.cos(th), r * math.sin(th)
            ring.append((CX + dx, CY + dy, SHELF_Z + dome(dx, dy, th, t)))
        rings.append(ring)
    apex = (CX, CY, SHELF_Z + dome(0.0, 0.0, 0.0, 0.0))
    shell = skin(kit, "swim_gear_cap", rings, tip0=apex)
    kit.add(shell, spot=SPOT, material=silicone, smooth=60)

    # The rolled rim: a bead all round the opening, following the rim's waves.
    sides = 5
    bead = []
    for th in thetas:
        r = footprint(th) - 0.0004
        c = Vector((CX + r * math.cos(th), CY + r * math.sin(th), SHELF_Z + rim_lift(th) + BEAD_R))
        out = Vector((math.cos(th), math.sin(th), 0.0))
        bead.append([c + out * (BEAD_R * math.cos(2 * math.pi * j / sides)) + Vector((0, 0, BEAD_R * math.sin(2 * math.pi * j / sides))) for j in range(sides)])
    rim = skin(kit, "swim_gear_cap_rim", bead, loop=True)
    kit.add(rim, spot=SPOT, material=silicone, smooth=70)

    # The inside, seen only where the rim lifts off the shelf.
    under = skin(kit, "swim_gear_cap_inside", [rings[-1]], tip0=(CX, CY, SHELF_Z + 0.022))
    kit.add(under, spot=SPOT, material=silicone, smooth=60)


def cup_outline(count=32):
    """A lens's outline as (outward, up) points: a rounded teardrop, narrow at the nose."""
    pts = []
    for i in range(count):
        a = 2 * math.pi * i / count
        c, s = math.cos(a), math.sin(a)
        u = LENS_A * math.copysign(abs(c) ** 0.86, c)
        v = LENS_B * math.copysign(abs(s) ** 0.86, s)
        v *= 1.0 + 0.27 * u / LENS_A         # taller at the temple than at the nose
        v -= 0.10 * u                        # and the temple end droops a little
        pts.append(Vector((u, v)))
    # Outward direction at each point, for rims of even width.
    out = []
    for i, p in enumerate(pts):
        e = pts[(i + 1) % count] - pts[i - 1]
        out.append(Vector((e.y, -e.x)).normalized())
    return list(zip(pts, out))


def build(kit):
    silicone = kit.mat("swim_gear_cap", "#a91b2c", 0.35)
    frame_m = kit.mat("swim_gear_frame", "#f0f0ec", 0.3)
    gasket_m = kit.mat("swim_gear_gasket", "#1b1c1f", 0.5)
    strap_m = kit.mat("swim_gear_strap", "#eeeeea", 0.42)
    buckle_m = kit.mat("swim_gear_buckle", "#1d1e21", 0.35)
    lens_m = kit.mat("swim_gear_lens", "#1f3152", 0.1, image_path="blender/textures/swim_gear_lens.png", coat=1.0)

    build_cap(kit, silicone)

    # ---- where the goggles sit: across the front slope of the dome -----------
    cy, sy = math.cos(GOG_YAW), math.sin(GOG_YAW)
    ce, se = math.cos(GOG_TILT), math.sin(GOG_TILT)
    U0 = Vector((cy, sy, 0.0))                              # along the goggles, toward the right lens
    W0 = Vector((sy * ce, -cy * ce, se))                    # out of the lenses: at the viewer and upward
    V0 = W0.cross(U0).normalized()                          # up the lenses
    rest = surface(CX + GOG_AT[0], CY + GOG_AT[1])

    outline = cup_outline()
    lens_uv_w, lens_uv_h = 2.3 * LENS_A, 2.5 * LENS_B

    cups = {}
    for side, tag in ((-1, "l"), (1, "r")):
        # Lower this cup onto the cap along the line of sight of its lens.
        p = rest + U0 * (side * CUP_U) + W0 * 0.06
        d, step = 0.0, 0.0005
        while d < 0.2 and (p - W0 * d).z > SHELF_Z + cap_height((p - W0 * d).x, (p - W0 * d).y):
            d += step
        touch = p - W0 * d
        # The nose bridge flexes, so each cup turns part of the way to lie on the dome.
        nrm = surface_normal(touch.x, touch.y)
        wrap = 0.6 * math.atan2(nrm.dot(U0), nrm.dot(W0))
        wrap = max(-math.radians(18), min(math.radians(18), wrap))
        Wc = (W0 * math.cos(wrap) + U0 * math.sin(wrap)).normalized()
        Uc = (U0 * math.cos(wrap) - W0 * math.sin(wrap)).normalized() * side     # outward, toward the temple
        origin = touch + Wc * (GASKET - 0.0008)
        cups[side] = (origin, Uc, Wc)

        def at(u, v, w, origin=origin, Uc=Uc, Wc=Wc):
            return origin + Uc * u + V0 * v + Wc * w

        def ring(off, w, scale=1.0, at=at):
            """The lens outline, pushed outward by `off` metres (or shrunk by `scale`), at depth `w`."""
            return [at(p.x * scale + n.x * off, p.y * scale + n.y * off, w) for p, n in outline]

        # Soft gasket that seals on the face: a rounded lip behind the frame.
        gasket = skin(kit, f"swim_gear_gasket_{tag}", [
            ring(-0.0010, -GASKET), ring(0.0026, -GASKET + 0.0010),
            ring(0.0037, -GASKET + 0.0032), ring(0.0016, -GASKET + 0.0062),
        ], cap0=True)
        kit.add(gasket, spot=SPOT, material=gasket_m, smooth=50)

        # Hard frame around the lens.
        frame = skin(kit, f"swim_gear_frame_{tag}", [
            ring(0.0016, -0.0078), ring(0.0034, -0.0068), ring(0.0043, -0.0040), ring(0.0043, -0.0010),
            ring(0.0033, 0.0010), ring(0.0014, 0.0019), ring(-0.0002, 0.0014), ring(-0.0008, 0.0002),
        ])
        kit.add(frame, spot=SPOT, material=frame_m, smooth=50)

        # The lens, gently domed, set just inside the frame's lip.
        def lens_uv(co, origin=origin, side=side, Uc=Uc):
            rel = co - origin
            return (0.5 + side * rel.dot(Uc) / lens_uv_w, 0.5 + rel.dot(V0) / lens_uv_h)

        lens = skin(kit, f"swim_gear_lens_{tag}", [ring(-0.0006, 0.0004), ring(0.0, 0.0017, 0.90), ring(0.0, 0.0031, 0.68), ring(0.0, 0.0040, 0.36)],
                    tip1=at(0.0, 0.0, 0.0043), uv_of=lens_uv)
        kit.add(lens, spot=SPOT, material=lens_m, smooth=60)

        # Side tab the strap threads through, swept back from the temple end of the frame.
        u0 = LENS_A + 0.0022
        tab_pts = [at(u0, -0.0022, -0.0040), at(u0 + 0.0052, -0.0025, -0.0052),
                   at(u0 + 0.0096, -0.0028, -0.0080), at(u0 + 0.0126, -0.0030, -0.0116)]
        tab = ribbon(kit, f"swim_gear_tab_{tag}", tab_pts, [Wc] * 4, 0.018, 0.0036, widths=[0.014, 0.017, 0.019, 0.019])
        kit.add(tab, spot=SPOT, material=frame_m, bevel=0.0009, bevel_segments=1, smooth=40)

        # The buckle on the tab's end.
        sweep = (tab_pts[3] - tab_pts[2]).normalized()
        face = sweep.cross(V0).normalized()
        buckle_at = tab_pts[3] + sweep * 0.0005
        buckle = block(kit, f"swim_gear_buckle_{tag}", (0.0060, 0.0230, 0.0066), buckle_at, sweep, V0, face)
        kit.add(buckle, spot=SPOT, material=buckle_m, bevel=0.0012, bevel_segments=2, smooth=40)
        cups[side] += (buckle_at,)

    # ---- the nose bridge: a ribbed strap arching between the two frames ---------
    (ol, ul, wl, _), (or_, ur, wr, _) = cups[-1], cups[1]
    inner = LENS_A + 0.0030
    a = ol - ul * inner + V0 * 0.0015 - wl * 0.0030
    b = or_ - ur * inner + V0 * 0.0015 - wr * 0.0030
    mid = (a + b) / 2 + W0 * 0.0075 + V0 * 0.0012
    bridge_pts, bridge_t = [], []
    steps = 16
    for i in range(steps + 1):
        u = i / steps
        bridge_pts.append(a * (1 - u) ** 2 + mid * 2 * u * (1 - u) + b * u * u)
        bridge_t.append(0.0036 if i in (3, 5, 11, 13) else 0.0024)     # the adjustment ribs
    bridge_up = []
    for i in range(steps + 1):
        t = (bridge_pts[min(i + 1, steps)] - bridge_pts[max(i - 1, 0)]).normalized()
        bridge_up.append(t.cross(V0).normalized())
    bridge = ribbon(kit, "swim_gear_bridge", bridge_pts, bridge_up, 0.0062, 0.0024, thicks=bridge_t)
    kit.add(bridge, spot=SPOT, material=frame_m, smooth=40)
    for side, tag, end in ((-1, "l", a), (1, "r", b)):
        origin, Uc, Wc, _ = cups[side]
        socket = block(kit, f"swim_gear_socket_{tag}", (0.0070, 0.0095, 0.0062), end + Uc * 0.0012 - Wc * 0.0008, Uc, V0, Wc)
        kit.add(socket, spot=SPOT, material=frame_m, bevel=0.0012, bevel_segments=2, smooth=40)

    # ---- the split strap -------------------------------------------------------
    # Two bands leave each buckle. One lies over the crown and holds the goggles
    # on the slope; the other has slipped off the back of the cap onto the shelf.
    bl, br = cups[-1][3], cups[1][3]
    off = V0 * 0.0050
    crown = [(-0.053, -0.028), (-0.042, -0.008), (-0.024, 0.008), (0.002, 0.013), (0.027, 0.007), (0.044, -0.008), (0.055, -0.029)]
    fallen = [(-0.061, -0.022), (-0.054, 0.010), (-0.046, 0.042), (-0.036, 0.066), (-0.022, 0.081), (0.000, 0.0855),
              (0.025, 0.082), (0.040, 0.066), (0.050, 0.040), (0.058, 0.008), (0.063, -0.024)]
    drape(kit, "swim_gear_strap_crown", bl + off, crown, br + off, strap_m)
    pts, ups = drape(kit, "swim_gear_strap_back", bl - off, fallen, br - off, strap_m)

    # The sliding clip that joins the strap's two ends, on the band lying on the shelf.
    k = min(range(len(pts)), key=lambda i: (pts[i].x - (CX + 0.006)) ** 2 - pts[i].y)
    t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
    lat = ups[k].cross(t).normalized()
    clip = block(kit, "swim_gear_strap_clip", (0.013, 0.0105, 0.0042), pts[k] + t.cross(lat) * 0.0012, t, lat, t.cross(lat))
    kit.add(clip, spot=SPOT, material=buckle_m, bevel=0.0011, bevel_segments=2, smooth=40)
