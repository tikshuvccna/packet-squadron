"""Control tower and arched aircraft hangar for Packet Squadron, Blender 5.2."""
import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def palette(rows):
    return {name: fp.mat(name, color, rough, metal, emit, alpha)
            for name, color, rough, metal, emit, alpha in rows}


def face(builder, verts, material, smooth=False):
    polygon = builder.bm.faces.new(verts)
    polygon.material_index = builder._mi(material)
    polygon.smooth = smooth


def panel(builder, points, material):
    face(builder, [builder.bm.verts.new(p) for p in points], material)


def box_between(builder, a, b, width, depth, material, bevel=0):
    """Rectangular brace in an XZ plane, with its depth along Y."""
    x, y, z = a
    tx, _, tz = b
    angle = math.atan2(tx - x, tz - z)
    builder.box((width, depth, math.hypot(tx - x, tz - z)),
                ((x + tx) / 2, y, (z + tz) / 2), material,
                rot=(0, angle, 0), bevel=bevel)


def outline(half, corner, z):
    c = half - corner
    return [(c, half, z), (-c, half, z), (-half, c, z), (-half, -c, z),
            (-c, -half, z), (c, -half, z), (half, -c, z), (half, c, z)]


def octagon(builder, profiles, material):
    builder.skin([outline(h, c, z) for z, h, c in profiles], material, smooth=False)


