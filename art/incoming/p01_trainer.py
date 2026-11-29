"""Original tandem turboprop trainer for Packet Squadron. Blender 5.2."""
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


# Longitudinal stations: position, half-width, half-height, section centre.
HULL = [
    (-5.06, .049, .069, -.06), (-4.91, .13, .17, -.07),
    (-4.63, .22, .26, -.07), (-4.18, .29, .30, -.065),
    (-3.62, .35, .34, -.07), (-3.06, .43, .39, -.09),
    (-2.60, .50, .46, -.10), (-2.22, .56, .52, -.10),
    (-1.96, .60, .56, -.085), (-1.77, .63, .58, -.08),
    (-1.54, .66, .61, -.08), (-1.17, .69, .64, -.09),
    (-.73, .71, .67, -.10), (-.24, .725, .69, -.115),
    (.29, .725, .69, -.12), (.83, .715, .68, -.115),
    (1.31, .70, .65, -.12), (1.72, .67, .61, -.13),
    (2.04, .635, .56, -.15), (2.28, .605, .515, -.15),
    (2.54, .585, .49, -.15), (2.91, .563, .46, -.14),
    (3.32, .537, .439, -.13), (3.70, .50, .413, -.13),
    (4.02, .446, .365, -.13), (4.30, .365, .301, -.125),
    (4.49, .280, .244, -.105), (4.62, .245, .221, -.085),
]
# Span, leading edge, centre height, chord, thickness ratio.
WING = [
    (.37, 1.48, -.44, 3.56, .146), (.64, 1.38, -.46, 3.43, .136),
    (.91, 1.16, -.50, 3.01, .133), (1.23, 1.01, -.52, 2.76, .121),
    (1.75, .94, -.501, 2.48, .107), (2.39, .86, -.465, 2.19, .100),
    (2.93, .79, -.437, 1.91, .095), (3.45, .727, -.410, 1.65, .094),
    (4.15, .641, -.373, 1.31, .092), (4.83, .558, -.337, 1.04, .099),
    (5.00, .537, -.328, .952, .104), (5.17, .488, -.319, .815, .105),
    (5.24, .407, -.316, .643, .102), (5.26, .31, -.314, .449, .090),
]
TAIL = [
    (.12, -3.40, .235, 1.63, .132), (.33, -3.49, .219, 1.57, .120),
    (.55, -3.59, .212, 1.47, .108), (1.04, -3.69, .226, 1.32, .097),
    (1.58, -3.79, .244, 1.16, .094), (1.97, -3.86, .257, 1.04, .094),
    (2.13, -3.89, .264, .967, .094), (2.23, -3.95, .270, .842, .091),
    (2.27, -4.04, .272, .655, .087),
]
FIN = [
    (.10, -2.67, 0, 2.44, .116), (.29, -2.91, 0, 2.27, .101),
    (.43, -3.32, 0, 1.86, .099), (.60, -3.59, 0, 1.61, .103),
    (.88, -3.79, 0, 1.40, .104), (1.21, -3.97, 0, 1.20, .104),
    (1.57, -4.16, 0, 1.015, .105), (1.83, -4.29, 0, .887, .103),
    (2.04, -4.40, 0, .762, .100), (2.15, -4.49, 0, .659, .095),
    (2.20, -4.59, 0, .544, .089), (2.21, -4.69, 0, .428, .081),
]
# The sill runs along the shoulder; the canopy peaks above the rear seat.
CANOPY = [
    (-2.03, .11, .020), (-1.94, .29, .105), (-1.79, .49, .305),
    (-1.59, .67, .548), (-1.34, .78, .745), (-1.04, .815, .848),
    (-.72, .821, .892), (-.43, .826, .905), (-.16, .829, .894),
    (.14, .831, .859), (.44, .826, .820), (.74, .816, .770),
    (1.05, .800, .696), (1.34, .775, .605), (1.62, .735, .490),
    (1.86, .685, .359), (2.05, .590, .238), (2.23, .447, .124),
    (2.36, .277, .060), (2.44, .093, .017),
]


