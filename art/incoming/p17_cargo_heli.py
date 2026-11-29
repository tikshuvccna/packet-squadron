"""Four-engine cargo transport and rescue helicopter for Packet Squadron."""
import math
import os
import sys

from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


ALONG_Y = (-math.pi / 2, 0, 0)
ALONG_X = (0, math.pi / 2, 0)
ANGLES = (-90, -68, -58, -45, -35, -25, -15, -10, 0, 5, 10, 15, 20, 25,
          35, 45, 50, 55, 60, 80, 88, 90, 92, 100, 120, 125, 130,
          135, 145, 155, 160, 165, 170, 175, 180, 190, 195, 205, 215, 225,
          238, 248)
RAMP_START, RAMP_HINGE = -16.58, -9.68
RAMP_SIDE = 45


def materials(primary, secondary):
    for name, color, rough, metal, emit in (
        ('Paint', primary, .36, .10, 0),
        ('Paint2', secondary, .38, .13, 0),
        ('Glass', '#294955', .18, .38, 0),
        ('Metal', '#a4afb3', .31, .71, 0),
        ('DarkMetal', '#38444a', .42, .52, 0),
        ('Seal', '#202b30', .60, .08, 0),
        ('GlowRed', '#ef5142', .26, .05, 1.2),
        ('GlowGreen', '#52cb9b', .26, .05, 1.1),
        ('GlowWhite', '#e7f4ff', .22, .08, 1.4),
    ):
        fp.mat(name, color, rough, metal, emit)


def face(builder, vertices, material, smooth=False):
    surface = builder.bm.faces.new(vertices)
    surface.material_index = builder._mi(material)
    surface.smooth = smooth


def section_point(row, angle):
    y, width, height, centre, shape = row
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    power = 2 / shape
    return Vector((width * math.copysign(abs(c) ** power, c), y,
                   centre + height * math.copysign(abs(s) ** power, s)))


def profile_point(rows, y, angle):
    for a, b in zip(ANGLES, (*ANGLES[1:], 270)):
        if a <= angle <= b:
            span = (angle - a) / (b - a)
            break
    for first, last in zip(rows, rows[1:]):
        if y <= last[0]:
            t = (y - first[0]) / (last[0] - first[0])
            start = section_point(first, a).lerp(section_point(first, b), span)
            end = section_point(last, a).lerp(section_point(last, b), span)
            return start.lerp(end, t)
    return section_point(rows[-1], a).lerp(section_point(rows[-1], b), span)


def fair_shell(builder, rows, coating, ramp=None):
    """Build an indexed shell with shared windscreen, frame and paint boundaries."""
    rings = [[builder.bm.verts.new(section_point(row, a)) for a in ANGLES]
             for row in rows]
    for i, (back, front) in enumerate(zip(rings, rings[1:])):
        y = (rows[i][0] + rows[i + 1][0]) * .5
        for j, (angle, next_angle) in enumerate(zip(ANGLES, (*ANGLES[1:], 270))):
            a = (angle + next_angle) * .5
            side = min(a, 180 - a)
            if ramp and RAMP_START < y < RAMP_HINGE and side < -90 + RAMP_SIDE:
                continue
            k = (j + 1) % len(ANGLES)
            face(builder, (back[j], front[j], front[k], back[k]), coating(y, side), True)
    face(builder, rings[0], coating(rows[0][0], 0))
    face(builder, rings[-1][::-1], coating(rows[-1][0], 0))
    if ramp:
        cargo_ramp(builder, ramp, rows, rings)
        for vertex in list(builder.bm.verts):
            if not vertex.link_faces:
                builder.bm.verts.remove(vertex)


def patch_border(grid):
    return (grid[0] + [row[-1] for row in grid[1:]]
            + grid[-1][-2::-1] + [row[0] for row in grid[-2:0:-1]])


