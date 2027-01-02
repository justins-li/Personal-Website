"""The room's shell: the cream wall, the dark blue carpet and the baseboard."""
import math

X0, X1 = -2.6, 3.6     # runs on past the coat stand, whose close-up looks further right
WALL_TOP = 2.3
FLOOR_FRONT = -1.6
BASE_H, BASE_T = 0.09, 0.012


def build(kit):
    width = X1 - X0
    cx = (X0 + X1) / 2

    # Wall: a subdivided sheet whose surface is Y = WALL_Y, facing the viewer.
    height = WALL_TOP - kit.FLOOR_Z
    wall = kit.quad("shell_wall", width, height, (cx, kit.WALL_Y, kit.FLOOR_Z + height / 2), segments=(40, 25))
    kit.add(wall, group="shell", material=kit.mat("shell_wall_paint", "#efe6d0", 0.95))

    # Floor: the same sheet laid flat (its face turned up), from the wall forward.
    depth = kit.WALL_Y - FLOOR_FRONT
    floor = kit.quad("shell_floor", width, depth, (cx, FLOOR_FRONT + depth / 2, kit.FLOOR_Z),
                     rotation=(-math.pi / 2, 0, 0), segments=(26, 10))
    kit.add(floor, group="shell", material=kit.mat("shell_carpet", "#1c2740", 1.0))

    # Baseboard along the wall, its top edge eased.
    base = kit.box("shell_baseboard", (width, BASE_T, BASE_H),
                   (cx, kit.WALL_Y - BASE_T / 2, kit.FLOOR_Z + BASE_H / 2))
    kit.add(base, group="shell", material=kit.mat("shell_baseboard_paint", "#ece8df", 0.5), bevel=0.003, bevel_segments=3)
