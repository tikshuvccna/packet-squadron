"""Original compact lift-jet for Packet Squadron. Dimensions are in metres."""
import math
import os
import sys

import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


# Loft rows are (y, half-width, half-height, centre z).
HULL = [
    (-7.00, .047, .051, .15), (-6.90, .17, .125, .15),
    (-6.65, .32, .23, .15), (-6.24, .43, .32, .13),
    (-5.78, .51, .43, .11), (-5.30, .59, .57, .08),
    (-4.75, .65, .63, .045), (-4.18, .71, .67, .015),
    (-3.61, .80, .72, -.025), (-3.04, .93, .80, -.045),
    (-2.51, 1.05, .89, -.070), (-1.93, 1.14, .94, -.065),
    (-1.28, 1.20, .97, -.040), (-.60, 1.23, .99, -.008),
    (.12, 1.245, 1.01, .025), (.80, 1.23, 1.00, .055),
    (1.46, .89, .95, .073), (2.02, .778, .86, .080),
    (2.38, .773, .79, .083), (2.60, .775, .75, .083),
    (2.83, .798, .724, .083), (3.06, .866, .701, .081),
    (3.37, .834, .678, .077), (3.67, .805, .655, .072),
    (3.97, .767, .617, .067), (4.27, .718, .566, .059),
    (4.55, .659, .503, .047), (4.80, .598, .438, .030),
    (5.02, .535, .380, .009), (5.22, .473, .327, -.015),
    (5.51, .398, .273, -.051), (5.66, .353, .244, -.076),
    (5.85, .294, .213, -.101), (6.16, .218, .172, -.127),
    (6.42, .143, .121, -.138), (6.62, .079, .069, -.142),
    (6.73, .025, .030, -.142),
]

# Canopy rise from the shoulder and depth of the cockpit well.
COCKPIT = [
    (2.38, .232, 0), (2.60, .335, .04), (2.83, .515, .18),
    (3.06, .716, .30), (3.37, .878, .37), (3.67, .936, .38),
    (3.97, .914, .35), (4.27, .821, .29), (4.55, .639, .24),
    (4.80, .459, .13), (5.02, .279, .045), (5.22, .096, 0),
]
SILL_ANGLE = math.pi / 4
ALONG_X = (0, math.pi / 2, 0)

# Airfoil rows are (span, leading y, centre height, chord, thickness ratio).
WING = [
    (.39, 1.75, .70, 3.70, .137), (1.01, 1.68, .91, 4.16, .133),
    (1.35, 1.50, .854, 3.97, .127), (1.68, 1.30, .80054, 3.79, .120),
    (2.02, 1.07, .74546, 3.59, .112), (2.49, .72, .66932, 3.29, .104),
    (3.01, .32, .58508, 2.96, .098), (3.46, -.01, .51218, 2.68, .092),
    (3.91, -.30, .43928, 2.40, .090), (4.29, -.54, .37772, 2.14, .091),
    (4.53, -.70, .33884, 1.88, .095), (4.66, -.80, .31778, 1.66, .097),
    (4.73, -.91, .30644, 1.39, .100), (4.75, -1.03, .3032, 1.16, .098),
]
TAIL = [
    (.49, -4.49, .041, 2.12, .133), (.69, -4.58, .015, 2.02, .121),
    (.97, -4.73, -.025, 1.87, .112), (1.29, -4.90, -.067, 1.72, .106),
    (1.69, -5.12, -.119, 1.51, .099), (2.04, -5.34, -.165, 1.29, .096),
    (2.32, -5.53, -.202, 1.07, .093), (2.48, -5.66, -.224, .92, .092),
    (2.57, -5.80, -.236, .69, .089),
]
# Vertical rows are (z, leading y, centre x, chord, thickness ratio).
FIN = [
    (.40, -3.16, 0, 3.34, .131), (.62, -3.37, 0, 3.17, .122),
    (.78, -3.77, 0, 2.77, .117), (.95, -4.23, 0, 2.31, .113),
    (1.22, -4.49, 0, 2.02, .107), (1.54, -4.74, 0, 1.77, .102),
    (1.86, -4.99, 0, 1.52, .098), (2.15, -5.21, 0, 1.29, .094),
    (2.36, -5.37, 0, 1.10, .091), (2.48, -5.48, 0, .92, .089),
    (2.53, -5.56, 0, .76, .082), (2.55, -5.66, 0, .54, .078),
]


