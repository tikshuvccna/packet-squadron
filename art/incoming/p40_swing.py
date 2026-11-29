"""Original tandem-seat variable-sweep naval fighter for Packet Squadron."""
import math
import os
import sys

import bmesh
from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


# Axial position, half-width, half-height, vertical centre.
HULL = [
    (-8.76, .14, .13, .02), (-8.56, .29, .21, .03),
    (-8.21, .47, .30, .04), (-7.68, .76, .43, .06),
    (-6.94, 1.05, .58, .09), (-6.02, 1.36, .70, .09),
    (-5.02, 1.57, .79, .09), (-3.72, 1.72, .82, .10),
    (-2.10, 1.79, .82, .12), (-.62, 1.76, .79, .14),
    (.80, 1.54, .74, .15), (1.42, 1.34, .68, .14),
    (1.80, 1.21, .65, .12), (2.04, 1.13, .63, .11),
    (2.33, 1.06, .62, .10), (2.69, 1.01, .61, .09),
    (3.10, .98, .61, .075), (3.55, .96, .62, .065),
    (4.03, .93, .63, .055), (4.48, .90, .64, .04),
    (4.92, .87, .63, .025), (5.32, .83, .60, .015),
    (5.67, .77, .56, .012), (5.96, .72, .51, .005),
    (6.19, .68, .47, .00), (6.42, .63, .43, -.015),
    (6.69, .57, .38, -.029), (7.04, .49, .32, -.046),
    (7.43, .405, .264, -.065), (7.83, .313, .203, -.086),
    (8.19, .221, .141, -.107), (8.49, .124, .083, -.125),
    (8.68, .051, .043, -.136), (8.76, .023, .022, -.140),
]
# On hull stations: sill width as a fraction of the local beam, and glass rise.
COCKPIT = [
    (1.80, .12, .012), (2.04, .43, .20), (2.33, .65, .46),
    (2.69, .72, .80), (3.10, .75, .91), (3.55, .76, .94),
    (4.03, .76, .92), (4.48, .75, .88), (4.92, .75, .83),
    (5.32, .73, .75), (5.67, .69, .55), (5.96, .54, .28),
    (6.19, .35, .105), (6.42, .12, .009),
]

# Span, leading edge, centre height, full chord, thickness fraction.
OUTER = [
    (3.10, .89, .19, 4.06, .092), (3.34, .95, .19, 4.13, .090),
    (3.65, .82, .20, 4.06, .085), (3.94, .67, .21, 3.96, .080),
    (4.10, .58, .216, 3.93, .078), (4.42, .40, .227, 3.83, .077),
    (4.99, .08, .246, 3.61, .076), (5.58, -.24, .266, 3.39, .075),
    (6.24, -.60, .289, 3.16, .074), (6.89, -.96, .311, 2.91, .074),
    (7.48, -1.29, .331, 2.69, .073), (7.89, -1.52, .345, 2.52, .072),
    (8.02, -1.59, .350, 2.44, .072), (8.15, -1.68, .354, 2.33, .071),
    (8.36, -1.83, .361, 2.12, .072), (8.48, -1.99, .366, 1.90, .072),
    (8.50, -2.12, .367, 1.66, .070),
]

# Height, leading edge, zero section offset, full chord, thickness fraction.
TAIL = [
    (.44, -4.70, 0, 3.34, .133), (.62, -4.84, 0, 3.20, .117),
    (.91, -5.38, 0, 2.66, .102), (1.19, -5.63, 0, 2.39, .090),
    (1.60, -5.88, 0, 2.12, .086), (2.05, -6.19, 0, 1.76, .083),
    (2.50, -6.50, 0, 1.38, .079), (2.74, -6.67, 0, 1.16, .076),
    (2.88, -6.77, 0, 1.03, .075), (2.99, -6.89, 0, .87, .073),
    (3.04, -7.01, 0, .69, .073),
]


def section(rows, position):
    for a, b in zip(rows, rows[1:]):
        if position <= b[0]:
            t = (position - a[0]) / (b[0] - a[0])
            return tuple(u + (v - u) * t for u, v in zip(a[1:], b[1:]))
    return rows[-1][1:]


