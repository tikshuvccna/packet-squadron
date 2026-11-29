"""Original Packet Squadron interceptor. Run with Blender 5.2."""
import math
import os
import sys

from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ART_DIR = os.path.dirname(SCRIPT_DIR) if os.path.basename(SCRIPT_DIR) == 'incoming' else SCRIPT_DIR
sys.path[:0] = [SCRIPT_DIR, os.path.join(ART_DIR, 'gpt-kit')]
os.environ.setdefault('FP_OUT', os.path.join(ART_DIR, 'out'))
import fpkit as fp


FUSELAGE = [
    (-6.60, .53, .51, .00, 2.0), (-6.30, .62, .56, .01, 2.0),
    (-5.95, .68, .60, .02, 2.0), (-5.50, .76, .64, .03, 2.1),
    (-4.85, .85, .70, .04, 2.2), (-4.15, .94, .75, .02, 2.3),
    (-3.40, 1.03, .79, .00, 2.5), (-2.55, 1.12, .81, -.02, 2.6),
    (-1.65, 1.17, .82, -.02, 2.6), (-.75, 1.17, .84, -.02, 2.6),
    (.15, 1.13, .85, -.02, 2.5), (1.05, 1.06, .84, -.03, 2.4),
    (1.85, .97, .81, -.03, 2.4), (2.55, .87, .76, -.04, 2.3),
    (3.25, .79, .71, -.04, 2.2), (3.95, .73, .64, -.05, 2.1),
    (4.70, .66, .57, -.06, 2.0), (5.15, .60, .49, -.08, 2.0),
    (5.55, .53, .40, -.10, 2.0),
]
RADOME = [
    (5.55, .53, .40, -.10, 2.0), (5.80, .481, .363, -.108, 2.0),
    (6.10, .424, .320, -.117, 2.0), (6.45, .353, .273, -.125, 2.0),
    (6.82, .272, .218, -.135, 2.0), (7.15, .199, .163, -.144, 2.0),
    (7.47, .132, .111, -.155, 2.0), (7.69, .082, .070, -.160, 2.0),
    (7.84, .040, .036, -.165, 2.0), (7.91, .017, .017, -.166, 2.0),
]
# Span, leading edge, trailing edge, section height and thickness ratio.
DELTA = [
    (.67, 2.88, -3.61, -.09, .135), (1.05, 2.66, -3.68, -.14, .118),
    (1.36, 2.30, -3.70, -.19, .093), (1.70, 1.22, -3.72, -.28, .085),
    (2.02, .64, -3.73, -.30, .084), (2.74, -.14, -3.76, -.26, .082),
    (2.82, -.23, -3.76, -.255, .081), (3.55, -1.04, -3.80, -.205, .080),
    (4.40, -1.98, -3.83, -.15, .083), (4.88, -2.51, -3.85, -.12, .085),
    (4.96, -2.60, -3.855, -.115, .085), (5.20, -2.88, -3.86, -.10, .086),
    (5.25, -3.02, -3.78, -.095, .070),
]


def interpolate(rows, position):
    for left, right in zip(rows, rows[1:]):
        if position <= right[0]:
            ratio = (position - left[0]) / (right[0] - left[0])
            return tuple(a + ratio * (b - a) for a, b in zip(left[1:], right[1:]))
    return rows[-1][1:]


def supercircle(angle, exponent):
    x, z = math.cos(angle), math.sin(angle)
    return math.copysign(abs(x) ** exponent, x), math.copysign(abs(z) ** exponent, z)


def polyline(builder, points, radius, material, ribbon_normal=None):
    path = [Vector(point) for point in points]
    rings = []
    for i, point in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        reference = Vector(ribbon_normal) if ribbon_normal is not None else Vector((0, 1, 0))
        across = tangent.cross(reference)
        if across.length_squared < 1e-6:
            across = tangent.cross(Vector((1, 0, 0)))
        across.normalize()
        if ribbon_normal is not None:
            rings.append([point - radius * across, point + radius * across])
        else:
            up = across.cross(tangent)
            rings.append([point + radius * direction for direction in (across, up, -across, -up)])
    builder.skin(rings, material, caps=ribbon_normal is None, closed=ribbon_normal is None)


