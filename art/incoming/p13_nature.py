"""Packet Squadron vegetation and rock scenery for Blender 5.2."""
import math
import os
import random
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(os.path.dirname(HERE), 'gpt-kit')
sys.path[:0] = [HERE, KIT]
import fpkit as fp


def face(builder, vertices, material, smooth):
    polygon = builder.bm.faces.new(vertices)
    polygon.material_index = builder._mi(material)
    polygon.smooth = smooth


def shell(builder, rings, bottom, top, bands, smooth, top_band=None):
    """Join CCW rings from bottom to top, with one material per side panel."""
    rows = [[builder.bm.verts.new(point) for point in ring] for ring in rings]
    low = builder.bm.verts.new(bottom)
    high = builder.bm.verts.new(top)
    sides = len(rows[0])
    for index, (lower, upper) in enumerate(zip(rows, rows[1:])):
        for side, a in enumerate(lower):
            following = (side + 1) % sides
            b, c, d = lower[following], upper[following], upper[side]
            material = bands[index][side]
            if (a.co - c.co).length_squared <= (b.co - d.co).length_squared:
                face(builder, (a, b, c), material, smooth)
                face(builder, (a, c, d), material, smooth)
            else:
                face(builder, (a, b, d), material, smooth)
                face(builder, (b, c, d), material, smooth)
    smooth_base = smooth and low.co.z != 0.0
    if top_band is None:
        top_band = bands[-1]
    for side in range(sides):
        following = (side + 1) % sides
        face(builder, (low, rows[0][following], rows[0][side]), bands[0][side], smooth_base)
        face(builder, (rows[-1][side], rows[-1][following], high), top_band[side], smooth)


def wood(builder, stations, sides, bark, twist=0.0):
    """Sweep a tapered trunk or branch through (x, y, z, radius) stations."""
    centers = [Vector((x, y, z)) for x, y, z, _ in stations]
    rings = []
    for index, (center, station) in enumerate(zip(centers, stations)):
        tangent = centers[min(index + 1, len(centers) - 1)] - centers[max(index - 1, 0)]
        ground = center.z == 0.0
        normal = Vector((0, 0, 1)) if ground else tangent.normalized()
        along = Vector((0, 1, 0)).cross(normal).normalized()
        across = normal.cross(along)
        ring = []
        for side in range(sides):
            angle = math.tau * side / sides + twist * index
            flute = 1.0 + (0.20 if ground else 0.08) * math.cos(3 * angle)
            offset = math.cos(angle) * along + math.sin(angle) * across
            ring.append(center + offset * station[3] * flute)
        rings.append(ring)
    bands = [tuple(bark[int(side in (1, 2) or (len(rings) > 5 and index in (4, 6, 8)))]
                   for side in range(sides)) for index in range(len(rings) - 1)]
    shell(builder, rings, centers[0], centers[-1], bands, True)


def foliage(builder, rng, center, radii, sides, colors, tone):
    """An irregular closed leaf mass with coherent shade around its volume."""
    x, y, z = center
    rx, ry, rz = radii
    phase = rng.uniform(0, math.tau)
    lean_x, lean_y = rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18)
    outline = [rng.uniform(0.87, 1.12) for _ in range(sides)]
    rings = []
    for row, (height, spread) in enumerate(((-0.63, 0.73), (-0.19, 1.00), (0.31, 0.95), (0.73, 0.65))):
        ring = []
        for side in range(sides):
            angle = math.tau * side / sides + phase + (0.20 if row % 2 else 0)
            extent = spread * outline[side] * rng.uniform(0.94, 1.06)
            ring.append((x + rx * (extent * math.cos(angle) + lean_x * height),
                         y + ry * (extent * math.sin(angle) + lean_y * height),
                         z + rz * (height + rng.uniform(-0.09, 0.09))))
        rings.append(ring)
    sector = rng.randrange(sides)
    dark = (sector, (sector + 1) % sides)
    bands = [tuple(colors[max(0, tone - 1) if side in dark else tone] for side in range(sides)),
             (colors[tone],) * sides,
             tuple(colors[tone + 1] if side not in dark else colors[tone] for side in range(sides))]
    shell(builder, rings, (x - lean_x * rx, y - lean_y * ry, z - rz),
          (x + lean_x * rx, y + lean_y * ry, z + rz), bands, True)


