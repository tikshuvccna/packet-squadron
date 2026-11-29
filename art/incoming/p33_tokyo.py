"""Tokyo Tower and Rainbow Bridge for Packet Squadron."""
import math
import os
import sys

from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def palette(rows):
    return {name: fp.mat(name, color, rough, metal, emit)
            for name, color, rough, metal, emit in rows}


def octagon(half_x, half_y, cut):
    return [(-half_x + cut, -half_y), (half_x - cut, -half_y),
            (half_x, -half_y + cut), (half_x, half_y - cut),
            (half_x - cut, half_y), (-half_x + cut, half_y),
            (-half_x, half_y - cut), (-half_x, -half_y + cut)]


def rings_z(profiles, x=0, y=0):
    return [[(x + u, y + v, z) for u, v in octagon(hx, hy, cut)]
            for z, hx, hy, cut in profiles]


def colored_skin(body, rings, materials, smooth=False):
    """Closed skin with CCW rings viewed from the end of the run."""
    vertices = [[body.bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vertices[0])
    for lower, upper, material in zip(vertices, vertices[1:], materials):
        index = body._mi(material)
        for k in range(n):
            j = (k + 1) % n
            face = body.bm.faces.new((lower[k], lower[j], upper[j], upper[k]))
            face.material_index = index
            face.smooth = smooth
    for cap, material in ((vertices[0][::-1], materials[0]), (vertices[-1], materials[-1])):
        body.bm.faces.new(cap).material_index = body._mi(material)


def strut(body, start, end, width, depth, material):
    a, b = Vector(start), Vector(end)
    direction = b - a
    rotation = Vector((0, 0, 1)).rotation_difference(direction.normalized()).to_euler()
    body.box((width, depth, direction.length), (a + b) / 2, material, rotation)


def mix(a, b, t):
    return tuple(u + (v - u) * t for u, v in zip(a, b))


# (Elevation, half-span between corner-leg centres). The foot is flared;
# above the main observatory the nearly straight trunk tapers to the mast.
TOWER_PROFILE = [(2, 35.5), (12, 33.0), (24, 30.15), (38, 27.25),
                 (52, 24.35), (64, 22.05), (77, 19.90), (89, 18.15),
                 (103, 16.40), (117, 14.85), (131, 13.52), (145, 12.45),
                 (156, 11.45), (171, 10.15), (184, 9.03), (197, 8.04),
                 (210, 7.13), (223, 6.23), (235, 5.44), (246, 4.78),
                 (255, 4.23), (265, 3.65), (275, 2.95)]


def tower_radius(z):
    for (low, r0), (high, r1) in zip(TOWER_PROFILE, TOWER_PROFILE[1:]):
        if z <= high:
            return r0 + (r1 - r0) * (z - low) / (high - low)
    return TOWER_PROFILE[-1][1]


def tower_color(m, z):
    white_bands = ((103, 145), (171, 197), (223, 246), (265, 275))
    return m['Ivory'] if any(low <= z < high for low, high in white_bands) else m['Vermilion']


def leg_chords(body, m):
    leg = fp.Builder()
    levels = [z for z, _ in TOWER_PROFILE if z <= 145]
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))

    def point(z, corner):
        spread = 2.25 - (z - 2) * .0105
        return (tower_radius(z) + corner[0] * spread,
                tower_radius(z) + corner[1] * spread, z)

    colors = [tower_color(m, (a + b) / 2) for a, b in zip(levels, levels[1:])]
    for corner in corners:
        rings = []
        for z in levels:
            x, y, _ = point(z, corner)
            half = .96 - .0035 * (z - 2)
            rings.append(rings_z([(z, half, half, .24 * half)], x, y)[0])
        colored_skin(leg, rings, colors)
    for z in levels[1:-1]:
        material = tower_color(m, z - .5)
        for i, corner in enumerate(corners):
            a, b = point(z, corner), point(z, corners[(i + 1) % 4])
            strut(leg, a, b, .51, .55, material)
        strut(leg, point(z, corners[0]), point(z, corners[2]), .65, .65, material)
    for low, high, material in zip(levels, levels[1:], colors):
        for i, corner in enumerate(corners):
            next_corner = corners[(i + 1) % 4]
            a, b = point(low, corner), point(high, next_corner)
            c, d = point(low, next_corner), point(high, corner)
            # Offset the lighter reverse diagonal into the leg at its crossing.
            inward = Vector((tower_radius(low), tower_radius(low), low)) - Vector(mix(a, c, .5))
            inset = inward.normalized() * .50
            leg.beam(a, b, .29, material, 4, radius2=.23)
            if low < 103 and i in (1, 2):
                leg.beam(Vector(c) + inset, Vector(d) + inset, .18, material, 4)

    leg.skin(rings_z([(0, 4.5, 4.5, .55), (1.72, 4.5, 4.5, .55),
                      (2.65, 4.15, 4.15, .62)], 35.5, 35.5),
             m['Concrete'], smooth=False)
    leg.skin(rings_z([(2.27, 3.57, 3.57, .44), (3.25, 3.43, 3.43, .44),
                      (4.35, 3.04, 3.04, .52)], 35.17, 35.17),
             m['Vermilion'], smooth=False)

    upper = [(z, r) for z, r in TOWER_PROFILE if z >= 145]
    rings = []
    for z, r in upper:
        half = 1.03 - (z - 145) * .0042
        rings.append(rings_z([(z - .32, half, half, .22 * half)], r, r)[0])
    colored_skin(leg, rings, [tower_color(m, (a[0] + b[0]) / 2)
                              for a, b in zip(upper, upper[1:])])
    for side in range(4):
        body.add(leg, rot=(0, 0, side * math.pi / 2))
    leg.bm.free()


