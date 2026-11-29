"""Three original unmanned aircraft for Packet Squadron. Run with Blender 5.2."""
import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE) if os.path.basename(HERE) == 'incoming' else HERE
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


FORWARD = (0, 1, 0)
AFT = (0, -1, 0)
UP = (0, 0, 1)


def materials(primary, secondary):
    return {
        'paint': fp.mat('Paint', primary, .39, .55),
        'armor': fp.mat('Paint2', secondary, .46, .56),
        'edge': fp.mat('Edge', '#59626d', .34, .72),
        'dark': fp.mat('Recess', '#141620', .65, .24),
        'metal': fp.mat('Alloy', '#878d98', .35, .75),
        'glow': fp.mat('GlowPurple', '#b34aff', .30, .21, 3.5),
        'violet': fp.mat('GlowViolet', '#7629bb', .38, .28, 1.65),
    }


def paint_faces(part, material_at):
    """Reassign the faces of a single skinned part with shared normals."""
    for face in part.bm.faces:
        material = material_at(face.calc_center_median())
        if material is not None:
            if material not in part.mats:
                part.mats.append(material)
            face.material_index = part.mats.index(material)


def wing_surface(builder, rows, m, material_at, mirror=True, n=14, continuous=False):
    layout = rows
    if continuous:
        layout = [(-x, y, z, c, t) for x, y, z, c, t in reversed(rows[1:])] + rows
    part = fp.Builder().wing(layout, m['paint'], n=n, mirror=mirror and not continuous)

    def face_material(point):
        x = abs(point.x)
        if x <= rows[0][0] or x >= rows[-1][0]:
            return m['edge']
        for a, b in zip(rows, rows[1:]):
            if x <= b[0]:
                blend = (x - a[0]) / (b[0] - a[0])
                leading = a[1] + blend * (b[1] - a[1])
                mid_z = a[2] + blend * (b[2] - a[2])
                chord = a[3] + blend * (b[3] - a[3])
                return material_at(x, (leading - point.y) / chord, point.z >= mid_z)
        return None

    paint_faces(part, face_material)
    builder.add(part)
    part.bm.free()


def axial(builder, profile, loc, direction, material, segments=24, aspect=(1, 1)):
    """Skinned revolution in an arbitrary direction, with optional oval sections."""
    origin = Vector(loc)
    rotation = Vector(UP).rotation_difference(Vector(direction).normalized())
    rings = []
    for radius, advance in profile:
        ring = []
        for k in range(segments):
            angle = math.tau * k / segments
            point = Vector((aspect[0] * radius * math.cos(angle),
                            aspect[1] * radius * math.sin(angle), advance))
            ring.append(origin + rotation @ point)
        rings.append(ring)
    builder.skin(rings, material, caps=profile[0] != profile[-1])


def socket(builder, loc, direction, radius, aspect, m, powered=False, segments=16):
    """Rolled lip, recessed throat, and internal rotor or emitter."""
    r = radius
    profile = [(r * w, r * d) for w, d in (
        (.91, -.68), (1, -.16), (.95, .09), (.80, .11),
        (.73, -.01), (.71, -.50), (.91, -.68),
    )]
    axial(builder, profile, loc, direction, m['edge'], segments, aspect)
    axial(builder, [(r * .725, -r * .46), (r * .725, -r * .40)],
          loc, direction, m['dark'], segments, aspect)
    if powered:
        axial(builder, [(r * w, r * d) for w, d in (
            (.58, -.41), (.58, -.31), (.40, -.30), (.40, -.41), (.58, -.41),
        )], loc, direction, m['violet'], segments, aspect)
        axial(builder, [(r * .24, -r * .41), (r * .19, -r * .28)],
              loc, direction, m['glow'], 8, aspect)
    else:
        axis = Vector(direction).normalized()
        rotation = Vector(UP).rotation_difference(axis)
        center = Vector(loc) - r * .38 * axis
        axial(builder, [(r * .22, -r * .042), (r * .15, r * .065)],
              center, direction, m['metal'], 8, aspect)
        for i in range(5):
            angle = math.tau * i / 5
            a = Vector((math.cos(angle) * .16 * aspect[0],
                        math.sin(angle) * .16 * aspect[1], .008))
            b = Vector((math.cos(angle + .55) * .66 * aspect[0],
                        math.sin(angle + .55) * .66 * aspect[1], -.025))
            builder.beam(center + r * (rotation @ a), center + r * (rotation @ b),
                         r * .047, m['edge'], segments=4)