def frond(builder, base, angle, reach, rise, drop, sweep, blade, tip_color):
    """Folded rachis and tapered pinnae, each pair curving towards the tip."""
    forward = Vector((math.cos(angle), math.sin(angle), 0))
    lateral = Vector((-forward.y, forward.x, 0))
    root = Vector(base)

    def point(t, cross=0.0, lift=0.0):
        pos = root + reach * t * forward + (sweep * t * t + cross) * lateral
        pos.z += rise * math.sin(math.pi * 0.87 * t) - drop * t * t + lift
        return pos

    def width(t):
        return 0.045 + 0.13 * math.sin(math.pi * t) ** 0.8

    sections = []
    stations = (0.0, 0.15, 0.31, 0.46, 0.60, 0.74, 0.88)
    for t in stations:
        half = width(t)
        sections.append([builder.bm.verts.new(point(t, cross, lift))
                         for cross, lift in ((-half, -0.045), (0, 0.015), (half, -0.045))])
    for first, second in zip(sections, sections[1:]):
        for side in range(2):
            face(builder, (first[side], second[side], second[side + 1], first[side + 1]), blade, True)
    tip = builder.bm.verts.new(point(1.0))
    for side in range(2):
        face(builder, (sections[-1][side], tip, sections[-1][side + 1]), tip_color, True)

    for side, edge in ((-1, 0), (1, 2)):
        for index, (start, end) in enumerate(zip(stations, stations[1:])):
            t = (start + end) / 2 + 0.020 * (side == 1)
            span = 0.69 * math.sin(math.pi * t) ** 0.7 * (1.0 - 0.37 * t)
            a, d = sections[index][edge], sections[index + 1][edge]
            b = builder.bm.verts.new(point(t, side * span * 0.90, -0.080))
            c = builder.bm.verts.new(point(end + 0.091, side * span, -0.17 - 0.10 * t))
            material = tip_color if index >= 4 else blade
            triangles = ((a, b, d), (b, c, d))
            for triangle in triangles:
                face(builder, triangle if side == -1 else triangle[::-1], material, True)


def tree_palm():
    fp.reset()
    builder = fp.Builder()
    bark = (fp.mat('Date bark', '#80694d', 0.92), fp.mat('Old leaf bases', '#675440', 0.95))
    deep = fp.mat('Crown bases', '#667041', 0.92)
    mature = fp.mat('Date fronds', '#527245', 0.82)
    young = fp.mat('Young fronds', '#6d8548', 0.81)
    tip = fp.mat('Frond tips', '#829456', 0.84)
    for material in (mature, young, tip):
        material.use_backface_culling = False
    wood(builder, ((0, 0, 0, 0.47), (0, 0, 0.34, 0.39), (-0.13, 0.09, 1.49, 0.29),
                   (-0.22, 0.16, 3.38, 0.25), (-0.19, 0.21, 5.52, 0.25),
                   (-0.07, 0.22, 7.49, 0.30), (0.02, 0.20, 8.03, 0.40),
                   (0.07, 0.18, 8.54, 0.31)), 7, bark, 0.09)
    rng = random.Random(1301)
    foliage(builder, rng, (0.09, 0.18, 8.45), (0.53, 0.53, 0.57), 6, (bark[1], deep, mature), 1)
    for index in range(8):
        angle = math.tau * index / 8 + rng.uniform(-0.12, 0.12)
        frond(builder, (0.09, 0.18, 8.47 + rng.uniform(-0.14, 0.14)), angle,
              rng.uniform(3.27, 3.66), rng.uniform(0.55, 0.86), rng.uniform(1.65, 2.33),
              rng.uniform(-0.49, 0.49), mature, young)
    for index in range(4):
        angle = math.tau * (index + 0.44) / 4 + rng.uniform(-0.21, 0.21)
        frond(builder, (0.08, 0.17, 8.67), angle, rng.uniform(1.85, 2.69),
              rng.uniform(1.40, 1.75), rng.uniform(0.37, 0.62), rng.uniform(-0.3, 0.3), young, tip)
    fp.node('Body', builder)
    fp.finish('tree_palm')


