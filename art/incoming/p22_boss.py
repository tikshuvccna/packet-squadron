"""Graphite siege carrier and its wreck for Packet Squadron."""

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


TAU = math.tau
FORWARD = (-math.pi / 2, 0, 0)
AFT = (math.pi / 2, 0, 0)
FOIL_STEPS = 16

# Span, leading edge, centre height, chord, thickness ratio.
SHOULDER = [
    (5.0, 23.0, -1.20, 53.0, .245), (8.5, 26.6, -.80, 57.0, .222),
    (12.0, 30.6, -.35, 60.8, .193), (16.5, 32.2, -.15, 60.0, .170),
    (20.0, 31.9, -.35, 57.7, .155), (24.0, 30.2, -.70, 54.6, .147),
    (28.0, 26.6, -.95, 49.6, .145), (31.7, 21.2, -1.05, 44.0, .150),
    (34.9, 15.0, -1.10, 37.9, .156), (37.5, 8.3, -1.12, 30.5, .162),
    (40.0, 1.5, -1.38, 22.9, .168), (42.4, -3.5, -1.87, 16.4, .163),
    (44.1, -6.2, -2.44, 11.0, .150), (45.0, -9.3, -3.02, 5.2, .110),
]

# Longitudinal stations for the main hull and the armoured prow socket.
KEEL = [
    (-35.0, 3.1, 2.45, -.85, 3.2), (-34.1, 6.0, 3.7, -1.0, 3.5),
    (-31.5, 8.0, 4.8, -1.55, 3.5), (-27.3, 9.1, 5.8, -2.10, 3.5),
    (-21.8, 10.7, 6.6, -2.65, 3.4), (-15.0, 12.1, 7.2, -3.16, 3.2),
    (-8.0, 13.3, 8.0, -3.45, 3.2), (-.5, 13.6, 8.35, -3.65, 3.2),
    (7.0, 13.5, 8.15, -3.60, 3.2), (14.0, 12.6, 7.75, -3.25, 3.3),
    (20.0, 11.6, 7.2, -2.80, 3.6), (25.0, 10.4, 6.45, -2.10, 3.6),
    (29.2, 9.2, 5.6, -1.55, 3.5), (32.1, 7.9, 4.9, -.90, 3.5),
    (34.1, 6.5, 4.15, -.20, 3.2), (35.0, 5.3, 3.55, .05, 3.0),
    (34.87, 4.67, 3.04, .11, 3.0), (33.45, 4.39, 2.80, .16, 3.0),
    (30.11, 4.23, 2.74, .16, 3.0),
]

CARAPACE = [
    (-30.8, 2.6, .9, 2.40, 3.0), (-28.2, 4.8, 1.6, 3.00, 3.1),
    (-24.0, 7.0, 2.7, 4.07, 3.2), (-19.0, 8.6, 3.4, 4.63, 3.1),
    (-13.0, 9.8, 3.96, 4.86, 3.0), (-6.1, 10.15, 4.38, 4.83, 3.3),
    (1.2, 9.8, 4.58, 4.64, 3.25), (8.0, 9.10, 4.42, 4.61, 3.35),
    (14.0, 8.15, 3.80, 4.52, 3.3), (20.0, 6.8, 3.18, 4.02, 3.2),
    (25.5, 5.5, 2.45, 3.52, 3.3), (29.0, 4.1, 1.78, 3.04, 3.1),
    (31.7, 2.6, .73, 3.60, 3.0),
]


def shell(builder, rings, bands, caps, smooth=True):
    """Build a continuous skin with individually finished transition bands."""
    rows = [[builder.bm.verts.new(point) for point in ring] for ring in rings]
    count = len(rows[0])
    faces = []
    for inner, outer, material in zip(rows, rows[1:], bands):
        index = builder._mi(material)
        for k in range(count):
            j = (k + 1) % count
            face = builder.bm.faces.new((inner[k], inner[j], outer[j], outer[k]))
            face.material_index = index
            face.smooth = smooth
            faces.append(face)
    for row, material in zip((rows[0][::-1], rows[-1]), caps):
        if material is not None:
            face = builder.bm.faces.new(row)
            face.material_index = builder._mi(material)
            faces.append(face)
    bmesh.ops.recalc_face_normals(builder.bm, faces=faces)


