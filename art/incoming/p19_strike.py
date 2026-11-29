"""Original twin-engine strike aircraft for Packet Squadron."""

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


TURN = math.tau
ALONG_Y = (-math.pi / 2, 0, 0)
ALONG_X = (0, math.pi / 2, 0)
HULL = [
    (-7.76, .09, .10, .18, 2.0), (-7.61, .23, .19, .16, 2.2),
    (-7.32, .36, .28, .12, 2.4), (-6.91, .48, .35, .08, 2.6),
    (-6.35, .61, .43, .04, 2.7), (-5.70, .72, .52, .02, 2.7),
    (-5.00, .86, .63, .00, 2.8), (-4.30, .98, .70, -.01, 2.9),
    (-3.55, 1.03, .73, -.03, 3.0), (-2.82, 1.05, .77, -.07, 3.0),
    (-2.16, 1.07, .82, -.09, 3.1), (-1.42, 1.10, .88, -.10, 3.2),
    (-.64, 1.11, .92, -.11, 3.2), (.16, 1.10, .94, -.12, 3.2),
    (1.03, 1.06, .94, -.12, 3.1), (1.57, 1.02, .88, -.13, 3.0),
    (2.02, .98, .77, -.14, 3.0), (2.53, .94, .74, -.14, 3.0),
    (3.15, .91, .73, -.14, 2.9), (3.81, .87, .71, -.13, 2.9),
    (4.44, .81, .68, -.13, 2.8), (4.96, .77, .66, -.15, 2.8),
    (5.43, .71, .62, -.17, 2.8), (5.91, .66, .57, -.19, 2.8),
    (6.36, .60, .51, -.21, 2.7), (6.72, .54, .44, -.24, 2.7),
    (7.04, .46, .36, -.27, 2.6), (7.29, .35, .29, -.31, 2.5),
    (7.48, .24, .20, -.36, 2.4), (7.56, .12, .11, -.40, 2.3),
]

# Stations are span (or height), leading-edge Y, centre Z (or lateral X),
# full chord and thickness ratio. The control bays use a straight hinge.
WING = [
    (.44, 2.05, -.49, 4.85, .145),
    (.84, 1.92, -.50, 4.72, .142),
    (1.34, 1.55, -.51, 4.20, .136),
    (2.57, 1.430186, -.470374, 3.83, .133),
    (3.86, 1.303122, -.428814, 3.44, .127),
    (5.22, 1.17, -.385, 3.03, .119),
    (5.35, 1.16, -.381, 3.00, .118),
    (6.65, 1.007229, -.299869, 2.51, .113),
    (8.09, .84, -.21, 1.97, .109),
    (8.29, .77, -.195, 1.80, .107),
    (8.44, .64, -.18, 1.54, .105),
    (8.50, .45, -.175, 1.18, .090),
]
TAIL = [
    (.04, -5.38, .20, 2.31, .128),
    (.69, -5.52, .22, 2.18, .124),
    (1.89, -5.77, .25, 1.93, .116),
    (3.09, -6.02, .28, 1.68, .108),
    (3.43, -6.10, .29, 1.55, .103),
    (3.70, -6.23, .30, 1.33, .096),
    (3.80, -6.38, .30, 1.08, .090),
]
FIN = [
    (.19, -5.79, 3.42, 1.91, .139),
    (.35, -5.72, 3.43, 2.10, .137),
    (.54, -5.72, 3.45, 2.16, .129),
    (1.21, -6.00, 3.52, 1.91, .120),
    (1.88, -6.28, 3.59, 1.66, .111),
    (2.55, -6.56, 3.66, 1.41, .102),
    (2.65, -6.65, 3.67, 1.30, .095),
    (2.72, -6.82, 3.68, 1.07, .089),
]


def outline_point(station, fraction, upper, side, vertical):
    span, leading, centre, chord, ratio = station
    t = fraction
    thickness = 0.0
    if 0 < t < 1:
        thickness = 5 * ratio * chord * (
            .2969 * math.sqrt(t) - .1260 * t - .3516 * t**2
            + .2843 * t**3 - .1036 * t**4
        )
    offset = thickness if upper else -thickness
    y = leading - chord * t
    if vertical:
        return (side * (centre + offset), y, span)
    return (side * span, y, centre + offset)