def interpolate(rows, position):
    for start, end in zip(rows, rows[1:]):
        if position <= end[0]:
            blend = (position - start[0]) / (end[0] - start[0])
            return tuple(a + (b - a) * blend for a, b in zip(start[1:], end[1:]))
    return rows[-1][1:]


def hull_point(y, angle, offset=0):
    width, height, centre = interpolate(HULL, y)
    return ((width + offset) * math.cos(angle), y,
            centre + (height + offset) * math.sin(angle))


def trim(builder, points, radius, material, across=(0, 1, 0), sides=4):
    """Sweep a capped bead along a surface seam or frame."""
    path = [Vector(p) for p in points]
    rings = []
    for i, p in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        ref = Vector(across)
        if abs(tangent.dot(ref)) > .95:
            ref = Vector((1, 0, 0))
        u = tangent.cross(ref).normalized()
        v = tangent.cross(u)
        rings.append([p + radius * (u * math.cos(math.tau * k / sides)
                                    + v * math.sin(math.tau * k / sides))
                      for k in range(sides)])
    builder.skin(rings, material)


SILL_START = CANOPY[0][0]
SILL_END = CANOPY[-1][0]
SILL_ROWS = sorted({*(y for y, _, _ in CANOPY), -.24, .29})
COWL_LOWER = 4.13
COWL_UPPER = 4.33
SCOOP_SWELL = [
    (2.54, 0), (2.91, .024), (3.32, .094), (3.70, .148),
    (4.02, .151), (COWL_LOWER, .126), (COWL_UPPER, 0), (4.49, 0),
]


def sill_shape(y):
    width, height, centre = interpolate(HULL, y)
    fraction, _ = interpolate(CANOPY, y)
    edge = math.acos(fraction)
    return width * fraction, centre + height * math.sin(edge) - .017, edge


def hull_ring(y):
    """Loft the shoulders, cockpit tub and belly on shared longitudinal rows."""
    width, sill, edge = sill_shape(min(SILL_END, max(SILL_START, y)))
    in_cockpit = SILL_START <= y <= SILL_END
    shoulder = edge if in_cockpit else math.pi * .25
    ring = [hull_point(y, shoulder * i / 4) for i in range(4)]
    for i in range(9):
        t = i / 8
        angle = shoulder + (math.pi - 2 * shoulder) * t
        x, _, z = hull_point(y, angle)
        if in_cockpit:
            # The outer two vertices are the glass sill. Blend the tub back
            # into the outer loft as the opening narrows at each end.
            depth = min(1, (y - SILL_START) / .45, (SILL_END - y) / .71)
            x = width * math.cos(math.pi * t)
            z = (z - .017) * (1 - depth) + (sill - (sill + .025) * math.sin(math.pi * t)) * depth
        ring.append((x, y, z))
    ring.extend(hull_point(y, math.pi - shoulder * i / 4) for i in (3, 2, 1))

    swell = interpolate(SCOOP_SWELL, y)[0] if 2.54 < y < 4.49 else 0
    for i in range(16):
        angle = math.pi * (1 + i / 16)
        x, _, z = hull_point(y, angle)
        ring.append((x, y, z - swell * math.sin(angle) ** 8))
    if y in (COWL_LOWER, COWL_UPPER):
        # Shape the two rows into the lower and upper halves of a single lip.
        half = -1 if y == COWL_LOWER else 1
        for i in range(9):
            angle = math.pi * i / 8
            arc = math.sin(angle)
            ring[20 + i] = (-.278 * math.cos(angle), 4.169 + half * .026 * arc,
                            -.454 + half * .169 * arc)
    return ring