def section(y, width, height, z, shape, segments):
    power = 2 / shape
    ring = []
    for i in range(segments):
        angle = TAU * i / segments
        c, s = math.cos(angle), math.sin(angle)
        ring.append((width * math.copysign(abs(c) ** power, c), y,
                     z + height * math.copysign(abs(s) ** power, s)))
    return ring


def revolve(builder, origin, axis, profile, bands, caps, segments=32):
    """Revolve radius and axial distance around an arbitrary unit vector."""
    centre = Vector(origin)
    direction = Vector(axis).normalized()
    u = direction.cross(Vector((1, 0, 0))).normalized()
    v = direction.cross(u)
    circle = [u * math.cos(TAU * i / segments) + v * math.sin(TAU * i / segments)
              for i in range(segments)]
    rings = [[centre + direction * distance + spoke * radius for spoke in circle]
             for radius, distance in profile]
    shell(builder, rings, bands, caps)


def at_span(x):
    for a, b in zip(SHOULDER, SHOULDER[1:]):
        if x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:]))
    return SHOULDER[-1][1:]


def shoulder_point(x, chord_fraction, lift):
    lead, centre, chord, thickness = at_span(x)
    y = -chord_fraction
    foil = fp.airfoil(1, 1, FOIL_STEPS)[:FOIL_STEPS + 1]
    for (ya, za), (yb, zb) in zip(foil, foil[1:]):
        if y >= yb:
            z = za + (zb - za) * (y - ya) / (yb - ya)
            return x, lead + y * chord, centre + z * chord * thickness + lift
    return x, lead - chord, centre + lift


def wing_plate(builder, stations, material, height=.33, width_samples=8):
    """Raised armour with a continuous bevel around its curved planform."""
    rings = []
    hinge = (stations[0][0] + stations[-1][0]) / 2
    for scale, lift in ((1, -.45), (1, .045), (.945, height)):
        edges = []
        for x, front, back in stations:
            mid = (front + back) / 2
            edges.append((hinge + (x - hinge) * scale,
                          mid + (front - mid) * scale, mid + (back - mid) * scale))
        contour = [(x, a) for x, a, _ in edges]
        x, a, b = edges[-1]
        contour.extend((x, a + (b - a) * i / width_samples) for i in range(1, width_samples))
        contour.extend((x, b) for x, _, b in reversed(edges))
        x, a, b = edges[0]
        contour.extend((x, b + (a - b) * i / width_samples) for i in range(1, width_samples))
        rings.append([shoulder_point(x, fraction, lift) for x, fraction in contour])
    # Bridge across the curved crown so its interior follows the wing profile.
    shell(builder, rings, (material, material), (material, None), smooth=False)
    crown = []
    for x, a, b in edges:
        across = [shoulder_point(x, a + (b - a) * j / width_samples, height)
                  for j in range(width_samples + 1)]
        crown.append(across)
    bm = builder.bm
    grid = [[bm.verts.new(point) for point in row] for row in crown]
    index = builder._mi(material)
    for row, adjacent in zip(grid, grid[1:]):
        for j in range(width_samples):
            face = bm.faces.new((row[j], row[j + 1], adjacent[j + 1], adjacent[j]))
            face.material_index = index
            face.smooth = True
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0001)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def bay(builder, x, m, damaged=False):
    # A real recessed launch tunnel. The deck terminates well behind the lip.
    def ring(y, z, width, height, skew=0):
        corners = [(-.70, -1), (.70, -1), (1, -.61), (1, .58),
                   (.67, 1), (-.67, 1), (-1, .58), (-1, -.61)]
        return [(x + u * width, y + skew * u, z + v * height) for u, v in corners]

    mouth = 25.6 if damaged else 30.4
    skew = 1.7 if damaged else 0
    sections = [
        (11.0, -7.22, 2.75, 1.6, 0), (15.1, -7.60, 4.25, 2.40, 0),
        (21.6, -7.87, 4.78, 2.97, 0), (mouth - 1.0, -7.88, 4.82, 2.99, skew * .7),
        (mouth, -7.85, 4.68, 2.88, skew), (mouth + .33, -7.90, 4.26, 2.51, skew),
        (mouth + .16, -7.93, 3.88, 2.12, skew), (mouth - 1.15, -7.91, 3.69, 2.05, skew),
        (mouth - 4.9, -7.75, 3.55, 1.93, 0), (mouth - 9.7, -7.65, 3.42, 1.82, 0),
        (mouth - 12.2, -7.58, 3.33, 1.75, 0),
    ]
    shell(builder, [ring(*row) for row in sections],
          [m[key] for key in ('Frame', 'Paint', 'Paint', 'Paint2', 'Alloy', 'Frame',
                              'Alloy', 'Frame', 'Void', 'Void')], (m['Frame'], m['Void']), False)
    for side in (-1, 1):
        # Suspension webs bridge from the tunnel roof into the shoulder.
        a = x + side * 2.9
        shell(builder, [[(a - w, y, base), (a + w, y, base),
                         (a + w, y, top), (a - w, y, top)]
                        for y, w, base, top in ((16.9, .30, -5.55, -4.34),
                                                  (20.3, .57, -5.33, -3.77),
                                                  (23.4, .49, -5.22, -3.81))],
              [m['Frame'], m['Paint2']], (m['Frame'], m['Frame']), False)
        for offset in (0, .85, 1.7, 2.55):
            builder.box((.19, 1.22, .28),
                        (x + side * 3.51, mouth - 3.0 - offset * 1.08, -7.62 + offset * .04),
                        m['Alloy'], bevel=.065)
        for i in range(3):
            y = mouth - 2.55 - 2.35 * i
            deck = -9.84 + .093 * i
            builder.box((.44, 2.05, .18), (x + side * 1.72, y, deck),
                        m['Frame'], bevel=.05)
            if not damaged:
                builder.box((.095, 1.2, .045), (x + side * 1.72, y + .18, deck + .092),
                            m['GlowPilot'], bevel=.018)


