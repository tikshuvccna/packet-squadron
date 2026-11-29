"""Original 1940s inline-engine fighter for Packet Squadron. Blender 5.2."""
import math
import os
import sys

import bmesh
from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


# Fuselage sections: Y, half-width, half-height, centre Z.
HULL = [
    (-4.92, .018, .037, .11), (-4.85, .083, .108, .105),
    (-4.69, .147, .151, .095), (-4.47, .192, .198, .086),
    (-4.18, .230, .244, .087), (-3.85, .278, .290, .098),
    (-3.46, .333, .343, .11), (-3.02, .394, .401, .11),
    (-2.60, .453, .458, .099), (-2.25, .500, .506, .078),
    (-2.01, .532, .548, .051), (-1.89, .545, .558, .04),
    (-1.75, .563, .571, .025), (-1.59, .581, .582, .014),
    (-1.40, .597, .587, .007), (-1.19, .611, .593, .003),
    (-.94, .622, .601, .003), (-.69, .629, .604, .007),
    (-.43, .631, .605, .014), (-.19, .629, .602, .023),
    (.03, .623, .589, .037), (.22, .617, .567, .051),
    (.38, .611, .550, .065), (.69, .597, .529, .080),
    (1.12, .578, .504, .105), (1.63, .555, .472, .123),
    (2.20, .531, .447, .143), (2.68, .505, .423, .160),
    (3.12, .477, .396, .178), (3.55, .442, .363, .197),
    (3.83, .411, .333, .208), (4.04, .384, .305, .216),
    (4.20, .354, .276, .220), (4.29, .323, .251, .222),
]
HULL_SIDES = 40
# Glass arches attach at fuselage ring vertices 4 and 16.
SILL_ANGLE = math.tau * 4 / HULL_SIDES
BUBBLE = dict(zip(
    (-1.89, -1.75, -1.59, -1.40, -1.19, -.94, -.69, -.43, -.19, .03, .22),
    (0, .085, .210, .360, .468, .522, .527, .494, .405, .224, 0),
))

# Airfoils: span, leading-edge Y, centre height, chord, thickness ratio.
WING = [
    (.25, 1.59, -.25, 3.39, .174), (.49, 1.54, -.27, 3.37, .162),
    (.74, 1.44, -.34, 3.27, .146),
    *[(s, y, -.34 + (s - .74) * .061, c, t) for s, y, c, t in [
        (1.00, 1.34, 3.19, .137), (1.50, 1.25, 3.08, .130),
        (2.05, 1.16, 2.94, .124), (2.64, 1.04, 2.76, .119),
        (3.20, .90, 2.54, .115), (3.80, .72, 2.25, .109),
        (4.29, .55, 1.92, .104), (4.68, .38, 1.59, .100),
        (4.98, .19, 1.24, .095), (5.20, .005, .91, .090),
        (5.34, -.147, .65, .087), (5.44, -.29, .41, .083),
        (5.485, -.413, .222, .078), (5.50, -.495, .060, .075),
    ]],
]
TAIL = [
    (s, y, .17 if s == .09 else .245 + .055 * s, c, t) for s, y, c, t in [
        (.09, -3.29, 1.44, .145), (.32, -3.38, 1.52, .132),
        (.65, -3.50, 1.39, .114), (1.02, -3.63, 1.23, .106),
        (1.40, -3.76, 1.065, .102), (1.68, -3.88, .905, .099),
        (1.88, -3.99, .740, .097), (2.02, -4.105, .56, .094),
        (2.11, -4.23, .375, .092), (2.15, -4.35, .178, .088),
        (2.155, -4.41, .064, .081),
    ]
]
FIN = [
    (.10, -2.81, 0, 2.10, .122), (.33, -3.04, 0, 1.88, .114),
    (.54, -3.34, 0, 1.59, .105), (.73, -3.56, 0, 1.37, .099),
    (.96, -3.72, 0, 1.21, .097), (1.19, -3.86, 0, 1.07, .095),
    (1.41, -3.99, 0, .929, .093), (1.59, -4.11, 0, .788, .092),
    (1.73, -4.23, 0, .637, .089), (1.81, -4.34, 0, .489, .086),
    (1.86, -4.46, 0, .329, .083), (1.879, -4.57, 0, .172, .08),
    (1.88, -4.62, 0, .065, .074),
]
SPINNER = (0, 4.32, .222)
ALONG_Y = (-math.pi / 2, 0, 0)
ALONG_X = (0, math.pi / 2, 0)