def eye(builder, loc, direction, radius, aspect, m, segments=16):
    """Armored bezel with an exposed, bevelled solid-state sensor."""
    part = fp.Builder()
    axial(part, [(radius * w, radius * d) for w, d in (
        (.83, -.37), (1, -.16), (.98, .04), (.70, .15),
        (.69, .20), (.53, .29), (.29, .33),
    )], loc, direction, m['edge'], segments, aspect)
    origin = Vector(loc)
    axis = Vector(direction).normalized()
    paint_faces(part, lambda p: m['glow'] if (p - origin).dot(axis) > .151 * radius else None)
    builder.add(part)
    part.bm.free()


def muzzle(builder, center, radius, m):
    axial(builder, [(radius * w, radius * d) for w, d in (
        (.93, -2.85), (1.17, -2.45), (1.12, -.45), (.98, 0),
        (.66, .02), (.64, -.56), (.93, -2.85),
    )], center, FORWARD, m['metal'], 12)
    axial(builder, [(radius * .65, -radius * .61), (radius * .65, -radius * .51)],
          center, FORWARD, m['dark'], 12)


def hornet_flap(side, body, m):
    stations = [
        (1.86, -2.39, -.02, .44, .13),
        (2.18, -2.48, -.004, .70, .13),
        (3.03, -2.76, .041, .71, .12),
        (3.77, -3.02, .083, .57, .12),
        (4.28, -3.18, .11, .22, .14),
    ]
    flap = fp.Builder()
    wing_surface(flap, stations, m,
                 lambda x, c, top: m['edge'] if c < .20 else m['armor'],
                 mirror=False, n=8)
    for x, y, z in ((2.18, -2.48, -.004), (3.77, -3.02, .083)):
        flap.beam((x - .16, y + .052, z - .009),
                  (x + .16, y - .052, z + .009), .091, m['metal'], segments=8)
    if side < 0:
        mirrored = fp.Builder().add(flap, scale=(-1, 1, 1))
        flap.bm.free()
        flap = mirrored
    fp.node('AileronR' if side > 0 else 'AileronL', flap,
            pivot=(side * 1.86, -2.39, -.02),
            axis=(side * 2.42, -.79, .13), parent=body)


