"""
Books on top of the bookshelf: one row of upright hardbacks, spines to the
viewer, held between two black steel bookends. The three in the middle are the
course books (Stat 110, Chinese Bx, Multivariable Calculus).

Spots, and what each does when the visitor opens the row:
  books_left      the books left of the course books and the left bookend; slides left
  book_stat110    |
  book_chinesebx  | each turns a quarter turn to show its front cover; the
  book_multivar   | three covers end up side by side, centred on COURSE_X
  books_right     the books right of the course books and the right bookend; slides right

A book is modelled in its own frame (x from the spine to the fore-edge, y its
thickness with the front cover at -y, z up from its foot) and then moved into
the room. Standing in the row its front cover is on its right-hand side, so a
quarter turn clockwise (seen from above) brings the cover round to the viewer
with the spine on the left. The spine textures and the Multivariable Calculus
cover come from blender/tools/make_spines.py; keep ROW here in step with BOOKS
there.
"""
import math

import bmesh
from mathutils import Matrix

BOARD = 0.0026        # cover board thickness
SQUARE = 0.0035       # how far the covers overhang the pages
DECAL = 0.0003
BULGE = 0.0035        # how far the rounded spine stands out
JOINT = 0.0095        # the groove where a board hinges; the flat cover starts here

TEAL = "#0e4552"      # the Multivariable Calculus book's cloth (as in make_spines.py)

# key, thickness, height, depth (spine to fore-edge), cover colour, pushed back from the front by, spot
ROW = [
    ("ml",         0.031, 0.250, 0.190, "#2b2f36", 0.004, "books_left"),
    ("linalg",     0.027, 0.228, 0.160, "#6e1f24", 0.008, "books_left"),
    ("micro",      0.038, 0.236, 0.185, "#c99a2e", 0.003, "books_left"),
    ("stat110",    0.038, 0.242, 0.165, "#1d3f86", 0.000, "book_stat110"),
    ("chinesebx",  0.030, 0.236, 0.165, "#f2e6cd", 0.000, "book_chinesebx"),
    ("multivar",   0.040, 0.245, 0.165, TEAL,      0.000, "book_multivar"),
    ("algorithms", 0.025, 0.212, 0.150, "#24482f", 0.009, "books_right"),
    ("analysis",   0.030, 0.240, 0.172, "#efe5cc", 0.003, "books_right"),
    ("writing",    0.020, 0.222, 0.148, "#4a6a8a", 0.007, "books_right"),
]
COURSE = ("book_stat110", "book_chinesebx", "book_multivar")
SLUMPED = "algorithms"      # this one leans on its right-hand neighbour
SLUMP = math.radians(2.2)

COURSE_X = -0.88      # the middle of the three course books, shelved and open
ROW_FRONT = -0.024    # Y of the foremost spines
GAP = 0.0012          # between neighbours in the row
COURSE_GAP = 0.002    # either side of a course book, which swells a little when hovered
LIFT = 0.001          # a course book stands this far clear of the shelf

# The open pose.
COVER_GAP = 0.012     # between the turned covers
COVER_FRONT = -0.020  # Y of the turned front covers
PART = 0.014          # between the outer covers and the books that slid aside
LIMITS = (-1.27, -0.50)   # everything stays inside this span of X when open
REST = (-1.06, -0.72)     # and inside this one when shelved

# The bookends: bent sheet steel, the foot lying under the books it holds.
END_TH, END_UP, END_W, END_R = 0.0016, 0.165, 0.125, 0.004