def mix(a, b, fraction):
    return a + (b - a) * fraction


def sample(rows, position):
    for a, b in zip(rows, rows[1:]):
        if position <= b[0]:
            fraction = (position - a[0]) / (b[0] - a[0])
            return tuple(mix(x, y, fraction) for x, y in zip(a[1:], b[1:]))
    return rows[-1][1:]


def hull_point(y, angle, offset=0):
    width, height, centre = sample(HULL, y)
    return ((width + offset) * math.cos(angle), y,
            centre + (height + offset) * math.sin(angle))


def bead(builder, points, radius, material, guide=(0, 1, 0), sides=5):
    """Sweep a small metal section along a panel joint or canopy frame."""
    path = [Vector(p) for p in points]
    loop = (path[0] - path[-1]).length < .0001
    if loop:
        path.pop()
    rings = []
    for i, point in enumerate(path):
        following = path[(i + 1) % len(path)] if loop else path[min(i + 1, len(path) - 1)]
        previous = path[i - 1] if loop else path[max(i - 1, 0)]
        tangent = (following - previous).normalized()
        reference = Vector(guide)
        if abs(tangent.dot(reference)) > .98:
            reference = Vector((0, 0, 1))
        if abs(tangent.dot(reference)) > .98:
            reference = Vector((1, 0, 0))
        u = tangent.cross(reference).normalized()
        v = tangent.cross(u)
        rings.append([point + radius * (u * math.cos(math.tau * k / sides)
                                       + v * math.sin(math.tau * k / sides))
                      for k in range(sides)])
    if loop:
        rings.append(rings[0])
    builder.skin(rings, material, caps=not loop)


def fuselage():
    body = fp.Builder()
    body.loft(HULL, 'Paint', segments=HULL_SIDES)
    first, last = min(BUBBLE), max(BUBBLE)
    stripe = body._mi('Paint2')
    tub = body._mi('DarkMetal')

    # Recess the upper loft into a cockpit tub without breaking the shoulder skin.
    for vertex in body.bm.verts:
        x, y, z = vertex.co
        if not first + .0001 < y < last - .0001:
            continue
        width, height, centre = sample(HULL, y)
        angle = math.atan2((z - centre) / height, x / width)
        if SILL_ANGLE + .0001 < angle < math.pi - SILL_ANGLE - .0001:
            sill = centre + height * math.sin(SILL_ANGLE)
            lateral = x / (width * math.cos(SILL_ANGLE))
            depth = min(1, (y - first) / .41, (last - y) / .34)
            floor = sill - .39 * (1 - lateral ** 6)
            vertex.co.z = mix(z, floor, depth)
    for face in body.bm.faces:
        p = face.calc_center_median()
        if p.y > 3.83:
            face.material_index = stripe
        elif first < p.y < last:
            width, height, centre = sample(HULL, p.y)
            if abs(p.x) < width * .772 and p.z > centre - height * .30:
                face.material_index = tub
    return body


def foil(chord, thickness, fraction):
    f = max(0, min(1, fraction))
    return 5 * chord * thickness * (
        .2969 * math.sqrt(f) - .1260 * f - .3516 * f ** 2
        + .2843 * f ** 3 - .1036 * f ** 4
    )