def drone_hornet():
    fp.reset()
    m = materials('#303640', '#444957')
    stripe = fp.mat('NoseStripe', '#9b7851', .49, .55)
    hull = fp.Builder()
    hull.loft([
        (-4.72, .23, .22, .05, 3), (-4.36, .49, .34, .04, 3.2),
        (-3.68, .66, .49, .03, 3.2), (-2.72, .87, .64, .07, 3.3),
        (-1.50, 1.02, .72, .10, 3.5), (-.22, 1.10, .72, .11, 3.5),
        (1.04, 1.03, .64, .09, 3.3), (1.86, .92, .56, .06, 3.2),
        (2.55, .78, .47, .025, 3.1), (3.00, .70, .405, .015, 3.2),
        (3.27, .65, .37, .006, 3.2), (3.61, .57, .325, -.016, 3.2),
        (3.85, .51, .282, -.039, 3.0), (4.17, .42, .231, -.064, 2.8),
        (4.35, .37, .204, -.078, 2.7), (4.67, .26, .155, -.10, 2.5),
        (4.88, .14, .092, -.122, 2.4), (5.0, .028, .028, -.13),
    ], m['paint'], segments=24)
    paint_faces(hull, lambda p: stripe if (
        p.z > -.16 and (3.00 < p.y < 3.27 or 3.61 < p.y < 3.85
                       or 4.17 < p.y < 4.35)
    ) else m['armor'] if p.z < -.21 else None)

    wing = [
        (.85, 2.33, -.11, 4.62, .145), (1.27, 1.91, -.072, 4.23, .138),
        (1.64, 1.38, -.043, 3.68, .122), (1.86, 1.02, -.020, 3.36, .107),
        (2.18, .58, -.004, 3.01, .094), (2.62, .08, .019, 2.66, .085),
        (3.03, -.38, .041, 2.33, .079), (3.77, -1.17, .083, 1.82, .073),
        (4.28, -1.82, .110, 1.33, .074), (4.43, -2.16, .125, 1.04, .080),
        (4.50, -2.43, .133, .66, .090),
    ]

    def wing_colors(x, chord, top):
        if 2.18 < x < 4.43 and .090 < chord < .145:
            return m['glow']
        if chord < .09 or .74 < chord:
            return m['armor'] if top else m['dark']
        if 3.77 < x and .42 < chord < .52:
            return stripe
        return None

    wing_surface(hull, wing, m, wing_colors, n=12)
    hull.wing([
        (.52, 3.52, .00, 1.15, .13), (.73, 3.43, .01, 1.14, .12),
        (1.04, 3.23, .035, .98, .11), (1.34, 2.94, .060, .77, .10),
        (1.62, 2.63, .092, .57, .09), (1.79, 2.34, .11, .36, .105),
    ], m['armor'], mirror=True, n=8)

    for side in (-1, 1):
        x = side * 1.20
        pod = fp.Builder()
        pod.loft([
            (-4.67, .48, .44, -.02, 2.55), (-4.40, .59, .50, -.017, 2.65),
            (-3.93, .65, .53, -.017, 2.8), (-3.28, .70, .57, -.040, 2.8),
            (-2.45, .74, .61, -.081, 2.9), (-1.60, .75, .62, -.112, 3),
            (-.70, .73, .61, -.149, 3), (.15, .70, .57, -.181, 3),
            (.77, .67, .535, -.212, 2.9), (1.23, .61, .499, -.236, 2.8),
            (1.54, .54, .464, -.257, 2.8), (1.67, .475, .419, -.27, 2.6),
        ], m['armor'], segments=20)
        paint_faces(pod, lambda p: m['paint'] if p.z > .10 else
                    m['dark'] if p.z < -.52 else None)
        hull.add(pod, offset=(x, 0, 0))
        pod.bm.free()

        socket(hull, (x, 1.93, -.27), FORWARD, .60, (1.0, .84), m)
        socket(hull, (x, -4.94, -.02), AFT, .61, (1.0, .91), m,
               powered=True)
        hull.fin([
            (.24, -1.76, 2.55, .10), (.47, -1.94, 2.42, .107),
            (.72, -2.23, 2.17, .095), (.94, -2.57, 1.87, .081),
            (1.17, -2.97, 1.48, .078), (1.35, -3.29, 1.07, .074),
            (1.39, -3.47, .77, .074),
        ], m['paint'], x=side * 1.41, cant=side * .34, n=8)

        eye(hull, (side * .60, 3.51, .007), (side * .83, .56, .06),
            .225, (1.55, .72), m)
        rail = fp.Builder().loft([
            (2.69, .19, .18, -.42, 3), (2.91, .22, .225, -.52, 3),
            (3.17, .225, .235, -.60, 3.4), (3.45, .203, .205, -.59, 3.3),
            (3.66, .16, .17, -.56, 2.8),
        ], m['paint'], segments=12)
        hull.add(rail, offset=(side * .50, 0, 0))
        rail.bm.free()
        muzzle(hull, (side * .50, 3.98, -.55), .145, m)

        # Fuel-system access louvers follow the nacelle's aft upper surface.
        for i in range(5):
            y = -3.52 + i * .235
            z = .512 + i * .004
            hull.box((.32, .082, .052), (side * 1.17, y, z), m['dark'],
                     rot=(.04, 0, side * -.18), bevel=.014)
        for i in range(3):
            y = -4.72 - .034 * (i % 2)
            angle = math.radians(25 + 65 * i)
            xx = x + side * .564 * math.cos(angle)
            zz = -.02 + .51 * math.sin(angle)
            hull.beam((xx, y + .135, zz), (xx, y - .13, zz), .035,
                      m['metal'], segments=6)

    # Lower nose sensor head locks into the centerline keel.
    hull.sphere(1, (0, 2.19, -.50), m['armor'], scale=(.44, .69, .53),
                segments=20, rings=9)
    eye(hull, (0, 2.67, -.68), (0, .93, -.36), .31, (1.23, .72), m)
    body = fp.node('Body', hull)
    for index, side in enumerate((-1, 1), 1):
        hornet_flap(side, body, m)
        fp.empty(f'Muzzle_{index}', (side * .50, 4.005, -.55), parent=body)
        fp.empty(f'Exhaust_{index}', (side * 1.20, -5.04, -.02), parent=body)
    fp.finish('drone_hornet')


