"""Seven airfield props for Packet Squadron. Blender 5.2."""
import math
import os
import sys

from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


ALONG_X = (0, math.pi / 2, 0)


def palette(*rows):
    return {row[0]: fp.mat(*row) for row in rows}


def face(builder, vertices, material, smooth=False):
    surface = builder.bm.faces.new(vertices)
    surface.material_index = builder._mi(material)
    surface.smooth = smooth


def join(builder, a, b, material, smooth=False, closed=True):
    for i in range(len(a) if closed else len(a) - 1):
        j = (i + 1) % len(a)
        face(builder, (a[i], a[j], b[j], b[i]), material, smooth)


def section_vertices(builder, points):
    return [builder.bm.verts.new(point) for point in points]


def revolve(builder, profile, segments, loc=(0, 0, 0), axis='z', caps=None):
    """Profile rows are radius, axial position, following band material, smooth."""
    x, y, z = loc
    rings = []
    for radius, distance, _, _ in profile:
        points = []
        for i in range(segments):
            a = radius * math.cos(math.tau * i / segments)
            b = radius * math.sin(math.tau * i / segments)
            points.append({'x': (x + distance, y + a, z + b),
                           'y': (x + a, y + distance, z - b),
                           'z': (x + a, y + b, z + distance)}[axis])
        rings.append(section_vertices(builder, points))
    for low, high, (_, _, material, smooth) in zip(rings, rings[1:], profile):
        join(builder, low, high, material, smooth)
    if caps:
        face(builder, rings[0][::-1], caps[0])
        face(builder, rings[-1], caps[1])


def tube(builder, points, radius, material, across, segments=6):
    """Sweep a tube through a path using shared rings at bends."""
    path = [Vector(point) for point in points]
    across = Vector(across).normalized()
    rings = []
    for i, point in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        v = tangent.cross(across).normalized()
        u = v.cross(tangent)
        rings.append([point + radius * (math.cos(math.tau * k / segments) * u
                                        + math.sin(math.tau * k / segments) * v)
                      for k in range(segments)])
    builder.skin(rings, material, smooth=segments >= 6)


def runway_light():
    fp.reset()
    m = palette(('Steel', '#777670', .66, .65), ('Paint', '#e3aa2b', .46, .23),
                ('Gasket', '#42362a', .74), ('GlowAmber', '#ff9c31', .29, .13, 1.4))
    b = fp.Builder()
    # Seven-sided casting and lens share a continuous profile.
    revolve(b, [(.193, 0, m['Steel'], False), (.200, .035, m['Steel'], False),
                (.072, .050, m['Paint'], True), (.088, .208, m['Paint'], True),
                (.194, .250, m['Paint'], False), (.183, .291, m['Gasket'], False),
                (.145, .321, m['GlowAmber'], False), (.124, .457, m['GlowAmber'], True),
                (.076, .496, m['GlowAmber'], True)], 7, caps=(m['Steel'], m['GlowAmber']))
    fp.node('Body', b)
    fp.finish('runway_light')


def approach_light():
    fp.reset()
    m = palette(('Paint', '#e1ab31', .50, .18), ('Concrete', '#858078', .95),
                ('Steel', '#60574a', .50, .62), ('Reflector', '#9a763a', .32, .55),
                ('GlowAmber', '#ffaf47', .27, .19, 1.8))
    b = fp.Builder()
    b.box((3.00, .155, .112), (0, 0, 1.605), m['Paint'])
    for x in (-.91, .91):
        b.box((.44, .50, .105), (x, 0, .0525), m['Concrete'])
        b.cylinder(.078, 1.55, (x, 0, .864), m['Paint'], segments=6)
        b.cylinder(.132, .036, (x, 0, .117), m['Steel'], segments=4)
        b.box((.105, .068, .165), (x, .076, .55), m['Steel'])
        for side in (-1, 1):
            b.beam((x, 0, 1.30), (x + side * .28, 0, 1.566),
                   .038, m['Paint'], segments=4)
    for x in (-1.31, -.655, 0, .655, 1.31):
        b.box((.086, .092, .105), (x, .006, 1.701), m['Steel'])
        revolve(b, [(.090, -.072, m['Steel'], True),
                    (.149, .026, m['Reflector'], True),
                    (.124, .087, m['GlowAmber'], True)],
                7, (x, .008, 1.853), 'y', (m['Steel'], m['GlowAmber']))
    fp.node('Body', b)
    fp.finish('approach_light')