def slice_stations(rows, start, end):
    return [(start, *section(rows, start)),
            *(row for row in rows if start < row[0] < end),
            (end, *section(rows, end))]


def bead(builder, points, radius, material, sides=4, reference=(0, 1, 0)):
    """Follow a curved seam with a narrow closed cross section."""
    path = [Vector(point) for point in points]
    rings = []
    ref = Vector(reference)
    for i, point in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
        across = tangent.cross(ref).normalized()
        up = tangent.cross(across)
        rings.append([point + radius * (across * math.cos(math.tau * j / sides)
                                       + up * math.sin(math.tau * j / sides))
                      for j in range(sides)])
    builder.skin(rings, material)


def hull_point(y, angle, offset=0):
    width, height, z = section(HULL, y)
    return ((width + offset) * math.cos(angle), y, z + (height + offset) * math.sin(angle))


def sill(y):
    width, height, z = section(HULL, y)
    fraction, rise = section(COCKPIT, y)
    return width * fraction, z + height * math.sqrt(1 - fraction ** 2), rise


def fuselage(m):
    body = fp.Builder().loft(HULL, m['Paint'], segments=32)
    navy = body._mi(m['Paint2'])
    tub = body._mi(m['DarkMetal'])
    for vertex in body.bm.verts:
        x, y, z = vertex.co
        if not 1.7999 <= y <= 6.4201:
            continue
        width, height, centre = section(HULL, y)
        angle = math.atan2((z - centre) / height, x / width)
        if angle < -.00001:
            continue
        fraction, _ = section(COCKPIT, y)
        shoulder = math.acos(fraction)
        _, rail, _ = sill(y)
        if angle < math.pi / 4:
            angle *= shoulder / (math.pi / 4)
        elif angle > 3 * math.pi / 4:
            angle = math.pi - (math.pi - angle) * shoulder / (math.pi / 4)
        else:
            t = (angle - math.pi / 4) / (math.pi / 2)
            angle = shoulder + t * (math.pi - 2 * shoulder)
            depth = max(0, min(1, (y - 1.80) / .53, (6.42 - y) / .75))
            vertex.co.x = width * math.cos(angle)
            vertex.co.z = (centre + height * math.sin(angle)) * (1 - depth) + (
                rail - .46 * math.sin(math.pi * t)) * depth
            continue
        vertex.co.x = width * math.cos(angle)
        vertex.co.z = centre + height * math.sin(angle)
    for face in body.bm.faces:
        x, y, z = face.calc_center_median()
        if y > 6.42:
            face.material_index = navy
        elif 2.04 < y < 6.19 and abs(x) < sill(y)[0] * .96 and z > .22:
            face.material_index = tub

    for sign in (-1, 1):
        # Side access doors conform to the curved forebody instead of hovering above it.
        for y, angle, length, spread in [(4.68, .02, .70, .43), (5.60, -.39, .50, .41),
                                         (6.09, .13, .37, .35), (2.97, -.47, .65, .45)]:
            outline = [(-.5, -.31), (-.41, -.5), (.38, -.5), (.5, -.29),
                       (.5, .29), (.38, .5), (-.41, .5), (-.5, .31), (-.5, -.31)]
            points = [hull_point(y + u * length, angle + v * spread, -.003) for u, v in outline]
            bead(body, [(sign * x, py, pz) for x, py, pz in points], .008, m['Seam'],
                 reference=(1, 0, 0))
        for y in (4.34, 4.48, 4.62, 4.76, 4.90):
            x, yy, z = hull_point(y, -.74, .002)
            body.sphere(1, (sign * x, yy, z), m['DarkMetal'], (.010, .038, .065),
                        rot=(0, sign * .72, -.10 * sign), segments=8, rings=4)
    body.beam((0, 8.69, -.139), (0, 8.98, -.145), .031, m['Metal'], 12, radius2=.009)
    # Flush cannon fairing and a recessed muzzle on the starboard cheek.
    body.sphere(1, (.701, 5.94, -.223), m['Paint'], (.057, .298, .088),
                rot=(0, 0, .18), segments=18, rings=9)
    body.lathe([(.053, -.15), (.052, .025), (.044, .039), (.030, .039),
                (.027, .017), (.027, -.046)], m['DarkMetal'], (.705, 6.12, -.225),
               (-math.pi / 2, 0, 0), segments=16)
    return body