def cargo_ramp(body, door, rows, rings):
    """Line the opening and give the hinged shell a closed, ribbed inner deck."""
    indices = [i for i, row in enumerate(rows) if RAMP_START <= row[0] <= RAMP_HINGE]
    left = ANGLES.index(270 - RAMP_SIDE)
    right = ANGLES.index(-90 + RAMP_SIDE)
    slots = [*range(left, len(ANGLES)), *range(right + 1)]
    cutout = [[rings[i][j] for j in slots] for i in indices]
    border = patch_border(cutout)
    middle = (RAMP_START + RAMP_HINGE) / 2
    lower, upper = [], []
    for row in cutout:
        deck_z = row[0].co.z + .065
        lower_row, upper_row = [], []
        for vertex in row:
            point = vertex.co.copy()
            point.x *= .991
            point.y = middle + (point.y - middle) * .995
            point.z -= .004
            lower_row.append(door.bm.verts.new(point))
            point.z = deck_z
            upper_row.append(door.bm.verts.new(point))
        lower.append(lower_row)
        upper.append(upper_row)

    # The sill and dark interior remain with the fuselage when the ramp opens.
    liner = []
    for row in cutout:
        edge_z = row[0].co.z
        liner.append([body.bm.verts.new((v.co.x * .96, v.co.y, edge_z + .32))
                      for v in row])
    inside = patch_border(liner)
    outer_door, inner_door = patch_border(lower), patch_border(upper)
    for j in range(len(border)):
        k = (j + 1) % len(border)
        face(body, (border[j], inside[j], inside[k], border[k]), 'DarkMetal')
        face(door, (outer_door[j], outer_door[k], inner_door[k], inner_door[j]), 'Metal')
    for i in range(len(lower) - 1):
        for j in range(len(slots) - 1):
            k = j + 1
            face(body, (liner[i][j], liner[i + 1][j], liner[i + 1][k], liner[i][k]), 'Seal')
            face(door, (lower[i][j], lower[i + 1][j], lower[i + 1][k], lower[i][k]), 'Paint2', True)
            face(door, (upper[i][j], upper[i][k], upper[i + 1][k], upper[i + 1][j]), 'DarkMetal')
    for row in upper[1:-1]:
        edge = row[0].co
        door.box((abs(edge.x) * 1.92, .075, .027), (0, edge.y, edge.z + .009),
                 'Metal', bevel=.008)


def swept_tube(builder, path, material, sides=10):
    """Sweep a pipe along a path of (centre, radius) pairs."""
    points = [Vector(p) for p, _ in path]
    loop = (points[0] - points[-1]).length < .0001
    rings = []
    for i, (p, (_, radius)) in enumerate(zip(points, path)):
        if loop:
            axis = (points[(i + 1) % (len(points) - 1)]
                    - points[(i - 1) % (len(points) - 1)]).normalized()
        else:
            axis = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        ref = Vector((1, 0, 0)) if abs(axis.x) < .85 else Vector((0, 1, 0))
        u = axis.cross(ref).normalized()
        v = axis.cross(u)
        rings.append([p + radius * (u * math.cos(math.tau * j / sides)
                                    + v * math.sin(math.tau * j / sides))
                      for j in range(sides)])
    builder.skin(rings, material, caps=not loop)


def foil_blade(builder, origin, radial, tangent, stations, tip_start, n=6):
    """Build a tapered, twisted blade in the plane defined by radial and tangent."""
    origin, radial, tangent = Vector(origin), Vector(radial), Vector(tangent)
    normal = radial.cross(tangent)
    rings = []
    for radius, sweep, rise, chord, depth, pitch in stations:
        ring = []
        for c, t in fp.airfoil(chord, depth, n):
            c += chord * .43
            ring.append(origin + radial * radius
                        + tangent * (sweep + c * math.cos(pitch) - t * math.sin(pitch))
                        + normal * (rise + c * math.sin(pitch) + t * math.cos(pitch)))
        rings.append(ring)
    blade = fp.Builder().skin(rings, 'DarkMetal')
    tip = blade._mi('Paint2')
    for panel in blade.bm.faces:
        span = (panel.calc_center_median() - origin).dot(radial)
        if span >= tip_start:
            panel.material_index = tip
    builder.add(blade)


def inset_lamp(body, anchor, outward, radius):
    p, n = Vector(anchor), Vector(outward).normalized()
    body.beam(p - n * .035, p + n * .085, radius, 'DarkMetal', 16,
              radius2=radius * .94)
    body.beam(p + n * .046, p + n * .092, radius * .79, 'GlowWhite', 16)