def ruled_surface(builder, rows, section_limits, sign=1, vertical=False, red_from=None):
    """Skin a portion of the full airfoil between chordwise cuts."""
    n = 8
    steps = [.5 * (1 - math.cos(math.pi * i / n)) for i in range(n + 1)]
    outline = [(u, 1) for u in steps] + [(u, -1) for u in reversed(steps)]
    rings = []
    for span, leading, height, chord, thickness in rows:
        front, aft = section_limits(span, leading, chord)
        ring = []
        for fraction, side in outline:
            y = mix(front, aft, fraction)
            level = height + side * foil(chord, thickness, (leading - y) / chord)
            ring.append((level, y, span) if vertical else (sign * span, y, level))
        rings.append(ring)
    if red_from is None:
        builder.skin(rings, 'Paint')
        return
    # The paint break follows a whole span station on a single continuous mesh.
    panel = fp.Builder().skin(rings, 'Paint')
    red = panel._mi('Paint2')
    for face in panel.bm.faces:
        p = face.calc_center_median()
        span = p.z if vertical else abs(p.x)
        if span > red_from:
            face.material_index = red
    builder.add(panel)


def hinge_at(spec, span):
    _, start, end, forward, aft = spec
    return mix(forward, aft, (span - start) / (end - start))


def join_tip(fixed, rows, sign, vertical):
    """Use the standard full-airfoil loft past the last control cutout."""
    tip = fp.Builder()
    if vertical:
        tip.fin([(s, y, c, t) for s, y, _, c, t in rows], 'Paint2', n=8)
    else:
        tip.wing([(sign * s, y, z, c, t) for s, y, z, c, t in rows], 'Paint2', n=8)

    # Remove the two temporary join caps, then weld the matching airfoil rings.
    join = sign * rows[0][0]
    component = 2 if vertical else 0
    for builder in (fixed, tip):
        for face in list(builder.bm.faces):
            if all(abs(v.co[component] - join) < .0001 for v in face.verts):
                builder.bm.faces.remove(face)
    fixed.add(tip)
    bmesh.ops.remove_doubles(fixed.bm, verts=list(fixed.bm.verts), dist=.0001)
    bmesh.ops.recalc_face_normals(fixed.bm, faces=list(fixed.bm.faces))


def lifting_surfaces(body):
    controls = []
    surfaces = [
        (WING, [('Flap', .87, 2.72, -1.07, -.91),
                ('Aileron', 2.88, 5.13, -.89, -.637)], 4.68),
        (TAIL, [('Elevator', .34, 1.99, -4.39, -4.46)], 1.68),
        (FIN, [('Rudder', .47, 1.76, -4.32, -4.62)], 1.19),
    ]
    for rows, specs, red_from in surfaces:
        vertical = rows is FIN
        marks = {row[0] for row in rows}
        for _, start, end, _, _ in specs:
            marks.update((start - .038, start - .015, end + .015, end + .038))
        tip_start = next(row[0] for row in rows if row[0] > specs[-1][2] + .038)
        fixed_rows = [(span, *sample(rows, span)) for span in sorted(marks) if span <= tip_start]
        tip_rows = [row for row in rows if row[0] >= tip_start]

        def fixed_limits(span, leading, chord):
            for spec in specs:
                _, start, end, _, _ = spec
                if start - .016 <= span <= end + .016:
                    return leading, hinge_at(spec, span) + .009
            return leading, leading - chord

        for sign in ((1,) if vertical else (-1, 1)):
            fixed = fp.Builder()
            ruled_surface(fixed, fixed_rows, fixed_limits, sign, vertical, red_from)
            join_tip(fixed, tip_rows, sign, vertical)
            body.add(fixed)
            for spec in specs:
                name, start, end, _, _ = spec
                stations = sorted({start, end, *(s for s in marks if start < s < end)})
                panel_rows = [(span, *sample(rows, span)) for span in stations]

                def moving_limits(span, leading, chord):
                    return hinge_at(spec, span) - .009, leading - chord

                control = fp.Builder()
                ruled_surface(control, panel_rows, moving_limits, sign, vertical, red_from)

                def hinge_point(span):
                    y = hinge_at(spec, span)
                    _, height, _, _ = sample(rows, span)
                    return Vector((0, y, span) if vertical else (sign * span, y, height))

                a, b = hinge_point(start), hinge_point(end)
                axis = (b - a) * (1 if vertical else sign)
                suffix = '' if vertical else ('L' if sign < 0 else 'R')
                controls.append((name + suffix, control, (a + b) * .5, axis))
    return controls