def glass_point(y, angle):
    width, height, rise = sill(y)
    return (width * math.cos(angle), y, height + rise * math.sin(angle))


def cockpit(body, m):
    glass = fp.Builder()
    arc = [math.pi * (1 - i / 22) for i in range(23)]
    glass.skin([[glass_point(y, angle) for angle in arc] for y, _, _ in COCKPIT],
               m['Glass'], closed=False, caps=False)
    for angle in (0, math.pi):
        bead(glass, [glass_point(y, angle) for y, _, _ in COCKPIT], .035, m['Paint2'], 5,
             reference=(0, 0, 1))
    for y, radius in [(2.04, .023), (4.03, .047), (5.67, .039), (6.42, .017)]:
        bead(glass, [glass_point(y, angle) for angle in arc[::2]], radius, m['Paint2'])
    for y in (3.00, 4.76):
        body.box((.59, .61, .39), (0, y + .04, .24), m['DarkMetal'], bevel=.049)
        body.box((.53, .23, .67), (0, y - .204, .67), m['DarkMetal'],
                 rot=(.17, 0, 0), bevel=.058)
        body.box((.33, .23, .20), (0, y - .206, 1.025), m['Rubber'], bevel=.045)
        body.sphere(1, (0, y + .01, .704), m['Seam'], (.219, .153, .292),
                    rot=(.19, 0, 0), segments=12, rings=8)
        for sign in (-1, 1):
            body.sphere(1, (sign * .119, y + .232, .474), m['Seam'],
                        (.121, .254, .10), segments=8, rings=5)
            body.beam((sign * .167, y + .015, .846), (sign * .244, y + .185, .599),
                      .074, m['Seam'], 8, radius2=.061)
            body.beam((sign * .244, y + .174, .605), (sign * .130, y + .366, .652),
                      .060, m['Seam'], 8, radius2=.042)
            bead(body, [(sign * .108, y - .032, .934), (sign * .105, y + .088, .883),
                        (sign * .078, y + .149, .725), (sign * .057, y + .139, .56)],
                 .011, m['DarkMetal'])
        body.sphere(1, (0, y + .069, 1.071), m['Paint'], (.156, .170, .178),
                    segments=18, rings=10)
        body.sphere(1, (0, y + .181, 1.094), m['DarkMetal'], (.144, .080, .085),
                    rot=(.14, 0, 0), segments=12, rings=7)
        body.sphere(1, (0, y + .192, 1.013), m['Rubber'], (.096, .073, .048),
                    segments=12, rings=7)
        body.box((.79, .29, .67), (0, y + .67, .37), m['DarkMetal'],
                 bevel=.053, rot=(-.12, 0, 0))
        for x in (-.211, 0, .211):
            body.box((.138, .028, .064), (x, y + .514, .624), m['Rubber'], bevel=.006)
    return glass


ENGINE_SEGMENTS = 24


def engine_ring(y, x, z, width, height, power, rake):
    points = []
    for i in range(ENGINE_SEGMENTS):
        angle = math.tau * i / ENGINE_SEGMENTS
        c, s = math.cos(angle), math.sin(angle)
        points.append((x + width * math.copysign(abs(c) ** power, c), y + rake * s,
                       z + height * math.copysign(abs(s) ** power, s)))
    return points