def sample(rows, station):
    for a, b in zip(rows, rows[1:]):
        if station <= b[0]:
            t = (station - a[0]) / (b[0] - a[0])
            return tuple(x + t * (y - x) for x, y in zip(a[1:], b[1:]))
    return rows[-1][1:]


def stations(rows, start, end):
    return [(start, *sample(rows, start)), *(r for r in rows if start < r[0] < end),
            (end, *sample(rows, end))]


def hull_point(y, angle, offset=0):
    width, height, centre = sample(HULL, y)
    return ((width + offset) * math.cos(angle), y,
            centre + (height + offset) * math.sin(angle))


def bead(builder, points, radius, material, reference=(0, 1, 0), sides=6):
    path = [Vector(p) for p in points]
    loop = path[0] == path[-1]
    if loop:
        path.pop()
    guide = Vector(reference)
    rings = []
    for i, p in enumerate(path):
        before = path[i - 1] if loop else path[max(i - 1, 0)]
        after = path[(i + 1) % len(path)] if loop else path[min(i + 1, len(path) - 1)]
        tangent = (after - before).normalized()
        u = tangent.cross(guide).normalized()
        v = tangent.cross(u)
        rings.append([p + radius * (u * math.cos(math.tau * j / sides)
                                    + v * math.sin(math.tau * j / sides))
                      for j in range(sides)])
    if loop:
        rings.append(rings[0])
    builder.skin(rings, material, caps=not loop)


def recolor(builder, material, select):
    index = builder._mi(material)
    for face in builder.bm.faces:
        if select(face.calc_center_median()):
            face.material_index = index


def fuselage(m):
    body = fp.Builder().loft(HULL, m['Paint'], segments=32)
    for vert in body.bm.verts:
        x, y, z = vert.co
        if COCKPIT[0][0] < y < COCKPIT[-1][0]:
            width, height, centre = sample(HULL, y)
            angle = math.atan2((z - centre) / height, x / width)
            if SILL_ANGLE < angle < math.pi - SILL_ANGLE:
                _, depth = sample(COCKPIT, y)
                u = (angle - SILL_ANGLE) / (math.pi - 2 * SILL_ANGLE)
                vert.co.z -= depth * math.sin(math.pi * u)
    recolor(body, m['Paint2'], lambda p: 5.51 < p.y < 5.66)
    recolor(body, m['DarkMetal'], lambda p: p.y > 5.85)
    recolor(body, m['DarkMetal'], lambda p: 2.60 < p.y < 5.02
            and abs(p.x) < .680 * sample(HULL, p.y)[0] and p.z > .29)
    body.beam((0, 6.67, -.142), (0, 6.87, -.142), .023, m['Metal'], 12, radius2=.015)
    body.beam((0, 6.85, -.142), (0, 7.00, -.142), .015, m['Metal'], 10, radius2=.007)

    for sign in (-1, 1):
        for y, low, high in [(5.40, -.69, .67), (2.24, -.72, .46),
                              (-2.88, .24, 1.22), (-4.48, -.66, .69),
                              (-5.81, -.60, .39)]:
            bead(body, [(sign * x, yy, z) for x, yy, z in
                        (hull_point(y, low + (high - low) * i / 8, .009)
                         for i in range(9))], .008, m['DarkMetal'], sides=5)
        for y, angle, half_length, half_angle in [
            (4.80, -.39, .18, .21), (3.76, -.35, .38, .22),
            (2.05, -.50, .19, .18), (-3.55, .51, .33, .18),
            (-4.87, -.37, .22, .26),
        ]:
            points = []
            for a, b in [(-.73, -1), (.73, -1), (1, -.63), (1, .63), (.73, 1),
                         (-.73, 1), (-1, .63), (-1, -.63), (-.73, -1)]:
                x, yy, z = hull_point(y + half_length * a, angle + half_angle * b, .010)
                points.append((sign * x, yy, z))
            bead(body, points, .007, m['DarkMetal'], reference=(1, 0, 0), sides=4)
        for y in (-3.28, -3.17, -3.06, -2.95, -2.84, -2.73):
            p1 = hull_point(y, .98, .007)
            p2 = hull_point(y - .024, 1.32, .007)
            bead(body, [(sign * p[0], p[1], p[2]) for p in (p1, p2)],
                 .017, m['DarkMetal'], sides=4)
    # Aerodynamic belly strakes and a low-profile blade antenna on the spine.
    for sign in (-1, 1):
        body.fin([(-.96, -.39, .88, .107), (-.86, -.14, 1.29, .110),
                  (-.68, .07, 1.60, .110)], m['Paint'], x=sign * .57, n=8)
    body.fin([(.94, -.76, .42, .135), (1.07, -.81, .34, .105),
              (1.23, -.89, .20, .083), (1.25, -.94, .11, .08)], m['DarkMetal'], n=7)
    return body