CARGO_HULL = (
    (-17.0, .27, .36, -2.14, 2.2), (-16.85, .49, .50, -2.18, 2.4),
    (-16.58, .76, .67, -2.25, 2.5), (-16.1, 1.10, .86, -2.34, 2.6),
    (-15.45, 1.43, 1.10, -2.46, 2.8), (-14.65, 1.77, 1.41, -2.60, 3.1),
    (-13.65, 2.05, 1.75, -2.77, 3.4), (-12.43, 2.27, 2.05, -2.94, 3.6),
    (-11.0, 2.44, 2.38, -3.05, 3.8), (-9.68, 2.55, 2.64, -3.18, 3.9),
    (-8.2, 2.61, 2.76, -3.19, 3.85), (-5.7, 2.65, 2.80, -3.17, 3.65),
    (-3.1, 2.67, 2.82, -3.13, 3.55), (0, 2.68, 2.83, -3.10, 3.5),
    (3.5, 2.68, 2.83, -3.10, 3.5), (6.8, 2.66, 2.81, -3.09, 3.45),
    (8.85, 2.61, 2.76, -3.08, 3.3), (9.04, 2.60, 2.75, -3.08, 3.28),
    (9.61, 2.56, 2.72, -3.08, 3.24), (9.80, 2.55, 2.71, -3.08, 3.22),
    (10.89, 2.47, 2.64, -3.07, 3.1), (11.04, 2.46, 2.63, -3.07, 3.08),
    (11.33, 2.43, 2.59, -3.07, 3.05), (11.51, 2.41, 2.56, -3.07, 3.0),
    (12.69, 2.28, 2.41, -3.10, 2.85), (12.87, 2.26, 2.39, -3.10, 2.82),
    (13.72, 2.07, 2.15, -3.22, 2.72), (14.45, 1.83, 1.83, -3.41, 2.65),
    (14.62, 1.77, 1.74, -3.46, 2.57), (15.24, 1.46, 1.42, -3.62, 2.48),
    (15.85, 1.07, 1.03, -3.72, 2.3), (16.40, .69, .66, -3.79, 2.12),
    (16.79, .33, .33, -3.80, 2.0), (17.0, .074, .094, -3.80, 2.0),
)


def cargo_coating(y, a):
    if 10.89 < y < 14.62 and 20 < a < 90:
        if 11.04 < y < 12.69 and 25 < a < 55:
            return 'Glass'
        if 12.87 < y < 14.45 and (25 < a < 50 or 55 < a < 88):
            return 'Glass'
        if a < 60 or y > 12.69:
            return 'Seal'
    if 8.85 < y < 9.8 and 5 < a < 25:
        return 'Glass' if 9.04 < y < 9.61 and 10 < a < 20 else 'Seal'
    if a < -15 or (y < -13.65 and a < 5):
        return 'Paint2'
    return 'Paint'


def cargo_wings(body):
    stations = (
        (.60, 6.10, -.40, 11.05, .129), (2.25, 5.92, -.34, 10.48, .121),
        (3.9, 5.55, -.24, 9.65, .114), (6.0, 4.77, -.12, 8.65, .109),
        (8.7, 3.91, .05, 7.71, .104), (11.5, 3.02, .26, 6.84, .100),
        (14.0, 2.15, .47, 5.94, .096), (16.3, 1.32, .70, 5.10, .092),
        (18.1, .54, .86, 4.39, .092), (19.25, -.03, .99, 3.49, .090),
        (19.81, -.44, 1.14, 2.62, .093), (20.0, -.81, 1.23, 1.71, .097),
    )
    wing = fp.Builder().wing(stations, 'Paint', n=9)
    blue = wing._mi('Paint2')
    for panel in wing.bm.faces:
        centre = panel.calc_center_median()
        if centre.x > 18.1:
            panel.material_index = blue
    for sign in (-1, 1):
        body.add(wing, scale=(sign, 1, 1))
        body.sphere(1, (19.72 * sign, -.68, 1.11),
                    'GlowGreen' if sign > 0 else 'GlowRed',
                    (.19, .21, .076), segments=12, rings=6)
        for x, y, z, length in ((5.12, -3.98, -.52, 2.73),
                                (10.04, -3.82, -.12, 2.28),
                                (14.93, -3.65, .27, 1.79)):
            pod = fp.Builder().loft([(y - length * f, w, h, z + dz)
                                    for f, w, h, dz in (
                                        (.59, .039, .052, .09), (.43, .14, .14, .02),
                                        (.20, .23, .23, 0), (-.11, .28, .26, .01),
                                        (-.36, .25, .22, .09), (-.49, .11, .10, .19),
                                    )], 'Paint2', segments=8)
            body.add(pod, offset=(x * sign, 0, 0))

    body.loft([(-7.8, .36, .115, -.39), (-6.55, 1.34, .34, -.40),
               (-4.2, 2.04, .60, -.41), (-1.4, 2.26, .69, -.38),
               (2.8, 2.20, .71, -.36), (5.25, 1.85, .56, -.39),
               (6.5, 1.03, .33, -.42), (7.2, .25, .11, -.53)],
              'Paint', segments=24)
    body.fin([(-.58, -7.93, 8.71, .105), (.55, -9.24, 7.51, .109),
              (1.57, -10.58, 6.32, .111), (2.80, -11.51, 5.24, .115),
              (4.18, -12.31, 4.18, .112), (5.28, -12.97, 3.26, .106),
              (5.81, -13.29, 2.67, .104), (6.0, -13.52, 2.08, .100)],
             'Paint2', n=10)
    body.wing([(.032, -11.19, 3.96, 5.09, .124), (1.13, -11.53, 4.05, 4.72, .116),
               (2.51, -11.96, 4.18, 4.08, .108), (4.75, -12.90, 4.36, 3.09, .101),
               (6.52, -13.66, 4.55, 2.33, .095), (7.3, -14.10, 4.64, 1.80, .090),
               (7.48, -14.29, 4.67, 1.32, .092)], 'Paint', n=9, mirror=True)
    body.loft([(-16.39, .04, .05, 3.98), (-16.15, .21, .14, 3.98),
               (-15.60, .32, .27, 3.98), (-13.2, .37, .33, 3.98),
               (-11.82, .29, .27, 3.98), (-11.17, .09, .11, 3.98)],
              'Paint2', segments=14)
    body.sphere(1, (0, -15.25, 5.88), 'GlowWhite', (.136, .19, .121),
                segments=12, rings=6)