def hull_loft(m):
    body = fp.Builder()
    bm = body.bm
    paint = body._mi(m['Paint'])
    orange = body._mi(m['Paint2'])
    tub = body._mi(m['DarkMetal'])
    throat = body._mi(m['Rubber'])
    rows = [y for y, *_ in HULL if not SILL_START <= y <= SILL_END]
    rows = sorted({*rows, *SILL_ROWS, -5.098, COWL_LOWER, COWL_UPPER} - {4.30})
    rings = {}
    for y in rows:
        coords = hull_ring(y)
        if y == -5.098:
            coords = [(x * .46, yy, -.06 + (z + .06) * .46) for x, yy, z in coords]
        ring = []
        for i, point in enumerate(coords):
            if y == COWL_UPPER and i in (20, 28):
                ring.append(rings[COWL_LOWER][i])
            else:
                ring.append(bm.verts.new(point))
        rings[y] = ring

    def face(verts, material, smooth=True):
        surface = bm.faces.new(verts)
        surface.material_index = material
        surface.smooth = smooth

    tip = bm.verts.new((0, -5.112, -.06))
    first = rings[rows[0]]
    for i, a in enumerate(first):
        face((tip, a, first[(i + 1) % 32]), orange if 18 <= i < 30 else paint)

    for y0, y1 in zip(rows, rows[1:]):
        a, b = rings[y0], rings[y1]
        for i in range(32):
            if y0 == COWL_LOWER and 20 <= i < 28:
                continue
            j = (i + 1) % 32
            material = paint
            if 18 <= i < 30:
                material = orange
            elif SILL_START <= y0 and y1 <= SILL_END and 4 <= i < 12:
                material = tub
            # The two lip corners are shared by the upper and lower rows.
            face(tuple(dict.fromkeys((a[i], a[j], b[j], b[i]))), material)
    face(tuple(rings[rows[-1]]), paint, smooth=False)

    rim = rings[COWL_LOWER][20:29] + rings[COWL_UPPER][21:28][::-1]
    for scale, reverse, material in [(.89, .009, orange), (.79, -.042, tub),
                                      (.67, -.171, throat)]:
        inner = [bm.verts.new((v.co.x * scale, v.co.y + reverse,
                                -.454 + (v.co.z + .454) * scale))
                 for v in rim]
        for i, a in enumerate(rim):
            j = (i + 1) % len(rim)
            face((a, rim[j], inner[j], inner[i]), material)
        rim = inner
    face(tuple(rim), throat, smooth=False)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return body


def fuselage(m):
    body = hull_loft(m)
    for sign in (-1, 1):
        for y in (-3.65, -2.23, 2.62, 3.96):
            trim(body, [(sign * x, yy, z) for x, yy, z in
                        (hull_point(y, -.66 + .194 * i, .006) for i in range(8))],
                 .007, m['Seam'])
        for y, angle, length, height in [
            (-2.73, .22, .37, .37), (-2.10, -.27, .29, .30),
            (2.77, -.34, .31, .31), (3.31, .43, .38, .37),
            (.55, -.46, .26, .27),
        ]:
            outline = [(length * .5 * f, height * .5 * g) for f, g in [
                (-.78, -1), (.78, -1), (1, -.73), (1, .72),
                (.78, 1), (-.78, 1), (-1, .72), (-1, -.72), (-.78, -1),
            ]]
            points = [hull_point(y + dy, angle + da, .009) for dy, da in outline]
            trim(body, [(sign * x, yy, z) for x, yy, z in points],
                 .0065, m['Seam'], across=(1, 0, 0))
        for y in (3.03, 3.15, 3.27, 3.39, 3.51, 3.63):
            x, yy, z = hull_point(y, 1.09, .006)
            body.sphere(1, (sign * x, yy, z), m['DarkMetal'],
                        (.094, .029, .010), rot=(0, sign * .43, 0), segments=8, rings=4)
    body.fin([(.295, -2.46, 1.56, .122), (.403, -2.73, 1.14, .104),
              (.52, -3.00, .81, .091), (.624, -3.37, .38, .073)],
             m['Paint'], n=9)
    body.fin([(.39, -2.25, .28, .146), (.55, -2.31, .20, .118),
              (.61, -2.40, .08, .095)], m['Paint'], n=6)
    return body