def section_schedule(start, end, count):
    return [start + (end - start) * .5 * (1 - math.cos(math.pi * i / count))
            for i in range(count + 1)]


def clipped_stations(stations, start, stop, clearance):
    """Interpolate end sections so each control clears its side walls."""
    def inset(edge, neighbour):
        fraction = clearance / abs(neighbour[0] - edge[0])
        return tuple(a + (b - a) * fraction for a, b in zip(edge, neighbour))

    return [inset(stations[start], stations[start + 1]),
            *stations[start + 1:stop],
            inset(stations[stop], stations[stop - 1])]


def airframe_surface(builder, stations, bays, hinge, side, vertical,
                     paint, accent, accent_from):
    """Build a closed airfoil with cutouts and solid hinge and end walls."""
    fore_steps = 10
    fractions = (section_schedule(0.0, hinge, fore_steps)
                 + section_schedule(hinge, 1.0, 6)[1:])
    last = len(fractions) - 1
    start_edges = {start for start, stop in bays}
    stop_edges = {stop for start, stop in bays}
    open_bays = {i for start, stop in bays for i in range(start, stop)}

    def register(verts, material, smooth=False):
        face = builder.bm.faces.new(list(dict.fromkeys(verts)))
        face.material_index = builder._mi(material)
        face.smooth = smooth
        faces.append(face)

    faces = []
    sections = []
    for station in stations:
        upper = [builder.bm.verts.new(outline_point(station, t, True, side, vertical))
                 for t in fractions]
        lower = [upper[0]] + [
            builder.bm.verts.new(outline_point(station, t, False, side, vertical))
            for t in fractions[1:-1]
        ] + [upper[-1]]
        sections.append((upper, lower))

    for i, ((upper_a, lower_a), (upper_b, lower_b)) in enumerate(
            zip(sections, sections[1:])):
        material = accent if i >= accent_from else paint
        cutout = i in open_bays
        for j in range(fore_steps if cutout else last):
            register((upper_a[j], upper_a[j + 1], upper_b[j + 1], upper_b[j]),
                     material, True)
            register((lower_b[j], lower_b[j + 1], lower_a[j + 1], lower_a[j]),
                     material, True)
        if cutout:
            j = fore_steps
            register((upper_a[j], upper_b[j], lower_b[j], lower_a[j]), accent)

    for i, (upper, lower) in enumerate(sections):
        material = accent if i >= accent_from else paint
        if i in (0, len(stations) - 1):
            j_start = 0
        elif i in start_edges or i in stop_edges:
            j_start = fore_steps
        else:
            continue
        for j in range(j_start, last):
            register((upper[j], lower[j], lower[j + 1], upper[j + 1]), material)

    unused = {vert for upper, lower in sections for vert in upper + lower[1:-1]
              if not vert.link_edges}
    for vert in unused:
        builder.bm.verts.remove(vert)
    bmesh.ops.recalc_face_normals(builder.bm, faces=faces)


def control(name, stations, start, stop, hinge, side, vertical, material, parent):
    clipped = clipped_stations(stations, start, stop, .029 if vertical else .034)
    fractions = section_schedule(hinge + .009, 1.0, 8)
    rings = []
    for station in clipped:
        ring = [outline_point(station, t, True, side, vertical) for t in fractions]
        ring.extend(outline_point(station, t, False, side, vertical)
                    for t in reversed(fractions[:-1]))
        rings.append(ring)
    skin = fp.Builder().skin(rings, material)
    a, b = (Vector(outline_point(section, hinge, True, side, vertical))
            + Vector(outline_point(section, hinge, False, side, vertical))
            for section in (clipped[0], clipped[-1]))
    a *= .5
    b *= .5
    axis = b - a
    if not vertical and side < 0:
        axis.negate()
    fp.node(name, skin, pivot=(a + b) * .5, axis=axis, parent=parent)


def trim(builder, points, radius, material, segments=8):
    centres = [Vector(p) for p in points]
    rings = []
    for i, centre in enumerate(centres):
        tangent = (centres[min(i + 1, len(centres) - 1)] - centres[max(i - 1, 0)]).normalized()
        guide = Vector((0, 0, 1) if abs(tangent.z) < .88 else (1, 0, 0))
        u = tangent.cross(guide).normalized()
        v = tangent.cross(u)
        rings.append([centre + radius * (u * math.cos(a) + v * math.sin(a))
                      for a in (TURN * k / segments for k in range(segments))])
    builder.skin(rings, material)


