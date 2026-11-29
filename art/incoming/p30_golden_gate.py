"""Golden Gate Bridge for Packet Squadron. Dimensions are in metres."""
import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


TOWER_X = 270.0
DECK_END = 450.0
ROAD_Z = 55.0
CABLE_Y = 11.7
ANCHOR_X = 446.0
PORTALS = ((92.0, 7.0, 9.4), (132.0, 7.4, 8.6), (173.0, 8.0, 7.9))


def chamfered_outline(half_x, half_y, cut):
    return [(-half_x + cut, -half_y), (half_x - cut, -half_y),
            (half_x, -half_y + cut), (half_x, half_y - cut),
            (half_x - cut, half_y), (-half_x + cut, half_y),
            (-half_x, half_y - cut), (-half_x, -half_y + cut)]


def pedestal(builder, x, side, sections, material):
    rings = [[(x + dx, side * y + dy, z)
              for dx, dy in chamfered_outline(half_x, half_y, cut)]
             for z, y, half_x, half_y, cut in sections]
    builder.skin(rings, material, smooth=False)


def tower_outline(half_x, half_y):
    # Fold the two broad faces into three continuous Art Deco ribs.
    corner = 0.58
    rib = 0.32
    d = half_y - corner
    face = [(half_x, -d), (half_x + rib, -d + 0.13),
            (half_x + rib, -d * 0.69), (half_x, -d * 0.61),
            (half_x, -d * 0.34), (half_x + rib, -d * 0.26),
            (half_x + rib, d * 0.26), (half_x, d * 0.34),
            (half_x, d * 0.61), (half_x + rib, d * 0.69),
            (half_x + rib, d - 0.13), (half_x, d)]
    right = [(half_x - corner, -half_y)] + face + [(half_x - corner, half_y)]
    return right + [(-x, y) for x, y in reversed(right)]


def make_tower(materials, detail):
    red, trim, shadow, concrete, _asphalt, _walk, _stripe, _lamp = materials
    tower = fp.Builder()
    footing = ((0.0, 12.40, 8.60, 3.60, 1.15), (2.0, 12.40, 8.60, 3.60, 1.15),
               (9.8, 12.40, 7.40, 3.45, 0.96), (11.1, 12.40, 7.04, 3.38, 0.88))
    leg = ((10.9, 12.40, 6.63, 3.18), (51.0, 12.13, 6.10, 3.06),
           (108.0, 11.70, 5.45, 2.81), (158.0, 11.27, 4.89, 2.59),
           (193.8, 10.98, 4.18, 2.38), (198.15, 10.98, 4.08, 2.36))
    for side in (-1, 1):
        pedestal(tower, 0.0, side, footing if detail else footing[::3], concrete)
        rings = []
        for z, y, half_x, half_y in leg if detail else (leg[0], leg[2], leg[-1]):
            outline = (tower_outline(half_x, half_y) if detail
                       else chamfered_outline(half_x + 0.18, half_y, 0.52))
            rings.append([(x, side * y + dy, z) for x, dy in outline])
        tower.skin(rings, red, smooth=False)

        if detail:
            pedestal(tower, 0.0, side,
                     ((11.02, 12.40, 6.99, 3.31, 0.67), (12.45, 12.39, 6.96, 3.30, 0.64),
                      (13.25, 12.38, 6.66, 3.22, 0.61)), shadow)
            pedestal(tower, 0.0, side,
                     ((195.35, 10.98, 4.42, 2.56, 0.53), (195.73, 10.98, 4.51, 2.62, 0.53),
                      (196.75, 10.98, 4.51, 2.62, 0.53), (197.22, 10.98, 4.20, 2.43, 0.51)), trim)

        # The two raised cheeks support the cable saddle and leave its crown visible.
        for cheek in (-1, 1):
            tower.box((3.82, 0.42, 2.24), (0.0, side * CABLE_Y + cheek * 0.83, 198.88),
                      trim, bevel=0.16 if detail else 0.0)

    for z, height, thickness in PORTALS:
        tower.box((thickness, 18.9, height), (0.0, 0.0, z), red,
                  bevel=0.35 if detail else 0.0)
        if detail:
            for facing in (-1, 1):
                tower.box((0.33, 16.45, height - 1.58),
                          (facing * (thickness / 2 + 0.04), 0.0, z + 0.03), shadow, bevel=0.14)
                for flange in (-1, 1):
                    tower.box((0.47, 18.65, 0.46),
                              (facing * (thickness / 2 - 0.07), 0.0, z + flange * (height / 2 - 0.49)),
                              trim)
    return tower


