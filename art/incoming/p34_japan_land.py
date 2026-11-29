"""Himeji-style keep, high-speed train and two Japanese street buildings."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def face(builder, vertices, material, smooth=False):
    polygon = builder.bm.faces.new(vertices)
    polygon.material_index = builder._mi(material)
    polygon.smooth = smooth


def panel(builder, points, material):
    face(builder, [builder.bm.verts.new(point) for point in points], material)


def rectangle(x, y, hx, hy, z):
    return [(x + hx, y - hy, z), (x + hx, y + hy, z),
            (x - hx, y + hy, z), (x - hx, y - hy, z)]


def foundation(builder, centre, levels, mortar, stones=(), courses=0, seed=0):
    """Battered masonry. Levels are (z, half-width, half-depth)."""
    x, y = centre
    rings = [rectangle(x, y, hx, hy, z) for z, hx, hy in levels]
    builder.skin(rings, mortar, smooth=False)
    if not courses:
        return

    rng = random.Random(seed)

    def wall_point(side, u, z, relief):
        for lower, upper in zip(levels, levels[1:]):
            if z <= upper[0]:
                fraction = (z - lower[0]) / (upper[0] - lower[0])
                hx = lower[1] + (upper[1] - lower[1]) * fraction
                hy = lower[2] + (upper[2] - lower[2]) * fraction
                corners = rectangle(x, y, hx, hy, z)
                a, b = corners[side], corners[(side + 1) % 4]
                nx, ny = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
                return (a[0] + (b[0] - a[0]) * u + relief * nx,
                        a[1] + (b[1] - a[1]) * u + relief * ny, z)

    # A boundary between profile segments is also a course boundary.
    for lower, upper in zip(levels, levels[1:]):
        rows = max(1, round(courses * (upper[0] - lower[0]) /
                            (levels[-1][0] - levels[0][0])))
        step = (upper[0] - lower[0]) / rows
        for side in range(4):
            width = lower[2 if side % 2 == 0 else 1] * 2
            columns = max(3, round(width / (step * 2.85)))
            for row in range(rows):
                z = lower[0] + row * step
                shift = 0.38 if row % 2 else 0.0
                seams = [0.0] + [(i + shift + rng.uniform(-0.19, 0.19)) / columns
                                 for i in range(1, columns)] + [1.0]
                for a, b in zip(seams, seams[1:]):
                    a, b = a + 0.035 / width, b - 0.035 / width
                    bottom = z + rng.uniform(0.045, 0.085)
                    top = z + step - rng.uniform(0.045, 0.085)
                    chamfer = min((b - a) * 0.13, 0.19 / width)
                    rise = min(0.16, step * 0.13)
                    outline = [(a + chamfer, bottom), (b - chamfer, bottom + 0.035),
                               (b, bottom + rise), (b - chamfer, top),
                               (a + chamfer, top - 0.04), (a, top - rise)]
                    relief = rng.uniform(0.055, 0.15)
                    rear = [builder.bm.verts.new(wall_point(side, u, h, -0.025))
                            for u, h in outline]
                    front = [builder.bm.verts.new(wall_point(side, 0.96 * u + 0.02 * (a + b),
                                                             0.95 * h + 0.025 * (bottom + top), relief))
                             for u, h in outline]
                    stone = rng.choices(stones, weights=(5, 4, 2, 1))[0]
                    face(builder, front, stone)
                    for i in range(len(outline)):
                        j = (i + 1) % len(outline)
                        face(builder, (rear[i], rear[j], front[j], front[i]), stone)


def roof(builder, centre, width, depth, eave, rise, crown, tiles, edge,
         spans, swept, ribs=True):
    """Swept hip roof with a thick eave and cover tiles drawn over its slope."""
    x, y = centre
    nx, ny = spans
    perimeter = ([(1, -1 + 2 * i / ny) for i in range(ny)] +
                 [(1 - 2 * i / nx, 1) for i in range(nx)] +
                 [(-1, 1 - 2 * i / ny) for i in range(ny)] +
                 [(-1 + 2 * i / nx, -1) for i in range(nx)])
    profile = ((0.009, -0.19, 0.98), (0, 0, 1), (0.095, 0.045 * rise, 0.89),
               (0.36, 0.24 * rise, 0.54), (0.72, 0.64 * rise, 0.19), (1, rise, 0))
    rings = []
    for inset, height, curl in profile:
        hx = (width + (crown[0] - width) * inset) / 2
        hy = (depth + (crown[1] - depth) * inset) / 2
        rings.append([(x + u * hx, y + v * hy,
                       eave + height + swept * abs(u * v) ** 4 * curl)
                      for u, v in perimeter])

    count = len(perimeter)
    vertices = [[builder.bm.verts.new(point) for point in ring] for ring in rings]
    face(builder, list(reversed(vertices[0])), edge)
    face(builder, vertices[-1], tiles)
    for row, (lower, upper) in enumerate(zip(vertices, vertices[1:])):
        for i in range(count):
            j = (i + 1) % count
            face(builder, (lower[i], lower[j], upper[j], upper[i]), edge if row == 0 else tiles)

    if ribs:
        for i in range(count):
            j = (i + 1) % count
            strip = [[builder.bm.verts.new((
                a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                a[2] + (b[2] - a[2]) * t + lift))
                      for t, lift in ((0.41, -0.07), (0.5, 0.10), (0.59, -0.07))]
                     for ring in rings[1:] for a, b in ((ring[i], ring[j]),)]
            for lower, upper in zip(strip, strip[1:]):
                for k in range(2):
                    face(builder, (lower[k], lower[k + 1], upper[k + 1], upper[k]), edge, True)
            face(builder, (strip[0][0], strip[0][2], strip[0][1]), edge)
            face(builder, strip[-1], edge)


def ridge(builder, centre, length, z, tile, scale=1.0):
    x, y = centre
    rings = []
    for u, lift, radius in ((-0.53, 0.43, 0.10), (-0.49, 0.22, 0.25),
                            (-0.39, 0.04, 0.29), (0.39, 0.04, 0.29),
                            (0.49, 0.22, 0.25), (0.53, 0.43, 0.10)):
        rings.append([(x + u * length, y + math.cos(k * math.pi / 4) * radius * scale,
                       z + (lift + math.sin(k * math.pi / 4) * radius) * scale)
                      for k in range(8)])
    builder.skin(rings, tile, smooth=True)


def gable(builder, x, front_y, base, width, height, depth, plaster, trim, tile):
    """White dormer and upswept verge. The back of the dormer keys into the hip."""
    sign = 1 if depth > 0 else -1
    span = abs(depth)
    profile = [(-1, 0.14), (-0.78, 0.20), (-0.50, 0.45), (-0.24, 0.77),
               (0, 1), (0.24, 0.77), (0.50, 0.45), (0.78, 0.20), (1, 0.14)]
    wall_y = front_y - 0.18 * sign
    outline = [(x - width * 0.46, -0.36)]
    outline += [(x + u * width * 0.46, v * height + 0.005) for u, v in profile]
    outline += [(x + width * 0.46, -0.36)]
    builder.skin([[(px, y, base + pz) for px, pz in outline]
                  for y in (wall_y, front_y - sign * (span - 0.08))], plaster, smooth=False)
    for offset, thickness, material, start in ((-0.14, 0.16, trim, 0.07), (0, 0.17, tile, 0)):
        rings = []
        for u, v in profile:
            px = x + u * width / 2
            pz = base + v * height + offset
            y0 = front_y - start * sign
            y1 = front_y - span * sign
            rings.append([(px, y0, pz), (px, y1, pz + 0.32),
                          (px, y1, pz + 0.32 + thickness), (px, y0, pz + thickness)])
        builder.skin(rings, material, smooth=False)


def castle_window(dark, wood):
    unit = fp.Builder()
    panel(unit, [(-0.5, 0.022, -0.5), (-0.5, 0.022, 0.5),
                 (0.5, 0.022, 0.5), (0.5, 0.022, -0.5)], dark)
    unit.box((1.16, 0.22, 0.09), (0, 0.08, -0.48), wood)
    unit.box((1.09, 0.16, 0.09), (0, 0.075, 0.48), wood)
    for x in (-0.30, 0, 0.30):
        panel(unit, [(x - 0.043, 0.02, -0.45), (x - 0.043, 0.02, 0.45),
                     (x + 0.014, 0.078, 0.45), (x + 0.014, 0.078, -0.45)], wood)
        panel(unit, [(x + 0.014, 0.078, -0.45), (x + 0.014, 0.078, 0.45),
                     (x + 0.045, 0.02, 0.45), (x + 0.045, 0.02, -0.45)], wood)
    return unit


def keep_wall(builder, centre, width, depth, bottom, top, plaster, trim, window,
              bracket, windows, scale=1.0):
    x, y = centre
    builder.box((width, depth, top - bottom), (x, y, (bottom + top) / 2), plaster, bevel=0.075)
    builder.box((width + 0.10, depth + 0.10, 0.25), (x, y, bottom + 0.22), trim)
    builder.box((width + 0.17, depth + 0.17, 0.28), (x, y, top - 0.48), trim)
    sides = ((0, width, 0, depth / 2), (math.pi / 2, depth, -width / 2, 0),
             (math.pi, width, 0, -depth / 2), (-math.pi / 2, depth, width / 2, 0))
    for side, (angle, length, dx, dy) in enumerate(sides):
        cs, sn = math.cos(angle), math.sin(angle)
        for j in range(windows[side % 2]):
            u = length * ((j + 1) / (windows[side % 2] + 1) - 0.5)
            builder.add(window, (x + dx + cs * u, y + dy + sn * u, bottom * 0.48 + top * 0.52),
                        rot=(0, 0, angle), scale=(scale, 1, scale * 1.22))
        for j in range(windows[side % 2] + 2):
            u = length * ((j + 0.5) / (windows[side % 2] + 2) - 0.5)
            builder.add(bracket, (x + dx + cs * u, y + dy + sn * u, top - 0.29),
                        rot=(0, 0, angle))


def japan_castle():
    fp.reset()
    mortar = fp.mat('Foundation', '#686056', 0.97)
    stones = [fp.mat(name, color, 0.95) for name, color in
              (('WarmGranite', '#918779'), ('WeatheredGranite', '#837c71'),
               ('PaleGranite', '#a09788'), ('GreyGranite', '#77736b'))]
    plaster = fp.mat('LimePlaster', '#eee9dd', 0.86)
    trim = fp.mat('EaveTimber', '#b2aa99', 0.83)
    wood = fp.mat('Lattice', '#53463b', 0.83)
    dark = fp.mat('Openings', '#302e29', 0.93)
    tiles = fp.mat('Kawara', '#4c555a', 0.82)
    edge = fp.mat('TileCrests', '#637078', 0.76)
    castle, lod = fp.Builder(), fp.Builder()
    terrace = ((0, 27.5, 22.5), (3.0, 26.47, 21.57), (7.8, 25.2, 20.42))
    plinth = ((7.76, 14.65, 12.4), (12.35, 12.4, 10.65))
    for builder, detailed in ((castle, True), (lod, False)):
        foundation(builder, (0, 0), terrace, mortar, stones, 5 if detailed else 0, 34)
        foundation(builder, (2.5, 1.8), plinth, mortar, stones, 2 if detailed else 0, 35)

    window = castle_window(dark, wood)
    bracket = fp.Builder()
    bracket.box((0.29, 0.38, 0.18), (0, 0.13, 0.13), trim)
    centre = (2.5, 1.8)
    # (wall width, wall depth, wall base, eave, roof width, roof depth, rise, crown)
    main = ((24.6, 21.0, 12.26, 18.95, 30.2, 25.5, 3.45, (18.0, 15.3)),
            (19.5, 16.55, 19.78, 24.75, 25.3, 21.7, 3.30, (15.1, 12.75)),
            (16.45, 14.0, 25.53, 30.22, 21.7, 18.8, 2.95, (12.45, 10.15)),
            (13.65, 11.35, 30.92, 35.55, 18.5, 15.85, 3.15, (9.8, 7.5)),
            (11.0, 8.85, 36.31, 42.15, 16.2, 13.05, 7.32, (8.5, 0.65)))
    west = ((9.1, 10.6, 7.73, 14.4, 12.35, 13.5, 2.25, (5.9, 6.5)),
            (6.8, 7.55, 15.05, 19.7, 10.0, 11.15, 4.55, (4.6, 0.48)))
    rear = ((9.5, 7.15, 7.73, 13.25, 12.8, 9.45, 1.85, (6.2, 4.55)),
            (7.1, 5.5, 13.72, 17.4, 10.2, 8.45, 3.45, (4.95, 0.48)))

    for location, levels, large in ((centre, main, True), ((-18.7, 7.7), west, False),
                                    ((17.5, -14.9), rear, False)):
        x, y = location
        for i, (w, d, bottom, eave, rw, rd, rise, crown) in enumerate(levels):
            top = eave + 0.82
            bays = ((4, 3), (4, 3), (3, 3), (3, 2), (3, 2))[i] if large else (2, 2)
            keep_wall(castle, location, w, d, bottom, top, plaster, trim, window, bracket,
                      bays, 1.03 if large else 0.72)
            roof(castle, location, rw, rd, eave, rise, crown, tiles, edge,
                 spans=(8, 5) if large else (4, 3), swept=0.52 if large else 0.31)
            lod.box((w, d, top - bottom), (x, y, (bottom + top) / 2), plaster)
            roof(lod, location, rw, rd, eave, rise, crown, tiles, edge,
                 spans=(2, 2), swept=0.52 if large else 0.31, ribs=False)
            if i == len(levels) - 1:
                ridge(castle, location, crown[0], eave + rise - 0.10, edge, 1.0 if large else 0.75)

    # Low covered passages join the satellite keeps to the main podium.
    for x, y, w, d in ((-12.5, 7.7, 6.0, 4.3), (12.75, -11.35, 3.9, 4.7)):
        castle.box((w, d, 3.92), (x, y, 9.72), plaster, bevel=0.045)
        roof(castle, (x, y), w + 0.68, d + 0.62, 11.45, 1.42,
             (w * 0.69, 0.36), tiles, edge, spans=(4, 3), swept=0.16, ribs=False)
        lod.box((w, d, 3.92), (x, y, 9.72), plaster)
        roof(lod, (x, y), w + 0.68, d + 0.62, 11.45, 1.42,
             (w * 0.69, 0.36), tiles, edge, spans=(2, 2), swept=0.16, ribs=False)

    for x, y, base, width, height, depth in (
            (2.5, 13.85, 19.10, 10.8, 3.12, 4.05),
            (2.5, 11.78, 24.93, 8.8, 2.55, 3.45),
            (2.5, 8.98, 35.64, 7.55, 2.5, 3.05),
            (2.5, 7.67, 42.16, 7.2, 3.14, 3.65),
            (2.5, -4.07, 42.16, 7.2, 3.14, -3.65),
            (-18.7, 13.86, 14.55, 5.35, 1.75, 2.55)):
        gable(castle, x, y, base, width, height, depth, plaster, trim, tiles)

    body = fp.node('Body', castle)
    fp.node('LOD1', lod, parent=body)
    collision = [((53.3, 43.3, 3.0), (0, 0, 1.5)),
                 ((50.8, 41.3, 4.8), (0, 0, 5.4)),
                 ((25.4, 21.8, 4.55), (2.5, 1.8, 10.075))]
    for location, levels in ((centre, main), ((-18.7, 7.7), west), ((17.5, -14.9), rear)):
        for w, d, bottom, eave, rw, rd, rise, crown in levels:
            top = eave + min(rise * 0.52, 1.55)
            collision.append(((w, d, top - bottom), (*location, (top + bottom) / 2)))
    collision += [((6.0, 4.3, 3.92), (-12.5, 7.7, 9.72)),
                  ((3.9, 4.7, 3.92), (12.75, -11.35, 9.72)),
                  ((8.5, 3.3, 4.8), (2.5, 1.8, 46.1)),
                  ((4.6, 2.6, 2.8), (-18.7, 7.7, 22.35)),
                  ((4.95, 2.3, 2.1), (17.5, -14.9, 19.95))]
    for index, (size, location) in enumerate(collision, 1):
        fp.collision_box(index, size, location, parent=body)
    fp.finish('japan_castle')


# Section coordinates in the XZ plane, beginning at the right sill.
TRAIN_RIGHT = ((1, -0.36), (1, -0.21), (1, -0.10), (1, 0.03),
               (0.995, 0.12), (0.978, 0.39), (0.925, 0.61), (0.82, 0.78),
               (0.63, 0.90), (0.37, 0.97), (0, 1))
TRAIN_SECTION = (TRAIN_RIGHT + tuple((-x, z) for x, z in reversed(TRAIN_RIGHT[:-1])) +
                 ((-0.93, -0.60), (-0.81, -0.82), (-0.59, -1), (0, -1),
                  (0.59, -1), (0.81, -0.82), (0.93, -0.60)))


def train_ring(section):
    y, half_width, half_height, centre_z = section
    return [(x * half_width, y, centre_z + z * half_height) for x, z in TRAIN_SECTION]


def train_shell(builder, sections, white, blue, silver, black):
    rings = [train_ring(section) for section in sections]
    verts = [[builder.bm.verts.new(point) for point in ring] for ring in rings]
    face(builder, verts[0], silver)
    face(builder, list(reversed(verts[-1])), white)
    for a, b in zip(verts, verts[1:]):
        for i in range(len(TRAIN_SECTION)):
            j = (i + 1) % len(TRAIN_SECTION)
            material = blue if i in (1, 2, 3, 16, 17, 18) else (silver if 20 <= i else white)
            if i in (22, 23, 24, 25):
                material = black
            face(builder, (a[i], b[i], b[j], a[j]), material, True)
    return rings


def cab_panel(builder, rings, first, last, material, lift=0.025):
    """Raised cab detail using the hull section vertices under each corner."""
    vertices = []
    for ring in rings:
        row = []
        for i in range(first, last + 1):
            x, y, z = ring[i]
            u, v = TRAIN_SECTION[i]
            length = math.hypot(u, v)
            row.append(builder.bm.verts.new((x + lift * u / length, y, z + lift * v / length)))
        vertices.append(row)
    for a, b in zip(vertices, vertices[1:]):
        for i in range(last - first):
            face(builder, (a[i], b[i], b[i + 1], a[i + 1]), material, True)


def train_flank(builder, side, y, width, z, height, material, offset=0.021):
    """Flush inlay on the straight-sided saloon section."""
    def point(longitudinal, vertical):
        x = 1.75 * (0.995 - (vertical - (2.43 + 1.84 * 0.12)) * 0.017 / (1.84 * 0.27))
        return (side * (x + offset), longitudinal, vertical)

    points = [point(y - width / 2, z - height / 2), point(y + width / 2, z - height / 2),
              point(y + width / 2, z + height / 2), point(y - width / 2, z + height / 2)]
    panel(builder, points if side > 0 else points[::-1], material)


def running_gear(builder, bogies, steel, tire, hardware):
    for y in bogies:
        builder.box((2.46, 2.92, 0.34), (0, y, 0.72), hardware, bevel=0.07)
        for axle in (y - 1.03, y + 1.03):
            rot = (0, math.pi / 2, 0)
            builder.cylinder(0.10, 2.35, (0, axle, 0.46), steel, rot=rot, segments=8)
            for side in (-1, 1):
                builder.cylinder(0.46, 0.18, (side * 1.05, axle, 0.46), tire, rot=rot, segments=16)
                builder.cylinder(0.26, 0.055, (side * 1.157, axle, 0.46), steel, rot=rot, segments=12)
        for side in (-1, 1):
            builder.box((0.18, 2.04, 0.23), (side * 1.23, y, 0.68), steel, bevel=0.034)


def bullet_train():
    fp.reset()
    white = fp.mat('CeramicWhite', '#dee3e3', 0.34, 0.18)
    blue = fp.mat('CobaltBand', '#205481', 0.33, 0.19)
    silver = fp.mat('SatinAluminium', '#9ba6ab', 0.42, 0.54)
    black = fp.mat('BogieBlack', '#252c31', 0.72, 0.22)
    steel = fp.mat('DarkSteel', '#52606a', 0.52, 0.61)
    glass = fp.mat('Glass', '#233e4d', 0.21, 0.22)
    gasket = fp.mat('WindowGasket', '#1e2932', 0.55, 0.08)
    lamp = fp.mat('GlowHeadlamp', '#e1edf1', 0.28, 0.12, 0.45)
    red = fp.mat('GlowTailLamp', '#ab3d3c', 0.37, 0.08, 0.34)

    end = fp.Builder()
    end_sections = ((-13.64, 1.69, 1.76, 2.46), (-13.34, 1.75, 1.84, 2.43),
                    (4.15, 1.75, 1.84, 2.43), (5.8, 1.735, 1.81, 2.44),
                    (7.1, 1.69, 1.73, 2.42), (8.3, 1.57, 1.58, 2.33),
                    (9.25, 1.39, 1.39, 2.14), (10.2, 1.18, 1.18, 1.95),
                    (11.12, 0.93, 0.91, 1.75), (11.96, 0.72, 0.70, 1.61),
                    (12.65, 0.55, 0.54, 1.54), (13.14, 0.38, 0.40, 1.48),
                    (13.49, 0.21, 0.27, 1.44), (13.64, 0.075, 0.14, 1.43))
    cab_rings = train_shell(end, end_sections, white, blue, silver, black)
    cab_panel(end, cab_rings[4:8], 7, 13, gasket)
    cab_panel(end, cab_rings[5:8], 8, 12, glass, 0.049)
    for first, last in ((4, 6), (14, 16)):
        cab_panel(end, cab_rings[4:6], first, last, glass)
    headlights, taillights = fp.Builder(), fp.Builder()
    for first, last in ((3, 5), (15, 17)):
        cab_panel(end, cab_rings[8:10], first, last, gasket)
        cab_panel(headlights, cab_rings[8:10], first, last, lamp, 0.046)
        cab_panel(taillights, cab_rings[8:10], first, last, red, 0.046)
    running_gear(end, (-9.6, 1.85), steel, black, gasket)

    middle = fp.Builder()
    train_shell(middle, ((-12.48, 1.69, 1.76, 2.46), (-12.18, 1.75, 1.84, 2.43),
                         (12.18, 1.75, 1.84, 2.43), (12.48, 1.69, 1.76, 2.46)),
                white, blue, silver, black)
    running_gear(middle, (-8.85, 8.85), steel, black, gasket)
    middle.box((1.22, 5.20, 0.26), (0, 0.85, 4.35), silver, bevel=0.07)
    for y in (-1.05, -0.58, -0.11, 0.36, 0.83, 1.30, 1.77, 2.24, 2.71):
        middle.box((0.86, 0.115, 0.037), (0, y, 4.481), steel, bevel=0.012)
    middle.box((1.18, 2.89, 0.135), (0, -5.4, 4.28), silver, bevel=0.028)
    for x in (-0.23, 0.23):
        middle.beam((x, -6.37, 4.34), (x, -4.73, 4.429), 0.037, steel, segments=6)
        middle.beam((x, -4.73, 4.429), (x, -5.86, 4.48), 0.024, steel, segments=6)
    middle.box((1.25, 0.12, 0.039), (0, -5.86, 4.477), black)

    for builder, windows, doors in (
            (end, (-9.3, -7.85, -6.4, -4.95, -3.5, -2.05, -0.60, 0.85, 2.3), (-11.75, 3.45)),
            (middle, (-9.45, -7.85, -6.25, -4.65, -3.05, -1.45, 0.15,
                      1.75, 3.35, 4.95, 6.55, 8.15, 9.75), (-11.25, 11.25))):
        for side in (-1, 1):
            for y in windows:
                train_flank(builder, side, y, 1.12, 2.89, 0.43, gasket)
                train_flank(builder, side, y, 1.02, 2.89, 0.345, glass, 0.033)
            for y in doors:
                train_flank(builder, side, y, 0.43, 2.91, 0.39, gasket)
                train_flank(builder, side, y, 0.35, 2.91, 0.31, glass, 0.033)
                # The long door seams follow the shoulder, stripe and lower sill.
                profile_a = train_ring((y - 0.47, 1.75, 1.84, 2.43))
                profile_b = train_ring((y - 0.444, 1.75, 1.84, 2.43))
                profile_c = train_ring((y + 0.444, 1.75, 1.84, 2.43))
                profile_d = train_ring((y + 0.47, 1.75, 1.84, 2.43))
                first, last = (0, 6) if side > 0 else (14, 20)
                cab_panel(builder, (profile_a, profile_b), first, last, steel, 0.019)
                cab_panel(builder, (profile_c, profile_d), first, last, steel, 0.019)

    for y in (-12.57, 12.57):
        middle.box((0.7, 0.40, 0.53), (0, y, 1.27), black, bevel=0.04)

    # Car origins are at their individual base centres. A rotation maps the lead to the tail.
    car1, car3 = fp.Builder(), fp.Builder()
    car1.add(end, (0, 26.36, 0))
    car1.add(headlights, (0, 26.36, 0))
    car3.add(end, (0, -26.36, 0), rot=(0, 0, math.pi))
    car3.add(taillights, (0, -26.36, 0), rot=(0, 0, math.pi))
    fp.node('Car_1', car1, pivot=(0, 26.36, 0))
    fp.node('Car_2', middle)
    fp.node('Car_3', car3, pivot=(0, -26.36, 0))
    fp.finish('bullet_train')


def front_panel(builder, width, height, y, material, x=0, z=0):
    a, b = x - width / 2, x + width / 2
    c, d = z - height / 2, z + height / 2
    panel(builder, [(a, y, c), (a, y, d), (b, y, d), (b, y, c)], material)


def framed_opening(width, height, frame, infill, bars=()):
    builder = fp.Builder()
    front_panel(builder, width, height, 0.017, frame)
    front_panel(builder, width - 0.12, height - 0.13, 0.030, infill)
    for x in bars:
        front_panel(builder, 0.042, height - 0.11, 0.044, frame, x=x)
    return builder


def house_japan_a():
    fp.reset()
    stone = fp.mat('Footing', '#787574', 0.94)
    plaster = fp.mat('WallPlaster', '#d9ccae', 0.88)
    timber = fp.mat('Cedar', '#634c3b', 0.86)
    wood = fp.mat('CedarTrim', '#40342c', 0.83)
    amber = fp.mat('ScreenPaper', '#a6987b', 0.79)
    dark = fp.mat('WindowShadow', '#373c39', 0.52)
    tiles = fp.mat('Kawara', '#535b5d', 0.81)
    caps = fp.mat('TileCrests', '#727a79', 0.76)
    body = fp.Builder()

    foundation(body, (0, -0.19), ((0, 4.38, 3.67), (0.32, 4.31, 3.60)), stone)
    body.box((8.5, 7.10, 3.74), (0, -0.19, 2.15), plaster, bevel=0.035)
    body.box((8.56, 7.19, 0.38), (0, -0.19, 0.59), timber)
    body.box((8.65, 7.24, 0.25), (0, -0.19, 3.65), wood)
    for x in (-4.18, 4.18):
        for y in (-3.68, 3.30):
            body.box((0.23, 0.21, 3.27), (x, y, 1.98), wood)
    for x in (-2.67, -0.99, 1.20, 3.13):
        body.box((0.12, 0.13, 3.06), (x, 3.38, 1.99), timber)

    front = framed_opening(1.57, 1.34, wood, amber, (-0.46, -0.23, 0, 0.23, 0.46))
    front_panel(front, 1.46, 0.045, 0.046, wood, z=-0.29)
    side = framed_opening(1.45, 0.93, wood, dark, (-0.35, 0, 0.35))
    entrance = framed_opening(1.74, 2.54, wood, timber, (-0.50, -0.25, 0, 0.25, 0.50))
    front_panel(entrance, 1.59, 0.82, 0.055, dark, z=0.66)
    for x in (-0.53, -0.26, 0, 0.26, 0.53):
        front_panel(entrance, 0.045, 0.82, 0.069, timber, x=x, z=0.66)
    body.add(entrance, (0.11, 3.382, 1.60))
    for x in (-1.81, 2.15):
        body.add(front, (x, 3.382, 1.98))
    for y in (-1.95, 1.43):
        body.add(side, (4.261, y, 2.21), rot=(0, 0, -math.pi / 2))
        body.add(side, (-4.261, y, 2.21), rot=(0, 0, math.pi / 2))
    for x in (-2.34, 2.34):
        body.add(side, (x, -3.755, 2.18), rot=(0, 0, math.pi))

    # Raised entry step and narrow rain canopy.
    body.box((2.62, 1.02, 0.20), (0.11, 3.72, 0.10), stone, bevel=0.026)
    body.box((2.38, 0.64, 0.24), (0.11, 3.57, 0.20), timber)
    body.box((2.82, 0.31, 0.17), (0.11, 3.47, 3.05), wood)
    roof(body, (0.11, 3.64), 3.28, 1.76, 3.10, 0.61, (2.81, 0.26), tiles, caps,
         spans=(2, 1), swept=0.09, ribs=False)

    roof(body, (0, -0.25), 10.0, 8.5, 3.94, 2.65, (5.95, 0.40), tiles, caps,
         spans=(5, 4), swept=0.25)
    ridge(body, (0, -0.25), 5.95, 6.53, caps, 0.78)

    fp.node('Body', body)
    fp.finish('house_japan_a')


def house_japan_b():
    fp.reset()
    concrete = fp.mat('WarmConcrete', '#c3b8a5', 0.88)
    render = fp.mat('CreamRender', '#d7cbb4', 0.83)
    stone = fp.mat('BaseCladding', '#8f8980', 0.90)
    tile = fp.mat('StairTowerTile', '#aa9881', 0.83)
    frame = fp.mat('AnodizedFrames', '#4d5352', 0.47, 0.33)
    glass = fp.mat('Glass', '#526872', 0.28, 0.18)
    balcony = fp.mat('BalconyRail', '#6e807f', 0.51, 0.24)
    louver = fp.mat('ServiceMetal', '#817c70', 0.58, 0.24)
    body = fp.Builder()

    body.box((13.88, 9.64, 0.31), (0, -0.11, 0.155), stone, bevel=0.04)
    body.box((13.44, 9.16, 16.40), (0, -0.32, 8.48), concrete, bevel=0.045)
    body.box((12.98, 0.21, 2.67), (0, 4.25, 1.54), stone)
    body.box((2.24, 0.29, 15.87), (0.20, 4.32, 8.66), tile)
    for x in (-6.27, 6.27):
        body.box((0.55, 0.29, 15.86), (x, 4.31, 8.68), render)
    body.box((14.0, 9.68, 0.26), (0, -0.11, 16.78), render, bevel=0.037)

    parapet = ((6.88, 4.77, 16.87), (6.88, 4.77, 17.37),
               (6.63, 4.53, 17.37), (6.63, 4.53, 16.87))
    corners = [[body.bm.verts.new(p) for p in rectangle(0, -0.12, hx, hy, z)]
               for hx, hy, z in parapet]
    for lower, upper in zip(corners, corners[1:] + corners[:1]):
        for i in range(4):
            j = (i + 1) % 4
            face(body, (lower[i], lower[j], upper[j], upper[i]), concrete)
    body.box((3.35, 2.67, 1.14), (0.2, -1.28, 17.39), tile)
    body.box((3.48, 2.80, 0.14), (0.2, -1.28, 17.93), render, bevel=0.028)
    for z in (17.22, 17.37, 17.52, 17.67):
        body.box((1.28, 0.077, 0.051), (0.20, 0.066, z), louver)

    sliding = framed_opening(2.29, 1.93, frame, glass, (0,))
    stair = framed_opening(0.86, 1.24, frame, glass, (0,))
    side_window = framed_opening(1.73, 1.19, frame, glass, (0,))
    entry = framed_opening(1.67, 2.20, frame, glass, (0,))
    body.add(entry, (0.20, 4.473, 1.46))
    body.box((2.64, 0.83, 0.17), (0.20, 4.52, 2.74), render, bevel=0.028)
    for x in (-4.16, -2.26, 2.26, 4.16):
        body.add(side_window, (x, 4.365, 1.62))

    deck = fp.Builder()
    deck.box((3.50, 0.81, 0.19), (0, 0.36, 0.06), render)
    rail_outline = [(-1.743, -0.025), (-1.676, -0.025), (-1.676, 0.678),
                    (1.676, 0.678), (1.676, -0.025), (1.743, -0.025),
                    (1.743, 0.750), (-1.743, 0.750)]
    deck.prism(rail_outline, 0.69, balcony, loc=(0, 0, 0.49))
    deck.box((3.52, 0.10, 0.072), (0, 0.728, 0.855), frame)

    for level in range(5):
        floor = 2.96 + level * 2.70
        for x in (-3.71, 3.71):
            body.add(sliding, (x, 4.266, floor + 1.14))
            # The front edge of the deck is the front extent of the model.
            body.add(deck, (x, 4.24, floor))
        body.add(stair, (0.20, 4.473, floor + 1.65))
        for x in (-4.58, -1.61, 1.61, 4.58):
            body.add(side_window, (x, -4.906, floor + 1.39), rot=(0, 0, math.pi))
        for y in (-2.46, 1.68):
            body.add(side_window, (-6.728, y, floor + 1.39), rot=(0, 0, math.pi / 2))
            body.add(side_window, (6.728, y, floor + 1.39), rot=(0, 0, -math.pi / 2))

    fp.node('Body', body)
    fp.finish('house_japan_b')


if __name__ == '__main__':
    japan_castle()
    bullet_train()
    house_japan_a()
    house_japan_b()
