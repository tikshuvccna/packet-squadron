"""Pickup set for Packet Squadron. Build in Blender 5.2 with fpkit."""

import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


TAU = math.tau
FRONT = (math.pi / 2, 0, 0)


def materials(rows):
    return {name: fp.mat(name, color, *finish) for name, color, *finish in rows}


def mesh_face(builder, verts, material, smooth=False):
    face = builder.bm.faces.new(verts)
    face.material_index = builder._mi(material)
    face.smooth = smooth


def radial(radius, depth, angle):
    return (radius * math.sin(angle), depth, radius * math.cos(angle))


def arc(start, end, steps):
    return [start + (end - start) * i / steps for i in range(steps + 1)]


def rim_profile(inner, outer, half_depth, bevel):
    return [(inner, -half_depth + bevel), (inner + bevel, -half_depth),
            (outer - bevel, -half_depth), (outer, -half_depth + bevel),
            (outer, half_depth - bevel), (outer - bevel, half_depth),
            (inner + bevel, half_depth), (inner, half_depth - bevel)]


def sweep(builder, angles, profile, material, *, loop=False, strip=False, smooth=True):
    """Sweep a radial/axial section around +Y. Each span costs two triangles per edge."""
    rows = [[builder.bm.verts.new(radial(r, y, a)) for r, y in profile] for a in angles]
    pairs = zip(rows, rows[1:] + (rows[:1] if loop else []))
    edges = len(profile) - int(strip)
    for first, second in pairs:
        for j in range(edges):
            k = (j + 1) % len(profile)
            mesh_face(builder, (first[j], second[j], second[k], first[k]), material, smooth)
    if not (loop or strip):
        mesh_face(builder, rows[0], material)
        mesh_face(builder, rows[-1][::-1], material)


def ring_gate():
    fp.reset()
    m = materials([
        ('Track', '#354556', .47, .72), ('Alloy', '#9ea8b1', .39, .72),
        ('Cobalt', '#294d78', .41, .58), ('Fastener', '#212d39', .46, .74),
        ('GlowBlue', '#43cfff', .22, .18, 3.0),
    ])
    body, glow = fp.Builder(), fp.Builder()
    # Continuous bearing with raised, replaceable armor segments around it.
    sweep(body, arc(0, TAU, 64)[:-1],
          [(12.62, -.95), (13.04, -1.28), (14.71, -.99),
           (14.71, .99), (13.04, 1.28), (12.62, .95)],
          m['Track'], loop=True)
    for i in range(16):
        a = TAU * i / 16
        blue = i % 4 == 0
        sweep(body, arc(a - .188, a + .188, 4),
              [(13.04, -1.36), (14.58, -1.50), (15.00, -.98),
               (15.00, .98), (14.58, 1.50), (13.04, 1.36)],
              m['Cobalt' if blue else 'Alloy'])
        if blue:
            for side in (-1, 1):
                for off in (-.123, .123):
                    body.cylinder(.083, .062, radial(14.19, side * 1.446, a + off),
                                  m['Fastener'], FRONT, segments=5)
    for i in range(4):
        a = i * TAU / 4
        # Open inward-facing surface with a shallow crown; its edges meet the bore.
        sweep(glow, arc(a + .19, a + TAU / 4 - .19, 13),
              [(12.64, .23), (12.51, 0), (12.64, -.23)], m['GlowBlue'], strip=True)
    root = fp.node('Body', body)
    fp.node('Glow', glow, parent=root)
    fp.finish('ring_gate')


def rim_box(builder, a, r, y, size, material, bevel):
    builder.box(size, radial(r, y, a), material, rot=(0, a, 0), bevel=bevel)


def counter_rotate(outer, inner):
    # Sample matching one-turn loops so glTF retains their direction and speed.
    steps = 240
    for obj, direction, name in [(outer, -1, 'OuterSpin'), (inner, 1, 'InnerSpin')]:
        for step in range(steps + 1):
            obj.rotation_euler.y = direction * TAU * step / steps
            obj.keyframe_insert(data_path='rotation_euler', frame=1 + step)
        obj.animation_data.action.name = name
    bpy.context.scene.frame_set(1)


