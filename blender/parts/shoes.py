"""
A pair of road running shoes on the bookshelf's lower shelf, at its right end:
daily trainers in white with black trim, a thick white foam midsole and a black
waffle outsole. Decoration, not clickable. Unbranded on purpose: the side panel
is plain open mesh where a maker's mark would be.

One shoe stands side-on at the front of the shelf, toe to the left, its outer
(lateral) side to the viewer. The other stands behind it the other way round,
the way a pair sits in its box, so its heel shows above the first one's toe.

Each shoe is modelled in its own frame and then moved into the room:
x runs from the tip of the toe (0) to the back of the heel (LENGTH), z is up
from the ground, and for the left shoe -y is the outer side. The right shoe is
the mirror image. The sole is lofted from cross-sections along x (midsole and
outsole are separate pieces), the upper is one sheet lofted the same way, and
the tongue, laces and pull tab are laid on top.

Length and heights are those of a men's US 10. The plan is a little narrower
than life (WIDTH): the shelf has 0.178 m free in front of the coffee bags, and
a pair this long at its true width needs about 0.194 m even packed head to tail.

The upper's texture is drawn by blender/tools/make_shoes.py, which repeats the
LENGTH, V_WALL, THROAT, OPENING and EYELETS numbers below.
"""
import bisect
import math

import bmesh
from mathutils import Matrix, Vector

LENGTH = 0.290
WIDTH = 0.915          # the plan below is 0.104 wide at the forefoot; this narrows it to 0.095 so the pair fits the shelf
OUTSOLE = 0.003        # thickness of the rubber under the foam

# Where each shoe stands: the room position of its toe tip, its turn about Z in
# degrees (at 0 the toe points left and the heel right) and whether it is the
# right shoe (the mirror image). The two are packed as close as they go without
# touching: the widest part of each sits beside the narrow heel of the other.
POSES = (
    dict(origin=(-0.7600, 0.0208), turn=-0.75, mirror=False),
    dict(origin=(-0.4636, 0.0934), turn=175.25, mirror=True),
)

# ---- the shape, as tables along the shoe (metres from the toe) ---------------
# Plan of the sole at its widest: (x, outer edge y, inner edge y).
PLAN = [
    (0.000, 0.006, 0.006), (0.0015, -0.008, 0.021), (0.005, -0.017, 0.031), (0.011, -0.0245, 0.038),
    (0.020, -0.031, 0.0435), (0.032, -0.037, 0.048), (0.048, -0.0425, 0.051), (0.066, -0.047, 0.0525),
    (0.085, -0.0505, 0.053), (0.100, -0.0515, 0.0525), (0.118, -0.051, 0.050), (0.138, -0.0495, 0.0455),
    (0.158, -0.0475, 0.041), (0.178, -0.0455, 0.038), (0.198, -0.044, 0.037), (0.218, -0.043, 0.0375),
    (0.238, -0.0425, 0.0385), (0.255, -0.041, 0.0385), (0.268, -0.0375, 0.036), (0.278, -0.031, 0.030),
    (0.285, -0.022, 0.0215), (0.2885, -0.012, 0.012), (0.290, 0.0, 0.0),
]
# Underside of the sole: toe spring at the front, flat under the ball and arch, a bevelled heel.
GROUND = [
    (0.000, 0.034), (0.004, 0.030), (0.010, 0.0265), (0.020, 0.021), (0.032, 0.0155), (0.048, 0.0098),
    (0.066, 0.0055), (0.085, 0.0022), (0.100, 0.0008), (0.118, 0.0), (0.200, 0.0), (0.218, 0.0006),
    (0.238, 0.0028), (0.255, 0.0075), (0.268, 0.0135), (0.278, 0.021), (0.285, 0.031), (0.290, 0.043),
]
# Top edge of the midsole's side wall, where the upper tucks in. It climbs toward the heel, which it cups.
RIM = [
    (0.000, 0.045), (0.004, 0.0425), (0.010, 0.040), (0.020, 0.037), (0.032, 0.0345), (0.048, 0.0322),
    (0.066, 0.031), (0.085, 0.0305), (0.100, 0.0315), (0.118, 0.0355), (0.138, 0.0405), (0.158, 0.0450),
    (0.178, 0.0490), (0.198, 0.0525), (0.218, 0.0555), (0.238, 0.0578), (0.255, 0.0592), (0.268, 0.0600),
    (0.278, 0.0598), (0.285, 0.0570), (0.2885, 0.0535), (0.290, 0.0505),
]
# Foam under the foot (the stack), above the outsole.
STACK = [(0.0, 0.005), (0.03, 0.013), (0.07, 0.021), (0.10, 0.0245), (0.15, 0.029), (0.20, 0.0325), (0.24, 0.0345), (0.265, 0.035), (0.29, 0.03)]
# The sculpted line along the side wall, as a fraction of the wall's height; the
# depth of its groove; and how far the panel above it is set back. Together they
# give the wedge-shaped panel between the heel's bulge and the forefoot.
LINE = [(0.0, 0.93), (0.07, 0.93), (0.09, 0.91), (0.105, 0.85), (0.128, 0.78), (0.162, 0.71), (0.185, 0.69),
        (0.200, 0.73), (0.213, 0.85), (0.228, 0.91), (0.25, 0.93), (0.29, 0.93)]