def foil(chord, thickness, fraction):
    return 5 * thickness * chord * (
        .2969 * math.sqrt(fraction) - .1260 * fraction - .3516 * fraction ** 2
        + .2843 * fraction ** 3 - .1036 * fraction ** 4)


def surface_panel(builder, stations, extent, material, sign=1, vertical=False,
                  accent=None, colored_tip=math.inf, colored_leading=False):
    """Skin closed pieces of a shared airfoil, cut in chord at the hinge."""
    count = 8
    steps = [.5 * (1 - math.cos(math.pi * i / count)) for i in range(count + 1)]
    fractions = [(f, 1) for f in steps] + [(f, -1) for f in reversed(steps)]
    rings = []
    for span, leading, centre, chord, thickness in stations:
        front, back = extent(span, leading, chord)
        ring = []
        for step, side in fractions:
            y = front + step * (back - front)
            h = centre + side * foil(chord, thickness, min(1, max(0, (leading - y) / chord)))
            ring.append((h, y, span) if vertical else (sign * span, y, h))
        rings.append(ring)
    first_face = len(builder.bm.faces)
    builder.skin(rings, material)
    if accent is None:
        return
    accent_index = builder._mi(accent)
    # This builder also holds neighbouring panels, so paint only the new skin.
    for face in list(builder.bm.faces)[first_face:]:
        p = face.calc_center_median()
        span = p.z if vertical else abs(p.x)
        if span < stations[0][0] - .001 or span > stations[-1][0] + .001:
            continue
        lead, _, chord, _ = interpolate(stations, span)
        if span > colored_tip or (colored_leading and p.y > lead - chord * .155):
            face.material_index = accent_index


def section(rows, span):
    return (span, *interpolate(rows, span))


def span_slice(rows, start, end):
    return [section(rows, start), *[s for s in rows if start < s[0] < end],
            section(rows, end)]


def lifting_surfaces(body, m):
    controls = []
    for rows, specs, orange_at in [
        (WING, [('Flap', 1.24, 2.90, -1.095, -.560),
                ('Aileron', 2.94, 4.96, -.547, -.060)], 4.89),
        (TAIL, [('Elevator', .43, 2.09, -4.51, -4.56)], 2.06),
        (FIN, [('Rudder', .49, 1.97, -4.71, -4.85)], 1.84),
    ]:
        vertical = rows is FIN
        for sign in ((1,) if vertical else (1, -1)):
            cursor = rows[0][0]
            for name, start, end, hinge_start, hinge_end in specs:
                if cursor < start:
                    surface_panel(body, span_slice(rows, cursor, start),
                                  lambda s, le, c: (le, le - c), m['Paint'], sign, vertical,
                                  m['Paint2'], orange_at, vertical)

                def hinge(s):
                    return hinge_start + (s - start) / (end - start) * (hinge_end - hinge_start)

                stations = span_slice(rows, start, end)
                surface_panel(body, stations, lambda s, le, c: (le, hinge(s) + .009),
                              m['Paint'], sign, vertical, m['Paint2'], orange_at, vertical)
                moving = fp.Builder()
                surface_panel(moving, span_slice(rows, start + .012, end - .012),
                              lambda s, le, c: (hinge(s) - .009, le - c),
                              m['Paint'], sign, vertical, m['Paint2'], orange_at)
                zh0, zh1 = stations[0][2], stations[-1][2]
                start_pt = (0, hinge_start, start) if vertical else (sign * start, hinge_start, zh0)
                end_pt = (0, hinge_end, end) if vertical else (sign * end, hinge_end, zh1)
                axis = Vector(end_pt) - Vector(start_pt)
                if sign < 0:
                    axis.negate()
                controls.append((name if vertical else name + ('R' if sign > 0 else 'L'),
                                 moving, start_pt, axis))
                cursor = end
            surface_panel(body, span_slice(rows, cursor, rows[-1][0]),
                          lambda s, le, c: (le, le - c), m['Paint'], sign, vertical,
                          m['Paint2'], orange_at, vertical)

    for sign in (-1, 1):
        lamp = m['GlowGreen' if sign == 1 else 'GlowRed']
        body.sphere(1, (sign * 5.185, .378, -.288), lamp, (.061, .081, .031),
                    segments=10, rings=6)
        for span in (1.43, 2.04, 3.40):
            le, height, chord, _ = interpolate(WING, span)
            body.sphere(1, (sign * span, le - chord * .57, height - .078),
                        m['Paint'], (.084, .245, .083), segments=10, rings=6)
        for span in (1.34, 4.13):
            le, height, chord, thickness = interpolate(WING, span)
            y = le - chord * .37
            z = height + foil(chord, thickness, .37)
            trim(body, [(sign * (span + .058 * math.cos(math.tau * i / 12)),
                         y + .058 * math.sin(math.tau * i / 12), z + .004)
                        for i in range(13)], .006, m['Seam'])
    return controls


