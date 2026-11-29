"""Original twin-engine air-superiority fighter for Packet Squadron."""
import math
import os
import sys

import bmesh
from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


# Y, half-width, half-height, centre Z, section exponent.
HULL = [
    (-8.84, .05, .047, -.04, 2), (-8.72, .21, .126, -.044, 2),
    (-8.43, .40, .215, -.067, 2.3), (-8.03, .61, .304, -.089, 2.5),
    (-7.46, .78, .435, -.111, 2.6), (-6.75, .92, .556, -.125, 2.7),
    (-5.89, 1.10, .646, -.118, 2.7), (-4.95, 1.30, .705, -.087, 2.7),
    (-3.90, 1.52, .745, -.044, 2.7), (-2.85, 1.74, .783, -.004, 2.7),
    (-1.84, 1.79, .828, .021, 2.7), (-.94, 1.69, .856, .047, 2.55),
    (-.21, 1.52, .867, .063, 2.4), (.34, 1.35, .856, .064, 2.3),
    (.58, 1.25, .834, .064, 2.22), (.82, 1.16, .805, .055, 2.16),
    (1.07, 1.087, .772, .052, 2.11), (1.37, 1.044, .743, .051, 2.05),
    (1.70, 1.025, .718, .045, 2), (2.13, 1.008, .694, .034, 2),
    (2.58, .993, .665, .018, 2), (3.00, .973, .645, .008, 2),
    (3.46, .948, .620, -.008, 2), (3.91, .921, .588, -.027, 2),
    (4.35, .875, .550, -.045, 2), (4.75, .818, .504, -.065, 2),
    (5.12, .760, .456, -.084, 2), (5.47, .701, .411, -.107, 2),
    (5.76, .647, .369, -.131, 2), (6.02, .604, .335, -.150, 2),
    (6.40, .545, .296, -.170, 2), (6.84, .476, .255, -.192, 2),
    (7.29, .400, .207, -.214, 2), (7.68, .334, .166, -.234, 2),
    (7.79, .314, .156, -.239, 2), (8.18, .246, .120, -.258, 2),
    (8.62, .157, .079, -.282, 2), (8.98, .083, .048, -.299, 2),
    (9.21, .033, .026, -.309, 2), (9.24, .023, .021, -.311, 2),
]

# Added crown height over the shared fuselage rail, rear to front.
CROWN = [
    (.34, 0), (.58, .055), (.82, .157), (1.07, .288), (1.37, .440),
    (1.70, .582), (2.13, .704), (2.58, .785), (3.00, .810),
    (3.46, .783), (3.91, .704), (4.35, .581), (4.75, .438),
    (5.12, .298), (5.47, .167), (5.76, .070), (6.02, 0),
]

# Y, centre X, half-width, half-height, centre Z, squareness, inlet rake.
NACELLE = [
    (-8.10, 1.47, .818, .818, -.255, 2, 0),
    (-7.92, 1.47, .893, .878, -.253, 2, 0),
    (-7.13, 1.49, .962, .948, -.235, 2.12, 0),
    (-6.42, 1.50, .995, .970, -.226, 2.24, 0),
    (-4.69, 1.54, 1.044, 1.011, -.217, 2.58, 0),
    (-2.64, 1.60, 1.055, 1.050, -.229, 3.0, 0),
    (-1.56, 1.64, 1.019, 1.043, -.245, 3.25, 0),
    (-.52, 1.69, .937, .990, -.266, 3.60, .01),
    (.35, 1.74, .848, .913, -.276, 4.10, .032),
    (1.11, 1.77, .777, .835, -.283, 4.95, .073),
    (1.74, 1.775, .750, .776, -.282, 5.9, .121),
    (2.25, 1.771, .748, .740, -.278, 7.0, .208),
    (2.57, 1.768, .738, .716, -.273, 7.8, .266),
    (2.63, 1.768, .715, .692, -.273, 7.8, .268),
    (2.625, 1.768, .663, .636, -.273, 7.8, .268),
    (2.55, 1.768, .629, .598, -.272, 7.5, .260),
    (2.31, 1.767, .616, .567, -.265, 7.0, .195),
    (1.92, 1.751, .596, .529, -.251, 5.8, .115),
    (1.53, 1.727, .565, .472, -.233, 4.5, .055),
    (1.38, 1.719, .534, .429, -.224, 4.0, 0),
]