def mean_point(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def tower_rail(body, half, cut, z, mat):
    base = outline(half, cut, z)
    for index, a in enumerate(base):
        b = base[(index + 1) % len(base)]
        for t in ((0, 1 / 3, 2 / 3) if index % 2 == 0 else (0, .5)):
            x, y, _ = mean_point(a, b, t)
            body.box((.082, .082, .945), (x, y, z + .4375), mat)
        for lift, radius in ((.48, .033), (.89, .054)):
            p = (a[0], a[1], z + lift)
            q = (b[0], b[1], z + lift)
            # Posts bridge the mitred rail runs.
            u = (Vector(q) - Vector(p)).normalized() * .022
            body.beam(Vector(p) + u, Vector(q) - u, radius, mat, 5)


def shaft_details(body, m):
    concrete, metal, dark = (m[k] for k in ('Concrete', 'Zinc', 'Steel'))
    for z in (7.5, 10.22, 12.94, 15.66):
        # Narrow shutter joints on the long faces, interrupted at the glazing.
        for angle in range(4):
            r = angle * math.pi / 2
            if angle == 0:
                runs = ((-1.455, 1.87), (1.455, 1.87))
            else:
                runs = ((0, 4.78),)
            for x, width in runs:
                body.box((width, .025, .026),
                         (x * math.cos(r) - 3.27 * math.sin(r),
                          x * math.sin(r) + 3.27 * math.cos(r), z),
                         m['Joint'], rot=(0, 0, r))

    # The continuous shadow box behind the stacked stair glazing.
    body.box((1.10, .10, 12.95), (0, 3.28, 11.81), dark, bevel=.028)
    for i in range(5):
        z = 6.65 + 2.54 * i
        body.box((.92, .045, 2.42), (0, 3.34, z), m['Glass'])
        body.box((1.13, .105, .064), (0, 3.34, z - 1.25), metal)
        if i < 4:
            body.box((.93, .028, 1.0), (0, 3.368, z + .68), metal)
    for x in (-.53, .53):
        body.box((.065, .09, 12.93), (x, 3.343, 11.81), metal)

    body.box((1.86, .14, 2.84), (0, 4.21, 1.69), dark, bevel=.045)
    body.box((1.66, .074, 2.63), (0, 4.29, 1.60), metal, bevel=.028)
    body.box((.075, .076, .24), (.58, 4.347, 1.50), dark, bevel=.012)
    body.box((2.23, .62, .16), (0, 4.35, 3.13), concrete, bevel=.045)
    body.box((.46, .22, .27), (0, 4.227, 3.55), dark, bevel=.04)
    body.box((.34, .052, .14), (0, 4.353, 3.53), m['GlowWarm'], bevel=.017)

    for x in (-2.06, 2.06):
        body.box((.74, .16, .93), (x, 4.21, 1.52), metal, bevel=.033)
        body.box((.58, .04, .69), (x, 4.304, 1.52), dark)
        for i in range(6):
            body.box((.51, .046, .038), (x, 4.33, 1.24 + .11 * i), metal)
        body.beam((x, 4.245, .29), (x, 4.245, 1.08), .034, metal, 6)
    for z in (1.92, 20.42):
        x, slat_x = (4.21, 4.36) if z < 3 else (4.16, 4.23)
        for s in (-1, 1):
            # Upper louvres are on the lower edge of the corbel cladding.
            y = (-.95 if z < 3 else 0)
            body.box((.25, 1.28, .66), (s * x, y, z), dark, bevel=.032)
            for i in range(5):
                body.box((.13, 1.14, .041), (s * slat_x, y, z - .24 + .12 * i), metal)


def tower_cab(body, m):
    concrete, metal, dark = (m[k] for k in ('Concrete', 'Zinc', 'Steel'))
    octagon(body, [(21.66, 5.3, 1.42), (21.78, 6.55, 1.68),
                   (22.13, 6.68, 1.75), (22.32, 6.54, 1.69)], concrete)
    octagon(body, [(22.24, 4.90, 1.30), (22.45, 4.97, 1.34),
                   (22.63, 5.02, 1.35)], dark)
    octagon(body, [(26.55, 6.77, 1.76), (26.66, 7.00, 1.82),
                   (27.10, 7.00, 1.82), (27.24, 6.84, 1.78)], concrete)

    bottom = outline(5.01, 1.37, 22.56)
    top = outline(6.81, 1.79, 26.64)
    lower, upper = ([body.bm.verts.new(p) for p in ring] for ring in (bottom, top))
    for i, a in enumerate(bottom):
        j = (i + 1) % 8
        face(body, (lower[i], lower[j], upper[j], upper[i]), m['Glass'])
        for fraction in ((0, .25, .5, .75) if i % 2 == 0 else (0, .5)):
            body.beam(mean_point(a, bottom[j], fraction), mean_point(top[i], top[j], fraction),
                      .078 if fraction else .105, dark, 6)

    tower_rail(body, 6.36, 1.68, 22.31, dark)
    tower_rail(body, 6.63, 1.71, 27.22, dark)

    for x, y, angle in [(-2.62, 3.43, 0), (0, 3.43, 0), (2.62, 3.43, 0),
                        (-3.60, .60, math.pi / 2), (3.60, .6, -math.pi / 2),
                        (-1.65, -3.35, math.pi), (1.65, -3.35, math.pi)]:
        sine, cosine = math.sin(angle), math.cos(angle)
        body.box((1.93, .84, .23), (x, y, 23.45), dark, rot=(0, 0, angle), bevel=.073)
        body.box((1.57, .62, .99), (x, y, 22.92), metal, rot=(0, 0, angle))
        body.box((1.05, .17, .54), (x - sine * .14, y + cosine * .14, 23.81),
                 dark, rot=(.12, 0, angle))
        chair = (x + sine * .86, y - cosine * .86)
        body.box((.70, .61, .13), (*chair, 22.94), dark, rot=(0, 0, angle))
        body.box((.15, .15, .31), (*chair, 22.75), metal)
    for x in (-2.5, 0, 2.5):
        for y in (-2.25, 2.25):
            body.box((1.15, .65, .11), (x, y, 26.52), m['GlowWarm'])


def tower_rooftop(body, m):
    dark, metal = m['Steel'], m['Zinc']
    body.box((2.57, 2.57, .76), (0, 0, 27.58), m['Concrete'], bevel=.10)
    body.lathe([(1.16, 27.93), (1.16, 28.01), (.85, 28.06), (.81, 28.30),
                (.74, 28.34)], dark, segments=24)
    for x, y, top in [(-5.35, -4.1, 32.0), (5.12, -4.3, 30.75),
                      (-5.30, 3.64, 30.40), (5.20, 3.90, 30.95),
                      (2.78, -5.25, 31.53)]:
        body.cylinder(.20, .18, (x, y, 27.31), dark, segments=10)
        body.beam((x, y, 27.38), (x, y, top), .059, metal, 8, radius2=.03)
        if top < 31.1:
            body.cylinder(.112, .64, (x, y, top - .50), metal, segments=10)
    for x in (-5.13, 5.13):
        for y in (-5.48, 5.48):
            body.cylinder(.115, .96, (x, y, 27.64), dark, segments=8)
            body.lathe([(.15, 28.10), (.15, 28.32), (.116, 28.39)],
                       m['GlowRed'], (x, y, 0), segments=10)
    for x, y in ((-2.91, -4.23), (3.07, -3.88)):
        body.box((1.55, .91, .63), (x, y, 27.54), metal, bevel=.038)
        for i in range(6):
            body.box((.072, .06, .34), (x - .39 + .156 * i, y + .474, 27.56), dark)


def radar(m):
    dish = fp.Builder()
    metal, dark = m['Zinc'], m['Steel']
    dish.lathe([(.64, 28.31), (.63, 28.45), (.49, 28.52), (.41, 29.12)],
               metal, segments=20)
    for x in (-.44, .44):
        box_between(dish, (x, -.045, 28.51), (x, -.045, 29.50), .27, .43, dark, .055)
    dish.cylinder(.27, 1.14, (0, -.13, 29.43), metal, (0, math.pi / 2, 0), segments=12)

    center = Vector((0, -.14, 29.52))
    right = Vector((1, 0, 0))
    normal = Vector((0, .70, .714)).normalized()
    up = normal.cross(right)
    segments = 32

    def point(radius, angle, bias=0):
        return (center + right * (2.79 * radius * math.cos(angle))
                + up * (1.66 * radius * math.sin(angle))
                + normal * (.67 * radius ** 2 + bias))

    # Shared rings and a single rim joining the two skins of the reflector.
    profiles = [(r, 0) for r in (.25, .50, .75, .96, 1.0)]
    profiles += [(1.008, -.035), (1.0, -.09), (.76, -.115), (.45, -.14)]
    rings = [[dish.bm.verts.new(point(r, math.tau * k / segments, d))
              for k in range(segments)] for r, d in profiles]
    front = dish.bm.verts.new(center)
    back = dish.bm.verts.new(center - .15 * normal)
    for k in range(segments):
        j = (k + 1) % segments
        face(dish, (front, rings[0][k], rings[0][j]), m['Reflector'], True)
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            face(dish, (a[k], b[k], b[j], a[j]),
                 metal if 3 <= i <= 5 else m['Reflector'], True)
        face(dish, (rings[-1][k], back, rings[-1][j]), m['Reflector'], True)
    feed = center + normal * 1.88
    for angle in (math.pi / 2, 7 * math.pi / 6, 11 * math.pi / 6):
        dish.beam(point(.89, angle, -.025), feed, .034, dark, 6)
    dish.beam(feed - normal * .26, feed + normal * .14, .11, metal, 12, radius2=.076)
    for k in range(8):
        angle = math.tau * k / 8
        for a, b in ((.25, .61), (.61, .975)):
            dish.beam(point(a, angle, -.143), point(b, angle, -.125), .033, metal, 5)
    return dish


def control_tower():
    fp.reset()
    m = palette([
        ('Concrete', '#b6b3ab', .83, 0, 0, 1),
        ('Joint', '#8b8a83', .85, 0, 0, 1),
        ('Steel', '#424d50', .51, .47, 0, 1),
        ('Zinc', '#818985', .47, .54, 0, 1),
        ('Glass', '#4b7e87', .23, .12, 0, .56),
        ('Reflector', '#aeb4b2', .34, .62, 0, 1),
        ('GlowWarm', '#fff1cd', .32, .05, 2.1, 1),
        ('GlowRed', '#fc4529', .3, .08, 2.4, 1),
    ])
    body = fp.Builder()
    octagon(body, [(0, 5.26, .53), (.085, 5.39, .55), (.23, 5.39, .55),
                   (.31, 5.29, .53)], m['Joint'])
    octagon(body, [(.27, 4.12, .90), (.42, 4.20, .91), (4.47, 4.20, .91),
                   (5.35, 3.265, .84), (18.53, 3.265, .84),
                   (21.83, 4.83, 1.27), (22.12, 4.83, 1.27)], m['Concrete'])
    for x in (-1.91, 1.91):
        for angle in range(4):
            r = angle * math.pi / 2
            sine, cosine = math.sin(r), math.cos(r)
            profiles = [(18.42, 3.15, .37, .21), (18.72, 3.55, .42, .23),
                        (21.34, 5.88, .59, .30), (21.86, 6.13, .70, .45),
                        (22.0, 6.04, .70, .39)]
            rings = []
            for z, y, width, depth in profiles:
                rings.append([(u * cosine - v * sine, u * sine + v * cosine, z)
                              for u, v in [(x - width / 2, y - depth),
                                           (x + width / 2, y - depth),
                                           (x + width / 2, y + depth),
                                           (x - width / 2, y + depth)]])
            # A wide inner web keeps the inclined corbel seated in the shaft.
            for ring, (z, _, _, _) in zip(rings, profiles):
                inner = 3.05 + max(0, z - 18.53) * .43
                for i in (0, 1):
                    px, py, pz = ring[i]
                    shift = inner - (-px * sine + py * cosine)
                    ring[i] = (px - shift * sine, py + shift * cosine, pz)
            body.skin(rings, m['Concrete'], smooth=False)
    shaft_details(body, m)
    tower_cab(body, m)
    tower_rooftop(body, m)
    root = fp.node('Body', body)
    # Keeping the node's default axes puts the bearing on local Z in Blender.
    fp.node('RadarDish', radar(m), pivot=(0, 0, 28.325), parent=root)
    fp.collision_box(1, (7.7, 7.7, 26.5), (0, 0, 13.25), parent=root)
    fp.finish('control_tower')



ARCH_HALF = 19.64
SPRING = 3.05
RISE = 10.36
JAMB = 11.36
HEADER = 8.83
FLOOR = .23
RIBS = (-14.45, -9.73, -5.01, -.29, 4.43, 9.15, 13.87)
JAMB_ANGLE = math.acos(JAMB / (ARCH_HALF - .11))
ARCH_ANGLES = sorted([math.pi * i / 32 for i in range(33)]
                     + [JAMB_ANGLE, math.pi - JAMB_ANGLE], reverse=True)


def arch_point(angle, inset):
    return ((ARCH_HALF - inset) * math.cos(angle),
            SPRING + (RISE - inset) * math.sin(angle))


def arch_run(builder, y0, y1, outer, inner, m_outer, m_inner=None, feet=False,
             buried_outer=False):
    outside = [arch_point(a, outer) for a in ARCH_ANGLES]
    inside = [arch_point(a, inner) for a in ARCH_ANGLES]
    if feet:
        for run in (outside, inside):
            run.insert(0, (run[0][0], FLOOR - .055))
            run.append((run[-1][0], FLOOR - .055))
    rings = [[builder.bm.verts.new(p) for p in
              ((x, y0, z), (x, y1, z), (u, y1, v), (u, y0, v))]
             for (x, z), (u, v) in zip(outside, inside)]
    surfaces = (m_outer, m_outer, m_inner or m_outer, m_outer)
    for a, b in zip(rings, rings[1:]):
        for i in range(1 if buried_outer else 0, 4):
            j = (i + 1) % 4
            face(builder, (a[i], b[i], b[j], a[j]), surfaces[i], smooth=(i % 2 == 0))
    if not buried_outer:
        face(builder, rings[0], m_outer)
        face(builder, list(reversed(rings[-1])), m_outer)


def standing_seam(builder, y, material):
    # One folded face, with its foot embedded in the skin.
    rings = [[builder.bm.verts.new((x, y + dy, z)) for dy, inset in
              ((-.065, .021), (.038, -.061))
              for x, z in (arch_point(angle, inset),)] for angle in ARCH_ANGLES]
    for a, b in zip(rings, rings[1:]):
        face(builder, (a[0], b[0], b[1], a[1]), material, smooth=True)


def end_wall(body, front, m):
    # The front bulkhead is one notched closure, shared by both parked doors.
    contour = [arch_point(a, .11) for a in ARCH_ANGLES]
    end = ARCH_HALF - .11
    bottom = FLOOR - .075
    if front:
        contour += [(end, bottom), (JAMB, bottom), (JAMB, HEADER),
                    (-JAMB, HEADER), (-JAMB, bottom), (-end, bottom)]
        y0, y1 = 16.54, 16.91
    else:
        contour += [(end, bottom), (-end, bottom)]
        y0, y1 = -17.21, -16.78
    back = [body.bm.verts.new((x, y0, z)) for x, z in contour]
    outer = [body.bm.verts.new((x, y1, z)) for x, z in contour]
    face(body, list(reversed(back)), m['Liner'] if front else m['Cladding'])
    face(body, outer, m['Cladding'] if front else m['Liner'])
    for i in range(len(contour)):
        j = (i + 1) % len(contour)
        face(body, (back[i], back[j], outer[j], outer[i]), m['Frame'])


def hangar_walls(body, m):
    for side in (-1, 1):
        x = side * 19.51
        for low, high, depth, material in [(.15, .58, .31, m['Concrete']),
                                           (.53, 1.91, .25, m['Cladding']),
                                           (2.68, 3.12, .25, m['Cladding'])]:
            body.box((depth, 33.64, high - low), (x, -.12, (low + high) / 2), material)
        # Continuous rails and actual glazing between the two siding bands.
        for z in (1.93, 2.67):
            body.box((.33, 33.64, .12), (x, -.12, z), m['Trim'])
        body.box((.075, 33.60, .77), (x, -.14, 2.30), m['Glass'])
        for i in range(23):
            body.box((.29, .068, .76), (x, -15.54 + 1.40 * i, 2.30), m['Frame'])
        for y in (-16.86, 16.63):
            body.box((.28, .11, .79), (x, y, 2.30), m['Trim'])
        for y in (-11.75, 10.15):
            px = side * 19.62
            body.box((.45, 1.54, 1.36), (px, y, .88), m['Trim'], bevel=.075)
            body.box((.05, 1.29, .94), (side * 19.855, y, .89), m['Frame'], bevel=.018)
            for i in range(7):
                z = .54 + .115 * i
                points = [(side * 19.891, y - .60, z), (side * 19.891, y + .60, z),
                          (side * 19.891, y + .60, z + .033), (side * 19.891, y - .60, z + .033)]
                panel(body, points if side > 0 else points[::-1], m['Trim'])

    # Closed rear wall with steel bracing and personnel access on both faces.
    for y in (-17.225, -16.74):
        for z in (3.07, 6.52):
            extent = (ARCH_HALF - .11) * math.sqrt(1 - (max(0, z - SPRING) / RISE) ** 2)
            body.box((2 * extent - .28, .15, .13), (0, y, z), m['Frame'])
        for x in (-16, -12, -8, -4, 0, 4, 8, 12, 16):
            top = SPRING + (RISE - .11) * math.sqrt(1 - (x / (ARCH_HALF - .11)) ** 2)
            body.box((.17, .16, top - FLOOR - .26), (x, y, (top + FLOOR) / 2 - .10),
                     m['Frame'])
        for x in (-16, -8, 4, 12):
            for a, b, offset in ((x, x + 4, .026), (x + 4, x, .044)):
                box_between(body, (a, y + offset, 3.07), (b, y + offset, 6.52),
                            .079, .09, m['Trim'])
        offset = -.09 if y < -17 else .095
        body.box((1.53, .22, 2.61), (2.1, y, 1.53), m['Frame'], bevel=.040)
        body.box((1.28, .085, 2.42), (2.1, y + offset, 1.48), m['Cladding'], bevel=.026)
        body.box((.092, .085, .16), (2.53, y + offset * 1.66, 1.44), m['Trim'], bevel=.014)


def suspended_lamp(body, x, y, z, m):
    body.beam((x, y, z + .84), (x, y, z + .09), .028, m['Frame'], 6)
    body.lathe([(.30, z - .08), (.31, z - .025), (.095, z + .15)],
               m['Frame'], (x, y, 0), segments=8)
    panel(body, [(x + .272 * math.cos(a), y - .272 * math.sin(a), z - .092)
                 for a in (math.tau * k / 8 for k in range(8))], m['GlowWarm'])


def hangar_structure(body, m):
    arch_run(body, -17.22, 16.94, 0, .25, m['Cladding'], m['Liner'])
    for y in (-13.85, -10.30, -6.75, -3.20, .35, 3.90, 7.45, 11.0, 14.55):
        standing_seam(body, y, m['Trim'])
    for i in (3, 6, 9, 12, 20, 23, 26, 29):
        angle = math.pi * i / 32
        x, z = arch_point(angle, -.012)
        normal_angle = math.atan2(RISE * math.cos(angle), ARCH_HALF * math.sin(angle))
        body.box((.098, 33.97, .053), (x, -.12, z), m['Trim'], rot=(0, normal_angle, 0))
    arch_run(body, 16.74, 17.13, -.08, .38, m['Concrete'], feet=True)
    for y in RIBS:
        arch_run(body, y - .16, y + .16, .19, .59, m['Frame'], feet=True, buried_outer=True)
        for x in (-19.1, 19.1):
            body.box((.47, .71, .52), (x, y, .47), m['Concrete'])
        if y not in (-14.45, 13.87):
            for x in (-5.48, 5.48):
                suspended_lamp(body, x, y, 11.76, m)
    for angle in (.18, .36, .58, .82, 1.08, math.pi / 2, 2.062, 2.322, 2.56, 2.78, 2.96):
        x, z = arch_point(angle, .57)
        body.box((.12, 33.44, .13), (x, -.02, z), m['Frame'],
                 rot=(0, angle - math.pi / 2, 0))
    for y in (-11.05, .55, 11.88):
        body.lathe([(.48, 13.30), (.48, 13.82), (.61, 13.89),
                    (.61, 13.99), (.49, 14.065)],
                   m['Trim'], (0, y, 0), segments=12)
    for y in (-9.73, 9.15):
        for side in (-1, 1):
            x = side * 18.50
            body.box((.43, .44, .18), (x, y, 5.68), m['Frame'], rot=(0, side * .43, 0))
            body.box((.32, .35, .073), (x - side * .040, y, 5.587), m['GlowWarm'],
                     rot=(0, side * .43, 0))


def mark(body, points, material):
    panel(body, [(x, y, FLOOR + .012) for x, y in points], material)


def floor_rect(body, x0, x1, y0, y1, material):
    mark(body, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], material)


