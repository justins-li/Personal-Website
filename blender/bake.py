"""
Bake the room's lighting into lightmaps and export it for the website.

  blender -b --python blender/bake.py [-- size=2048 samples=192 parts=a,b,c]

Writes
  public/models/room.glb          the room, Draco-compressed, albedo textures inside
  public/models/lm_<group>.webp   one lightmap per group (shell, furniture, objects)
  src/scene/baked.json            lightmap brightness and where each clickable thing is

How it works: every object keeps its own colour or image on its first UV
layer. A second UV layer ("LM") is unwrapped for each group, and the diffuse
light falling on the group (direct + bounced, without the surface colour) is
baked into one image per group. The website draws colour x lightmap, unlit.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from build import PARTS, build_room, use_gpu  # noqa: E402

args = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
SIZE = int(args.get("size", 2048))
SAMPLES = int(args.get("samples", 192))
PARTS_USED = args["parts"].split(",") if "parts" in args else PARTS

# Lightmaps are stored as 8-bit sRGB of (light / RANGE): light up to RANGE times
# "fully lit white" survives; brighter clips. The website multiplies back.
RANGE = 3.0

MODELS = os.path.join(kit.PUBLIC, "models")
MANIFEST = os.path.join(kit.ROOT, "src", "scene", "baked.json")


def select(objects, active=None):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objects[0]


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def flatten():
    """Apply modifiers and transforms, so what is baked and exported is plain geometry."""
    for obj in meshes():
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        kit.apply_modifiers(obj)
    select(meshes())
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for obj in meshes():
        if "UVMap" not in obj.data.uv_layers:
            obj.data.uv_layers.new(name="UVMap")
        # Anything else a part left behind would shift the layer order in the export.
        for layer in [l for l in obj.data.uv_layers if l.name != "UVMap"]:
            obj.data.uv_layers.remove(layer)


def join_up():
    """
    One object per clickable spot, and one per group for all the decoration.
    Glass (realtime) and the laptop stand-in stay as they are.
    """
    buckets = {}
    for obj in meshes():
        if obj.get("proxy") or obj.get("realtime"):
            continue
        key = ("spot", obj["spot"], obj["group"]) if obj.get("spot") else ("static", obj["group"], obj["group"])
        buckets.setdefault(key, []).append(obj)
    for (kind, name, group), objects in buckets.items():
        props = dict(group=group, spot=name if kind == "spot" else None)
        select(objects)
        if len(objects) > 1:
            bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active
        joined.name = f"{kind}_{name}"
        joined["group"] = props["group"]
        if props["spot"]:
            joined["spot"] = props["spot"]
        elif "spot" in joined:
            del joined["spot"]
    for obj in meshes():
        if obj.get("realtime") and not obj.get("proxy"):
            obj.name = "glass_" + obj.name
    # Clickable things turn and swell about their own middle.
    movable = [o for o in meshes() if o.get("spot")]
    if movable:
        select(movable)
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")


def baked(group):
    return [o for o in meshes() if o["group"] == group and not o.get("realtime") and not o.get("proxy")]


def unwrap(group):
    """Give every object in the group a second UV layer, packed together into one square."""
    objects = baked(group)
    for obj in objects:
        layer = obj.data.uv_layers.new(name="LM")
        obj.data.uv_layers.active = layer          # what the unwrap and the bake write to
        obj.data.uv_layers["UVMap"].active_render = True   # what the materials' images use
    select(objects)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=6 / SIZE, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(group):
    objects = baked(group)
    # Things that open (the books that part) are lit in their open pose: the covers that
    # show then would bake black while pressed against their neighbours. The furniture is
    # baked with them open too, since the shelf top they stand on is only seen from above
    # in their close-up. The wall keeps the shadows of the resting pose.
    undo = kit.pose_open(meshes()) if group != "shell" else []
    target = bpy.data.images.new(f"lm_{group}", SIZE, SIZE, alpha=False, float_buffer=True)
    target.colorspace_settings.name = "Non-Color"
    touched = []
    for obj in objects:
        for material in obj.data.materials:
            if material is None or material in touched:
                continue
            node = material.node_tree.nodes.new("ShaderNodeTexImage")
            node.name = "BAKE"
            node.image = target
            material.node_tree.nodes.active = node
            touched.append(material)
    select(objects)
    scene = bpy.context.scene
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 12
    scene.render.bake.use_clear = True
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=True, margin=12)
    for material in touched:
        material.node_tree.nodes.remove(material.node_tree.nodes["BAKE"])
    kit.pose_rest(undo)

    light = np.array(target.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)[:, :, :3]
    light = smooth(light)
    stats = (float(np.percentile(light, 50)), float(np.percentile(light, 99.5)), float(light.max()))
    encoded = np.clip(light / RANGE, 0, 1)
    encoded = np.where(encoded <= 0.0031308, encoded * 12.92, 1.055 * np.power(encoded, 1 / 2.4) - 0.055)
    out = bpy.data.images.new(f"lm_{group}_8", SIZE, SIZE, alpha=False)
    rgba = np.ones((SIZE, SIZE, 4), dtype=np.float32)
    rgba[:, :, :3] = encoded
    out.pixels.foreach_set(rgba.ravel())
    out.filepath_raw = os.path.join(MODELS, f"lm_{group}.webp")
    out.file_format = "WEBP"
    scene.render.image_settings.quality = 92
    out.save()
    print(f"BAKE {group}: {len(objects)} objects, light median {stats[0]:.2f}, 99.5% {stats[1]:.2f}, max {stats[2]:.2f}")
    bpy.data.images.remove(target)


def smooth(light):
    """A light 3x3 blur to settle the last of the sampling noise; lightmaps hold no fine detail."""
    padded = np.pad(light, ((1, 1), (1, 1), (0, 0)), mode="edge")
    total = np.zeros_like(light)
    for dy, dx, weight in ((0, 0, 4), (0, 1, 2), (0, -1, 2), (1, 0, 2), (-1, 0, 2), (1, 1, 1), (1, -1, 1), (-1, 1, 1), (-1, -1, 1)):
        total += weight * padded[1 + dy:1 + dy + light.shape[0], 1 + dx:1 + dx + light.shape[1]]
    return total / 16


def site(v):
    """Blender metres -> the website's units (decimetres, y up, z toward the viewer)."""
    return [round(v.x * 10, 3), round(v.z * 10, 3), round(-v.y * 10, 3)]