GROOVE = [(0.0, 0.0), (0.08, 0.0), (0.095, 0.0016), (0.115, 0.0024), (0.205, 0.0024), (0.225, 0.0016), (0.24, 0.0004), (0.25, 0.0), (0.29, 0.0)]
RECESS = [(0.0, 0.0), (0.085, 0.0), (0.105, 0.0012), (0.125, 0.0018), (0.20, 0.0018), (0.22, 0.0012), (0.24, 0.0002), (0.25, 0.0), (0.29, 0.0)]
PANEL = (0.088, 0.238)           # the stretch of the wall that has the panel

# The upper. Its top line over the toe box and up the laces.
CROWN = [
    (0.0025, 0.0515), (0.006, 0.0545), (0.012, 0.0575), (0.022, 0.0610), (0.035, 0.0635), (0.050, 0.0655),
    (0.066, 0.0675), (0.080, 0.0705), (0.092, 0.0745), (0.108, 0.0810), (0.124, 0.0885), (0.140, 0.0965),
    (0.156, 0.1035), (0.170, 0.108), (0.183, 0.111),
]
# Half the width of the strip between the eyestays (before WIDTH).
LACE_GAP = [(0.085, 0.015), (0.10, 0.0165), (0.14, 0.019), (0.17, 0.0215), (0.183, 0.023)]
# Cross-section exponents: below 1 is boxy (the toe box), above 1 peaks like a tent (the instep).
PEAK = [(0.0, 0.72), (0.06, 0.78), (0.10, 1.0), (0.14, 1.22), (0.183, 1.25)]
# The ankle opening: height of the collar's rim, and half its outer width (before WIDTH).
COLLAR = [
    (0.183, 0.0995), (0.187, 0.097), (0.195, 0.094), (0.205, 0.0895), (0.216, 0.0855), (0.228, 0.0835),
    (0.240, 0.0855), (0.250, 0.0915), (0.258, 0.101), (0.264, 0.110), (0.268, 0.1140), (0.272, 0.1125), (0.2748, 0.107), (0.2765, 0.098),
]
MOUTH = [(0.183, 0.0265), (0.187, 0.0285), (0.200, 0.033), (0.220, 0.0345), (0.240, 0.0335), (0.255, 0.0315),
         (0.265, 0.0275), (0.271, 0.0225), (0.2745, 0.0155), (0.2760, 0.0085), (0.2765, 0.0)]

THROAT = 0.0865                  # where the lacing starts
OPENING = 0.185                  # where the ankle opening starts
HEEL_ROUND = (0.238, 0.2765)     # the upper's heel closes in a round between these
PILLOW = (0.240, 0.2675)         # ... and the opening closes sooner, leaving the padded tab behind the ankle
EYELETS = [0.093 + 0.0152 * i for i in range(6)]
V_WALL = 9 / 26                  # share of the upper's sheet that each side wall takes

SOLE_X = sorted(set([p[0] for p in PLAN] + [0.057, 0.0755, 0.0925, 0.109, 0.128, 0.148, 0.168, 0.188, 0.2055, 0.213, 0.228, 0.2465]))
DOME_X = [0.0035, 0.007, 0.012, 0.019, 0.028, 0.039, 0.052, 0.066, 0.079, THROAT, 0.093, 0.1006, 0.1082, 0.1158,
          0.1234, 0.131, 0.1386, 0.1462, 0.1538, 0.1614, 0.169, 0.176, 0.183]
