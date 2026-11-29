"""Original twin-engine stealth fighter for Packet Squadron, Blender 5.2."""

import math
import os
import sys

import bmesh
from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


# Fuselage stations run aft to forward. A broad chine carries the low nose
# into the inlet shoulders, then pinches between the two exhaust housings.
HULL = [
    (-8.96, .08, .052, -.07, 2.4), (-8.66, .29, .116, -.07, 2.6),
    (-8.12, .52, .225, -.085, 3.0), (-7.52, .71, .327, -.103, 3.2),
    (-6.45, .89, .405, -.125, 3.2), (-5.20, 1.09, .495, -.111, 3.2),
    (-4.06, 1.26, .569, -.090, 3.2), (-2.72, 1.40, .635, -.058, 3.1),
    (-1.42, 1.47, .680, -.055, 3.0), (-.36, 1.46, .725, -.058, 2.8),
    (.52, 1.41, .756, -.090, 2.7), (1.55, 1.36, .767, -.096, 2.8),
    (2.63, 1.27, .757, -.109, 2.8), (3.60, 1.20, .688, -.109, 2.8),
    (4.55, 1.124, .609, -.099, 2.9), (5.42, 1.035, .510, -.088, 3.0),
    (6.13, .879, .430, -.071, 3.2), (6.95, .697, .343, -.054, 3.2),
    (7.55, .543, .262, -.042, 3.1), (7.76, .483, .231, -.038, 3.0),
    (8.00, .413, .196, -.032, 3.0), (8.65, .239, .121, -.022, 2.8),
    (9.14, .104, .064, -.015, 2.6), (9.39, .035, .028, -.01, 2.4),
    (9.50, .007, .009, -.008, 2.0),
]
HULL_SIDES = 20

# Span, leading edge, centre height, chord, thickness ratio.
WING = [
    (1.08, 3.20, -.20, 8.98, .126), (1.67, 2.85, -.18, 8.52, .104),
    (2.35, 2.34, -.153, 7.82, .083), (2.68, 1.97, -.138, 7.35, .072),
    (3.35, 1.20, -.1045, 6.34, .064), (4.25, .138, -.0595, 4.96, .058),
    (5.20, -.98, -.012, 3.54, .054), (6.10, -2.02, .033, 2.08, .052),
    (6.67, -2.68, .0615, 1.20, .052), (6.75, -2.77, .0655, 1.05, .053),
    (6.89, -2.94, .0725, .77, .058), (7.00, -3.13, .078, .38, .065),
]

# Fin span is measured along the canted plane, from the embedded root.
FIN = [
    (0, -3.92, 0, 3.91, .108), (.28, -4.21, 0, 3.62, .091),
    (.56, -4.68, 0, 3.19, .080), (.90, -5.07, 0, 2.86, .072),
    (1.32, -5.52, 0, 2.54, .069), (1.80, -6.04, 0, 2.15, .065),
    (2.09, -6.35, 0, 1.92, .064), (2.34, -6.62, 0, 1.65, .065),
    (2.59, -6.89, 0, 1.43, .067), (2.73, -7.07, 0, 1.18, .070),
    (2.79, -7.22, 0, .93, .072),
]
CANT = math.radians(29)


def sample(rows, position):
    for a, b in zip(rows, rows[1:]):
        if position <= b[0]:
            blend = (position - a[0]) / (b[0] - a[0])
            return tuple(x + (y - x) * blend for x, y in zip(a[1:], b[1:]))
    return rows[-1][1:]


def hull_cross(row, index):
    y, width, height, z, power = row
    angle = math.tau * index / HULL_SIDES
    c, s = math.cos(angle), math.sin(angle)
    return (width * math.copysign(abs(c) ** (2 / power), c), y,
            z + height * math.copysign(abs(s) ** (2 / power), s))


def hull_surface(y, index):
    """Sample the actual faceted loft at a radial vertex line."""
    for a, b in zip(HULL, HULL[1:]):
        if y <= b[0]:
            blend = (y - a[0]) / (b[0] - a[0])
            pa, pb = Vector(hull_cross(a, index)), Vector(hull_cross(b, index))
            return pa.lerp(pb, blend)
    return Vector(hull_cross(HULL[-1], index))