def windsock():
    fp.reset()
    m = palette(('Concrete', '#888278', .92), ('Steel', '#666865', .47, .60),
                ('PoleWhite', '#e5e2d8', .49, .10), ('PoleOrange', '#c24c23', .51, .11),
                ('OrangeCloth', '#e86a2b', .86), ('WhiteCloth', '#eeeadb', .91),
                ('GlowAmber', '#ff9e31', .31, .05, 1.0))
    b = fp.Builder()
    b.box((.68, .68, .18), (0, 0, .09), m['Concrete'], bevel=.025)
    revolve(b, [(.235, .169, m['Steel'], False), (.235, .223, m['Steel'], False),
                (.081, .604, m['PoleWhite'], True),
                (.081, 1.12, m['PoleOrange'], True), (.077, 1.78, m['PoleWhite'], True),
                (.073, 2.47, m['PoleOrange'], True), (.070, 3.13, m['PoleWhite'], True),
                (.067, 3.81, m['PoleOrange'], True), (.063, 4.47, m['PoleWhite'], True),
                (.059, 5.14, m['PoleOrange'], True), (.056, 5.70, m['Steel'], True),
                (.083, 5.75, m['Steel'], False), (.075, 5.875, m['Steel'], True)],
            8, caps=(m['Steel'], m['Steel']))
    b.cylinder(.049, .105, (0, 0, 5.915), m['GlowAmber'], radius2=.037, segments=6)
    root = fp.node('Body', b)

    sock = fp.Builder()
    pivot = (0, 0, 5.42)
    rows = [
        (.43, 5.38, .444, 'Steel'), (.46, 5.38, .468, 'OrangeCloth'),
        (.92, 5.34, .426, 'WhiteCloth'), (1.38, 5.26, .377, 'OrangeCloth'),
        (1.84, 5.15, .333, 'WhiteCloth'), (2.29, 5.02, .282, 'OrangeCloth'),
        (2.73, 4.87, .240, 'WhiteCloth'), (3.16, 4.71, .193, 'OrangeCloth'),
        (3.41, 4.62, .157, 'OrangeCloth'), (3.435, 4.61, .147, 'OrangeCloth'),
    ]
    rings = []
    for j, (x, z, radius, _) in enumerate(rows):
        points = []
        for k in range(12):
            a = math.tau * k / 12
            r = radius * (1 + .032 * math.cos(3 * a + .52 * j))
            points.append((x, r * math.cos(a), z + r * math.sin(a)))
        rings.append(section_vertices(sock, points))
    for a, b, (_, _, _, name) in zip(rings, rings[1:], rows):
        join(sock, a, b, m[name], True)
    for z in (4.925, 5.845):
        attach = (0, 0, 5.19 if z < pivot[2] else 5.65)
        sock.beam(attach, (.45, 0, z), .018, m['Steel'], segments=4)
    fp.node('Sock', sock, pivot=pivot, parent=root)
    fp.finish('windsock')


def cab_ring(width, back, front, z, corner):
    return [(-width + corner, back, z), (width - corner, back, z),
            (width, back + corner, z), (width, front - corner, z),
            (width - corner, front, z), (-width + corner, front, z),
            (-width, front - corner, z), (-width, back + corner, z)]