COLLAR_X = [0.187, 0.193, 0.200, 0.208, 0.218, 0.228, 0.238, 0.247, 0.255, 0.262, 0.267, 0.271, 0.2738, 0.2754, 0.2762, 0.2765]


# ---- small maths ---------------------------------------------------------------
def curve(points):
    """A smooth function through (x, y) points that never overshoots them; flat beyond the ends."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = bisect.bisect_right(xs, x) - 1
        t = (x - xs[i]) / h[i]
        return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
                + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
    return f


def step(a, b, x):
    """0 below a, 1 above b, smooth between."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


outer = curve([(p[0], p[1] * WIDTH) for p in PLAN])
inner = curve([(p[0], p[2] * WIDTH) for p in PLAN])
ground = curve(GROUND)
rim = curve(RIM)
stack = curve(STACK)
line_at = curve(LINE)
groove = curve(GROOVE)
recess = curve(RECESS)
crown = curve(CROWN)
lace_gap = curve([(x, y * WIDTH) for x, y in LACE_GAP])
peak = curve(PEAK)
collar = curve(COLLAR)
mouth = curve([(x, y * WIDTH) for x, y in MOUTH])


def lean(x):
    """How far the midsole's rim leans in from its widest line: more round the heel, which flares."""
    return 0.002 + 0.003 * step(0.15, 0.25, x)


def centre(x):
    return (outer(x) + inner(x)) / 2


def half_upper(x):
    """Half the width of the upper where it meets the sole."""
    a = (inner(x) - outer(x)) / 2 - lean(x) - 0.0022
    x0, x1 = HEEL_ROUND
    if x > x0:
        t = min(1.0, (x - x0) / (x1 - x0))
        a0 = (inner(x0) - outer(x0)) / 2 - lean(x0) - 0.0022
        a = min(a, a0 * math.sqrt(max(0.0, 1 - t * t)))
    return max(a, 0.0)


def base(x):
    """Height at which the upper disappears into the midsole."""
    return rim(x) - 0.002


def surface(x, y):
    """Height of the closed part of the upper (toe box and instep) at a point of the plan."""
    a = half_upper(x)
    r = min(1.0, abs(y - centre(x)) / a) if a > 1e-6 else 1.0
    phi = math.acos(r ** (1.0 / peak(x)))
    return base(x) + (crown(x) - base(x)) * math.sin(phi) ** 0.78