def engine(body, m):
    """Single continuous shell from intake throat to recessed nozzle liner."""
    layout = [
        # y, centre x/z, half width/height, superellipse exponent, inlet rake, band material
        (1.95, 1.67, -.18, .49, .37, .55, .05, 'DarkMetal'),
        (2.51, 1.71, -.16, .57, .43, .54, .10, 'DarkMetal'),
        (2.97, 1.73, -.14, .603, .469, .50, .18, 'DarkMetal'),
        (3.09, 1.73, -.14, .624, .484, .50, .21, 'Metal'),
        (3.115, 1.73, -.14, .655, .512, .50, .21, 'Metal'),
        (3.07, 1.73, -.14, .702, .555, .50, .21, 'Paint2'),
        (2.92, 1.73, -.14, .725, .578, .50, .21, 'Paint2'),
        (2.65, 1.73, -.13, .749, .605, .51, .17, 'Paint'),
        (2.20, 1.73, -.12, .792, .646, .56, .12, 'Paint'),
        (1.55, 1.73, -.105, .845, .693, .63, .07, 'Paint'),
        (.75, 1.72, -.10, .934, .762, .72, 0, 'Paint'),
        (-.40, 1.72, -.09, 1.00, .823, .76, 0, 'Paint'),
        (-1.55, 1.74, -.08, 1.02, .862, .85, 0, 'Paint'),
        (-2.88, 1.79, -.075, 1.025, .882, .91, 0, 'Paint'),
        (-4.17, 1.83, -.07, 1.006, .866, .95, 0, 'Paint'),
        (-5.34, 1.87, -.068, .970, .827, .98, 0, 'Paint'),
        (-6.43, 1.90, -.065, .915, .783, 1, 0, 'Paint'),
        (-7.16, 1.93, -.060, .853, .747, 1, 0, 'Paint'),
        (-7.53, 1.94, -.056, .791, .731, 1, 0, 'Paint2'),
        (-7.72, 1.94, -.054, .767, .722, 1, 0, 'Metal'),
        (-7.81, 1.94, -.053, .790, .748, 1, 0, 'Metal'),
        (-7.94, 1.94, -.051, .789, .748, 1, 0, 'DarkMetal'),
        (-8.08, 1.94, -.050, .760, .726, 1, 0, 'Metal'),
        (-8.35, 1.94, -.048, .712, .689, 1, 0, 'Metal'),
        (-8.61, 1.94, -.046, .674, .657, 1, 0, 'Metal'),
        (-8.83, 1.94, -.044, .665, .647, 1, 0, 'Metal'),
        (-8.96, 1.94, -.043, .650, .633, 1, 0, 'Metal'),
        (-9.02, 1.94, -.043, .622, .606, 1, 0, 'DarkMetal'),
        (-9.00, 1.94, -.043, .571, .554, 1, 0, 'DarkMetal'),
        (-8.87, 1.94, -.044, .571, .554, 1, 0, 'DarkMetal'),
        (-8.61, 1.94, -.046, .586, .567, 1, 0, 'DarkMetal'),
        (-8.30, 1.94, -.048, .607, .586, 1, 0, 'DarkMetal'),
        (-7.98, 1.94, -.050, .592, .573, 1, 0, 'DarkMetal'),
        (-7.70, 1.94, -.053, .516, .499, 1, 0, 'DarkMetal'),
    ]
    nacelle = fp.Builder()
    rings = [engine_ring(*row[:-1]) for row in layout]
    vertices = [[nacelle.bm.verts.new(p) for p in ring] for ring in rings]
    for k, (a, b) in enumerate(zip(vertices, vertices[1:])):
        for i in range(ENGINE_SEGMENTS):
            j = (i + 1) % ENGINE_SEGMENTS
            face = nacelle.bm.faces.new((a[i], a[j], b[j], b[i]))
            band = layout[k][-1]
            if 22 <= k <= 26 and i % 2 == 0:
                band = 'Seam'
            face.material_index = nacelle._mi(m[band])
            face.smooth = True
    for row in (vertices[0], list(reversed(vertices[-1]))):
        face = nacelle.bm.faces.new(row)
        face.material_index = nacelle._mi(m['DarkMetal'])
    # y decreases on the outer shell. The ring goes +X to +Z, so those faces point out.
    bmesh.ops.recalc_face_normals(nacelle.bm, faces=list(nacelle.bm.faces))

    # Nozzle leaves and actuator rods seated against the outer shell.
    def nozzle_point(row, angle, extra):
        y, x, z, width, height = layout[row][:5]
        return (x + (width + extra) * math.cos(angle), y,
                z + (height + extra) * math.sin(angle))

    for i in range(12):
        a = math.tau * (i + .58) / 12
        petal = []
        for row, relief, half_angle in [(22, .009, .043), (23, .029, .111),
                                         (24, .027, .127), (25, .023, .123),
                                         (26, .009, .104)]:
            left = nozzle_point(row, a - half_angle, .000)
            right = nozzle_point(row, a + half_angle, .000)
            ridge = nozzle_point(row, a, relief)
            petal.append([left, ridge, right, nozzle_point(row, a, -.015)])
        nacelle.skin(petal, m['Metal'], smooth=False)
        if i % 2 == 0:
            nacelle.beam(nozzle_point(20, a, .009), nozzle_point(22, a, .020), .023,
                         m['DarkMetal'], 8)

    # Inlet splitter, ramp relief and outboard boundary-layer vents.
    nacelle.box((.073, .95, .89), (1.12, 2.59, -.12), m['Paint2'],
                rot=(.10, -.03, -.047), bevel=.026)
    vent_front, vent_back = Vector(rings[8][2]), Vector(rings[9][2])
    for fraction in (.13, .33, .53, .73, .93):
        centre = vent_front.lerp(vent_back, fraction)
        nacelle.sphere(1, centre, m['DarkMetal'], (.058, .031, .018),
                       rot=(0, .54, 0), segments=8, rings=5)
    for side in (1, -1):
        body.add(nacelle, scale=(side, 1, 1))

    flame = fp.Builder()
    for x in (-1.94, 1.94):
        flame.lathe([(.41, -.03), (.48, .06), (.46, .16), (.34, .28), (.028, .38)],
                    m['GlowHeat'], (x, -8.11, -.049), (math.pi / 2, 0, 0), segments=32)
    return flame