def canopy_point(y, angle, offset=0):
    width, height, centre = sample(HULL, y)
    rise, _ = sample(COCKPIT, y)
    return ((width * math.cos(SILL_ANGLE) + offset) * math.cos(angle), y,
            centre + height * math.sin(SILL_ANGLE) + (rise + offset) * math.sin(angle))


def cockpit(body, m):
    canopy = fp.Builder()
    angles = [math.pi * (20 - i) / 20 for i in range(21)]
    # The end rows blend into the surrounding fuselage ellipse.
    canopy.skin([[canopy_point(y, a) for a in angles] for y, _, _ in COCKPIT],
                m['Glass'], caps=False, closed=False)
    canopy.bm.normal_update()
    if sum(face.normal.z for face in canopy.bm.faces) < 0:
        bmesh.ops.reverse_faces(canopy.bm, faces=list(canopy.bm.faces))
    for angle in (0, math.pi):
        bead(canopy, [canopy_point(y, angle, .008) for y, _, _ in COCKPIT],
             .035, m['Paint'], reference=(0, 0, 1), sides=6)
    for y, radius in [(2.38, .021), (3.064, .025), (4.798, .030), (5.22, .019)]:
        frame_angles = [math.pi * i / 16 for i in range(17)]
        bead(canopy, [canopy_point(y, a, .013) for a in frame_angles],
             radius, m['Paint'], sides=6)

    body.box((.74, 1.69, .20), (0, 3.80, .48), m['DarkMetal'], bevel=.044)
    body.box((.47, .50, .14), (0, 3.65, .590), m['Rubber'], bevel=.052)
    body.box((.47, .19, .62), (0, 3.39, .830), m['DarkMetal'],
             rot=(.18, 0, 0), bevel=.060)
    body.box((.29, .19, .20), (0, 3.37, 1.13), m['Rubber'], bevel=.043)
    body.sphere(1, (0, 3.65, .834), m['Paint'], (.211, .151, .281),
                rot=(.14, 0, 0), segments=16, rings=10)
    body.sphere(1, (0, 3.70, 1.181), m['Metal'], (.154, .166, .175),
                segments=20, rings=12)
    body.sphere(1, (0, 3.814, 1.193), m['DarkMetal'], (.136, .083, .084),
                rot=(.12, 0, 0), segments=16, rings=9)
    body.beam((0, 3.68, .995), (0, 3.70, 1.09), .076, m['Paint'], 12)
    for sign in (-1, 1):
        body.sphere(1, (sign * .115, 3.89, .677), m['Paint'], (.111, .262, .105),
                    segments=12, rings=7)
        body.beam((sign * .16, 3.63, .983), (sign * .25, 3.80, .728),
                  .078, m['Paint'], 12, radius2=.065)
        body.beam((sign * .25, 3.79, .734), (sign * .15, 4.06, .795),
                  .061, m['Paint'], 12, radius2=.043)
        body.beam((sign * .10, 3.58, 1.01), (sign * .12, 3.769, .797),
                  .021, m['Rubber'], 8)
    body.box((.59, .33, .26), (0, 4.48, .70), m['DarkMetal'], bevel=.052)
    for x in (-.135, .135):
        body.box((.20, .026, .105), (x, 4.300, .725), m['Metal'], bevel=.011)
        body.box((.166, .018, .073), (x, 4.283, .725), m['Rubber'], bevel=.008)
    body.beam((0, 4.09, .573), (0, 4.12, .806), .026, m['Metal'], 10)
    return canopy