# ---- mesh helpers ---------------------------------------------------------------
class Pen:
    """
    Collects one shoe's geometry into meshes shared by the pair, one per material.
    Points are given in the shoe's own frame; `m` moves them into the room, and
    a mirrored shoe has its faces turned over so they still face out.
    """

    def __init__(self, kit, meshes, m):
        self.kit = kit
        self.meshes = meshes
        self.m = m
        self.flip = m.determinant() < 0

    def mesh(self, key):
        if key not in self.meshes:
            bm = bmesh.new()
            self.kit.uv_layer(bm)
            self.meshes[key] = bm
        return self.meshes[key]

    def face(self, bm, verts, uvs=None):
        if len(set(verts)) < 3:
            return None
        if self.flip:
            verts = list(reversed(verts))
            uvs = list(reversed(uvs)) if uvs else None
        try:
            f = bm.faces.new(verts)
        except ValueError:
            return None
        if uvs:
            layer = self.kit.uv_layer(bm)
            for loop, uv in zip(f.loops, uvs):
                loop[layer].uv = uv
        return f

    def sheet(self, key, rows, closed=False, pick=None, uvs=None):
        """
        Skin rows of points. Each row runs clockwise about the direction the rows
        advance in (for the sole: outer side, up, over the top, down the inner
        side, with the rows going toe to heel). `pick(i, k)` chooses which quads
        this mesh gets; `uvs[i][k]` are texture coordinates.
        """
        bm = self.mesh(key)
        n = len(rows[0])
        span = n if closed else n - 1
        made = {}

        def vert(i, k):
            if (i, k) not in made:
                made[(i, k)] = bm.verts.new(self.m @ Vector(rows[i][k]))
            return made[(i, k)]

        for i in range(len(rows) - 1):
            for k in range(span):
                k2 = (k + 1) % n
                if pick and not pick(i, k):
                    continue
                corners = ((i, k), (i + 1, k), (i + 1, k2), (i, k2))
                # Skip corners that coincide (rows close to a point at the toe and heel).
                keep = []
                for c in corners:
                    p = Vector(rows[c[0]][c[1]])
                    if all((p - Vector(rows[o[0]][o[1]])).length > 1e-6 for o in keep):
                        keep.append(c)
                if len(keep) < 3:
                    continue
                self.face(bm, [vert(*c) for c in keep], [uvs[c[0]][c[1]] for c in keep] if uvs else None)

    def tube(self, key, rings):
        """A closed solid skinned through rings of points (any winding), with flat ends."""
        def middle(r):
            return sum((Vector(p) for p in r), Vector()) / len(r)

        i = len(rings) // 2
        path = middle(rings[min(i + 1, len(rings) - 1)]) - middle(rings[i - 1])     # the way the rings advance there
        ring = [Vector(p) for p in rings[i]]
        mid = middle(ring)
        area = sum(((ring[k] - mid).cross(ring[(k + 1) % len(ring)] - mid) for k in range(len(ring))), Vector())
        if area.dot(path) > 0:                       # make it clockwise about the path
            rings = [list(reversed(r)) for r in rings]
        bm = self.mesh(key)
        vs = [[bm.verts.new(self.m @ Vector(p)) for p in r] for r in rings]
        n = len(rings[0])
        for i in range(len(vs) - 1):
            for k in range(n):
                k2 = (k + 1) % n
                self.face(bm, [vs[i][k], vs[i + 1][k], vs[i + 1][k2], vs[i][k2]])
        self.face(bm, list(vs[0]))
        self.face(bm, list(reversed(vs[-1])))

    def ribbon(self, key, points, ups, width, thick):
        """A flat strip (a lace, a webbing loop) along `points`, lying on the side its `ups` point away from."""
        rings = []
        n = len(points)
        for i, p in enumerate(points):
            t = (points[min(i + 1, n - 1)] - points[max(i - 1, 0)]).normalized()
            u = (ups[i] - t * ups[i].dot(t)).normalized()
            s = t.cross(u)
            rings.append([p - s * width / 2, p + s * width / 2, p + s * width / 2 + u * thick, p - s * width / 2 + u * thick])
        self.tube(key, rings)

    def block(self, key, corners_low, height):
        """A small solid standing on four points (given in order round the base), `height` tall along z."""
        low = [Vector(p) for p in corners_low]
        top = [p + Vector((0, 0, height)) for p in low]
        self.tube(key, [low, top])


# ---- one shoe -------------------------------------------------------------------
def sole_ring(x):
    """Cross-section of the midsole at x: up the outer wall, across the top, down the inner wall."""
    g = ground(x)
    zb, zt = g + OUTSOLE, rim(x)
    th = zt - zb
    half = (inner(x) - outer(x)) / 2
    squeeze = min(1.0, half / 0.016)          # the wall's insets shrink where the sole closes to a point
    deep = min(1.0, max(0.0, (th - 0.008) / 0.012))   # no sculpting where the wall is thin
    gd, pr, ln = groove(x) * deep, recess(x) * deep, lean(x)
    zr = zb + line_at(x) * th
    foot = g + OUTSOLE + stack(x)
    cap = lerp(min(zt - 0.003, foot - 0.002), zt - 0.0015, step(0.262, 0.274, x))
    wall = [
        (0.0050, zb),
        (0.0012, zb + 0.20 * th),
        (0.0, zb + 0.42 * th),
        (0.0002, max(zr - 0.0015 * deep - 0.0002, zb + 0.46 * th)),
        (gd + 0.0003, max(zr, zb + 0.50 * th)),
        (pr + 0.0005 + ln * 0.6, min(max(zr, zb + 0.50 * th) + 0.0020 * deep + 0.0003, zt - 0.0006)),
        (pr * 0.6 + ln, zt),
        (ln + 0.0060, zt - 0.0008),
        (ln + 0.0140, cap),
    ]
    out = [(x, outer(x) + d * squeeze, z) for d, z in wall]
    inn = [(x, inner(x) - d * squeeze, z) for d, z in wall]
    return out + list(reversed(inn))