def hangar_floor(body, m):
    body.box((40, 35.30, FLOOR), (0, 0, FLOOR / 2), m['Concrete'], bevel=.036)
    for y in (-12.10, -6.10, -.10, 5.90, 11.90):
        panel(body, [(-18.92, y - .013, FLOOR + .004), (18.92, y - .013, FLOOR + .004),
                     (18.92, y + .013, FLOOR + .004), (-18.92, y + .013, FLOOR + .004)],
              m['Joint'])
    for y in (-13.9, -10.3, -6.7, -3.1, .5, 4.1, 7.7, 11.3, 14.9):
        floor_rect(body, -.060, .060, y - 1.01, y + 1.01, m['Lines'])
    for x in (-9.52, 9.52):
        floor_rect(body, x - .050, x + .050, -15.67, 16.93, m['Safety'])
    for s in (-1, 1):
        # Hatched keep-clear pads at the edges of the threshold.
        def stripe(points):
            mark(body, [(s * x, y) for x, y in (points if s > 0 else points[::-1])],
                 m['Safety'])

        lo, hi, bottom, top = 9.83, 11.12, 14.70, 17.07
        for a, b, c, d in ((lo, hi, bottom, bottom + .055), (lo, hi, top - .055, top),
                             (lo, lo + .055, bottom + .055, top - .055),
                             (hi - .055, hi, bottom + .055, top - .055)):
            stripe([(a, c), (b, c), (b, d), (a, d)])
        for i in range(5):
            y = bottom + .16 + i * .36
            stripe([(lo + .068, y), (hi - .068, y + .45),
                    (hi - .068, y + .56), (lo + .068, y + .11)])
    for y in (16.98, 17.43):
        body.box((33.8, .055, .022), (0, y, FLOOR + .008), m['Trim'])