JET_X, JET_Z = 1.47, -.255

# Span, leading Y, centre Z (centre X offset for a fin), chord, thickness ratio.
WING = [
    (1.20, 2.05, .20, 7.74, .112), (1.57, 1.86, .22, 7.53, .107),
    (1.95, 1.61, .27, 7.23, .102), (2.31, 1.30, .33, 6.86, .097),
    (2.58, .95, .383, 6.47, .090), (2.78, .74, .40, 6.21, .086),
    (3.15, .39, .432, 5.87, .081), (3.78, -.15, .486, 5.58, .076),
    (4.45, -.70, .544, 5.05, .071), (5.14, -1.27, .604, 4.41, .067),
    (5.76, -1.78, .657, 3.83, .064), (6.28, -2.21, .702, 3.31, .062),
    (6.61, -2.50, .731, 2.94, .062), (6.80, -2.69, .748, 2.68, .066),
    (6.93, -2.86, .764, 2.39, .068), (7.00, -3.04, .776, 2.12, .066),
]

TAIL = [
    (1.45, -5.48, .06, 3.20, .112), (1.89, -5.53, .065, 3.28, .108),
    (2.35, -5.84, .07, 3.18, .094), (2.85, -6.23, .086, 2.89, .084),
    (3.42, -6.68, .118, 2.57, .077), (3.98, -7.13, .152, 2.24, .070),
    (4.44, -7.49, .182, 1.94, .069), (4.72, -7.74, .195, 1.71, .068),
    (4.83, -7.92, .203, 1.49, .067),
]

FIN_X = 1.86
FIN = [
    (.37, -3.91, 0, 4.65, .089), (.54, -4.15, .034, 4.47, .090),
    (.74, -4.57, .074, 4.11, .085), (.90, -4.92, .106, 3.78, .082),
    (1.16, -5.26, .158, 3.48, .077), (1.48, -5.61, .222, 3.18, .073),
    (1.80, -5.97, .286, 2.87, .069), (2.08, -6.30, .342, 2.58, .068),
    (2.30, -6.57, .386, 2.34, .067), (2.47, -6.78, .420, 2.14, .066),
    (2.57, -6.98, .440, 1.89, .065), (2.60, -7.20, .446, 1.59, .064),
]


def sample(rows, value):
    if value <= rows[0][0]:
        return rows[0][1:]
    for a, b in zip(rows, rows[1:]):
        if value <= b[0]:
            t = (value - a[0]) / (b[0] - a[0])
            return tuple(x + (y - x) * t for x, y in zip(a[1:], b[1:]))
    return rows[-1][1:]


def signed_power(v, exponent):
    return math.copysign(abs(v) ** exponent, v)


def hull_point(row, angle):
    y, width, height, z, power = row
    e = 2 / power
    return (width * signed_power(math.cos(angle), e), y,
            z + height * signed_power(math.sin(angle), e))


def bead(builder, points, radius, material, sides=6, loop=False):
    path = [Vector(point) for point in points]
    rings = []
    for i, p in enumerate(path):
        before = path[-2] if loop and i == 0 else path[max(i - 1, 0)]
        after = path[1] if loop and i == len(path) - 1 else path[min(i + 1, len(path) - 1)]
        direction = (after - before).normalized()
        guide = Vector((0, 0, 1)) if abs(direction.z) < .9 else Vector((0, 1, 0))
        normal = direction.cross(guide).normalized()
        binormal = direction.cross(normal)
        rings.append([p + radius * (normal * math.cos(math.tau * k / sides)
                                   + binormal * math.sin(math.tau * k / sides))
                      for k in range(sides)])
    builder.skin(rings, material, caps=not loop)


def outward(builder, axis):
    faces = list(builder.bm.faces)
    builder.bm.normal_update()
    if sum(face.normal.dot(axis) for face in faces) < 0:
        bmesh.ops.reverse_faces(builder.bm, faces=faces)