def canopy_point(y, angle, offset=0):
    width, sill, _ = sill_shape(y)
    _, rise = interpolate(CANOPY, y)
    if y in (SILL_START, SILL_END):
        rise = 0
    return ((width + offset) * math.cos(angle), y,
            sill + (rise + offset) * math.sin(angle))


def cockpit(body, m):
    canopy = fp.Builder()
    angles = [math.pi * i / 22 for i in range(23)]
    canopy.skin([[canopy_point(y, a) for a in angles] for y in SILL_ROWS],
                m['Glass'], caps=False, closed=False)
    for edge in (0, math.pi):
        trim(canopy, [canopy_point(y, edge, .004) for y in SILL_ROWS],
             .028, m['Seam'], across=(0, 0, 1))
        trim(canopy, [canopy_point(y, edge, .010) for y in SILL_ROWS],
             .016, m['Paint'], across=(0, 0, 1))
    for y, radius in [(-1.86, .018), (.06, .030), (2.24, .016)]:
        trim(canopy, [canopy_point(y, a, .002) for a in angles], radius, m['Paint'])
    for y in (SILL_START, SILL_END):
        trim(canopy, [canopy_point(y, a) for a in (0, math.pi)], .012, m['Seam'])

    body.box((.70, 2.88, .115), (0, -.05, .012), m['DarkMetal'], bevel=.052)
    for y, lift in [(-1.06, .12), (.78, 0)]:
        body.box((.48, .53, .13), (0, y + .03, .12 + lift), m['DarkMetal'], bevel=.055)
        body.box((.42, .17, .63), (0, y - .23, .43 + lift), m['DarkMetal'],
                 rot=(.18, 0, 0), bevel=.065, taper=(.81, .95))
        body.box((.26, .146, .17), (0, y - .185, .744 + lift), m['Rubber'], bevel=.05)
        body.sphere(1, (0, y + .008, .427 + lift), m['Suit'],
                    (.206, .159, .295), rot=(.19, 0, 0), segments=14, rings=9)
        for sign in (-1, 1):
            body.sphere(1, (sign * .112, y + .215, .23 + lift), m['Suit'],
                        (.107, .264, .097), segments=10, rings=6)
            body.beam((sign * .167, y - .005, .59 + lift),
                      (sign * .223, y + .12, .363 + lift), .081, m['Suit'], 12)
            body.beam((sign * .223, y + .10, .365 + lift),
                      (sign * .123, y + .33, .405 + lift), .060, m['Suit'], 12)
            body.sphere(.054, (sign * .12, y + .342, .41 + lift), m['DarkMetal'],
                        segments=8, rings=5)
            for offset in (-.001, .029):
                trim(body, [(sign * (.106 + offset), y - .05, .66 + lift),
                            (sign * (.104 + offset), y + .082, .615 + lift),
                            (sign * (.082 + offset), y + .155, .45 + lift),
                            (sign * (.078 + offset), y + .143, .37 + lift)],
                     .012, m['Seam'], across=(1, 0, 0))
        head = .803 + lift
        body.beam((0, y + .023, .60 + lift), (0, y + .035, head), .083, m['Suit'], 12)
        body.sphere(1, (0, y + .03, head), m['Helmet'], (.155, .164, .179),
                    segments=18, rings=11)
        body.sphere(1, (0, y + .133, head + .014), m['DarkMetal'], (.138, .082, .085),
                    rot=(.16, 0, 0), segments=14, rings=9)
        body.sphere(1, (0, y + .138, head - .071), m['Rubber'], (.089, .073, .054),
                    segments=10, rings=6)
        body.box((.54, .33, .23), (0, y + .79, .32 + lift), m['DarkMetal'],
                 rot=(-.12, 0, 0), bevel=.061)
        for x in (-.138, .138):
            body.box((.177, .032, .108), (x, y + .631, .351 + lift),
                     m['Seam'], rot=(-.15, 0, 0), bevel=.012)
            body.box((.133, .021, .073), (x, y + .612, .357 + lift),
                     m['Rubber'], rot=(-.15, 0, 0), bevel=.008)
        body.beam((0, y + .26, .20 + lift), (0, y + .29, .41 + lift),
                  .026, m['DarkMetal'], 10)
    return canopy