def engine(builder, side, paint, accent, metal, dark):
    x, z = side * 1.62, .82
    # Start at the recessed inlet bulkhead, wrap the nacelle, and return
    # inside the exhaust. The mouth rings remain open in both directions.
    profile = [
        (-2.33, .623, dark), (-2.18, .628, dark), (-1.98, .643, dark),
        (-1.81, .669, metal), (-1.70, .703, metal), (-1.66, .741, metal),
        (-1.70, .782, metal), (-1.82, .822, paint), (-2.04, .857, paint),
        (-2.39, .890, paint), (-2.91, .900, paint), (-3.97, .862, paint),
        (-4.52, .814, paint), (-5.05, .755, paint),
        (-5.44, .702, paint), (-5.72, .664, accent), (-5.92, .644, accent),
        (-6.04, .639, metal), (-6.43, .587, metal),
        (-6.53, .559, metal), (-6.55, .536, dark), (-6.45, .511, dark),
        (-6.25, .485, dark), (-6.02, .452, dark), (-5.91, .448, dark),
    ]
    segments = 32
    angles = [TURN * i / segments for i in range(segments)]
    rings = [[builder.bm.verts.new((x + r * math.cos(a), y, z + r * math.sin(a)))
              for a in angles] for y, r, _ in profile]
    faces = []
    for i, (fore, aft) in enumerate(zip(rings, rings[1:])):
        material = builder._mi(profile[i][2])
        for j in range(segments):
            k = (j + 1) % segments
            face = builder.bm.faces.new((fore[j], fore[k], aft[k], aft[j]))
            face.material_index = material
            face.smooth = True
            faces.append(face)
    for ring in (rings[0], rings[-1]):
        face = builder.bm.faces.new(ring)
        face.material_index = builder._mi(dark)
        faces.append(face)
    bmesh.ops.recalc_face_normals(builder.bm, faces=faces)

    builder.lathe([(.178, -2.36), (.176, -2.20), (.124, -2.08), (.038, -2.02)],
                  metal, (x, 0, z), ALONG_Y, segments=20)
    for i in range(18):
        a = TURN * i / 18
        blade = []
        for radius, twist, y in ((.151, 0, -2.172), (.414, .146, -2.200),
                                  (.632, .295, -2.223)):
            blade.append([(x + radius * math.cos(angle), y + offset,
                           z + radius * math.sin(angle))
                          for angle, offset in ((a + twist, 0), (a + twist + .115, -.022),
                                                (a + twist + .107, -.043), (a + twist, -.035))])
        builder.skin(blade, metal)

    builder.lathe([(.225, -5.89), (.227, -6.04), (.173, -6.17), (.111, -6.22)],
                  dark, (x, 0, z), ALONG_Y, segments=16)
    for i in range(12):
        angle = TURN * i / 12
        points = [(x + r * math.cos(angle), y, z + r * math.sin(angle))
                  for r, y in ((.645, -5.94), (.631, -6.12), (.591, -6.43))]
        trim(builder, points, .015, dark, segments=6)

    # A long blended shoulder carries the pod, keeping the intake clear.
    fairing = fp.Builder().loft([
        (-5.86, .23, .15, .36, 2.3), (-5.58, .45, .22, .43, 2.5),
        (-5.12, .61, .28, .47, 2.7), (-4.49, .68, .34, .50, 2.8),
        (-3.70, .70, .37, .50, 2.8), (-2.94, .66, .33, .46, 2.7),
        (-2.46, .55, .26, .39, 2.6), (-2.10, .38, .16, .32, 2.5),
        (-1.90, .13, .08, .28, 2.3),
    ], paint, segments=16)
    builder.add(fairing, offset=(side * .91, 0, 0))


