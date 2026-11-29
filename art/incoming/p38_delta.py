"""Original single-engine delta-canard fighter for Packet Squadron."""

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


# Fuselage stations run from the engine collar towards the radome.
HULL = [
    (-6.73, .751, .734, -.08, 2.00), (-6.42, .815, .783, -.07, 2.02),
    (-5.94, .906, .826, -.04, 2.08), (-5.38, .989, .858, -.02, 2.18),
    (-4.72, 1.080, .877, -.02, 2.28), (-4.05, 1.146, .866, -.04, 2.36),
    (-3.25, 1.158, .815, -.06, 2.45), (-2.46, 1.127, .779, -.07, 2.59),
    (-1.69, 1.071, .763, -.08, 2.63), (-.88, 1.020, .750, -.08, 2.48),
    (-.20, .951, .748, -.07, 2.34), (.24, .890, .763, -.075, 2.23),
    (.55, .845, .784, -.083, 2.16), (.83, .811, .802, -.09, 2.12),
    (1.12, .789, .814, -.094, 2.08), (1.42, .771, .815, -.10, 2.04),
    (1.74, .753, .801, -.112, 2.00), (2.04, .734, .774, -.129, 2.00),
    (2.34, .708, .731, -.145, 2.00), (2.65, .678, .676, -.163, 2.00),
    (2.98, .644, .613, -.179, 2.00), (3.32, .608, .551, -.195, 2.00),
    (3.66, .570, .490, -.22, 2.00), (3.96, .530, .440, -.245, 2.00),
    (4.28, .493, .392, -.268, 2.00), (4.64, .442, .349, -.289, 2.00),
    (4.96, .396, .310, -.307, 2.00), (5.20, .358, .279, -.317, 2.00),
    (5.44, .318, .246, -.323, 2.00), (5.86, .248, .196, -.328, 2.00),
    (6.28, .183, .146, -.330, 2.00), (6.66, .119, .098, -.331, 2.00),
    (6.93, .078, .061, -.331, 2.00), (7.12, .040, .034, -.331, 2.00),
    (7.19, .025, .024, -.331, 2.00),
]

# y, sill sample on the fuselage ring, glazing rise, cockpit recess blend.
COCKPIT = [
    (-.20, 7, 0, 0), (.24, 4, .127, .42), (.55, 3, .334, .92),
    (.83, 3, .482, 1), (1.12, 3, .585, 1), (1.42, 3, .623, 1),
    (1.74, 3, .606, 1), (2.04, 3, .552, 1), (2.34, 3, .477, 1),
    (2.65, 3, .391, .95), (2.98, 4, .305, .88), (3.32, 4, .215, .69),
    (3.66, 5, .121, .46), (3.96, 6, .051, .23), (4.28, 7, 0, 0),
]
HULL_SEGMENTS = 32

# Span, leading edge, full trailing edge, thickness ratio.
WING = [
    (.48, 1.02, -5.52, .101), (.82, .91, -5.49, .092),
    (1.18, .58, -5.44, .084), (1.65, .075, -5.39, .075),
    (2.32, -.704, -5.31, .070), (3.00, -1.497, -5.22, .067),
    (3.68, -2.279, -5.14, .065), (4.36, -3.061, -5.04, .066),
    (4.78, -3.542, -4.97, .073), (5.03, -3.846, -4.91, .084),
    (5.16, -4.028, -4.86, .090), (5.23, -4.165, -4.79, .096),
    (5.25, -4.305, -4.64, .098),
]
TAIL = [
    (.50, -2.54, -6.98, .124), (.73, -2.96, -6.99, .112),
    (.96, -3.62, -7.01, .097), (1.20, -4.12, -7.02, .091),
    (1.48, -4.60, -7.03, .087), (1.77, -5.01, -7.03, .084),
    (2.02, -5.38, -7.02, .086), (2.22, -5.68, -7.00, .088),
    (2.34, -5.87, -6.96, .091), (2.40, -6.00, -6.87, .091),
]
CANARD = [
    (.74, 3.28, .155, 1.55, .094), (.94, 3.24, .163, 1.54, .086),
    (1.22, 3.06, .174, 1.56, .078), (1.58, 2.76, .189, 1.61, .073),
    (1.94, 2.46, .203, 1.66, .071), (2.26, 2.19, .216, 1.72, .076),
    (2.47, 1.99, .224, 1.76, .083), (2.51, 1.91, .226, 1.80, .090),
]