def router_gate():
    fp.reset()
    m = materials([
        ('Gunmetal', '#354450', .42, .73), ('Alloy', '#a7b2ba', .37, .73),
        ('Cobalt', '#254a78', .4, .62), ('DarkSeal', '#192530', .59, .31),
        ('BrushedSteel', '#6e8295', .35, .75), ('GlowBlue', '#52cfff', .24, .2, 2.7),
        ('GlowField', '#358dd8', .34, .1, .48, .42),
        ('GlowTrace', '#6bc4fc', .44, .06, .8),
    ])
    frame, outer, ring, core = (fp.Builder() for _ in range(4))
    full = arc(0, TAU, 96)[:-1]
    sweep(frame, arc(0, TAU, 64)[:-1],
          [(42.2, -3.9), (43.2, -4.85), (48.0, -3.9),
           (48.0, 3.9), (43.2, 4.85), (42.2, 3.9)], m['Gunmetal'], loop=True)
    sweep(outer, full, [(47.6, -5.5), (48.8, -5.5), (48.8, 5.5), (47.6, 5.5)],
          m['DarkSeal'], loop=True)
    sweep(ring, full, rim_profile(26.0, 32.4, 4.0, .83), m['BrushedSteel'], loop=True)
    for i in range(24):
        a = TAU * i / 24
        sweep(outer, arc(a - .125, a + .125, 4),
              rim_profile(44.0, 50.0, 6.38, 1.05),
              m['Cobalt' if i % 3 == 0 else 'Alloy'])
        sweep(ring, arc(a - .124, a + .124, 4),
              [(27.2, -4.09), (31.5, -4.29), (33.15, -2.9),
               (33.15, 2.9), (31.5, 4.29), (27.2, 4.09)], m['Alloy'])

    for i in range(8):
        a = TAU * i / 8
        # The spoke tips sit inside the stationary race as the inner ring turns.
        rim_box(ring, a, 37.65, 0, (2.75, 4.05, 11.2), m['Gunmetal'], .45)
        for side in (-1, 1):
            rim_box(ring, a, 37.05, side * 2.12, (.52, .55, 6.2), m['GlowBlue'], .14)
            rim_box(ring, a, 32.3, side * 2.78, (3.45, 1.9, 2.55), m['Cobalt'], .38)
        if i % 2 == 1:
            for side in (-1, 1):
                # Recessed circular couplers on the rotating outer cladding.
                loc = radial(46.9, side * 6.56, a)
                outer.cylinder(2.15, 1.02, loc, m['Cobalt'], FRONT, segments=12)
                outer.cylinder(1.57, .72, radial(46.9, side * 7.15, a),
                               m['Gunmetal'], FRONT, segments=12)
                outer.cylinder(1.10, .54, radial(46.9, side * 7.55, a),
                               m['GlowBlue'], FRONT, segments=12)

    for i in range(4):
        a = TAU * i / 4
        rim_box(frame, a, 46.6, 0, (7.5, 19.1, 10.25), m['Alloy'], 1.05)
        for side in (-1, 1):
            rim_box(frame, a, 46.65, side * 9.46, (4.95, .87, 7.25), m['Gunmetal'], .35)
            rim_box(frame, a, 46.65, side * 9.92, (1.03, .27, 4.6), m['GlowBlue'], .10)
        for tangent, tip in [(-2.36, 57.7), (0, 60.0), (2.36, 57.7)]:
            offset = Vector((math.cos(a), 0, -math.sin(a))) * tangent
            base, shoulder, top = (Vector(radial(r, 0, a)) + offset
                                   for r in (51.15, 53.7, tip))
            frame.beam(base, shoulder, .67, m['Gunmetal'], 8, radius2=.44)
            frame.beam(shoulder, top, .30, m['BrushedSteel'], 8, radius2=.12)
            frame.beam(shoulder.lerp(top, .79), shoulder.lerp(top, .91), .25,
                       m['GlowBlue'], 6)

    # The thin field and its traces have independent depth from the rotating bezel.
    mesh_face(core, [core.bm.verts.new(radial(26.18, 0, a)) for a in full],
              m['GlowField'])
    for side in (-1, 1):
        for radius, width, material in [(25.90, .25, 'GlowBlue'), (17.9, .052, 'GlowTrace')]:
            profile = [(radius + width, side * .035), (radius - width, side * .035)]
            sweep(core, full, profile if side > 0 else profile[::-1], m[material],
                  loop=True, strip=True, smooth=False)

    root = fp.node('Body', frame)
    # Both centered bearings retain local Y as their spin axis.
    outer_node = fp.node('OuterRing', outer, parent=root)
    inner_node = fp.node('Ring', ring, parent=root)
    counter_rotate(outer_node, inner_node)
    fp.node('Core', core, parent=root)
    collision = fp.mat('Collision', '#ff00ff')
    for i in range(4):
        collider = fp.Builder()
        start = TAU * (i - .5) / 4
        sweep(collider, arc(start, start + TAU / 4, 16),
              rim_profile(42.2, 50.0, 6.3, .5), collision)
        fp.node('Col_%d' % (i + 1), collider, parent=root)
    fp.finish('router_gate')


