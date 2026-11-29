"""Azrieli Center and container terminal scenery for Packet Squadron."""
import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def panel(builder, points, material):
    face = builder.bm.faces.new([builder.bm.verts.new(p) for p in points])
    face.material_index = builder._mi(material)


def circle(radius, count):
    return [(radius * math.cos(math.tau * i / count),
             radius * math.sin(math.tau * i / count)) for i in range(count)]


def subdivide(outline, counts):
    result = []
    for (x, y), (u, v), count in zip(outline, outline[1:] + outline[:1], counts):
        for i in range(count):
            t = i / count
            result.append((x + (u - x) * t, y + (v - y) * t))
    return result


def ring(builder, outline, centre, z, scale):
    x, y = centre
    return [builder.bm.verts.new((x + u * scale, y + v * scale, z)) for u, v in outline]


def walls(builder, lower, upper, materials):
    for i, material in enumerate(materials):
        j = (i + 1) % len(lower)
        face = builder.bm.faces.new((lower[i], lower[j], upper[j], upper[i]))
        face.material_index = builder._mi(material)


def shell(builder, outline, centre, profile, caps=True):
    """CCW plan with bottom-to-top (height, plan scale, material) courses."""
    lower = ring(builder, outline, centre, *profile[0][:2])
    if caps:
        cap = builder.bm.faces.new(lower[::-1])
        cap.material_index = builder._mi(profile[0][2])
    for z, scale, material in profile[1:]:
        upper = ring(builder, outline, centre, z, scale)
        walls(builder, lower, upper, [material] * len(outline))
        lower = upper
    if caps:
        cap = builder.bm.faces.new(lower)
        cap.material_index = builder._mi(profile[-1][2])


PODIUM = [(-76, -70), (72, -70), (85, -57), (85, 58),
          (73, 70), (-75, 70), (-85, 60), (-85, -61)]
PODIUM_TOP = 13.0


def podium(builder, m, detail):
    shell(builder, PODIUM, (0, 0), [
        (0, .990, m['Limestone']), (.7, 1.0, m['Limestone']),
        (1.2, 1.0, m['Limestone']), (1.2, .976, m['Limestone']),
        (8.6, .976, m['Limestone']), (8.6, .994, m['Aluminium']),
        (9.25, .994, m['Aluminium']), (9.25, .956, m['Limestone']),
        (12.25, .956, m['Limestone']), (12.25, .975, m['Limestone']),
        (12.8, .975, m['Aluminium']), (PODIUM_TOP, .970, m['Roof']),
    ] if detail else [
        (0, .990, m['Limestone']), (1.2, 1.0, m['Limestone']),
        (9.25, .994, m['Limestone']), (PODIUM_TOP, .970, m['Roof']),
    ])
    if not detail:
        return

    # Recessed retail frontage under the limestone overhang.
    for (x, y), (u, v), count in zip(PODIUM, PODIUM[1:] + PODIUM[:1], (23, 3, 17, 3, 23, 3, 17, 3)):
        run = math.hypot(u - x, v - y)
        ox, oy = (v - y) / run, (x - u) / run
        for i in range(count):
            a = (i + .055) / count
            b = (i + .945) / count
            p = ((x + (u - x) * a) * .976 + ox * .024,
                 (y + (v - y) * a) * .976 + oy * .024)
            q = ((x + (u - x) * b) * .976 + ox * .024,
                 (y + (v - y) * b) * .976 + oy * .024)
            panel(builder, [(*p, 2.25), (*q, 2.25), (*q, 7.85), (*p, 7.85)], m['ShopGlass'])
            p = (p[0] + ox * .023, p[1] + oy * .023)
            q = (q[0] + ox * .023, q[1] + oy * .023)
            panel(builder, [(*p, 4.05), (*q, 4.05), (*q, 4.19), (*p, 4.19)], m['Aluminium'])

    # Low barrel-vault skylight over the mall concourse.
    x, y = 48, -39
    builder.box((20.0, 32.0, .92), (x, y, 13.39), m['Limestone'], bevel=.16)
    arch = [(x + 9.4 * math.cos(math.pi * i / 10),
             14.42 + 3.5 * math.sin(math.pi * i / 10)) for i in range(11)]
    builder.skin([[(u, v, z) for u, z in arch] for v in (y - 15.5, y + 15.5)],
                 m['ShopGlass'], smooth=True, caps=False, closed=False)
    for v, reverse in ((y - 15.5, False), (y + 15.5, True)):
        points = [(u, v, z) for u, z in arch]
        points.extend([(x - 9.4, v, 13.80), (x + 9.4, v, 13.80)])
        panel(builder, points[::-1] if reverse else points, m['ShopGlass'])
    for side in (-1, 1):
        builder.box((.48, 31.3, .54), (x + side * 9.35, y, 14.27), m['Aluminium'], bevel=.06)
    for v in (y - 15.35, y - 7.65, y, y + 7.65, y + 15.35):
        builder.skin([[(u, v + dy, z + dz) for u, z in arch]
                      for dy, dz in ((.11, -.03), (.11, .10), (-.11, .10), (-.11, -.03))],
                     m['Aluminium'], smooth=False, caps=False, closed=False)

    for x, y, width, depth in ((-58, -42, 20, 13), (-17, 44, 15, 10), (60, -3, 13, 8)):
        builder.box((width, depth, 1.55), (x, y, 13.69), m['Limestone'], bevel=.15)
        builder.box((width + .48, depth + .46, .44), (x, y, 14.48), m['Aluminium'], bevel=.08)