def ovals(builder, sections, material, segments=32, caps=False):
    rings = []
    for y, width, height, z, power in sections:
        ring = []
        for index in range(segments):
            x, h = supercircle(math.tau * index / segments, power)
            ring.append((x * width, y, z + h * height))
        rings.append(ring)
    builder.skin(rings, material, caps=caps)


def add_intake(body, accent, dark, metal):
    # The lip rolls back into a recessed duct, with a shadowed rear bulkhead.
    outboard = [
        (-3.05, .87, .28, -.60, .79), (-2.32, .98, .35, -.69, .74),
        (-1.35, .99, .42, -.77, .64), (-.34, .95, .48, -.84, .56),
        (.70, .86, .47, -.88, .56), (1.59, .79, .42, -.91, .55),
        (2.10, .76, .381, -.915, .54), (2.35, .748, .355, -.914, .56),
    ]
    lip = [
        outboard[-1], (2.47, .720, .329, -.916, .58),
        (2.49, .690, .300, -.917, .60), (2.43, .664, .279, -.918, .60),
    ]
    ovals(body, outboard + lip[1:], accent)
    ovals(body, [lip[-1], (2.22, .655, .267, -.919, .62),
                 (1.96, .626, .225, -.928, .66),
                 (1.67, .566, .181, -.952, .71),
                 (1.22, .463, .128, -.970, .80)], dark)
    ovals(body, [(1.23, .465, .130, -.970, .80),
                 (1.17, .440, .112, -.970, .80)], dark, caps=True)
    body.loft([(2.24, .69, .038, -.590, 3), (2.62, .67, .034, -.558, 4),
               (2.91, .58, .028, -.533, 3), (3.07, .43, .020, -.525, 3)],
              metal, segments=32)


def foil_height(chord, thickness, fraction):
    return 5 * thickness * chord * (
        .2969 * math.sqrt(fraction) - .1260 * fraction - .3516 * fraction ** 2
        + .2843 * fraction ** 3 - .1036 * fraction ** 4
    )


def wing_hinge(x):
    return interpolate([(1.36, -2.63, -.19), (2.78, -2.96, -.2575),
                        (4.96, -3.34, -.115)], x)


def wing_skin(builder, spans, side, edge, material):
    rings = []
    for x in spans:
        lead, trail, z, thickness = interpolate(DELTA, x)
        chord = lead - trail
        hinge, hinge_z = wing_hinge(x)
        start, end = {
            'whole': (lead, trail), 'fixed': (lead, hinge + .015),
            'moving': (hinge - .015, trail),
        }[edge]
        ring = []
        for face in (1, -1):
            indices = range(13) if face == 1 else range(12, -1, -1)
            for index in indices:
                ratio = .5 * (1 - math.cos(math.pi * index / 12))
                y = start + ratio * (end - start)
                fraction = min(1, max(0, (lead - y) / chord))
                blend = min(1, max(0, (lead - y) / (lead - hinge))) if lead > hinge else 0
                centre = z + blend * (hinge_z - z) if edge != 'whole' else z
                ring.append((side * x, y, centre + face * foil_height(chord, thickness, fraction)))
        rings.append(ring)
    builder.skin(rings, material)


def wing_point(x, fraction, side, offset=.012):
    lead, trail, z, thickness = interpolate(DELTA, x)
    chord = lead - trail
    hinge, hinge_z = wing_hinge(x)
    blend = min(1, chord * fraction / (lead - hinge))
    return side * x, lead - chord * fraction, z + blend * (hinge_z - z) + foil_height(chord, thickness, fraction) + offset