def front_hardware(body, m):
    body.box((22.94, .60, .49), (0, 16.84, HEADER + .12), m['Trim'], bevel=.056)
    body.box((33.26, .32, .19), (0, 17.04, 8.65), m['Frame'], bevel=.030)
    for side in (-1, 1):
        x = side * 11.44
        body.box((.38, .44, 8.57), (x, 16.86, 4.48), m['Frame'], bevel=.043)
        body.box((.37, .61, .24), (side * 16.28, 17.01, 8.57), m['Trim'], bevel=.028)
        body.box((.23, .55, .53), (side * 16.28, 16.91, 8.35), m['Frame'], bevel=.027)
        for n in range(18):
            u = side * (11.68 + .30 * n)
            angle = math.acos(abs(u) / (ARCH_HALF - .11))
            _, z = arch_point(angle, .11)
            if z > 8.98:
                facade_seam(body, u, 8.95, z - .045, m['Trim'])
        for n in range(37):
            x = side * (.18 + n * .30)
            _, z = arch_point(math.acos(abs(x) / (ARCH_HALF - .11)), .11)
            facade_seam(body, x, 9.17, z - .045, m['Trim'])
        x = side * 5.46
        body.box((1.16, .40, .39), (x, 17.055, 10.62), m['Frame'],
                 rot=(.26, 0, 0), bevel=.047)
        body.box((.92, .11, .23), (x, 17.25, 10.568), m['GlowWarm'],
                 rot=(.26, 0, 0), bevel=.027)