def tower_shaft(builder, outline, centre, low, high, floors, m):
    extent = high - low
    pitch = extent / floors
    sill = ring(builder, outline, centre, low, 1.0)
    band_materials = [m['Aluminium']] * len(outline)
    for i in range(floors):
        z = low + i * pitch
        head = ring(builder, outline, centre, z + pitch * .83, 1.0)
        sill_above = ring(builder, outline, centre, z + pitch, 1.0)
        glazing = [m['GlassShade'] if (k // 3 + 2 * (i // 8)) % 11 == 5 else m['Glass']
                   for k in range(len(outline))]
        walls(builder, sill, head, glazing)
        walls(builder, head, sill_above, band_materials)
        sill = sill_above

    blade = fp.Builder()
    for a, b in (((-.13, -.105), (.12, -.05)), ((.12, -.05), (-.13, .105))):
        panel(blade, [(*a, 0), (*b, 0), (*b, extent), (*a, extent)], m['Mullion'])
    for i, (x, y) in enumerate(outline):
        u, v = outline[i - 1]
        p, q = outline[(i + 1) % len(outline)]
        first = math.hypot(x - u, y - v)
        second = math.hypot(p - x, q - y)
        nx = (y - v) / first + (q - y) / second
        ny = (u - x) / first + (x - p) / second
        builder.add(blade, offset=(centre[0] + x, centre[1] + y, low),
                    rot=(0, 0, math.atan2(ny, nx)))


def tower(builder, outline, crown_plan, centre, top, floors, crown_height, m, detail):
    low = 15.15
    high = top - crown_height
    if detail:
        shell(builder, crown_plan, centre, [
            (12.90, 1.0, m['Limestone']), (14.58, 1.0, m['ShopGlass']),
            (14.80, 1.015, m['Aluminium']), (15.16, 1.015, m['Aluminium']),
        ])
        tower_shaft(builder, outline, centre, low, high, floors, m)
    else:
        shell(builder, crown_plan, centre, [
            (12.90, 1.0, m['Limestone']), (low, 1.0, m['Aluminium']),
            (high + .05, 1.0, m['Glass']),
        ])

    shell(builder, crown_plan, centre, [
        (high - .01, 1.0, m['Aluminium']), (high + .47, 1.014, m['Aluminium']),
        (high + 1.15, 1.014, m['Aluminium']), (high + 1.15, .980, m['Roof']),
        (top - .86, .980, m['ShopGlass']), (top - .86, 1.008, m['Aluminium']),
        (top - .20, 1.008, m['Aluminium']), (top, .996, m['Roof']),
    ])
    if detail:
        shell(builder, crown_plan, centre, [
            (top - .03, .975, m['Roof']), (top + .16, .975, m['Aluminium']),
            (top + .16, .925, m['Aluminium']), (top - .03, .925, m['Aluminium']),
        ], caps=False)
        if len(crown_plan) == 28:
            builder.lathe([(10.3, top - .04), (10.3, top + .66), (10.65, top + .66),
                           (10.65, top + .96), (10.45, top + 1.05)],
                          m['Roof'], (*centre, 0), segments=20, smooth=False)
        else:
            for dx, dy, width, depth in ((-5, 1, 7, 9), (4, 2, 6, 8), (0, -7, 9, 4)):
                builder.box((width, depth, .88), (centre[0] + dx, centre[1] + dy, top + .38),
                            m['Roof'], bevel=.10)


def tlv_towers():
    fp.reset()
    m = {
        'Glass': fp.mat('Glass', '#77939f', .29, .24),
        'GlassShade': fp.mat('GlassShade', '#6d8693', .34, .21),
        'Aluminium': fp.mat('Aluminium', '#c5c6bc', .43, .39),
        'Mullion': fp.mat('Mullion', '#adb9ba', .51, .27),
        'ShopGlass': fp.mat('ShopGlass', '#475e6b', .33, .20),
        'Limestone': fp.mat('Limestone', '#c8b89f', .81),
        'Roof': fp.mat('Roof', '#a59d8e', .78),
    }
    body, lod = fp.Builder(), fp.Builder()
    podium(body, m, True)
    podium(lod, m, False)

    triangular = circle(32.8, 3)
    triangular = [(-y, x) for x, y in triangular]
    triangle = subdivide(triangular, (40, 40, 40))
    # Trim each of the original vertices by one edge increment.
    triangle = [triangle[i] for i in (1, 39, 41, 79, 81, 119)]
    square = [(-22, -22), (22, -22), (22, 22), (-22, 22)]
    round_plan = circle(26, 28)

    tower(body, round_plan, round_plan, (-44, 16), 185.0, 46, 5.25, m, True)
    tower(body, subdivide(triangle, (6, 1, 6, 1, 6, 1)), triangle, (38, 21),
          168.0, 41, 4.2, m, True)
    tower(body, subdivide(square, (5, 5, 5, 5)), square, (4, -40),
          152.5, 36, 3.65, m, True)
    tower(lod, None, circle(26, 16), (-44, 16), 185.0, 46, 5.25, m, False)
    tower(lod, None, triangle, (38, 21), 168.0, 41, 4.2, m, False)
    tower(lod, None, square, (4, -40), 152.5, 36, 3.65, m, False)

    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (36.4, 36.4, 173.0), (-44, 16, 99.5), parent=root)
    fp.collision_box(2, (30.0, 17.0, 155.0), (38, 14, 90.5), parent=root)
    fp.collision_box(3, (44.0, 44.0, 139.5), (4, -40, 82.75), parent=root)
    fp.collision_box(4, (140, 134, 12.8), (0, 0, 6.4), parent=root)
    fp.collision_box(5, (24, 110, 12.8), (-70, 0, 6.4), parent=root)
    fp.collision_box(6, (24, 110, 12.8), (70, 0, 6.4), parent=root)
    fp.finish('tlv_towers')