def cargo_engine(body, x, leading, z):
    pod = fp.Builder()
    sections = [
        (-5.40, .25, .27, z + .01), (-5.16, .47, .47, z),
        (-4.58, .75, .69, z), (-3.60, .93, .91, z + .12),
        (-2.56, .97, 1.03, z + .14), (-1.54, 1.00, 1.05, z + .12),
        (-.48, 1.06, 1.00, z + .04),
        (.50, 1.08, .95, z), (1.19, 1.01, .87, z),
        (1.51, .88, .76, z), (1.75, .70, .62, z),
    ]
    pod.loft([(leading + y, w, h, cz) for y, w, h, cz in sections],
             'Paint2', segments=20)
    seam = pod._mi('DarkMetal')
    for panel in pod.bm.faces:
        p = panel.calc_center_median()
        if -1.5 < p.y - leading < 1.51 and abs(p.x) > .95 and z + .13 < p.z < z + .40:
            panel.material_index = seam
    centre = (0, leading - 5.03, z)
    pod.lathe([(.41, .31), (.44, .10), (.408, -.22), (.374, -.49),
               (.333, -.51), (.309, -.43), (.296, -.15), (.261, .042)],
              'DarkMetal', centre, ALONG_Y, segments=12)
    pod.lathe([(.69, -.06), (.72, .02), (.707, .12), (.661, .22),
               (.616, .30), (.536, .37)],
              'Metal', (0, leading + 1.65, z), ALONG_Y, segments=14)
    body.add(pod, offset=(x, 0, 0))

    prop = fp.Builder()
    hub = (x, leading + 1.99, z)
    prop.lathe([(.49, -.025), (.54, .05), (.535, .18), (.49, .29),
                (.403, .41), (.285, .54), (.141, .631), (.046, .666)],
               'Paint', hub, ALONG_Y, segments=20)
    blade_rows = [
        (.43, 0, .01, .31, .23, .51), (.66, -.008, .018, .49, .18, .45),
        (1.07, -.067, .032, .64, .128, .32),
        (1.66, -.15, .06, .57, .105, .22), (2.14, -.24, .10, .44, .10, .17),
        (2.62, -.36, .14, .29, .10, .12), (2.86, -.428, .17, .20, .095, .10),
        (2.94, -.45, .19, .07, .12, .10),
    ]
    for i in range(6):
        a = math.tau * i / 6
        foil_blade(prop, (x, hub[1] + .16, z),
                   (math.sin(a), 0, math.cos(a)), (math.cos(a), 0, -math.sin(a)),
                   blade_rows, 2.72, n=4)
    return prop, hub


