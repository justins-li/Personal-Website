"""The furniture: the oak desk, the oak bookshelf (left empty) and the black LED desk lamp."""
import math

WOOD = "blender/textures/oak_light.jpg"   # drawn by blender/tools/oak_light.py
TILE = 0.5          # metres of wood per texture tile

_count = [0]


def build(kit):
    _count[0] = 0
    wood = kit.mat("furniture_oak", "#d9b98a", 0.5, image_path=WOOD)
    desk(kit, wood)
    shelf(kit, wood)
    lamp(kit)


def board(kit, name, x, y, z, grain="x", bevel=0.003):
    """
    A wooden board filling the ranges x, y, z (each a (min, max) pair), its
    grain along `grain`. Each board takes its own patch of the wood texture,
    so that no two boards show the same figure.
    """
    size = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
    centre = ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2)
    obj = kit.box("furniture_" + name, size, centre, uv_scale=TILE, uv_axis=grain)
    _count[0] += 1
    du, dv = (_count[0] * 0.381966) % 1.0, (_count[0] * 0.618034 + 0.17) % 1.0
    for layer in obj.data.uv_layers:
        for item in layer.data:
            item.uv = (item.uv[0] + du, item.uv[1] + dv)
    kit.add(obj, group="furniture", material=kit.mat("furniture_oak"), bevel=bevel)
    return obj


def plain(kit, name, x, y, z, material, bevel=None):
    size = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
    centre = ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2)
    obj = kit.box("furniture_" + name, size, centre)
    kit.add(obj, group="furniture", material=material, bevel=bevel)
    return obj


# ---- desk -------------------------------------------------------------------
def desk(kit, wood):
    D = kit.DESK
    x0, x1, y0, y1 = D["x0"], D["x1"], D["y0"], D["y1"]
    under = D["top"] - D["thick"]
    floor = kit.FLOOR_Z
    side_t = 0.028
    inset = 0.006                       # the top overhangs the sides a little
    front = y0 + 0.014                  # front edge of the side panels

    top = board(kit, "desk_top", (x0, x1), (y0, y1), (under, D["top"]), "x", bevel=0.0045)
    top.modifiers["Bevel"].segments = 3

    lx = (x0 + inset, x0 + inset + side_t)
    rx = (x1 - inset - side_t, x1 - inset)
    board(kit, "desk_side_l", lx, (front, y1 - 0.004), (floor, under), "z")
    board(kit, "desk_side_r", rx, (front, y1 - 0.004), (floor, under), "z")

    # Modesty panel at the back, and a rail across the back near the floor.
    board(kit, "desk_modesty", (lx[1], rx[0]), (y1 - 0.045, y1 - 0.027), (-0.47, under), "x", bevel=0.002)

    # Drawer: a wide shallow one under the top, with a shadow gap around its front.
    gap = 0.003
    dz = (under - gap - 0.098, under - gap)
    dface = front + 0.003
    dx = (lx[1] + gap, rx[0] - gap)
    board(kit, "desk_drawer_front", dx, (dface, dface + 0.019), dz, "x", bevel=0.0025)
    dark = kit.mat("furniture_shadow", "#1a140e", 0.9)
    plain(kit, "desk_drawer_gap", (lx[1], rx[0]), (dface + 0.008, dface + 0.02), (dz[0] - gap, under), dark)
    # The drawer box behind the front, seen from below and from the knee space.
    board(kit, "desk_drawer_box", (dx[0] + 0.02, dx[1] - 0.02), (dface + 0.019, dface + 0.46), (dz[0] + 0.006, under - 0.008), "x", bevel=0.002)
    # Runners the drawer hangs from.
    for tag, xs in (("l", (lx[1], dx[0] + 0.02)), ("r", (dx[1] - 0.02, rx[0]))):
        board(kit, "desk_runner_" + tag, xs, (dface + 0.03, dface + 0.46), (dz[0] + 0.03, dz[0] + 0.06), "y", bevel=0.0015)

    # Pull: a slim satin bar on two posts.
    steel = kit.mat("furniture_pull", "#b9b6ae", 0.3)
    cx = (x0 + x1) / 2
    pz = (dz[0] + dz[1]) / 2
    bar = kit.lathe("furniture_desk_pull_bar", [(0, -0.07), (0.004, -0.069), (0.005, -0.066), (0.005, 0.066), (0.004, 0.069), (0, 0.07)],
                    steps=16, location=(cx, dface - 0.022, pz), rotation=(0, math.pi / 2, 0))
    kit.add(bar, group="furniture", material=steel, smooth=40)
    for tag, px in (("l", cx - 0.048), ("r", cx + 0.048)):
        post = kit.lathe("furniture_desk_pull_post_" + tag, [(0.0045, 0), (0.0035, 0.004), (0.0035, 0.022)],
                         steps=12, location=(px, dface, pz), rotation=(math.pi / 2, 0, 0))
        kit.add(post, group="furniture", material=steel, smooth=40)

    # Glides under the side panels.
    black = kit.mat("furniture_glide", "#18181a", 0.6)
    for i, (xs, yy) in enumerate(((lx, front + 0.05), (lx, y1 - 0.06), (rx, front + 0.05), (rx, y1 - 0.06))):
        plain(kit, f"desk_glide_{i}", (xs[0] + 0.003, xs[1] - 0.003), (yy - 0.015, yy + 0.015), (floor - 0.001, floor + 0.004), black)