def nozzle(builder, origin, radius, m, lit=True):
    profile = [(radius * r, d) for r, d in (
        (.65, -9.1), (.94, -7.6), (1.12, -4.75), (1.15, -2.15), (1.08, -.83),
        (1.0, -.13), (.94, .08), (.81, .08), (.76, -.54), (.71, -1.7),
        (.66, -3.75), (.53, -5.22), (.43, -5.48),
    )]
    bands = ('Frame', 'Paint', 'Paint', 'Paint2', 'Frame', 'Alloy', 'Alloy',
             'Void', 'Alloy', 'Void', 'Frame', 'GlowPilot' if lit else 'Scorch')
    axis = (0, -1, 0)
    revolve(builder, origin, axis, profile, [m[k] for k in bands],
            (m['Frame'], m['Void']), segments=28)
    centre = Vector(origin)
    for i in range(8):
        angle = TAU * (i + .5) / 8
        radial = Vector((math.cos(angle), 0, math.sin(angle)))
        a = centre + radial * radius * 1.102 + Vector((0, 3.98, 0))
        b = centre + radial * radius * 1.083 + Vector((0, 1.12, 0))
        builder.beam(a, b, .104, m['Alloy'], 6, radius2=.076)
    # Stator vanes visible deep in the throat.
    for i in range(8):
        angle = TAU * i / 8
        radial = Vector((math.cos(angle), 0, math.sin(angle)))
        tangent = Vector((-radial.z, 0, radial.x))
        tip = centre + radial * radius * .71 + Vector((0, 3.4, 0))
        hub = centre + radial * radius * .16 + Vector((0, 4.23, 0))
        builder.skin([[p - tangent * .14, p + tangent * .14,
                       p + tangent * .19 + Vector((0, .36, 0)),
                       p - tangent * .10 + Vector((0, .42, 0))] for p in (hub, tip)],
                     m['Alloy'], smooth=False)
    builder.lathe([(radius * r, h) for r, h in ((.25, -.38), (.25, .28), (.15, .69), (.03, .87))],
                  m['Frame'], centre + Vector((0, 4.15, 0)), AFT, segments=16)