def glass_point(y, angle, offset=0):
    width, height, centre = sample(HULL, y)
    phase = (angle - SILL_ANGLE) / (math.pi - 2 * SILL_ANGLE)
    return ((width + offset) * math.cos(angle), y,
            centre + (height + offset) * math.sin(angle) + BUBBLE[y] * math.sin(math.pi * phase))


def cockpit(body):
    canopy = fp.Builder()
    rows = sorted(BUBBLE)
    # Match the underlying 12 angular hull panels to keep the sill flush.
    angles = [mix(SILL_ANGLE, math.pi - SILL_ANGLE, i / 12) for i in range(13)]
    # The half-ellipse outline runs from starboard to port. Reverse it so the
    # open skin faces outwards along the entire bubble.
    canopy.skin([[glass_point(y, a, .005) for a in reversed(angles)] for y in rows],
                'Glass', caps=False, closed=False)
    for edge in (angles[0], angles[-1]):
        bead(canopy, [glass_point(y, edge, .007) for y in rows], .024, 'Metal', (0, 0, 1), 6)
    for y, radius in [(-1.89, .016), (-1.40, .023), (-.19, .027), (.22, .017)]:
        bead(canopy, [glass_point(y, a, .009) for a in angles], radius, 'Paint', sides=5)
    bead(canopy, [glass_point(y, angles[6], .011) for y in (-.19, .03, .22)],
         .014, 'Metal', (0, 0, 1), 7)

    body.box((.43, .36, .085), (0, -.94, .155), 'DarkMetal', bevel=.028)
    body.box((.40, .13, .51), (0, -1.115, .376), 'DarkMetal',
             rot=(.14, 0, 0), bevel=.040)
    body.sphere(1, (0, -.938, .383), 'FlightGear', (.185, .119, .224),
                rot=(.13, 0, 0), segments=12, rings=6)
    body.beam((0, -.91, .51), (0, -.89, .70), .061, 'FlightGear', 14)
    body.sphere(1, (0, -.88, .738), 'FlightGear', (.132, .141, .157),
                segments=18, rings=10)
    body.sphere(1, (0, -.779, .759), 'DarkMetal', (.119, .056, .059),
                segments=14, rings=7)
    body.sphere(1, (0, -.772, .682), 'Rubber', (.073, .065, .058),
                segments=12, rings=6)
    for sign in (-1, 1):
        body.sphere(1, (sign * .088, -.740, .221), 'FlightGear', (.083, .185, .072),
                    segments=12, rings=6)
        shoulder = (sign * .155, -.925, .489)
        elbow = (sign * .185, -.818, .317)
        hand = (sign * .067, -.625, .38)
        body.beam(shoulder, elbow, .055, 'FlightGear', 10, radius2=.046)
        body.beam(elbow, hand, .046, 'FlightGear', 10, radius2=.032)
        body.sphere(.034, hand, 'Rubber', segments=8, rings=5)
        bead(body, [(sign * .101, -.986, .550), (sign * .10, -.859, .515),
                    (sign * .074, -.816, .318)], .011, 'Metal', (1, 0, 0))
    body.beam((0, -.69, .16), (0, -.62, .40), .018, 'Metal', 9)
    body.beam((-.070, -.625, .38), (.070, -.625, .38), .019, 'Rubber', 9)
    body.box((.437, .116, .20), (0, -.236, .447), 'DarkMetal', bevel=.033)
    for x, z, r in [(-.127, .472, .031), (-.061, .477, .027), (0, .482, .034),
                    (.066, .476, .026), (.127, .470, .031), (0, .410, .022)]:
        body.cylinder(r, .016, (x, -.300, z), 'Metal', ALONG_Y, segments=9)
        body.cylinder(r * .81, .009, (x, -.310, z), 'Rubber', ALONG_Y, segments=9)
    return canopy