def foil(chord, thickness, fraction):
    return 5 * thickness * chord * (.2969 * math.sqrt(fraction) - .126 * fraction
                                    - .3516 * fraction ** 2 + .2843 * fraction ** 3
                                    - .1036 * fraction ** 4)


def cut_surface(builder, rows, limits, point, m, tip):
    """Skin a chordwise portion of an airfoil, with separate capped hinge faces."""
    samples = [.5 * (1 - math.cos(math.pi * i / 8)) for i in range(9)]
    rings = []
    for span, lead, centre, chord, thickness in rows:
        front, back = limits(span, lead, chord)
        band = [(front + t * (back - front), 1) for t in samples]
        band += [(front + t * (back - front), -1) for t in reversed(samples)]
        rings.append([point(span, y, centre + side * foil(chord, thickness,
                            max(0, min(1, (lead - y) / chord)))) for y, side in band])
    builder.skin(rings, m['Paint'])
    paint2 = builder._mi(m['Paint2'])
    for face in builder.bm.faces:
        if tip(face.calc_center_median()):
            face.material_index = paint2


def upper_wing_point(span, fraction, sign, offset=0):
    lead, z, chord, thickness = section(OUTER, span)
    return (sign * span, lead - chord * fraction,
            z + foil(chord, thickness, fraction) + offset)


def hinge_axis(start, end, coordinate):
    delta = Vector(end) - Vector(start)
    return delta if delta[coordinate] > 0 else -delta