def ring_skin(builder, rings, materials):
    """Join bands with shared rims so metal transitions do not double the skin."""
    bm = builder.bm
    rows = [[bm.verts.new(p) for p in ring] for ring in rings]
    count = len(rows[0])
    faces = []
    for a, b, material in zip(rows, rows[1:], materials):
        index = builder._mi(material)
        for i in range(count):
            j = (i + 1) % count
            face = bm.faces.new((a[i], a[j], b[j], b[i]))
            face.material_index = index
            face.smooth = True
            faces.append(face)
    for row, material in [(list(reversed(rows[0])), materials[0]), (rows[-1], materials[-1])]:
        face = bm.faces.new(row)
        face.material_index = builder._mi(material)
        faces.append(face)
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def intake_ring(y, x, width, height, z):
    # D-section with short, straight inboard face and eased corners.
    arc = []
    for i in range(29):
        angle = math.pi * i / 28
        arc.append((x + width * math.sin(angle) ** .82,
                    y + .115 * width * math.sin(angle), z - height * math.cos(angle)))
    arc.extend((x, y, z + height * (1 - i / 2)) for i in range(1, 4))
    return arc


def intakes(body, m):
    inlet = fp.Builder()
    # Outside proceeds towards the mouth, then returns down the dark duct.
    profile = [
        (-1.02, .78, .38, .36, .048), (-.81, .74, .66, .63, .064),
        (-.43, .70, .94, .83, .085), (.04, .67, 1.10, .94, .115),
        (.52, .65, 1.16, .984, .128), (1.04, .64, 1.17, 1.007, .139),
        (1.57, .65, 1.15, 1.008, .149), (2.01, .67, 1.105, .99, .156),
        (2.42, .70, 1.025, .955, .161), (2.64, .721, .970, .928, .161),
        (2.706, .738, .932, .898, .160), (2.727, .764, .881, .861, .160),
        (2.691, .790, .835, .827, .160), (2.596, .803, .800, .794, .157),
        (2.37, .804, .754, .744, .151), (2.04, .807, .684, .653, .143),
        (1.73, .809, .607, .550, .127), (1.54, .806, .555, .482, .106),
    ]
    bands = [m['Paint']] * 9 + [m['Metal']] * 3 + [m['DarkMetal']] * 3 + [m['Rubber']] * 2
    ring_skin(inlet, [intake_ring(*row) for row in profile], bands)
    # Splitter runs along the flat inboard wall, leaving the open arc unobstructed.
    inlet.skin([[(x, y, z) for x, z in section] for y, section in [
        (2.79, [(.729, -.48), (.757, -.49), (.757, .79), (.729, .80)]),
        (2.53, [(.743, -.66), (.807, -.66), (.807, .96), (.743, .96)]),
        (2.16, [(.748, -.63), (.814, -.63), (.814, .93), (.748, .93)]),
    ]], m['DarkMetal'], smooth=False)
    for y, end_angle in [(1.53, 2.40), (2.10, 2.58)]:
        x, width, h, z = sample(profile[:10], y)
        points = [(x + (width + .008) * math.sin(a) ** .82,
                   y + .115 * width * math.sin(a), z - (h + .012) * math.cos(a))
                  for a in (.65 + (end_angle - .65) * i / 10 for i in range(11))]
        bead(inlet, points, .008, m['DarkMetal'], sides=5)
    for y in (1.07, 1.22, 1.37):
        x, width, h, z = sample(profile[:10], y)
        p = []
        for a in (1.85, 1.94, 2.03):
            p.append((x + (width + .012) * math.sin(a) ** .82,
                      y + .115 * width * math.sin(a), z - (h + .012) * math.cos(a)))
        bead(inlet, p, .021, m['DarkMetal'], sides=5)
    body.add(inlet)
    body.add(inlet, scale=(-1, 1, 1))