def drone_manta():
    fp.reset()
    m = materials('#303944', '#444c5d')
    hull = fp.Builder()
    leading_edge = [
        (0, 5.80, -.16, 11.05, .146), (.68, 5.74, -.15, 11.09, .148),
        (1.32, 5.60, -.14, 10.97, .147), (2.02, 5.36, -.125, 10.52, .137),
        (2.70, 5.02, -.08, 9.79, .127), (3.35, 4.59, -.015, 8.73, .116),
        (4.28, 4.10, .065, 7.43, .105), (5.48, 3.51, .125, 6.35, .096),
        (6.75, 2.79, .185, 5.47, .085), (8.10, 1.92, .245, 4.72, .079),
        (9.43, .91, .302, 3.92, .079), (10.55, -.07, .39, 3.22, .080),
        (11.37, -.98, .53, 2.39, .089), (11.80, -1.73, .64, 1.61, .108),
        (12.0, -2.35, .69, .87, .120),
    ]

    def manta_colors(x, chord, top):
        if 3.35 < x < 11.8 and .089 < chord < .165:
            return m['glow'] if top else m['violet']
        if chord < .089 or chord > .78:
            return m['armor'] if top else m['dark']
        if chord > .59 and 4.28 < x < 11.37:
            return m['armor']
        return None

    # Stitch through the center so the leading edge and skin stay continuous.
    wing_surface(hull, leading_edge, m, manta_colors, continuous=True)
    hull.loft([
        (-5.34, .35, .10, .08, 3), (-4.95, .88, .29, .20, 3.1),
        (-4.18, 1.32, .47, .32, 3.2), (-3.22, 1.58, .60, .40, 3.2),
        (-2.14, 1.72, .71, .53, 3.4), (-.78, 1.77, .80, .58, 3.5),
        (.61, 1.74, .81, .59, 3.4), (1.80, 1.65, .75, .56, 3.3),
        (2.78, 1.49, .66, .48, 3.3), (3.73, 1.29, .55, .38, 3.2),
        (4.45, 1.06, .44, .23, 3.2), (5.03, .79, .32, .08, 3.1),
        (5.54, .53, .235, -.041, 3), (5.87, .31, .126, -.115, 2.7),
        (6.0, .11, .066, -.136, 2.5),
    ], m['armor'], segments=24)

    for side in (-1, 1):
        x = side * 2.53
        pod = fp.Builder().loft([
            (-5.56, .58, .42, -.77, 3.1), (-5.29, .68, .48, -.77, 3.1),
            (-4.86, .77, .52, -.75, 3.3), (-4.01, .86, .60, -.67, 3.4),
            (-3.03, .98, .69, -.57, 3.5), (-1.93, 1.02, .71, -.54, 3.5),
            (-.73, 1.0, .73, -.52, 3.5), (.44, .94, .70, -.535, 3.3),
            (1.31, .85, .64, -.58, 3.1), (1.91, .69, .545, -.63, 2.9),
        ], m['armor'], segments=20)
        hull.add(pod, offset=(x, 0, 0))
        pod.bm.free()
        socket(hull, (x, 2.24, -.73), FORWARD, .73, (1.16, .75), m)
        socket(hull, (x, -5.91, -.77), AFT, .66, (1.13, .76), m, powered=True)
        # Sensors sit under the forward shoulder to read from a low approach.
        hull.sphere(1, (side * 1.04, 5.08, -.42), m['armor'],
                    scale=(.67, .79, .34), segments=20, rings=8)
        eye(hull, (side * 1.09, 5.69, -.49), (side * .29, .94, -.18),
            .34, (1.5, .65), m)
        for i in range(5):
            y = -3.78 + i * .265
            hull.box((.51, .100, .065), (side * 2.78, y, -1.266 + i * .003),
                     m['edge'], rot=(0, side * -.15, side * .10), bevel=.02)
        hull.fin([
            (.57, -1.81, 1.09, .17), (.78, -1.99, .92, .17),
            (.98, -2.22, .75, .14), (1.17, -2.52, .53, .13),
            (1.22, -2.68, .39, .13),
        ], m['armor'], x=side * 11.55, cant=side * .52, n=10)

    # Bay sidewalls join the curved belly above the rotating door.
    frame = [
        (-1.30, -3.09), (-1.45, -2.77), (-1.45, 1.21), (-1.14, 1.72),
        (1.14, 1.72), (1.45, 1.21), (1.45, -2.77), (1.30, -3.09),
    ]
    rings = [
        [(x * sx, -.55 + (y + .55) * sy, z) for x, y in frame]
        for sx, sy, z in ((1.10, 1.066, -.70), (1.08, 1.04, -1.33),
                          (1, 1, -1.56), (.91, .955, -1.56),
                          (.89, .925, -1.32), (.88, .92, -.84),
                          (1.10, 1.066, -.70))
    ]
    hull.skin(rings, m['edge'], smooth=False, caps=False)
    hull.prism(frame, .12, m['dark'], loc=(0, 0, -.91), bevel=.035)
    for side in (-1, 1):
        hull.box((.097, 3.37, .066), (side * 1.326, -.69, -1.541), m['violet'],
                 bevel=.023)

    hull.sphere(1, (0, 4.40, -.49), m['dark'], scale=(.35, .73, .36),
                segments=20, rings=10)
    muzzle(hull, (0, 5.41, -.51), .19, m)

    body = fp.node('Body', hull)
    hatch = fp.Builder()
    door = [(x * .877, -.55 + (y + .55) * .928) for x, y in frame]
    hatch.prism(door, .20, m['armor'], loc=(0, 0, -1.65), bevel=.053)
    for x in (-.82, 0, .82):
        hatch.box((.11, 3.20, .065), (x, -.61, -1.749), m['dark'], bevel=.025)
    for x in (-.94, .94):
        hatch.beam((x - .22, 1.505, -1.55), (x + .22, 1.505, -1.55),
                   .13, m['metal'], segments=12)
    fp.node('BayDoor', hatch, pivot=(0, 1.505, -1.55), parent=body)
    fp.empty('Muzzle_1', (0, 5.44, -.51), parent=body)
    for index, side in enumerate((-1, 1), 1):
        fp.empty(f'Exhaust_{index}', (side * 2.53, -6.015, -.77), parent=body)
    fp.finish('drone_manta')