def tower_arch(body, m):
    arch = fp.Builder()
    steel = m['Vermilion']
    # Curved spandrel chords follow the inward rake of the front face.
    def point(u, lift):
        z = 12 + 41 * (1 - u * u) + lift * (1 - .64 * u * u)
        r = tower_radius(z)
        return (u * r, r, z)

    samples = [-1 + i / 6 for i in range(13)]
    for lift, half in ((0, .82), (4.6, .49)):
        rings = [[(x, y + dy, z + dz) for dy, dz in octagon(half, half, .23)]
                 for u in samples for x, y, z in (point(u, lift),)]
        arch.skin(rings, steel, smooth=False)
    for i, u in enumerate(samples[:-1]):
        v = samples[i + 1]
        a, b = (u, v) if i < 6 else (v, u)
        arch.beam(point(a, 0), point(b, 4.6), .27, steel, 5)
        if i % 2 == 0 and i:
            arch.beam(point(u, 0), point(u, 4.6), .19, steel, 4)
    # Web above the arch. Each little fan meets the z=64 transverse chord.
    for i in range(-4, 5):
        u = i / 6
        start = point(u, 4.6)
        end = (u * tower_radius(64), tower_radius(64), 64)
        arch.beam(start, end, .31, steel, 6)
        v = (i + (1 if i < 0 else -1)) / 6 if i else 1 / 6
        arch.beam(start, (v * tower_radius(64), tower_radius(64), 64), .22, steel, 5)
    for side in range(4):
        body.add(arch, rot=(0, 0, side * math.pi / 2))
    arch.bm.free()


def tower_face(z, u, inset=0):
    r = tower_radius(z)
    return (r * u, r - inset, z)