def member(builder, start, end, width, depth, material, bevel=0.0):
    start, end = Vector(start), Vector(end)
    direction = end - start
    rotation = direction.to_track_quat('Z', 'Y').to_euler()
    builder.box((width, depth, direction.length), (start + end) / 2,
                material, rot=rotation, bevel=bevel)


def crane_portal(builder, m, detail):
    for x in (-14.2, 14.2):
        for y in (-13.0, 13.0):
            head = (math.copysign(10.3, x), y, 45.0)
            member(builder, (x, y, 2.7), head, 2.90, 3.15, m['Portal'], .15 if detail else 0)
            if detail:
                builder.box((5.3, 7.4, .13), (x, y, .065), m['Truck'], bevel=.035)
                builder.box((4.9, 7.05, .70), (x, y, 1.47), m['Truck'], bevel=.11)
                builder.box((4.05, 4.7, 1.98), (x, y, 1.95), m['Portal'], bevel=.16)
                for dx in (-2.15, 2.15):
                    for dy in (-2.65, 2.65):
                        builder.cylinder(.76, .79, (x + dx, y + dy, .77), m['Truck'],
                                         (0, math.pi / 2, 0), segments=12)
                        builder.cylinder(.37, .12, (x + dx + math.copysign(.43, dx), y + dy, .77),
                                         m['Hardware'], (0, math.pi / 2, 0), segments=8)
            else:
                builder.box((5.3, 7.4, 2.9), (x, y, 1.45), m['Truck'])
        member(builder, (x * .83, -14.25, 25.0), (x * .83, 14.25, 25.0),
               1.55, 2.05, m['Portal'], .09 if detail else 0)
        if detail:
            for sign in (-1, 1):
                member(builder, (x * .925, sign * 13, 13),
                       (x * .83, sign * 6.3, 25), .83, .93, m['Portal'], .055)
    for y in (-13.0, 13.0):
        member(builder, (-11.5, y, 43.8), (11.5, y, 43.8), 2.45, 2.55,
               m['Portal'], .12 if detail else 0)
        for x in (-10.3, 10.3):
            member(builder, (x * 1.23, y, 28.8), (x * .51, y, 43.7), 1.05, 1.15, m['Portal'])