def swing_wing(root, sign, label, m):
    def point(span, y, z):
        return (sign * span, y, z)

    def hinge(span):
        return -2.24 - .326 * (span - 4.10)

    def fixed_limits(span, lead, chord):
        return lead, max(lead - chord, hinge(span) + .021) if 4.10 <= span <= 8.02 else lead - chord

    fixed = fp.Builder()
    cut_surface(fixed, OUTER, fixed_limits, point, m, lambda p: abs(p.x) >= 8.145)
    for fraction in (.24, .53):
        bead(fixed, [upper_wing_point(x, fraction, sign, .004)
                     for x in (4.23, 4.42, 4.99, 5.58, 6.24, 6.89, 7.48, 7.89, 8.02, 8.15)],
             .008, m['Seam'])
    for span in (4.68, 6.15, 7.65):
        bead(fixed, [upper_wing_point(span, f, sign, .004)
                     for f in (.24, .31, .38, .45, .53)], .008, m['Seam'], reference=(1, 0, 0))
    tip = upper_wing_point(8.415, .26, sign, .002)
    fixed.sphere(1, tip, m['DarkMetal'], (.060, .141, .030), segments=16, rings=9)
    fixed.sphere(1, (tip[0] + sign * .014, tip[1] + .012, tip[2] + .022),
                 m['GlowGreen' if sign > 0 else 'GlowRed'], (.036, .100, .020),
                 segments=12, rings=7)
    hardpoints = []
    for span, station in ((4.76, 3 if sign > 0 else 2), (6.49, 4 if sign > 0 else 1)):
        lead, z, chord, thickness = section(OUTER, span)
        y = lead - chord * .42
        bottom = z - foil(chord, thickness, .42)
        profile = [(y - .58, bottom + .068), (y + .58, bottom + .068),
                   (y + .51, bottom - .12), (y + .32, bottom - .23),
                   (y - .49, bottom - .23), (y - .64, bottom - .12)]
        fixed.prism(profile, .135, m['Paint'], (sign * span, 0, 0),
                    rot=(math.pi / 2, 0, math.pi / 2), bevel=.016)
        fixed.box((.155, .76, .071), (sign * span, y - .08, bottom - .24),
                  m['DarkMetal'], bevel=.020)
        hardpoints.append((station, (sign * span, y - .07, bottom - .283)))

    joint = (sign * 3.40, -.24, .19)
    wing = fp.node('Wing' + label, fixed, pivot=joint, parent=root)
    for name, start, end in [('Flap', 4.132, 6.02), ('Aileron', 6.064, 7.995)]:
        moving = fp.Builder()
        cut_surface(moving, slice_stations(OUTER, start, end),
                    lambda x, lead, chord: (hinge(x) - .021, lead - chord), point, m,
                    lambda p: False)
        first = (sign * start, hinge(start), section(OUTER, start)[1])
        last = (sign * end, hinge(end), section(OUTER, end)[1])
        fp.node(name + label, moving, pivot=first, axis=hinge_axis(first, last, 0), parent=wing)
    for station, coords in hardpoints:
        fp.empty('Hardpoint_' + str(station), coords, parent=wing)
    fp.empty('Trail_' + label, (sign * 8.50, -3.72, .367), parent=wing)


def gloves(body, m):
    glove = [
        (1.19, 2.93, .14, 6.47, .217), (1.60, 2.92, .18, 6.34, .177),
        (2.01, 2.74, .23, 6.07, .136), (2.40, 2.45, .27, 5.71, .106),
        (2.83, 2.00, .29, 5.28, .087), (3.21, 1.54, .30, 4.69, .073),
        (3.47, 1.20, .30, 4.21, .065), (3.74, .91, .299, 3.73, .053),
        (3.89, .71, .278, 3.36, .047), (3.96, .62, .258, 3.04, .043),
    ]
    body.wing(glove, m['Paint'], n=10, mirror=True)
    for sign in (-1, 1):
        for y, x, z in [(.88, 2.50, .54), (-.30, 3.27, .48)]:
            body.sphere(1, (sign * x, y, z), m['Paint'], (.34, .47, .101),
                        rot=(0, sign * .16, sign * -.42), segments=12, rings=6)
        for frac in (.34, .62):
            seam = []
            for s, lead, z, chord, thick in glove[2:-2]:
                seam.append((sign * s, lead - frac * chord, z + foil(chord, thick, frac) + .003))
            bead(body, seam, .009, m['Seam'])