def tower_trunk(body, m):
    front = fp.Builder()
    levels = [z for z, _ in TOWER_PROFILE if z >= 64]
    for z in levels:
        r = tower_radius(z)
        material = tower_color(m, z - .5)
        strut(front, (-r, r, z), (r, r, z), .85 if z < 145 else .54,
              1.22 if z < 145 else .96, material)
    for bay, (low, high) in enumerate(zip(levels, levels[1:])):
        if (low, high) in ((145, 156), (246, 255)):
            continue
        material = tower_color(m, (low + high) / 2)
        scale = .96 if low < 145 else .66 if low < 223 else .48
        a, b = tower_face(low, -1), tower_face(low, 1)
        c, d = tower_face(high, -1), tower_face(high, 1)
        front.beam(a, d, .81 * scale, material, 6, radius2=.62 * scale)
        inset = .58 if low < 145 else .42
        front.beam(tower_face(low, 1, inset), tower_face(high, -1, inset),
                   .49 * scale, material, 5)
        mid = (low + high) / 2
        if low < 246:
            # Secondary web resolves the large triangular fields around the X.
            for u in (-.5, .5):
                front.beam(tower_face(low, u), tower_face(mid, 0),
                           .25 * scale, material, 4)
                front.beam(tower_face(mid, 0), tower_face(high, u),
                           .25 * scale, material, 4)
                if bay % 2 == 0:
                    front.beam(tower_face(low, u), tower_face(high, u),
                               .19 * scale, material, 4)
    for side in range(4):
        body.add(front, rot=(0, 0, side * math.pi / 2))
    front.bm.free()

    # Enclosed lift core and the transverse framing that carries its base.
    body.skin(rings_z([(63.7, 2.45, 2.45, .43), (146, 2.45, 2.45, .43),
                       (246, 1.59, 1.59, .32), (275.2, 1.14, 1.14, .24)]),
              m['Core'], smooth=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            strut(body, (sx * 22.05, sy * 22.05, 64), (sx * 1.8, sy * 1.8, 64),
                  .75, 1.18, m['Vermilion'])
    for z in (77, 103, 131, 171, 197, 223, 265):
        radius = tower_radius(z)
        for side in (-1, 1):
            strut(body, (side * 1.4, 0, z), (side * radius, 0, z),
                  .43, .65, tower_color(m, z - .5))
            strut(body, (0, side * 1.8, z), (0, side * radius, z),
                  .43, .65, tower_color(m, z - .5))


def observatory(body, m, top, detailed=True):
    if top:
        profile = [(243.4, 5.2), (245.5, 8.2), (246.4, 8.35), (247.0, 8.25),
                   (250.5, 9.1), (251.15, 9.34), (252.25, 9.34), (254.1, 6.60)]
        colors = ('Vermilion', 'Ivory', 'Frame', 'Glass', 'Frame', 'Ivory', 'Ivory')
        bands = [(3, 4, 6, 2)]
        trim, beacon = 5, 6
        cut = .22
    else:
        profile = [(141.0, 12.2), (143.4, 15.18), (144.6, 16.12), (145.85, 16.12),
                   (146.55, 15.68), (149.55, 15.84), (150.36, 16.02), (151.1, 15.90),
                   (154.35, 16.1), (155.15, 16.40), (156.2, 16.40), (157.35, 14.88)]
        colors = ('Vermilion', 'Vermilion', 'Ivory', 'Frame', 'Glass', 'Frame',
                  'Ivory', 'Glass', 'Frame', 'Ivory', 'Ivory')
        bands = [(4, 5, 10, 2), (7, 8, 10, 2)]
        trim, beacon = 9, 10
        cut = .13
    rings = rings_z([(z, r, r, cut * r) for z, r in profile])
    colored_skin(body, rings, [m[color] for color in colors])
    if not detailed:
        return
    for low, high, long_count, corner_count in bands:
        for i in range(8):
            j = (i + 1) % 8
            count = long_count if i % 2 == 0 else corner_count
            for k in range(count):
                t = k / count
                a = mix(rings[low][i], rings[low][j], t)
                b = mix(rings[high][i], rings[high][j], t)
                body.beam(a, b, .114 if k else .176, m['Frame'], 5)
    z, r = profile[trim]
    outline = octagon(r + .12, r + .12, cut * r)
    for i, (x, y) in enumerate(outline):
        u, v = outline[(i + 1) % 8]
        strut(body, (x, y, z + .24), (u, v, z + .24), .28, .31, m['Frame'])
    z, r = profile[beacon]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (r - 1.50), sy * (r - 1.50)
            body.cylinder(.23, .70, (x, y, z + .29), m['Frame'], segments=8)
            body.cylinder(.24, .24, (x, y, z + .72), m['GlowBeacon'], segments=8)


def broadcast_mast(body, m, detailed=True):
    sections = [(273.1, 3.9), (277.15, 3.62), (277.65, 4.25), (279.07, 4.25),
                (279.45, 2.70), (287.8, 2.38), (288.2, 2.68), (295.65, 2.16),
                (296.12, 1.76), (304.72, 1.49), (305.16, 1.80), (313.9, 1.43),
                (315.05, 1.10), (322.2, .88), (322.9, .69), (329.5, .56),
                (331.82, .29), (333, .12)]
    colors = ('Vermilion', 'Vermilion', 'Ivory', 'Vermilion', 'Vermilion',
              'Frame', 'Ivory', 'Ivory', 'Vermilion', 'Vermilion', 'Ivory',
              'Ivory', 'Vermilion', 'Vermilion', 'Ivory', 'Vermilion', 'Vermilion')
    n = 12 if detailed else 8
    rings = [[(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z)
              for i in range(n)] for z, r in sections]
    colored_skin(body, rings, [m[c] for c in colors], smooth=True)
    if not detailed:
        return
    for z, r, width, height, material in [
            (282.5, 2.97, .94, 5.05, 'Vermilion'), (292, 2.68, .79, 5.6, 'Ivory'),
            (300.3, 1.88, .64, 5.35, 'Vermilion'), (309.65, 1.90, .57, 6.0, 'Ivory')]:
        for i in range(8):
            a = math.tau * i / 8
            x, y = math.cos(a), math.sin(a)
            outline = octagon(.18, width / 2, .065)
            rings = [[((r + u) * x - v * y, (r + u) * y + v * x, z + dz)
                      for u, v in outline] for dz in (-height / 2, height / 2)]
            body.skin(rings, m[material], smooth=False)
            body.beam(((r - .86) * x, (r - .86) * y, z),
                      (r * x, r * y, z), .14, m['Frame'], 5)
    for side in range(4):
        angle = side * math.pi / 2
        x, y = 3.72 * math.cos(angle), 3.72 * math.sin(angle)
        body.cylinder(.17, .60, (x, y, 279.28), m['Frame'], segments=8)
        body.cylinder(.19, .21, (x, y, 279.63), m['GlowBeacon'], segments=8)


def tower_lod(m):
    lod = fp.Builder()
    levels = [2, 24, 52, 103, 145, 156, 171, 197, 223, 246, 255, 265, 275]
    leg = fp.Builder()
    rings = []
    for z in levels:
        r = tower_radius(z)
        h = 2.8 - z * .0089
        rings.append(rings_z([(z, h, h, .24 * h)], r, r)[0])
    colored_skin(leg, rings, [tower_color(m, (a + b) / 2)
                             for a, b in zip(levels, levels[1:])])
    leg.skin(rings_z([(0, 4.5, 4.5, .55), (2.4, 4.25, 4.25, .55)], 35.5, 35.5),
             m['Concrete'], smooth=False)
    for low, high in zip(levels[2:], levels[3:]):
        if (low, high) in ((145, 156), (246, 255)):
            continue
        material = tower_color(m, (low + high) / 2)
        strut(leg, tower_face(low, -1), tower_face(low, 1), .74, .9, material)
        strut(leg, tower_face(low, -1), tower_face(high, 1), .72, .8, material)
        if low >= 103:
            strut(leg, tower_face(low, 1, .62), tower_face(high, -1, .62), .59, .58, material)
    arch_points = []
    for i in range(9):
        u = -1 + i / 4
        z = 12 + 41 * (1 - u * u)
        arch_points.append(tower_face(z, u))
    leg.skin([[(x, y - .8, z - .8), (x, y + .8, z - .8),
               (x, y + .8, z + .8), (x, y - .8, z + .8)]
              for x, y, z in arch_points], m['Vermilion'], smooth=False)
    for side in range(4):
        lod.add(leg, rot=(0, 0, side * math.pi / 2))
    leg.bm.free()
    observatory(lod, m, False, False)
    observatory(lod, m, True, False)
    broadcast_mast(lod, m, False)
    return lod


def tokyo_tower():
    fp.reset()
    m = palette([
        ('Vermilion', '#d64a26', .55, .15, 0),
        ('Ivory', '#eee7db', .49, .13, 0),
        ('Concrete', '#98938b', .88, 0, 0),
        ('Core', '#80564c', .68, .21, 0),
        ('Frame', '#665c54', .48, .38, 0),
        ('Glass', '#39525c', .23, .35, 0),
        ('GlowBeacon', '#ff462c', .28, .05, 2.1),
    ])
    body = fp.Builder()
    leg_chords(body, m)
    tower_arch(body, m)
    tower_trunk(body, m)
    observatory(body, m, False)
    observatory(body, m, True)
    broadcast_mast(body, m)
    root = fp.node('Body', body)
    fp.node('LOD1', tower_lod(m), parent=root)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)), 1):
        a = Vector((sx * 35.45, sy * 35.45, 1.42))
        b = Vector((sx * 21.9, sy * 21.9, 64))
        box = fp.collision_box(i, (6.5, 6.5, (b - a).length), (a + b) / 2, parent=root)
        box.rotation_mode = 'QUATERNION'
        box.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((b - a).normalized())
    fp.collision_box(5, (9, 9, 269), (0, 0, 198.5), parent=root)
    fp.finish('tokyo_tower')