def foil(chord, thickness, fraction):
    return 5 * thickness * chord * (
        .2969 * math.sqrt(fraction) - .1260 * fraction - .3516 * fraction ** 2
        + .2843 * fraction ** 3 - .1036 * fraction ** 4)


def cut_airfoil(rows, extent, material, sign=1, vertical=False):
    """A single airfoil shell, truncated only where a moving surface fits."""
    panel = fp.Builder()
    steps = [.5 * (1 - math.cos(math.pi * i / 8)) for i in range(9)]
    profile = [(t, 1) for t in steps] + [(t, -1) for t in reversed(steps)]
    rings = []
    for span, leading, height, chord, thickness in rows:
        front, rear = extent(span, leading, chord)
        ring = []
        for step, side in profile:
            y = front + step * (rear - front)
            half_depth = foil(chord, thickness, max(0, min(1, (leading - y) / chord)))
            if step == 0 and front < leading:
                half_depth *= .56
            h = height + side * half_depth
            ring.append((h, y, span) if vertical else (sign * span, y, h))
        rings.append(ring)
    panel.skin(rings, material)
    return panel


def hinge_y(span):
    return -1.63 - .145 * (span - 1.75)


def wing_rear(span, leading, chord):
    cut = max(0, min(1, (span - 1.70) / .05, (4.53 - span) / .05))
    return leading - chord + cut * (hinge_y(span) + .014 - (leading - chord))