def powerplant(body, m):
    # The mirrored pipes run rearward along the cowl and have recessed ends.
    exhaust = fp.Builder()
    exhaust.sphere(1, (.493, 3.61, -.105), m['DarkMetal'], (.083, .329, .127),
                   rot=(0, 0, -.17), segments=14, rings=8)
    exhaust.sphere(1, (.503, 3.57, -.115), m['Metal'], (.094, .260, .101),
                   rot=(0, 0, .22), segments=12, rings=7)
    pipe = fp.Builder()
    direction = Vector((.37, -1, -.04)).normalized()
    mouth = Vector((.641, 3.34, -.121))
    centre = mouth - direction * .312
    radial = direction.cross(Vector((0, 0, 1))).normalized()
    up = radial.cross(direction).normalized()
    profile = [(0, .054), (.09, .084), (.225, .087), (.296, .083),
               (.312, .078), (.313, .064), (.278, .059), (.229, .057), (.162, .052)]
    pipe.skin([[centre + direction * distance + radius *
                (radial * math.cos(math.tau * i / 16) + up * math.sin(math.tau * i / 16))
                for i in range(16)] for distance, radius in profile], m['ExhaustMetal'])
    dark_index = pipe._mi(m['DarkMetal'])
    for face in pipe.bm.faces:
        delta = face.calc_center_median() - centre
        if delta.dot(direction) > .15 and delta.cross(direction).length < .065:
            face.material_index = dark_index
    exhaust.add(pipe)
    body.add(exhaust)
    body.add(exhaust, scale=(-1, 1, 1))

    along_y = (-math.pi / 2, 0, 0)
    body.cylinder(.234, .13, (0, 4.614, -.085), m['DarkMetal'], along_y, segments=24)
    prop = fp.Builder()
    prop.lathe([(.225, -.061), (.257, -.016), (.258, .054), (.249, .15),
                (.224, .244), (.174, .353), (.113, .448), (.053, .523), (.008, .567)],
               m['Metal'], (0, 4.682, -.085), along_y, segments=28)
    blade_profile = [
        (.178, .127, .000, .105), (.253, .176, -.026, .115),
        (.370, .233, -.060, .077), (.544, .256, -.089, .049),
        (.755, .224, -.116, .036), (.987, .183, -.136, .026),
        (1.216, .141, -.155, .020), (1.285, .126, -.159, .018),
        (1.318, .111, -.159, .015), (1.365, .086, -.158, .012),
        (1.390, .041, -.158, .008), (1.395, .018, -.158, .007),
    ]
    for index in range(5):
        angle = math.tau * index / 5
        radial = Vector((math.sin(angle), 0, math.cos(angle)))
        tangent = Vector((math.cos(angle), 0, -math.sin(angle)))
        blade = fp.Builder()
        blade.skin([[(Vector((0, 4.741 + sweep + depth * math.sin(math.tau * i / 10), -.085))
                      + radial * radius + tangent * (chord * .5 * math.cos(math.tau * i / 10)))
                     for i in range(10)] for radius, chord, sweep, depth in blade_profile],
                    m['DarkMetal'])
        tip_index = blade._mi(m['Helmet'])
        for face in blade.bm.faces:
            d = (face.calc_center_median() - Vector((0, 4.741, -.085))).dot(radial)
            if 1.272 < d < 1.363:
                face.material_index = tip_index
        prop.add(blade)
    return prop