def fuselage(m):
    body = fp.Builder().loft(HULL, m['Paint'], segments=36)
    stripe = body._mi(m['Paint2'])
    upper = body._mi(m['PanelGrey'])
    tub = body._mi(m['DarkMetal'])
    rear, front = CROWN[0][0], CROWN[-1][0]
    # The crown occupies sectors 6 through 12 of each 36-vertex loft ring.
    # Lower those vertices inside the rails to create a real cockpit well.
    for face in body.bm.faces:
        p = face.calc_center_median()
        width, height, z, power = sample(HULL, p.y)
        is_crown = p.z > z + height * .855
        if 7.68 < p.y < 7.79:
            face.material_index = stripe
        elif p.y > 7.79 or (p.y < rear and p.z > z + height * .68):
            face.material_index = upper
        elif rear < p.y < front and is_crown and abs(p.x) < width * .5 ** (2 / power):
            face.material_index = tub
    for vertex in body.bm.verts:
        x, y, z = vertex.co
        if rear + .001 < y < front - .001:
            width, height, centre, power = sample(HULL, y)
            rail = width * .5 ** (2 / power)
            if z > centre and abs(x) < rail - .001:
                depth = min(1, (y - rear) / .85, (front - y) / .89)
                vertex.co.z -= .68 * depth * (1 - (x / rail) ** 2) ** .63
    body.beam((0, 9.205, -.309), (0, 9.45, -.318), .033, m['Metal'], 16, radius2=.019)
    body.beam((0, 9.425, -.317), (0, 9.75, -.329), .019, m['DarkMetal'], 12, radius2=.004)
    return body