def diagonal(builder, start, end, width, thickness, material):
    """Flat-sided steel bar in the vertical plane of a deck truss."""
    dx = end[0] - start[0]
    dz = end[2] - start[2]
    length = math.hypot(dx, dz)
    nx, nz = -dz * width / (2 * length), dx * width / (2 * length)
    rings = [[(x + sign * nx, y + sid * thickness / 2, z + sign * nz)
              for sign, sid in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, y, z in (start, end)]
    builder.skin(rings, material, smooth=False)


def deck_bay(red, trim, shadow):
    fixed = fp.Builder()
    sloping = fp.Builder()
    # Open floor beams and alternate Warren diagonals are repeated under the road slab.
    fixed.skin([[(x - 5.0, y, z + 51.0)
                 for x, z in chamfered_outline(0.52, 0.89, 0.18)] for y in (-14.45, 14.45)],
               shadow, smooth=False)
    for side in (-1, 1):
        y = side * 13.10
        fixed.box((0.53, 0.51, 6.32), (-5.0, y, 50.16), red)
        fixed.prism([(-5.93, 47.01), (-4.07, 47.01), (-4.46, 47.79), (-5.54, 47.79)],
                    0.14, shadow, loc=(0.0, side * 13.40, 0.0), rot=(math.pi / 2, 0.0, 0.0))
        diagonal(sloping, (-5.0, y, 47.0), (5.0, y, 53.32), 0.55, 0.43, red)
        fixed.box((0.25, 0.23, 1.68), (0.0, side * 15.02, 55.70), trim)
    sloping.beam((-5.0, -13.10, 47.19), (5.0, 13.10, 47.19), 0.28, shadow, segments=4)
    return fixed, sloping


def make_deck(builder, materials, detail):
    red, trim, shadow, _concrete, asphalt, walk, stripe, _lamp = materials
    span = 2 * DECK_END
    builder.box((span, 30.8, 1.38), (0.0, 0.0, 54.00), shadow, bevel=0.13 if detail else 0.0)
    builder.box((span - 0.14, 22.13, 0.42), (0.0, 0.0, ROAD_Z - 0.21), asphalt)
    for side in (-1, 1):
        builder.box((span - 0.24, 4.27, 0.51), (0.0, side * 13.22, 54.82), walk, bevel=0.08 if detail else 0.0)
        builder.box((span - 0.28, 0.83, 0.88), (0.0, side * 13.10, 47.00), red, bevel=0.09 if detail else 0.0)
        builder.box((span - 0.32, 0.90, 1.12), (0.0, side * 13.10, 53.31), red, bevel=0.09 if detail else 0.0)
        builder.box((span - 0.50, 0.30, 0.19), (0.0, side * 15.02, 56.49), red, bevel=0.04 if detail else 0.0)
        for x in (-449.55, 449.55):
            builder.box((0.25, 0.23, 1.68), (x, side * 15.02, 55.70), trim)
        if detail:
            builder.box((span - 0.46, 0.32, 0.38), (0.0, side * 11.17, 54.99), walk, bevel=0.055)
            for z in (55.43, 55.91):
                builder.box((span - 0.68, 0.14, 0.13), (0.0, side * 15.02, z), trim)
            builder.screen(span - 0.7, 0.13, (0.0, side * 10.69, ROAD_Z + 0.018), stripe,
                           rot=(-math.pi / 2, 0.0, 0.0))

    if detail:
        builder.box((span - 0.88, 0.47, 0.52), (0.0, 0.0, 55.20), walk, bevel=0.08)
        fixed, sloping = deck_bay(red, trim, shadow)
        for bay, x in enumerate(range(-445, 446, 10)):
            x_scale = 0.88 if abs(x) == 445 else 1.0
            centre = math.copysign(abs(x) - (1.0 - x_scale) * 5, x)
            builder.add(fixed, offset=(centre, 0.0, 0.0), scale=(x_scale, 1, 1))
            builder.add(sloping, offset=(centre, 0.0, 0.0), scale=(x_scale * (-1) ** (bay % 2), 1, 1))
            for y in (-7.12, -3.55, 3.55, 7.12):
                builder.screen(3.4, 0.12, (x, y, ROAD_Z + 0.018), stripe, rot=(-math.pi / 2, 0.0, 0.0))
    else:
        for x in range(-425, 426, 50):
            builder.box((0.9, 27.0, 0.9), (x, 0.0, 47.02), shadow)
            for side in (-1, 1):
                y = side * 13.10
                low_x = max(x - 25, -DECK_END + 0.25)
                high_x = min(x + 25, DECK_END - 0.25)
                diagonal(builder, (low_x, y, 47.0), (high_x, y, 53.32), 0.56, 0.45, red)
                builder.box((0.28, 0.24, 1.63), (x, side * 15.02, 55.72), trim)


def cable_height(x):
    x = abs(x)
    low, crown = 74.0, 199.08
    shoulder = 1.5
    central_x = TOWER_X - shoulder
    shore_x = TOWER_X + shoulder

    def main_span(at):
        return low + (crown - low) * (at / TOWER_X) ** 2

    def side_span(at):
        u = (at - TOWER_X) / (ANCHOR_X - TOWER_X)
        return crown - 139.0 * (1.13 * u - 0.13 * u * u)

    if x <= central_x:
        return main_span(x)
    if x >= shore_x:
        return side_span(x)

    # Hermite transition over each saddle, tangent to both suspended spans.
    u = (x - central_x) / (2 * shoulder)
    start_slope = 2 * (crown - low) * central_x / TOWER_X ** 2
    run = ANCHOR_X - TOWER_X
    end_slope = -139.0 * (1.13 - 0.26 * shoulder / run) / run
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * main_span(central_x)
            + (u ** 3 - 2 * u ** 2 + u) * 2 * shoulder * start_slope
            + (-2 * u ** 3 + 3 * u ** 2) * side_span(shore_x)
            + (u ** 3 - u ** 2) * 2 * shoulder * end_slope)