def crane_girder(builder, m, detail):
    for x in (-4.0, 4.0):
        member(builder, (x, -45, 45.3), (x, 45, 45.3), 1.13, 1.35, m['Boom'], .07 if detail else 0)
        member(builder, (x, -40.5, 52.0), (x, 38, 52.0), .81, .90, m['Boom'], .05 if detail else 0)
        stations = ([-40.5 + 78.5 * i / 12 for i in range(13)] if detail else
                    [-40.5, -13, 13, 38])
        for i, (a, b) in enumerate(zip(stations, stations[1:])):
            za, zb = (45.3, 52) if i % 2 == 0 else (52, 45.3)
            builder.beam((x, a, za), (x, b, zb), .39, m['BoomWeb'], segments=4)
        for a, b in ((-45, -40.5), (45, 38)):
            member(builder, (x, a, 45.3), (x, b, 52), .75, .77, m['Boom'])
    if detail:
        bay = fp.Builder()
        for z in (45.3, 52.0):
            member(bay, (-4, 0, z), (4, 0, z), .55, .58, m['Boom'])
        bay.beam((-4, 0, 52), (4, 6.54, 52), .23, m['BoomWeb'], segments=4)
        for i in range(12):
            builder.add(bay, offset=(0, -40.5 + 78.5 * i / 12, 0), scale=((-1)**i, 1, 1))
        for z in (45.3, 52.0):
            member(builder, (-4, 38, z), (4, 38, z), .55, .58, m['Boom'])
        for y in (-44.65, 44.65):
            builder.box((9.4, .7, 1.1), (0, y, 45.25), m['Boom'], bevel=.08)
        for x in (-3.67, 3.67):
            builder.box((.22, 88.5, .22), (x, 0, 44.53), m['Hardware'], bevel=.035)


def crane_headframe(builder, m, detail):
    for x in (-4, 4):
        member(builder, (x, 9.3, 51.7), (x, -7.6, 69.0), 1.38, 1.50,
               m['Boom'], .08 if detail else 0)
        member(builder, (x, -15.2, 51.7), (x, -7.6, 69.0), 1.12, 1.25,
               m['Boom'], .07 if detail else 0)
        for y in (-38.2, 35.4):
            builder.beam((x, -7.6, 68.65), (x, y, 51.98), .24, m['Hardware'], segments=4)
        if detail:
            builder.cylinder(.87, .48, (x * 1.15, -7.6, 68.8), m['Hardware'],
                             (0, math.pi / 2, 0), segments=12)
    builder.box((9.9, 1.95, 1.65), (0, -7.55, 69.05), m['Boom'])
    if detail:
        builder.beam((-4, -10.5, 62.2), (4, -7.6, 68.9), .25, m['BoomWeb'], segments=4)
        builder.beam((4, -2.9, 64.1), (-4, -7.6, 68.9), .25, m['BoomWeb'], segments=4)
        for x in (-4.5, 4.5):
            builder.box((.26, .30, .19), (x, -7.55, 69.93), m['GlowMarker'], bevel=.04)


def crane_machinery(builder, m):
    builder.box((10.6, 13.2, 4.3), (0, -28.5, 54.02), m['Portal'], bevel=.22)
    builder.box((11.05, 13.55, .37), (0, -28.5, 56.29), m['Hardware'], bevel=.10)
    for sign in (-1, 1):
        x = sign * 5.32
        for y in (-32, -28, -24):
            for i in range(5):
                z = 53.36 + i * .26
                points = [(x, y - 1.31, z), (x, y + 1.31, z),
                          (x, y + 1.31, z + .10), (x, y - 1.31, z + .10)]
                panel(builder, points if sign > 0 else points[::-1], m['Truck'])
    y = 23.0
    builder.box((8.5, 4.65, 1.66), (0, y, 44.05), m['Truck'], bevel=.13)
    builder.box((2.1, 2.7, 2.08), (3.05, y + .24, 42.36), m['Portal'], bevel=.11)
    panel(builder, [(3.98, y + 1.612, 41.76), (2.12, y + 1.612, 41.76),
                    (2.12, y + 1.612, 43.12), (3.98, y + 1.612, 43.12)], m['Glass'])
    panel(builder, [(4.122, y - 1.0, 41.76), (4.122, y + 1.41, 41.76),
                    (4.122, y + 1.41, 43.12), (4.122, y - 1.0, 43.12)], m['Glass'])
    for x in (-.85, .85):
        for dy in (-1.1, 1.1):
            builder.beam((x, y + dy, 43.48), (x, y + dy, 33.43), .067, m['Truck'], segments=4)
    builder.box((2.8, 5.4, .72), (0, y, 33.17), m['Safety'], bevel=.08)
    for dy in (-4.7, 4.7):
        builder.box((2.76, 4.2, .40), (0, y + dy, 33.06), m['Safety'], bevel=.06)
        for x in (-1.1, 1.1):
            builder.box((.46, .5, .40), (x, y + dy * 1.39, 32.75), m['Hardware'], bevel=.04)