def build_sole(pen):
    """Midsole (foam, with its grey side panel and the line under it) and outsole."""
    rows = [sole_ring(x) for x in SOLE_X]

    def kind(i, k):
        """Which material a quad of the ring gets. Round a ring: 0-7 outer wall, 8 top, 9-16 inner wall, 17 underside."""
        xm = (SOLE_X[i] + SOLE_X[i + 1]) / 2
        if xm < 0.0085 and k != 8:
            return "rubber"                     # the outsole wraps up over the very tip of the toe
        side = k if k < 8 else 16 - k           # 0 at the bottom of a wall ... 7 at its inner rim
        if k in (8, 17) or side > 5:
            return "foam"
        if PANEL[0] < xm < PANEL[1]:
            if side in (3, 4):
                return "line"
            if side == 5:
                return "panel"
        return "foam"

    for key in ("foam", "panel", "line", "rubber"):
        pen.sheet(key, rows, closed=True, pick=lambda i, k, key=key: kind(i, k) == key)

    # Outsole: a thin rubber sheet under the foam ...
    slab = []
    for x in SOLE_X:
        g = ground(x)
        half = (inner(x) - outer(x)) / 2
        s = min(1.0, half / 0.016)
        slab.append([(x, outer(x) + 0.0052 * s, g + 0.0013), (x, outer(x) + 0.0044 * s, g + OUTSOLE + 0.0004),
                     (x, inner(x) - 0.0044 * s, g + OUTSOLE + 0.0004), (x, inner(x) - 0.0052 * s, g + 0.0013)])
    pen.sheet("rubber", slab, closed=True)

    # ... and the waffle lugs along both edges and across the toe and heel.
    lug, pitch, tall = 0.0074, 0.0106, 0.0019
    x = 0.014
    k = 0
    while x < 0.279:
        x0, x1 = x - lug / 2, x + lug / 2
        for side, edge in ((1, outer), (-1, inner)):          # side: which way is inward from that edge
            depth = 0.0105 if k % 2 == 0 else 0.0085
            a0, a1 = edge(x0) + side * 0.0050, edge(x1) + side * 0.0050
            low = [(x0, a0, ground(x0)), (x1, a1, ground(x1)), (x1, a1 + side * depth, ground(x1)), (x0, a0 + side * depth, ground(x0))]
            if (inner(x) - outer(x)) > 2 * depth + 0.014:
                pen.block("rubber", low, tall)
        x += pitch
        k += 1
    for x, w in ((0.0075, 0.6), (0.284, 0.55)):
        x0, x1 = x - lug / 2, x + lug / 2
        c, h = centre(x), (inner(x) - outer(x)) / 2 * w
        pen.block("rubber", [(x0, c - h, ground(x0)), (x1, c - h, ground(x1)), (x1, c + h, ground(x1)), (x0, c + h, ground(x0))], tall)


def dome_row(x, shrink=1.0, at=None):
    """Cross-section of the closed part of the upper: 27 points, outer wall, top, inner wall."""
    a, c, b = half_upper(x), centre(x), base(x)
    h = crown(x) - b
    p, q = peak(x), 0.78
    gap = lerp(0.42 * a, min(lace_gap(x), 0.8 * a), step(0.065, 0.09, x))
    phi_e = math.acos((gap / a) ** (1.0 / p))
    half = []                                   # from the sole up to the crown: (distance from the centre, height)
    for j in range(9):
        phi = phi_e * (j / 9) ** (1.0 / q)
        half.append((a * math.cos(phi) ** p, b + h * math.sin(phi) ** q))
    for k in range(5):
        r = gap * (1 - k / 4)
        phi = math.acos((r / a) ** (1.0 / p)) if r > 0 else math.pi / 2
        half.append((r, b + h * math.sin(phi) ** q))
    pts = [(c - r, z) for r, z in half] + [(c + r, z) for r, z in reversed(half[:-1])]
    xx = x if at is None else at
    return [(xx, c + (y - c) * shrink, b + (z - b) * shrink) for y, z in pts]