def generator_pylon(builder, x, y, z, wing_z, m):
    foot_x = x - 1.7
    rows = [
        (wing_z - 1.2, foot_x, y + .9, 3.75, 4.35),
        (wing_z + .22, foot_x, y + .55, 3.65, 4.17),
        (wing_z + 1.0, x - 1.05, y + .43, 2.83, 3.56),
        (z - .80, x - .21, y + .13, 2.42, 2.83),
        (z - .11, x, y, 2.91, 3.13), (z + .12, x, y, 2.74, 2.98),
    ]
    rings = []
    for height, cx, cy, rx, ry in rows:
        rings.append([(cx + rx * math.cos(TAU * i / 24), cy + ry * math.sin(TAU * i / 24), height)
                      for i in range(24)])
    shell(builder, rings, [m[k] for k in ('Paint', 'Paint2', 'Frame', 'Paint2', 'Alloy')],
          (m['Paint'], m['Frame']))
    for dy in (-2.0, 2.0):
        builder.beam((foot_x - 3.04, y + dy, wing_z - .77),
                     (x - 1.02, y + dy * .78, z + .05), .31, m['Alloy'], 10, radius2=.22)


def generator(x, y, z, m, lit=True):
    part = fp.Builder()
    centre = (x, y, z)
    axis = (0, 0, 1)
    revolve(part, centre, axis,
            [(2.65, -.30), (3.04, .08), (3.16, .44), (2.91, .82), (2.52, .90),
             (2.41, 1.23), (2.47, 1.46)],
            [m[k] for k in ('Frame', 'Paint2', 'Alloy', 'Paint2', 'Frame', 'Alloy')],
            (m['Frame'], m['Frame']), 24)
    light = 'GlowPurple' if lit else 'Scorch'
    revolve(part, centre, axis,
            [(2.25, 1.18), (2.19, 1.58), (2.24, 1.74), (2.24, 1.87), (1.86, 2.02),
             (1.83, 2.50), (2.16, 2.65), (2.16, 2.79), (1.83, 2.94), (1.86, 3.44),
             (2.24, 3.63), (2.24, 3.78), (2.15, 4.00), (2.20, 4.44)],
            [m[k] for k in ('Frame', 'Alloy', light, light, light, 'Alloy', light,
                            light, light, 'Alloy', light, 'Alloy', 'Frame')],
            (m['Frame'], m['Frame']), 24)
    revolve(part, centre, axis,
            [(2.34, 4.01), (2.87, 4.15), (3.08, 4.38), (3.08, 4.72),
             (2.94, 4.98), (2.53, 5.21), (1.64, 5.54), (1.24, 5.67),
             (1.05, 5.58), (.88, 5.34), (.82, 5.37), (.54, 5.56), (.16, 5.60)],
            [m[k] for k in ('Frame', 'Alloy', 'Paint2', 'Frame', 'Paint',
                            'Paint2', 'Alloy', 'Frame', 'Void', light, light, light)],
            (m['Frame'], m[light]), 24)

    for i in range(8):
        angle = TAU * (i + .5) / 8
        rings = []
        for height, radius, half_width, depth, twist in (
                (.48, 2.83, .30, .21, 0), (1.26, 2.77, .28, .23, .040),
                (2.72, 2.38, .18, .14, .102), (4.18, 2.79, .29, .22, .168),
                (4.68, 2.86, .29, .16, .186)):
            a = angle + twist
            radial = Vector((math.cos(a), math.sin(a), 0))
            tangent = Vector((-radial.y, radial.x, 0))
            p = Vector((x, y, z + height)) + radial * radius
            corners = [(-.72, -1), (.72, -1), (1, -.16), (.43, 1), (-.43, 1), (-1, -.16)]
            rings.append([p + tangent * half_width * u + radial * depth * v for u, v in corners])
        part.skin(rings, m['Alloy'], smooth=False)
        a = angle + .18
        part.cylinder(.15, .16, (x + 2.57 * math.cos(a), y + 2.57 * math.sin(a), z + 5.12),
                      m['Frame'], segments=6)
    return part