def cab_shell(builder, sections, m, window_band):
    """Glazing replaces the centre of the cab panels, with a recessed gasket."""
    rings = [section_vertices(builder, cab_ring(*row)) for row in sections]
    face(builder, rings[0][::-1], m['Paint'])
    face(builder, rings[-1], m['Paint'])
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        for i in range(8):
            j = (i + 1) % 8
            outline = (a[i], a[j], b[j], b[i])
            if k != window_band or i not in (0, 2, 4, 6):
                face(builder, outline, m['Paint'])
                continue
            p, q, r, s = (v.co for v in outline)
            inward = -(q - p).cross(s - p).normalized()
            margin = .125 if i in (2, 6) else .09
            if i == 0:
                margin = .22
            seal = section_vertices(builder, [
                p.lerp(q, u).lerp(s.lerp(r, u), v)
                for u, v in ((margin, .095), (1 - margin, .095),
                             (1 - margin, .94), (margin, .94))])
            pane = section_vertices(builder, [
                p.lerp(q, u).lerp(s.lerp(r, u), v) + inward * .012
                for u, v in ((margin + .017, .126), (1 - margin - .017, .126),
                             (1 - margin - .017, .91), (margin + .017, .91))])
            for n in range(4):
                nxt = (n + 1) % 4
                face(builder, (outline[n], outline[nxt], seal[nxt], seal[n]), m['Paint'])
                face(builder, (seal[n], seal[nxt], pane[nxt], pane[n]), m['Rubber'])
            face(builder, pane, m['Glass'])


def vehicle_materials():
    return palette(
        ('Paint', '#e8ae26', .40, .19), ('Paint2', '#bd841e', .48, .22),
        ('Frame', '#414548', .47, .47), ('Rubber', '#252729', .84),
        ('Glass', '#354b54', .20, .28), ('Steel', '#a8a8a0', .36, .66),
        ('GlowAmber', '#ffac3a', .30, .13, 1.05),
        ('GlowWhite', '#fff0cf', .25, .08, .8), ('GlowRed', '#ce4435', .32, .05, .65))


def road_wheel(builder, x, y, radius, half_width, m, heavy=False, lugged=False):
    """A continuous tyre and steel rim, with the outside face mirrored."""
    h = half_width
    tyre, steel, frame = m['Rubber'], m['Steel'], m['Frame']
    wheel = fp.Builder()
    if heavy:
        profile = [(.67, -1, tyre, False), (.89, -1, tyre, True),
                   (1, -.70, tyre, True), (1, .70, tyre, True),
                   (.89, 1, tyre, False), (.65, 1, steel, False),
                   (.58, 1.035, steel, False), (.49, .90, frame, True),
                   (.25, 1.09, steel, False)]
    else:
        profile = [(.76, -1, tyre, True), (1, -.70, tyre, True),
                   (1, .70, tyre, True), (.83, 1, tyre, False),
                   (.56, 1, steel, False), (.49, .89, steel, True),
                   (.24, 1.065, frame, False)]
    revolve(wheel, [(a * radius, b * h, c, d) for a, b, c, d in profile],
            12, axis='x', caps=(frame, steel))
    for i in range(4 if lugged else 0):
        angle = math.tau * i / 4
        r = radius * .36
        wheel.cylinder(radius * .043, .024, (h * 1.016, r * math.cos(angle),
                       r * math.sin(angle)), frame, ALONG_X, segments=4)
    builder.add(wheel, offset=(x, y, radius), scale=(1 if x > 0 else -1, 1, 1))
    wheel.bm.free()


def fender(builder, x, y, z, half_width, radius, m, steps, start=0, end=180):
    """Wrap sheet metal around the tyre with a folded outer edge."""
    rows = []
    for i in range(steps + 1):
        a = math.radians(start + (end - start) * i / steps)
        rows.append([(x + dx, y + (radius + dr) * math.cos(a),
                      z + (radius + dr) * math.sin(a))
                     for dx, dr in ((-half_width, -.04), (half_width, -.04),
                                    (half_width, 0), (-half_width, 0))])
    builder.skin(rows, m, smooth=False)


def axle(builder, x, y, z, h, m):
    builder.beam((-x, y, z), (x, y, z), .074, m['Steel'], segments=8)
    for side in (-1, 1):
        builder.box((.18, .29, h), (side * x * .69, y, z + h / 2 - .028),
                    m['Frame'])