def sample(rows, position):
    for a, b in zip(rows, rows[1:]):
        if position <= b[0]:
            t = (position - a[0]) / (b[0] - a[0])
            return tuple(v + (w - v) * t for v, w in zip(a[1:], b[1:]))
    return rows[-1][1:]


def signed_power(value, exponent):
    return math.copysign(abs(value) ** exponent, value)


def hull_point(y, angle, offset=0):
    w, h, z, shape = sample(HULL, y)
    return ((w + offset) * signed_power(math.cos(angle), 2 / shape), y,
            z + (h + offset) * signed_power(math.sin(angle), 2 / shape))


def bead(builder, points, radius, material, reference=(0, 0, 1), sides=5):
    """Small rounded trim, following the surface instead of spanning it."""
    path = [Vector(p) for p in points]
    loop = (path[0] - path[-1]).length < .0001
    rings = []
    for i, p in enumerate(path):
        before = path[-2] if loop and i == 0 else path[max(0, i - 1)]
        after = path[1] if loop and i == len(path) - 1 else path[min(i + 1, len(path) - 1)]
        t = (after - before).normalized()
        u = t.cross(Vector(reference)).normalized()
        v = t.cross(u)
        rings.append([p + radius * (u * math.cos(math.tau * k / sides)
                                    + v * math.sin(math.tau * k / sides)) for k in range(sides)])
    builder.skin(rings, material, caps=not loop)


def canopy_point(row, fraction):
    y, sill, rise, _ = row
    edge = sill * math.tau / HULL_SEGMENTS
    angle = edge + fraction * (math.pi - 2 * edge)
    x, _, z = hull_point(y, angle)
    return (x, y, z + rise * math.sin(math.pi * fraction) ** 1.1)


def build_hull(m):
    body = fp.Builder().loft(HULL, m['Paint'], segments=HULL_SEGMENTS)
    tub = {round(y, 2): (sill, recess) for y, sill, _, recess in COCKPIT}
    half_ring = HULL_SEGMENTS // 2
    for v in body.bm.verts:
        y = round(v.co.y, 2)
        if y not in tub:
            continue
        sill, recess = tub[y]
        w, h, z, shape = sample(HULL, y)
        if v.co.z <= z:
            continue
        c = signed_power(v.co.x / w, shape / 2)
        ring_index = math.acos(max(-1, min(1, c))) * HULL_SEGMENTS / math.tau
        if sill + .0001 < ring_index < half_ring - sill - .0001:
            depth = math.sin(math.pi * (ring_index - sill) / (half_ring - 2 * sill)) ** .52
            v.co.z -= .59 * recess * depth

    accent = body._mi(m['Paint2'])
    liner = body._mi(m['DarkMetal'])
    for face in body.bm.faces:
        p = face.calc_center_median()
        if 5.20 < p.y < 5.44:
            face.material_index = accent
        elif .25 < p.y < 3.86 and abs(p.x) < .52 and p.z > .02:
            face.material_index = liner

    for side in (-1, 1):
        for y, angle, length, angular_width in [
            (4.77, -.31, .64, .38), (3.73, -.35, .54, .34),
            (2.69, .09, .35, .30), (-2.48, .88, .57, .33),
            (-3.68, .94, .69, .32), (-5.22, .79, .47, .29),
        ]:
            outline = [(-.36, -.5), (.36, -.5), (.5, -.28), (.5, .28),
                       (.36, .5), (-.36, .5), (-.5, .28), (-.5, -.28), (-.36, -.5)]
            path = []
            for dy, da in outline:
                x, yy, z = hull_point(y + dy * length, angle + da * angular_width, .003)
                path.append((side * x, yy, z))
            bead(body, path, .009, m['Seam'], reference=(1, 0, 0), sides=5)

        for y in (4.96, 5.44, -4.72):
            path = [(side * x, yy, z) for x, yy, z in
                    (hull_point(y, -.73 + .138 * i, .003) for i in range(12))]
            bead(body, path, .008, m['Seam'], reference=(0, 1, 0), sides=5)

    # A short air-data probe completes the pointed nose.
    body.beam((0, 7.16, -.331), (0, 7.29, -.331), .029, m['Metal'], 12, radius2=.018)
    body.beam((0, 7.28, -.331), (0, 7.50, -.331), .016, m['DarkMetal'], 12, radius2=.006)
    return body


