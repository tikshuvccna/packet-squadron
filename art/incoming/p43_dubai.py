"""Three Dubai landmarks for Packet Squadron. All dimensions are in metres."""
import math
import os
import sys

from mathutils import Vector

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


def vertical_mesh(builder, rings, bands, bottom, top, smooth=False):
    """Build a shared skin from counterclockwise XY rings in height order."""
    rows = [[builder.bm.verts.new(point) for point in ring] for ring in rings]
    n = len(rows[0])
    face(builder, rows[0][::-1], bottom)
    for i, (low, high) in enumerate(zip(rows, rows[1:])):
        color = bands[i]
        for j in range(n):
            k = (j + 1) % n
            face(builder, (low[j], low[k], high[k], high[j]),
                 color[j] if isinstance(color, list) else color, smooth)
    face(builder, rows[-1], top)


def oval(radius_x, radius_y, z, n, x=0, y=0):
    return [(x + radius_x * math.cos(a), y + radius_y * math.sin(a), z)
            for a in (math.tau * j / n for j in range(n))]


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def facade_strip(builder, lower, upper, edge, t, width, material, offset=.025):
    """A narrow trim ribbon on one planar bay, clear of the horizontal skin."""
    j = (edge + 1) % len(lower)
    a, b = lower[edge], lower[j]
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length < 2.4 * width:
        return
    shift_x, shift_y = offset * dy / length, -offset * dx / length
    dt = width / (2 * length)
    points = [mix(lower[edge], lower[j], t - dt), mix(lower[edge], lower[j], t + dt),
              mix(upper[edge], upper[j], t + dt), mix(upper[edge], upper[j], t - dt)]
    panel(builder, [(x + shift_x, y + shift_y, z) for x, y, z in points], material)


# The three buttressed wings shorten in a rotating sequence around the central core.
BURJ_TIERS = (
    (3.0, 15.5, (28, 28, 28)),
    (43, 15.1, (28, 28, 22)),
    (80, 14.6, (28, 22, 22)),
    (114, 14.0, (22, 22, 22)),
    (148, 13.2, (22, 22, 15.8)),
    (181, 12.4, (22, 15.8, 15.8)),
    (213, 11.6, (15.8, 15.8, 15.8)),
    (245, 10.9, (15.8, 15.8, 10.0)),
    (277, 10.2, (15.8, 10.0, 10.0)),
    (307, 9.4, (10.0, 10.0, 10.0)),
    (336, 8.7, (10.0, 10.0, 5.3)),
    (364, 8.0, (10.0, 5.3, 5.3)),
    (390, 7.2, (5.3, 5.3, 5.3)),
    (414, 6.4, (5.3, 5.3, 2.2)),
    (438, 5.6, (5.3, 2.2, 2.2)),
    (460, 4.8, (2.2, 2.2, 2.2)),
    (481, 4.0, (2.2, 2.2, .65)),
    (500, 3.1, (2.2, .65, .65)),
    (516, 2.45, (.65, .65, .65)),
)
BURJ_ROOF = 531.0


def burj_ring(z, core, reaches, shrink=1):
    points = []
    for wing, reach in enumerate(reaches):
        angle = math.pi / 2 + wing * math.tau / 3
        c, s = math.cos(angle), math.sin(angle)
        flank = [(core * .5, -core * math.sqrt(3) / 2),
                 (.74 * core + .12 * reach, -.66 * core),
                 (.83 * core + .41 * reach, -.60 * core),
                 (.94 * core + .60 * reach, -.50 * core),
                 (core + .82 * reach, -.43 * core),
                 (.99 * core + .965 * reach, -.27 * core)]
        section = flank + [(core + reach, 0)] + [(r, -u) for r, u in flank[:0:-1]]
        blend = min(1, 1.7 * reach / core)
        for j, (r, u) in enumerate(section):
            a = (j - 6) * math.pi / 18
            radial, across = mix((core * math.cos(a), core * math.sin(a)), (r, u), blend)
            points.append((shrink * (c * radial - s * across),
                           shrink * (s * radial + c * across), z))
    return points