def tree_olive():
    fp.reset()
    builder = fp.Builder()
    bark = (fp.mat('Olive bark', '#786d57', 0.95), fp.mat('Olive bark fissures', '#564e41', 0.96))
    colors = (fp.mat('Olive inner leaves', '#4e5d3d', 0.93), fp.mat('Olive leaves', '#64744f', 0.90),
              fp.mat('Olive silvery leaves', '#798761', 0.88), fp.mat('Olive exposed leaves', '#8e9871', 0.90))
    wood(builder, ((0, 0, 0, 0.65), (0.06, -0.01, 0.35, 0.54), (-0.25, 0.11, 1.12, 0.46),
                   (-0.39, 0.16, 1.78, 0.39), (-0.15, 0.29, 2.34, 0.28),
                   (-0.49, 0.57, 3.76, 0.12)), 8, bark, 0.18)
    wood(builder, ((-0.20, 0.12, 1.18, 0.30), (0.54, -0.06, 1.90, 0.26),
                   (0.99, -0.45, 2.66, 0.18), (1.79, -0.59, 3.83, 0.08)), 5, bark, 0.18)
    wood(builder, ((-0.32, 0.14, 1.62, 0.25), (-1.13, -0.14, 2.18, 0.22),
                   (-1.70, -0.48, 2.87, 0.17), (-2.30, -0.75, 3.71, 0.07)), 5, bark, -0.13)
    wood(builder, ((-0.20, 0.29, 2.26, 0.22), (0.28, 0.99, 2.80, 0.15),
                   (0.65, 1.76, 3.88, 0.07)), 5, bark)
    wood(builder, ((0.51, -0.10, 1.91, 0.17), (0.49, -0.94, 2.57, 0.12),
                   (0.18, -1.78, 3.78, 0.05)), 5, bark)
    rng = random.Random(1302)
    lobes = (
        ((-1.95, -0.60, 3.96), (1.60, 1.29, 0.96), 1),
        ((0.07, -1.93, 4.19), (1.35, 1.61, 0.99), 1),
        ((1.77, -0.88, 4.27), (1.69, 1.42, 1.02), 1),
        ((2.05, 0.37, 4.68), (1.23, 1.32, 1.04), 2),
        ((0.74, 1.85, 4.40), (1.39, 1.55, 0.97), 1),
        ((-1.01, 1.77, 4.39), (1.39, 1.39, 1.00), 1),
        ((-1.56, 0.56, 4.97), (1.30, 1.14, 0.93), 2),
        ((0.00, 0.21, 4.50), (1.62, 1.58, 1.38), 1),
        ((0.63, 0.27, 5.20), (1.32, 1.12, 0.80), 2),
    )
    for center, radii, tone in lobes:
        foliage(builder, rng, center, radii, 7, colors, tone)
    fp.node('Body', builder)
    fp.finish('tree_olive')