def polar(radius, angle, z):
    return (radius * math.cos(angle), radius * math.sin(angle), z)


def skirt_panel(builder, section, start, end, m):
    part = fp.Builder()
    rings = []
    for i in range(4):
        angle = start + (end - start) * i / 3
        rings.append([polar(radius, angle, z) for radius, z in section])
    part.skin(rings, m['armor'])
    paint_faces(part, lambda p: m['violet'] if 2.947 < p.z < 3.069 else None)
    builder.add(part)
    part.bm.free()


def cable(builder, path, material, segments=10):
    """Tapered hanging conduit, with aligned cross-sections through bends."""
    points = [Vector(point) for point, _ in path]
    rings = []
    for i, (_, radius) in enumerate(path):
        tangent = points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]
        u = tangent.cross(Vector((0, 1, 0))).normalized()
        v = tangent.normalized().cross(u)
        ring = []
        for k in range(segments):
            angle = math.tau * k / segments
            ring.append(points[i] + radius * (u * math.cos(angle) + v * math.sin(angle)))
        rings.append(ring)
    builder.skin(rings, material)


def jammer_tentacle(builder, angle, reach, shift, m, outer=True):
    root = 6.27 if outer else 3.39
    root_z = 1.06 if outer else -.17
    root_radius = .58 if outer else .43
    bottom = root_z - reach
    path = [
        (root, 0, root_z + (.32 if outer else .80), root_radius * .89),
        (root + .02, 0, root_z - .42, root_radius),
        (root + .12, .01, root_z - .88, root_radius * .86),
        (root + .27, .018, root_z - reach * .20, root_radius * .81),
        (root + .44, .026, root_z - reach * .33, root_radius * .74),
        (root + .54, .022, root_z - reach * .44, root_radius * .67),
        (root + .53, .003, root_z - reach * .55, root_radius * .62),
        (root + .39, -.025, root_z - reach * .66, root_radius * .56),
        (root + .17, -.061, root_z - reach * .77, root_radius * .49),
        (root - .13, -.092, root_z - reach * .86, root_radius * .42),
        (root - .39, -.117, root_z - reach * .94, root_radius * .37),
        (root - .58, -.126, bottom + .28, root_radius * .32),
        (root - .68, -.128, bottom, root_radius * .22),
    ]
    spine = [(polar(r, angle + shift * bend, z), radius) for r, bend, z, radius in path]
    sides = 8 if outer else 6
    cable(builder, [row for i, row in enumerate(spine) if i not in (4, 7)],
          m['paint'], segments=sides)
    if outer:
        for i in (1, 8):
            point, radius = spine[i]
            toward_tip = Vector(spine[i + 1][0]) - Vector(spine[i - 1][0])
            axial(builder, [(radius * w, radius * d) for w, d in (
                (.97, -.26), (1.19, -.12), (1.04, .26),
            )], point, toward_tip, m['edge'], segments=sides)
    tip = Vector(spine[-1][0])
    toward_tip = tip - Vector(spine[-2][0])
    profile = [(.21, -.29), (.19, -.14), (.13, -.025)] if outer else [
        (.145, -.25), (.095, -.024),
    ]
    axial(builder, profile, tip, toward_tip, m['violet'], segments=sides)