def burj_tower(builder, m, lod=False):
    rings, bands = [], []

    def row(z, core, reaches, material, shrink=1):
        points = burj_ring(z, core, reaches, shrink)
        rings.append(points[::3] if lod else points)
        if len(rings) > 1:
            bands.append(material)

    for i, (z, core, reaches) in enumerate(BURJ_TIERS):
        top = BURJ_TIERS[i + 1][0] if i + 1 < len(BURJ_TIERS) else BURJ_ROOF
        row(z, core, reaches, m['Aluminum'])
        glazed = [m['Glass'] if j % 12 in (2, 3, 4, 5, 6, 7, 8) else m['SilverGlass']
                  for j in range(36)]
        if lod:
            row(top - .42, core, reaches, m['Glass'], .996)
            continue
        high = top - .56
        floor_count = math.ceil((high - z) / 4.55)
        spacing = (high - z) / floor_count
        lower = rings[-1]
        for floor in range(floor_count):
            start = z + spacing * floor
            glass_top = start + spacing * (.84 if floor < floor_count - 1 else .72)
            row(glass_top, core, reaches, glazed, 1 - .004 * (glass_top - z) / (high - z))
            end = start + spacing
            material = m['Aluminum'] if floor == floor_count - 1 else m['Spandrel']
            row(end, core, reaches, material, 1 - .004 * (end - z) / (high - z))
        upper = rings[-1]
        for j in range(36):
            length = math.dist(lower[j], lower[(j + 1) % 36])
            locations = (.2, .5, .8) if length > 6 else (.27, .73) if length > 3 else (.5,)
            for t in locations:
                facade_strip(builder, lower, upper, j, t, .13 if z < 364 else .081, m['Aluminum'])

    vertical_mesh(builder, rings, bands, m['Aluminum'], m['Roof'])
    builder.lathe([(1.96, 530.2), (1.86, 535.4), (1.27, 543), (1.20, 563),
                   (.78, 571), (.63, 589), (.21, 598.9)], m['Aluminum'], segments=8 if lod else 20)
    if lod:
        builder.cylinder(.20, 1.2, (0, 0, 599.4), m['Aluminum'], segments=8)
    else:
        for z, radius in ((535.6, 1.9), (548.7, 1.31), (562.7, 1.24), (578, .86), (589, .66)):
            builder.lathe([(radius * .94, z - .26), (radius, z), (radius, z + .32),
                           (radius * .92, z + .51)], m['Roof'], segments=16)
        builder.lathe([(.20, 598.8), (.29, 599.18), (.29, 599.78), (.17, 600)],
                      m['GlowBeacon'], segments=12)


def burj_podium(builder, m, lod=False):
    n = 24 if lod else 72
    profiles = ((45, 0), (45, .64), (44.92, .96), (44.92, 2.35),
                (44.74, 2.70), (44.74, 3.15), (42.15, 3.15), (39.72, 3.37), (39.72, 3.59))
    bands = [m[name] for name in ('Limestone', 'Roof', 'Limestone', 'Limestone',
                                  'Spandrel', 'Limestone', 'Limestone', 'Roof')]
    vertical_mesh(builder, [oval(r, r, z, n) for r, z in profiles], bands,
                  m['Limestone'], m['Limestone'])
    if lod:
        return
    pier = fp.Builder().box((.44, .50, 2.58), (0, 0, 0), m['Aluminum'], bevel=.07)
    for wing in range(3):
        angle = math.pi / 3 + wing * math.tau / 3
        c, s = math.cos(angle), math.sin(angle)
        x, y = -24.1 * s, 24.1 * c
        profiles = ((0, 6.75, 9.9), (.64, 6.72, 9.87), (3.34, 6.57, 9.72),
                    (3.62, 6.82, 9.94), (4.12, 6.45, 9.5))
        rings = [[(x + u * c - v * s, y + u * s + v * c, 2.72 + h)
                  for u, v, _ in oval(rx, ry, h, 32)] for h, rx, ry in profiles]
        vertical_mesh(builder, rings, [m['Limestone'], m['Glass'],
                                       m['Aluminum'], m['Roof']], m['Limestone'], m['Roof'], True)
        for j in range(7):
            a = math.pi * (.12 + .126 * j)
            u, v = 6.57 * math.cos(a), 9.75 * math.sin(a)
            builder.add(pier, offset=(x + u * c - v * s, y + u * s + v * c, 4.71),
                        rot=(0, 0, a - math.pi / 2 + angle))