def lifting_surfaces(body, m):
    controls = []
    cut_rows = sorted([*WING, *((x, *sample(WING, x)) for x in (1.70, 1.75, 3.15, 4.48))])
    for sign, side in [(-1, 'L'), (1, 'R')]:
        wing = cut_airfoil(cut_rows, lambda x, le, c: (le, wing_rear(x, le, c)),
                           m['Paint'], sign=sign)
        recolor(wing, m['Paint2'], lambda p: abs(p.x) > 4.53)
        body.add(wing)
        for name, start, end in [('Flap', 1.783, 3.123), ('Aileron', 3.172, 4.447)]:
            moving = cut_airfoil(stations(WING, start, end),
                                 lambda x, le, c: (hinge_y(x) - .014, le - c),
                                 m['Paint'], sign=sign)
            a = Vector((sign * start, hinge_y(start), sample(WING, start)[1]))
            b = Vector((sign * end, hinge_y(end), sample(WING, end)[1]))
            controls.append((name + side, moving, a, sign * (b - a)))
        # The complete tailplanes are stabilators mounted on sealed root bearings.
        tail = fp.Builder()
        tail.wing([(sign * x, y, z, c, t) for x, y, z, c, t in TAIL],
                  m['Paint'], n=10)
        recolor(tail, m['Paint2'], lambda p: abs(p.x) > 2.32)
        pivot = (sign * .49, -5.085, .041)
        controls.append(('Elevator' + side, tail, pivot, (1, -.43 * sign, -.132 * sign)))
        body.beam((sign * .40, -5.085, .041), (sign * .50, -5.085, .041),
                  .113, m['DarkMetal'], 14)

        # Flush nav-light lenses at the outboard leading corner.
        body.sphere(1, (sign * 4.686, -.989, .347),
                    m['GlowRed' if sign < 0 else 'GlowGreen'], (.037, .098, .036),
                    segments=12, rings=7)
        for x in (2.10, 2.69, 3.61, 4.19):
            le, z, chord, thick = sample(WING, x)
            fraction = .285
            y = le - fraction * chord
            surface = z + foil(chord, thick, fraction)
            body.sphere(1, (sign * x, y, surface + .004), m['DarkMetal'],
                        (.056, .086, .016), segments=8, rings=5)
        for x in (2.60, 3.78):
            le, z, chord, thick = sample(WING, x)
            y = le - chord * .43
            z -= foil(chord, thick, .43)
            # Swept mounting pads remain above the attachment empties.
            body.skin([[(sign * (x + dx), yy, z + dz) for dx, dz in section]
                       for yy, section in [
                (y - .55, [(-.045, .06), (-.052, -.07), (.057, -.07), (.054, .06)]),
                (y - .41, [(-.108, .06), (-.078, -.187), (.078, -.187), (.108, .06)]),
                (y + .28, [(-.108, .08), (-.078, -.187), (.078, -.187), (.108, .08)]),
                (y + .43, [(-.064, .084), (-.051, -.095), (.052, -.095), (.062, .084)]),
            ]], m['Paint'], smooth=False)

    def rudder_hinge(z):
        return -5.928 - .079 * z

    def fixed_fin(z, le, chord):
        cut = max(0, min(1, (z - .83) / .06, (2.49 - z) / .055))
        return le, le - chord + cut * (rudder_hinge(z) + .012 - (le - chord))

    fin_rows = sorted([*FIN, *((z, *sample(FIN, z)) for z in (.83, .89, 2.435, 2.49))])
    fin = cut_airfoil(fin_rows, fixed_fin, m['Paint'], vertical=True)
    recolor(fin, m['Paint2'], lambda p: p.z > 2.15)
    body.add(fin)
    rudder = cut_airfoil(stations(FIN, .915, 2.408),
                         lambda z, le, c: (rudder_hinge(z) - .012, le - c),
                         m['Paint'], vertical=True)
    recolor(rudder, m['Paint2'], lambda p: p.z > 2.15)
    controls.append(('Rudder', rudder, (0, rudder_hinge(.915), .915), (0, -.079, 1)))
    return controls


NOZZLE_SIDES = 20


def nozzle_ring(pivot, row):
    count = NOZZLE_SIDES
    y, lateral, rise, width, height = row
    x, cy, cz = pivot
    ring = []
    for i in range(count):
        angle = math.tau * i / count
        ca, sa = math.cos(angle), math.sin(angle)
        ring.append((x + lateral + width * math.copysign(abs(ca) ** .79, ca),
                     cy + y, cz + rise + height * math.copysign(abs(sa) ** .79, sa)))
    return ring