def fuel_truck():
    fp.reset()
    m = vehicle_materials()
    b = fp.Builder()

    for x in (-.59, .59):
        b.box((.24, 8.64, .27), (x, .01, .865), m['Frame'], bevel=.044)
    b.box((1.39, 1.76, .36), (0, 2.97, 1.00), m['Frame'])
    for y in (2.97, -2.08, -3.46):
        axle(b, 1.17, y, .54, .45, m)
        for side in (-1, 1):
            x = side * 1.17
            road_wheel(b, x, y, .54, .207, m, heavy=True, lugged=y > 0)
            fender(b, side * 1.136, y, .54, .266, .655, m['Frame'], 6,
                   10 if y > 0 else 14, 170 if y > 0 else 166)
            if y < 0:
                tube(b, [(side * .65, y, .955), (side * .84, y, 1.171),
                          (side * 1.205, y, 1.171)], .024, m['Frame'], (0, 1, 0), 4)
    for y in (-.8, .68):
        b.box((1.57, .32, .40), (0, y, 1.18), m['Paint2'], bevel=.035)

    cab_shell(b, [(1.14, 1.50, 4.28, 1.144, .14),
                  (1.245, 1.44, 4.33, 1.32, .16),
                  (1.237, 1.44, 4.31, 2.075, .15),
                  (1.12, 1.55, 3.98, 2.93, .145),
                  (1.07, 1.62, 3.88, 3.045, .14)], m, 2)
    b.box((2.23, .17, .19), (0, 4.225, 1.102), m['Frame'])
    b.box((2.62, .29, .38), (0, 4.322, .876), m['Frame'], bevel=.053)
    b.box((1.52, .056, .365), (0, 4.326, 1.643), m['Rubber'], bevel=.027)
    for z in (1.546, 1.641, 1.736):
        b.box((1.40, .032, .027), (0, 4.359, z), m['Frame'])
    b.box((2.39, .22, .26), (0, -4.315, .838), m['Frame'], bevel=.026)
    for side in (-1, 1):
        b.box((.43, .068, .194), (side * 1.03, 4.440, .929), m['Steel'], bevel=.026)
        b.box((.263, .026, .124), (side * .985, 4.476, .938), m['GlowWhite'])
        b.box((.072, .031, .118), (side * 1.176, 4.473, .938), m['GlowAmber'])
        b.box((.264, .045, .113), (side * 1.00, -4.421, .872), m['GlowRed'])
        b.box((.18, .61, .19), (side * 1.14, 2.06, .87), m['Steel'])
        b.box((.18, .61, .09), (side * 1.12, 2.06, 1.115), m['Frame'])
        b.box((.082, .52, .36), (side * 1.038, 2.06, 1.012), m['Frame'])
        b.box((.049, .22, .052), (side * 1.242, 1.83, 1.917), m['Frame'])
        b.beam((side * 1.188, 3.756, 2.43), (side * 1.369, 3.756, 2.41),
               .028, m['Frame'], segments=6)
        b.box((.116, .095, .30), (side * 1.374, 3.748, 2.48), m['Frame'], bevel=.021)
        b.box((.079, .014, .231), (side * 1.374, 3.695, 2.48), m['Steel'])
        b.beam((side * .16, 4.277, 2.181), (side * .83, 4.182, 2.425),
               .012, m['Frame'], segments=4)
        b.cylinder(.075, .047, (side * .77, 3.54, 3.056), m['Frame'], segments=8)
        b.cylinder(.061, .119, (side * .77, 3.54, 3.133),
                   m['GlowAmber'], radius2=.049, segments=8)

    b.loft([(-4.25, .55, .48, 2.17), (-4.17, .80, .65, 2.17),
            (-3.96, 1.095, .795, 2.17), (-3.67, 1.20, .832, 2.17),
            (1.005, 1.20, .832, 2.17), (1.22, 1.079, .784, 2.17),
            (1.365, .79, .61, 2.17), (1.43, .50, .39, 2.17)],
           m['Paint'], segments=20)
    b.box((.52, 4.52, .064), (0, -1.34, 3.004), m['Frame'], bevel=.024)
    for side in (-1, 1):
        x = side * .271
        tube(b, [(x, -3.56, 3.002), (x, -3.50, 3.212),
                 (x, .77, 3.212), (x, .84, 3.002)], .020, m['Paint2'], (1, 0, 0))
        for y in (-2.47, -1.34, -.21):
            b.beam((x, y, 2.963), (x, y, 3.215), .017, m['Paint2'], segments=5)
    b.cylinder(.19, .075, (0, -.84, 3.058), m['Steel'], segments=12)

    # Ladder hooks over the shoulder; its feet mount on the forward equipment deck.
    b.box((.57, .52, .088), (.875, 1.04, 1.03), m['Frame'], bevel=.022)
    for y in (.85, 1.23):
        tube(b, [(1.10, y, 1.05), (1.21, y, 1.25), (1.245, y, 2.32),
                 (1.145, y, 2.69), (.91, y, 2.91), (.69, y, 2.96), (.49, y, 2.82)],
             .022, m['Steel'], (0, 1, 0), segments=5)
    for x, z in [(1.166, 1.19), (1.219, 1.46), (1.228, 1.73), (1.237, 2),
                 (1.245, 2.27), (1.185, 2.52), (1.045, 2.78)]:
        b.beam((x, .84, z), (x, 1.24, z), .021, m['Steel'], segments=5)
    # Locker, manifold and capped hose on the running board.
    for side in (-1, 1):
        b.box((.45, 1.64, .10), (side * .89, -.44, .705), m['Frame'], bevel=.026)
        b.box((.39, .73, .51), (side * .95, -.83, .99), m['Steel'], bevel=.039)
        b.box((.03, .17, .052), (side * 1.149, -.83, 1.145), m['Frame'])
    tube(b, [(.85, .54, 1.59), (1.03, .54, 1.30), (1.135, .54, 1.18),
             (1.135, -.53, 1.18)], .055, m['Steel'], (1, 0, 0), segments=7)
    for y in (-.26, .12, .44):
        b.cylinder(.074, .073, (1.135, y, 1.18), m['Frame'],
                   (math.pi / 2, 0, 0), segments=8)
    tube(b, [(1.075, .31, 1.18), (1.075, .32, .96), (1.075, .17, .80),
             (1.075, -.32, .78), (1.075, -.47, .88)], .033, m['Rubber'], (1, 0, 0))
    fp.node('Body', b)
    fp.finish('fuel_truck')