def cargo_details(body):
    fairing = fp.Builder().loft([
        (-7.48, .06, .08, -4.60, 2.0), (-7.03, .31, .31, -4.62, 2.2),
        (-6.21, .56, .56, -4.67, 2.5), (-5.10, .73, .68, -4.71, 2.8),
        (-3.4, .75, .71, -4.72, 3.1), (-1.42, .73, .68, -4.63, 3.1),
        (.25, .59, .56, -4.48, 2.8), (1.47, .35, .34, -4.35, 2.5),
        (2.1, .079, .08, -4.24, 2.1),
    ], 'Paint2', segments=16)
    for sign in (-1, 1):
        body.add(fairing, offset=(sign * 2.13, 0, 0))
        for y in (6.75, -7.41):
            outline = [(y - .62, 5), (y - .62, 20), (y - .56, 25),
                       (y + .51, 25), (y + .57, 20), (y + .57, 5),
                       (y + .51, 0), (y - .56, 0), (y - .62, 5)]
            path = []
            for p_y, angle in outline:
                p = profile_point(CARGO_HULL, p_y, angle)
                p.x = (p.x + .005) * sign
                path.append((p, .016))
            swept_tube(body, path, 'DarkMetal', 5)
        p = profile_point(CARGO_HULL, 14.15, -20)
        inset_lamp(body, (sign * p.x, p.y, p.z), (sign * .46, .80, -.17), .14)
    body.fin([(-.67, 9.0, .64, .18), (-.38, 8.88, .44, .16),
              (-.23, 8.73, .25, .14)], 'DarkMetal', n=5)
    body.beam((0, -6.42, -5.96), (0, -6.98, -6.09), .061, 'Metal', 8, radius2=.024)


def plane_cargo():
    fp.reset()
    materials('#eaf0f1', '#559dc4')
    body, ramp = fp.Builder(), fp.Builder()
    fair_shell(body, CARGO_HULL, cargo_coating, ramp)
    cargo_wings(body)
    cargo_details(body)
    props = []
    for x, leading, z in ((-13.1, 2.47, -.36), (-6.9, 4.48, -.52),
                          (6.9, 4.48, -.52), (13.1, 2.47, -.36)):
        props.append(cargo_engine(body, x, leading, z))
    root = fp.node('Body', body)
    fp.node('RampDoor', ramp, pivot=(0, RAMP_HINGE, -5.33), parent=root)
    for i, (prop, pivot) in enumerate(props, 1):
        fp.node(f'Prop_{i}', prop, pivot=pivot, parent=root)
    fp.finish('plane_cargo')


RESCUE_HULL = (
    (-3.25, .21, .26, .16, 2.2), (-3.02, .39, .47, .04, 2.4),
    (-2.67, .63, .69, -.11, 2.6), (-2.19, .86, .93, -.27, 2.85),
    (-1.68, 1.04, 1.12, -.37, 3.03), (-1.35, 1.13, 1.21, -.40, 3.12),
    (-1.23, 1.16, 1.23, -.40, 3.16), (-.34, 1.26, 1.30, -.41, 3.27),
    (-.22, 1.27, 1.31, -.41, 3.29), (.21, 1.30, 1.33, -.41, 3.31),
    (.33, 1.31, 1.33, -.41, 3.32), (1.36, 1.35, 1.37, -.40, 3.38),
    (2.55, 1.38, 1.40, -.37, 3.38), (2.68, 1.38, 1.40, -.36, 3.38),
    (3.02, 1.39, 1.41, -.34, 3.36), (3.42, 1.39, 1.42, -.32, 3.32),
    (3.55, 1.39, 1.43, -.31, 3.30), (4.43, 1.38, 1.43, -.30, 3.20),
    (5.22, 1.33, 1.39, -.32, 3.0), (5.39, 1.32, 1.36, -.34, 2.97),
    (5.54, 1.30, 1.33, -.37, 2.93), (6.16, 1.25, 1.24, -.45, 2.8),
    (6.76, 1.17, 1.10, -.56, 2.73), (7.19, 1.04, .95, -.64, 2.6),
    (7.52, .92, .78, -.71, 2.48), (7.65, .85, .69, -.75, 2.4),
    (7.92, .71, .53, -.83, 2.3), (8.16, .52, .37, -.89, 2.2),
    (8.37, .29, .24, -.91, 2.0), (8.49, .085, .084, -.91, 2.0),
)