def cockpit(body, m):
    glass = fp.Builder()
    rings = []
    for y, rise in CROWN:
        row = (y, *sample(HULL, y))
        ring = []
        for k in range(13):
            # Subdivide a loft chord so the canopy closes on the same edge.
            angle0 = math.pi / 3 + math.tau * (k // 2) / 36
            angle1 = angle0 + math.tau * (k % 2) / 36
            x0, _, z0 = hull_point(row, angle0)
            x1, _, z1 = hull_point(row, angle1)
            x, z = (x0 + x1) / 2, (z0 + z1) / 2
            ring.append((x, y, z + rise * math.sin(math.pi * k / 12)))
        rings.append(ring)
    glass.skin(rings, m['Glass'], caps=False, closed=False)
    outward(glass, Vector((0, 0, 1)))
    for side in (0, -1):
        rail = [ring[side] for ring in rings]
        bead(glass, rail, .034, m['DarkMetal'])
    for i, radius in ((0, .033), (12, .041), (16, .025)):
        bead(glass, [(x, y, z + .007) for x, y, z in rings[i]], radius, m['PanelGrey'])

    seat, suit, helmet = m['DarkMetal'], m['PanelGrey'], m['Metal']
    body.box((.65, 1.40, .28), (0, 2.94, .102), seat, bevel=.039)
    body.box((.57, .78, .14), (0, 2.72, .29), seat, bevel=.044)
    body.box((.51, .21, .77), (0, 2.44, .63), seat, rot=(.19, 0, 0), bevel=.058)
    body.box((.25, .23, .24), (0, 2.39, 1.075), seat, bevel=.046)
    body.sphere(1, (0, 2.71, .666), suit, (.224, .171, .328),
                rot=(.15, 0, 0), segments=16, rings=9)
    for sign in (-1, 1):
        body.sphere(1, (sign * .119, 2.99, .42), suit, (.114, .31, .12), segments=12, rings=7)
        shoulder, elbow, hand = (sign * .193, 2.70, .78), (sign * .228, 2.88, .51), (sign * .135, 3.08, .56)
        body.beam(shoulder, elbow, .083, suit, 12, radius2=.069)
        body.beam(elbow, hand, .070, suit, 12, radius2=.049)
        body.sphere(.052, hand, seat, segments=8, rings=5)
        bead(body, [(sign * .127, 2.65, .915), (sign * .112, 2.83, .816),
                    (sign * .090, 2.873, .63), (sign * .078, 2.841, .47)], .019, helmet)
        body.box((.10, .62, .092), (sign * .346, 3.14, .45), seat, bevel=.026)
        body.box((.086, .46, .18), (sign * .346, 3.11, .34), seat, bevel=.015)
    body.beam((0, 2.73, .89), (0, 2.76, 1.06), .087, suit, 12)
    body.sphere(1, (0, 2.76, 1.073), helmet, (.160, .176, .195), segments=22, rings=12)
    body.sphere(1, (0, 2.868, 1.090), seat, (.145, .092, .087), segments=18, rings=9)
    body.sphere(1, (0, 2.885, 1.008), seat, (.091, .075, .059), segments=12, rings=7)
    body.box((.70, .40, .29), (0, 3.76, .58), seat, rot=(-.16, 0, 0), bevel=.072)
    body.box((.41, .33, .36), (0, 3.63, .27), seat, bevel=.039)
    for x in (-.195, 0, .195):
        body.box((.150, .031, .116), (x, 3.561, .594), helmet, rot=(-.16, 0, 0), bevel=.012)
        body.screen(.123, .090, (x, 3.542, .597), seat, rot=(-.16, 0, 0))
    body.beam((0, 3.18, .29), (0, 3.14, .53), .024, seat, 10)
    body.box((.12, .063, .051), (0, 3.14, .529), seat, bevel=.018)
    return glass


def duct_ring(row, count):
    y, x, width, height, z, power, rake = row
    ring = []
    for k in range(count):
        angle = math.tau * k / count
        u = signed_power(math.cos(angle), 2 / power)
        v = signed_power(math.sin(angle), 2 / power)
        ring.append((x + width * u, y + rake * (.76 * v - .4 * u), z + height * v))
    return ring


def engine_duct(m):
    count = 36
    rings = [duct_ring(row, count) for row in NACELLE]
    duct = fp.Builder()
    # The outer shell rolls over the lip into a continuous recessed throat.
    slots = {name: duct._mi(m[name]) for name in ('Paint', 'PanelGrey', 'Metal', 'DarkMetal')}
    vertices = [[duct.bm.verts.new(p) for p in ring] for ring in rings]
    for j, (a, b) in enumerate(zip(vertices, vertices[1:])):
        for k in range(count):
            next_k = (k + 1) % count
            face = duct.bm.faces.new((a[k], a[next_k], b[next_k], b[k]))
            material = 'Paint'
            if j >= len(rings) - 5:
                material = 'DarkMetal'
            elif j >= len(rings) - 7:
                material = 'Metal'
            elif 3 <= k < 11:
                material = 'PanelGrey'
            face.material_index = slots[material]
            face.smooth = True
    for ring in (vertices[0], vertices[-1]):
        duct.bm.faces.new(ring).material_index = slots['DarkMetal']
    bmesh.ops.recalc_face_normals(duct.bm, faces=list(duct.bm.faces))
    # Engine face is recessed behind the lip.
    duct.cylinder(.334, .064, (1.729, 1.425, -.225), m['DarkMetal'],
                  rot=(-math.pi / 2, 0, 0), segments=32)
    duct.beam((1.729, 1.44, -.225), (1.729, 1.56, -.225), .089, m['Metal'], 22, radius2=.036)
    for i in range(18):
        angle = math.tau * i / 18
        blade = []
        for r, sweep in ((.077, -.06), (.327, .17), (.329, .288), (.075, .25)):
            a = angle + sweep
            blade.append((1.729 + r * math.cos(a), 1.474 + .07 * (.33 - r), -.225 + r * math.sin(a)))
        duct.skin([blade, [(x, 1.444, z) for x, _, z in blade]], m['PanelGrey'], smooth=False)
    return duct


def round_ring(y, radius, count=40):
    return [(JET_X + radius * math.cos(math.tau * k / count), y,
             JET_Z + radius * math.sin(math.tau * k / count)) for k in range(count)]


def exhaust(m):
    jet = fp.Builder()
    profile = [(-7.98, .820), (-8.23, .844), (-8.44, .825), (-8.99, .776),
               (-9.62, .703), (-9.72, .689), (-9.75, .661), (-9.70, .630),
               (-9.18, .609), (-8.82, .595), (-8.49, .574)]
    jet.skin([round_ring(y, r) for y, r in profile], m['PanelGrey'])
    soot = jet._mi(m['DarkMetal'])
    lip = jet._mi(m['Metal'])
    for face in jet.bm.faces:
        p = face.calc_center_median()
        if p.y < -9.70 or math.hypot(p.x - JET_X, p.z - JET_Z) < .657:
            face.material_index = soot
        elif p.y < -9.62 or -8.27 < p.y < -8.08:
            face.material_index = lip

    # Titanium leaves sit proud of the dark hinge collar and end flush with the lip.
    for i in range(16):
        angle = math.tau * i / 16
        arc = math.tau / 16
        leaves = []
        for y, r, width in [(-8.27, .840, .27), (-8.40, .852, .43), (-8.99, .802, .46),
                             (-9.57, .729, .43), (-9.70, .692, .38)]:
            leaf = []
            for u in (-1, 0, 1):
                a = angle + arc * (u * width + .035 * (-y - 8.27))
                height = r - .016 * abs(u) ** 2
                leaf.append((JET_X + height * math.cos(a), y, JET_Z + height * math.sin(a)))
            leaves.append(leaf)
        panel = fp.Builder().skin(leaves, m['Metal'], caps=False, closed=False)
        outward(panel, Vector((math.cos(angle), 0, math.sin(angle))))
        jet.add(panel)
    jet.cylinder(.425, .048, (JET_X, -8.51, JET_Z), m['PanelGrey'],
                 rot=(math.pi / 2, 0, 0), segments=32)
    jet.beam((JET_X, -8.50, JET_Z), (JET_X, -8.69, JET_Z), .133, m['Metal'], 24, radius2=.065)
    for i in range(12):
        a = math.tau * i / 12
        jet.beam((JET_X + .123 * math.cos(a), -8.558, JET_Z + .123 * math.sin(a)),
                 (JET_X + .405 * math.cos(a + .11), -8.532, JET_Z + .405 * math.sin(a + .11)),
                 .025, m['DarkMetal'], 8, radius2=.018)
    return jet


def afterburners(m):
    flame = fp.Builder()
    for sign in (-1, 1):
        profile = [(-9.52, .44), (-9.86, .61), (-10.22, .55), (-10.80, .43),
                   (-11.50, .285), (-12.13, .128), (-12.65, 0)]
        flame.skin([[(sign * x, yy, z) for x, yy, z in round_ring(y, r, 32)]
                    for y, r in profile], m['GlowJet'])
    return flame


def thickness(chord, ratio, fraction):
    f = min(1, max(0, fraction))
    return 5 * ratio * chord * (.2969 * math.sqrt(f) - .1260 * f - .3516 * f ** 2
                                + .2843 * f ** 3 - .1036 * f ** 4)


def foil_point(span, y, height, centre, vertical):
    if vertical:
        return (FIN_X + centre + height, y, span)
    return (span, y, centre + height)


def cut_foil(profile, spans, edges, m, vertical=False):
    """Use the same parent airfoil on both sides of each hinge cut."""
    rings = []
    steps = [.5 * (1 - math.cos(math.pi * i / 6)) for i in range(7)]
    for span in spans:
        le, centre, chord, ratio = sample(profile, span)
        fore, aft = edges(span, le, le - chord)
        ring = []
        for side, fractions in ((1, steps), (-1, reversed(steps))):
            for f in fractions:
                y = fore + (aft - fore) * f
                h = side * thickness(chord, ratio, (le - y) / chord)
                ring.append(foil_point(span, y, h, centre, vertical))
        rings.append(ring)
    part = fp.Builder().skin(rings, m['Paint'])
    accent = part._mi(m['Paint2'])
    grey = part._mi(m['PanelGrey'])
    for face in part.bm.faces:
        p = face.calc_center_median()
        span = p.z if vertical else p.x
        le, centre, chord, _ = sample(profile, span)
        if span >= (2.30 if vertical else 6.61):
            face.material_index = accent
        elif vertical or (p.z > centre and p.y > le - .32 * chord):
            face.material_index = grey
    return part


def hinge_point(profile, span, y, vertical):
    centre = sample(profile, span)[1]
    return Vector(foil_point(span, y, 0, centre, vertical))


def spans_between(profile, start, end):
    return [start, *[s[0] for s in profile if start < s[0] < end], end]


def hinged_parts(body, m, profile, cuts, vertical=False):
    start, end = cuts[0][1], cuts[-1][2]

    def hinge(span):
        y0, y1 = cuts[0][3], cuts[-1][4]
        return y0 + (y1 - y0) * (span - start) / (end - start)

    def fixed_edges(span, le, te):
        return le, hinge(span) + .014 if start <= span <= end else te

    spans = sorted({*(s[0] for s in profile), start - .049, start, end, end + .049})
    fixed = cut_foil(profile, spans, fixed_edges, m, vertical)
    body.add(fixed)
    body.add(fixed, scale=(-1, 1, 1))
    controls = []
    for name, a, b, y0, y1 in cuts:
        def moving_edges(span, le, te):
            return hinge(span) - .014, te

        control = cut_foil(profile, spans_between(profile, a + .018, b - .018),
                           moving_edges, m, vertical)
        pivot = hinge_point(profile, a, y0, vertical)
        axis = hinge_point(profile, b, y1, vertical) - pivot
        controls.append((name, control, pivot, axis, vertical))
    return controls


def wheel(builder, x, y, z, r, width, m):
    along_x = (0, math.pi / 2, 0)
    shape = [(.54, -.86), (.80, -1), (1, -.56),
             (1, .56), (.80, 1), (.54, .86)]
    builder.lathe([(r * a, width * b) for a, b in shape], m['Rubber'],
                  (x, y, z), along_x, segments=24)
    builder.cylinder(r * .60, width * 1.84, (x, y, z), m['DarkMetal'], along_x, segments=16)
    for sign in (-1, 1):
        face_x = x + sign * width * .92
        builder.lathe([(r * a, sign * b * width) for a, b in
                       ((.57, -.12), (.57, .12), (.45, .22), (.19, .28))],
                      m['Metal'], (face_x, y, z), along_x, segments=14)
        for i in range(5):
            a = math.tau * i / 5
            builder.cylinder(.016, .012, (face_x + sign * width * .25,
                              y + .35 * r * math.cos(a), z + .35 * r * math.sin(a)),
                             m['DarkMetal'], along_x, segments=6)


def landing_gear(top, centre, main, m):
    gear = fp.Builder()
    metal, hardware = m['Metal'], m['DarkMetal']
    x, y, z = centre
    knee = Vector((x, y + .12, z + (.53 if main else .43)))
    top = Vector(top)
    bottom = Vector((x, y, z))
    guide = top.lerp(knee, .62)
    gear.beam(top, guide, .120 if main else .091, hardware, 18, radius2=.086)
    gear.beam(top.lerp(knee, .58), knee, .064, metal, 16)
    gear.beam(knee, bottom, .073, metal, 14, radius2=.055)
    gear.beam(guide + Vector((0, -.031, .06)), guide.lerp(knee, .38), .093, metal, 16)
    anchor = top + Vector((-.25 if main else .11, -.49, -.08))
    elbow = anchor.lerp(knee, .61) + Vector((0, -.032, .025))
    gear.beam(anchor, elbow, .056, hardware, 12)
    gear.beam(elbow, knee, .042, metal, 12)
    joint = knee + Vector((0, .18, .10))
    gear.beam(guide, joint, .032, hardware, 8)
    gear.beam(joint, bottom.lerp(knee, .54), .032, hardware, 8)
    bead(gear, [top + Vector((.086, .05, 0)), guide + Vector((.081, .045, 0)),
                knee + Vector((.073, .044, -.04)), bottom + Vector((.08, .044, .17))],
         .017, m['Rubber'])

    if main:
        wheel(gear, x, y, z, .43, .139, m)
        gear.beam((x - .173, y, z), (x + .173, y, z), .056, hardware, 14)
        doors = [(top.x + .20, top.y, -1.45)]
    else:
        for sign in (-1, 1):
            wheel(gear, x + sign * .108, y, z, .34, .079, m)
        gear.beam((x - .194, y, z), (x + .194, y, z), .048, hardware, 14)
        doors = [(top.x + sign * .262, top.y - .15, -.74) for sign in (-1, 1)]

    outline = [(-.60, -.19), (-.46, -.31), (.40, -.28), (.58, -.16),
               (.59, .17), (.40, .29), (-.50, .27), (-.60, .18)]
    for dx, dy, dz in doors:
        scale = 1 if main else .79
        gear.prism([(a * scale, b * scale) for a, b in outline], .052, m['Paint'],
                   (dx, dy, dz), rot=(math.pi / 2, .13 if dx > 0 else -.13, math.pi / 2), bevel=.019)
        gear.beam((top.x, dy + .17, top.z - .08), (dx, dy + .17, dz + .12), .037, hardware, 10)
    return gear


def details(body, m):
    # Relief around skin-mounted maintenance panels, conforming to the loft.
    def access_panel(y, angle, length, angular_height, sign):
        path = []
        outline = ((-1, -.6), (-.76, -1), (0, -1), (.76, -1), (1, -.6), (1, .6),
                   (.76, 1), (0, 1), (-.76, 1), (-1, .6), (-1, -.6))
        for u, v in outline:
            yy = y + length * u / 2
            xx, _, z = hull_point((yy, *sample(HULL, yy)), angle + angular_height * v / 2)
            path.append((sign * (xx + .006), yy, z))
        bead(body, path, .012, m['PanelGrey'], 5, loop=True)

    for sign in (-1, 1):
        access_panel(5.77, -.19, .70, .55, sign)
        access_panel(4.57, -.37, .68, .32, sign)
        access_panel(2.96, .38, .71, .31, sign)
        for y in (1.70, 1.84, 1.98, 2.12, 2.26):
            row = (y, *sample(NACELLE, y))
            points = duct_ring(row, 36)
            bead(body, [(sign * (x + .004), yy, z + .006) for x, yy, z in points[4:8]],
                 .016, m['DarkMetal'], 5)
        body.box((.22, .66, .135), (sign * 1.58, .49, -1.191), m['PanelGrey'], bevel=.041)
        body.box((.142, .48, .069), (sign * 1.58, .49, -1.266), m['DarkMetal'], bevel=.021)

    body.fin([(.81, -.32, .49, .11), (.92, -.41, .33, .105),
              (1.05, -.55, .16, .09), (1.07, -.57, .10, .085)], m['PanelGrey'], n=9)
    body.sphere(1, (.839, 4.31, -.058), m['PanelGrey'], (.135, .65, .127),
                rot=(0, 0, .11), segments=16, rings=8)
    gun = fp.Builder()
    profile = [(.064, 0), (.070, .08), (.064, .295), (.057, .327),
               (.039, .327), (.038, .244), (.036, .195)]
    gun.lathe(profile, m['DarkMetal'], (.891, 4.65, -.055), (-math.pi / 2, 0, 0), segments=20)
    body.add(gun)


def flight_surfaces(body, m):
    flap_start, flap_end, wing_end = 2.78, 4.45, 6.61
    hinge0, hinge1 = -4.17, -4.77
    split = hinge0 + (hinge1 - hinge0) * (flap_end - flap_start) / (wing_end - flap_start)
    controls = hinged_parts(body, m, WING, [('Flap', flap_start, flap_end, hinge0, split),
                                             ('Aileron', flap_end, wing_end, split, hinge1)])
    controls.extend(hinged_parts(body, m, FIN, [('Rudder', .90, 2.47, -7.65, -8.27)], True))

    stabilator = fp.Builder().wing(TAIL, m['Paint'], n=9)
    accent = stabilator._mi(m['Paint2'])
    for face in stabilator.bm.faces:
        if face.calc_center_median().x > 4.44:
            face.material_index = accent
    pivot = Vector((1.73, -6.73, .063))
    controls.append(('Elevator', stabilator, pivot, Vector((1, -.34, .029)), False))

    rooted = fp.Builder()
    rooted.fin([(.43, -3.23, 1.68, .13), (.71, -3.79, 1.62, .126),
                (.89, -4.55, 1.15, .116), (.96, -5.00, .77, .103)],
               m['PanelGrey'], x=FIN_X, cant=.18, n=8)
    # Hinge fairings and store pylons are integrated with the lower wing.
    for x in (3.42, 4.87, 5.74):
        le, z, chord, ratio = sample(WING, x)
        y = le - .50 * chord
        h = z - thickness(chord, ratio, .50)
        rooted.sphere(1, (x, y - .37, h + .012), m['Paint'], (.094, .55, .10),
                      segments=12, rings=6)
    for x, y, length in ((3.42, -2.66, 1.03), (5.55, -3.41, .84)):
        le, centre, chord, ratio = sample(WING, x)
        z = centre - thickness(chord, ratio, (le - y) / chord)
        rooted.skin([[(x - .07, y + length * .42, z + .049),
                      (x - .104, y - length * .51, z + .045),
                      (x - .079, y - length * .37, z - .226),
                      (x - .060, y + length * .27, z - .226)],
                     [(x + .07, y + length * .42, z + .049),
                      (x + .104, y - length * .51, z + .045),
                      (x + .079, y - length * .37, z - .226),
                      (x + .060, y + length * .27, z - .226)]], m['PanelGrey'], smooth=False)
        rooted.box((.163, length * .74, .065), (x, y - .04, z - .235), m['DarkMetal'], bevel=.021)
    body.add(rooted)
    body.add(rooted, scale=(-1, 1, 1))

    for sign, light in ((-1, 'GlowRed'), (1, 'GlowGreen')):
        body.sphere(1, (sign * 6.98, -3.56, .796), m['DarkMetal'], (.036, .128, .030),
                    segments=12, rings=6)
        body.sphere(1, (sign * 6.997, -3.51, .803), m[light], (.031, .088, .023),
                    segments=12, rings=6)
    return controls


def plane_twin():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal, emit, alpha)
         for name, color, rough, metal, emit, alpha in [
             ('Paint', '#8c969f', .46, .18, 0, 1),
             ('PanelGrey', '#626f7d', .48, .20, 0, 1),
             ('Paint2', '#ab263e', .39, .21, 0, 1),
             ('Glass', '#759da9', .146, .05, 0, .35),
             ('Metal', '#9b9a95', .34, .72, 0, 1),
             ('DarkMetal', '#282f36', .44, .42, 0, 1),
             ('Rubber', '#1d2024', .76, 0, 0, 1),
             ('GlowRed', '#ff4056', .28, .08, 1.0, 1),
             ('GlowGreen', '#45e6aa', .28, .08, 1.0, 1),
             ('GlowJet', '#ff9857', .30, 0, 3.5, .63),
         ]}
    body = fuselage(m)
    canopy = cockpit(body, m)
    for part in (engine_duct(m), exhaust(m)):
        body.add(part)
        body.add(part, scale=(-1, 1, 1))
    controls = flight_surfaces(body, m)
    details(body, m)
    root = fp.node('Body', body)
    fp.node('Canopy', canopy, pivot=(0, .47, .848), axis=(1, 0, 0), parent=root)

    for name, part, pivot, axis, vertical in controls:
        fp.node(name + 'R', part, pivot=pivot, axis=axis, parent=root)
        mirror = fp.Builder().add(part, scale=(-1, 1, 1))
        left_axis = (-axis.x, axis.y, axis.z) if vertical else (axis.x, -axis.y, -axis.z)
        fp.node(name + 'L', mirror, pivot=(-pivot.x, pivot.y, pivot.z), axis=left_axis, parent=root)

    nose = (0, 4.68, -.43)
    main = (1.95, -1.47, -.84)
    front_gear = landing_gear(nose, (0, 4.47, -2.26), False, m)
    right_gear = landing_gear(main, (2.33, -1.69, -2.17), True, m)
    left_gear = fp.Builder().add(right_gear, scale=(-1, 1, 1))
    for name, part, top in [('GearF', front_gear, nose), ('GearR', right_gear, main),
                            ('GearL', left_gear, (-main[0], main[1], main[2]))]:
        fp.node(name, part, pivot=top, axis=(1, 0, 0), parent=root)
    fp.node('Afterburner', afterburners(m), parent=root)

    for name, loc in [
        ('Gun_1', (.891, 4.977, -.055)), ('Cam_cockpit', (0, 2.945, 1.113)),
        ('Trail_L', (-6.99, -5.133, .774)), ('Trail_R', (6.99, -5.133, .774)),
        ('Exhaust_1', (-JET_X, -9.75, JET_Z)), ('Exhaust_2', (JET_X, -9.75, JET_Z)),
        ('Hardpoint_1', (-5.55, -3.45, .249)), ('Hardpoint_2', (-3.42, -2.70, -.015)),
        ('Hardpoint_3', (3.42, -2.70, -.015)), ('Hardpoint_4', (5.55, -3.45, .249)),
        ('Hardpoint_5', (-1.58, .49, -1.303)), ('Hardpoint_6', (1.58, .49, -1.303)),
    ]:
        fp.empty(name, loc, parent=root)
    fp.finish('plane_twin')


if __name__ == '__main__':
    plane_twin()