BRIDGE_TOWER = 264
BRIDGE_END = 400
UPPER_ROAD = 54.55
LOWER_ROAD = 46.35
CABLE_Y = 13.18


def span_skin(body, x0, x1, y, z, half_y, half_z, cut, material):
    """Extrude an eight-sided section along the bridge's X axis."""
    body.skin([[(x, y + u, z + v) for u, v in octagon(half_y, half_z, cut)]
               for x in (x0, x1)], material, smooth=False)


def deck_slabs(body, m, detailed):
    end = BRIDGE_END
    slab = [(UPPER_ROAD - .7, 14.83, .42), (LOWER_ROAD - .48, 14.43, .29)]
    for z, half_width, cut in slab:
        depth = UPPER_ROAD - z if z > 50 else LOWER_ROAD - z
        span_skin(body, -end, end, 0, z, half_width, depth, cut, m['Steel'])
    # The dark wearing surfaces sit just proud of their steel decks.
    body.box((799.8, 24.1, .085), (0, 0, UPPER_ROAD + .015), m['Asphalt'])
    if not detailed:
        return
    for y in (-9.22, 9.22):
        body.box((799.8, 7.45, .075), (0, y, LOWER_ROAD + .012), m['Asphalt'])
    span_skin(body, -end, end, 0, UPPER_ROAD + .40, .47, .41, .15, m['Concrete'])
    for y in (-1.55, 1.55):
        for gauge in (-.56, .56):
            span_skin(body, -399.8, 399.8, y + gauge, LOWER_ROAD + .22,
                      .067, .108, .028, m['Iron'])
    for side in (-1, 1):
        y = side * 14.22
        span_skin(body, -end, end, y, 44.08, .46, .41, .10, m['Steel'])
        span_skin(body, -end, end, y, 53.12, .48, .43, .10, m['Steel'])
        for low, high in ((-end, -268.1), (-260.1, 260.1), (268.1, end)):
            for z in (47.12, 47.87, 55.28, 55.91):
                span_skin(body, low, high, side * 14.01, z, .094, .095, .035, m['Rail'])
        for y_mark in (1.08, 11.74):
            road_mark(body, -399.7, 399.7, side * y_mark, .12, m['Stripe'])
        for y_mark in (4.62, 8.04):
            for i in range(-28, 29):
                x = 14 * i
                road_mark(body, x - 2.45, x + 2.45, side * y_mark, .13, m['Stripe'])