def cockpit(body, m):
    canopy = fp.Builder()
    glazing_steps = [i / 16 for i in range(17)]
    canopy.skin([[canopy_point(row, t) for t in glazing_steps] for row in COCKPIT],
                m['Glass'], caps=False, closed=False)
    canopy.bm.normal_update()
    if sum(face.normal.z for face in canopy.bm.faces) < 0:
        bmesh.ops.reverse_faces(canopy.bm, faces=list(canopy.bm.faces))
    for edge in (0, 1):
        bead(canopy, [canopy_point(row, edge) for row in COCKPIT], .028, m['DarkMetal'])
    for row_index, radius in [(0, .021), (4, .027), (10, .030), (14, .014)]:
        bead(canopy, [canopy_point(COCKPIT[row_index], t) for t in glazing_steps],
             radius, m['Paint'], reference=(0, 1, 0))

    body.box((.64, 1.57, .14), (0, 1.61, .16), m['DarkMetal'], bevel=.056)
    body.box((.46, .56, .17), (0, 1.45, .34), m['Rubber'], bevel=.054)
    body.box((.44, .23, .70), (0, 1.16, .62), m['DarkMetal'],
             rot=(.20, 0, 0), bevel=.067)
    body.box((.27, .20, .23), (0, 1.09, .95), m['Rubber'], bevel=.049)
    body.sphere(1, (0, 1.45, .665), m['Seam'], (.208, .158, .289),
                rot=(.17, 0, 0), segments=14, rings=9)
    body.sphere(1, (0, 1.49, 1.091), m['Paint'], (.163, .172, .182), segments=20, rings=12)
    body.sphere(1, (0, 1.611, 1.108), m['Rubber'], (.149, .087, .085),
                rot=(.12, 0, 0), segments=16, rings=9)
    body.sphere(1, (0, 1.633, 1.034), m['DarkMetal'], (.088, .064, .062), segments=10, rings=7)
    body.beam((0, 1.49, .85), (0, 1.49, 1.02), .087, m['Seam'], 12)
    for side in (-1, 1):
        body.sphere(1, (side * .115, 1.76, .419), m['Seam'], (.107, .269, .101),
                    segments=10, rings=7)
        body.beam((side * .17, 1.44, .804), (side * .24, 1.57, .583), .072, m['Seam'], 12)
        body.beam((side * .24, 1.56, .583), (side * .17, 1.82, .574), .055, m['Seam'], 12)
        bead(body, [(side * .113, 1.47, .885), (side * .10, 1.581, .819),
                    (side * .07, 1.605, .678), (side * .081, 1.559, .494)],
             .020, m['DarkMetal'], reference=(1, 0, 0))
        body.box((.10, .46, .084), (side * .284, 1.76, .445), m['DarkMetal'], bevel=.022)
    body.box((.61, .40, .34), (0, 2.29, .444), m['DarkMetal'],
             rot=(-.18, 0, 0), bevel=.081)
    body.box((.29, .030, .124), (0, 2.085, .478), m['Metal'],
             rot=(-.18, 0, 0), bevel=.014)
    body.box((.23, .024, .088), (0, 2.065, .48), m['Rubber'],
             rot=(-.18, 0, 0), bevel=.011)
    body.beam((0, 1.86, .377), (0, 1.81, .595), .026, m['DarkMetal'], 10)
    return canopy


def wing_hinge(span):
    return -4.35 + .035 * (span - 1.18)


def tail_hinge(z):
    return -6.37 - .10 * (z - .93)


def wing_z(span):
    return -.316 + .028 * span