# ---- bookshelf --------------------------------------------------------------
def shelf(kit, wood):
    S = kit.SHELF
    x0, x1, y0, y1, t = S["x0"], S["x1"], S["y0"], S["y1"], S["board"]
    floor = kit.FLOOR_Z
    top = S["top"]
    back_t = 0.005

    # The top board sits on the sides and overhangs them slightly at the front.
    cap = board(kit, "shelf_top", (x0, x1), (y0, y1), (top - t, top), "x", bevel=0.0035)
    cap.modifiers["Bevel"].segments = 3
    side_y = (y0 + 0.006, y1)
    lx = (x0 + 0.004, x0 + 0.004 + t)
    rx = (x1 - 0.004 - t, x1 - 0.004)
    board(kit, "shelf_side_l", lx, side_y, (floor, top - t), "z")
    board(kit, "shelf_side_r", rx, side_y, (floor, top - t), "z")

    inner = (lx[1], rx[0])
    board_y = (y0 + 0.012, y1 - back_t)
    for tag in ("a", "b", "c"):
        z = S["shelf_" + tag]
        board(kit, "shelf_board_" + tag, inner, board_y, (z - t, z), "x", bevel=0.0025)

    # Bottom board on a recessed kick plate.
    bottom = floor + 0.075
    board(kit, "shelf_bottom", inner, board_y, (bottom - t, bottom), "x", bevel=0.0025)
    board(kit, "shelf_kick", inner, (y0 + 0.03, y0 + 0.03 + 0.016), (floor, bottom - t), "x", bevel=0.0015)

    # Thin back panel, let in between the sides.
    board(kit, "shelf_back", inner, (y1 - back_t, y1), (bottom - t, top - t), "z", bevel=None)

    # Rows of shelf-pin holes inside the sides (the shelves are adjustable).
    dark = kit.mat("furniture_shadow", "#1a140e", 0.9)
    holes = []
    z = S["shelf_c"] + 0.05
    while z < top - t - 0.04:
        if all(abs(z - S[k]) > 0.03 and abs(z - (S[k] - t)) > 0.03 for k in ("shelf_a", "shelf_b", "shelf_c")):
            for x, turn in ((lx[1] + 0.0003, -math.pi / 2), (rx[0] - 0.0003, math.pi / 2)):
                for y in (y0 + 0.055, y1 - 0.06):
                    holes.append(disc(kit, "hole", 0.0025, (x, y, z), (0, turn, 0), steps=10))
        z += 0.032
    pins = kit.join(holes, "furniture_shelf_pin_holes")
    kit.add(pins, group="furniture", material=dark)


def disc(kit, name, radius, location, rotation, steps=12):
    """A flat disc; its face looks along local -Z when it has a centre point (as here)."""
    return kit.lathe("furniture_" + name, [(0, 0), (radius, 0)], steps=steps, location=location, rotation=rotation, cap=False)