def road_mark(body, a, b, y, width, material):
    z = UPPER_ROAD + .077
    face = body.bm.faces.new([body.bm.verts.new(p) for p in
                              ((a, y - width / 2, z), (b, y - width / 2, z),
                               (b, y + width / 2, z), (a, y + width / 2, z))])
    face.material_index = body._mi(material)


def make_deck_bay(m, reverse):
    bay = fp.Builder()
    steel = m['Steel']
    # The prototype is twelve metres long and faces out along +Y.
    a, b = (0, 12) if not reverse else (12, 0)
    strut(bay, (a, 14.22, 44.08), (b, 14.22, 53.12), .47, .53, steel)
    strut(bay, (0, 14.22, 44.08), (0, 14.22, 53.12), .43, .57, steel)
    bay.box((.96, .68, .88), (0, 14.22, 52.93), steel)
    for z, height in ((47.09, 1.58), (55.22, 1.44)):
        bay.box((.105, .146, height), (6, 14.01, z), m['Rail'])
    return bay


def deck_truss(body, m):
    bays = [make_deck_bay(m, False), make_deck_bay(m, True)]
    for left, right, count in ((-400, -264, 12), (-264, 264, 44), (264, 400, 12)):
        stride = (right - left) / count
        for i in range(count):
            x = left + i * stride
            for side in (-1, 1):
                prototype = bays[i % 2]
                body.add(prototype, offset=(x, 0, 0), scale=(stride / 12, side, 1))
            body.box((.51, 28.6, .55), (x, 0, 44.16), m['Iron'])
            if i % 4 == 0:
                strut(body, (x, -14.18, 44.29), (x + stride, 14.18, 44.29),
                      .42, .19, m['Iron'])
                strut(body, (x, 14.18, 44.05), (x + stride, -14.18, 44.05),
                      .42, .19, m['Iron'])
    for bay in bays:
        bay.bm.free()
    for x in (-399.7, 399.7):
        body.box((.56, 29.02, 9.53), (x, 0, 48.58), m['Steel'], bevel=.13)
    for x in (-386, -264, 264, 386):
        body.box((.27, 23.91, .13), (x, 0, UPPER_ROAD + .019), m['Iron'])
    for x in (-192, 0, 192):
        for side in (-1, 1):
            y = side * 14.04
            body.beam((x, y, 54.45), (x, y, 59.12), .105, m['Rail'], 6)
            body.beam((x, y, 59.12), (x, y - side * 1.36, 59.55), .093, m['Rail'], 6)
            body.box((.51, .72, .23), (x, y - side * 1.26, 59.43), m['Rail'], bevel=.052)
            body.box((.37, .49, .093), (x, y - side * 1.33, 59.30), m['GlowLamp'], bevel=.024)