def book(kit, name, w, h, t, cover, spine=None, wrap=0.0, bulge=BULGE, spot=None, pages_mat=None):
    """
    A hardcover book in its own frame. `spine` is a second material for a
    quarter binding that wraps `wrap` metres onto the boards.
    Returns (objects, spine arc radius, arc centre x, arc half angle).
    """
    rc = (t * t / 4 + bulge * bulge) / (2 * bulge)
    cx = rc - bulge
    phi0 = math.asin((t / 2) / rc)
    seg = 8
    outer, inner, is_spine = [], [], []

    def pair(o, i, s):
        outer.append(o)
        inner.append(i)
        is_spine.append(s)

    # front board, from the fore-edge to the spine
    pair((w, -t / 2), (w, -t / 2 + BOARD), False)
    if wrap:
        pair((wrap, -t / 2), (wrap, -t / 2 + BOARD), True)
    # the joint: a shallow groove where the board hinges
    pair((0.009, -t / 2), (0.009, -t / 2 + BOARD), True)
    pair((0.0065, -t / 2 + 0.0011), (0.0065, -t / 2 + BOARD), True)
    pair((0.004, -t / 2), (0.004, -t / 2 + BOARD), True)
    for k in range(seg + 1):
        phi = -phi0 + 2 * phi0 * k / seg
        pair((cx - rc * math.cos(phi), rc * math.sin(phi)),
             (cx - (rc - BOARD) * math.cos(phi), (rc - BOARD) * math.sin(phi) * (t / 2 - BOARD) / (t / 2) * rc / (rc - BOARD)), True)
    pair((0.004, t / 2), (0.004, t / 2 - BOARD), True)
    pair((0.0065, t / 2 - 0.0011), (0.0065, t / 2 - BOARD), True)
    pair((0.009, t / 2), (0.009, t / 2 - BOARD), True)
    if wrap:
        pair((wrap, t / 2), (wrap, t / 2 - BOARD), True)
    pair((w, t / 2), (w, t / 2 - BOARD), False)

    bm = bmesh.new()
    kit.uv_layer(bm)
    n = len(outer)
    vo = [[bm.verts.new((x, y, z)) for x, y in outer] for z in (0.0, h)]
    vi = [[bm.verts.new((x, y, z)) for x, y in inner] for z in (0.0, h)]
    for i in range(n - 1):
        faces = [
            bm.faces.new([vo[0][i], vo[0][i + 1], vo[1][i + 1], vo[1][i]]),      # outside
            bm.faces.new([vi[0][i + 1], vi[0][i], vi[1][i], vi[1][i + 1]]),      # inside
            bm.faces.new([vo[1][i], vo[1][i + 1], vi[1][i + 1], vi[1][i]]),      # head
            bm.faces.new([vo[0][i + 1], vo[0][i], vi[0][i], vi[0][i + 1]]),      # tail
        ]
        if spine is not None and is_spine[i] and is_spine[i + 1]:
            for f in faces:
                f.material_index = 1
    bm.faces.new([vo[0][0], vo[1][0], vi[1][0], vi[0][0]])                       # board edges
    bm.faces.new([vo[1][n - 1], vo[0][n - 1], vi[0][n - 1], vi[1][n - 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cover_obj = kit.obj_from_bmesh(name + "_cover", bm)
    # Slots are filled here rather than by kit.add, which would reset the faces' material indices.
    cover_obj.data.materials.append(cover)
    if spine is not None:
        cover_obj.data.materials.append(spine)
    kit.add(cover_obj, group="objects", spot=spot, smooth=30, bevel=0.0005)

    # the page block, set back from the board edges on three sides
    x0 = 0.0022
    x1 = w - SQUARE
    pages = kit.box(name + "_pages", (x1 - x0, t - 2 * BOARD, h - 2 * SQUARE), ((x0 + x1) / 2, 0, h / 2), uv_axis="y")
    kit.add(pages, group="objects", spot=spot, material=pages_mat)
    return [cover_obj, pages], rc, cx, phi0


def spine_label(kit, name, h, rc, cx, phi0, material, spot=None):
    """A strip hugging the rounded spine, carrying the spine's texture."""
    bm = bmesh.new()
    uv = kit.uv_layer(bm)
    seg = 8
    r = rc + DECAL
    cols = []
    for k in range(seg + 1):
        phi = phi0 - 2 * phi0 * k / seg          # from +y to -y: left to right as the reader sees the spine
        x, y = cx - r * math.cos(phi), r * math.sin(phi)
        cols.append((bm.verts.new((x, y, 0.0006)), bm.verts.new((x, y, h - 0.0006))))
    for k in range(seg):
        f = bm.faces.new([cols[k][0], cols[k + 1][0], cols[k + 1][1], cols[k][1]])
        for loop, (u, v) in zip(f.loops, ((k / seg, 0), ((k + 1) / seg, 0), ((k + 1) / seg, 1), (k / seg, 1))):
            loop[uv].uv = (u, v)
    obj = kit.obj_from_bmesh(name, bm)
    kit.add(obj, group="objects", spot=spot, material=material, smooth=60)
    return obj


def bookend(kit, name, x, side, foot, top, y, material, spot):
    """
    A pressed-steel bookend: an upright with rounded top corners, bent at the
    foot into a plate the books stand on. The upright's outer face is at `x`;
    `side` is +1 when the foot runs to the right of it, -1 to the left.
    """
    th, up, half, r = END_TH, END_UP, END_W / 2, END_R
    corner = 0.016
    # stations along the sheet: (outer x, outer z, inner x, inner z, half width)
    stations = [(foot, 0.0, foot, th, half)]
    for k in range(7):
        a = math.pi * 1.5 - (math.pi / 2) * k / 6          # the bend, from the foot round into the upright
        stations.append((r + th + (r + th) * math.cos(a), r + th + (r + th) * math.sin(a),
                         r + th + r * math.cos(a), r + th + r * math.sin(a), half))
    for k in range(7):
        a = (math.pi / 2) * k / 6                           # the rounded top corners
        z = up - corner + corner * math.sin(a)
        stations.append((0.0, z, th, z, half - corner + corner * math.cos(a)))
    bm = bmesh.new()
    kit.uv_layer(bm)
    rings = [[bm.verts.new((side * xo, -w, zo)), bm.verts.new((side * xo, w, zo)),
              bm.verts.new((side * xi, w, zi)), bm.verts.new((side * xi, -w, zi))] for xo, zo, xi, zi, w in stations]
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = kit.obj_from_bmesh(name, bm, location=(x, y, top))
    move([obj], Matrix.Identity(4))
    kit.add(obj, group="objects", spot=spot, material=material, smooth=30, bevel=0.0004)
    return obj


def move(objs, m):
    for o in objs:
        o.data.transform(m @ o.matrix_basis)
        o.matrix_basis = Matrix.Identity(4)
        o.data.update()


def extent(objs):
    """Bounding box of some objects (already moved into the room): (lo, hi), each an (x, y, z)."""
    pts = [v.co for o in objs for v in o.data.vertices]
    return ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)])