def powerplant(body, m):
    controls = []
    for first, pivot, scale in [(1, (1.57, -.16, -.47), 1),
                                (3, (1.29, -2.09, -.43), 1.07)]:
        x, y, z = pivot
        housing = fp.Builder()
        housing.sphere(1, (x - .32, y + .04, z + .045), m['Paint'],
                       (.43, .60, .36), segments=16, rings=10)
        housing.cylinder(.287 * scale, .155, (x - .045, y, z),
                         m['DarkMetal'], ALONG_X, segments=24)
        for sign in (1, -1):
            body.add(housing, scale=(sign, 1, 1))

        nozzle = fp.Builder()
        nozzle.lathe([(r * scale, a) for r, a in
                      [(.218, -.111), (.265, -.062), (.265, .102),
                       (.246, .132), (.218, .145)]],
                     m['Metal'], pivot, ALONG_X, segments=24)
        # Rounded elbow ends in a rearward-facing, recessed hot section.
        profile = [
            (.221, .137, 0, .073, .063), (.178, .153, .008, .167, .161),
            (.076, .190, .012, .244, .226), (-.068, .241, .006, .289, .261),
            (-.240, .297, -.014, .298, .254), (-.417, .322, -.023, .283, .241),
            (-.637, .333, -.022, .261, .225),
            (-.658, .333, -.022, .244, .208), (-.634, .333, -.022, .218, .183),
            (-.541, .328, -.022, .204, .170), (-.419, .315, -.020, .192, .158),
            (-.347, .301, -.016, .177, .139),
        ]
        profile = [tuple(v * scale for v in row) for row in profile]
        bands = [m['DarkMetal']] * 4 + [m['HeatMetal']] * 2 + [m['Metal']] + [
            m['HeatMetal'], m['DarkMetal'], m['Rubber'], m['Rubber']]
        ring_skin(nozzle, [nozzle_ring(pivot, row) for row in profile], bands)
        for j in (0, 3, 6, 14, 17):
            pts = [nozzle_ring(pivot, profile[k])[j] for k in (4, 5, 6)]
            bead(nozzle, [(px + .009 * math.cos(math.tau * j / NOZZLE_SIDES), py,
                           pz + .009 * math.sin(math.tau * j / NOZZLE_SIDES)) for px, py, pz in pts],
                 .010, m['Metal'], reference=(0, 0, 1), sides=5)
        for sign, index in [(-1, first), (1, first + 1)]:
            part = fp.Builder().add(nozzle, scale=(sign, 1, 1))
            controls.append(('Nozzle_' + str(index), part, (sign * x, y, z), (1, 0, 0)))
    return controls


def gear(top, wheel, main, m):
    b = fp.Builder()
    x, y, z = wheel
    kx, ky, kz = x, y + (.14 if main else -.12), z + .37
    knee = Vector((kx, ky, kz))
    high = Vector(top)
    b.beam(high, knee, .103 if main else .079, m['DarkMetal'], 16, radius2=.082)
    b.beam(high.lerp(knee, .38), high.lerp(knee, .53), .113 if main else .093, m['Metal'], 16)
    b.beam(knee, (x, y, z), .067, m['Metal'], 14)
    brace = high + Vector((0, -.40, .066))
    join = knee + Vector((0, -.067, .071))
    b.beam(brace, brace.lerp(join, .57), .052, m['DarkMetal'], 12)
    b.beam(brace.lerp(join, .52), join, .032, m['Metal'], 10)
    b.beam(knee + Vector((0, -.04, .17)), (x, y - .21, z + .235), .032, m['Metal'], 8)
    b.beam((x, y - .21, z + .235), (x, y - .038, z + .111), .028, m['Metal'], 8)

    radius, half_width = (.33, .121) if main else (.28, .067)
    offsets = (0,) if main else (-.107, .107)
    axle = half_width + max(offsets) + .03
    b.beam((x - axle, y, z), (x + axle, y, z), .067, m['DarkMetal'], 12)
    for offset in offsets:
        tyre = [(r * radius, a * half_width) for r, a in [
            (.62, -.87), (.83, -1), (.946, -.87), (.992, -.57), (1, -.31),
            (1, .31), (.992, .57), (.946, .87), (.83, 1), (.62, .87),
        ]]
        b.lathe(tyre, m['Rubber'], (x + offset, y, z), ALONG_X, segments=20)
        for sign in (-1, 1):
            hub = x + offset + sign * half_width * .91
            b.lathe([(radius * r, sign * a * half_width) for r, a in
                     [(.64, -.13), (.62, .11), (.48, .20), (.37, .15), (.20, .19)]],
                    m['Metal'], (hub, y, z), ALONG_X, segments=14)
            for j in range(5):
                a = math.tau * j / 5
                b.cylinder(.013, .019, (hub + sign * .18 * half_width,
                           y + .124 * math.cos(a), z + .124 * math.sin(a)),
                           m['DarkMetal'], ALONG_X, segments=5)

    door_outline = [(-.24, -.24), (-.16, -.42), (.15, -.39), (.24, -.20),
                    (.22, .23), (.11, .45), (-.17, .39), (-.25, .20)]
    for sign in ((1,) if main else (-1, 1)):
        dx = .23 if main else .218 * sign
        door = (top[0] + dx, top[1] + .036, top[2] - (.31 if main else .24))
        outline = door_outline if main else [(a * .68, yy * .82) for a, yy in door_outline]
        b.prism(outline, .052, m['Paint'], door, rot=(0, sign * 1.33, 0), bevel=.016)
        b.beam(high + Vector((0, .22, 0)), (door[0], door[1] + .18, door[2]),
               .031, m['Metal'], 8)
    return b