def bridge_portal(body, m, detailed):
    pier = [(0, 10.55, 16, 1.65), (3.6, 10.55, 16, 1.65),
            (5.8, 9.0, 15.75, 1.46), (8.1, 8.25, 15.5, 1.38),
            (9.03, 7.17, 14.65, 1.32), (30.2, 6.48, 13.92, 1.15),
            (32.1, 7.32, 14.65, 1.15), (34, 7.32, 14.65, 1.15)]
    if detailed:
        colored_skin(body, rings_z(pier), [m['Concrete'], m['Concrete'], m['Pier'],
                                          m['Concrete'], m['Concrete'], m['Pier'], m['Concrete']])
    else:
        body.skin(rings_z([pier[i] for i in (0, 1, 4, 5, 7)]), m['Concrete'], smooth=False)
    column = [(33.38, 3.65, 2.76, .42), (40.75, 3.66, 2.72, .37),
              (54.75, 3.61, 2.57, .35), (61.2, 3.51, 2.39, .33),
              (92, 3.22, 2.14, .30), (115, 3.02, 2.04, .28),
              (120.35, 2.95, 1.97, .28), (121.0, 2.84, 1.88, .26)]
    for side in (-1, 1):
        y = side * CABLE_Y
        shafts = column if detailed else [column[i] for i in (0, 2, 3, 5, 7)]
        body.skin(rings_z(shafts, y=y), m['Steel'], smooth=False)
        body.skin(rings_z([(120.86, 3.04, 2.08, .47), (122.73, 3.04, 1.94, .44),
                           (124.58, 1.7, 1.40, .30)], y=y), m['Steel'], smooth=False)
        if detailed:
            for z in (40.4, 105.3):
                body.skin(rings_z([(z, 3.36, 1.27, .25), (z + 5.8, 3.31, 1.37, .28),
                                   (z + 7.4, 2.95, 1.62, .26)], y=side * 10.76),
                          m['Steel'], smooth=False)
            for direction in (-1, 1):
                # Recess subdivisions and a raised vertical splice on the tower web.
                for z0, z1, half_x0, half_x1 in ((60, 91.6, 3.52, 3.23), (92.5, 119.6, 3.22, 2.96)):
                    x0, x1 = direction * half_x0, direction * half_x1
                    strut(body, (x0, y, z0), (x1, y, z1), .14, .23, m['Rail'])
                for z, face_x in ((65.5, 3.47), (80.0, 3.33), (94.6, 3.20), (119.2, 2.97)):
                    body.box((.098, 2.82, .075), (direction * face_x, y, z), m['Rail'])
            body.box((2.51, 2.13, .86), (0, y, 34.02), m['Pier'], bevel=.14)
            body.cylinder(.185, 1.30, (0, y, 125.04), m['Rail'], segments=8)
            body.cylinder(.22, .32, (0, y, 125.84), m['GlowRed'], segments=8)
    body.skin(rings_z([(43.9, 3.82, 12.21, .54), (47.3, 3.96, 12.34, .54),
                       (48.12, 3.74, 12.18, .56)]), m['Steel'], smooth=False)
    body.skin(rings_z([(108.2, 2.56, 11.8, .38), (109.2, 2.97, 11.98, .38),
                       (114.5, 2.97, 11.98, .38), (115.26, 2.65, 11.83, .38)]),
              m['Steel'], smooth=False)