def build(kit):
    top = kit.SHELF["top"]
    pages_mat = kit.mat("books_pages", "#ece4d0", 0.85, image_path="blender/textures/books_pages.png")
    steel = kit.mat("books_bookend", "#17181a", 0.38)
    steel["no_outline"] = 1     # the website leaves it out of the white outline: a sheet seen edge-on would get a slab
    spots = {}

    # ---- where each book stands -------------------------------------------------
    # The course books are centred on COURSE_X; the others are packed against them.
    course = [b for b in ROW if b[6] in COURSE]
    x = COURSE_X - (sum(b[1] for b in course) + COURSE_GAP * (len(course) - 1)) / 2
    first = next(i for i, b in enumerate(ROW) if b[6] in COURSE)
    left = {}
    for b in ROW[first:first + len(course)]:
        left[b[0]] = x
        x += b[1] + COURSE_GAP
    for b in ROW[first + len(course):]:
        left[b[0]] = x
        x += b[1] + (b[2] * math.sin(SLUMP) + 0.0004 if b[0] == SLUMPED else GAP)
    right_end = x - GAP
    x = left[ROW[first][0]] - COURSE_GAP
    for b in reversed(ROW[:first]):
        x -= b[1]
        left[b[0]] = x
        x -= GAP
    left_end = x + GAP

    # ---- the books ---------------------------------------------------------------
    for key, t, h, d, colour, back, spot in ROW:
        is_course = spot in COURSE
        spine_mat, wrap = None, 0.0
        if key == "stat110":
            cover = kit.mat("books_stat110_cover", colour, 0.42, coat=0.25)
            spine_colour = colour
        elif key == "chinesebx":
            # cream boards, quarter bound in maroon cloth
            cover = kit.mat("books_chinesebx_cover", colour, 0.55)
            spine_colour = "#6b1a1f"
            spine_mat, wrap = kit.mat("books_chinesebx_spine", spine_colour, 0.6, sheen=0.2), 0.024
        elif key == "multivar":
            cover = kit.mat("books_multivar_cloth", colour, 0.45, coat=0.2)
            spine_colour = colour
        else:
            cover = kit.mat(f"books_cover_{key}", colour, 0.62, sheen=0.15)
            spine_colour = colour
        objs, rc, cx, phi0 = book(kit, f"books_{key}", d, h, t, cover, spine=spine_mat, wrap=wrap, spot=spot, pages_mat=pages_mat)
        objs.append(spine_label(kit, f"books_{key}_spine", h, rc, cx, phi0,
                                kit.mat(f"books_spine_{key}", spine_colour, 0.55 if is_course else 0.62,
                                        image_path=f"blender/textures/books_spine_{key}.png", sheen=0.15), spot=spot))

        # what is on the front cover (local -y), a hair above the board
        if key == "stat110":
            sw, ratio = 0.138, 714 / 1024
            decal = kit.quad(f"books_{key}_sticker", sw, sw * ratio, location=((JOINT + d) / 2, -t / 2 - DECAL, h * 0.60))
            kit.add(decal, group="objects", spot=spot,
                    material=kit.mat("books_book_stat110_sticker", rough=0.45, image_path="public/stickers/stat110.png", alpha=True))
            objs.append(decal)
        elif key == "chinesebx":
            sw, ratio = 0.128, 694 / 640
            decal = kit.quad(f"books_{key}_sticker", sw, sw * ratio, location=((0.024 + d) / 2 + 0.001, -t / 2 - DECAL, h * 0.54))
            kit.add(decal, group="objects", spot=spot,
                    material=kit.mat("books_book_chinesebx_sticker", rough=0.45, image_path="public/stickers/chinesebx.png", alpha=True))
            objs.append(decal)
        elif key == "multivar":
            # the printed cover: the whole board from the joint to the fore-edge
            edge = 0.0006
            decal = kit.quad(f"books_{key}_front", d - JOINT - edge, h - 2 * edge,
                             location=((JOINT + d - edge) / 2, -t / 2 - DECAL, h / 2))
            kit.add(decal, group="objects", spot=spot,
                    material=kit.mat("books_multivar_front", colour, 0.42, image_path="blender/textures/books_cover_multivar.png", coat=0.2))
            objs.append(decal)

        # Into the row: local x (spine -> fore-edge) points at the wall, thickness runs along X.
        # The course books stand just clear of the shelf; the others stand on their bookend's foot.
        z = top + (LIFT if is_course else END_TH + 0.0002)
        y = ROW_FRONT + back + BULGE
        m = Matrix.Translation((left[key] + t / 2, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
        if key == SLUMPED:
            m = Matrix.Translation((left[key] + t / 2, y, z + (t / 2) * math.sin(SLUMP))) \
                @ Matrix.Rotation(SLUMP, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z")
        move(objs, m)
        spots.setdefault(spot, []).extend(objs)

    # ---- the bookends -------------------------------------------------------------
    y = ROW_FRONT + 0.008 + END_W / 2
    gap = 0.0004
    inner_l = left[ROW[first][0]] - COURSE_GAP                       # right edge of the left-hand books
    inner_r = left[ROW[first + len(course)][0]]                      # left edge of the right-hand books
    spots["books_left"].append(bookend(kit, "books_bookend_left", left_end - gap - END_TH, +1,
                                       inner_l - 0.003 - (left_end - gap - END_TH), top, y, steel, "books_left"))
    spots["books_right"].append(bookend(kit, "books_bookend_right", right_end + gap + END_TH, -1,
                                        (right_end + gap + END_TH) - (inner_r + 0.003), top, y, steel, "books_right"))

    # ---- the open pose ---------------------------------------------------------------
    # Each course book turns about the middle of its bounding box, so its cover ends up as
    # wide as the book is deep. The covers are spaced COVER_GAP apart about COURSE_X, and
    # the two groups slide far enough to leave PART beside the outer covers.
    boxes = {spot: extent(objs) for spot, objs in spots.items()}
    widths = [boxes[s][1][1] - boxes[s][0][1] for s in COURSE]
    span = sum(widths) + COVER_GAP * (len(COURSE) - 1)
    x = COURSE_X - span / 2
    for spot, width in zip(COURSE, widths):
        lo, hi = boxes[spot]
        dx = x + width / 2 - (lo[0] + hi[0]) / 2
        dy = COVER_FRONT + (hi[0] - lo[0]) / 2 - (lo[1] + hi[1]) / 2
        for o in spots[spot]:
            kit.opens(o, dx=dx, dy=dy, turn=-math.pi / 2)
        x += width + COVER_GAP
    slide_l = (COURSE_X - span / 2 - PART) - boxes["books_left"][1][0]
    slide_r = (COURSE_X + span / 2 + PART) - boxes["books_right"][0][0]
    for o in spots["books_left"]:
        kit.opens(o, dx=slide_l)
    for o in spots["books_right"]:
        kit.opens(o, dx=slide_r)

    # The row must fit its place on the shelf in both poses.
    assert boxes["books_left"][0][0] >= REST[0] and boxes["books_right"][1][0] <= REST[1], "the row is too long"
    assert boxes["books_left"][0][0] + slide_l >= LIMITS[0] and boxes["books_right"][1][0] + slide_r <= LIMITS[1], \
        "the open row is too long"