def tow_tractor():
    fp.reset()
    m = vehicle_materials()
    b = fp.Builder()
    b.box((1.30, 3.73, .44), (0, 0, .54), m['Frame'], bevel=.065)
    b.box((1.36, 1.90, .18), (0, .21, .816), m['Paint2'], bevel=.038)
    for y in (-1.22, 1.18):
        axle(b, .91, y, .412, .29, m)
        for side in (-1, 1):
            road_wheel(b, side * .91, y, .412, .174, m)
            fender(b, side * .887, y, .412, .218, .515, m['Paint'], 6, 17, 163)
    for side in (-1, 1):
        b.box((.49, 1.52, .55), (side * .849, -.02, .577), m['Paint'], bevel=.048)
        b.box((.03, .69, .294), (side * 1.089, -.185, .627), m['Frame'])
        for y in (-.444, -.318, -.192, -.066, .060):
            b.box((.022, .036, .247), (side * 1.110, y, .627), m['Paint2'])
        b.box((.273, .45, .079), (side * .716, .297, .304), m['Frame'])
        b.beam((side * .583, .902, 1.27), (side * .832, .92, 1.28), .018,
               m['Frame'], segments=4)
        b.box((.102, .082, .174), (side * .835, .914, 1.316), m['Frame'], bevel=.016)
        b.box((.065, .013, .129), (side * .835, .867, 1.319), m['Steel'])
        b.box((.305, .074, .177), (side * .787, 1.978, .745), m['Frame'])
        b.box((.183, .021, .106), (side * .759, 2.017, .752), m['GlowWhite'])
        b.box((.045, .022, .105), (side * .886, 2.016, .752), m['GlowAmber'])
        b.box((.239, .042, .093), (side * .818, -1.956, .709), m['GlowRed'])

    cab_shell(b, [(.64, -.64, 1.26, .74, .071),
                  (.654, -.63, 1.26, .91, .074),
                  (.629, -.57, 1.16, 1.026, .075),
                  (.551, -.46, .66, 1.67, .07),
                  (.537, -.41, .62, 1.736, .065)], m, 2)
    b.beam((-.105, 1.102, 1.097), (-.413, .914, 1.359), .012,
           m['Frame'], segments=4)
    b.cylinder(.068, .026, (.30, .105, 1.748), m['Frame'], segments=8)
    b.cylinder(.054, .103, (.30, .105, 1.808), m['GlowAmber'],
               radius2=.042, segments=8)
    b.box((1.55, .59, .17), (0, 1.43, .838), m['Paint'], bevel=.034)
    b.box((2.19, .36, .548), (0, 1.802, .548), m['Paint'], bevel=.037)
    b.box((1.99, .19, .45), (0, -1.869, .57), m['Paint'], bevel=.037)
    b.box((1.34, 1.37, .14), (0, -1.027, .84), m['Paint'], bevel=.037)
    b.box((.69, .51, .064), (0, -1.26, .94), m['Frame'])
    for y in (-1.41, -1.31, -1.21, -1.11):
        b.box((.57, .028, .022), (0, y, .979), m['Steel'])

    # The diagonal hazard stripes sit within the flat face of the bumper.
    for side in (-1, 1):
        for offset in (.31, .57, .83):
            points = [(side * x, 1.985, z) for x, z in
                      [(offset - .11, .35), (offset + .027, .35),
                       (offset + .167, .625), (offset + .03, .625)]]
            if side > 0:
                points.reverse()
            face(b, section_vertices(b, points), m['Rubber'])
    b.box((.345, .086, .267), (0, 1.963, .46), m['Paint2'], bevel=.023)
    for z in (.394, .525):
        b.box((.227, .145, .039), (0, 2.007, z), m['Frame'], bevel=.013)
    b.cylinder(.030, .18, (0, 2.057, .46), m['Steel'], segments=8)
    fp.node('Body', b)
    fp.finish('tow_tractor')