def cable_height(x):
    distance = abs(x)
    # The main cable sags centrally and rounds over each tower saddle.
    if distance < 262:
        return 61.1 + 61.2 * (distance / 264) ** 2
    if distance <= 266:
        low = 61.1 + 61.2 * (262 / 264) ** 2
        high = 122.3 - (122.3 - 55.2) * (2 / 132)
        t = (distance - 262) / 4
        return (1 - t) * low + t * high + .70 * 4 * t * (1 - t)
    return 122.3 - (122.3 - 55.2) * ((distance - 264) / 132)


def bridge_cables(body, m, detailed):
    step = 12 if detailed else 66
    centre = list(range(-264 + step, 264, step))
    steps = 12 if detailed else 4
    outer = [266 + (396 - 266) * i / steps for i in range(1, steps + 1)]
    saddle = [262, 263, 264, 265, 266] if detailed else [262, 264, 266]
    points = sorted(centre + [s * x for s in (-1, 1) for x in saddle + outer])
    segments = 8 if detailed else 6
    for side in (-1, 1):
        y = side * CABLE_Y
        rings = []
        for i, x in enumerate(points):
            a, b = points[max(0, i - 1)], points[min(i + 1, len(points) - 1)]
            pitch = math.atan2(cable_height(b) - cable_height(a), b - a)
            z = cable_height(x)
            ring = []
            for k in range(segments):
                angle = math.tau * k / segments
                offset = .54 * math.sin(angle)
                ring.append((x - math.sin(pitch) * offset, y + .54 * math.cos(angle),
                             z + math.cos(pitch) * offset))
            rings.append(ring)
        body.skin(rings, m['Rail'], smooth=True)
        if detailed:
            hangers = ([-252 + 12 * i for i in range(43)]
                       + [s * (264 + (i + 1) * 136 / 12)
                          for s in (-1, 1) for i in range(10)])
        else:
            hangers = centre + [-365, -331, -297, 297, 331, 365]
        for i, x in enumerate(hangers):
            z = cable_height(x)
            body.beam((x, y, 54.38), (x, y, z), .118 if detailed else .19,
                      m['Rail'], 5 if detailed else 4)
            if detailed and i % 2 == 0:
                a, b = x - .31, x + .31
                body.beam((a, y, cable_height(a)), (b, y, cable_height(b)),
                          .63, m['Steel'], 5)
                body.box((.55, .49, .55), (x, y, 54.77), m['Steel'])
        for end in (-1, 1):
            x = end * 395.85
            body.box((7.21, 2.75, 2.34), (x, y, 54.65), m['Concrete'], bevel=.27)
            if detailed:
                body.box((3.25, 1.70, .72), (x - end * 1.42, y, 55.81), m['Steel'], bevel=.16)