def collar_row(x):
    """Cross-section through the ankle opening: up the outside, over the padded rim, down the lining, across the insole."""
    a, c, b = half_upper(x), centre(x), base(x)
    top = collar(x)
    wr = min(mouth(x), a * 0.97)
    floor = ground(x) + OUTSOLE + stack(x) + 0.001
    half = []
    lean_in = lerp(1.25, 0.75, step(0.19, 0.245, x))               # tent-like by the laces, squarer round the heel
    for s in (0.0, 0.14, 0.28, 0.42, 0.56, 0.70, 0.82, 0.92):
        phi = math.pi / 2 * s ** (1.0 / 0.78)
        half.append((wr + (a - wr) * math.cos(phi) ** lean_in, b + (top - 0.003 - b) * math.sin(phi) ** 0.78))
    half.append((wr, top - 0.003))                                  # outer shoulder of the roll
    half.append((max(wr - 0.0045, 0.0), top))                      # the rim
    hole = max(wr - 0.0088, 0.0)                                   # half the width of the opening itself
    if x > PILLOW[0]:
        t = min(1.0, (x - PILLOW[0]) / (PILLOW[1] - PILLOW[0]))
        hole *= math.sqrt(1 - t * t)
    if hole > 0:
        half.append((hole, top - 0.0035))                          # inner shoulder
        half.append((max(hole - 0.0007, 0.0), max(top - 0.022, floor + 0.006)))   # lining
        half.append((max(hole - 0.0017, 0.0) * 0.92, floor))       # edge of the insole
        half.append((0.0, floor))
    else:
        half += [(0.0, top - 0.0035)] * 4                          # behind the opening: solid padding
    pts = [(x, c - r, z) for r, z in half] + [(x, c + r, z) for r, z in reversed(half[:-1])]
    # Just behind the laces the walls ease from the instep's shape into the collar's.
    t = step(OPENING - 0.002, 0.201, x)
    if t < 1:
        front = dome_row(x)
        for j in list(range(10)) + list(range(17, 27)):
            pts[j] = tuple(lerp(f, p, t) for f, p in zip(front[j], pts[j]))
    return pts


def wall_point(x, z):
    """The point of the midsole's outer wall at height z."""
    ring = sole_ring(x)[:7]
    for (_, y0, z0), (_, y1, z1) in zip(ring, ring[1:]):
        if z <= z1:
            return Vector((x, lerp(y0, y1, (z - z0) / (z1 - z0)) if z1 > z0 else y0, z))
    return Vector(ring[-1])


def build_pod(pen):
    """
    The outline of the cushioning unit's window, moulded into the outer wall of
    the forefoot: a long rounded rectangle (no lettering in it).
    """
    x0, x1 = 0.050, 0.107
    pts, ups = [], []
    for i in range(33):
        a = 2 * math.pi * i / 32
        cx = math.copysign(abs(math.cos(a)) ** 0.4, math.cos(a))
        cz = math.copysign(abs(math.sin(a)) ** 0.4, math.sin(a))
        x = (x0 + x1) / 2 + (x1 - x0) / 2 * cx
        zb, zt = ground(x) + OUTSOLE, rim(x)
        z = zb + (0.41 + 0.19 * cz) * (zt - zb)
        p = wall_point(x, z)
        e = 0.0012
        n = (wall_point(x + e, z) - wall_point(x - e, z)).cross(wall_point(x, z + e) - wall_point(x, z - e)).normalized()
        if n.y > 0:
            n = -n
        pts.append(p - n * 0.0001)
        ups.append(n)
    pen.ribbon("line", pts, ups, 0.0013, 0.0005)


def build_upper(pen):
    """The upper as one textured sheet: a rounded cap at the toe, the closed rows, then the rows through the opening."""
    xs = [0.002] + DOME_X + COLLAR_X
    rows = [dome_row(DOME_X[0], shrink=0.06, at=0.002)] + [dome_row(x) for x in DOME_X] + [collar_row(x) for x in COLLAR_X]
    n = len(rows[0])
    uvs = [[(x / LENGTH, k / (n - 1)) for k in range(n)] for x in xs]
    pen.sheet("upper", rows, uvs=uvs)


def tongue_path():
    """The part of the tongue that stands clear of the laces: (x, z of its middle, half width, thickness)."""
    s0, s1 = surface(0.160, centre(0.160)), surface(0.168, centre(0.168))
    return [(0.160, s0 - 0.005, 0.0190, 0.0040), (0.168, s1 - 0.001, 0.0215, 0.0062), (0.175, 0.1112, 0.0235, 0.0080),
            (0.182, 0.1172, 0.0245, 0.0086), (0.187, 0.1218, 0.0232, 0.0074), (0.1898, 0.1242, 0.0185, 0.0046), (0.1908, 0.1250, 0.0110, 0.0022)]