def landing_gear(top, wheel, main, m):
    gear = fp.Builder()
    x, y, z = wheel
    r, width = (.305, .106) if main else (.239, .076)
    knee = Vector((x, y + (.10 if main else -.111), z + .31))
    attach = Vector(top)
    gear.beam(attach, knee, .085 if main else .072, m['Metal'], 12, radius2=.061)
    collar = attach.lerp(knee, .51)
    gear.beam(collar, collar.lerp(knee, .26), .091, m['DarkMetal'], 12)
    gear.beam(knee, (x, y, z + r * .48), .048, m['Metal'], 12)
    strut_back = attach + Vector((-.22 if main else 0, -.45, .038))
    joint = knee + Vector((0, -.037, .064))
    gear.beam(strut_back, strut_back.lerp(joint, .54), .056, m['DarkMetal'], 9)
    gear.beam(strut_back.lerp(joint, .50), joint, .036, m['Metal'], 9)
    gear.beam(attach + Vector((0, .093, -.071)), knee + Vector((0, .061, -.025)),
              .016, m['Rubber'], 6)
    gear.beam(knee + Vector((0, .061, -.025)), (x, y + .094, z + .04), .014,
              m['Rubber'], 6)

    for sign in (-1, 1):
        side = x + sign * (width + .019)
        gear.beam((x, y, z + r * .56), (side, y, z + r * .48), .041, m['Metal'], 8)
        gear.beam((side, y, z + r * .51), (side, y, z), .039, m['Metal'], 8)
    gear.beam((x - width - .047, y, z), (x + width + .047, y, z), .045, m['DarkMetal'], 10)

    along_x = (0, math.pi / 2, 0)
    tire = [(a * r, b * width) for a, b in [
        (.57, -.87), (.84, -1), (.94, -.855), (.982, -.63),
        (1, -.37), (1, .37), (.982, .63), (.94, .855), (.84, 1), (.57, .87),
    ]]
    gear.lathe(tire, m['Rubber'], wheel, along_x, segments=24)
    gear.cylinder(r * .614, width * 1.84, wheel, m['DarkMetal'], along_x, segments=18)
    for sign in (-1, 1):
        hub_x = x + sign * width * .935
        gear.lathe([(r * a, width * sign * b) for a, b in
                    [(.59, -.04), (.58, .095), (.51, .105), (.43, .06), (.21, .04)]],
                   m['Metal'], (hub_x, y, z), along_x, segments=18)
        for i in range(6):
            angle = math.tau * i / 6
            gear.cylinder(.0105, .011, (hub_x + sign * width * .11,
                          y + r * .328 * math.cos(angle), z + r * .328 * math.sin(angle)),
                          m['DarkMetal'], along_x, segments=5)

    outline = [(-.31, -.04), (-.235, -.32), (.15, -.27), (.31, -.096),
               (.29, .17), (.16, .279), (-.20, .24)]
    if main:
        gear.prism(outline, .045, m['Paint'], (top[0] + .11, top[1] + .005, top[2] - .23),
                   rot=(math.pi / 2, .13, math.pi / 2), bevel=.016)
        gear.beam(attach, (top[0] + .115, top[1] - .086, top[2] - .15),
                  .041, m['DarkMetal'], 10)
    else:
        for sign in (-1, 1):
            gear.prism([(a * .71, b * .64) for a, b in outline], .033, m['Paint2'],
                       (sign * .171, top[1] - .133, top[2] - .143),
                       rot=(math.pi / 2, sign * .20, math.pi / 2), bevel=.010)
            gear.beam(attach + Vector((0, -.10, .008)),
                      (sign * .17, top[1] - .235, top[2] - .085), .026, m['Metal'], 10)
    return gear