def bridge_lod(m, portal):
    lod = fp.Builder()
    deck_slabs(lod, m, False)
    for side in (-1, 1):
        span_skin(lod, -400, 400, side * 14.22, 44.08, .46, .41, .10, m['Steel'])
        span_skin(lod, -400, 400, side * 14.22, 53.12, .48, .43, .10, m['Steel'])
        for i in range(12):
            a = -400 + i * 800 / 12
            b = -400 + (i + 1) * 800 / 12
            if i % 2:
                a, b = b, a
            strut(lod, (a, side * 14.22, 44.08), (b, side * 14.22, 53.12),
                  .51, .52, m['Steel'])
        lod.add(portal, offset=(side * BRIDGE_TOWER, 0, 0))
    bridge_cables(lod, m, False)
    return lod


def rainbow_bridge():
    fp.reset()
    m = palette([
        ('Steel', '#ebe8de', .48, .21, 0),
        ('Rail', '#b9c1be', .44, .30, 0),
        ('Iron', '#81888a', .62, .29, 0),
        ('Concrete', '#b4aba0', .85, 0, 0),
        ('Pier', '#98958e', .84, 0, 0),
        ('Asphalt', '#55575a', .88, 0, 0),
        ('Stripe', '#f0eadd', .71, 0, 0),
        ('GlowLamp', '#fff3da', .29, 0, 1.4),
        ('GlowRed', '#fc4b33', .29, 0, 2.0),
    ])
    body = fp.Builder()
    deck_slabs(body, m, True)
    deck_truss(body, m)
    bridge_cables(body, m, True)
    portal = fp.Builder()
    bridge_portal(portal, m, True)
    for x in (-BRIDGE_TOWER, BRIDGE_TOWER):
        body.add(portal, offset=(x, 0, 0))
    portal.bm.free()
    simple_portal = fp.Builder()
    bridge_portal(simple_portal, m, False)
    root = fp.node('Body', body)
    fp.node('LOD1', bridge_lod(m, simple_portal), parent=root)
    simple_portal.bm.free()
    # Keep both the navigation span and the elevated tower portals clear.
    fp.collision_box(1, (800, 29.0, 10.91), (0, 0, 49.12), parent=root)
    fp.collision_box(2, (12.5, 26.6, 33.75), (-BRIDGE_TOWER, 0, 16.875), parent=root)
    fp.collision_box(3, (12.5, 26.6, 33.75), (BRIDGE_TOWER, 0, 16.875), parent=root)
    fp.finish('rainbow_bridge')


if __name__ == '__main__':
    tokyo_tower()
    rainbow_bridge()