def tree_pine():
    fp.reset()
    builder = fp.Builder()
    bark = (fp.mat('Pine bark', '#745241', 0.95), fp.mat('Pine furrows', '#574238', 0.95))
    needles = (fp.mat('Needles interior', '#314b37', 0.95), fp.mat('Pine needles', '#405b40', 0.91),
               fp.mat('Pine branch ends', '#536c48', 0.92), fp.mat('Pine new growth', '#62784d', 0.91))
    wood(builder, ((0, 0, 0, 0.40), (0.01, 0, 0.26, 0.30), (0.05, -0.05, 1.72, 0.21),
                   (0.03, 0.03, 3.27, 0.17), (0.03, 0.04, 5.37, 0.11)), 7, bark, 0.06)
    # Height, spread, branch-end height variation, and material of the band above.
    profile = ((2.68, 0.13, 0.03, 0), (3.14, 1.80, 0.52, 0), (3.72, 2.99, 0.60, 2),
               (4.34, 2.39, 0.51, 1), (5.28, 1.65, 0.35, 0), (5.52, 2.64, 0.47, 2),
               (6.21, 2.28, 0.43, 1), (7.04, 1.49, 0.35, 0), (7.37, 2.22, 0.45, 2),
               (8.02, 1.88, 0.34, 1), (8.79, 1.23, 0.29, 0), (9.07, 1.76, 0.36, 2),
               (9.70, 1.49, 0.26, 1), (10.38, 0.96, 0.20, 0), (10.67, 1.38, 0.26, 2),
               (11.29, 1.09, 0.18, 1), (11.95, 0.63, 0.15, 1), (12.23, 0.82, 0.14, 3),
               (12.82, 0.58, 0.09, 2), (13.42, 0.30, 0.06, 3))
    rng = random.Random(1303)
    sides = 12
    rings, bands = [], []
    for index, (height, radius, variation, color) in enumerate(profile):
        ring, band = [], []
        for side in range(sides):
            angle = math.tau * side / sides + 0.08 * math.sin(index * 0.61)
            spur = math.cos(5 * angle + 0.64 * index)
            reach = radius * (1 + 0.14 * spur + rng.uniform(-0.07, 0.07))
            z = height + variation * (0.48 * math.sin(3 * angle + index * 0.52) - 0.25 * spur)
            ring.append((reach * math.cos(angle) + 0.17 * math.sin(height * 0.45),
                         0.95 * reach * math.sin(angle) + 0.11 * math.sin(height * 0.72), z))
            band.append(needles[max(0, color - 1) if side in (2, 3, 4) else color])
        rings.append(ring)
        if index < len(profile) - 1:
            bands.append(tuple(band))
    shell(builder, rings, (0.13, 0.05, 2.61), (0.08, -0.12, 14.0), bands, True)
    fp.node('Body', builder)
    fp.finish('tree_pine')


def tree_broadleaf():
    fp.reset()
    builder = fp.Builder()
    bark = (fp.mat('Broadleaf bark', '#685745', 0.95), fp.mat('Broadleaf bark ridges', '#7c674f', 0.96))
    colors = (fp.mat('Broadleaf shaded leaves', '#38573c', 0.94), fp.mat('Broadleaf foliage', '#47673e', 0.90),
              fp.mat('Broadleaf sunlit leaves', '#597745', 0.89), fp.mat('Broadleaf new leaves', '#6c874e', 0.88))
    wood(builder, ((0, 0, 0, 0.63), (0, 0, 0.40, 0.48), (-0.11, 0.08, 2.20, 0.35),
                   (-0.15, 0.18, 4.34, 0.29), (0.10, 0.31, 7.63, 0.11)), 6, bark, 0.14)
    wood(builder, ((-0.11, 0.09, 3.05, 0.25), (-0.90, 0.37, 4.85, 0.22),
                   (-2.50, 0.78, 7.12, 0.10)), 5, bark)
    wood(builder, ((-0.12, 0.13, 3.76, 0.27), (1.30, -0.49, 5.20, 0.19),
                   (2.78, -1.18, 7.82, 0.08)), 5, bark)
    wood(builder, ((-0.11, 0.09, 3.36, 0.23), (0.29, -1.01, 4.83, 0.17),
                   (0.45, -2.65, 7.29, 0.08)), 5, bark)
    wood(builder, ((-0.10, 0.16, 4.02, 0.23), (0.18, 1.50, 5.75, 0.16),
                   (0.48, 2.61, 7.96, 0.08)), 5, bark)
    rng = random.Random(1304)
    lobes = (
        ((-2.75, 0.66, 7.29), (2.43, 2.24, 2.13), 1),
        ((-1.87, -1.80, 7.77), (2.37, 2.23, 2.22), 1),
        ((0.40, -2.61, 7.48), (2.39, 2.48, 2.04), 1),
        ((2.66, -1.14, 8.00), (2.52, 2.29, 2.20), 2),
        ((2.68, 1.34, 8.43), (2.28, 2.44, 2.23), 1),
        ((0.49, 2.76, 8.07), (2.38, 2.35, 2.08), 1),
        ((-1.53, 2.05, 9.22), (2.31, 2.02, 2.00), 2),
        ((-0.58, -0.63, 9.60), (3.02, 2.68, 2.37), 2),
        ((1.27, 0.83, 9.71), (2.72, 2.51, 2.24), 2),
    )
    for center, radii, tone in lobes:
        foliage(builder, rng, center, radii, 8, colors, tone)
    fp.node('Body', builder)
    fp.finish('tree_broadleaf')