def octagon(x, y, c):
    return [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c),
            (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]


def crate_outline(x, y, cut, corner):
    return [(-x + cut, -y), (-x + corner, -y), (x - corner, -y), (x - cut, -y),
            (x, -y + cut), (x, -y + corner), (x, y - corner), (x, y - cut),
            (x - cut, y), (x - corner, y), (-x + corner, y), (-x + cut, y),
            (-x, y - cut), (-x, y - corner), (-x, -y + corner), (-x, -y + cut)]


def crate_shell(builder, x, y, center, half_height, scale, m):
    """One shell with molded corners and an inset lid gasket."""
    levels = [(-1, .145), (-.91, 0), (-.74, 0), (.58, .07),
              (.625, .02), (.847, 0), (.944, .16)]
    rings = [[builder.bm.verts.new((a, b, center + z * half_height))
              for a, b in crate_outline(x - inset * scale, y - inset * scale,
                                        .27 * scale, .54 * scale)]
             for z, inset in levels]
    for i, (lo, hi) in enumerate(zip(rings, rings[1:])):
        for j in range(16):
            k = (j + 1) % 16
            name = 'Shell'
            if i == 3:
                name = 'Gasket'
            elif i in (0, 1, 4, 5) and j % 4 != 1:
                name = 'Cobalt'
            elif i >= 4:
                name = 'Lid'
            mesh_face(builder, (lo[j], lo[k], hi[k], hi[j]), m[name])
    mesh_face(builder, rings[0][::-1], m['Shell'])
    mesh_face(builder, rings[-1], m['Lid'])


def webbing(builder, points, across, width, thickness, material):
    """Sweep rectangular webbing or bent strip stock along its centerline."""
    path = [Vector(p) for p in points]
    side = Vector(across).normalized() * (width / 2)
    rings = []
    for i, p in enumerate(path):
        tangent = path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]
        normal = tangent.cross(side).normalized() * (thickness / 2)
        rings.append([p - side - normal, p + side - normal,
                      p + side + normal, p - side + normal])
    builder.skin(rings, material, smooth=False)


def crate_materials(ammo):
    return materials([
        ('Shell', '#4b6078' if ammo else '#909da6', .52, .54),
        ('Lid', '#516b84' if ammo else '#b0b9bf', .42, .55),
        ('Panel', '#3d5269' if ammo else '#7d8a95', .53, .57),
        ('Cobalt', '#284d79', .47, .52), ('Gasket', '#252d35', .7, .18),
        ('Hardware', '#abb5bc', .36, .79),
        ('SignalYellow', '#edb529', .49, .18) if ammo else ('EnamelGreen', '#70b951', .40, .27),
    ])