def add_wings(body, paint, accent, panel, red, green):
    controls = []
    for side, suffix, light in ((-1, 'L', red), (1, 'R', green)):
        wing_skin(body, [.67, .85, 1.05, 1.18, 1.35], side, 'whole', paint)
        wing_skin(body, [1.35, 1.36, 1.53, 1.70, 1.86, 2.02, 2.35, 2.74, 2.78,
                         2.82, 3.20, 3.55, 4.0, 4.40, 4.69, 4.88, 4.96],
                  side, 'fixed', paint)
        wing_skin(body, [4.96, 5.05, 5.14, 5.20, 5.25], side, 'whole', accent)
        for name, spans in (
            ('Flap', [1.38, 1.54, 1.70, 1.86, 2.02, 2.35, 2.74, 2.756]),
            ('Aileron', [2.804, 2.82, 3.20, 3.55, 4.0, 4.40, 4.69, 4.88, 4.936]),
        ):
            surface = fp.Builder()
            wing_skin(surface, spans, side, 'moving', accent if name == 'Aileron' else paint)
            x0, x1 = spans[0], spans[-1]
            y0, z0 = wing_hinge(x0)
            y1, z1 = wing_hinge(x1)
            axis = (x1 - x0, side * (y1 - y0), side * (z1 - z0))
            controls.append((name + suffix, surface, (side * x0, y0, z0), axis))

        for span in (1.92, 2.72, 3.54, 4.40):
            polyline(body, [wing_point(span, i / 100, side, .011)
                           for i in range(14, 75, 5)], .011, panel, (0, 0, 1))
        polyline(body, [wing_point(x, .34, side, .014) for x in
                        (1.7, 1.86, 2.02, 2.35, 2.74, 2.82, 3.20, 3.55, 4.0, 4.4, 4.69, 4.88)],
                 .014, panel, (0, 0, 1))
        for x in (2.43, 3.68):
            for corner in (x - .11, x + .11):
                start = wing_point(corner, .43, side, .012)
                end = wing_point(corner, .56, side, .012)
                body.beam(start, end, .016, accent)
        body.sphere(.073, (side * 5.211, -3.23, -.053), accent,
                    scale=(.74, 2.32, .72), segments=12, rings=8)
        body.sphere(.046, (side * 5.234, -3.18, -.032), light,
                    scale=(.57, 2.0, .55), segments=12, rings=7)
    return controls


def add_tail(body, paint, accent, metal):
    def hinge_y(z):
        return -5.78 + .175 * (z - 1.1)

    fin_sections = [
        (.28, -2.16, 3.77, .14), (.60, -2.11, 3.77, .135),
        (.80, -2.23, 3.67, .118),
    ]
    for z, lead, thickness in [(1.02, -2.47, .110), (1.36, -2.82, .105),
                                (1.77, -3.23, .099), (2.17, -3.64, .095),
                                (2.54, -4.00, .090), (2.82, -4.26, .084)]:
        fin_sections.append((z, lead, lead - hinge_y(z) - .012, thickness))
    body.fin(fin_sections, paint, n=15)
    body.fin([fin_sections[-1], (2.87, -4.30, 1.43, .071),
              (2.98, -4.41, 1.25, .065), (3.04, -4.53, 1.025, .057),
              (3.06, -4.56, .92, .040)], accent, n=15)
    rudder = fp.Builder()
    rudder.fin([(z, hinge_y(z) - .012, chord, thickness)
                for z, chord, thickness in [(.96, .56, .17), (1.10, .82, .14),
                                            (1.41, .84, .14), (1.88, .76, .14),
                                            (2.35, .65, .14), (2.61, .59, .13),
                                            (2.795, .54, .12)]], accent, n=15)
    controls = [('Rudder', rudder, (0, hinge_y(1.1), 1.1), (0, .175, 1))]
    for side, suffix in ((-1, 'L'), (1, 'R')):
        body.sphere(.22, (side * .65, -5.37, -.11), accent,
                    scale=(1.1, 3.9, .57), segments=16, rings=10)
        body.fin([(-.39, -4.08, 1.78, .17), (-.64, -4.32, 1.59, .14),
                  (-1.07, -4.96, 1.13, .11), (-1.12, -5.12, .91, .08)],
                 accent, x=side * .59, cant=-side * .32, n=16)
        elevator = fp.Builder()
        stations = [
            (.78, -4.38, -.11, 2.14, .118), (.95, -4.47, -.10, 2.10, .105),
            (1.24, -4.68, -.095, 1.93, .099), (1.70, -5.02, -.070, 1.66, .090),
            (2.18, -5.36, -.043, 1.40, .082), (2.65, -5.69, -.014, 1.17, .078),
        ]
        tip = [stations[-1], (2.88, -5.86, .002, 1.02, .072), (2.97, -5.97, .009, .88, .056)]
        for section, material in ((stations, paint), (tip, accent)):
            elevator.wing([(side * x, y, z, chord, thick) for x, y, z, chord, thick in section],
                          material, n=14)
        controls.append(('Elevator' + suffix, elevator, (side * .86, -5.39, -.098), (1, 0, 0)))
        body.beam((side * .77, -5.39, -.098), (side * .89, -5.39, -.098), .071, metal, 16)
    return controls