def rescue_coating(y, a):
    if -1.35 < y < -.22 and 0 < a < 35:
        return 'Glass' if -1.23 < y < -.34 and 5 < a < 25 else 'Seal'
    if .21 < y < 2.68 and -10 < a < 35:
        return 'Glass' if .33 < y < 2.55 and -5 < a < 25 else 'Seal'
    if 3.42 < y < 5.39 and -10 < a < 60:
        return 'Glass' if 3.55 < y < 5.22 and -5 < a < 50 else 'Seal'
    if 5.39 < y < 7.65 and 10 < a < 90:
        if 5.54 < y < 7.52 and (15 < a < 45 or 50 < a < 88):
            return 'Glass'
        return 'Seal'
    if -35 < a < -15 or (y < -2.19 and a > 35):
        return 'Paint2'
    if a < -58:
        return 'DarkMetal'
    return 'Paint'


def rescue_skids(body):
    for sign in (-1, 1):
        x = sign * 1.53
        stations = [
            (-2.30, -2.34, .049), (-2.25, -2.39, .076), (-2.09, -2.42, .089),
            (-1.73, -2.42, .093), (-.55, -2.42, .093), (1.42, -2.42, .094),
            (3.50, -2.42, .094), (4.58, -2.42, .094), (5.10, -2.40, .092),
            (5.46, -2.30, .088), (5.72, -2.08, .081), (5.85, -1.82, .069),
            (5.88, -1.67, .038),
        ]
        swept_tube(body, [((x, y, z), r) for y, z, r in stations], 'DarkMetal', 10)
        for y in (-.78, 3.65):
            swept_tube(body, [((x * .48, y, -1.53), .096),
                              ((x * .65, y - .008, -1.61), .094),
                              ((x * .81, y - .07, -1.83), .084),
                              ((x * .95, y - .15, -2.19), .079),
                              ((x, y - .24, -2.42), .078)], 'Metal', 8)
            body.beam((x, y - .37, -2.42), (x, y - .12, -2.42),
                      .109, 'Metal', 10)
        body.box((.23, 1.65, .075), (x, 1.88, -2.30), 'DarkMetal', bevel=.025)
        for y in (1.26, 2.51):
            body.box((.15, .13, .15), (x, y, -2.36), 'DarkMetal', bevel=.021)


def rescue_tail(body):
    body.loft([
        (-8.50, .087, .074, .59), (-8.34, .16, .13, .61), (-8.02, .23, .18, .60),
        (-7.47, .26, .21, .58), (-6.83, .28, .24, .55), (-6.02, .31, .27, .53),
        (-5.29, .33, .30, .49), (-4.37, .37, .35, .43), (-3.55, .42, .39, .36),
        (-2.77, .49, .44, .31), (-2.21, .56, .46, .28), (-1.88, .39, .32, .29),
    ], 'Paint', segments=16)
    body.fin([(.42, -7.00, 1.42, .144), (.69, -7.18, 1.30, .146),
              (1.05, -7.38, 1.09, .144), (1.46, -7.59, .91, .14),
              (1.77, -7.76, .73, .135), (1.94, -7.93, .56, .13),
              (2.00, -8.08, .36, .12)], 'Paint2', n=7)
    body.fin([(-.58, -8.02, .31, .159), (-.48, -7.85, .53, .154),
              (-.17, -7.58, .80, .152), (.19, -7.29, 1.12, .145),
              (.48, -7.18, 1.28, .14)], 'Paint', n=5)
    body.wing([(.12, -5.72, .53, 1.22, .137), (.35, -5.77, .53, 1.18, .123),
               (.77, -5.94, .56, 1.01, .108), (1.08, -6.07, .59, .87, .104),
               (1.25, -6.20, .60, .65, .106)], 'Paint2', n=5, mirror=True)
    body.sphere(1, (0, -8.25, 1.98), 'GlowRed', (.064, .083, .054),
                segments=12, rings=6)
    body.beam((0, -5.47, .766), (0, -5.70, 1.04), .027, 'DarkMetal', 8,
              radius2=.010)

    pivot = (.435, -7.81, 1.10)
    body.beam((-.04, pivot[1], pivot[2]), (.32, pivot[1], pivot[2]), .131, 'Paint', 16,
              radius2=.099)
    body.beam((.18, pivot[1], pivot[2]), pivot, .065, 'Metal', 12)
    rotor = fp.Builder().lathe([(.086, -.080), (.126, -.039), (.149, -.004),
                                (.138, .042), (.088, .094), (.041, .108)],
                               'Metal', pivot, ALONG_X, segments=14)
    rows = [(.095, 0, 0, .133, .20, .33), (.17, 0, .001, .145, .16, .27),
            (.30, -.009, 0, .168, .13, .20), (.53, -.023, .002, .152, .12, .16),
            (.73, -.038, .003, .119, .11, .13), (.88, -.048, .006, .089, .11, .11),
            (.92, -.057, .006, .041, .12, .10)]
    for i in range(4):
        a = .33 + math.tau * i / 4
        foil_blade(rotor, pivot, (0, math.sin(a), math.cos(a)),
                   (0, -math.cos(a), math.sin(a)), rows, .74, n=4)
    return rotor, pivot