def cowling_and_exhaust(body):
    # Six independent fishtail stubs per bank, with folded lips and dark bores.
    for sign in (-1, 1):
        for i in range(6):
            y = 1.65 + i * .273
            x, _, z = hull_point(y, .36)
            start = Vector((sign * (x - .037), y, z))
            direction = Vector((sign * .58, -1, -.045)).normalized()
            side = direction.cross(Vector((0, 0, 1))).normalized()
            up = side.cross(direction).normalized()
            stencil = [(0, .049, .037), (.081, .069, .049), (.185, .061, .044),
                       (.235, .080, .029), (.272, .079, .027), (.274, .061, .015),
                       (.221, .055, .014), (.168, .040, .012)]
            pipe = fp.Builder()
            pipe.skin([[start + direction * d + side * (w * math.cos(math.tau * k / 10))
                        + up * (h * math.sin(math.tau * k / 10))
                        for k in range(10)] for d, w, h in stencil], 'ExhaustMetal')
            dark = pipe._mi('DarkMetal')
            for face in pipe.bm.faces:
                p = face.calc_center_median() - start
                if p.dot(direction) > .16 and abs(p.dot(up)) < .015 and abs(p.dot(side)) < .054:
                    face.material_index = dark
            body.add(pipe)
    body.cylinder(.259, .115, (0, 4.295, SPINNER[2]), 'DarkMetal', ALONG_Y, segments=32)


def radiator(body):
    # Continuous belly scoop skin curls inward into the radiator tunnel.
    profile = [
        (-2.45, .074, .055, -.389), (-2.25, .216, .115, -.475),
        (-1.96, .300, .164, -.551), (-1.59, .348, .216, -.642),
        (-1.15, .376, .247, -.716), (-.73, .381, .251, -.755),
        (-.40, .370, .243, -.768), (-.235, .352, .226, -.762),
        (-.190, .327, .209, -.762), (-.214, .295, .177, -.762),
        (-.334, .276, .161, -.761), (-.493, .261, .148, -.761),
    ]
    scoop = fp.Builder()
    scoop.loft([(*row, 2.7) for row in profile], 'Paint', segments=24)
    dark, rim = scoop._mi('DarkMetal'), scoop._mi('Metal')
    for face in scoop.bm.faces:
        p = face.calc_center_median()
        if len(face.verts) == 24 and p.y > -.6:
            face.material_index = dark
        elif -.27 < p.y < -.19:
            face.material_index = rim
        elif -.45 < p.y < -.25 and abs(p.x) < .283 and -.92 < p.z < -.61:
            face.material_index = dark
    body.add(scoop)
    for i in range(-5, 6):
        x = i * .044
        h = .122 * (1 - (abs(x) / .26) ** 2) ** .48
        body.box((.009, .016, h * 2), (x, -.474, -.772), 'ExhaustMetal', bevel=.001)