def cockpit(body, paint, accent, glass, dark, helmet):
    # Longitudinal stations of the glazing: Y, half-width, sill, rise.
    stations = [
        (1.36, .25, .570, .08), (1.52, .42, .604, .23),
        (1.76, .56, .618, .42), (2.06, .64, .594, .62),
        (2.40, .68, .564, .77), (2.75, .69, .549, .83),
        (3.12, .68, .547, .85), (3.48, .65, .547, .83),
        (3.83, .61, .541, .77), (4.14, .56, .529, .66),
        (4.45, .50, .517, .52), (4.72, .43, .503, .35),
        (4.96, .34, .496, .18), (5.15, .22, .482, .06),
        (5.22, .13, .466, .027),
    ]

    def arch(station, count, raised=0.0):
        y, width, sill, rise = station
        return [((width + raised) * math.cos(a), y,
                 sill + (rise + raised) * math.sin(a)**.9)
                for a in (math.pi * i / count for i in range(count + 1))]

    glazing = fp.Builder().skin([arch(station, 22) for station in stations], glass)
    for side in (-1, 1):
        trim(body, [(side * w * .95, y, z - .067) for y, w, z, _ in stations],
             .053, paint, segments=6)
        trim(glazing, [(side * w, y, z - .009) for y, w, z, _ in stations],
             .035, accent, segments=6)
    for index, radius in ((1, .042), (9, .030)):
        trim(glazing, arch(stations[index], 14, .006), radius, accent, segments=6)
    body.box((.50, .54, .29), (0, 2.83, .61), dark, bevel=.065, segments=2)
    body.box((.51, .21, .53), (0, 2.59, .88), dark, rot=(-.11, 0, 0),
             bevel=.067, segments=2)
    body.box((.72, .64, .18), (0, 4.18, .60), accent, bevel=.058, segments=2)
    body.box((.44, .24, .10), (0, 4.39, .72), paint, bevel=.031, segments=2)
    body.sphere(1, (0, 3.02, .81), accent, (.235, .205, .256), segments=16, rings=8)
    body.sphere(1, (0, 3.18, 1.133), helmet, (.145, .156, .173), segments=20, rings=12)
    body.sphere(1, (0, 3.258, 1.141), dark, (.129, .098, .096), segments=16, rings=10)
    return glazing


def nose_cannon(body, metal, dark):
    body.lathe([(.165, 7.32), (.167, 7.51), (.144, 7.67),
                (.142, 7.85), (.117, 7.88)], dark,
               (0, 0, -.43), ALONG_Y, segments=20)
    body.cylinder(.146, .057, (0, 7.74, -.43), metal, ALONG_Y, segments=20)
    for i in range(6):
        a = TURN * i / 6
        x, z = .106 * math.cos(a), -.43 + .106 * math.sin(a)
        body.lathe([(.035, 7.57), (.033, 7.89), (.041, 7.91),
                    (.041, 7.985), (.037, 8.00), (.025, 8.00),
                    (.022, 7.975), (.022, 7.91)],
                   metal, (x, 0, z), ALONG_Y, segments=12)


def tire(gear, x, y, z, radius, half_width, rubber, metal, dark, tread_segments):
    cross_section = [
        (.54, -1.03), (.78, -1.10), (.93, -.94), (1., -.61),
        (1., -.18), (.982, -.105), (.982, .105), (1., .18),
        (1., .61), (.93, .94), (.78, 1.10), (.54, 1.03),
    ]
    gear.lathe([(r * radius, axle * half_width) for r, axle in cross_section],
               rubber, (x, y, z), ALONG_X, segments=tread_segments)
    for side in (-1, 1):
        gear.lathe([(radius * r, half_width * side * offset) for r, offset in
                    ((.58, .97), (.53, 1.105), (.43, 1.136), (.24, 1.19))],
                   metal, (x, y, z), ALONG_X, segments=16)
        gear.cylinder(radius * .21, .037, (x + half_width * side * 1.21, y, z),
                      dark, ALONG_X, segments=12)
    outer = math.copysign(1, x)
    for i in range(5):
        a = TURN * i / 5
        gear.cylinder(radius * .041, .025,
                      (x + half_width * outer * 1.14, y + radius * .367 * math.cos(a),
                       z + radius * .367 * math.sin(a)),
                      dark, ALONG_X, segments=5)