def burj_khalifa():
    fp.reset()
    m = dict(
        Glass=fp.mat('Glass', '#7e9ba8', .27, .43),
        SilverGlass=fp.mat('SilverGlass', '#a7b7b9', .31, .43),
        Spandrel=fp.mat('Spandrel', '#60767d', .37, .50),
        Aluminum=fp.mat('Aluminum', '#d5d4cc', .35, .61),
        Roof=fp.mat('Roof', '#8b9693', .56, .39),
        Limestone=fp.mat('Limestone', '#c1ae94', .79),
        GlowBeacon=fp.mat('GlowBeacon', '#fd6848', .31, .10, 1.6),
    )
    body, lod = fp.Builder(), fp.Builder()
    for builder, simplified in ((body, False), (lod, True)):
        burj_podium(builder, m, simplified)
        burj_tower(builder, m, simplified)
    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (22, 22, 150), (0, 0, 75), parent=root)
    fp.collision_box(2, (13, 13, 214), (0, 0, 257), parent=root)
    fp.collision_box(3, (5, 5, 167), (0, 0, 447.5), parent=root)
    fp.finish('burj_khalifa')


HOTEL_BASE = 4.76
HOTEL_ROOF = 242.0


def hotel_point(z, a):
    t = (z - HOTEL_BASE) / (HOTEL_ROOF - HOTEL_BASE)
    left = -13 - 31 * math.sin(math.pi * t ** .65) + 25 * t ** 3
    right = 22 + 5 * math.sin(math.pi * t) - 3 * t ** 3
    depth = (13 + 7 * math.sin(math.pi * t)) * (1 - .80 * t ** 3)
    c, s = math.cos(a), math.sin(a)
    return ((right + left) / 2 + (right - left) / 2 * math.copysign(abs(c) ** .82, c),
            depth * math.copysign(abs(s) ** .82, s), z)


def hotel_frame_point(z, a, offset=0):
    x, y, _ = hotel_point(z, a)
    return Vector((x + offset * math.cos(a), y + offset * math.sin(a), z))


def swept_rib(builder, points, radii, material, sides=8):
    """Continuous circular strut with a fixed lateral reference in the XY plane."""
    rings = []
    for i, (point, radius) in enumerate(zip(points, radii)):
        tangent = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
        normal = Vector((0, 1, 0)).cross(tangent).normalized()
        side = tangent.cross(normal)
        rings.append([point + radius * (normal * math.cos(a) + side * math.sin(a))
                      for a in (math.tau * j / sides for j in range(sides))])
    builder.skin(rings, material)