def facade_seam(body, x, low, top, material):
    panel(body, [(x + .019, 16.925, low), (x - .019, 16.925, low),
                 (x - .019, 16.925, top), (x + .019, 16.925, top)], material)


def parked_door(m):
    door = fp.Builder()
    x, y = 13.99, 17.26
    door.box((5.22, .20, 8.26), (x, y, 4.40), m['Cladding'], bevel=.045)
    for i in range(21):
        u = x - 2.43 + .243 * i
        panel(door, [(u + .025, y + .113, .43), (u - .025, y + .113, .43),
                     (u - .025, y + .113, 8.39), (u + .025, y + .113, 8.39)], m['Trim'])
    for u in (11.46, 16.52):
        door.box((.19, .29, 8.24), (u, y + .067, 4.41), m['Frame'], bevel=.034)
    for z in (.43, 4.36, 8.43):
        door.box((5.15, .24, .22), (x, y + .043, z), m['Frame'], bevel=.032)
    for z in (.54, 8.31):
        box_between(door, (16.48, y + .145, z), (11.52, y + .145, 4.36),
                    .18, .15, m['Frame'], .022)
    for u in (11.85, 16.05):
        door.box((.36, .29, .29), (u, 17.20, 8.54), m['Trim'])
        door.cylinder(.11, .17, (u, 17.31, 8.64), m['Frame'], (math.pi / 2, 0, 0),
                      segments=10)
    door.box((.23, .35, .22), (11.74, 17.22, .34), m['Frame'])
    door.box((.22, .08, 1.29), (11.456, 17.478, .96), m['Safety'], bevel=.013)
    for i in range(5):
        z = .39 + i * .222
        panel(door, [(11.557, 17.521, z), (11.354, 17.521, z + .085),
                     (11.354, 17.521, z + .185), (11.557, 17.521, z + .10)], m['Frame'])
    return door