def plane_trainer():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal, emit, alpha)
         for name, color, rough, metal, emit, alpha in [
             ('Paint', '#e9e3d5', .38, .08, 0, 1),
             ('Paint2', '#e76720', .35, .10, 0, 1),
             ('Glass', '#95b4c4', .17, .06, 0, .35),
             ('Metal', '#a9a9a3', .34, .68, 0, 1),
             ('DarkMetal', '#30383c', .40, .35, 0, 1),
             ('Rubber', '#222425', .75, 0, 0, 1),
             ('GlowRed', '#e86b50', .28, .08, .55, 1),
             ('GlowGreen', '#6acf99', .28, .08, .55, 1),
             ('Helmet', '#d5d3c5', .45, .05, 0, 1),
             ('Suit', '#77745a', .83, 0, 0, 1),
             ('ExhaustMetal', '#8d765a', .38, .64, 0, 1),
             ('Seam', '#8d8980', .60, .16, 0, 1),
         ]}
    body = fuselage(m)
    controls = lifting_surfaces(body, m)
    canopy = cockpit(body, m)
    prop = powerplant(body, m)

    root = fp.node('Body', body)
    fp.node('Canopy', canopy, pivot=(0, -1.94, .32), parent=root)
    fp.node('Prop', prop, pivot=(0, 4.682, -.085), parent=root)
    for name, builder, pivot, axis in controls:
        fp.node(name, builder, pivot=pivot, axis=axis, parent=root)

    front = (0, 2.92, -.49)
    fp.node('GearF', landing_gear(front, (0, 3.08, -1.591), False, m),
            pivot=front, axis=(1, 0, 0), parent=root)
    main = (1.38, -.56, -.573)
    gear = landing_gear(main, (1.79, -.83, -1.525), True, m)
    fp.node('GearR', gear, pivot=main, axis=(1, 0, 0), parent=root)
    fp.node('GearL', fp.Builder().add(gear, scale=(-1, 1, 1)),
            pivot=(-main[0], main[1], main[2]), axis=(1, 0, 0), parent=root)

    for name, loc in [
        ('Gun_1', (0, 4.62, -.319)), ('Cam_cockpit', (0, .996, .827)),
        ('Exhaust_1', (.645, 3.34, -.121)),
        ('Trail_L', (-5.24, -.161, -.316)), ('Trail_R', (5.24, -.161, -.316)),
        ('Hardpoint_1', (-3.40, -.217, -.583)), ('Hardpoint_2', (-2.04, -.419, -.653)),
        ('Hardpoint_3', (2.04, -.419, -.653)), ('Hardpoint_4', (3.40, -.217, -.583)),
    ]:
        fp.empty(name, loc, parent=root)
    fp.finish('plane_trainer')


if __name__ == '__main__':
    plane_trainer()