def propeller():
    prop = fp.Builder()
    prop.lathe([(.252, -.026), (.284, .013), (.284, .045), (.273, .149),
                (.239, .264), (.184, .378), (.117, .473), (.052, .534),
                (.013, .556), (0, .560)], 'Paint2', SPINNER, ALONG_Y, segments=32)
    profile = [
        (.205, .108, .046, -.007, .72), (.281, .134, .049, -.005, .68),
        (.392, .198, .044, -.012, .59), (.541, .239, .037, -.023, .48),
        (.740, .252, .030, -.037, .38), (.960, .235, .024, -.049, .31),
        (1.17, .205, .020, -.056, .25), (1.36, .173, .016, -.066, .21),
        (1.466, .148, .013, -.074, .19), (1.524, .108, .012, -.077, .18),
        (1.555, .056, .010, -.083, .17), (1.564, .018, .008, -.090, .17),
    ]
    origin = Vector((0, 4.385, SPINNER[2]))
    forward = Vector((0, 1, 0))
    for index in range(4):
        angle = math.radians(37) + math.pi * index / 2
        radial = Vector((math.sin(angle), 0, math.cos(angle)))
        tangent = Vector((math.cos(angle), 0, -math.sin(angle)))
        rings = []
        for span, chord, depth, sweep, pitch in profile:
            u = tangent * math.cos(pitch) + forward * math.sin(pitch)
            v = forward * math.cos(pitch) - tangent * math.sin(pitch)
            rings.append([origin + radial * span + tangent * sweep
                          + u * (.5 * chord * math.cos(math.tau * k / 12))
                          + v * (depth * math.sin(math.tau * k / 12))
                          for k in range(12)])
        blade = fp.Builder().skin(rings, 'DarkMetal')
        red = blade._mi('Paint2')
        nickel = blade._mi('Metal')
        for face in blade.bm.faces:
            d = (face.calc_center_median() - origin).dot(radial)
            if d > 1.466:
                face.material_index = red
            elif d < .392:
                face.material_index = nickel
        prop.add(blade)
    return prop


def tire(gear, wheel, radius, width, main):
    # Axial profile includes shoulder roll-off and the two circular tread grooves.
    steps = [(.52, -1), (.76, -1), (.91, -.90), (.983, -.65),
             (1, -.39), (1, -.075), (.990, -.040), (.990, .040),
             (1, .075), (1, .39), (.983, .65), (.91, .90), (.76, 1), (.52, 1)]
    gear.lathe([(r * radius, x * width) for r, x in steps],
               'Rubber', wheel, ALONG_X, segments=24 if main else 18)
    for side in (-1, 1):
        x, y, z = wheel
        hub = [(r * radius, side * axial * width) for r, axial in [
            (.59, .90), (.525, 1.09), (.474, 1.06),
            (.390, 1.014), (.199, 1.041), (.143, 1.26), (.098, 1.28),
        ]]
        gear.lathe(hub, 'Metal', wheel, ALONG_X, segments=18 if main else 12)
        for i in range(6 if main else 3):
            angle = math.tau * i / (6 if main else 3)
            loc = (x + side * width * 1.056,
                   y + radius * .33 * math.cos(angle), z + radius * .33 * math.sin(angle))
            gear.cylinder(radius * .035, .014 if main else .009, loc, 'DarkMetal',
                          ALONG_X, segments=6)