def add_canopy(body, glass, dark, accent, metal, rubber, helmet, suit):
    # The glass is a single arched shell, open along the sill.
    profiles = [
        (1.56, .060, .045, .775), (1.70, .29, .159, .763), (1.94, .48, .350, .740),
        (2.22, .565, .505, .706), (2.64, .597, .657, .672),
        (3.12, .591, .765, .625), (3.56, .560, .808, .576),
        (3.95, .521, .774, .535), (4.29, .475, .687, .497),
        (4.58, .423, .563, .465), (4.87, .359, .406, .431),
        (5.15, .288, .246, .399), (5.41, .197, .118, .354),
        (5.62, .081, .036, .305), (5.68, .02, .012, .286),
    ]

    def canopy_point(profile, angle, grow=0):
        y, width, rise, z = profile
        return (math.cos(angle) * (width + grow), y, z + math.sin(angle) * (rise + grow))

    canopy = fp.Builder()
    canopy.skin([[canopy_point(profile, math.pi * i / 20)
                  for i in range(21)] for profile in profiles], glass, caps=False, closed=False)
    for angle in (0, math.pi):
        polyline(canopy, [canopy_point(profile, angle, .006) for profile in profiles], .032, accent)
    for profile, radius in ((profiles[2], .025), (profiles[10], .023)):
        polyline(canopy, [canopy_point(profile, math.pi * i / 18, .009) for i in range(19)],
                 radius, accent)

    body.loft([(1.78, .32, .065, .775), (2.15, .528, .091, .744),
               (2.75, .562, .115, .685), (3.43, .534, .115, .629),
               (4.04, .472, .092, .575), (4.51, .376, .073, .512),
               (4.95, .253, .05, .448)], dark, segments=32)
    body.box((.44, .55, .15), (0, 3.06, .77), dark, bevel=.055, segments=3)
    body.box((.40, .15, .49), (0, 2.83, .96), dark, rot=(-.20, 0, 0), bevel=.055, segments=3)
    body.box((.25, .14, .16), (0, 2.77, 1.125), rubber, bevel=.035, segments=3)
    body.sphere(.25, (0, 3.13, .887), suit,
                scale=(1.05, .68, .82), rot=(-.15, 0, 0), segments=16, rings=12)
    body.sphere(.085, (0, 3.16, 1.022), dark, segments=12, rings=8)
    body.sphere(.19, (0, 3.19, 1.153), helmet,
                scale=(.95, 1.05, 1), segments=20, rings=14)
    body.sphere(.165, (0, 3.305, 1.169), dark,
                scale=(.99, .65, .49), segments=18, rings=12)
    body.box((.53, .35, .13), (0, 4.24, .674), dark, bevel=.04, segments=3)
    for side in (-1, 1):
        body.sphere(.103, (side * .215, 3.12, .948), suit,
                    scale=(1.14, 1.18, .91), segments=12, rings=7)
        body.beam((side * .15, 3.24, 1.011), (side * .106, 3.292, .839),
                  .022, dark, 8)
        body.box((.082, .43, .047), (side * .337, 3.53, .73),
                 metal, rot=(.06, 0, side * .055), bevel=.018, segments=2)
        body.beam((side * .08, 4.25, .72), (side * .08, 4.22, .845), .019, dark, 10)
    return canopy


