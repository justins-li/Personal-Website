"""
Build the whole room and light it.

  blender -b --python blender/build.py [-- part,part,...]

Writes blender/out/room.blend (open it in Blender to look around) and a
rendered preview, blender/out/room.png, from the website's opening camera.
bake.py imports build_room() from here.
"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

PARTS = ["shell", "furniture", "bottle", "shelf_a", "plants", "violin", "books", "papers", "wall_art", "coat_stand",
         "swim_gear", "shoes", "pantry", "shelf_c", "desk_stuff", "desk_more", "desk_setup"]

# The website's opening camera, in metres (see POSES.overview in src/scene/rig.ts).
CAMERA = dict(location=(-0.23, -1.766, 0.301), target=(-0.23, 0.0, 0.176), fov_y=32.0)


# The window the evening sun comes through (out of view, front-left): where its light
# lands on the wall, the way it travels, and the panes, in metres.
SUN_WINDOW = dict(aim=(0.18, 0.30, 0.44), travel=(0.78, 0.55, -0.27), distance=2.6,
                  cols=2, rows=3, pane=(0.27, 0.27), bar=0.075, spread=1.4, watts=0.78, colour=(1.0, 0.54, 0.2))


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_light(name, kind, location, target, energy, colour, **settings):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = colour
    for key, value in settings.items():
        setattr(data, key, value)
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    aim(obj, target)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def lights():
    """
    Golden hour: low sun comes through a window out of view to the left and
    lays warm panes of light across the wall over the desk; the rest of the
    room is dim and a little cooler in its shadows. A sunset lamp throws orange
    up the wall from low on the left, and the desk lamp is a warm white.
    """
    scene = bpy.context.scene
    world = bpy.data.worlds.new("room")
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (1.0, 0.78, 0.58, 1)
    background.inputs[1].default_value = 0.13
    scene.world = world

    # The room's own light: big and soft, from the front-left and above.
    add_light("room_light", "AREA", (-1.5, -2.4, 2.1), (-0.1, 0.2, 0.35), 54, (1.0, 0.76, 0.52), size=2.4)
    # A weaker, cooler fill from the right so the shadows keep some colour and nothing goes black.
    add_light("room_fill", "AREA", (2.2, -2.0, 1.2), (0.4, 0.2, 0.3), 12, (0.86, 0.9, 1.0), size=2.0)
    # Sunset lamp.
    add_light("sunset_lamp", "SPOT", (-1.55, -0.9, -0.62), (-1.38, kit.WALL_Y, 0.78), 170, (1.0, 0.36, 0.07),
              spot_size=math.radians(58), spot_blend=0.85, shadow_soft_size=0.06)

    # The sun through the window: one narrow-beamed light per pane, all parallel,
    # so each lays its own soft-edged patch on the wall with the glazing bars dark between.
    SUN = SUN_WINDOW
    aim_at = Vector(SUN["aim"])
    travel = Vector(SUN["travel"]).normalized()
    origin = aim_at - travel * SUN["distance"]
    right = travel.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(travel).normalized()
    pw, ph, bar = SUN["pane"][0], SUN["pane"][1], SUN["bar"]
    for row in range(SUN["rows"]):
        for col in range(SUN["cols"]):
            off = right * ((col - (SUN["cols"] - 1) / 2) * (pw + bar)) + up * ((row - (SUN["rows"] - 1) / 2) * (ph + bar))
            add_light(f"sun_pane_{row}{col}", "AREA", origin + off, origin + off + travel, SUN["watts"], SUN["colour"],
                      shape="RECTANGLE", size=pw, size_y=ph, spread=math.radians(SUN["spread"]))

    # Desk lamp: a light just under whatever glows (the lamp's strip).
    bpy.context.view_layer.update()   # so the strip's world position is current
    strips = [o for o in scene.objects if o.type == "MESH" and any(m and m.get("emit") for m in o.data.materials)]
    if strips:
        corners = [strips[0].matrix_world @ Vector(c) for c in strips[0].bound_box]
        centre = sum(corners, Vector()) / 8
        length = max(c.x for c in corners) - min(c.x for c in corners)
        add_light("desk_lamp", "AREA", (centre.x, centre.y, centre.z - 0.012), (centre.x - 0.03, centre.y - 0.1, 0.0), 4.5,
                  (1.0, 0.66, 0.34), shape="RECTANGLE", size=max(length, 0.05), size_y=0.03, spread=math.radians(105))


def laptop_proxy():
    """
    The laptop is drawn live by the website. A closed-laptop-sized slab stands
    in for it here so the desk gets its contact shadow; it is never exported.
    """
    lap = kit.LAPTOP
    slab = kit.box("proxy_laptop", (lap["w"], lap["d"], 0.016), (lap["x"], lap["y"], 0.008), (0, 0, lap["turn"]))
    kit.add(slab, group="objects", material=kit.mat("proxy_laptop", "#c9cbd0", 0.4), bevel=0.003)
    slab["proxy"] = 1
    return slab


def camera():
    scene = bpy.context.scene
    data = bpy.data.cameras.new("overview")
    data.sensor_fit = "VERTICAL"
    data.angle_y = math.radians(CAMERA["fov_y"])
    cam = bpy.data.objects.new("overview", data)
    cam.location = CAMERA["location"]
    aim(cam, CAMERA["target"])
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def use_gpu():
    """Render on the graphics card when Cycles can."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.refresh_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return kind
    scene.cycles.device = "CPU"
    return "CPU"


def build_room(parts=None):
    kit.reset()
    for name in parts or PARTS:
        importlib.import_module("parts." + name).build(kit)
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            assert obj.get("group") in kit.GROUPS, f"{obj.name} was not registered with kit.add()"
    laptop_proxy()
    lights()
    camera()
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Standard"
    return scene


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    scene = build_room(args[0].split(",") if args else None)
    print("BUILD device:", use_gpu(), "triangles:", kit.triangles())
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1440, 810
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(kit.OUT, "room.png")
    os.makedirs(kit.OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(kit.OUT, "room.blend"))
    bpy.ops.render.render(write_still=True)
    print("BUILD wrote", scene.render.filepath)