def tree_blossom():
    fp.reset()
    builder = fp.Builder()
    bark = (fp.mat('Cherry bark', '#654b48', 0.91), fp.mat('Cherry bark sheen', '#85635d', 0.86))
    colors = (fp.mat('Blossom interior', '#a56878', 0.92), fp.mat('Rose petals', '#be8190', 0.89),
              fp.mat('Cherry petals', '#d79ba8', 0.87), fp.mat('Pale cherry petals', '#e7b6be', 0.86))
    wood(builder, ((0, 0, 0, 0.46), (-0.10, 0.05, 0.34, 0.40), (-0.25, 0.13, 1.78, 0.32),
                   (0.07, 0.11, 2.91, 0.27), (0.22, 0.30, 4.15, 0.19), (-0.30, 0.57, 6.65, 0.08)), 7, bark, 0.12)
    wood(builder, ((-0.21, 0.13, 1.81, 0.25), (-1.31, 0.32, 3.36, 0.20),
                   (-2.06, 0.86, 4.37, 0.14), (-2.90, 1.31, 5.70, 0.06)), 5, bark)
    wood(builder, ((0.01, 0.12, 2.72, 0.21), (1.36, 0.34, 3.89, 0.17),
                   (2.75, 0.63, 5.55, 0.08)), 5, bark)
    wood(builder, ((-0.09, 0.10, 2.49, 0.21), (-0.67, -1.31, 3.80, 0.14),
                   (-1.06, -2.41, 5.66, 0.06)), 5, bark)
    wood(builder, ((0.13, 0.23, 3.78, 0.14), (0.49, 1.58, 4.64, 0.12),
                   (0.52, 2.58, 6.14, 0.06)), 5, bark)
    rng = random.Random(1305)
    lobes = (
        ((-2.76, 1.18, 5.85), (1.90, 1.90, 1.60), 1),
        ((-2.41, -0.66, 6.20), (1.86, 1.88, 1.75), 2),
        ((-1.00, -2.44, 5.76), (2.01, 1.93, 1.52), 1),
        ((1.15, -2.15, 6.34), (2.01, 2.03, 1.72), 2),
        ((2.76, 0.48, 5.94), (1.88, 2.13, 1.70), 1),
        ((2.18, 1.78, 6.77), (1.84, 2.08, 1.83), 2),
        ((0.43, 2.60, 6.31), (2.04, 1.94, 1.67), 1),
        ((-0.55, 0.96, 7.31), (2.47, 2.21, 1.70), 2),
        ((0.35, -0.62, 7.03), (2.54, 2.11, 1.77), 1),
    )
    for center, radii, tone in lobes:
        foliage(builder, rng, center, radii, 7, colors, tone)
    fp.node('Body', builder)
    fp.finish('tree_blossom')