def fixed_edge(span, tip, inboard, outboard, hinge, gap):
    # Close the hinge slot into the intact root and tip over short shoulders.
    blend = max(0, min(1, (span - inboard[0]) / (inboard[1] - inboard[0]),
                       (outboard[1] - span) / (outboard[1] - outboard[0])))
    return tip + blend * (hinge(span) + gap - tip)


def foil_height(chord, thickness, fraction):
    return 5 * chord * thickness * (
        .2969 * math.sqrt(fraction) - .1260 * fraction - .3516 * fraction ** 2
        + .2843 * fraction ** 3 - .1036 * fraction ** 4)


def slice_stations(rows, start, stop):
    return [start, *(s for s, *_ in rows if start < s < stop), stop]


def cut_foil(builder, rows, spans, extent, m, accent_at, sign=1, vertical=False):
    """Build a spanwise airfoil from a shared skin, trimmed at the actual hinge."""
    steps = [(.5 - .5 * math.cos(math.pi * i / 8)) for i in range(9)]
    rings = []
    for span in spans:
        le, te, thickness = sample(rows, span)
        front, rear = extent(span, le, te)
        chord = le - te
        ring = []
        for fractions, side in ((steps, 1), (reversed(steps), -1)):
            for t in fractions:
                y = front + (rear - front) * t
                f = max(0, min(1, (le - y) / chord))
                height = side * foil_height(chord, thickness, f)
                ring.append((height, y, span) if vertical else (sign * span, y, wing_z(span) + height))
        rings.append(ring)
    panel = fp.Builder().skin(rings, m['Paint'])
    accent = panel._mi(m['Paint2'])
    for face in panel.bm.faces:
        p = face.calc_center_median()
        if (p.z if vertical else abs(p.x)) >= accent_at:
            face.material_index = accent
    builder.add(panel)


def wing_point(span, fraction, offset=0):
    le, te, thickness = sample(WING, span)
    y = le + (te - le) * fraction
    return span, y, wing_z(span) + foil_height(le - te, thickness, fraction) + offset


def lifting_surfaces(body, m):
    controls = []
    wing_spans = sorted({*(s for s, *_ in WING), 1.08, 1.14, 5.06, 5.12})
    fin_spans = sorted({*(s for s, *_ in TAIL), .80, .90, 2.17, 2.25})
    for side, suffix in [(-1, 'L'), (1, 'R')]:
        cut_foil(body, WING, wing_spans,
                 lambda s, le, te: (le, fixed_edge(s, te, (1.08, 1.14), (5.06, 5.12), wing_hinge, .008)),
                 m, 4.78, side)

        for name, lo, hi in [('Flap', 1.16, 2.97), ('Aileron', 2.99, 5.045)]:
            vane = fp.Builder()
            cut_foil(vane, WING, slice_stations(WING, lo, hi),
                     lambda s, le, te: (wing_hinge(s) - .008, te), m, 4.78, side)
            # The line has a small sweep and follows the wing dihedral.
            controls.append((name + suffix, vane, (side * lo, wing_hinge(lo), wing_z(lo)),
                             (1, side * .035, side * .028)))

        canard = fp.Builder().wing(CANARD, m['Paint'], n=10)
        accent = canard._mi(m['Paint2'])
        for face in canard.bm.faces:
            if face.calc_center_median().x >= 2.26:
                face.material_index = accent
        if side < 0:
            canard = fp.Builder().add(canard, scale=(-1, 1, 1))
        pivot = (side * .74, 2.638, .155)
        outward = Vector((side, -.46, .039))
        body.beam(Vector(pivot) - .177 * outward, Vector(pivot) + .025 * outward,
                  .079, m['DarkMetal'], 20)
        controls.append(('Elevator' + suffix, canard, pivot, side * outward))

        lamp = m['GlowRed' if side < 0 else 'GlowGreen']
        x, y, z = wing_point(5.153, .43, .010)
        body.sphere(1, (side * x, y, z), m['DarkMetal'], (.067, .121, .033), segments=12, rings=7)
        body.sphere(1, (side * x, y, z + .018), lamp, (.047, .093, .025), segments=12, rings=7)

        for fraction, lo, hi in [(.34, 1.97, 4.78), (.66, 1.67, 4.61)]:
            spans = slice_stations(WING, lo, hi)
            path = [(side * x, y, z) for x, y, z in
                    (wing_point(s, fraction, .003) for s in spans)]
            bead(body, path, .009, m['Seam'], sides=5)
        for span in (2.13, 3.56):
            path = [(side * x, y, z) for x, y, z in
                    (wing_point(span + .103 * math.cos(math.tau * i / 16),
                                .52 + .030 * math.sin(math.tau * i / 16), .003)
                     for i in range(17))]
            bead(body, path, .009, m['Seam'], sides=5)

    cut_foil(body, TAIL, fin_spans,
             lambda z, le, te: (le, fixed_edge(z, te, (.80, .90), (2.17, 2.25), tail_hinge, .008)),
             m, 1.77, vertical=True)
    rudder = fp.Builder()
    cut_foil(rudder, TAIL, slice_stations(TAIL, .92, 2.156),
             lambda z, le, te: (tail_hinge(z) - .008, te), m, 1.77, vertical=True)
    controls.append(('Rudder', rudder, (0, tail_hinge(.92), .92), (0, -.10, 1)))
    # Low-profile radio blade ahead of the swept tail extension.
    body.fin([(.67, -1.20, .31, .14), (.82, -1.29, .24, .12),
              (.935, -1.41, .12, .11), (.950, -1.44, .07, .10)], m['DarkMetal'], n=9)
    return controls