def tube(builder, points, radii, segments, material, caps=True, lateral=(0.0, 1.0, 0.0)):
    centres = [Vector(point) for point in points]
    lateral = Vector(lateral)
    angles = [math.tau * k / segments for k in range(segments)]
    rings = []
    for i, (centre, radius) in enumerate(zip(centres, radii)):
        tangent = (centres[min(i + 1, len(centres) - 1)] - centres[max(i - 1, 0)]).normalized()
        radial = tangent.cross(lateral).normalized()
        rings.append([centre + radius * (math.cos(angle) * lateral + math.sin(angle) * radial)
                      for angle in angles])
    builder.skin(rings, material, smooth=True, caps=caps)


def make_suspenders(builder, materials, detail):
    red, trim, shadow, _concrete, _asphalt, _walk, _stripe, _lamp = materials
    main_steps, side_steps = (34, 22) if detail else (12, 7)
    half = ([267.0 * k / main_steps for k in range(main_steps + 1)]
            + [268.5, 270.0, 271.5, 273.0]
            + [273.0 + (ANCHOR_X - 273.0) * k / side_steps for k in range(1, side_steps + 1)])
    stations = [-x for x in reversed(half[1:])] + half
    anchor = fp.Builder()
    if detail:
        anchor.skin([[(x, y, z + (top + 54.23) / 2)
                      for y, z in chamfered_outline(half_width, (top - 54.23) / 2, 0.36)]
                     for x, top, half_width in ((437.4, 57.7, 1.31), (444.4, 61.60, 1.63),
                                               (448.8, 61.60, 1.63), (449.3, 60.97, 1.42))],
                    red, smooth=False)
        xs = (442.45, 442.62, 444.25, 444.55)
        tube(anchor, [(x, 0.0, cable_height(x)) for x in xs], (0.73, 1.03, 1.03, 0.73),
             8, shadow, caps=False)
    else:
        anchor.box((10.2, 3.0, 7.35), (444.1, 0.0, 57.905), red)
    for side in (-1, 1):
        y = side * CABLE_Y
        tube(builder, [(x, y, cable_height(x)) for x in stations], (0.79,) * len(stations),
             8 if detail else 5, trim)

        positions = range(-430, 431, 10) if detail else range(-400, 401, 50)
        for x in positions:
            if abs(abs(x) - TOWER_X) < 7.0:
                continue
            high = cable_height(x)
            if detail:
                if x % 40 == 0:
                    xs = (x - 0.40, x - 0.27, x + 0.27, x + 0.40)
                    tube(builder, [(at, y, cable_height(at)) for at in xs], (0.72, 0.95, 0.95, 0.72),
                         6, red, caps=False)
                builder.box((0.74, 0.66, 0.67), (x, y, 55.37), red)
                for offset in (-0.22, 0.22):
                    tube(builder, [(x + offset, y, 55.51), (x + offset, y, high - 0.43)],
                         (0.12, 0.12), 3, shadow, caps=False)
            else:
                builder.beam((x, y, 54.9), (x, y, high - 0.44), 0.16, shadow, segments=4)

        for shore in (-1, 1):
            builder.add(anchor, offset=(0.0, y, 0.0), scale=(shore, 1, 1))