def core(m):
    part = fp.Builder()
    # The axial reactor cartridge sits behind the fixed prow lip. The dark
    # central strike plate covers the bright conductor behind its perimeter.
    origin = (0, 33.0, .16)
    revolve(part, origin, (0, 1, 0),
            [(2.56, -3.04), (2.63, -1.74), (2.58, -.63), (2.43, -.34),
             (2.33, -.17), (2.31, .04), (2.48, .17), (2.52, .42),
             (2.14, .82), (1.51, 1.07)],
            [m[k] for k in ('Frame', 'Alloy', 'Frame', 'Void', 'GlowPilot',
                            'Frame', 'Alloy', 'Paint2', 'Paint')],
            (m['Frame'], m['Paint']), segments=36)
    for i in range(8):
        angle = TAU * (i + .5) / 8
        radial = Vector((math.cos(angle), 0, math.sin(angle)))
        a = Vector((0, 31.8, .16)) + radial * 3.17
        b = Vector((0, 33.6, .16)) + radial * 2.34
        part.beam(a, b, .27, m['Alloy'], segments=10, radius2=.14)
    # Longitudinal socket keys slide into separate guides in the fixed housing.
    for side in (-1, 1):
        part.box((1.51, 2.58, .86), (side * 2.88, 31.53, .16), m['Frame'],
                 bevel=.19)
    return part


def turret_mount(builder, x, y, z, m):
    builder.lathe([(2.65, -.94), (2.79, -.45), (2.64, -.16), (2.20, -.03),
                   (2.04, .13), (1.85, .27)], m['Frame'], (x, y, z), segments=28)
    for i in range(8):
        angle = TAU * (i + .5) / 8
        builder.cylinder(.125, .12, (x + 2.35 * math.cos(angle),
                         y + 2.35 * math.sin(angle), z - .09), m['Alloy'], segments=6)


def turret(x, y, z, m):
    part = fp.Builder()
    outline = [(-1.78, -1.33), (-1.01, -2.03), (1.01, -2.03), (1.78, -1.33),
               (1.80, .47), (1.25, 1.68), (-1.25, 1.68), (-1.80, .47)]
    rows = [(z + dz, scale, sweep) for dz, scale, sweep in
            ((.15, .85, 0), (.44, 1, 0), (1.42, .98, -.15), (1.87, .67, -.32))]
    shell(part, [[(x + a * size, y + b * size + sweep, h) for a, b in outline]
                 for h, size, sweep in rows], [m['Frame'], m['Paint2'], m['Paint']],
          (m['Frame'], m['Paint']), smooth=False)
    part.cylinder(.72, 3.13, (x, y + .70, z + 1.27), m['Alloy'],
                  rot=(0, math.pi / 2, 0), segments=16)
    part.lathe([(.84, -.65), (.83, .84), (.68, 1.29), (.57, 1.78), (.47, 2.89),
                (.44, 4.24), (.56, 4.45), (.56, 4.84), (.48, 5.02),
                (.28, 5.02), (.25, 4.80), (.24, 4.34)],
               m['Frame'], (x, y, z + 1.27), FORWARD, segments=24)
    part.lathe([(.50, -.18), (.63, -.09), (.63, .10), (.50, .20)],
               m['Alloy'], (x, y + 2.58, z + 1.27), FORWARD, segments=20)
    for side in (-1, 1):
        part.beam((x + side * .80, y + .15, z + 1.13),
                  (x + side * .45, y + 3.10, z + 1.11), .125, m['Alloy'], 8)
        part.box((.26, .93, .48), (x + side * 1.77, y - .62, z + 1.0), m['Frame'],
                 bevel=.10)
    return part


