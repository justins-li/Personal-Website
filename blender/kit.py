"""
Shared helpers for the scripts that build the dorm room in Blender.

Units and axes
  Blender units are metres. X = right, Z = up, and the camera looks along +Y,
  so the wall is at the back (larger Y) and the viewer is at negative Y.
  The desk top is Z = 0. The website works in decimetres with y up and z
  toward the viewer: site (x, y, z) = Blender (X * 10, Z * 10, -Y * 10).

Every object a part creates must be registered with `add()`. That records
which lightmap it is baked into (`group`), whether it belongs to something
the visitor can click (`spot`), and whether it is left out of the bake
(`realtime`, for glass).
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC = os.path.join(ROOT, "public")
TEXTURES = os.path.join(ROOT, "blender", "textures")
OUT = os.path.join(ROOT, "blender", "out")

# ---- the room, in metres ----------------------------------------------------
WALL_Y = 0.30            # the wall's surface
FLOOR_Z = -0.75
DESK = dict(x0=-0.37, x1=1.27, y0=-0.305, y1=0.295, top=0.0, thick=0.03)
SHELF = dict(x0=-1.80, x1=-0.43, y0=-0.045, y1=0.295, top=0.33, board=0.022,
             # top surfaces of the two shelves you can see, and of the one below them
             shelf_a=0.02, shelf_b=-0.29, shelf_c=-0.52)
LAPTOP = dict(x=0.03, y=-0.03, w=0.357, d=0.247, turn=math.radians(5))   # built by the website, not here; turn = about Z, radians (positive: the screen faces a little right, toward the monitor's user)

GROUPS = ("shell", "furniture", "objects")


def hexc(value, alpha=1.0):
    """'#rrggbb' (sRGB) -> linear RGBA, which is what Blender's colour inputs take."""
    value = value.lstrip("#")
    def lin(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(value[0:2]), lin(value[2:4]), lin(value[4:6]), alpha)


def reset():
    """Empty the scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.curves):
        for item in list(block):
            block.remove(item)


def image(path):
    """Load an image once. `path` is absolute, or relative to the repo root."""
    if not os.path.isabs(path):
        path = os.path.join(ROOT, path)
    path = os.path.normpath(path)
    for img in bpy.data.images:
        if os.path.normpath(bpy.path.abspath(img.filepath)) == path:
            return img
    return bpy.data.images.load(path)


def mat(name, color="#ffffff", rough=0.6, image_path=None, alpha=False, emit=0.0, realtime=False,
        sheen=0.0, coat=0.0, transmission=0.0, ior=1.45):
    """
    A Principled material, made once per name.

    Keep materials non-metallic: lighting is baked as diffuse light, and a true
    metal has none, so paint metal as a grey or silver colour with low roughness.
    `image_path` puts a texture on the object's "UVMap" layer; `alpha=True` uses
    the image's alpha (stickers, logos). `emit` makes it glow (lamp strip).
    `realtime` marks a material the website shades itself (glass); it may use
    `transmission`.
    """
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = hexc(color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.0
    for key, value in (("Sheen Weight", sheen), ("Coat Weight", coat), ("Transmission Weight", transmission), ("IOR", ior)):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = value
    if image_path:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = image(image_path)
        tex.location = (-360, 300)
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha:
            links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            if hasattr(m, "surface_render_method"):
                m.surface_render_method = "BLENDED"
            m["alpha"] = 1
    if emit:
        bsdf.inputs["Emission Color"].default_value = hexc(color)
        bsdf.inputs["Emission Strength"].default_value = emit
        m["emit"] = emit
    if realtime:
        m["realtime"] = 1
    return m


def add(obj, group="objects", spot=None, realtime=False, material=None, smooth=None, bevel=None, bevel_segments=2):
    """
    Register an object with the room.

    group     which lightmap it is baked into: 'shell' (wall, floor),
              'furniture' (desk, shelf, lamp) or 'objects' (everything else).
    spot      id of the clickable thing it is part of, or None for decoration.
    realtime  True for objects the bake skips (glass); they still cast shadows.
    material  assigned to the whole object, if given.
    smooth    shade smooth, keeping edges sharper than this many degrees crisp.
    bevel     width in metres of a bevel modifier, so edges catch the light.
    """
    assert group in GROUPS, group
    if obj.name not in bpy.context.scene.collection.objects and not obj.users_collection:
        bpy.context.scene.collection.objects.link(obj)
    if material is not None:
        obj.data.materials.clear()
        obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = bevel_segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(40)
        mod.harden_normals = False
    if smooth is not None:
        shade_smooth(obj, smooth)
    obj["group"] = group
    if spot:
        obj["spot"] = spot
    if realtime:
        obj["realtime"] = 1
    return obj


def opens(obj, dx=0.0, dy=0.0, turn=0.0):
    """
    Mark an object as one that moves when its spot is opened on the website
    (the books part to show the course books). Give every object of a spot the
    same values: the spot slides by (dx, dy) metres and turns `turn` radians
    about the vertical line through the middle of its bounding box.
    """
    obj["open_dx"], obj["open_dy"], obj["open_turn"] = float(dx), float(dy), float(turn)
    return obj


def pose_open(objects):
    """Put every marked spot among `objects` in its open pose. Returns what `pose_rest` needs to undo it."""
    bpy.context.view_layer.update()
    spots = {}
    for o in objects:
        if o.type == "MESH" and o.get("spot") and "open_dx" in o:
            spots.setdefault(o["spot"], []).append(o)
    undo = []
    for members in spots.values():
        corners = [o.matrix_world @ Vector(c) for o in members for c in o.bound_box]
        mid = Vector([(min(c[i] for c in corners) + max(c[i] for c in corners)) / 2 for i in range(3)])
        first = members[0]
        m = (Matrix.Translation(mid + Vector((first["open_dx"], first["open_dy"], 0.0)))
             @ Matrix.Rotation(first["open_turn"], 4, "Z") @ Matrix.Translation(-mid))
        for o in members:
            undo.append((o, o.matrix_world.copy()))
            o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
    return undo


def pose_rest(undo):
    for o, m in undo:
        o.matrix_world = m
    bpy.context.view_layer.update()


def shade_smooth(obj, angle=35):
    """Smooth shading, with edges between faces more than `angle` degrees apart kept sharp."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    limit = math.radians(angle)
    for face in bm.faces:
        face.smooth = True
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            edge.smooth = edge.calc_face_angle(0.0) < limit
    bm.to_mesh(mesh)
    bm.free()