def hotel_shell(builder, m, lod=False):
    n = 20 if lod else 40
    floors = 11 if lod else 43
    rings, bands = [], []
    bay_angles = [math.tau * (k + .5) / n for k in range(n)]
    glass = [m['Membrane'] if .19 * math.pi < a < .94 * math.pi else
             m['BlueGlass'] if .99 * math.pi < a < 1.85 * math.pi else m['Glass']
             for a in bay_angles]
    low, height = HOTEL_BASE, HOTEL_ROOF - HOTEL_BASE
    heights = [low]

    def ring(z):
        return [hotel_point(z, math.tau * j / n) for j in range(n)]

    for i in range(floors):
        start = low + height * i / floors
        end = low + height * (i + 1) / floors
        if not lod:
            heights.append(start + .84 * (end - start))
            bands.append(glass)
        heights.append(end)
        if lod:
            bands.append(glass)
        else:
            bands.append([m['Seam'] if material == m['Membrane'] else m['Spandrel']
                          for material in glass])
    rings = [ring(z) for z in heights]
    vertical_mesh(builder, rings, bands, m['Frame'], m['Frame'], True)
    if not lod:
        for edge in (2, 20, 28, 36):
            for a, b in zip(rings, rings[1:]):
                facade_strip(builder, a, b, edge, .5, .11, m['Seam'])

    # White bow ribs sweep into the tower crown on either face of the sail.
    count = 12 if lod else 29
    for a in (.85 * math.pi, 1.15 * math.pi):
        points = [hotel_frame_point(low + height * j / count, a, .31)
                  for j in range(count + 1)]
        radii = [1.08 - .74 * j / count for j in range(count + 1)]
        swept_rib(builder, points, radii, m['Frame'], 5 if lod else 8)
    builder.skin([oval(rx, ry, z, 10 if lod else 20, x) for z, x, rx, ry in
                  ((5, 18.7, 4.4, 4.9), (73, 22.55, 4.25, 4.45),
                   (151, 22.05, 3.78, 3.65), (220, 17.4, 2.6, 2.45),
                   (242, 16.25, 1.92, 1.65), (251, 16.0, 1.0, 1.0),
                   (256, 15.85, .50, .50))], m['Frame'])
    builder.lathe([(.47, 255.6), (.40, 258.9), (.18, 260)], m['Frame'],
                  (15.85, 0, 0), segments=8 if lod else 12)
    if lod:
        return

    # The fa?ade bracing follows the shell and ties into the spine and bow ribs.
    for side, angle_a, angle_b in ((1, .22 * math.pi, .85 * math.pi),
                                    (-1, 1.78 * math.pi, 1.15 * math.pi)):
        for base, end, flip in ((27, 78, False), (82, 128, True),
                                (131, 177, False), (180, 218, True)):
            a, b = (angle_b, angle_a) if flip else (angle_a, angle_b)
            points = [hotel_frame_point(base + (end - base) * j / 14,
                                        a + (b - a) * j / 14, .20)
                      for j in range(15)]
            swept_rib(builder, points, [.66] * len(points), m['Frame'], 6)
        for z in (25, 79, 129, 178, 219):
            p = hotel_frame_point(z, angle_a, .12)
            builder.beam(p, (p.x, side * (abs(p.y) + .63), z), .64, m['Seam'], 8)


def hotel_island(builder, m, lod=False):
    n = 24 if lod else 72
    profiles = ((48.2, 0), (50, .38), (50, 1.04), (48.9, 1.68), (47.5, 1.68),
                (47.15, 2.49), (46.5, 2.88), (42.3, 2.88), (40.4, 3.66),
                (33, 4.2), (28, 4.8))
    bands = [m[name] for name in ('Rock', 'Rock', 'Rock', 'Rock', 'Paving',
                                  'Frame', 'Paving', 'Green', 'Green', 'Paving')]
    if lod:
        profiles = (profiles[0], profiles[2], profiles[6], profiles[-1])
        bands = [m['Rock'], m['Rock'], m['Paving']]
    vertical_mesh(builder, [oval(r, r, z, n) for r, z in profiles], bands,
                  m['Rock'], m['Paving'])
    # Arrival canopy and the low glazing behind it.
    builder.box((14, 8, 4.0), (3.8, 11.2, 6.64), m['Glass'], bevel=.48)
    builder.box((17, 9.5, .71), (3.8, 13.1, 8.60), m['Frame'], bevel=.27)
    if not lod:
        for x in (-3.45, 11.05):
            builder.cylinder(.28, 3.65, (x, 16.6, 6.55), m['Frame'], segments=8)
        bollard = fp.Builder()
        bollard.lathe([(.24, 0), (.18, .11), (.16, .66), (.12, .74)], m['Frame'], segments=8)
        for i in range(18):
            a = math.tau * i / 18
            builder.add(bollard, offset=(44.5 * math.cos(a), 44.5 * math.sin(a), 2.87))