def side_structure(m):
    part = fp.Builder()
    part.wing(SHOULDER, m['Paint'], n=FOIL_STEPS)
    # Lower chine and rear stabiliser both grow out of the main shoulder.
    part.wing([(8.4, 19.2, -3.80, 41.5, .086), (13.3, 23.9, -3.60, 43.3, .086),
               (18.8, 26.6, -3.48, 41.7, .083), (23.5, 26.0, -3.53, 37.6, .091),
               (27.9, 22.0, -2.44, 31.6, .095), (32.5, 14.6, -1.47, 20.5, .10)],
              m['Paint2'], n=15)
    part.wing([(9.1, -7.3, 1.22, 22.7, .177), (13.3, -8.9, 1.54, 23.1, .164),
               (16.3, -11.1, 1.85, 22.7, .151), (20.2, -14.0, 1.91, 20.25, .145),
               (23.6, -16.7, 1.73, 15.25, .140), (27.0, -19.5, 1.31, 9.45, .146),
               (28.3, -21.0, 1.01, 5.5, .15)], m['Paint2'], n=14)
    part.fin([(2.05, -6.6, 22.9, .21), (3.34, -9.9, 21.9, .17),
              (5.34, -14.0, 18.8, .14), (7.12, -18.8, 15.4, .11),
              (7.65, -22.4, 10.7, .10), (7.84, -24.7, 5.3, .093)],
             m['Paint'], x=13.5, cant=.59, n=14)

    panels = [
        ([(10.8, .045, .19), (13.5, .028, .30), (16.5, .022, .36),
          (20, .025, .391), (24, .028, .405), (28, .035, .385), (32, .060, .272),
          (35.0, .11, .167)], 'Paint2', .76),
        ([(19.8, .412, .55), (24, .426, .697), (28, .411, .798),
          (31.7, .349, .839), (34.9, .299, .892), (37.5, .237, .913),
          (40, .242, .907), (42.4, .273, .841), (44.1, .421, .678)], 'Paint2', .58),
        ([(12.7, .52, .74), (16.5, .49, .85), (20, .58, .892),
          (24, .72, .923), (28, .837, .939), (31.7, .88, .95)], 'Paint2', .47),
        ([(9.75, .245, .422), (11.9, .27, .47), (14.5, .365, .463),
          (17.35, .375, .429)], 'Frame', .34),
    ]
    for stations, material, lift in panels:
        panel = fp.Builder()
        wing_plate(panel, stations, m[material], lift)
        part.add(panel)
        panel.bm.free()

    # Radiator trains and opening reinforcement track the sweep of the skin.
    for fx, start, end, number in ((24.7, .52, .642, 4), (28.5, .56, .728, 5),
                                  (33.1, .56, .74, 5), (37.5, .61, .747, 4)):
        for i in range(number):
            fraction = start + (end - start) * i / (number - 1)
            rows = []
            for dx, df, width, height in ((-1.32, .032, .12, .57), (-.97, .023, .25, .90),
                                         (.90, -.020, .25, .86), (1.26, -.028, .12, .59)):
                x, y, z = shoulder_point(fx + dx, fraction + df, 0)
                rows.append([(x, y - width, z + .27), (x, y + width, z + .27),
                             (x, y + width * .79, z + height), (x, y - width * .79, z + height)])
            shell(part, rows, [m['Frame'], m['Alloy'], m['Frame']], (m['Frame'], m['Frame']), False)

    for x, fraction, lift in ((13.1, .084, .74), (17.5, .075, .78), (21.3, .078, .7),
                              (24.2, .084, .75), (28.1, .089, .69), (32.3, .117, .68),
                              (41.3, .53, .54), (42.5, .54, .57), (43.6, .56, .50)):
        p = shoulder_point(x, fraction, lift)
        part.box((.42, .96, .20), p, m['Alloy'], rot=(0, -.07, -.25), bevel=.060)
        part.box((.19, .52, .10), (p[0], p[1], p[2] + .081), m['GlowPilot'],
                 rot=(0, -.07, -.25), bevel=.037)
    nozzle(part, (12.95, -31.98, -3.19), 3.22, m)
    nozzle(part, (20.26, -30.31, -1.02), 2.51, m)
    return part