def tongue_top(x, y):
    """Height of the tongue's outer face, or None where there is no tongue."""
    path = tongue_path()
    if not path[0][0] <= x <= path[-1][0]:
        return None
    for (x0, z0, w0, t0), (x1, z1, w1, t1) in zip(path, path[1:]):
        if x <= x1:
            f = (x - x0) / (x1 - x0)
            z, w, t = lerp(z0, z1, f), lerp(w0, w1, f) * WIDTH, lerp(t0, t1, f)
            r = abs(y - centre(x)) / w
            if r >= 1:
                return None
            return z + t / 2 * (0.4 + 0.6 * math.sqrt(1 - r ** 4)) - 0.006 * r * r
    return None


def lace_height(x, y):
    """The surface a lace lies on: the upper, or the tongue where that is proud of it."""
    z = surface(x, y)
    t = tongue_top(x, y)
    return max(z, t) if t is not None else z


def lace_normal(x, y):
    """Which way that surface faces."""
    e = 0.0015
    dx = (lace_height(x + e, y) - lace_height(x - e, y)) / (2 * e)
    dy = (lace_height(x, y + e) - lace_height(x, y - e)) / (2 * e)
    return Vector((-dx, -dy, 1.0)).normalized()


def build_tongue(pen):
    """The padded top of the tongue, standing up behind the laces, and its label."""
    path = tongue_path()
    rings = []
    for i, (x, z, w, t) in enumerate(path):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        tangent = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized()
        out = Vector((-tangent.z, 0, tangent.x))        # the tongue's outer face looks up and toward the toe
        w *= WIDTH
        c = centre(x)
        top, under = [], []
        for k in range(9):
            r = -1 + 2 * k / 8
            mid = Vector((x, c + r * w, z)) - out * (0.006 * r * r)     # it wraps a little round the instep
            puff = t / 2 * (0.4 + 0.6 * math.sqrt(max(0.0, 1 - r ** 4)))      # padded, with a rolled edge
            top.append(mid + out * puff)
            under.append(mid - out * puff)
        rings.append(top + list(reversed(under)))
    pen.tube("tongue", rings)

    # A small woven label near the top of the tongue (blank: no name on it).
    (x0, z0, _, t0), (x1, z1, _, t1) = path[3], path[4]
    tangent = Vector((x1 - x0, 0, z1 - z0)).normalized()
    out = Vector((-tangent.z, 0, tangent.x))
    mid = Vector(((x0 + x1) / 2 - 0.001, centre(x0), (z0 + z1) / 2)) - tangent * 0.001 + out * ((t0 + t1) / 4 - 0.0002)
    hw, hl = 0.0085 * WIDTH, 0.0045
    y = Vector((0, 1, 0))
    low = [mid - tangent * hl - y * hw, mid + tangent * hl - y * hw, mid + tangent * hl + y * hw, mid - tangent * hl + y * hw]
    pen.tube("trim", [low, [p + out * 0.0009 for p in low]])