def crane_access(builder, m):
    builder.box((1.25, 26.86, .26), (5.0, -26.7, 46.18), m['Hardware'])
    for z in (46.83, 47.29):
        builder.box((.10, 26.86, .10), (5.56, -26.7, z), m['Hardware'])
    for i in range(9):
        y = -40 + 3.32 * i
        builder.box((.11, .11, 1.0), (5.59, y, 46.80), m['Hardware'])
        builder.box((1.55, .16, .37), (4.78, y, 45.91), m['Hardware'])

    for x in (-14.2, 14.2):
        side = math.copysign(1, x)
        ladder_x = x + side * 1.91
        ladder_top = side * 14.01
        for dy in (-.40, .40):
            builder.beam((ladder_x, -13 + dy, 2.60), (ladder_top, -13 + dy, 24.67),
                         .082, m['Hardware'], segments=4)
        for i in range(23):
            z = 3.0 + .94 * i
            u = ladder_x + (ladder_top - ladder_x) * (z - 2.6) / 22.07
            builder.beam((u, -13.4, z), (u, -12.6, z), .067, m['Hardware'], segments=4)
        for t in (.12, .46, .79):
            u = ladder_x + (ladder_top - ladder_x) * t
            for y in (-13.4, -12.6):
                builder.beam((u - side * .86, y, 2.6 + t * 22.07),
                             (u, y, 2.6 + t * 22.07), .07, m['Hardware'], segments=4)
        builder.box((3.4, 3.4, .38), (side * 12.9, -13, 24.85), m['Hardware'], bevel=.06)


def port_crane():
    fp.reset()
    m = {
        'Portal': fp.mat('Portal', '#9faeb2', .55, .27),
        'Boom': fp.mat('Boom', '#ab594b', .61, .24),
        'BoomWeb': fp.mat('BoomWeb', '#8e5146', .65, .26),
        'Truck': fp.mat('Truck', '#353b3e', .76, .32),
        'Hardware': fp.mat('Hardware', '#616c6e', .63, .43),
        'Glass': fp.mat('Glass', '#426070', .32, .23),
        'Safety': fp.mat('Safety', '#cd9a49', .58, .21),
        'GlowMarker': fp.mat('GlowMarker', '#ff6546', .38, 0, 1.15),
    }
    body, lod = fp.Builder(), fp.Builder()
    crane_portal(body, m, True)
    crane_girder(body, m, True)
    crane_headframe(body, m, True)
    crane_machinery(body, m)
    crane_access(body, m)
    crane_portal(lod, m, False)
    crane_girder(lod, m, False)
    crane_headframe(lod, m, False)
    lod.box((10.6, 13.2, 4.3), (0, -28.5, 54.02), m['Portal'])
    lod.box((8.5, 4.65, 1.66), (0, 23.0, 44.05), m['Truck'])

    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    for i, (x, y) in enumerate(((-12.4, -13), (12.4, -13), (-12.4, 13), (12.4, 13)), 1):
        fp.collision_box(i, (6.7, 3.5, 45.5), (x, y, 22.75), parent=root)
    fp.collision_box(5, (9.0, 90, 6.8), (0, 0, 48.6), parent=root)
    for i, y in enumerate((-13, 13), 6):
        fp.collision_box(i, (23, 2.6, 2.6), (0, y, 43.8), parent=root)
    for i, x in enumerate((-11.79, 11.79), 8):
        fp.collision_box(i, (1.6, 28.5, 2.0), (x, 0, 25), parent=root)
    fp.finish('port_crane')