def muzzle(body, m):
    # Recessed forward opening in the small ventral nose blister.
    profile = [(4.76, .071, .060, -.389), (5.02, .135, .115, -.401),
               (5.23, .137, .118, -.405), (5.38, .103, .103, -.424),
               (5.44, .091, .092, -.430), (5.448, .063, .063, -.432),
               (5.34, .053, .053, -.429), (5.27, .051, .050, -.426)]
    rings = [[(hw * math.cos(math.tau * i / 20), y, z + hh * math.sin(math.tau * i / 20))
              for i in range(20)] for y, hw, hh, z in profile]
    ring_skin(body, rings, [m['Paint']] * 4 + [m['Metal'], m['DarkMetal'], m['Rubber']])


def plane_vtol():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal, emit, alpha)
         for name, color, rough, metal, emit, alpha in [
             ('Paint', '#656e62', .43, .19, 0, 1),
             ('Paint2', '#cf953c', .42, .22, 0, 1),
             ('Glass', '#87a8af', .14, .09, 0, .35),
             ('Metal', '#9da4a0', .33, .67, 0, 1),
             ('DarkMetal', '#393f40', .42, .53, 0, 1),
             ('Rubber', '#202424', .76, 0, 0, 1),
             ('GlowRed', '#ed5142', .26, .05, 1.15, 1),
             ('GlowGreen', '#48d79a', .26, .05, 1.15, 1),
             ('HeatMetal', '#796f61', .42, .67, 0, 1),
         ]}
    body = fuselage(m)
    canopy = cockpit(body, m)
    intakes(body, m)
    controls = lifting_surfaces(body, m)
    controls.extend(powerplant(body, m))
    muzzle(body, m)

    root = fp.node('Body', body)
    fp.node('Canopy', canopy, pivot=canopy_point(2.38, math.pi / 2),
            axis=(1, 0, 0), parent=root)
    parts = {}
    for name, mesh, pivot, axis in controls:
        parts[name] = fp.node(name, mesh, pivot=pivot, axis=axis, parent=root)

    top = (0, 3.83, -.52)
    fp.node('GearF', gear(top, (0, 3.98, -1.67), False, m),
            pivot=top, axis=(1, 0, 0), parent=root)
    top = (1.03, -1.28, -.49)
    right = gear(top, (1.29, -1.44, -1.62), True, m)
    fp.node('GearR', right, pivot=top, axis=(1, 0, 0), parent=root)
    fp.node('GearL', fp.Builder().add(right, scale=(-1, 1, 1)),
            pivot=(-top[0], top[1], top[2]), axis=(1, 0, 0), parent=root)

    for name, pos in [
        ('Gun_1', (0, 5.454, -.432)), ('Cam_cockpit', (0, 3.864, 1.195)),
        ('Trail_L', (-4.75, -2.19, .3032)), ('Trail_R', (4.75, -2.19, .3032)),
    ]:
        fp.empty(name, pos, parent=root)
    for index, sign, span in [(1, -1, 3.78), (2, -1, 2.60),
                              (3, 1, 2.60), (4, 1, 3.78)]:
        le, z, chord, thick = sample(WING, span)
        fp.empty('Hardpoint_' + str(index),
                 (sign * span, le - .43 * chord, z - foil(chord, thick, .43) - .192),
                 parent=root)
    fp.empty('Exhaust_1', (-1.29 - .333 * 1.07, -2.09 - .668 * 1.07, -.43 - .022 * 1.07),
             parent=parts['Nozzle_3'])
    fp.finish('plane_vtol')


if __name__ == '__main__':
    plane_vtol()