def rescue_powerplant(body):
    body.loft([
        (-2.49, .11, .12, .67, 2), (-2.18, .39, .27, .78, 2.3),
        (-1.49, .69, .43, .98, 2.7), (-.62, .77, .49, 1.10, 2.9),
        (.40, .80, .54, 1.13, 3.0), (1.49, .77, .56, 1.14, 3.0),
        (2.46, .72, .52, 1.14, 2.85), (3.24, .64, .46, 1.11, 2.65),
        (3.81, .49, .31, 1.08, 2.4), (4.24, .28, .19, 1.07, 2.2),
        (4.57, .076, .072, 1.05, 2.0),
    ], 'Paint', segments=18)
    pod = fp.Builder().loft([
        (-2.22, .11, .13, .92), (-2.02, .29, .25, .98),
        (-1.67, .41, .34, 1.03), (-1.15, .46, .37, 1.10),
        (-.20, .43, .38, 1.13), (.90, .40, .35, 1.14),
        (1.97, .40, .33, 1.16), (2.90, .43, .34, 1.15),
        (3.49, .40, .32, 1.12), (3.70, .347, .285, 1.10),
        (3.81, .341, .279, 1.10), (3.88, .309, .253, 1.10),
        (3.889, .275, .224, 1.10), (3.834, .249, .204, 1.10),
        (3.730, .229, .188, 1.10), (3.610, .204, .167, 1.10),
    ], 'Paint2', segments=14)
    inner, lip = pod._mi('Seal'), pod._mi('DarkMetal')
    for panel in pod.bm.faces:
        p = panel.calc_center_median()
        if p.y >= 3.60:
            aperture = math.hypot(p.x, (p.z - 1.10) / .82)
            if aperture < .257:
                panel.material_index = inner
            elif p.y > 3.80:
                panel.material_index = lip
    exhaust = fp.Builder().lathe([(.20, .18), (.253, .066), (.253, -.11), (.240, -.30),
                                 (.209, -.32), (.182, -.27), (.167, -.15), (.146, .04)],
                                'Metal', rot=ALONG_Y, segments=14)
    black = exhaust._mi('Seal')
    for panel in exhaust.bm.faces:
        p = panel.calc_center_median()
        if p.y > -.23 and math.hypot(p.x, p.z) < .18:
            panel.material_index = black
    pod.add(exhaust, offset=(0, -2.06, 1.05))
    for y in (.62, .93):
        pod.box((.034, .115, .14), (.383, y, 1.20), 'DarkMetal',
                rot=(0, -.16, 0), bevel=.007)
    for sign in (-1, 1):
        body.add(pod, offset=(sign * .72, 0, 0), scale=(sign, 1, 1))

    pivot = (0, 1.68, 2.20)
    body.lathe([(.47, 1.54), (.48, 1.65), (.39, 1.76), (.27, 1.83),
                (.19, 1.89)], 'DarkMetal', (0, pivot[1], 0), segments=18)
    body.cylinder(.109, .41, (0, pivot[1], 2.014), 'Metal', segments=16)
    rotor = fp.Builder().lathe([(.205, -.245), (.235, -.193), (.228, -.144),
                                (.175, -.095), (.175, -.042), (.291, -.017),
                                (.295, .091), (.242, .164), (.158, .227),
                                (.086, .282)], 'Metal', pivot, segments=18)
    rows = [(.24, 0, 0, .23, .22, .20), (.42, 0, -.005, .27, .20, .18),
            (.84, -.012, -.014, .36, .165, .15), (1.22, -.029, -.012, .56, .129, .12),
            (2.18, -.05, -.006, .60, .112, .10), (3.65, -.07, .009, .58, .105, .08),
            (5.46, -.12, .024, .55, .103, .067), (6.19, -.17, .027, .50, .102, .06),
            (6.63, -.26, .025, .43, .10, .05), (6.91, -.39, .019, .29, .10, .05),
            (7.0, -.45, .015, .10, .11, .05)]
    for i in range(4):
        a = math.tau * i / 4
        radial = Vector((math.cos(a), math.sin(a), 0))
        tangent = Vector((-math.sin(a), math.cos(a), 0))
        foil_blade(rotor, pivot, radial, tangent, rows, 6.22, n=5)
        p = Vector(pivot)
        rotor.beam(p + radial * .19 + Vector((0, 0, -.17)),
                   p + radial * .63 + Vector((0, 0, -.045)), .056, 'DarkMetal', 8,
                   radius2=.033)
        rotor.beam(p + radial * .22 + tangent * .094 + Vector((0, 0, -.15)),
                   p + radial * .40 + tangent * .087 + Vector((0, 0, .019)),
                   .025, 'Metal', 6)
    return rotor, pivot