def build_laces(pen):
    """Flat laces: a bar across each pair of eyelets, and a bow."""
    def on_surface(x, y, lift):
        return Vector((x, y, lace_height(x, y))) + lace_normal(x, y) * lift

    def strip(a, b, lift=0.0006, hump=0.0, steps=6, width=0.0058):
        pts, ups = [], []
        for i in range(steps + 1):
            f = i / steps
            x, y = lerp(a[0], b[0], f), lerp(a[1], b[1], f)
            pts.append(on_surface(x, y, lift + hump * math.sin(math.pi * f)))
            ups.append(lace_normal(x, y))
        pen.ribbon("lace", pts, ups, width, 0.0014)

    holes = []
    for x in EYELETS:
        e = lace_gap(x) + 0.0018
        holes.append(((x, centre(x) - e), (x, centre(x) + e)))
    # Flat laces show as a ladder of bars: each crosses over the tongue and dives under the eyestay.
    for left, right in holes:
        strip(left, right, hump=0.0006)

    # The bow, tied over the base of the tongue: a knot, two loops and two loose ends.
    kx = EYELETS[-1] + 0.0050
    kc = centre(kx)
    knot = on_surface(kx, kc, 0.0018)
    n = lace_normal(kx, kc)
    t = Vector((1, 0, 0)) - n * n.x
    t.normalize()
    s = n.cross(t)
    low = [knot - t * 0.0040 - s * 0.0050, knot + t * 0.0040 - s * 0.0050, knot + t * 0.0040 + s * 0.0050, knot - t * 0.0040 + s * 0.0050]
    pen.tube("lace", [low, [p + n * 0.0014 + (p - knot) * -0.25 for p in low], [p + n * 0.0036 + (p - knot) * -0.35 for p in low]])
    for side in (-1, 1):
        w = WIDTH * side
        # A loop lying forward and outward over the laces, teardrop-shaped.
        reach, spread = Vector((-0.74, 0.67 * side)) * 0.027, Vector((0.67 * side, 0.74)) * 0.0062
        flat = []
        for i in range(15):
            a = 2 * math.pi * i / 14
            q = Vector((kx - 0.0015, kc + 0.003 * side)) + reach * (1 - math.cos(a)) / 2 + spread * math.sin(a) * math.sin(a / 2)
            flat.append((q.x, kc + (q.y - kc) * WIDTH))
        high = [lace_height(x, y) for x, y in flat]
        norm = [lace_normal(x, y) for x, y in flat]
        pts, ups = [], []
        for i, (x, y) in enumerate(flat):                 # even out the steps where the loop crosses the laces
            near = range(max(i - 2, 0), min(i + 3, len(flat)))
            z = sum(high[k] for k in near) / len(near)
            pts.append(Vector((x, y, max(z, high[i]) + 0.0032)))
            ups.append(sum((norm[k] for k in near), Vector()).normalized())
        pen.ribbon("lace", pts, ups, 0.0050, 0.0013)
        # A short loose end falling over the side of the upper.
        end = [(kx, 0.005), (kx - 0.002, 0.014), (kx - 0.005, 0.023), (kx - 0.009, 0.0300)]
        pts = [on_surface(x, kc + y * w, 0.0012) for x, y in end]
        ups = [lace_normal(x, kc + y * w) for x, y in end]
        pen.ribbon("lace", pts, ups, 0.0050, 0.0013)


def build_pull_tab(pen):
    """A webbing loop at the back of the heel, from the heel's back face over into the collar."""
    c = centre(0.275)
    # It lies close to the heel: seen from the side, a loop that stands well clear reads as a wire hook.
    path = [(0.2768, 0.084), (0.2777, 0.093), (0.2779, 0.101), (0.2771, 0.1075), (0.2751, 0.1125), (0.2722, 0.1156),
            (0.2691, 0.1158), (0.2669, 0.1133), (0.2661, 0.1085)]
    pts = [Vector((x, c, z)) for x, z in path]
    ups = []
    for i in range(len(pts)):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ups.append(Vector((t.z, 0, -t.x)))              # away from the heel
    pen.ribbon("trim", pts, ups, 0.0105, 0.0015)


def build(kit):
    """The pair, on the lower shelf."""
    z0 = kit.SHELF["shelf_b"]
    meshes = {}
    for pose in POSES:
        m = Matrix.Translation((pose["origin"][0], pose["origin"][1], z0)) @ Matrix.Rotation(math.radians(pose["turn"]), 4, "Z")
        if pose["mirror"]:
            m = m @ Matrix.Diagonal((1.0, -1.0, 1.0, 1.0))
        pen = Pen(kit, meshes, m)
        build_sole(pen)
        build_pod(pen)
        build_upper(pen)
        build_tongue(pen)
        build_laces(pen)
        build_pull_tab(pen)

    materials = {
        "upper": (kit.mat("shoes_upper", "#f4f4f0", 0.88, image_path="blender/textures/shoes_upper.png"), 50),
        "foam": (kit.mat("shoes_foam", "#e9e7df", 0.58), 50),
        "panel": (kit.mat("shoes_panel", "#cdd0d2", 0.5), 50),
        "line": (kit.mat("shoes_line", "#a6a9ab", 0.6), 50),
        "rubber": (kit.mat("shoes_rubber", "#161617", 0.78), 35),
        "tongue": (kit.mat("shoes_tongue", "#ecece8", 0.9), 60),
        "lace": (kit.mat("shoes_lace", "#f7f7f3", 0.85), 40),
        "trim": (kit.mat("shoes_trim", "#1b1b1d", 0.6), 40),
    }
    for key, bm in meshes.items():
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        material, angle = materials[key]
        obj = kit.obj_from_bmesh("shoes_" + key, bm)
        kit.add(obj, group="objects", material=material, smooth=angle)