def banded_shell(builder, rings, materials):
    """A capped shell with one strip material between each pair of rings."""
    mesh = builder.bm
    rows = [[mesh.verts.new(p) for p in ring] for ring in rings]
    n = len(rows[0])
    faces = []
    for a, b, material in zip(rows, rows[1:], materials):
        index = builder._mi(material)
        for i in range(n):
            j = (i + 1) % n
            face = mesh.faces.new((a[i], a[j], b[j], b[i]))
            face.material_index = index
            face.smooth = True
            faces.append(face)
    for row, material in ((rows[0][::-1], materials[0]), (rows[-1], materials[-1])):
        cap = mesh.faces.new(row)
        cap.material_index = builder._mi(material)
        faces.append(cap)
    bmesh.ops.recalc_face_normals(mesh, faces=faces)


def intake_ring(row, count):
    y, x, z, width, height, rake, exponent = row
    points = []
    for k in range(count):
        a = math.tau * k / count
        u = signed_power(math.cos(a), exponent)
        v = signed_power(math.sin(a), exponent)
        points.append((x + width * u + .075 * v, y - rake * u - .095 * v, z + height * v))
    return points


def intakes(body, m):
    # Both lips turn around into deep, converging ducts. The dark backs sit
    # behind the opening, leaving the splitter gutters clear beside the mouths.
    profile = [
        (-3.62, .870, -.258, .178, .221, .020, .95),
        (-2.95, 1.045, -.281, .366, .361, .065, .83),
        (-2.12, 1.166, -.319, .503, .444, .093, .72),
        (-1.25, 1.219, -.374, .552, .490, .131, .66),
        (-.35, 1.246, -.409, .557, .508, .169, .61),
        (.57, 1.253, -.431, .547, .479, .188, .60),
        (1.38, 1.265, -.441, .541, .430, .221, .60),
        (1.92, 1.282, -.440, .532, .414, .248, .62),
        (2.079, 1.292, -.439, .531, .412, .258, .64),
        (2.106, 1.299, -.439, .497, .380, .253, .65),
        (2.074, 1.310, -.438, .456, .341, .241, .68),
        (1.936, 1.331, -.438, .432, .317, .201, .69),
        (1.707, 1.351, -.430, .402, .287, .163, .71),
        (1.356, 1.372, -.403, .364, .254, .103, .75),
        (.942, 1.375, -.376, .326, .219, .061, .78),
    ]
    scoop = fp.Builder()
    ring_steps = 24
    banded_shell(scoop, [intake_ring(row, ring_steps) for row in profile],
                 [m[k] for k in ['Paint'] * 8 + ['Paint2', 'Metal', 'DarkMetal',
                                                  'DarkMetal', 'Rubber', 'Rubber']])
    for a in (.22, .56, .90):
        path = [intake_ring(row, ring_steps)[round(a * ring_steps)] for row in profile[3:8]]
        # The rows are also the vertices of the cowl, so the seam seats into it.
        bead(scoop, path, .011, m['Seam'], sides=5)

    # Short cooling louvers sit flush on the outboard skin behind each intake.
    for i in range(6):
        y = .027 - i * .105
        row = (y, *sample(profile[:8], y))
        x, yy, z = intake_ring(row, ring_steps)[1]
        scoop.sphere(1, (x, yy, z), m['DarkMetal'], (.018, .036, .080),
                     rot=(.29, -.34, -.04), segments=8, rings=5)
    body.add(scoop)
    body.add(scoop, scale=(-1, 1, 1))

    # Small recessed muzzle aperture on the starboard shoulder.
    gun = fp.Builder()
    gun.skin([[(cx + r * math.cos(math.tau * i / 18), y,
                 -.082 + r * math.sin(math.tau * i / 18)) for i in range(18)]
               for y, cx, r in [(3.340, .567, .053), (3.580, .586, .064), (3.647, .594, .056),
                                (3.656, .595, .042), (3.624, .592, .031), (3.554, .584, .032)]], m['DarkMetal'])
    body.add(gun)