def boarding_ladder():
    fp.reset()
    m = palette(('Paint', '#d8a225', .46, .25), ('Tread', '#858786', .65, .56),
                ('Steel', '#5b5e58', .44, .68), ('Rubber', '#323331', .85))
    b = fp.Builder()
    for y in (-1.285, 1.285):
        b.box((1.13, .095, .102), (0, y, .273), m['Paint'])
        for x in (-.493, .493):
            b.cylinder(.123, .092, (x, y, .123), m['Rubber'], ALONG_X, segments=8)
            b.beam((x - .062, y, .123), (x + .062, y, .123), .045, m['Steel'], segments=4)
            stem_x = x - math.copysign(.055, x)
            b.beam((stem_x, y, .123), (stem_x, y, .242), .021, m['Steel'], segments=4)
    for x in (-.505, .505):
        b.beam((x, 1.293, .278), (x, -.77, 2.099), .074, m['Paint'], segments=4)
        b.beam((x, -1.285, .276), (x, -.98, 2.045), .057, m['Paint'], segments=4)
        b.beam((x, -1.285, .275), (x, 1.29, .275), .046, m['Paint'], segments=4)
        b.beam((x, -1.23, .566), (x, -.084, 1.503), .027, m['Paint'], segments=4)
        tube(b, [(x, 1.21, .343), (x, 1.16, 1.12), (x, -.72, 2.923),
                 (x, -.81, 2.974), (x, -1.362, 2.974),
                 (x, -1.419, 2.923), (x, -1.419, 2.035)],
             .026, m['Paint'], (1, 0, 0))
        b.beam((x, .21, 1.233), (x, .21, 2.040), .021, m['Paint'], segments=4)
        b.beam((x, -.765, 2.075), (x, -.765, 2.949), .022, m['Paint'], segments=4)
        b.beam((x, -.76, 2.545), (x, -1.419, 2.545), .020, m['Paint'], segments=4)
    for i in range(8):
        y = 1.183 - .235 * i
        z = .403 + .204 * i
        b.box((1.057, .266, .047), (0, y, z), m['Tread'])
    b.box((1.064, .89, .087), (0, -1.025, 2.047), m['Tread'])
    b.beam((-.501, -1.23, .51), (.501, -1.04, 1.66), .024, m['Paint'], segments=4)
    b.beam((.501, -1.23, .51), (-.501, -1.04, 1.66), .024, m['Paint'], segments=4)
    fp.node('Body', b)
    fp.finish('boarding_ladder')


