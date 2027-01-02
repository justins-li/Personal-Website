"""
Render a quick look at one or more parts, lit like the room.

  blender -b --python blender/preview.py -- <part>[,<part>...] [out.png] [view] [open]

`view` is 'auto' (frame what was built, from the front and a little above),
'front' (dead-on) or 'top'. Writes blender/out/<part>.png unless told otherwise.
A fourth argument `open` shows spots marked with kit.opens() in their open pose.
"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
names = args[0].split(",")
out = args[1] if len(args) > 1 else os.path.join(kit.OUT, names[0] + ".png")
view = args[2] if len(args) > 2 else "auto"
opened = len(args) > 3 and args[3] == "open"

kit.reset()
for name in names:
    importlib.import_module("parts." + name).build(kit)

scene = bpy.context.scene
bpy.context.view_layer.update()
meshes = [o for o in scene.objects if o.type == "MESH"]
if opened:
    kit.pose_open(meshes)
print("PREVIEW objects:", len(meshes), "triangles:", kit.triangles())
for o in meshes:
    print("  ", o.name, "group=" + str(o.get("group")), "spot=" + str(o.get("spot")))
    assert o.get("group") in kit.GROUPS, f"{o.name} was not registered with kit.add()"

# A wall and a surface to stand on, unless the part under test is the shell.
if "shell" not in names:
    wall = kit.box("_wall", (8, 0.02, 6), (0, kit.WALL_Y + 0.01, 0.5))
    wall.data.materials.append(kit.mat("_wall", "#efe6d0", 0.95))

lo = Vector((min((o.matrix_world @ Vector(c)).x for o in meshes for c in o.bound_box),
             min((o.matrix_world @ Vector(c)).y for o in meshes for c in o.bound_box),
             min((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)))
hi = Vector((max((o.matrix_world @ Vector(c)).x for o in meshes for c in o.bound_box),
             max((o.matrix_world @ Vector(c)).y for o in meshes for c in o.bound_box),
             max((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)))
centre = (lo + hi) / 2
size = max(hi.x - lo.x, (hi.z - lo.z) * 1.4, 0.15)
print("PREVIEW bounds:", [round(v, 3) for v in lo], [round(v, 3) for v in hi])

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
cam.data.lens = 60
dist = size * 2.1 + 0.2
if view == "top":
    cam.location = centre + Vector((0, -0.05, dist))
elif view == "front":
    cam.location = centre + Vector((0, -dist, 0))
else:
    cam.location = centre + Vector((dist * 0.12, -dist, dist * 0.22))
cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

def light(kind, location, energy, colour, size=0.5, aim=None):
    data = bpy.data.lights.new(kind, kind)
    data.energy = energy
    data.color = colour
    if kind == "AREA":
        data.size = size
    obj = bpy.data.objects.new(kind, data)
    obj.location = location
    obj.rotation_euler = ((aim or centre) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)

reach = size * 2.0 + 0.5
light("AREA", centre + Vector((-0.7, -1.0, 0.9)) * reach, 34 * reach * reach, (1.0, 0.92, 0.82), reach * 0.8)
light("AREA", centre + Vector((0.8, -0.8, 0.4)) * reach, 9 * reach * reach, (0.9, 0.95, 1.0), reach * 0.6)
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.68, 0.6, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.25
scene.world = world

scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1100, 800
scene.view_settings.view_transform = "Standard"
scene.render.filepath = out
scene.render.image_settings.file_format = "PNG"
bpy.ops.render.render(write_still=True)
print("PREVIEW wrote", out)