def stone(builder, outline, sections, materials, summit):
    """Expose bed edges on a single watertight, angular stone surface."""
    sides = len(outline)
    rings, bands = [], []
    for x, y, z, rx, ry, dip_x, dip_y, bedding in sections:
        rings.append([(x + rx * u, y + ry * v, z + dip_x * u + dip_y * v) for u, v in outline])
        bands.append(tuple(materials[bedding[side * len(bedding) // sides]] for side in range(sides)))
    shell(builder, rings, (0, 0, 0), summit, bands[:-1], False, top_band=bands[-1])


def rock_a():
    fp.reset()
    builder = fp.Builder()
    materials = (fp.mat('Weathered sandstone', '#a18465', 0.96),
                 fp.mat('Buff sandstone', '#b69975', 0.95),
                 fp.mat('Iron-rich sandstone', '#97735a', 0.96),
                 fp.mat('Pale sandstone bed', '#c2a684', 0.94),
                 fp.mat('Sandstone surface rind', '#ab9074', 0.96))
    outline = ((1.00, 0.05), (0.81, 0.56), (0.46, 0.81), (-0.20, 1.00),
               (-0.61, 0.78), (-0.93, 0.43), (-1.00, -0.10), (-0.84, -0.54),
               (-0.38, -0.90), (0.14, -1.00), (0.69, -0.75), (0.87, -0.33))
    # Centre X/Y, height, X/Y half-spread, bed dip along X/Y, and material sectors.
    sections = (
        (0.00, 0.00, 0.00, 2.82, 2.44, 0.00, 0.00, (0, 0, 2, 0)),
        (0.12, -0.09, 0.60, 3.91, 3.22, 0.11, -0.09, (0, 1, 0, 0)),
        (0.03, 0.00, 1.40, 4.00, 3.49, 0.29, -0.14, (1, 1, 0, 1)),
        (-0.06, -0.02, 1.79, 3.92, 3.41, 0.32, -0.17, (2, 0, 2, 2)),
        (-0.02, -0.01, 1.94, 3.79, 3.32, 0.32, -0.17, (1, 1, 0, 1)),
        (-0.08, 0.02, 2.20, 3.83, 3.30, 0.33, -0.17, (1, 4, 0, 1)),
        (-0.15, 0.05, 2.79, 3.62, 3.16, 0.40, -0.17, (3, 1, 1, 3)),
        (-0.17, 0.04, 2.93, 3.55, 3.07, 0.40, -0.17, (0, 0, 2, 0)),
        (-0.19, 0.05, 3.19, 3.45, 2.97, 0.40, -0.17, (1, 4, 0, 1)),
        (-0.20, 0.16, 3.67, 3.17, 2.74, 0.39, -0.20, (4, 1, 0, 4)),
        (-0.30, 0.27, 4.09, 2.42, 2.35, 0.32, -0.19, (1, 1, 4, 4)),
        (-0.43, 0.40, 4.46, 1.42, 1.46, 0.17, -0.12, (4, 1, 4, 4)),
        (-0.51, 0.36, 4.65, 0.79, 0.92, 0.11, -0.08, (4,)),
    )
    stone(builder, outline, sections, materials, (-0.75, 0.51, 5.0))
    fp.node('Body', builder)
    fp.finish('rock_a')


def rock_b():
    fp.reset()
    builder = fp.Builder()
    materials = (fp.mat('Sandstone talus', '#9e7653', 0.96),
                 fp.mat('Ochre sandstone', '#b18560', 0.94),
                 fp.mat('Rust sandstone bed', '#93694f', 0.96),
                 fp.mat('Pale sandstone ledge', '#c2a07b', 0.94),
                 fp.mat('Weathered caprock', '#aa8569', 0.95),
                 fp.mat('Caprock fractures', '#98775f', 0.96))
    outline = ((1.00, 0.02), (0.89, 0.38), (0.56, 0.65), (0.22, 0.94),
               (-0.20, 1.00), (-0.54, 0.71), (-0.89, 0.64), (-1.00, 0.13),
               (-0.83, -0.26), (-0.75, -0.62), (-0.36, -0.81), (0.04, -1.00),
               (0.49, -0.83), (0.85, -0.43))
    sections = (
        (0.00, 0.00, 0.00, 6.30, 4.60, 0.00, 0.00, (0, 0, 2, 0)),
        (-0.05, 0.00, 0.53, 7.00, 5.00, 0.11, 0.17, (0, 1, 0, 0)),
        (-0.13, 0.12, 1.49, 6.13, 4.54, 0.22, 0.24, (1, 1, 0, 0)),
        (-0.19, 0.16, 2.78, 5.05, 3.92, 0.36, 0.27, (2, 2, 0, 2)),
        (-0.28, 0.22, 3.02, 4.86, 3.80, 0.36, 0.27, (1, 1, 0, 1)),
        (-0.38, 0.31, 3.48, 4.69, 3.60, 0.40, 0.33, (1, 4, 2, 1)),
        (-0.49, 0.29, 4.56, 4.38, 3.41, 0.44, 0.38, (3, 1, 0, 3)),
        (-0.50, 0.32, 4.80, 4.35, 3.36, 0.44, 0.38, (1, 1, 0, 1)),
        (-0.48, 0.38, 5.39, 4.20, 3.24, 0.48, 0.37, (1, 4, 2, 1)),
        (-0.41, 0.42, 6.75, 4.02, 3.08, 0.46, 0.40, (2, 4, 2, 2)),
        (-0.35, 0.38, 7.05, 3.86, 2.99, 0.46, 0.40, (1, 1, 2, 1)),
        (-0.29, 0.41, 7.97, 3.90, 3.01, 0.42, 0.38, (1, 4, 2, 1)),
        (-0.13, 0.36, 8.74, 3.94, 3.14, 0.39, 0.36, (3, 3, 4, 3)),
        (-0.09, 0.33, 8.96, 4.07, 3.22, 0.39, 0.36, (4, 1, 5, 4)),
        (0.11, 0.39, 9.67, 4.04, 3.08, 0.31, 0.33, (4, 4, 5, 4)),
        (0.43, 0.33, 10.86, 3.72, 2.77, 0.23, 0.37, (4, 4, 5, 4)),
        (0.69, 0.42, 11.36, 2.49, 2.07, 0.10, 0.30, (4, 3, 5, 4)),
        (0.82, 0.47, 11.53, 1.43, 1.43, 0.05, 0.22, (4,)),
    )
    stone(builder, outline, sections, materials, (1.00, 1.20, 12.0))
    fp.node('Body', builder)
    fp.finish('rock_b')


def rock_c():
    fp.reset()
    builder = fp.Builder()
    materials = (fp.mat('Grey fractured stone', '#6d6f70', 0.94),
                 fp.mat('Alpine stone', '#85878a', 0.90),
                 fp.mat('Grey stone ridge', '#9a9a99', 0.89),
                 fp.mat('Mica seam', '#b1afab', 0.88),
                 fp.mat('Weathered stone base', '#7a7b74', 0.96))
    outline = ((1.00, 0.13), (0.79, 0.55), (0.28, 0.84), (-0.19, 1.00),
               (-0.67, 0.76), (-0.90, 0.58), (-1.00, 0.08), (-0.82, -0.44),
               (-0.53, -0.80), (-0.06, -1.00), (0.49, -0.86), (0.78, -0.42))
    sections = (
        (0.00, 0.00, 0.00, 2.67, 2.42, 0.00, 0.00, (4, 4, 0, 4)),
        (-0.03, -0.06, 0.35, 3.02, 2.96, 0.07, 0.07, (1, 4, 0, 1)),
        (-0.03, 0.02, 0.93, 2.78, 2.77, 0.18, 0.15, (1, 2, 0, 1)),
        (-0.25, 0.03, 1.29, 2.62, 2.69, 0.21, 0.20, (3, 1, 0, 2, 2, 3)),
        (-0.27, 0.05, 1.37, 2.59, 2.63, 0.21, 0.20, (2, 1, 0, 0)),
        (-0.44, 0.24, 1.80, 2.22, 2.34, 0.25, 0.29, (2, 1, 0, 1)),
        (-0.57, 0.38, 2.19, 1.56, 1.73, 0.21, 0.30, (2, 1, 1, 1)),
        (-0.60, 0.53, 2.42, 1.17, 1.12, 0.17, 0.29, (1, 2, 1, 1)),
        (-0.74, 0.67, 2.61, 0.60, 0.64, 0.09, 0.16, (1,)),
    )
    stone(builder, outline, sections, materials, (-0.86, 0.88, 3.0))
    fp.node('Body', builder)
    fp.finish('rock_c')


if __name__ == '__main__':
    tree_palm()
    tree_olive()
    tree_pine()
    tree_broadleaf()
    tree_blossom()
    rock_a()
    rock_b()
    rock_c()