def pickup_case(m):
    b = fp.Builder()
    crate_shell(b, 1.955, 1.955, 0, 1.96, 1, m)
    for side in (-1, 1):
        b.prism(octagon(1.22, 1.045, .21), .118, m['Panel'], (0, side * 1.91, -.045), FRONT)
        b.prism(octagon(1.24, 1.005, .21), .118, m['Panel'], (side * 1.91, 0, -.045),
                (math.pi / 2, 0, math.pi / 2))
        webbing(b, [(side * 1.12, -.63, 1.827), (side * 1.12, -.58, 1.96),
                    (side * 1.12, -.41, 2.127), (side * 1.12, .41, 2.127),
                    (side * 1.12, .58, 1.96), (side * 1.12, .63, 1.827)],
                (1, 0, 0), .24, .13, m['Hardware'])
        for x in (-.80, .80):
            webbing(b, [(x, side * 1.90, -1.63), (x, side * 2.015, -1.56),
                        (x, side * 2.015, -1.23), (x, side * 1.92, -1.17)],
                    (1, 0, 0), .275, .094, m['Hardware'])
    return b


def center_case(builder):
    low = min(v.co.z for v in builder.bm.verts)
    high = max(v.co.z for v in builder.bm.verts)
    for v in builder.bm.verts:
        v.co.z -= (low + high) / 2


def pickup_repair():
    fp.reset()
    m = crate_materials(False)
    b = pickup_case(m)
    wrench = [(-.15, -1.14), (-.15, .22), (-.36, .36), (-.46, .59),
              (-.43, .81), (-.32, .98), (-.21, 1.05), (-.21, .73),
              (0, .57), (.21, .73), (.21, 1.05), (.33, .98), (.44, .81),
              (.46, .59), (.36, .36), (.15, .22), (.15, -1.14),
              (.08, -1.22), (-.08, -1.22)]
    for side in (-1, 1):
        b.prism(wrench, .088, m['EnamelGreen'], (0, side * 1.994, -.04),
                (math.pi / 2, side * .73, 0))
    center_case(b)
    fp.node('Body', b)
    fp.finish('pickup_repair')


def pickup_ammo():
    fp.reset()
    m = crate_materials(True)
    b = pickup_case(m)
    for side in (-1, 1):
        webbing(b, [(side * 1.931, -.53, -.12), (side * 2.022, -.52, -.12),
                    (side * 2.116, -.40, -.12), (side * 2.116, .40, -.12),
                    (side * 2.022, .52, -.12), (side * 1.931, .53, -.12)],
                (0, 0, 1), .19, .086, m['Hardware'])
    # The bands follow the molded lid and restart across the inset face panels.
    for x in (-.31, .31):
        for side in (-1, 1):
            for section in [[(1.819, -1.96), (1.962, -1.7836), (1.962, -1.4504),
                             (1.953, -1.09)],
                            [(1.976, -1.09), (1.976, 1.0)],
                            [(1.897, 1.0), (1.894, 1.1368), (1.944, 1.225),
                             (1.964, 1.66012), (1.799, 1.858)]]:
                rows = [[b.bm.verts.new((x + dx, side * y, z)) for dx in (-.199, .199)]
                        for y, z in section]
                for a, c in zip(rows, rows[1:]):
                    quad = (a[0], c[0], c[1], a[1])
                    mesh_face(b, quad if side > 0 else quad[::-1], m['SignalYellow'])
        corners = [(x - .199, -1.799), (x + .199, -1.799),
                   (x + .199, 1.799), (x - .199, 1.799)]
        mesh_face(b, [b.bm.verts.new((u, v, 1.858)) for u, v in corners], m['SignalYellow'])
    center_case(b)
    fp.node('Body', b)
    fp.finish('pickup_ammo')


