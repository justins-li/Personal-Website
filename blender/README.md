# The room, built and baked in Blender

The dorm room on the website is modelled and lit here, and its lighting is
baked into textures so the browser only has to display it.

```
blender/kit.py        helpers, units, the room's dimensions
blender/parts/*.py    one file per thing or group of things; each has build(kit)
blender/preview.py    render one or more parts on their own, to look at them
blender/build.py      build the whole room and light it -> blender/out/room.blend
blender/bake.py       bake the lighting and export -> public/models/
blender/tools/        scripts that draw textures (need Python with Pillow)
blender/textures/     textures the parts use (drawn by tools/, or source images)
```

Run from the repo root (WSL shown; Blender is a Windows program, so give it
paths relative to the repo):

```bash
B="/mnt/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
"$B" -b --python blender/preview.py -- bottle            # -> blender/out/bottle.png
"$B" -b --python blender/preview.py -- bottle out.png top
"$B" -b --python blender/build.py
"$B" -b --python blender/bake.py
```

## Units and axes

Metres. X = right, Z = up. The camera looks along +Y: the wall is the plane
Y = 0.30 and the viewer stands at negative Y. The desk top is Z = 0 and the
floor is Z = -0.75. See the constants at the top of `kit.py`.

## Writing a part

A part is `blender/parts/<name>.py` with one function, `build(kit)`. It creates
mesh objects at their final place in the room and registers every one of them:

```python
def build(kit):
    body = kit.lathe("bottle_body", profile, location=(0.89, 0.07, 0.0))
    kit.add(body, group="objects", spot="bottle", material=kit.mat("bottle_black", "#151516", 0.55), smooth=40)
```

Rules:

- Register every object with `kit.add()`. `group` is the lightmap it is baked
  into: `shell` (wall, floor), `furniture` (desk, shelf, lamp), `objects`
  (everything else). `spot` is the id of the clickable thing it belongs to;
  leave it out for decoration. All objects of one spot are joined on export
  and move together on the website.
- Make materials only with `kit.mat()`. No metallic: the bake stores diffuse
  light, and a true metal has none. Paint metal as silver or grey with low
  roughness. No procedural texture nodes: colour comes from a flat colour or an
  image, because that is all the export carries.
- An object with an image needs a UV layer called `UVMap` (the kit's shape
  helpers make one). Do not make other UV layers; the bake adds its own.
- Logos and stickers are separate thin meshes with an alpha image
  (`kit.mat(..., image_path=..., alpha=True)`), 0.3 mm above the surface.
- Only glass uses `realtime=True` (on both `kit.mat` and `kit.add`): the
  website shades it itself and it is left out of the bake.
- Modifiers are fine (bevel, subdivision, solidify); they are applied on
  export. Bevel edges that catch light: nothing real has a razor edge.
- Nothing may depend on state outside the part: `build` runs in an empty scene
  and in the full room alike. Prefix object and material names with the part's
  name so parts cannot collide.
- Keep it light: the whole room should stay under about 400k triangles.