def exhaust_point(y, radius, angle):
    return (radius * math.cos(angle), y, -.08 + radius * math.sin(angle))


def powerplant(body, m):
    profile = [(-6.638, .754), (-6.75, .766), (-6.85, .759), (-6.98, .755),
               (-7.11, .738), (-7.25, .714), (-7.41, .682), (-7.49, .653),
               (-7.50, .620), (-7.451, .575), (-7.285, .565), (-7.11, .581),
               (-6.94, .603), (-6.755, .616)]
    banded_shell(body, [[exhaust_point(y, r, math.tau * i / 44) for i in range(44)]
                        for y, r in profile],
                 [m[k] for k in ['DarkMetal', 'Metal', 'Metal', 'DarkMetal', 'DarkMetal',
                                  'DarkMetal', 'DarkMetal', 'Metal', 'Metal', 'Metal',
                                  'DarkMetal', 'DarkMetal', 'Rubber']])
    petal_rows = [(-6.842, .764, .102), (-6.94, .788, .146),
                  (-7.17, .757, .153), (-7.32, .730, .150), (-7.445, .696, .139),
                  (-7.478, .671, .109)]
    # Rounded external petals with a recessed line between neighbours.
    for i in range(18):
        angle = math.tau * i / 18
        rings = []
        for y, r, half in petal_rows:
            rings.append([exhaust_point(y, r + dr, angle + half * u) for u, dr in
                          [(-1, -.017), (-.88, -.003), (0, .006), (.88, -.003), (1, -.017),
                           (.78, -.041), (-.78, -.041)]])
        body.skin(rings, m['Metal'])
        a = angle + .071
        bead(body, [exhaust_point(-7.398, .581, a), exhaust_point(-7.27, .557, a),
                    exhaust_point(-7.11, .575, a), exhaust_point(-6.977, .596, a)],
             .013, m['DarkMetal'], reference=(1, 0, 0), sides=4)

    # A flameholder disc is visible at the back of the nozzle throat.
    body.lathe([(.110, .032), (.270, .031), (.291, .013), (.282, -.010), (.197, -.021),
                (.132, -.019)], m['DarkMetal'], (0, -6.762, -.08),
               (math.pi / 2, 0, 0), segments=24)
    for i in range(12):
        angle = math.tau * i / 12
        body.beam(exhaust_point(-6.784, .275, angle), exhaust_point(-6.780, .612, angle),
                  .012, m['DarkMetal'], 6)

    return fp.Builder().loft([(-9.78, .004, .004, -.08), (-9.54, .081, .081, -.08),
                              (-9.20, .188, .188, -.08), (-8.81, .277, .277, -.08),
                              (-8.40, .367, .367, -.08), (-8.02, .433, .433, -.08),
                              (-7.67, .497, .497, -.08), (-7.47, .524, .524, -.08),
                              (-7.14, .514, .514, -.08)], m['GlowBlue'], segments=40)