def add_nozzle(body, metal, dark, panel, liner):
    def annular_surface(profile, material):
        ovals(body, [(y, radius, radius, 0, 1) for y, radius in profile], material, segments=36)

    annular_surface([(-6.26, .539), (-6.43, .595), (-6.50, .603), (-6.60, .573),
                     (-6.75, .558), (-6.94, .540), (-7.03, .520), (-7.03, .461)], dark)
    annular_surface([(-7.03, .461), (-6.96, .444), (-6.66, .457),
                     (-6.38, .476), (-6.26, .482), (-6.22, .435),
                     (-6.205, .195), (-6.240, .155), (-6.255, 0)], liner)
    for index in range(16):
        angle = math.tau * index / 16
        rings = []
        for y, r, width in [(-6.34, .588, .149), (-6.47, .607, .159),
                            (-6.59, .583, .174), (-6.78, .565, .177),
                            (-7.01, .539, .170), (-7.048, .521, .163),
                            (-6.965, .493, .152)]:
            rings.append([(radius * math.cos(angle + a), y, radius * math.sin(angle + a))
                          for radius, a in [(r - .023, -width), (r, -width), (r, -width / 2),
                                            (r + .008, 0), (r, width / 2), (r, width),
                                            (r - .023, width)]])
        body.skin(rings, metal if index % 4 else panel)
        a = angle + .096
        body.beam((.462 * math.cos(a), -6.56, .462 * math.sin(a)),
                  (.447 * math.cos(a), -6.97, .447 * math.sin(a)), .014, dark, 8)
    rim = [(-6.388, .607), (-6.422, .612), (-6.461, .608), (-6.488, .599),
           (-6.480, .579), (-6.392, .579)]
    annular_surface(rim + [rim[0]], metal)


def fuselage_point(y, angle, offset=.009):
    width, height, z, square = interpolate(FUSELAGE, y)
    x, h = supercircle(angle, 2 / square)
    return ((width + offset) * x, y, z + (height + offset) * h)


def add_panels(body, panel, metal, dark, accent):
    for side in (-1, 1):
        shift = 0 if side == 1 else math.pi

        def point(y, angle, offset=.01):
            return fuselage_point(y, shift + side * angle, offset)

        for y0, y1, a0, a1 in [(-5.8, -4.18, .37, .81), (-4.04, -3.36, .45, .84),
                               (-2.74, -1.95, .66, 1.01), (-.93, .27, .81, 1.13),
                               (1.05, 1.65, .54, .97), (3.22, 4.02, -.12, .22),
                               (4.47, 5.05, .04, .42)]:
            edges = [(y0 + (y1 - y0) * i / 12, a0) for i in range(13)]
            edges += [(y1, a0 + (a1 - a0) * i / 6) for i in range(1, 7)]
            edges += [(y1 - (y1 - y0) * i / 12, a1) for i in range(1, 13)]
            edges += [(y0, a1 - (a1 - a0) * i / 6) for i in range(1, 7)]
            angle = (a0 + a1) / 2
            normal = (side * math.cos(angle), 0, math.sin(angle))
            polyline(body, [point(y, a, .015) for y, a in edges], .010, panel, normal)
            for y in (y0 + .055, y1 - .055):
                for a in (a0 + .045, a1 - .045):
                    body.sphere(.016, point(y, a, .009), metal, segments=5, rings=3)
        for y in (-2.20, -2.11, -2.02, -1.93, -1.84, -1.75):
            body.beam(point(y, .61, .006), point(y + .033, .86, .006), .023, dark, 8)
        for y in (-5.44, -5.28, -5.12, -4.96, -4.80, -4.64, -4.48):
            body.sphere(.013, point(y, .32), metal, segments=6, rings=4)

    body.loft([(-2.35, .025, .025, .75), (-1.98, .075, .06, .82),
               (-1.62, .078, .078, .83), (-1.44, .029, .024, .84)],
              accent, segments=20)
    body.fin([(.76, .45, .40, .22), (.90, .39, .33, .16),
              (1.045, .26, .19, .13), (1.07, .21, .11, .10)],
             accent, x=.19, n=12)
    body.beam((0, 7.844, -.165), (0, 8.01, -.165), .029, dark, 16, radius2=.018)
    body.beam((0, 7.997, -.165), (0, 8.43, -.165), .017, metal, 14, radius2=.006)