def obj_from_bmesh(name, bm, location=(0, 0, 0), rotation=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    bpy.context.scene.collection.objects.link(obj)
    return obj


def uv_layer(bm):
    return bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")


def box(name, size, location=(0, 0, 0), rotation=(0, 0, 0), uv_scale=None, uv_axis="x"):
    """
    A box of `size` (x, y, z) centred on `location`.

    uv_scale  metres per texture tile, for tiling textures such as wood; the
              UVs are then laid out in metres on every face. `uv_axis` is the
              axis the texture's u (the wood grain) runs along: 'x', 'y' or 'z'.
    """
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    uv = uv_layer(bm)
    scale = uv_scale or 1.0
    for face in bm.faces:
        n = face.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != axis]
        # Put the grain axis on u when this face contains it.
        grain = "xyz".index(uv_axis)
        if b == grain:
            a, b = b, a
        for loop in face.loops:
            co = loop.vert.co
            if uv_scale:
                loop[uv].uv = (co[a] / scale, co[b] / scale)
            else:
                loop[uv].uv = (co[a] / size[a] + 0.5, co[b] / size[b] + 0.5)
    return obj_from_bmesh(name, bm, location, rotation)


def lathe(name, profile, steps=64, location=(0, 0, 0), rotation=(0, 0, 0), cap=True):
    """
    Spin a profile of (radius, height) points about the Z axis. Give the points
    from the bottom up. The UVs wrap u around the axis and run v along the profile.
    """
    bm = bmesh.new()
    uv = uv_layer(bm)
    lengths = [0.0]
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        lengths.append(lengths[-1] + math.hypot(r1 - r0, z1 - z0))
    total = lengths[-1] or 1.0
    rings = []
    for r, z in profile:
        if r <= 1e-7:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / steps), r * math.sin(2 * math.pi * i / steps), z)) for i in range(steps)])
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for i in range(steps):
            j = (i + 1) % steps
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                verts = [a[0], b[j], b[i]]
                us = [(i + 0.5) / steps, (i + 1) / steps, i / steps]
                vs = [lengths[k], lengths[k + 1], lengths[k + 1]]
            elif len(b) == 1:
                verts = [a[i], a[j], b[0]]
                us = [i / steps, (i + 1) / steps, (i + 0.5) / steps]
                vs = [lengths[k], lengths[k], lengths[k + 1]]
            else:
                verts = [a[i], a[j], b[j], b[i]]
                us = [i / steps, (i + 1) / steps, (i + 1) / steps, i / steps]
                vs = [lengths[k], lengths[k], lengths[k + 1], lengths[k + 1]]
            try:
                face = bm.faces.new(verts)
            except ValueError:
                continue
            for loop, u, v in zip(face.loops, us, vs):
                loop[uv].uv = (u, v / total)
    if cap:
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            if len(ring) > 1:
                face = bm.faces.new(list(reversed(ring)) if flip else ring)
                for loop in face.loops:
                    loop[uv].uv = (0.5, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bmesh(name, bm, location, rotation)


def extrude_outline(name, points, depth, location=(0, 0, 0), rotation=(0, 0, 0)):
    """
    A flat outline of (x, z) points, counter-clockwise seen from the front,
    given thickness `depth` along Y and centred on Y = 0. It stands upright:
    the outline faces the viewer. The front and back faces get UVs spanning
    the outline's bounding box (u along x, v along z).
    """
    bm = bmesh.new()
    uv = uv_layer(bm)
    xs = [p[0] for p in points]
    zs = [p[1] for p in points]
    w = (max(xs) - min(xs)) or 1.0
    h = (max(zs) - min(zs)) or 1.0
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in points]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in points]
    f = bm.faces.new(front)
    b = bm.faces.new(list(reversed(back)))
    for face in (f, b):
        for loop in face.loops:
            loop[uv].uv = ((loop.vert.co.x - min(xs)) / w, (loop.vert.co.z - min(zs)) / h)
    n = len(points)
    for i in range(n):
        j = (i + 1) % n
        side = bm.faces.new([front[j], front[i], back[i], back[j]])
        for loop in side.loops:
            loop[uv].uv = (0.5, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bmesh(name, bm, location, rotation)


def quad(name, width, height, location=(0, 0, 0), rotation=(0, 0, 0), segments=(1, 1)):
    """
    A flat upright rectangle facing the viewer (-Y), for posters, labels and
    logos: `width` along X, `height` along Z, UVs 0..1 with the image upright.
    `segments` subdivides it, for sheets you want to bend.
    """
    bm = bmesh.new()
    uv = uv_layer(bm)
    sx, sz = segments
    grid = [[bm.verts.new(((i / sx - 0.5) * width, 0, (j / sz - 0.5) * height)) for i in range(sx + 1)] for j in range(sz + 1)]
    for j in range(sz):
        for i in range(sx):
            face = bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
            for loop in face.loops:
                co = loop.vert.co
                loop[uv].uv = (co.x / width + 0.5, co.z / height + 0.5)
    return obj_from_bmesh(name, bm, location, rotation)


def wrap_patch(name, radius, width, height, location=(0, 0, 0), facing=0.0, steps=16):
    """
    A label curved around a vertical cylinder of `radius`: `width` along the
    curve, `height` tall, centred on `location` (the cylinder's axis, at the
    label's mid-height). `facing` turns it about Z in radians; 0 faces the viewer.
    """
    bm = bmesh.new()
    uv = uv_layer(bm)
    arc = width / radius
    cols = []
    for i in range(steps + 1):
        a = -math.pi / 2 - arc / 2 + arc * i / steps
        x, y = radius * math.cos(a), radius * math.sin(a)
        cols.append((bm.verts.new((x, y, -height / 2)), bm.verts.new((x, y, height / 2))))
    for i in range(steps):
        face = bm.faces.new([cols[i][0], cols[i + 1][0], cols[i + 1][1], cols[i][1]])
        for loop, (u, v) in zip(face.loops, ((i / steps, 0), ((i + 1) / steps, 0), ((i + 1) / steps, 1), (i / steps, 1))):
            loop[uv].uv = (u, v)
    return obj_from_bmesh(name, bm, location, (0, 0, facing))


def apply_modifiers(obj):
    """Apply an object's modifiers now (needed before editing its mesh further)."""
    bpy.context.view_layer.objects.active = obj
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def join(objects, name):
    """Join several mesh objects into one (they keep their materials)."""
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objects:
        apply_modifiers(o)
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    objects[0].name = name
    return objects[0]


def triangles(objects=None):
    deps = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in objects or bpy.context.scene.objects:
        if o.type == "MESH":
            mesh = o.evaluated_get(deps).to_mesh()
            total += sum(len(p.vertices) - 2 for p in mesh.polygons)
            o.evaluated_get(deps).to_mesh_clear()
    return total