def wheel(builder, center, radius, half_width, m):
    along_x = (0, math.pi / 2, 0)
    tire = [(radius * r, half_width * w) for r, w in [
        (.61, -.83), (.84, -1), (.955, -.85), (1, -.54),
        (1, .54), (.955, .85), (.84, 1), (.61, .83),
    ]]
    builder.lathe(tire, m['Rubber'], center, along_x, segments=24)
    builder.cylinder(radius * .63, half_width * 1.79, center, m['DarkMetal'], along_x, segments=16)
    for sign in (-1, 1):
        x, y, z = center
        hub = [(radius * r, sign * half_width * w) for r, w in [
            (.62, .81), (.54, 1.02), (.42, .92), (.21, 1.08), (.08, 1.10),
        ]]
        builder.lathe(hub, m['Metal'], center, along_x, segments=14)
        for i in range(5):
            a = math.tau * i / 5
            builder.cylinder(.035 * radius, .018,
                             (x + sign * half_width * .927,
                              y + radius * .384 * math.cos(a), z + radius * .384 * math.sin(a)),
                             m['DarkMetal'], along_x, segments=5)


def gear(top, axle, main, m):
    assembly = fp.Builder()
    a, hub = Vector(top), Vector(axle)
    knee = hub + Vector((0, .105 if main else -.095, .318))
    attach = a.lerp(knee, .59)
    assembly.beam(a, attach, .092 if main else .078, m['Metal'], 20)
    assembly.beam(a.lerp(knee, .08), a.lerp(knee, .18), .111 if main else .098, m['DarkMetal'], 20)
    assembly.beam(a.lerp(knee, .49), a.lerp(knee, .63), .103 if main else .088, m['DarkMetal'], 20)
    assembly.beam(a.lerp(knee, .58), knee, .060 if main else .045, m['Metal'], 16)

    anchor = a + Vector((-.226 if main else 0, -.395, .031))
    link = a.lerp(knee, .67) + Vector((0, -.010, .018))
    assembly.beam(anchor, anchor.lerp(link, .58), .055, m['DarkMetal'], 12)
    assembly.beam(anchor.lerp(link, .49), link, .034, m['Metal'], 12)
    path = [a + Vector((.093, -.049, 0)), a.lerp(knee, .42) + Vector((.116, -.051, 0)),
            knee + Vector((.089, -.072, .102)), hub + Vector((.097, -.021, .067))]
    bead(assembly, path, .017, m['Rubber'], reference=(1, 0, 0))

    x, y, z = hub
    if main:
        wheel(assembly, (x, y, z), .395, .137, m)
        assembly.beam(knee, hub + Vector((-.177, .015, .167)), .059, m['Metal'], 14)
        assembly.beam(hub + Vector((-.177, .015, .182)), hub + Vector((-.178, 0, 0)), .051, m['Metal'], 14)
        assembly.beam(hub + Vector((-.206, 0, 0)), hub + Vector((-.104, 0, 0)), .068, m['Metal'], 16)
    else:
        assembly.beam(knee, hub + Vector((0, 0, -.023)), .055, m['Metal'], 14)
        assembly.beam(hub + Vector((-.216, 0, 0)), hub + Vector((.216, 0, 0)), .056, m['DarkMetal'], 14)
        for sign in (-1, 1):
            wheel(assembly, (sign * .115, y, z), .280, .084, m)

    door_shape = [(-.29, -.32), (-.18, -.43), (.12, -.42), (.26, -.25),
                  (.25, .34), (.16, .42), (-.17, .43), (-.29, .30)]
    for sign in ((1,) if main else (-1, 1)):
        door = a + Vector((sign * (.32 if main else .235), -.11, -.21 if main else -.13))
        size = 1 if main else .68
        outline = [(u * size, v * size) for u, v in door_shape]
        assembly.prism(outline, .049 if main else .033, m['Paint'], door,
                       rot=(math.pi / 2, sign * -.32, math.pi / 2), bevel=.015)
        assembly.beam(a + Vector((0, -.12, -.028)), door, .035, m['DarkMetal'], 12)
        assembly.beam(a + Vector((0, .145, -.012)), door + Vector((0, .209, .019)), .029, m['Metal'], 10)
    return assembly