def hangar():
    fp.reset()
    m = palette([
        ('Concrete', '#96938b', .78, 0, 0, 1),
        ('Joint', '#78766e', .86, 0, 0, 1),
        ('Cladding', '#6b8090', .53, .42, 0, 1),
        ('Liner', '#817e72', .72, .20, .18, 1),
        ('Trim', '#8696a0', .43, .56, 0, 1),
        ('Frame', '#465157', .59, .40, 0, 1),
        ('Glass', '#8fadb4', .25, .08, 0, .60),
        ('Safety', '#e7ae37', .63, 0, 0, 1),
        ('Lines', '#ede7d9', .66, 0, 0, 1),
        ('GlowWarm', '#fff0cd', .27, 0, 3.5, 1),
    ])
    body = fp.Builder()
    hangar_floor(body, m)
    hangar_structure(body, m)
    hangar_walls(body, m)
    end_wall(body, True, m)
    end_wall(body, False, m)
    front_hardware(body, m)
    root = fp.node('Body', body)
    right = parked_door(m)
    fp.node('DoorL', fp.Builder().add(right, scale=(-1, 1, 1)),
            pivot=(-13.99, 17.26, FLOOR), parent=root)
    fp.node('DoorR', right, pivot=(13.99, 17.26, FLOOR), parent=root)
    # Side and overhead volumes leave the central taxi lane clear.
    fp.collision_box(1, (1.0, 33.93, 4.65), (-19.22, -.18, 2.40), parent=root)
    fp.collision_box(2, (1.0, 33.93, 4.65), (19.22, -.18, 2.40), parent=root)
    fp.collision_box(3, (31.15, 33.93, 3.85), (0, -.18, 11.78), parent=root)
    fp.finish('hangar')


if __name__ == '__main__':
    control_tower()
    hangar()