def make_gear(top, tire, paint, metal, dark, rubber, main=False):
    gear = fp.Builder()
    x, y, z = top
    wheel_x, wheel_y, wheel_z = tire
    knee = (wheel_x - (.066 if main else 0), wheel_y + .065, wheel_z + .39)
    gear.beam(top, knee, .106 if main else .079, dark, 22, radius2=.074)
    gear.beam(knee, tire, .058, metal, 20, radius2=.051)
    brace_top = (x + (.20 if main else 0), y + .24, z + (.17 if main else .032))
    gear.beam(brace_top, (knee[0], knee[1], knee[2] + .12),
              .041, metal, 14, radius2=.034)
    gear.beam((wheel_x - .124, wheel_y, wheel_z), (wheel_x + .124, wheel_y, wheel_z),
              .066, dark, 20)
    for delta in (0,) if main else (-.10, .10):
        r = .238 if main else .184
        w = .135 if main else .074
        axle = (wheel_x + delta, wheel_y, wheel_z)
        rotation = (0, math.pi / 2, 0)
        gear.lathe([(r * a, w * b) for a, b in [
            (.61, -.86), (.86, -1), (.95, -.80), (1, -.37),
            (1, .37), (.95, .80), (.86, 1), (.61, .86),
        ]], rubber, axle, rotation, segments=20)
        gear.cylinder(r * .657, w * 1.68, axle, dark, rotation, segments=20, radius2=r * .657)
        gear.cylinder(r * .46, w * 2.05, axle, metal, rotation, segments=20, radius2=r * .46)
        for face in (-1, 1):
            for index in range(5):
                phase = math.tau * index / 5
                loc = (axle[0] + face * w * 1.05,
                       wheel_y + r * .31 * math.cos(phase), wheel_z + r * .31 * math.sin(phase))
                gear.cylinder(.014, .012, loc, dark, rotation, segments=5)
    # The two fittings end inside the door and the loaded part of the strut.
    door_x = x + (.30 if main else .224)
    door_y = y - .075 if main else y + .07
    door_z = z - .37
    tilt = 1.38 if main else 1.52
    door = [(-.30, -.14), (-.28, .22), (-.12, .25), (.23, .17),
            (.29, .06), (.27, -.13), (.16, -.20)]
    gear.prism(door, .060, paint, (door_x, door_y, door_z),
               (0, tilt, 0), bevel=.016)
    for along, fore_aft, strut in ((-.22, .10, .20), (.13, -.07, .81)):
        fitting = (door_x + along * math.cos(tilt), door_y + fore_aft,
                   door_z - along * math.sin(tilt))
        gear.beam(Vector(top).lerp(Vector(knee), strut), fitting, .043, metal, 12)
    return gear