# ---- lamp -------------------------------------------------------------------
def lamp(kit):
    X, Y = 1.19, 0.21          # the desk's back-right corner; the arm reaches left, behind the monitor's top corner
    black = kit.mat("furniture_lamp_black", "#141416", 0.42)
    satin = kit.mat("furniture_lamp_satin", "#232326", 0.3)
    strip = kit.mat("lamp_strip", "#ffd7a0", emit=12)

    def reg(obj, material=black, smooth=40, bevel=None):
        kit.add(obj, group="furniture", material=material, smooth=smooth, bevel=bevel)
        return obj

    # Weighted base: a low disc with a rounded shoulder and a rubber foot.
    base_h = 0.015
    reg(kit.lathe("furniture_lamp_base", [(0, 0.001), (0.056, 0.001), (0.0595, 0.003), (0.06, 0.006), (0.06, 0.010),
                                          (0.0588, 0.0132), (0.056, 0.0146), (0.052, base_h), (0, base_h)],
                  steps=64, location=(X, Y, 0)))
    reg(kit.lathe("furniture_lamp_foot", [(0.054, 0), (0.055, 0.001), (0.054, 0.0012)], steps=48, location=(X, Y, 0)),
        material=kit.mat("furniture_lamp_rubber", "#0b0b0c", 0.9))

    # Touch button: a ring and a power mark, set into the front of the base.
    ring_mat = kit.mat("furniture_lamp_mark", "#8b9096", 0.4)
    bx, by, bz = X - 0.012, Y - 0.036, base_h
    reg(kit.lathe("furniture_lamp_button", [(0, 0.0002), (0.0085, 0.0002), (0.009, 0.0)], steps=32, location=(bx, by, bz)), material=satin)
    reg(kit.lathe("furniture_lamp_button_ring", [(0.0088, 0.0003), (0.0098, 0.0003)], steps=32, location=(bx, by, bz), cap=False), material=ring_mat)
    reg(kit.lathe("furniture_lamp_button_mark", [(0.0032, 0.0005), (0.0041, 0.0005)], steps=24, location=(bx, by, bz), cap=False), material=ring_mat)
    # Two small dimmer dots beside it.
    for i, ox in enumerate((0.034, 0.02)):
        reg(kit.lathe(f"furniture_lamp_dot_{i}", [(0, 0.0003), (0.0022, 0.0003)], steps=12, location=(bx + ox, by + 0.004 * (i - 1), bz), cap=False), material=ring_mat)

    # Lower hinge block at the back of the base, then the leaning stem.
    lean = math.radians(7)                        # the stem leans to the right
    sx, sy = X + 0.022, Y + 0.022
    reg(kit.box("furniture_lamp_socket", (0.034, 0.022, 0.014), (sx, sy, base_h + 0.005)), bevel=0.003, smooth=None)
    pivot_z = base_h + 0.016
    for i, (oy, r, w) in enumerate(((-0.0085, 0.0095, 0.005), (0.0, 0.0088, 0.012), (0.0085, 0.0095, 0.005))):
        reg(knuckle(kit, f"lamp_hinge_low_{i}", r, w, (sx, sy + oy, pivot_z)), material=satin if i == 1 else black)

    length = 0.335
    ux, uz = math.sin(lean), math.cos(lean)
    mid = (sx + ux * length / 2, sy, pivot_z + uz * length / 2)
    reg(kit.box("furniture_lamp_stem", (0.02, 0.011, length), mid, rotation=(0, lean, 0)), bevel=0.0035, smooth=None)

    # Upper hinge and the light bar reaching left over the desk.
    hx, hz = sx + ux * length, pivot_z + uz * length
    for i, (oy, r, w) in enumerate(((-0.0085, 0.0095, 0.005), (0.0, 0.0088, 0.012), (0.0085, 0.0095, 0.005))):
        reg(knuckle(kit, f"lamp_hinge_top_{i}", r, w, (hx, sy + oy, hz)), material=black if i == 1 else satin)
    bar_len, bar_w, bar_t = 0.31, 0.034, 0.008
    bar_z = hz + 0.001
    reg(kit.box("furniture_lamp_neck", (0.03, 0.022, bar_t), (hx - 0.013, sy, bar_z)), bevel=0.003, smooth=None)
    bar_x = hx - 0.02 - bar_len / 2
    reg(kit.box("furniture_lamp_bar", (bar_len, bar_w, bar_t), (bar_x, sy, bar_z)), bevel=0.003, smooth=None)
    light = kit.box("furniture_lamp_strip", (bar_len - 0.05, bar_w - 0.012, 0.0012), (bar_x - 0.008, sy, bar_z - bar_t / 2 - 0.0002))
    kit.add(light, group="furniture", material=strip, bevel=0.0004)

    # Power cable from the back of the base, along the back of the desk and over its right edge to the floor.
    D = kit.DESK
    path = [(sx + 0.03, sy + 0.012, 0.004), (sx + 0.045, sy + 0.028, 0.003), (D["x1"] + 0.001, sy + 0.036, 0.0035),
            (D["x1"] + 0.012, sy + 0.038, -0.02), (D["x1"] + 0.014, sy + 0.04, -0.4), (D["x1"] + 0.03, sy + 0.045, kit.FLOOR_Z + 0.004)]
    reg(tube(kit, "lamp_cable", path, 0.0022), material=kit.mat("furniture_lamp_rubber"))


def knuckle(kit, name, radius, width, location):
    """A short cylinder with eased rims, its axis along Y, centred on `location`."""
    e = 0.0012
    h = width / 2
    profile = [(0, -h), (radius - e, -h), (radius, -h + e), (radius, h - e), (radius - e, h), (0, h)]
    return kit.lathe("furniture_" + name, profile, steps=24, location=location, rotation=(math.pi / 2, 0, 0))


def tube(kit, name, points, radius, sides=8, steps=8):
    """A round cable through `points`, smoothed with a Catmull-Rom spline."""
    import bmesh
    from mathutils import Vector
    pts = [Vector(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    curve = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(steps):
            u = s / steps
            curve.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    curve.append(pts[-1])
    bm = bmesh.new()
    kit.uv_layer(bm)
    rings = []
    up = Vector((0, 0, 1))
    for i, p in enumerate(curve):
        tangent = (curve[min(i + 1, len(curve) - 1)] - curve[max(i - 1, 0)]).normalized()
        a = tangent.cross(up)
        if a.length < 1e-4:
            a = tangent.cross(Vector((1, 0, 0)))
        a.normalize()
        b = tangent.cross(a)
        rings.append([bm.verts.new(p + radius * (math.cos(2 * math.pi * k / sides) * a + math.sin(2 * math.pi * k / sides) * b)) for k in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new([r0[k], r0[j], r1[j], r1[k]])
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.obj_from_bmesh("furniture_" + name, bm)