def landing_gear(top, wheel, main):
    gear = fp.Builder()
    attach = Vector(top)
    x, y, z = wheel
    radius, width = (.39, .119) if main else (.188, .063)
    knee = Vector((x, y + (.038 if main else .085), z + radius * 1.14))
    step = attach.lerp(knee, .69)
    gear.beam(attach, step, .084 if main else .048, 'DarkMetal', 16, radius2=.071 if main else .039)
    gear.beam(step, knee, .048 if main else .032, 'Metal', 16)
    gear.beam(attach.lerp(knee, .47), attach.lerp(knee, .57),
              .089 if main else .053, 'Metal', 14)

    brace_top = attach + Vector((-.33, -.43, .048) if main else (0, .25, .052))
    brace_joint = brace_top.lerp(knee, .49) + Vector((0, -.065 if main else -.013, 0))
    gear.beam(brace_top, brace_joint, .038 if main else .024, 'DarkMetal', 10)
    gear.beam(brace_joint, knee, .032 if main else .021, 'Metal', 10)
    gear.beam((x - width - .036, y, z), (x + width + .036, y, z),
              .056 if main else .030, 'DarkMetal', 12)
    for side in (-1, 1):
        fork = (x + side * (width + .040), y + .016, z + radius * .66)
        gear.beam(knee, fork, .039 if main else .025, 'Metal', 10)
        gear.beam(fork, (fork[0], y, z), .037 if main else .024, 'Metal', 10)
    tire(gear, wheel, radius, width, main)

    outline = [(-.22, .40), (.156, .43), (.239, .27), (.241, -.29),
               (.163, -.427), (-.07, -.451), (-.198, -.35), (-.243, -.14)]
    if main:
        door = (top[0] + .227, top[1] - .031, top[2] - .36)
        gear.prism(outline, .055, 'Paint', door,
                   rot=(math.pi / 2, -.19, math.pi / 2), bevel=.018)
        for height in (-.23, -.47):
            gear.beam((top[0] + .06, top[1] - .04, top[2] + height),
                      (door[0], door[1] - .04, top[2] + height), .026, 'Metal', 8)
        bead(gear, [attach + Vector((.081, .033, -.050)),
                    step + Vector((.085, .042, -.031)),
                    knee + Vector((.062, .053, -.077)), (x + .13, y + .08, z + .034)],
             .012, 'Rubber', (0, 1, 0), 7)
    else:
        for side in (-1, 1):
            gear.prism([(a * .62, b * .55) for a, b in outline], .029, 'Paint',
                       (side * .114, top[1] + .042, top[2] - .138),
                       rot=(math.pi / 2, side * .32, math.pi / 2), bevel=.010)
            gear.beam(attach, (side * .112, top[1] + .038, top[2] - .121), .019, 'Metal', 8)
    return gear


def skin_details(body):
    # Sparse panel joints on the existing skin, with screw heads on the cowl.
    for y in (-2.25, .69, 3.55):
        for side in (-1, 1):
            arc = [-1.021 + math.tau * i / HULL_SIDES for i in range(11)]
            bead(body, [(side * x, yy, z) for x, yy, z in
                        (hull_point(y, a, .001) for a in arc)], .004, 'Metal', sides=4)
    for side in (-1, 1):
        for y in (1.31, 1.82, 2.34, 2.84, 3.35):
            for angle in (-.37, .77):
                x, yy, z = hull_point(y, angle, -.003)
                body.sphere(1, (side * x, yy, z), 'Metal', (.009, .011, .010),
                            segments=6, rings=3)
        for offset in (0, .092, .184, .276):
            # Vent lips sit along the lower cowl shoulder.
            y = 2.82 + offset
            x, yy, z = hull_point(y, -.50, -.006)
            body.sphere(1, (side * x, yy, z), 'DarkMetal', (.009, .028, .060),
                        rot=(.18, side * .53, 0), segments=8, rings=4)

    for sign, lamp in [(-1, 'GlowRed'), (1, 'GlowGreen')]:
        body.sphere(1, (sign * 5.435, -.385, -.049), 'Metal', (.063, .091, .035),
                    segments=12, rings=6)
        body.sphere(1, (sign * 5.460, -.380, -.035), lamp, (.038, .063, .022),
                    segments=12, rings=6)
        for span in (1.52, 3.36):
            leading, height, chord, thickness = sample(WING, span)
            y = leading - .49 * chord
            z = height - foil(chord, thickness, .49) + .045
            body.sphere(1, (sign * span, y, z), 'Metal', (.057, .202, .065),
                        segments=12, rings=6)
        for span, fraction, rx, ry in [(1.44, .37, .141, .168), (2.25, .44, .090, .112),
                                        (3.55, .36, .083, .128)]:
            path = []
            leading, _, chord, _ = sample(WING, span)
            y = leading - fraction * chord
            for i in range(13):
                angle = math.tau * i / 12
                s, yy = span + rx * math.cos(angle), y + ry * math.sin(angle)
                le, height, c, thickness = sample(WING, s)
                z = height + foil(c, thickness, (le - yy) / c) - .006
                path.append((sign * s, yy, z))
            bead(body, path, .009, 'Metal', (0, 0, 1), 4)

    # Leading-edge cannon fairings, barrels and recessed muzzle collars.
    gun = None
    for sign in (-1, 1):
        for span, length in [(2.52, .177), (2.87, .104)]:
            leading, height, _, _ = sample(WING, span)
            origin = (sign * span, leading - .048, height)
            body.sphere(1, origin, 'Paint', (.081, .17, .065), segments=12, rings=6)
            body.lathe([(.044, 0), (.047, .060), (.038, length - .021),
                        (.036, length), (.022, length), (.020, length - .027)],
                       'DarkMetal', (origin[0], leading + .061, height), ALONG_Y, segments=12)
            if sign < 0 and span == 2.52:
                gun = (origin[0], leading + .061 + length, height)
    leading, height, _, _ = sample(WING, 4.10)
    body.beam((4.10, leading - .08, height), (4.10, leading + .273, height),
              .021, 'Metal', 12, radius2=.008)
    x, y, z = hull_point(-2.12, math.pi / 2)
    body.beam((x, y, z - .026), (x, y - .12, z + .271), .029, 'DarkMetal', 12, radius2=.010)
    return gun