def landing_gear(body, paint, metal, dark, rubber):
    for side, suffix in ((-1, 'L'), (1, 'R')):
        gear = fp.Builder()
        pivot = (side * 1.85, .02, -.61)
        knuckle = (side * 1.91, -.16, -1.37)
        axle = (side * 2.00, -.29, -1.74)
        gear.beam(pivot, knuckle, .135, dark, segments=16, radius2=.103)
        gear.beam(knuckle, axle, .072, metal, segments=16)
        gear.beam((side * 1.27, -.56, -.65), knuckle, .057, metal, segments=10)
        gear.beam((side * 1.89, .56, -.74), knuckle, .056, dark, segments=10)
        gear.beam((side * 1.83, axle[1], axle[2]), (side * 2.15, axle[1], axle[2]),
                  .110, dark, segments=16)
        tire(gear, *axle, .54, .172, rubber, metal, dark, tread_segments=24)
        gear.box((.085, 1.06, .51), (side * 1.54, -.013, -.95), paint,
                 rot=(-.10, side * -.28, 0), bevel=.045, segments=2, taper=(.86, .91))
        trim(gear, [(side * 1.95, .11, -.69), (side * 1.99, -.02, -.91),
                    (side * 2.00, -.08, -1.19), (side * 1.99, -.10, -1.40),
                    (side * 1.91, -.26, -1.65)], .019, rubber)
        fp.node('Gear' + suffix, gear, pivot=pivot, axis=(1, 0, 0), parent=body)

    gear = fp.Builder()
    pivot = (0, 5.07, -.65)
    joint = (0, 5.00, -1.43)
    axle_y, axle_z = 4.76, -1.89
    gear.beam(pivot, joint, .102, dark, segments=16, radius2=.079)
    gear.beam(joint, (0, axle_y, axle_z), .061, metal, segments=16)
    gear.beam((0, 4.26, -.73), joint, .051, dark, segments=12)
    gear.beam((-.31, axle_y, axle_z), (.31, axle_y, axle_z), .075, metal, segments=14)
    for side in (-1, 1):
        tire(gear, side * .189, axle_y, axle_z, .39, .102, rubber, metal, dark,
             tread_segments=20)
        gear.box((.054, .79, .39), (side * .27, 4.98, -.93), paint,
                 rot=(.13, side * -.31, 0), bevel=.029, segments=2, taper=(.90, .92))
    fp.node('GearF', gear, pivot=pivot, axis=(1, 0, 0), parent=body)


def hard_surface_details(body, paint, accent, metal, dark, red, green):
    for side, light in ((-1, red), (1, green)):
        # Narrow wing-root blend and an outboard navigation-light housing.
        glove = [(.67, 2.48, -.40, 5.15, .118), (.95, 2.35, -.43, 4.62, .111),
                 (1.24, 1.83, -.44, 3.06, .108), (1.66, 1.42, -.47, 2.25, .074)]
        body.wing([(side * x, y, z, c, t) for x, y, z, c, t in glove], paint, n=8)
        body.sphere(1, (side * 8.37, .57, -.121), accent,
                    (.105, .147, .057), segments=12, rings=8)
        body.sphere(1, (side * 8.42, .59, -.093), light,
                    (.056, .094, .038), segments=12, rings=8)
        body.beam((side * 8.22, -.77, -.19), (side * 8.29, -1.07, -.19),
                  .013, dark, segments=8, radius2=.005)

        # Pylon coordinates are X, wing mounting height, and fore/aft extent.
        for span, top, leading, chord in ((2.27, -.671, .83, 1.50),
                                          (4.62, -.565, .65, 1.18),
                                          (6.94, -.389, .48, .90)):
            x = side * span
            body.fin([(top - .47, leading - .28, chord - .30, .18),
                      (top - .40, leading - .19, chord - .19, .20),
                      (top - .24, leading - .10, chord - .06, .22),
                      (top, leading, chord, .19)], accent, x=x, n=8)
            body.box((.21, chord * .72, .082), (x, leading - chord * .57, top - .445),
                     metal, bevel=.030)

        for y in (-.95, -.85, -.75, -.65, -.55, -.45):
            pts = [(side * x, y + dy, z) for x, dy, z in
                   ((1.092, -.043, -.335), (1.107, -.021, -.272),
                    (1.112, .003, -.210), (1.107, .025, -.157))]
            trim(body, pts, .018, dark, segments=5)
        for y in (5.48, 5.65, 5.82, 5.99, 6.16, 6.33):
            width = .71 - (y - 5.43) * .114
            body.sphere(1, (side * width, y, -.245), metal,
                        (.025, .023, .023), segments=8, rings=4)
        for i in range(14):
            s = i / 13
            x, y = 2.22 + 4.91 * s, -.15 + .17 * s
            # Interpolate each fastener to the actual upper wing skin.
            for a, b in zip(WING, WING[1:]):
                if a[0] <= x <= b[0]:
                    f = (x - a[0]) / (b[0] - a[0])
                    station = tuple(v + (w - v) * f for v, w in zip(a, b))
                    break
            point = outline_point(station, (station[1] - y) / station[3], True, side, False)
            body.cylinder(.022, .032, (point[0], point[1], point[2] - .011),
                          metal, segments=7)

    body.fin([(.64, -.63, .49, .21), (.76, -.72, .39, .17),
              (1.02, -.92, .17, .15), (1.07, -.99, .09, .13)], accent, n=8)
    body.beam((0, -1.54, .70), (0, -1.76, 1.01), .028, dark,
              segments=10, radius2=.011)
    body.beam((.376, 7.10, -.12), (.35, 7.55, -.11), .033, accent,
              segments=12, radius2=.022)
    body.beam((.35, 7.49, -.11), (.328, 7.83, -.10), .022, metal,
              segments=12, radius2=.008)