def manifest():
    spots = {}
    for obj in meshes():
        name = obj.get("spot")
        if not name or obj.get("proxy"):
            continue
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        entry = spots.setdefault(name, dict(lo=[1e9] * 3, hi=[-1e9] * 3))
        for c in corners:
            s = site(c)
            entry["lo"] = [min(a, b) for a, b in zip(entry["lo"], s)]
            entry["hi"] = [max(a, b) for a, b in zip(entry["hi"], s)]
    for entry in spots.values():
        entry["centre"] = [round((a + b) / 2, 3) for a, b in zip(entry["lo"], entry["hi"])]
        entry["size"] = [round(b - a, 3) for a, b in zip(entry["lo"], entry["hi"])]
        del entry["lo"], entry["hi"]
    data = dict(lightRange=RANGE, lightmapSize=SIZE, groups=list(kit.GROUPS), spots=dict(sorted(spots.items())))
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    return data


def export():
    keep = [o for o in meshes() if not o.get("proxy")]
    for obj in keep:
        # TEXCOORD_0 = colour UVs, TEXCOORD_1 = lightmap UVs.
        names = [l.name for l in obj.data.uv_layers]
        assert names[0] == "UVMap", (obj.name, names)
    select(keep)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODELS, "room.glb"),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_extras=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=88,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14,
        export_draco_texcoord_quantization=12,
        export_cameras=False,
        export_lights=False,
    )


if __name__ == "__main__":
    os.makedirs(MODELS, exist_ok=True)
    build_room(PARTS_USED)
    print("BAKE device:", use_gpu(), "size:", SIZE, "samples:", SAMPLES)
    flatten()
    join_up()
    for group in kit.GROUPS:
        if baked(group):
            unwrap(group)
    for group in kit.GROUPS:
        if baked(group):
            bake(group)
    data = manifest()
    export()
    print("BAKE triangles:", kit.triangles([o for o in meshes() if not o.get("proxy")]), "spots:", ", ".join(data["spots"]))
    for name in sorted(os.listdir(MODELS)):
        print("BAKE wrote", name, round(os.path.getsize(os.path.join(MODELS, name)) / 1024), "kB")