def planar_trace(builder, coords, depth, width, material):
    """A continuous flat conductor with mitered joints on the XZ face."""
    points = [Vector(p) for p in coords]
    segments = [(b - a).normalized() for a, b in zip(points, points[1:])]
    normals = [Vector((-d.y, d.x)) for d in segments]
    rows = []
    for i, p in enumerate(points):
        a, b = normals[max(0, i - 1)], normals[min(i, len(normals) - 1)]
        offset = (a + b) * (width / (2 * (1 + a.dot(b))))
        rows.append([builder.bm.verts.new((q.x, depth, q.y)) for q in (p - offset, p + offset)])
    for a, b in zip(rows, rows[1:]):
        face = (a[0], a[1], b[1], b[0])
        mesh_face(builder, face if depth > 0 else face[::-1], material)


def trace_pad(builder, x, y, z, radius, material):
    angles = arc(0, TAU, 6)[:-1]
    if y > 0:
        angles.reverse()
    mesh_face(builder, [builder.bm.verts.new((x + radius * math.cos(a), y,
                                            z + radius * math.sin(a))) for a in angles], material)


def pickup_card():
    fp.reset()
    m = materials([
        ('Frame', '#9e9f9e', .38, .75), ('Cobalt', '#345575', .42, .63),
        ('DarkSeal', '#40342d', .49, .45), ('AmberGlass', '#855020', .27, .26, .13),
        ('GlowAmber', '#ffad23', .28, .19, 3.3), ('TraceMetal', '#b68134', .39, .61, .35),
    ])
    b = fp.Builder()
    # Shared edges run from the edge rail into the emissive gasket and inset face.
    profile = [(1.30, 1.80, .29, -.285), (1.48, 1.98, .35, -.202),
               (1.48, 1.98, .35, .202), (1.30, 1.80, .29, .285),
               (1.245, 1.745, .25, .263), (1.203, 1.703, .23, .257),
               (1.203, 1.703, .23, -.257), (1.245, 1.745, .25, -.263)]
    rows = [[b.bm.verts.new((x, y, z)) for x, z in octagon(w, h, cut)]
            for w, h, cut, y in profile]
    for i, (first, last) in enumerate(zip(rows, rows[1:] + rows[:1])):
        if i == 5:
            continue
        for j in range(8):
            k = (j + 1) % 8
            mat = 'Cobalt' if j % 2 == 1 else 'Frame'
            if i in (4, 6):
                mat = 'GlowAmber'
            elif i in (3, 7):
                mat = 'DarkSeal'
            mesh_face(b, (first[j], last[j], last[k], first[k]), m[mat])
    mesh_face(b, rows[5][::-1], m['AmberGlass'])
    mesh_face(b, rows[6], m['AmberGlass'])

    bright = [
        [(-.94, 1.38), (-.94, .79), (-.61, .46), (-.61, -.03)],
        [(-.65, 1.59), (-.65, 1.16), (-.33, .84), (-.33, .50)],
        [(.48, 1.48), (.48, 1.06), (.14, .72), (.14, .29)],
        [(.92, 1.18), (.92, .63), (.47, .18), (.47, -1.27), (.20, -1.54)],
        [(.91, .09), (.91, -.27), (.68, -.50), (.68, -1.36)],
        [(-.89, -1.26), (-.89, -.82), (-.39, -.32), (-.39, .05)],
        [(-.22, -1.58), (-.22, -.74), (-.03, -.55), (-.03, -.08)],
    ]
    fine = [
        [(-1.08, .58), (-.95, .45), (-.95, -.31), (-1.10, -.46)],
        [(-.23, 1.60), (-.23, 1.26), (.04, .99), (.04, .62)],
        [(.77, 1.49), (.77, 1.13), (.62, .98), (.62, .58)],
        [(-.69, -1.46), (-.48, -1.25), (-.48, -.81), (-.38, -.71)],
        [(.15, -1.27), (.15, -.52), (.31, -.36), (.31, .08)],
        [(1.06, -.41), (1.06, -.76), (.86, -.96), (.86, -1.32)],
    ]
    for side in (-1, 1):
        for path in fine:
            planar_trace(b, path, side * .271, .014, m['TraceMetal'])
        for path in bright:
            planar_trace(b, path, side * .273, .029, m['GlowAmber'])
            for x, z in (path[0], path[-1]):
                trace_pad(b, x, side * .275, z, .051, m['GlowAmber'])
        for x, z in [(-1.19, -1.54), (-1.19, 1.54), (1.19, -1.54), (1.19, 1.54)]:
            b.cylinder(.034, .035, (x, side * .273, z), m['DarkSeal'], FRONT, segments=5)
    fp.node('Body', b)
    fp.finish('pickup_card')