def plane_fighter():
    fp.reset()
    paint = fp.mat('Paint', '#768da4', rough=.48, metal=.34)
    accent = fp.mat('Paint2', '#1f426b', rough=.46, metal=.36)
    glass = fp.mat('Glass', '#74aabd', rough=.14, metal=.10, alpha=.35)
    metal = fp.mat('Metal', '#8b8f95', rough=.37, metal=.75)
    dark = fp.mat('DarkMetal', '#252e38', rough=.47, metal=.47)
    panel = fp.mat('Panel', '#546e84', rough=.58, metal=.33)
    rubber = fp.mat('Rubber', '#181d23', rough=.85)
    helmet = fp.mat('Helmet', '#e7dcc3', rough=.47)
    suit = fp.mat('FlightSuit', '#8d9484', rough=.78)
    liner = fp.mat('NozzleLiner', '#141a21', rough=.83, metal=.16)
    red = fp.mat('GlowRed', '#ff4352', rough=.30, emit=2)
    green = fp.mat('GlowGreen', '#51ffd5', rough=.30, emit=2)
    blue = fp.mat('GlowBlue', '#649bff', rough=.25, emit=5, alpha=.60)

    body = fp.Builder()
    body.loft(FUSELAGE, paint, segments=42, caps=False)
    body.loft(RADOME, accent, segments=42)
    add_intake(body, accent, dark, metal)
    controls = add_wings(body, paint, accent, panel, red, green)
    controls.extend(add_tail(body, paint, accent, metal))
    canopy = add_canopy(body, glass, dark, accent, metal, rubber, helmet, suit)
    add_nozzle(body, metal, dark, panel, liner)
    add_panels(body, panel, metal, dark, accent)
    body.beam((-.855, 2.15, -.04), (-.899, 2.91, -.054), .092, panel, 22, radius2=.059)
    body.lathe([(.059, -.07), (.059, .01), (.047, .064), (.038, .064), (.032, -.012)],
               dark, (-.899, 2.91, -.054), (-math.pi / 2, 0, 0), segments=26)
    root = fp.node('Body', body)
    fp.node('Canopy', canopy, (0, 1.91, .743), (1, 0, 0), root)
    for name, mesh, pivot, axis in controls:
        fp.node(name, mesh, pivot, axis, root)

    nose_top = (0, 2.90, -.64)
    nose = make_gear(nose_top, (0, 3.08, -1.53), paint, metal, dark, rubber)
    fp.node('GearF', nose, nose_top, (1, 0, 0), root)
    main_top = (.86, -.82, -.62)
    right = make_gear(main_top, (1.10, -1.13, -1.476), paint, metal, dark, rubber, main=True)
    left = fp.Builder().add(right, scale=(-1, 1, 1))
    fp.node('GearR', right, main_top, (1, 0, 0), root)
    fp.node('GearL', left, (-main_top[0], main_top[1], main_top[2]), (1, 0, 0), root)

    flame = fp.Builder().lathe([(.40, 0), (.38, .17), (.33, .31),
                               (.30, .60), (.211, 1.05), (.111, 1.50), (.006, 1.90)],
                              blue, (0, -7.02, 0), (math.pi / 2, 0, 0), segments=48)
    fp.node('Afterburner', flame, (0, -7.02, 0), parent=root)
    attachments = {
        'Gun_1': (-.899, 2.974, -.054), 'Cam_cockpit': (0, 3.44, 1.169),
        'Trail_L': (-5.25, -3.58, -.095), 'Trail_R': (5.25, -3.58, -.095),
        'Exhaust_1': (0, -7.06, 0),
    }
    for index, (x, y) in enumerate([(-2.46, -1.79), (-3.82, -2.52),
                                    (2.46, -1.79), (3.82, -2.52)], 1):
        lead, trail, z, thickness = interpolate(DELTA, abs(x))
        attachments['Hardpoint_%d' % index] = (
            x, y, z - foil_height(lead - trail, thickness, (lead - y) / (lead - trail)) - .04
        )
    for name, location in attachments.items():
        fp.empty(name, location, root)
    fp.finish('plane_fighter')


if __name__ == '__main__':
    plane_fighter()
