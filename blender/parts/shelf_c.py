"""
The bookshelf's third shelf, below the violin case: a row of fabric storage
bins. Decoration. The opening view stops above it; it fills the violin's
close-up, which shows the whole shelf unit.
"""

# width, colour, turned by (radians), pulled forward by (metres)
BINS = [
    (0.305, "#77818c", 0.015, 0.004),
    (0.300, "#b8ac96", -0.02, 0.0),
    (0.305, "#465062", 0.008, 0.007),
    (0.300, "#9b8f7f", -0.012, 0.002),
]
DEPTH, HEIGHT = 0.27, 0.186


def build(kit):
    S = kit.SHELF
    z0 = S["shelf_c"]
    x0, x1 = S["x0"] + 0.026, S["x1"] - 0.026          # between the side panels
    gap = (x1 - x0 - sum(b[0] for b in BINS)) / (len(BINS) + 1)
    handle = kit.mat("shelf_c_handle", "#e9e2d2", 0.8)
    x = x0 + gap
    for i, (w, colour, turn, forward) in enumerate(BINS):
        cx, cy = x + w / 2, S["y0"] + 0.02 + DEPTH / 2 - forward
        cloth = kit.mat(f"shelf_c_bin_{i}", colour, 0.95, sheen=0.3)
        body = kit.box(f"shelf_c_bin_{i}", (w, DEPTH, HEIGHT), (cx, cy, z0 + HEIGHT / 2 + 0.0005), (0, 0, turn))
        kit.add(body, group="objects", material=cloth, bevel=0.012, bevel_segments=3, smooth=60)
        # the stitched hem around the top, a shade darker than the cloth
        hem = kit.box(f"shelf_c_bin_{i}_hem", (w + 0.003, DEPTH + 0.003, 0.016), (cx, cy, z0 + HEIGHT - 0.012), (0, 0, turn))
        kit.add(hem, group="objects", material=kit.mat(f"shelf_c_hem_{i}", colour, 0.98), bevel=0.004, bevel_segments=2, smooth=60)
        # a webbing pull on the front
        pull = kit.box(f"shelf_c_bin_{i}_pull", (0.085, 0.004, 0.024), (cx, cy - DEPTH / 2 - 0.0015, z0 + HEIGHT * 0.62), (0, 0, turn))
        kit.add(pull, group="objects", material=handle, bevel=0.0015, smooth=60)
        x += w + gap