def empennage(body, sign, label, m):
    def point(height, y, width):
        return (sign * (1.98 + .195 * (height - .44) + width), y, height)

    def hinge(height):
        return -7.13 - .157 * (height - .91)

    def fixed_limits(height, lead, chord):
        back = max(lead - chord, hinge(height) + .024) if .91 <= height <= 2.88 else lead - chord
        return lead, back

    fixed = fp.Builder()
    cut_surface(fixed, TAIL, fixed_limits, point, m, lambda p: p.z > 2.69)
    for side in (-1, 1):
        seam = [point(z, lead - chord * .33, side * (foil(chord, t, .33) + .003))
                for z, lead, _, chord, t in TAIL[1:-4]]
        bead(fixed, seam, .008, m['Seam'])
    body.add(fixed)
    rudder = fp.Builder()
    start, end = .945, 2.85
    cut_surface(rudder, slice_stations(TAIL, start, end),
                lambda z, lead, chord: (hinge(z) - .024, lead - chord), point, m,
                lambda p: p.z > 2.68)
    first, last = point(start, hinge(start), 0), point(end, hinge(end), 0)
    rudder_node = ('Rudder' + label, rudder, first, hinge_axis(first, last, 2))

    tailplane = [
        (2.20, -5.72, -.20, 2.94, .095), (2.52, -5.85, -.19, 2.85, .087),
        (2.78, -5.99, -.184, 2.72, .083), (3.18, -6.19, -.170, 2.57, .077),
        (3.74, -6.47, -.148, 2.32, .073), (4.27, -6.75, -.133, 2.11, .074),
        (4.66, -6.96, -.121, 1.93, .073), (4.86, -7.11, -.118, 1.77, .071),
        (5.01, -7.32, -.116, 1.44, .071), (5.08, -7.49, -.114, 1.13, .070),
    ]
    right = fp.Builder().wing(tailplane, m['Paint'], n=10)
    navy = right._mi(m['Paint2'])
    for face in right.bm.faces:
        if face.calc_center_median().x > 4.64:
            face.material_index = navy
    for frac in (.31, .68):
        bead(right, [(s, ye - c * frac, z + foil(c, t, frac) + .004)
                     for s, ye, z, c, t in tailplane[2:-2]], .007, m['Seam'])
    first = (sign * 2.32, -6.68, -.196)
    last = (sign * 4.95, -7.84, -.117)
    elevator = fp.Builder().add(right, scale=(sign, 1, 1))
    return rudder_node, ('Elevator' + label, elevator, first, hinge_axis(first, last, 0))


def wheel(gear, loc, radius, width, m):
    axis = (0, math.pi / 2, 0)
    profile = [(.62, -.91), (.83, -1), (.94, -.85), (.985, -.62),
               (1, -.37), (1, .37), (.985, .62), (.94, .85), (.83, 1), (.62, .91)]
    gear.lathe([(radius * r, width * w) for r, w in profile], m['Rubber'], loc, axis, segments=16)
    for sign in (-1, 1):
        hub = (loc[0] + sign * width * .91, loc[1], loc[2])
        gear.lathe([(radius * r, sign * width * w) for r, w in
                    [(.621, -.09), (.594, .09), (.549, .12), (.446, .035), (.222, .061)]],
                   m['Metal'], hub, axis, segments=10)
        for i in (range(5) if sign > 0 else ()):
            angle = i * math.tau / 5
            x = hub[0] + sign * width * .092
            gear.cylinder(.014, .017, (x, hub[1] + radius * .355 * math.cos(angle),
                                       hub[2] + radius * .355 * math.sin(angle)),
                          m['DarkMetal'], axis, segments=5)


def landing_gear(top, axle, main, m):
    gear = fp.Builder()
    attach, centre = Vector(top), Vector(axle)
    knee = centre + Vector((-.07 if main else 0, .16 if main else -.12, .45))
    collar = attach.lerp(knee, .62)
    gear.beam(attach, collar, .108 if main else .083, m['DarkMetal'], 16, radius2=.096 if main else .077)
    gear.beam(collar.lerp(attach, .09), knee, .062, m['Metal'], 14)
    gear.beam(knee, centre, .061, m['Metal'], 12)
    drag = attach + Vector((-.17 if main else 0, .44 if main else -.44, .021))
    link = drag.lerp(knee, .56) + Vector((-.056, 0, .035))
    gear.beam(drag, link, .053, m['Metal'], 10)
    gear.beam(link, knee, .047, m['DarkMetal'], 10)
    gear.sphere(.068, link, m['Metal'], segments=8, rings=5)
    gear.beam(collar + Vector((-.092, 0, .09)), knee + Vector((-.08, -.14, .10)),
              .044, m['Metal'], 9)
    bead(gear, [attach + Vector((.074, .02, -.05)), collar + Vector((.10, -.03, .06)),
                knee + Vector((.08, -.103, .02)), centre + Vector((.08, -.06, .075))],
         .016, m['Rubber'], reference=(1, 0, 0))
    x, y, z = axle
    radius, width = (.44, .154) if main else (.325, .093)
    offsets = (0,) if main else (-.137, .137)
    reach = .18 if main else .257
    gear.beam((x - reach, y, z), (x + reach, y, z), .049, m['Metal'], 12)
    for offset in offsets:
        wheel(gear, (x + offset, y, z), radius, width, m)
    if not main:
        gear.beam(attach + Vector((0, .04, .006)), attach + Vector((0, .64, -.44)),
                  .034, m['Metal'], 10, radius2=.024)
        gear.beam(attach + Vector((0, .62, -.43)), attach + Vector((0, .77, -.52)),
                  .042, m['DarkMetal'], 10)

    # The door and its actuator follow the deployed strut.
    for sign in ((1,) if main else (-1, 1)):
        shift = .27 if main else sign * .225
        door = attach + Vector((shift, .042, -.29 if main else -.24))
        outline = [(-.49, -.16), (-.39, -.32), (.27, -.34), (.54, -.18),
                   (.52, .19), (.39, .29), (-.38, .31)]
        scale = 1 if main else .79
        gear.prism([(a * scale, b * scale) for a, b in outline], .052 if main else .039,
                   m['Paint'], door, rot=(math.pi / 2, sign * .22, math.pi / 2), bevel=.016)
        gear.beam(attach + Vector((0, -.24, -.015)), door + Vector((-.024 * sign, -.16, -.08)),
                  .028, m['Metal'], 9)
    return gear