def rescue_details(body):
    door_outline = [(.02, -32), (.02, -15), (.02, 0), (.02, 20), (.02, 35),
                    (.13, 40), (.33, 40), (1.36, 40), (2.55, 40), (2.77, 40),
                    (2.87, 35), (2.87, 20), (2.87, 0),
                    (2.87, -15), (2.87, -32), (2.75, -37), (1.49, -37),
                    (.15, -37), (.02, -32)]
    for sign in (-1, 1):
        path = []
        for y, angle in door_outline:
            p = profile_point(RESCUE_HULL, y, angle)
            p.x = (p.x - .001) * sign
            path.append((p, .015))
        swept_tube(body, path, 'DarkMetal', 6)
        for y, angle in ((2.72, -13), (4.29, -16)):
            p = profile_point(RESCUE_HULL, y, angle)
            body.box((.048, .227, .056), ((p.x + .015) * sign, p.y, p.z),
                     'Metal', rot=(0, -.15 * sign, 0), bevel=.016)
        p = profile_point(RESCUE_HULL, 4.69, 30)
        q = profile_point(RESCUE_HULL, 5.30, 27)
        body.beam((sign * p.x, p.y, p.z), (sign * q.x, q.y, q.z), .015,
                  'DarkMetal', 8, radius2=.010)
        p = profile_point(RESCUE_HULL, -1.51, 14)
        body.sphere(1, ((p.x + .013) * sign, p.y, p.z),
                    'GlowGreen' if sign > 0 else 'GlowRed',
                    (.048, .104, .061), segments=10, rings=6)

    # Starboard rescue hoist, stowed with the line drawn up to the fairlead.
    body.beam((1.03, 2.46, .73), (1.47, 2.46, .82), .098, 'DarkMetal', 12)
    body.beam((1.04, 2.81, .74), (1.47, 2.66, .81), .059, 'Metal', 10)
    housing = fp.Builder().loft([(2.22, .086, .068, .80), (2.30, .161, .124, .81),
                                (2.46, .185, .149, .82), (2.72, .17, .137, .82),
                                (2.81, .102, .081, .82)], 'Paint2', segments=12)
    body.add(housing, offset=(1.46, 0, 0))
    swept_tube(body, [((1.53, 2.62, .72), .024), ((1.53, 2.62, .61), .022),
                      ((1.53, 2.58, .57), .021), ((1.53, 2.54, .57), .020),
                      ((1.53, 2.51, .60), .018)], 'Metal', 8)
    p = profile_point(RESCUE_HULL, 6.75, -73)
    inset_lamp(body, (0, p.y, p.z + .009), (0, .43, -.90), .224)
    body.beam((0, -2.44, .631), (0, -2.65, 1.05), .028, 'DarkMetal', 8,
              radius2=.012)


def heli_rescue():
    fp.reset()
    materials('#eb5c20', '#edebdc')
    body = fp.Builder()
    fair_shell(body, RESCUE_HULL, rescue_coating)
    rescue_skids(body)
    rescue_details(body)
    tail, tail_pivot = rescue_tail(body)
    rotor, pivot = rescue_powerplant(body)
    root = fp.node('Body', body)
    fp.node('Rotor', rotor, pivot=pivot, parent=root)
    fp.node('TailRotor', tail, pivot=tail_pivot, parent=root)
    fp.finish('heli_rescue')


if __name__ == '__main__':
    plane_cargo()
    heli_rescue()