def bow_sensors(builder, m):
    for side in (-1, 1):
        for i, offset in enumerate((5.81, 6.63, 7.18)):
            x = side * offset
            y = 34.57 - i * .63
            z = 1.99 - i * .42
            revolve(builder, (x, y, z), (0, 1, 0),
                    [(.40, -.77), (.49, -.25), (.45, .13), (.35, .22), (.30, .10),
                     (.25, .07), (.17, .13), (.06, .16)],
                    [m[k] for k in ('Frame', 'Frame', 'Alloy', 'Frame', 'Void', 'GlowPilot', 'GlowPilot')],
                    (m['Frame'], m['GlowPilot']), segments=16)
    # The antennae are buried in the armoured dorsal mast at their feet.
    for side in (-1, 1):
        x = side * 3.60
        builder.lathe([(.80, -.63), (.83, -.27), (.62, .09), (.49, .18)],
                      m['Frame'], (x, -10.1, 8.52), segments=16)
        builder.beam((x, -10.1, 8.47), (x + side * .39, -11.4, 10.81),
                     .15, m['Alloy'], 8, radius2=.066)
        builder.sphere(.12, (x + side * .39, -11.4, 10.78), m['GlowPilot'],
                       segments=10, rings=5)


def wreck_wing(builder, m, left):
    last = 8 if left else 11
    rings = [[(x, y + a, z + b) for a, b in fp.airfoil(chord, th, FOIL_STEPS)]
             for x, y, z, chord, th in SHOULDER[:last]]
    exposed = []
    for i, (x, y, z) in enumerate(rings[-1]):
        angle = TAU * i / len(rings[-1])
        tear = .84 * math.sin(angle * 7) + .53 * math.cos(angle * 11)
        exposed.append((x + 1.48 + tear, y - .4 + tear * .65, z - .67 + tear * .29))
    mean_y = sum(y for _, y, _ in exposed) / len(exposed)
    mean_z = sum(z for _, _, z in exposed) / len(exposed)
    inner = [(x - .62, mean_y + (y - mean_y) * .89, mean_z + (z - mean_z) * .77)
             for x, y, z in exposed]
    scale = (-1, 1, 1) if left else (1, 1, 1)
    part = fp.Builder()
    shell(part, rings + [exposed, inner], [m['Paint']] * (last - 1) + [m['Scorch'], m['Alloy']],
          (m['Paint'], m['Scorch']))
    cut_x = rings[-1][0][0]
    for i, fraction in enumerate((.16, .25, .37, .49, .62, .76)):
        _, y, z = shoulder_point(cut_x, fraction, -.71)
        tip = cut_x + (4.71, 3.02, 5.4, 3.7, 2.42, 2.9)[i]
        part.beam((cut_x - 1.68, y, z - .78), (tip, y - 1.28, z - 1.92),
                  .33, m['Alloy'], 8, radius2=.10)
    for i, fraction in enumerate((.19, .38, .58, .78)):
        _, y, z = shoulder_point(cut_x, fraction, -.05)
        part.skin([[(cut_x - 2.2, y - 1.3, z - .31), (cut_x - 2.2, y + 1.15, z - .26),
                    (cut_x - 2.2, y + 1.15, z), (cut_x - 2.2, y - 1.3, z -.06)],
                   [(cut_x + 1.45, y - 1.26, z - 1.6), (cut_x + 1.1, y + .71, z - 1.1),
                    (cut_x + 1.1, y + .71, z -.94), (cut_x + 1.45, y - 1.26, z - 1.42)],
                   [(cut_x + 3.1, y - .56, z - 2.27 - i * .15),
                    (cut_x + 2.45, y + .36, z - 2.41 - i * .15),
                    (cut_x + 2.45, y + .36, z - 2.31 - i * .15),
                    (cut_x + 3.1, y - .56, z - 2.18 - i * .15)]], m['Scorch'], smooth=False)
    nozzle(part, (12.95, -31.7, -3.35), 3.22, m, lit=False)
    if not left:
        nozzle(part, (20.46, -29.84, -1.58), 2.51, m, lit=False)
    builder.add(part, scale=scale)
    part.bm.free()