def box_skin(builder, x, y, z, material, frame, door, rear, exposed_sides, roof):
    """ISO container aligned lengthwise along X."""
    length, width, height = 12.06, 2.42, 2.59
    x0, x1 = x - length / 2, x + length / 2
    y0, y1 = y - width / 2, y + width / 2
    footprint = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    low = ring(builder, footprint, (0, 0), z, 1)
    high = ring(builder, footprint, (0, 0), z + height, 1)
    walls(builder, low, high, [material] * 4)
    # Omit buried top and bottom faces where the stack touches at a tier seam.
    if z == 0:
        cap = builder.bm.faces.new(low[::-1])
        cap.material_index = builder._mi(material)
    if roof:
        cap = builder.bm.faces.new(high)
        cap.material_index = builder._mi(material)
    for sign in exposed_sides:
        v = y + sign * (width / 2 + .021)

        def flank(points, m):
            quad = [(u, v + sign * relief, h) for u, h, relief in points]
            panel(builder, quad if sign < 0 else quad[::-1], m)

        for i in range(13):
            u = x0 + .48 + i * .845
            flank([(u, z + .23, 0), (u + .20, z + .23, .036),
                   (u + .20, z + 2.34, .036), (u, z + 2.34, 0)], frame)
        for low, high in ((z + .075, z + .18), (z + 2.39, z + 2.50)):
            flank([(x0 + .07, low, .018), (x1 - .07, low, .018),
                   (x1 - .07, high, .018), (x0 + .07, high, .018)], frame)

    if door:
        # Twin doors with a dark meeting stile, frame header and lock rods.
        u = x1 + .021
        for a, b, low, high in (
                (y0 + .07, y0 + .19, z + .12, z + 2.48),
                (y1 - .19, y1 - .07, z + .12, z + 2.48),
                (y - .027, y + .027, z + .18, z + 2.375),
                (y0 + .19, y1 - .19, z + 2.38, z + 2.50)):
            panel(builder, [(u, a, low), (u, b, low), (u, b, high), (u, a, high)], frame)
        for dy in (-.77, -.31, .31, .77):
            a = y + dy
            panel(builder, [(u + .027, a - .024, z + .24), (u + .027, a + .024, z + .24),
                            (u + .027, a + .024, z + 2.34), (u + .027, a - .024, z + 2.34)], frame)
    if rear:
        for dy in (-.71, 0, .71):
            u, v = x0 - .022, y + dy
            panel(builder, [(u, v + .09, z + .18), (u, v - .09, z + .18),
                            (u, v - .09, z + 2.41), (u, v + .09, z + 2.41)], frame)
    if roof:
        for i in range(4):
            u = x0 + 1.5 + i * 3.0
            panel(builder, [(u, y0 + .15, z + height + .021), (u + .12, y0 + .15, z + height + .031),
                            (u + .12, y1 - .15, z + height + .031), (u, y1 - .15, z + height + .021)],
                  frame)


def container_stack():
    fp.reset()
    colors = [
        fp.mat('OxideRed', '#9b5144', .76, .18),
        fp.mat('FadedTeal', '#487d7d', .75, .18),
        fp.mat('MarineBlue', '#46647c', .68, .23),
        fp.mat('Ocher', '#be9254', .77, .16),
        fp.mat('Putty', '#b3aea1', .78, .17),
    ]
    frames = [
        fp.mat('RedRails', '#7e4239', .77, .16),
        fp.mat('TealRails', '#3d6667', .77, .16),
        fp.mat('BlueRails', '#3d5467', .72, .18),
        fp.mat('OcherRails', '#a07843', .79, .16),
        fp.mat('PuttyRails', '#8f897c', .80, .16),
    ]
    rows = [
        ((0, 3), (2, 0, 4), (0, 1, 2, 0, 4), (3, 2, 1, 3), (1, 4)),
        ((2,), (3, 1), (1, 0, 2, 3), (0, 4, 2), (3, 0)),
    ]
    body = fp.Builder()
    for bank, lanes in enumerate(rows):
        x = (-6.06, 6.06)[bank]
        for lane, stack in enumerate(lanes):
            y = (lane - 2) * 2.46
            for level, color in enumerate(stack):
                sides = [sign for sign in (-1, 1)
                         if not 0 <= lane + sign < len(lanes) or level >= len(lanes[lane + sign])]
                door = bank == 1 or level >= len(rows[1][lane])
                box_skin(body, x, y, level * 2.59, colors[color], frames[color],
                         door, bank == 0, sides, level == len(stack) - 1)

    fp.node('Body', body)
    fp.finish('container_stack')


if __name__ == '__main__':
    tlv_towers()
    port_crane()
    container_stack()