def plane_swing():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal, emit, alpha)
         for name, color, rough, metal, emit, alpha in [
             ('Paint', '#87949c', .42, .23, 0, 1),
             ('Paint2', '#2b3b54', .37, .23, 0, 1),
             ('Glass', '#799faf', .17, .08, 0, .35),
             ('Metal', '#a3a5a3', .36, .70, 0, 1),
             ('DarkMetal', '#252c32', .48, .34, 0, 1),
             ('Rubber', '#222427', .82, 0, 0, 1),
             ('GlowRed', '#ff5944', .27, .08, .8, 1),
             ('GlowGreen', '#64dfad', .27, .08, .8, 1),
             ('GlowHeat', '#ff823b', .32, 0, 3.0, 1),
             ('Seam', '#606e77', .56, .20, 0, 1),
         ]}
    body = fuselage(m)
    canopy = cockpit(body, m)
    afterburner = engine(body, m)
    gloves(body, m)
    # Low-profile spine antenna and two canted ventral stability strakes.
    body.fin([(.91, -.91, .52, .15), (1.02, -1.04, .34, .13), (1.15, -1.17, .15, .11)],
             m['Paint2'], n=7)
    for sign in (-1, 1):
        fin = fp.Builder().fin([(-.03, -7.30, .58, .085), (.18, -7.03, .92, .097),
                                (.61, -6.27, 1.78, .103)], x=2.08, cant=-.30, n=10)
        body.add(fin, offset=(0, 0, -1.04), scale=(sign, 1, 1))

    sides = [(-1, 'L'), (1, 'R')]
    tail_nodes = [part for sign, label in sides for part in empennage(body, sign, label, m)]
    root = fp.node('Body', body)
    fp.node('Canopy', canopy, pivot=(0, 1.87, .734), axis=(1, 0, 0), parent=root)
    fp.node('Afterburner', afterburner, parent=root)
    for sign, label in sides:
        swing_wing(root, sign, label, m)
    for name, builder, pivot, axis in tail_nodes:
        fp.node(name, builder, pivot=pivot, axis=axis, parent=root)

    front = (0, 4.79, -.535)
    fp.node('GearF', landing_gear(front, (0, 4.93, -1.715), False, m),
            pivot=front, axis=(1, 0, 0), parent=root)
    main = (1.66, -1.54, -.80)
    gear = landing_gear(main, (2.19, -1.72, -1.60), True, m)
    fp.node('GearR', gear, pivot=main, axis=(1, 0, 0), parent=root)
    fp.node('GearL', fp.Builder().add(gear, scale=(-1, 1, 1)),
            pivot=(-main[0], main[1], main[2]), axis=(1, 0, 0), parent=root)
    for name, loc in [('Gun_1', (.705, 6.160, -.225)),
                      ('Cam_cockpit', (0, 5.02, 1.10)),
                      ('Exhaust_1', (-1.94, -9.02, -.043)),
                      ('Exhaust_2', (1.94, -9.02, -.043))]:
        fp.empty(name, loc, parent=root)
    fp.finish('plane_swing')


if __name__ == '__main__':
    plane_swing()