def add_lamps(builder, trim, lamp):
    light = fp.Builder()
    pole = [(0.0, 14.21, 55.02), (0.0, 14.21, 61.12), (0.0, 14.04, 62.20),
            (0.0, 13.53, 62.75), (0.0, 12.38, 62.79)]
    tube(light, pole, (0.18, 0.15, 0.14, 0.13, 0.12), 5, trim, lateral=(1.0, 0.0, 0.0))
    light.cylinder(0.30, 0.66, (0.0, 14.21, 55.32), trim, radius2=0.22, segments=6)
    light.prism([(x, y + 12.16) for x, y in chamfered_outline(0.235, 0.485, 0.13)],
                0.30, trim, loc=(0.0, 0.0, 62.75))
    light.box((0.27, 0.68, 0.11), (0.0, 12.13, 62.60), lamp)
    for x in range(-420, 421, 30):
        if abs(abs(x) - TOWER_X) > 12.0:
            side = 1 if (x // 30) % 2 == 0 else -1
            builder.add(light, offset=(x, 0.0, 0.0), scale=(1, side, 1))


def golden_gate():
    fp.reset()
    materials = (
        fp.mat('InternationalOrange', '#B9482D', 0.53, 0.18),
        fp.mat('OrangeEdges', '#C9583A', 0.48, 0.22),
        fp.mat('OxideSteel', '#903A2C', 0.58, 0.19),
        fp.mat('PierConcrete', '#B2A89B', 0.87, 0.00),
        fp.mat('Asphalt', '#444342', 0.91, 0.00),
        fp.mat('WalkwayConcrete', '#918681', 0.79, 0.00),
        fp.mat('RoadMarking', '#D7D0BB', 0.71, 0.00),
        fp.mat('GlowRoadLamp', '#F6D7A2', 0.39, 0.00, 0.58),
    )
    for name, detail in (('Body', True), ('LOD1', False)):
        bridge = fp.Builder()
        make_deck(bridge, materials, detail)
        tower = make_tower(materials, detail)
        for x in (-TOWER_X, TOWER_X):
            bridge.add(tower, offset=(x, 0.0, 0.0))
        make_suspenders(bridge, materials, detail)
        if detail:
            add_lamps(bridge, materials[1], materials[7])
        fp.node(name, bridge)

    # Split each tower's collision at its portal. Span boxes only enclose the solid crossbars.
    fp.collision_box(1, (8.0, 3.7, 197.8), (-TOWER_X, -11.35, 98.9))
    fp.collision_box(2, (8.0, 3.7, 197.8), (TOWER_X, -11.35, 98.9))
    fp.collision_box(3, (900.0, 30.8, 8.44), (0.0, 0.0, 50.78))
    fp.collision_box(4, (8.0, 3.7, 197.8), (-TOWER_X, 11.35, 98.9))
    fp.collision_box(5, (8.0, 3.7, 197.8), (TOWER_X, 11.35, 98.9))
    index = 6
    for x in (-TOWER_X, TOWER_X):
        for z, height, thickness in PORTALS:
            fp.collision_box(index, (thickness - 0.5, 19.0, height - 0.5), (x, 0.0, z))
            index += 1
    fp.finish('golden_gate')


if __name__ == '__main__':
    golden_gate()