def plane_classic():
    fp.reset()
    for name, hex_color, rough, metal, emit, alpha in [
        ('Paint', '#c6c9c8', .32, .79, 0, 1),
        ('Paint2', '#ae261f', .33, .23, 0, 1),
        ('Glass', '#b5ccd0', .15, .07, 0, .35),
        ('Metal', '#9fa6a5', .37, .75, 0, 1),
        ('DarkMetal', '#303535', .43, .52, 0, 1),
        ('Rubber', '#242627', .77, 0, 0, 1),
        ('GlowRed', '#d93829', .26, .10, .55, 1),
        ('GlowGreen', '#59c48a', .26, .10, .55, 1),
        ('ExhaustMetal', '#725847', .51, .65, 0, 1),
        ('FlightGear', '#655e45', .77, .04, 0, 1),
    ]:
        fp.mat(name, hex_color, rough, metal, emit, alpha)

    body = fuselage()
    controls = lifting_surfaces(body)
    canopy = cockpit(body)
    cowling_and_exhaust(body)
    radiator(body)
    gun = skin_details(body)
    root = fp.node('Body', body)
    fp.node('Canopy', canopy, pivot=(0, -.19, .39), parent=root)
    # Unrotated node retains the propeller's local Y as its spin axis.
    fp.node('Prop', propeller(), pivot=SPINNER, parent=root)
    for name, control, pivot, axis in controls:
        fp.node(name, control, pivot=pivot, axis=axis, parent=root)

    top = (1.31, .66, -.383)
    main = landing_gear(top, (1.62, .82, -1.50), True)
    fp.node('GearR', main, pivot=top, axis=(1, 0, 0), parent=root)
    fp.node('GearL', fp.Builder().add(main, scale=(-1, 1, 1)),
            pivot=(-top[0], top[1], top[2]), axis=(1, 0, 0), parent=root)
    tail_top = (0, -4.14, -.113)
    fp.node('GearF', landing_gear(tail_top, (0, -4.32, -.730), False),
            pivot=tail_top, axis=(1, 0, 0), parent=root)

    for i, span in enumerate((-3.36, -1.52, 1.52, 3.36), 1):
        leading, height, chord, thickness = sample(WING, abs(span))
        fp.empty(f'Hardpoint_{i}', (span, leading - .49 * chord,
                                   height - foil(chord, thickness, .49) - .027), parent=root)
    x, _, z = hull_point(1.65, .36)
    exhaust = Vector((x - .037, 1.65, z)) + Vector((.58, -1, -.045)).normalized() * .274
    for name, location in [
        ('Gun_1', gun), ('Exhaust_1', exhaust), ('Cam_cockpit', (0, -.711, .761)),
        ('Trail_L', (-5.50, -.545, -.05)), ('Trail_R', (5.50, -.545, -.05)),
    ]:
        fp.empty(name, location, parent=root)
    fp.finish('plane_classic')


if __name__ == '__main__':
    plane_classic()