def hotel_platforms(builder, m, lod=False):
    x, y = -23.5, 17.4
    n = 12 if lod else 48
    profiles = ((4.2, 201.2), (9.9, 202.48), (12.5, 203.37), (12.84, 203.83),
                (12.84, 204.2), (11.81, 204.2), (11.72, 204.07))
    bands = [m[name] for name in ('Frame', 'Frame', 'Spandrel', 'Frame', 'Frame', 'Deck')]
    if lod:
        profiles = (profiles[1], profiles[3], profiles[-1])
        bands = [m['Frame'], m['Deck']]
    vertical_mesh(builder, [oval(r, r, z, n, x, y) for r, z in profiles],
                  bands, m['Frame'], m['Deck'])
    for end, anchor in (((-19.5, 14.7, 202.2), (3.0, 7.3, 192.0)),
                        ((-20.2, 19.0, 202.2), (2.1, 9.0, 196.6)),
                        ((-14.5, 16.1, 203.4), (4.6, 8.4, 201.9))):
        builder.beam(anchor, end, 1.01, m['Frame'], 6 if lod else 10)

    # The opposite cantilever is a glazed capsule with a pale aerodynamic nose.
    rear = [(p, rx, rz, 192.5) for p, rx, rz in
            ((-25, 2.1, 1.05), (-23.8, 6.15, 2.0), (-20.1, 10.3, 2.85),
             (-14, 11.8, 3.1), (-7, 11.0, 3.05), (-3, 8.2, 2.65))]
    n = 10 if lod else 28
    if lod:
        rear = rear[::2] + rear[-1:]
    angles = [math.tau * j / n for j in range(n)]
    rings = [[(25.4 + rx * math.cos(a), y0, z - rz * math.sin(a))
              for a in angles] for y0, rx, rz, z in rear]
    belt = [m['Frame'] if abs(math.sin(a + math.pi / n)) > .78 else m['BlueGlass']
            for a in angles]
    vertical_mesh(builder, rings, [belt] * (len(rings) - 1), m['Frame'], m['Frame'], True)
    for ax, bx in ((16, 18), (24, 31)):
        builder.beam((ax, -5, 185.6), (bx, -15.2, 191), 1.07, m['Frame'],
                     6 if lod else 10)
    if lod:
        return
    # An unlettered landing circle and recessed perimeter lamps.
    marking = [oval(r, r, 204.092, 48, x, y) for r in (7.15, 7.34)]
    for j in range(48):
        k = (j + 1) % 48
        panel(builder, (marking[0][j], marking[1][j], marking[1][k], marking[0][k]), m['Frame'])
    lamp = fp.Builder().cylinder(.125, .084, (0, 0, 0), m['GlowPad'], segments=8)
    for i in range(20):
        a = math.tau * i / 20
        builder.add(lamp, offset=(x + 12.29 * math.cos(a), y + 12.29 * math.sin(a), 204.215))


def sail_hotel():
    fp.reset()
    m = dict(
        Glass=fp.mat('Glass', '#5095a7', .25, .31),
        BlueGlass=fp.mat('BlueGlass', '#40758d', .27, .38),
        Spandrel=fp.mat('Spandrel', '#41636e', .44, .45),
        Frame=fp.mat('Frame', '#ece6da', .38, .24),
        Membrane=fp.mat('Membrane', '#e0d8c8', .59, .10),
        Seam=fp.mat('Seam', '#bcb8af', .46, .27),
        Rock=fp.mat('Rock', '#a49177', .85),
        Paving=fp.mat('Paving', '#c5b49a', .73),
        Green=fp.mat('Green', '#687b48', .91),
        Deck=fp.mat('Deck', '#527975', .68),
        GlowPad=fp.mat('GlowPad', '#f3d58a', .39, .08, 1.35),
    )
    body, lod = fp.Builder(), fp.Builder()
    for builder, simplified in ((body, False), (lod, True)):
        hotel_island(builder, m, simplified)
        hotel_shell(builder, m, simplified)
        hotel_platforms(builder, m, simplified)
    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (19, 15, 210), (8, 0, 109.8), parent=root)
    fp.finish('sail_hotel')