def wreck(m):
    part = fp.Builder()
    rings = [section(*row, 48) for row in KEEL[:14]]
    rings.append([(x * .82, y + 1.3 + 1.05 * math.sin(TAU * i * 5 / 48), z * .82)
                  for i, (x, y, z) in enumerate(rings[-1])])
    rings.append([(x * .87, y - 3.35, z * .85) for x, y, z in rings[-1]])
    shell(part, rings, [m['Paint']] * 13 + [m['Scorch'], m['Void']], (m['Paint'], m['Scorch']))
    part.loft(CARAPACE[:10] + [(22.2, 4.87, 2.63, 3.73, 3.2), (24.4, 2.4, 1.13, 4.93, 3)],
              m['Paint2'], segments=48)
    for side in (-1, 1):
        wreck_wing(part, m, left=side < 0)
        bay(part, side * 15.40, m, damaged=True)
        turret_mount(part, side * 14.7, 9.55, 5.22, m)
        part.beam((side * 3.4, 27.2, -.9), (side * 4.68, 33.1, -2.12),
                  .44, m['Alloy'], 12, radius2=.18)
        part.beam((side * 2.9, 27.8, 1.7), (side * 5.82, 33.45, 2.59),
                  .34, m['Scorch'], 10, radius2=.11)
    generator_pylon(part, 29.3, 14.9, 5.96, 2.59, m)
    burned = generator(0, 0, 0, m, lit=False)
    part.add(burned, offset=(29.3, 14.9, 5.89), rot=(.27, -.25, .15))
    burned.bm.free()
    for x, y, low in ((-26.8, 15.2, 2.35), (-30.1, -12.5, .95), (36.8, -12.1, .43)):
        part.lathe([(2.3, -.77), (2.85, -.21), (2.64, .31), (1.83, .69),
                    (1.54, .84), (1.18, .38)], m['Scorch'], (x, y, low), segments=24)
        for dx, dy, length in ((-.81, .68, 1.92), (.59, .95, 1.49), (.83, -.65, 2.29)):
            part.beam((x + dx * .45, y + dy * .45, low + .07),
                      (x + dx, y + dy, low + length), .24, m['Alloy'], 9, radius2=.10)
    return part


def boss_mothership():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal, emit) for name, color, rough, metal, emit in [
        ('Paint', '#383e46', .43, .50, 0), ('Paint2', '#545b64', .40, .58, 0),
        ('Frame', '#272a32', .46, .69, 0), ('Alloy', '#838891', .37, .74, 0),
        ('Void', '#12131a', .71, .16, 0), ('Scorch', '#292226', .79, .25, 0),
        ('GlowPurple', '#c25bff', .29, .18, 4.1), ('GlowPilot', '#884cc4', .36, .22, 1.35),
    ]}

    body = fp.Builder()
    bands = ['Frame'] * 2 + ['Paint'] * 12 + ['Paint2', 'Alloy', 'Frame', 'Void']
    shell(body, [section(*row, 40) for row in KEEL], [m[key] for key in bands],
          (m['Frame'], m['Void']))
    body.loft(CARAPACE, m['Paint2'], segments=40)
    side = side_structure(m)
    mounts = ((29.3, 14.9, 5.96, 2.59), (37.35, -12.45, 6.33, .86))
    for x, y, z, base in mounts:
        generator_pylon(side, x, y, z, base, m)
    turret_mount(side, 14.7, 9.55, 5.22, m)
    body.add(side)
    body.add(side, scale=(-1, 1, 1))
    side.bm.free()
    bow_sensors(body, m)

    root = fp.node('Body', body)
    fp.node('Core', core(m), pivot=(0, 33.0, .16), parent=root)
    for i, (x, y, z, _) in enumerate(mounts):
        for j, sign in enumerate((-1, 1)):
            centre = (sign * x, y, z)
            index = 2 * i + j + 1
            fp.node(f'WeakPoint_{index}', generator(*centre, m), pivot=centre, parent=root)
    for index, sign in enumerate((-1, 1), start=1):
        x = sign * 14.7
        pivot = (x, 9.55, 5.22)
        yaw = fp.node(f'Yaw_{index}', turret(*pivot, m), pivot=pivot, parent=root)
        fp.empty(f'Muzzle_{index}', (x, pivot[1] + 5.04, pivot[2] + 1.27), parent=yaw)
        launch_tunnel = fp.Builder()
        bay(launch_tunnel, sign * 15.40, m)
        fp.node(f'Bay_{index}', launch_tunnel, pivot=(sign * 15.40, 30.74, -7.93), parent=root)
    fp.node('Wreck', wreck(m), parent=root)
    fp.finish('boss_mothership')


if __name__ == '__main__':
    boss_mothership()