def hull_top(y, x):
    for index in range(HULL_SIDES // 4):
        a, b = hull_surface(y, index), hull_surface(y, index + 1)
        if abs(x) >= b.x:
            return a.z + (b.z - a.z) * (a.x - abs(x)) / (a.x - b.x)
    return hull_surface(y, HULL_SIDES // 4).z


def bead(builder, points, radius, material, sides=6):
    """Small sweep for a gasket, seam, pipe or harness."""
    path = [Vector(p) for p in points]
    loop = (path[0] - path[-1]).length < 1e-6
    if loop:
        path.pop()
    rings = []
    for i, point in enumerate(path):
        prev = (i - 1) % len(path) if loop else max(0, i - 1)
        next_index = (i + 1) % len(path) if loop else min(i + 1, len(path) - 1)
        tangent = (path[next_index] - path[prev]).normalized()
        ref = Vector((0, 0, 1)) if abs(tangent.z) < .87 else Vector((1, 0, 0))
        u = tangent.cross(ref).normalized()
        v = tangent.cross(u)
        rings.append([point + radius * (u * math.cos(math.tau * k / sides)
                                       + v * math.sin(math.tau * k / sides))
                      for k in range(sides)])
    if loop:
        rings.append(rings[0])
    builder.skin(rings, material, caps=not loop)


def banded_shell(builder, rings, materials, end_materials):
    """Connect outer and return walls at shared lip vertices."""
    shell = fp.Builder()
    verts = [[shell.bm.verts.new(p) for p in ring] for ring in rings]
    count = len(verts[0])
    for a, b, material in zip(verts, verts[1:], materials):
        index = shell._mi(material)
        for j in range(count):
            k = (j + 1) % count
            face = shell.bm.faces.new((a[j], a[k], b[k], b[j]))
            face.material_index = index
    for ring, material in zip((verts[0][::-1], verts[-1]), end_materials):
        shell.bm.faces.new(ring).material_index = shell._mi(material)
    bmesh.ops.recalc_face_normals(shell.bm, faces=list(shell.bm.faces))
    builder.add(shell)
    shell.bm.free()


def fuselage(m):
    body = fp.Builder().loft(HULL, m['Paint'], segments=HULL_SIDES, smooth=False)
    gold = body._mi(m['Paint2'])
    for face in body.bm.faces:
        if 7.77 < face.calc_center_median().y < 7.99:
            face.material_index = gold

    def on_hull(y, x, offset=.014):
        return (x, y, hull_top(y, x) + offset)

    for sign in (-1, 1):
        for y, x, width, length in [(6.33, .39, .34, .49), (4.28, .93, .23, .48),
                                     (-.80, .96, .35, .64), (-3.07, .69, .44, .83)]:
            outline = [(-.36, -.5), (.36, -.5), (.5, -.28), (.5, .31), (.29, .5),
                       (-.32, .5), (-.5, .32), (-.5, -.30)]
            points = [on_hull(y + dy * length, sign * (x + dx * width)) for dx, dy in outline]
            bead(body, points + [points[0]], .016, m['DarkMetal'], sides=5)
            for dx in (-.29, .29):
                sy = y - .44 * length
                sx = sign * (x + dx * width)
                body.cylinder(.017, .020, on_hull(sy, sx, .011), m['Metal'], segments=8)
        for line in (2, 4):
            ys = (4.64, 5.42, 6.13, 6.95, 7.38)
            pts = [hull_surface(y, line) for y in ys]
            bead(body, [(sign * p.x, p.y, p.z + .008) for p in pts], .012, m['DarkMetal'])
    body.fin([(.58, -1.65, .60, .116), (.70, -1.82, .43, .102),
              (.83, -1.97, .21, .092), (.868, -2.04, .104, .087)], m['DarkMetal'], n=8)
    body.fin([(.38, -4.90, .57, .111), (.51, -5.06, .32, .100),
              (.57, -5.20, .133, .084)], m['Paint'], n=8)
    body.beam((-.427, 7.47, .065), (-.539, 7.73, .034), .049, m['Paint'], 10, radius2=.026)
    body.beam((-.539, 7.69, .034), (-.524, 8.54, .034), .021, m['Metal'], 10, radius2=.012)
    return body


# Continuous profile of the canopy, including the low forward windscreen.
CANOPY = [
    (.04, .18, .027), (.29, .35, .104), (.67, .55, .249), (1.11, .66, .456),
    (1.56, .714, .655), (2.04, .750, .798), (2.46, .748, .860),
    (2.88, .724, .856), (3.25, .691, .790), (3.66, .628, .665),
    (4.04, .555, .517), (4.45, .460, .354), (4.87, .354, .196),
    (5.20, .256, .077), (5.43, .143, .020), (5.51, .059, .008),
]


def canopy_point(row, angle):
    y, width, rise = row
    x = width * math.cos(angle)
    edge_weight = math.sin(angle)
    z = hull_top(y, x) - .018 + rise * edge_weight ** .83
    return (x, y, z)


def cockpit(body, m):
    glass = fp.Builder()
    angles = [math.pi * i / 16 for i in range(16, -1, -1)]
    rings = [[canopy_point(row, angle) for angle in angles] for row in CANOPY]
    glass.skin(rings, m['Glass'], caps=False, closed=False)
    glass.bm.normal_update()
    crown = max(glass.bm.faces, key=lambda face: face.calc_center_median().z)
    if crown.normal.z < 0:
        bmesh.ops.reverse_faces(glass.bm, faces=list(glass.bm.faces))
    for end in (0, -1):
        bead(glass, [ring[end] for ring in rings], .040, m['DarkMetal'])
    for row_index, radius, material in [(0, .029, 'Paint'), (10, .037, 'Paint'),
                                         (-1, .027, 'DarkMetal')]:
        bead(glass, rings[row_index], radius, m[material], sides=6)

    body.box((.395, .511, .119), (0, 2.31, .656), m['DarkMetal'], bevel=.027)
    body.box((.464, .17, .63), (0, 2.045, .90), m['DarkMetal'],
             rot=(.18, 0, 0), bevel=.040, taper=(.77, 1))
    body.box((.24, .18, .145), (0, 1.987, 1.229), m['Rubber'], bevel=.024)
    body.sphere(1, (0, 2.25, .937), m['DarkMetal'], (.197, .154, .250),
                rot=(.17, 0, 0), segments=16, rings=10)
    for sign in (-1, 1):
        body.sphere(1, (sign * .116, 2.50, .719), m['DarkMetal'], (.101, .226, .083),
                    segments=12, rings=8)
        shoulder = (sign * .176, 2.22, 1.048)
        elbow = (sign * .238, 2.39, .84)
        grip = (sign * .13, 2.58, .896)
        body.beam(shoulder, elbow, .066, m['DarkMetal'], 14, radius2=.057)
        body.beam(elbow, grip, .053, m['DarkMetal'], 14, radius2=.036)
        body.sphere(.042, grip, m['Rubber'], segments=10, rings=7)
        bead(body, [(sign * .110, 2.204, 1.138), (sign * .100, 2.364, 1.093),
                    (sign * .082, 2.395, .902)], .018, m['Metal'])
        body.box((.115, .58, .066), (sign * .30, 2.59, .728), m['Metal'], bevel=.017)
        for t in range(4):
            body.box((.036, .025, .021), (sign * .30, 2.49 + .074 * t, .765),
                     m['DarkMetal'], bevel=.004)
    body.beam((0, 2.247, 1.109), (0, 2.277, 1.23), .071, m['DarkMetal'], 16)
    body.sphere(1, (0, 2.279, 1.248), m['Metal'], (.143, .153, .164), segments=18, rings=12)
    body.sphere(1, (0, 2.389, 1.263), m['Rubber'], (.128, .072, .078), segments=16, rings=10)
    body.box((.514, .232, .198), (0, 3.108, .734), m['DarkMetal'], bevel=.034)
    for x in (-.127, .127):
        body.box((.182, .025, .078), (x, 2.990, .756), m['Rubber'], bevel=.009)
    body.beam((0, 2.637, .691), (0, 2.577, .896), .024, m['Metal'], 12)
    return glass


def foil_half_height(chord, thickness, fraction):
    x = max(0, min(1, fraction))
    if x == 0 or x == 1:
        return 0
    return 5 * chord * thickness * (.2969 * math.sqrt(x) - .1260 * x - .3516 * x**2
                                    + .2843 * x**3 - .1036 * x**4)


def wing_point(span, y, height):
    return (span, y, height)


def fin_point(span, y, height):
    return (1.66 + math.sin(CANT) * span + math.cos(CANT) * height, y,
            .354 + math.cos(CANT) * span - math.sin(CANT) * height)


def airfoil_panel(builder, rows, spans, point, extent, material, accent, accent_from):
    """Use the parent airfoil thickness on both sides of every hinge gap."""
    panel = fp.Builder()
    fractions = [.5 * (1 - math.cos(math.pi * i / 9)) for i in range(10)]
    rings = []
    for span in sorted({*spans, *(row[0] for row in rows if spans[0] < row[0] < spans[-1])}):
        lead, z, chord, thickness = sample(rows, span)
        front, back = extent(span, lead, lead - chord)
        ys = [front + (back - front) * step for step in fractions]
        depth = [foil_half_height(chord, thickness, (lead - y) / chord) for y in ys]
        ring = [point(span, y, z + dz) for y, dz in zip(ys, depth)]
        # Keep the zero-thickness leading/trailing edges at consistent indices.
        # Builder.skin welds the coincident vertices after connecting the rings.
        ring.extend(point(span, y, z - dz) for y, dz in zip(reversed(ys), reversed(depth)))
        rings.append(ring)
    panel.skin(rings, material)
    gold = panel._mi(accent)
    for face in panel.bm.faces:
        p = face.calc_center_median()
        span = (p.x if point is wing_point else
                (p.x - 1.66) * math.sin(CANT) + (p.z - .354) * math.cos(CANT))
        if span >= accent_from - 1e-5:
            face.material_index = gold
    builder.add(panel)
    panel.bm.free()


def wing_hinge(x):
    return -4.80 + (x - 2.70) * .275


def fin_hinge(span):
    return -7.31 - (span - .64) * .333


def fixed_wing_edge(x, lead, trail):
    if x <= 2.44 or x >= 6.89:
        return lead, trail
    return lead, wing_hinge(x) + .026


def fixed_fin_edge(span, lead, trail):
    if span <= .52 or span >= 2.73:
        return lead, trail
    return lead, fin_hinge(span) + .023


def on_wing(x, fraction, side=1, offset=0):
    lead, z, chord, thickness = sample(WING, x)
    return (x, lead - chord * fraction, z + side * (foil_half_height(chord, thickness, fraction) + offset))


def lifting_surfaces(body, m):
    fixed = fp.Builder()
    airfoil_panel(fixed, WING, [1.08, 2.44, 2.61, 2.72, 4.525, 4.575, 6.69, 6.72, 6.89, 7],
                  wing_point, fixed_wing_edge, m['Paint'], m['Paint2'], 6.72)
    airfoil_panel(fixed, FIN, [0, .52, .61, .66, 2.57, 2.61, 2.65, 2.73, 2.79],
                  fin_point, fixed_fin_edge, m['Paint'], m['Paint2'], 2.34)

    tail_root = [(1.61, -5.64, .047, 3.55, .082), (1.96, -5.81, .067, 3.30, .078),
                 (2.20, -6.01, .087, 2.99, .075)]
    fixed.wing(tail_root, m['DarkMetal'], n=10)
    pivot = (2.237, -6.87, .090)
    fixed.beam((2.12, -6.849, .080), (2.277, -6.877, .093), .087, m['Metal'], 16)

    for x, f, width, depth in [(3.03, .47, .24, .066), (4.12, .40, .31, .077),
                                (5.35, .42, .28, .088), (6.15, .37, .19, .108)]:
        outline = [(-.5, -.21), (-.28, -.5), (.33, -.5), (.5, -.16),
                   (.5, .29), (.32, .5), (-.36, .5), (-.5, .25), (-.5, -.21)]
        bead(fixed, [on_wing(x + dx * width, f + dy * depth, offset=.009) for dx, dy in outline],
             .016, m['DarkMetal'], sides=5)
    for x in (3.55, 5.12):
        points = [on_wing(x + dx, f, -1, -.025) for dx, f in
                  [(-.09, .32), (0, .27), (.09, .32), (.09, .49), (.05, .55),
                   (-.05, .55), (-.09, .49)]]
        fixed.skin([points, [(px, py, pz - .088) for px, py, pz in points]], m['DarkMetal'], smooth=False)
    body.add(fixed)
    body.add(fixed, scale=(-1, 1, 1))
    fixed.bm.free()

    for sign, lamp in [(-1, 'GlowRed'), (1, 'GlowGreen')]:
        body.sphere(1, (sign * 6.934, -3.358, .075), m[lamp], (.051, .115, .044),
                    segments=12, rings=8)

    controls = []
    for name, start, end in [('Flap', 2.72, 4.525), ('Aileron', 4.575, 6.69)]:
        moving = fp.Builder()
        airfoil_panel(moving, WING, [start, end], wing_point,
                      lambda x, lead, trail: (wing_hinge(x) - .023, trail),
                      m['Paint'], m['Paint2'], math.inf)
        mid = (start + end) / 2
        controls.append((name, moving, (mid, wing_hinge(mid) - .023, -.012 + .05 * (mid - 5.20)),
                         (1, .275, .05), False))

    tail = fp.Builder()
    tail_sections = [(2.237, -6.04, .090, 2.93, .075), (2.52, -6.20, .108, 2.78, .074),
                     (2.89, -6.47, .131, 2.41, .069), (3.43, -6.89, .166, 1.89, .063),
                     (3.95, -7.31, .200, 1.37, .060), (4.42, -7.72, .230, .87, .058),
                     (4.61, -7.91, .242, .62, .061), (4.76, -8.14, .252, .34, .069)]
    tail.wing(tail_sections, m['Paint'], n=10)
    tail_gold = tail._mi(m['Paint2'])
    for face in tail.bm.faces:
        if face.calc_center_median().x > 4.42:
            face.material_index = tail_gold
    controls.append(('Elevator', tail, pivot, (1, -.18, .065), False))

    rudder = fp.Builder()
    airfoil_panel(rudder, FIN, [.66, 2.34, 2.61], fin_point,
                  lambda span, lead, trail: (fin_hinge(span) - .021, trail),
                  m['Paint'], m['Paint2'], 2.34)
    controls.append(('Rudder', rudder, fin_point(1.58, fin_hinge(1.58) - .021, 0),
                     (math.sin(CANT), -.333, math.cos(CANT)), True))
    return controls


def duct_ring(y, centre, z, width, height, bevel=.25, rake=0, serration=0, divisions=2):
    """A clipped rectangular ring. Rake changes the inlet's sweep across X."""
    a = 1 - bevel
    corners = [(1, a), (a, 1), (-a, 1), (-1, a), (-1, -a), (-a, -1), (a, -1), (1, -a)]
    ring = []
    for edge, ((u0, v0), (u1, v1)) in enumerate(zip(corners, corners[1:] + corners[:1])):
        for j in range(divisions):
            t = j / divisions
            u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
            teeth = serration * (1 - abs(2 * t - 1)) if edge in (1, 5) else 0
            ring.append((centre + width * u, y - rake * u + teeth, z + height * v))
    return ring


def nozzle_rail(rows, span, side, inside):
    rail = []
    for y, centre, z, width, height, bevel, _, teeth in rows:
        chevron = teeth * (1 - abs(span) / (1 - bevel))
        rail.append((centre + width * span, y + chevron + .018,
                     z + side * (height - .009 if inside else height + .003)))
    return rail


NACELLE = [
    (-8.22, 1.23, -.085, .799, .327, .27, 0),
    (-7.87, 1.25, -.079, .840, .372, .31, 0),
    (-7.37, 1.30, -.077, .887, .444, .33, 0),
    (-6.51, 1.38, -.082, .907, .519, .35, 0),
    (-5.46, 1.47, -.078, .946, .581, .39, 0),
    (-4.30, 1.53, -.061, .973, .652, .43, 0),
    (-3.12, 1.59, -.087, .995, .717, .44, 0),
    (-1.96, 1.70, -.145, .957, .737, .42, 0),
    (-.87, 1.79, -.214, .896, .716, .38, 0),
    (.19, 1.87, -.275, .801, .674, .33, .030),
    (1.18, 1.93, -.327, .743, .609, .28, .089),
    (2.18, 1.994, -.353, .702, .529, .27, .144),
    (2.92, 2.042, -.357, .671, .455, .24, .193),
    (3.26, 2.061, -.355, .656, .404, .23, .221),
    (3.34, 2.061, -.355, .650, .397, .23, .226),
]
NOZZLE = [
    (-7.99, 1.23, -.084, .792, .316, .28, 0, 0),
    (-8.25, 1.23, -.084, .813, .332, .27, 0, 0),
    (-8.48, 1.23, -.080, .821, .325, .25, 0, .030),
    (-8.73, 1.23, -.073, .819, .299, .23, 0, .061),
    (-9.10, 1.23, -.066, .799, .264, .20, 0, .108),
    (-9.46, 1.23, -.063, .778, .238, .20, 0, .145),
    (-9.50, 1.23, -.063, .768, .228, .20, 0, .145),
    (-9.478, 1.23, -.063, .708, .182, .20, 0, .137),
    (-9.20, 1.23, -.065, .710, .187, .22, 0, .091),
    (-8.87, 1.23, -.075, .698, .192, .24, 0, .033),
    (-8.57, 1.23, -.077, .668, .187, .25, 0, 0),
    (-8.34, 1.23, -.083, .614, .166, .26, 0, 0),
]


def engines(body, m):
    engine = fp.Builder()
    throat = [
        (3.328, 2.067, -.353, .566, .316, .23, .207),
        (3.202, 2.075, -.351, .544, .300, .23, .195),
        (2.960, 2.093, -.345, .519, .290, .24, .167),
        (2.628, 2.123, -.340, .488, .273, .25, .119),
        (2.248, 2.168, -.328, .447, .245, .27, .064),
        (1.856, 2.209, -.314, .396, .206, .29, 0),
    ]
    inlet_materials = ['Paint'] * 13 + ['Paint2', 'Metal'] + ['DarkMetal'] * 4 + ['Rubber']
    banded_shell(engine, [duct_ring(*row) for row in NACELLE + throat],
                 [m[key] for key in inlet_materials], (m['Paint'], m['Rubber']))
    for lane in (-.80, -.53, -.26, 0, .26, .53, .80):
        x = 2.209 + .396 * lane
        engine.skin([[(x + dx, 1.858 + dy, z) for dx, dy in
                      [(-.016, -.04), (.019, -.04), (.010, .157), (-.008, .188)]]
                     for z in (-.475, -.153)], m['DarkMetal'], smooth=False)

    nozzle_materials = ['DarkMetal', 'Metal', 'DarkMetal', 'DarkMetal', 'DarkMetal', 'Metal',
                        'Metal', 'DarkMetal', 'DarkMetal', 'DarkMetal', 'Rubber']
    banded_shell(engine, [duct_ring(*row) for row in NOZZLE], [m[key] for key in nozzle_materials],
                 (m['DarkMetal'], m['Rubber']))
    for side in (-1, 1):
        for u in (-.62, -.31, 0, .31, .62):
            bead(engine, nozzle_rail(NOZZLE[8:], u, side, inside=True), .016, m['Metal'], sides=4)
            bead(engine, nozzle_rail(NOZZLE[3:6], u, side, inside=False), .016, m['Metal'], sides=4)

    for y in (-6.78, -5.33, -4.15, -2.15, .97):
        ys = (y - .260, y - .195, y + .195, y + .260)
        rows = [(dy, *sample(NACELLE, dy)) for dy in ys]
        points = [(centre + width * u, dy - rake * u, z + height + .008)
                  for (dy, centre, z, width, height, _, rake), u in
                  zip(rows + rows[::-1], (.19, .36, .36, .19, -.09, -.24, -.24, -.09))]
        bead(engine, points + [points[0]], .017, m['DarkMetal'], sides=6)

    for i in range(9):
        y = -3.93 - i * .118
        _, centre, z, width, height, _, _ = (y, *sample(NACELLE, y))
        x = centre + width * .33
        engine.prism([(-.145, -.012), (.111, -.039), (.145, .008), (-.113, .041)], .029,
                     m['DarkMetal'], (x, y, z + height + .001), bevel=.007)

    # An offset chin cannon with a hollow muzzle, under the nose chine.
    cannon = (.805, 6.62, -.178)
    cannon_bands = [(6.08, .049), (6.22, .102), (6.44, .098), (6.54, .079),
                    (6.62, .076), (6.62, .039), (6.55, .036), (6.41, .028)]
    rings = [[(cannon[0] + r * math.cos(math.tau * k / 20), y,
               cannon[2] + r * math.sin(math.tau * k / 20)) for k in range(20)]
             for y, r in cannon_bands]
    banded_shell(body, rings, [m[key] for key in ['Paint', 'Paint', 'DarkMetal', 'Metal',
                                                  'Metal', 'Rubber', 'Rubber']],
                 (m['Paint'], m['Rubber']))
    body.add(engine)
    body.add(engine, scale=(-1, 1, 1))
    engine.bm.free()

    flame = fp.Builder()
    flame_rows = [(-8.99, 1.23, -.063, .530, .106), (-9.426, 1.23, -.063, .638, .148),
                  (-9.65, 1.23, -.063, .583, .126), (-9.95, 1.23, -.065, .407, .081),
                  (-10.25, 1.23, -.069, .153, .030), (-10.43, 1.23, -.069, .012, .007)]
    plume = fp.Builder().skin([duct_ring(*row, bevel=.46) for row in flame_rows], m['GlowBlue'])
    flame.add(plume)
    flame.add(plume, scale=(-1, 1, 1))
    plume.bm.free()
    return flame, cannon


def wheel(gear, centre, radius, half_width, m):
    along_x = (0, math.pi / 2, 0)
    tire = [(.60, -.91), (.85, -1), (.947, -.884), (1, -.423), (.984, -.247),
            (1, -.148), (1, .148), (.984, .247), (1, .423), (.947, .884), (.85, 1), (.60, .91)]
    gear.lathe([(a * radius, b * half_width) for a, b in tire], m['Rubber'], centre,
              along_x, segments=20)
    for sign in (-1, 1):
        x, y, z = centre
        hub = (x + sign * half_width * .92, y, z)
        profile = [(.629, -.05), (.600, .136), (.543, .115), (.479, -.015),
                   (.327, -.036), (.238, .125), (.135, .173)]
        gear.lathe([(r * radius, h * half_width * sign) for r, h in profile], m['Metal'], hub,
                   along_x, segments=16)
        gear.cylinder(radius * .125, half_width * .17,
                      (hub[0] + sign * half_width * .203, y, z), m['DarkMetal'], along_x, segments=10)
        for k in range(6):
            angle = math.tau * k / 6
            loc = (hub[0] + sign * half_width * .005,
                   y + radius * .401 * math.cos(angle), z + radius * .401 * math.sin(angle))
            gear.cylinder(radius * .038, half_width * .091, loc, m['DarkMetal'], along_x, segments=6)


def undercarriage(attach, axle, main, m):
    gear = fp.Builder()
    top = Vector(attach)
    x, y, z = axle
    collar = Vector((x, y + (.093 if main else -.073), z + .53))
    crown = Vector((x, y, z + .153))
    radius = .106 if main else .082
    gear.beam(top, collar, radius, m['Metal'], 24, radius2=radius * .82)
    gear.beam(top.lerp(collar, .68), collar.lerp(crown, .12), radius * 1.09, m['DarkMetal'], 24)
    gear.beam(collar, crown, radius * .63, m['Metal'], 20)
    hinge = (top.x, top.y - .295, top.z + .045)
    brace = top.lerp(collar, .80)
    link = Vector(hinge).lerp(brace, .57)
    gear.beam(hinge, link, radius * .52, m['DarkMetal'], 16)
    gear.beam(link, brace, radius * .40, m['Metal'], 14)
    gear.beam(collar + Vector((.04, -.044, .12)), crown + Vector((.062, -.115, .145)),
              radius * .31, m['DarkMetal'], 12)
    bead(gear, [top + Vector((.063, .036, -.06)), top.lerp(collar, .47) + Vector((.085, .085, 0)),
                collar + Vector((.092, .063, -.04)), crown + Vector((.077, .045, 0))], .014, m['Rubber'])

    hub_extent = .172 if main else .221
    gear.beam((x - hub_extent, y, z), (x + hub_extent, y, z), .063, m['DarkMetal'], 20)
    fork_offsets = (-.174, .174) if main else (-.049, .049)
    for dx in fork_offsets:
        joint = (x + dx, y - .023, z + .116)
        gear.beam(crown, joint, radius * .47, m['Metal'], 14)
        gear.beam(joint, (x + dx, y, z), radius * .44, m['DarkMetal'], 14)
    offsets = (0,) if main else (-.118, .118)
    for dx in offsets:
        wheel(gear, (x + dx, y, z), .428 if main else .356, .147 if main else .079, m)

    outline = [(-.52, -.23), (-.39, -.35), (.34, -.32), (.53, -.147), (.48, .215),
               (.32, .331), (-.41, .281)]
    doors = [(1, .198, .78)] if main else [(-1, .226, .58), (1, .226, .58)]
    for sign, out, scale in doors:
        mount = top + Vector((sign * out, -.053, -.225 if main else -.184))
        rotation = (math.pi / 2, sign * .25, math.pi / 2)
        gear.prism([(a * (1 if main else .77), b * scale) for a, b in outline], .055,
                   m['Paint'], mount, rotation, bevel=.012)
        rib = mount + Vector((-sign * .022, .02, 0))
        gear.prism([(a * (.84 if main else .59), b * scale * .70) for a, b in outline], .049,
                   m['DarkMetal'], rib, rotation, bevel=.008)
        gear.beam(top + Vector((0, .071, .015)), mount + Vector((0, .103, .122)), .033, m['Metal'], 12)
    return gear


def plane_elite():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal, emit, alpha)
         for name, color, rough, metal, emit, alpha in [
             ('Paint', '#202d47', .42, .31, 0, 1),
             ('Paint2', '#bb914a', .37, .47, 0, 1),
             ('Glass', '#7597a8', .17, .14, 0, .35),
             ('Metal', '#8b939e', .33, .72, 0, 1),
             ('DarkMetal', '#363f4e', .48, .50, 0, 1),
             ('Rubber', '#1d2229', .78, 0, 0, 1),
             ('GlowRed', '#e94f44', .26, .08, 2.1, 1),
             ('GlowGreen', '#65e5b0', .26, .08, 1.8, 1),
             ('GlowBlue', '#4d9dff', .25, .06, 3.5, 1),
         ]}
    body = fuselage(m)
    canopy = cockpit(body, m)
    controls = lifting_surfaces(body, m)
    afterburner, cannon = engines(body, m)
    front = (0, 4.17, -.705)
    main = (1.77, -1.80, -.815)
    for x, y, z in [front, main, (-main[0], main[1], main[2])]:
        body.prism([(-.24, -.48), (.19, -.49), (.29, -.28), (.28, .33),
                    (.16, .47), (-.18, .47), (-.27, .28)], .07, m['DarkMetal'],
                   (x, y, z + .006), bevel=.018)

    root = fp.node('Body', body)
    fp.node('Canopy', canopy, pivot=(0, .29, .652), axis=(1, 0, 0), parent=root)
    for name, mesh, pivot, axis, is_rudder in controls:
        x, y, z = pivot
        ax, ay, az = axis
        left_axis = (-ax, ay, az) if is_rudder else (ax, -ay, -az)
        fp.node(name + 'R', mesh, pivot=pivot, axis=axis, parent=root)
        fp.node(name + 'L', fp.Builder().add(mesh, scale=(-1, 1, 1)),
                pivot=(-x, y, z), axis=left_axis, parent=root)

    fp.node('GearF', undercarriage(front, (0, 4.32, -1.854), False, m),
            pivot=front, axis=(1, 0, 0), parent=root)
    gear = undercarriage(main, (2.027, -1.96, -1.782), True, m)
    fp.node('GearR', gear, pivot=main, axis=(1, 0, 0), parent=root)
    fp.node('GearL', fp.Builder().add(gear, scale=(-1, 1, 1)),
            pivot=(-main[0], main[1], main[2]), axis=(1, 0, 0), parent=root)
    fp.node('Afterburner', afterburner, parent=root)

    inner = on_wing(3.55, .42, -1, .069)
    outer = on_wing(5.12, .42, -1, .069)
    for name, loc in [
        ('Gun_1', cannon), ('Cam_cockpit', (0, 2.445, 1.265)),
        ('Exhaust_1', (-1.23, -9.422, -.063)), ('Exhaust_2', (1.23, -9.422, -.063)),
        ('Trail_L', (-7, -3.51, .078)), ('Trail_R', (7, -3.51, .078)),
        ('Hardpoint_1', (-outer[0], outer[1], outer[2])),
        ('Hardpoint_2', (-inner[0], inner[1], inner[2])),
        ('Hardpoint_3', inner), ('Hardpoint_4', outer),
    ]:
        fp.empty(name, loc, parent=root)
    fp.finish('plane_elite')


if __name__ == '__main__':
    plane_elite()