MUSEUM_LANES = (
    ((1, 13), (19, 33), (40, 55), (62, 73), (77, 86)),
    ((5, 19), (25, 39), (48, 61), (69, 84)),
    ((1, 10), (15, 27), (36, 49), (57, 66), (72, 86)),
)
MUSEUM_SEGMENTS = 88


def museum_point(theta, phi, inset=0):
    c, s = math.cos(theta), math.sin(theta)
    cp, sp = math.cos(phi), math.sin(phi)
    outside = (-.6 + 33.65 * c + 3.0 * s + .65 * math.sin(2 * theta),
               43 + 32 * s)
    inside = (4.5 + 16.7 * c + 2.35 * s,
              47.2 + 18.7 * s + .85 * c)
    x, z = mix(inside, outside, .5 + .5 * cp)
    dx, dz = outside[0] - inside[0], outside[1] - inside[1]
    length = math.hypot(dx, dz)
    y = .55 * s + (18.05 + 1.15 * s - 1.5 * c) * sp
    return (x - inset * cp * dx / length, y - inset * sp,
            z - inset * cp * dz / length)


def museum_windows(index, side):
    """Lay out three recessed ribbons in each half of the tube section."""
    k = (index + 9 * side) % MUSEUM_SEGMENTS
    theta = math.tau * index / MUSEUM_SEGMENTS
    section = [(0, 0)]
    glazing = []
    for lane, windows in enumerate(MUSEUM_LANES):
        centre = (.51, 1.46, 2.41)[lane]
        centre += .12 * math.sin(theta * (2 if lane == 1 else 3) + lane + side)
        centre += .06 * math.sin(5 * theta + 1.9 * lane + .8 * side)
        width, inset = .013, 0
        for start, end in windows:
            if start <= k <= end:
                fraction = (k - start) / (end - start)
                taper = math.sin(math.pi * fraction) ** .75
                width += (.072 + .021 * math.sin(1.4 * start)) * taper
                inset = .29 * min(1, 2.1 * taper)
                break
        left, right = centre - width / 2, centre + width / 2
        start_phi = section[-1][0]
        steps = 3 if lane == 0 else 4
        section.extend((start_phi + (left - start_phi) * j / steps, 0)
                       for j in range(1, steps + 1))
        glazing.append((len(section) - 1, any(start <= k < end for start, end in windows)))
        lip = min(.021, .24 * width)
        section.extend(((left + lip, inset), (right - lip, inset), (right, 0)))
    last = section[-1][0]
    section.extend((last + (math.pi - last) * j / 3, 0) for j in range(1, 3))
    return section, glazing


def museum_shell(builder, m, lod=False):
    n = 28 if lod else MUSEUM_SEGMENTS
    rows, bands = [], []
    for i in range(n):
        theta = math.tau * i / n
        if lod:
            section = [(math.tau * j / 12, 0) for j in range(12)]
            colors = [m['Titanium']] * len(section)
        else:
            section, colors = [], []
            for side in range(2):
                profile, windows = museum_windows(i, side)
                finish = [m['Titanium']] * len(profile)
                for edge, active in windows:
                    if active:
                        finish[edge:edge + 3] = [m['Reveal'], m['Glass'], m['Reveal']]
                if side == 1:
                    finish[13] = m['Silver']
                colors.extend(finish)
                section.extend((phi + side * math.pi, inset) for phi, inset in profile)
        rows.append([builder.bm.verts.new(museum_point(theta, phi, inset))
                     for phi, inset in section])
        bands.append(colors)
    for i, a in enumerate(rows):
        b = rows[(i + 1) % n]
        for j in range(len(a)):
            k = (j + 1) % len(a)
            face(builder, (a[j], a[k], b[k], b[j]), bands[i][j], True)