def pylons(body, m):
    tips = []
    for side in (-1, 1):
        points = []
        for span, fraction in ((2.20, .37), (3.70, .41)):
            le, te, th = sample(WING, span)
            chord = le - te
            y0 = le - fraction * chord
            y1 = y0 - (.57 if span < 3 else .42)
            z = wing_z(span) - foil_height(chord, th, fraction)
            x = side * span
            body.wing([(x - .075, y0 + .14, z - .075, y0 - y1 + .33, .27),
                       (x + .075, y0 + .14, z - .075, y0 - y1 + .33, .27)], m['Paint'], n=9)
            body.box((.132, y0 - y1 + .14, .065), (x, (y0 + y1) / 2, z - .164),
                     m['DarkMetal'], bevel=.025)
            points.append((x, (y0 + y1) / 2, z - .197))
        tips.extend(reversed(points) if side < 0 else points)
    return tips


def plane_delta():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal, emit, alpha)
         for name, color, rough, metal, emit, alpha in [
             ('Paint', '#b3ad9c', .39, .18, 0, 1),
             ('Paint2', '#237a7b', .36, .21, 0, 1),
             ('Glass', '#83a8b2', .16, .06, 0, .35),
             ('Metal', '#96989a', .33, .73, 0, 1),
             ('DarkMetal', '#434a4c', .44, .53, 0, 1),
             ('Rubber', '#2b2e31', .78, 0, 0, 1),
             ('Seam', '#77786e', .57, .14, 0, 1),
             ('GlowRed', '#ff5c43', .25, 0, .75, 1),
             ('GlowGreen', '#55f2ae', .25, 0, .75, 1),
             ('GlowBlue', '#47a5ff', .25, 0, 2.4, .62),
         ]}
    body = build_hull(m)
    canopy = cockpit(body, m)
    intakes(body, m)
    flame = powerplant(body, m)
    controls = lifting_surfaces(body, m)
    hardpoints = pylons(body, m)
    front = (0, 3.68, -.656)
    main = (1.42, -1.26, -.420)
    main_gear = gear(main, (1.87, -1.58, -2.005), True, m)
    body.beam((0, 3.52, -.642), front, .105, m['DarkMetal'], 16)
    for side in (-1, 1):
        body.beam((side * 1.25, -1.22, -.417), (side * main[0], main[1], main[2]),
                  .101, m['DarkMetal'], 16)

    root = fp.node('Body', body)
    fp.node('Canopy', canopy, pivot=(0, .24, .63), axis=(1, 0, 0), parent=root)
    for name, builder, pivot, axis in controls:
        fp.node(name, builder, pivot=pivot, axis=axis, parent=root)
    fp.node('GearF', gear(front, (0, 3.73, -2.12), False, m), pivot=front,
            axis=(1, 0, 0), parent=root)
    fp.node('GearR', main_gear, pivot=main, axis=(1, 0, 0), parent=root)
    fp.node('GearL', fp.Builder().add(main_gear, scale=(-1, 1, 1)),
            pivot=(-main[0], main[1], main[2]), axis=(1, 0, 0), parent=root)
    fp.node('Afterburner', flame, pivot=(0, -7.50, -.08), parent=root)

    for index, p in enumerate(hardpoints, 1):
        fp.empty(f'Hardpoint_{index}', p, parent=root)
    for name, p in [
        ('Gun_1', (.595, 3.656, -.082)), ('Exhaust_1', (0, -7.50, -.08)),
        ('Cam_cockpit', (0, 1.705, 1.130)),
        ('Trail_L', (-5.25, -4.64, wing_z(5.25))), ('Trail_R', (5.25, -4.64, wing_z(5.25))),
    ]:
        fp.empty(name, p, parent=root)
    fp.finish('plane_delta')


if __name__ == '__main__':
    plane_delta()