def drone_jellyfish():
    fp.reset()
    m = materials('#373c49', '#494e5d')
    hull = fp.Builder()
    shell = fp.Builder().lathe([
        (.24, .49), (2.52, .49), (4.23, .61), (5.64, .91),
        (6.82, 1.26), (7.69, 1.69), (8.32, 2.18), (8.72, 2.76),
        (8.91, 3.30), (8.98, 3.83), (8.94, 4.40), (8.79, 5.15),
        (8.49, 5.99), (8.04, 6.94), (7.49, 7.87), (6.81, 8.80),
        (6.00, 9.70), (5.08, 10.52), (4.05, 11.22), (2.90, 11.80),
        (1.70, 12.19), (.72, 12.36), (.18, 12.40),
    ], m['paint'], segments=32)
    paint_faces(shell, lambda p: m['dark'] if p.z < 1.67 else
                m['armor'] if 1.67 <= p.z < 2.55 or 11.00 < p.z else None)
    hull.add(shell)
    shell.bm.free()

    # The knuckle of each overlapping skirt plate follows the curve of the bell.
    armor = [(8.25, 2.29), (8.57, 2.52), (8.85, 2.91), (8.863, 2.947),
             (8.906, 3.069), (9.02, 3.39), (9.03, 3.81), (8.88, 3.75),
             (8.51, 2.64)]
    for i in range(12):
        middle = math.tau * (i + .5) / 12
        skirt_panel(hull, armor, middle - .248, middle + .248, m)

    crown = [(.59, 12.19), (.75, 12.34), (.63, 12.61), (.48, 12.81), (.31, 12.94)]
    hull.lathe(crown, m['edge'], segments=16)
    hull.lathe([(.31, 12.88), (.28, 12.98), (.16, 13.04)], m['violet'], segments=16)
    drive = [(1.10, -1.78), (1.75, -1.58), (2.20, -1.14), (2.39, -.53),
             (2.52, -.21), (3.54, .08), (3.83, .42), (3.70, .74)]
    hull.lathe(drive, m['edge'], segments=24)
    hull.lathe([(.97, -2.27), (1.19, -2.14), (1.22, -1.78), (1.06, -1.52)],
               m['dark'], segments=16)
    for i in range(8):
        angle = math.tau * (i + .5) / 8
        reach = 12.9 + 1.0 * abs(math.cos(angle)) + .17 * math.sin(angle)
        jammer_tentacle(hull, angle, reach, 1 if math.cos(angle) > 0 else -1, m)
    for i in range(4):
        angle = math.tau * (i + .46) / 4
        jammer_tentacle(hull, angle, 9.85 + .62 * math.sin(angle),
                        -1 if math.cos(angle) > 0 else 1, m, outer=False)

    body = fp.node('Body', hull)
    mount = (0, 0, -2.17)
    dish = fp.Builder()
    dish.lathe([(.46, -2.86), (.64, -2.72), (.68, -2.26), (.58, -2.01)],
               m['metal'], segments=16)
    center = Vector((0, .83, -3.10))
    normal = Vector((0, .91, -.41)).normalized()
    dish.beam((0, .12, -2.72), center, .35, m['edge'], segments=10)
    reflector = fp.Builder()
    axial(reflector, [
        (.12, -.35), (.76, -.31), (1.32, -.12), (1.94, .24), (2.47, .70),
        (2.51, .83), (2.39, .85), (1.91, .37), (1.25, .024), (.71, -.15),
        (.12, -.20),
    ], center, normal, m['edge'], segments=26)
    paint_faces(reflector, lambda p: m['armor'] if (p - center).dot(normal) > .60 else None)
    dish.add(reflector)
    reflector.bm.free()
    receiver = center + normal * 1.18
    dish.beam(center, receiver, .16, m['metal'], segments=10, radius2=.11)
    eye(dish, receiver, normal, .43, (1, 1), m, segments=12)
    fp.node('Dish', dish, pivot=mount, parent=body)

    for index, degrees in enumerate((34, 90, 146), 1):
        angle = math.radians(degrees)
        point = polar(8.88, angle, 4.47)
        direction = polar(1, angle, .12)
        weak_point = fp.Builder()
        eye(weak_point, point, direction, 1.04, (1, 1), m)
        fp.node(f'WeakPoint_{index}', weak_point, pivot=point, parent=body)
    fp.finish('drone_jellyfish')


if __name__ == '__main__':
    drone_hornet()
    drone_manta()
    drone_jellyfish()