def plane_strike():
    fp.reset()
    paint = fp.mat('Paint', '#a99a6d', .52, .24)
    accent = fp.mat('Paint2', '#404338', .48, .25)
    glass = fp.mat('Glass', '#7da3a3', .14, .14, alpha=.35)
    metal = fp.mat('Metal', '#92948c', .35, .72)
    dark = fp.mat('DarkMetal', '#383b3b', .47, .58)
    rubber = fp.mat('Rubber', '#242525', .80, .04)
    red = fp.mat('GlowRed', '#ff3638', .29, .05, emit=2.0)
    green = fp.mat('GlowGreen', '#35e6aa', .29, .05, emit=2.0)
    helmet = fp.mat('FlightSuit', '#c6bb99', .63, .05)

    body = fp.Builder().loft(HULL, paint, segments=32)
    for face in body.bm.faces:
        if face.calc_center_median().y > 6.72:
            face.material_index = body._mi(accent)

    for side in (-1, 1):
        airframe_surface(body, WING, ((2, 5), (6, 8)), .72, side, False, paint, accent, 8)
        airframe_surface(body, TAIL, ((1, 3),), .70, side, False, paint, accent, 4)
        airframe_surface(body, FIN, ((2, 5),), .69, side, True, paint, accent, 4)
        engine(body, side, paint, accent, metal, dark)

    glazing = cockpit(body, paint, accent, glass, dark, helmet)
    nose_cannon(body, metal, dark)
    hard_surface_details(body, paint, accent, metal, dark, red, green)
    root = fp.node('Body', body)
    fp.node('Canopy', glazing, pivot=(0, 1.54, .605), axis=(1, 0, 0), parent=root)
    for side, suffix in ((-1, 'L'), (1, 'R')):
        control('Flap' + suffix, WING, 2, 5, .72, side, False, paint, root)
        control('Aileron' + suffix, WING, 6, 8, .72, side, False, paint, root)
        control('Elevator' + suffix, TAIL, 1, 3, .70, side, False, paint, root)
        control('Rudder' + suffix, FIN, 2, 5, .69, side, True, accent, root)
    landing_gear(root, paint, metal, dark, rubber)

    fp.empty('Gun_1', (0, 8.01, -.43), parent=root)
    fp.empty('Cam_cockpit', (0, 3.30, 1.16), parent=root)
    fp.empty('Trail_L', (-8.49, -.62, -.175), parent=root)
    fp.empty('Trail_R', (8.49, -.62, -.175), parent=root)
    fp.empty('Exhaust_1', (-1.62, -6.56, .82), parent=root)
    fp.empty('Exhaust_2', (1.62, -6.56, .82), parent=root)
    for index, point in enumerate((
            (-2.27, -.025, -1.166), (-4.62, -.023, -1.060),
            (2.27, -.025, -1.166), (4.62, -.023, -1.060),
            (-6.94, -.033, -.884), (6.94, -.033, -.884)), 1):
        fp.empty('Hardpoint_' + str(index), point, parent=root)
    fp.finish('plane_strike')


if __name__ == '__main__':
    plane_strike()