CLOTH = [
    ('Canvas', '#dbd7c5', .86, 0), ('BlueCanvas', '#365987', .84, 0),
    ('CanvasHem', '#b1ae9f', .93, 0), ('BlueHem', '#294665', .91, 0),
    ('Suspension', '#b7ad98', .84, 0), ('Webbing', '#494b3f', .89, 0),
    ('Hardware', '#a0a9af', .42, .76),
]


def parachute(radius, links, m, samples):
    b = fp.Builder()
    gores = 16
    count = gores * samples

    def cloth_point(theta, i):
        a = TAU * (i / count + .5 / gores)
        billow = math.sin(math.pi * (i % samples) / samples) ** 2
        w = math.sin(theta)
        r = radius * w * (1 - .016 * (1 - billow) * w * w)
        z = 2.12 + 2.383 * math.cos(theta) + (.15 * billow - .06) * w ** 3
        return Vector((r * math.cos(a), r * math.sin(a), z))

    cuts = (.055, .25, .47, .70, .93, 1.16, 1.38, math.pi / 2)
    skirt = [cloth_point(cuts[-1], i) for i in range(count)]
    points = [[cloth_point(theta, i) for i in range(count)] for theta in cuts]
    vent = [Vector((x * .85, y * .85, z - .024)) for x, y, z in points[0]]
    hem = [Vector((x * .991, y * .991, z + .041)) for x, y, z in skirt]
    rows = [[b.bm.verts.new(point) for point in row] for row in [vent, *points, hem]]
    for j, (inside, outside) in enumerate(zip(rows, rows[1:])):
        binding = j in (0, len(rows) - 2)
        for i in range(count):
            k = (i + 1) % count
            blue = (i // samples) % 2 == 0
            name = ('BlueHem' if blue else 'CanvasHem') if binding else ('BlueCanvas' if blue else 'Canvas')
            mesh_face(b, (inside[i], outside[i], outside[k], inside[k]), m[name], smooth=True)

    for i in range(0, count, samples):
        edge = skirt[i]
        b.beam(edge, links[edge.x > 0], .015, m['Suspension'], 4, radius2=.012)
    return b


def supply_crate():
    fp.reset()
    m = materials([*CLOTH,
                   ('Shell', '#77858e', .58, .48), ('Lid', '#a6b0b6', .52, .54),
                   ('Cobalt', '#355982', .52, .5), ('Gasket', '#303940', .76, .2),
                   ('Panel', '#667785', .53, .48)])
    b = fp.Builder()
    crate_shell(b, 1.62, 1.19, -3.48, 1.02, .83, m)
    links = ((-.49, 0, -1.36), (.49, 0, -1.36))
    for sign in (-1, 1):
        x = sign * 1.01
        link = links[sign > 0]
        b.beam((link[0], 0, -1.52), (link[0], 0, -1.325), .075, m['Hardware'], 8)
        # Two bridle legs feed into the web which wraps around the crate.
        for side in (-1, 1):
            webbing(b, [(link[0], 0, -1.445), (x, side * .94, -2.51),
                        (x, side * 1.19, -2.64)], (1, 0, 0), .125, .035, m['Webbing'])
            b.prism(octagon(.125, .108, .026), .10, m['Hardware'],
                    (x, side * 1.188, -2.93), FRONT)
            b.box((.15, .024, .107), (x, side * 1.242, -2.93), m['Webbing'])
        path = [(-1.01, -2.502), (-1.205, -2.61), (-1.204, -2.85),
                (-1.159, -3.02), (-1.212, -4.36), (-1.08, -4.509),
                (1.08, -4.509), (1.212, -4.36), (1.159, -3.02),
                (1.204, -2.85), (1.205, -2.61), (1.01, -2.502)]
        webbing(b, [(x, y, z) for y, z in path], (1, 0, 0), .163, .040, m['Webbing'])
    for side in (-1, 1):
        b.prism(octagon(.71, .43, .12), .105, m['Panel'], (0, side * 1.149, -3.65), FRONT)
        b.prism(octagon(.72, .43, .12), .105, m['Panel'], (side * 1.579, 0, -3.65),
                (math.pi / 2, 0, math.pi / 2))
    b.beam((-.49, 0, -1.487), (.49, 0, -1.487), .038, m['Webbing'], 5)
    root = fp.node('Crate', b)
    fp.node('Chute', parachute(3, links, m, samples=4), parent=root)
    fp.finish('supply_crate')


def suit_sections(builder, sections, material, segments):
    centers = [Vector((x, y, z)) for x, y, z, _, _ in sections]
    rings = []
    for i, (_, _, _, width, depth) in enumerate(sections):
        axis = (centers[min(i + 1, len(centers) - 1)] - centers[max(0, i - 1)]).normalized()
        right = axis.cross(Vector((0, 1, 0))).normalized()
        front = right.cross(axis).normalized()
        rings.append([centers[i] + right * (width * math.cos(a)) + front * (depth * math.sin(a))
                      for a in arc(0, TAU, segments)[:-1]])
    builder.skin(rings, material)


def pilot_helmet(b, m):
    # The dark visor and its seal are contiguous parts of the helmet shell.
    slices = 16
    head_y, head_z = .047, -2.445
    section = [(-.17, .45), (-.115, .79), (-.052, .98), (-.019, 1.0),
               (.066, .94), (.097, .88), (.15, .62), (.184, .22)]
    rows = [[b.bm.verts.new((.153 * f * math.sin(a), head_y + .173 * f * math.cos(a), head_z + h))
             for a in arc(0, TAU, slices)[:-1]] for h, f in section]
    for i, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for j in range(slices):
            k = (j + 1) % slices
            front = j < 3 or j >= slices - 3
            name = 'Helmet'
            if front and i == 3:
                name = 'Visor'
            elif front and i in (2, 4):
                name = 'Boots'
            mesh_face(b, (lo[j], hi[j], hi[k], lo[k]), m[name], smooth=True)
    mesh_face(b, rows[0], m['Helmet'])
    mesh_face(b, rows[-1][::-1], m['Helmet'])
    b.sphere(1, (0, .170, -2.542), m['Boots'], (.092, .079, .071), segments=7, rings=4)


def suspended_pilot(m, links):
    b = fp.Builder()
    suit_sections(b, [(0, -.116, -3.40, .155, .12), (0, -.095, -3.30, .222, .156),
                      (0, -.087, -3.13, .197, .138), (0, -.064, -2.99, .22, .145),
                      (0, -.067, -2.79, .275, .152), (0, -.042, -2.72, .237, .132),
                      (0, -.008, -2.638, .091, .084), (0, .024, -2.563, .085, .08)],
                  m['Suit'], 9)
    b.box((.45, .245, .55), (0, -.239, -2.984), m['Pack'], rot=(.07, 0, 0), bevel=.085)
    pilot_helmet(b, m)
    for sign in (-1, 1):
        def posed(rows):
            return [(sign * x, y, z, w, d) for x, y, z, w, d in rows]

        suit_sections(b, posed([
            (.117, -.083, -3.268, .129, .128), (.151, -.035, -3.43, .124, .131),
            (.167, .115, -3.664, .106, .099), (.168, .146, -3.772, .093, .087),
            (.179, .076, -3.94, .087, .093), (.177, .056, -4.17, .065, .067),
        ]), m['Suit'], 8)
        suit_sections(b, posed([
            (.177, .056, -4.091, .068, .068), (.177, .055, -4.24, .073, .074),
            (.181, .081, -4.355, .087, .108), (.181, .118, -4.421, .087, .14),
            (.181, .126, -4.49, .082, .134),
        ]), m['Boots'], 7)
        suit_sections(b, posed([
            (.21, -.063, -2.774, .108, .103), (.303, -.041, -2.82, .104, .096),
            (.432, .017, -2.957, .087, .085), (.508, .088, -2.985, .082, .08),
            (.574, .138, -2.849, .070, .071), (.59, .162, -2.70, .054, .059),
        ]), m['Suit'], 7)
        b.sphere(1, (sign * .592, .167, -2.664), m['Boots'], (.068, .067, .098),
                 segments=7, rings=4)
        b.prism(octagon(.071, .087, .035), .039, m['Knee'],
                (sign * .166, .215, -3.735), (1.61, 0, 0))

        x, y, z = links[sign > 0]
        b.beam((x, y, z + .018), (x, y, z - .148), .053, m['Hardware'], 6)
        # The lead riser runs through the gloved grip and feeds the chest harness.
        webbing(b, [(x, y, z - .11), (sign * .591, .166, -2.662),
                    (sign * .204, .014, -2.729), (sign * .185, .044, -2.79),
                    (sign * .143, .040, -3.035), (sign * .132, .031, -3.26)],
                (1, 0, 0), .068, .032, m['Webbing'])
        webbing(b, [(x, y, z - .11), (sign * .465, -.183, -2.63),
                    (sign * .201, -.179, -2.759), (sign * .154, -.33, -2.875)],
                (1, 0, 0), .058, .029, m['Webbing'])
        webbing(b, [(sign * .132, .032, -3.254), (sign * .113, .084, -3.386),
                    (sign * .045, .035, -3.411), (sign * .044, -.117, -3.415),
                    (sign * .156, -.176, -3.393), (sign * .25, -.104, -3.374),
                    (sign * .232, .039, -3.367)], (0, 0, 1), .069, .030, m['Webbing'])
        b.box((.077, .045, .084), (sign * .158, .06, -2.964), m['Hardware'])
    webbing(b, [(-.194, -.041, -3.153), (-.118, .035, -3.151), (0, .062, -3.151),
                (.118, .035, -3.151), (.194, -.041, -3.153)],
            (0, 0, 1), .061, .026, m['Webbing'])
    b.box((.10, .045, .077), (0, .084, -3.15), m['Hardware'], bevel=.012)
    return b


def rescue_chute():
    fp.reset()
    m = materials([*CLOTH,
                   ('Suit', '#74786a', .92, 0), ('Pack', '#394552', .82, .07),
                   ('Helmet', '#a4acb0', .36, .40), ('Visor', '#18242b', .18, .48),
                   ('Boots', '#2e3231', .77, .06), ('Knee', '#515d5c', .81, .05)])
    links = ((-.67, .128, -1.94), (.67, .128, -1.94))
    body = fp.node('Body', suspended_pilot(m, links))
    fp.node('Chute', parachute(3.5, links, m, samples=3), parent=body)
    fp.finish('rescue_chute')


if __name__ == '__main__':
    ring_gate()
    router_gate()
    pickup_repair()
    pickup_ammo()
    pickup_card()
    supply_crate()
    rescue_chute()