def museum_mound(builder, m, lod=False):
    n = 24 if lod else 64
    profiles = ((1, 0), (1, .4), (.96, .77), (.90, 1.65), (.82, 3.35),
                (.72, 5.95), (.61, 8.6), (.48, 10.56), (.32, 11.78),
                (.18, 12), (.08, 12.1))
    if lod:
        profiles = (profiles[0], profiles[3], profiles[6], profiles[-1])
    rings, bands = [], []
    for i, (radius, z) in enumerate(profiles):
        rings.append(oval(35 * radius, 20 * radius, z, n))
        if i == 0:
            continue
        angles = [math.tau * (k + .5) / n for k in range(n)]
        bands.append([m['Stone'] if i <= 2 or (angle > 1.33 and angle < 1.86 and i <= 8) else
                      m['GrassEdge'] if i in (3, 7) else m['Green'] for angle in angles])
    vertical_mesh(builder, rings, bands, m['Stone'], m['Green'])


def museum_entry(builder, m, lod=False):
    # The landing and steps climb the front slope to a glazed vestibule under the ring.
    stair = [(9.6, .38), (19.25, .38)]
    count = 4 if lod else 17
    for i in range(count):
        f = i / count
        y, z = 19.25 - 4.05 * f, 1.06 + 5.76 * f
        stair.extend(((y, z), (19.25 - 4.05 * (i + 1) / count, z)))
    stair.extend(((15.2, 6.82), (9.6, 6.82)))
    builder.skin([[(x, y, z) for y, z in stair] for x in (-7.9, 1.9)], m['Stone'], smooth=False)
    builder.box((9.0, 6.35, 6.35), (-3, 11.42, 9.98), m['Glass'], bevel=.44)
    builder.box((11.7, 6.85, .55), (-3, 12.13, 13.15), m['Titanium'], bevel=.23)
    if not lod:
        mullion = fp.Builder().box((.17, .26, 5.81), (0, 0, 0), m['Silver'], bevel=.024)
        for x in (-6.7, -5.46, -4.23, -1.77, -.54, .7):
            builder.add(mullion, offset=(x, 14.57, 9.73))
        for x in (-7.7, 1.7):
            builder.cylinder(.19, 6.17, (x, 14.8, 9.87), m['Titanium'], segments=8)
        for x in (-7.65, 1.66):
            builder.beam((x, 19.0, 2.02), (x, 15.18, 7.43), .07, m['Silver'], 8)
            builder.beam((x, 15.18, 7.43), (x, 10.75, 7.43), .07, m['Silver'], 8)
            for i, y in enumerate((18.86, 17.62, 16.41, 15.20, 13.05, 10.80)):
                upper = 2.02 + (19.0 - y) * 5.41 / 3.82 if i < 4 else 7.43
                builder.beam((x, y, upper - .94), (x, y, upper), .063, m['Silver'], 6)


def ring_museum():
    fp.reset()
    m = dict(
        Titanium=fp.mat('Titanium', '#c9c9c0', .29, .67),
        Silver=fp.mat('Silver', '#b8bfbb', .31, .62),
        Reveal=fp.mat('Reveal', '#798989', .40, .46),
        Glass=fp.mat('Glass', '#233f48', .27, .44),
        Stone=fp.mat('Stone', '#b9ab90', .78),
        Green=fp.mat('Green', '#6c844a', .91),
        GrassEdge=fp.mat('GrassEdge', '#7c8e53', .86),
    )
    body, lod = fp.Builder(), fp.Builder()
    for builder, simplified in ((body, False), (lod, True)):
        museum_mound(builder, m, simplified)
        museum_shell(builder, m, simplified)
        museum_entry(builder, m, simplified)
    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    # Two side piers leave the upper, lower and central flight paths open.
    fp.collision_box(1, (13.5, 16, 37), (-21.75, 0, 44), parent=root)
    fp.collision_box(2, (6.4, 14, 33), (26.6, 0, 44.5), parent=root)
    fp.finish('ring_museum')


if __name__ == '__main__':
    burj_khalifa()
    sail_hotel()
    ring_museum()