def field_tent():
    fp.reset()
    m = palette(('Canvas', '#62674d', .95), ('CanvasRoof', '#777b5e', .95),
                ('Lining', '#565b44', .98), ('Binding', '#494f3c', .9),
                ('Frame', '#51564d', .51, .48), ('Buckles', '#9d9877', .55, .44))
    b = fp.Builder()
    profile = [(-3.00, 0), (-2.95, 1.44), (-2.72, 2.40), (-2.51, 2.62),
               (0, 3.50), (2.51, 2.62), (2.72, 2.40), (2.95, 1.44), (3.00, 0)]
    outer, inner = [], []
    stations = (-4.00, -2.65, -1.33, 0, 1.33, 2.65, 4.00)
    for i, y in enumerate(stations):
        sag = .034 if i % 2 else 0
        contour = [(x - sag * x / 3 if z else x, y, z - sag if z else z)
                   for x, z in profile]
        outer.append(section_vertices(b, contour))
        inner.append(section_vertices(b, [(x * .985, max(y, -3.95), max(.022, z - .045))
                                          for x, _, z in contour]))
    for i in range(len(stations) - 1):
        for j in range(len(profile) - 1):
            panel = (outer[i][j], outer[i][j + 1], outer[i + 1][j + 1], outer[i + 1][j])
            face(b, panel, m['CanvasRoof' if 2 <= j <= 5 else 'Canvas'])
        join(b, inner[i + 1], inner[i], m['Lining'], closed=False)
        face(b, (outer[i][0], outer[i + 1][0], inner[i + 1][0], inner[i][0]), m['Binding'])
        face(b, (outer[i + 1][-1], outer[i][-1], inner[i][-1], inner[i + 1][-1]), m['Binding'])
    join(b, outer[-1], inner[-1], m['Binding'], closed=False)
    # Use the final arch to close the rear, with a seam down the middle.
    rear_bases = []
    for edge, material, reverse in [(outer[0], m['Canvas'], True),
                                    (inner[0], m['Lining'], False)]:
        base = b.bm.verts.new((0, edge[0].co.y, edge[0].co.z))
        rear_bases.append(base)
        for indices in (range(5), range(4, 9)):
            vertices = [edge[i] for i in indices] + [base]
            face(b, vertices[::-1] if reverse else vertices, material)
    join(b, [inner[0][0], rear_bases[1], inner[0][-1]],
         [outer[0][0], rear_bases[0], outer[0][-1]], m['Binding'], closed=False)

    for i, y in enumerate((-3.92, -1.33, 1.33, 3.91)):
        contour = [(x * .977, y, max(.064, z - .057)) for x, z in profile]
        tube(b, contour, .031, m['Frame'], (0, 1, 0), segments=4)
        for side in (-1, 1):
            b.box((.16, .168, .086), (side * 2.918, y, .043), m['Frame'])
            if i in (1, 2, 3):
                b.box((.060, .16, .122), (side * 2.94, y, 1.417), m['Buckles'])
    for x, z in ((-2.845, 1.378), (0, 3.406), (2.845, 1.378)):
        b.beam((x, -3.93, z), (x, 3.92, z), .025, m['Frame'], segments=5)
    for side in (-1, 1):
        b.beam((side * 2.918, -1.33, .143), (side * 2.86, -3.92, 1.380),
               .022, m['Frame'], segments=4)
        b.beam((side * 2.918, 1.33, .143), (side * 2.86, -1.33, 1.380),
               .022, m['Frame'], segments=4)
        # Folded entrance curtains remain tied back against the outer legs.
        b.skin([[(side * x, 3.972 + depth, z) for x, depth in section] for z, section in [
            (.014, [(2.64, 0), (2.73, .020), (2.87, -.035), (2.993, -.052)]),
            (1.35, [(2.83, 0), (2.86, .026), (2.91, -.022), (2.951, -.047)]),
            (2.37, [(2.60, 0), (2.63, .019), (2.67, -.018), (2.726, -.041)]),
        ]], m['Canvas'], caps=False, closed=False)
        b.box((.121, .064, .067), (side * 2.89, 4.001, 1.355), m['Binding'])
    fp.node('Body', b)
    fp.finish('field_tent')


if __name__ == '__main__':
    runway_light()
    approach_light()
    windsock()
    fuel_truck()
    tow_tractor()
    boarding_ladder()
    field_tent()

