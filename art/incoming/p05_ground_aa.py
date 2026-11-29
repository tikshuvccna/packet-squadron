"""Ground AA enemies for Packet Squadron. Blender 5.2."""
import math
import os
import sys

from mathutils import Euler, Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


ALONG_X = (0, math.pi / 2, 0)
ALONG_Y = (-math.pi / 2, 0, 0)
AXLES = (-3.98, -2.06, -.14, 2.58)


def materials():
    for name, color, rough, metal, emit in [
        ('Paint', '#43434b', .52, .42, 0),
        ('Paint2', '#625452', .59, .33, 0),
        ('Edge', '#77747a', .44, .65, 0),
        ('Metal', '#34323b', .44, .78, 0),
        ('Recess', '#211c29', .67, .27, 0),
        ('Rubber', '#222127', .86, .03, 0),
        ('Lens', '#54306f', .29, .42, 0),
        ('GlowPurple', '#d581ff', .30, .18, 1.8),
        ('Burnt', '#322827', .88, .24, 0),
    ]:
        fp.mat(name, color, rough, metal, emit)


def shell(builder, rings, bands, caps=(None, None)):
    """Join equal-sized profiles with flat facets and material changes at seams."""
    vertices = [[builder.bm.verts.new(point) for point in ring] for ring in rings]
    for a, b, material in zip(vertices, vertices[1:], bands):
        index = builder._mi(material)
        for k in range(len(a)):
            j = (k + 1) % len(a)
            face = builder.bm.faces.new((a[k], a[j], b[j], b[k]))
            face.material_index = index
    for ring, material in zip((vertices[0][::-1], vertices[-1]), caps):
        if material is not None:
            face = builder.bm.faces.new(ring)
            face.material_index = builder._mi(material)


def octagon(left, right, bottom, top, cut):
    return [(left + cut, bottom), (right - cut, bottom), (right, bottom + cut),
            (right, top - cut), (right - cut, top), (left + cut, top),
            (left, top - cut), (left, bottom + cut)]


def armor(builder, sections, bands, caps):
    """Longitudinal sections of the faceted armour, with clipped shoulders."""
    rings = [[(x, y, z) for x, z in reversed(octagon(-w, w, low, high, cut))]
             for y, w, low, high, cut in sections]
    shell(builder, rings, bands, caps)


def radial(builder, profile, bands, loc, rot, sides, caps=(None, None)):
    rotation = Euler(rot, 'XYZ').to_matrix()
    origin = Vector(loc)
    rings = [[origin + rotation @ Vector((radius * math.cos(math.tau * i / sides),
                                          radius * math.sin(math.tau * i / sides), d))
              for i in range(sides)] for radius, d in profile]
    shell(builder, rings, bands, caps)


def posed(builder, pivot, angle):
    pivot = Vector(pivot)
    rotation = (angle, 0, 0)
    matrix = Euler(rotation, 'XYZ').to_matrix()
    return fp.Builder().add(builder, offset=pivot - matrix @ pivot, rot=rotation)


def mount_pitch(parent, local_mesh, pivot, angle, exits):
    # Bake the display elevation into the mesh and sockets. The hinge remains local X.
    pivot = Vector(pivot)
    pitch = fp.node('Pitch', posed(local_mesh, pivot, angle),
                    pivot=pivot, axis=(1, 0, 0), parent=parent)
    rotation = Euler((angle, 0, 0), 'XYZ').to_matrix()
    for i, point in enumerate(exits, 1):
        muzzle = fp.empty(f'Muzzle_{i}', pivot + rotation @ (Vector(point) - pivot), parent=pitch)
        muzzle.rotation_euler.x = angle


def plate(b, size, loc, material, bevel=.035, rot=(0, 0, 0)):
    b.box(size, loc, material, rot=rot, bevel=bevel)


def optic(b, x, y, z, radius, sides=16):
    # The outer lip shades the violet rim. A broad convex core reads from above.
    radial(b, [(radius * 1.15, -.050), (radius * 1.15, .014),
               (radius * .96, .072), (radius * .83, .066),
               (radius * .75, .047), (radius * .48, .086)],
           ['Metal', 'Edge', 'Recess', 'Lens', 'GlowPurple'],
           (x, y, z), ALONG_Y, sides, ('Metal', 'GlowPurple'))


def turret_base():
    b = fp.Builder()
    radial(b, [(2.36, 0), (2.50, .13), (2.43, .26), (2.25, .29),
               (1.90, .91), (1.72, 1.04), (1.58, 1.04)],
           ['Metal', 'Paint2', 'Edge', 'Paint', 'Paint2', 'Metal'],
           (0, 0, 0), (0, 0, 0), 12, ('Metal', 'Paint'))
    radial(b, [(1.59, .99), (1.63, 1.06), (1.63, 1.15), (1.52, 1.18)],
           ['Metal', 'Recess', 'Edge'], (0, 0, 0), (0, 0, 0), 16, ('Metal', 'Metal'))
    for i in range(8):
        angle = math.tau * (i + .5) / 8
        a, c = math.sin(angle), math.cos(angle)
        # Separate cast ribs run from the foot flange up to the taper.
        rib = fp.Builder()
        rib.skin([[(-w, y, z), (w, y, z), (w, y + d, z), (-w, y + d, z)]
                  for w, y, z, d in [(.20, 2.08, .21, .30), (.12, 1.89, .57, .31),
                                     (.09, 1.72, .87, .18)]], 'Paint2', smooth=False)
        b.add(rib, rot=(0, 0, -angle))
        rib.bm.free()
        b.cylinder(.080, .075, (a * 2.29, c * 2.29, .289), 'Metal', segments=6, smooth=False)
    for i in range(4):
        angle = math.tau * i / 4
        trim = fp.Builder()
        plate(trim, (.80, .085, .21), (0, 2.039, .64), 'Metal', .025, rot=(.48, 0, 0))
        trim.prism(octagon(-.305, .305, -.027, .027, .012), .040, 'GlowPurple',
                   (0, 2.088, .66), rot=(math.pi / 2 + .48, 0, 0))
        b.add(trim, rot=(0, 0, angle))
        trim.bm.free()
    return b


def turret_head(pivot):
    b = fp.Builder()
    radial(b, [(1.43, 1.15), (1.52, 1.20), (1.52, 1.27), (1.35, 1.33)],
           ['Metal', 'Recess', 'Paint2'], (0, 0, 0), (0, 0, 0), 24, ('Metal', 'Metal'))
    armor(b, [(-1.40, .93, 1.29, 2.49, .21), (-1.10, 1.43, 1.25, 2.78, .33),
              (.56, 1.44, 1.25, 2.76, .33), (1.20, 1.14, 1.29, 2.08, .23),
              (1.40, .90, 1.45, 1.91, .17)],
          ['Paint2', 'Paint', 'Paint', 'Paint2'], ('Metal', 'Metal'))
    # Bolt-on yoke plates carry the hinge, with each drum inside its own wide rim.
    side = fp.Builder()
    side.prism([(-1.20, 1.58), (.82, 1.58), (1.05, 1.84), (.43, 2.77),
                (-.53, 2.90), (-1.23, 2.52)], .25, 'Paint2',
               (1.22, 0, 0), rot=(math.pi / 2, 0, math.pi / 2), bevel=.045)
    side.cylinder(.33, .45, (1.21, pivot[1], pivot[2]), 'Edge', ALONG_X, segments=16)
    side.cylinder(.22, .09, (1.45, pivot[1], pivot[2]), 'Metal', ALONG_X, segments=12)
    radial(side, [(.53, 1.36), (.69, 1.45), (.73, 1.57), (.73, 2.28),
                  (.68, 2.40), (.57, 2.46), (.45, 2.46), (.41, 2.43)],
           ['Metal', 'Paint2', 'Paint', 'Edge', 'Metal', 'Paint2', 'Edge'],
           (0, -.50, 2.03), ALONG_X, 16, ('Metal', 'Paint'))
    radial(side, [(.718, 1.80), (.747, 1.822), (.747, 1.898), (.718, 1.92)],
           ['Metal', 'Paint2', 'Metal'], (0, -.50, 2.03), ALONG_X, 16)
    plate(side, (.095, .33, .077), (2.450, -.50, 2.34), 'GlowPurple', .014)
    plate(side, (.42, .065, .062), (1.10, .92, 1.76), 'GlowPurple', .013)
    cable = [(1.28, -.99, 2.40), (1.54, -.92, 1.59), (1.77, -.70, 1.39),
             (1.81, -.43, 1.30), (1.84, -.17, 1.40), (1.86, .04, 1.64)]
    # One continuous swept conduit gives a clean outline at the bends.
    rings = []
    for i, point in enumerate(cable):
        tangent = (Vector(cable[min(i + 1, len(cable) - 1)])
                   - Vector(cable[max(i - 1, 0)])).normalized()
        u = tangent.cross(Vector((1, 0, 0))).normalized()
        v = tangent.cross(u)
        rings.append([Vector(point) + .062 * (u * math.cos(math.tau * k / 6)
                                              + v * math.sin(math.tau * k / 6))
                      for k in range(6)])
    side.skin(rings, 'Rubber', smooth=False)
    b.add(side)
    b.add(side, scale=(-1, 1, 1))
    side.bm.free()

    plate(b, (.56, .40, .28), (0, -.54, 2.84), 'Paint2', .054)
    plate(b, (1.06, .49, .51), (0, -.53, 3.10), 'Metal', .075)
    optic(b, 0, -.272, 3.11, .206)
    for x in (-.353, .353):
        optic(b, x, -.282, 3.11, .078, 6)

    b.beam((0, -1.11, 2.59), (0, -1.28, 3.39), .175, 'Metal', 8, radius2=.11)
    dish = Vector((0, -1.31, 3.49))
    tilt = (-.83, 0, 0)
    radial(b, [(.10, -.11), (.25, -.068), (.48, .022), (.635, .164),
               (.65, .205), (.610, .206), (.46, .068), (.24, -.017), (.065, -.035)],
           ['Metal', 'Paint2', 'Paint', 'Metal', 'Edge', 'Paint', 'Paint', 'Paint2'],
           dish, tilt, 16, ('Metal', 'Metal'))
    axis = Euler(tilt, 'XYZ').to_matrix() @ Vector((0, 0, 1))
    b.beam(dish - axis * .02, dish + axis * .46, .047, 'Metal', 8, radius2=.035)
    b.sphere(.083, dish + axis * .46, 'GlowPurple', segments=10, rings=5)
    return b


def turret_guns(pivot):
    b = fp.Builder()
    x0, y, z = pivot
    plate(b, (1.88, .72, .49), (x0, y, z), 'Metal', .080)
    b.cylinder(.166, 2.56, pivot, 'Metal', ALONG_X, segments=16)
    for x in (-.55, .55):
        armor_offset = fp.Builder()
        armor(armor_offset, [(-.66, .25, -.30, .22, .09), (-.42, .34, -.34, .33, .11),
                             (.73, .32, -.29, .28, .10), (1.19, .22, -.22, .18, .072)],
              ['Paint2', 'Paint', 'Paint2'], ('Metal', 'Metal'))
        b.add(armor_offset, offset=(x, y, z))
        armor_offset.bm.free()
        radial(b, [(.226, .89), (.235, 1.13), (.187, 1.24), (.136, 1.36),
                   (.108, 2.77), (.162, 2.79), (.162, 3.21), (.141, 3.29),
                   (.097, 3.29), (.090, 3.22), (.090, 2.98)],
               ['Metal', 'Edge', 'Paint2', 'Metal', 'Paint2', 'Metal', 'Edge',
                'Edge', 'Recess', 'Recess'],
               (x, y, z), ALONG_Y, 14, ('Metal', 'Recess'))
        for delta in (-.215, .215):
            b.beam((x + delta, y + .14, z - .19), (x + delta * .56, y + 1.33, z - .121),
                   .047, 'Edge', 8, radius2=.034)
    return b


def broken_plate(b, points, depth, loc, rot):
    b.prism(points, depth, 'Burnt', loc, rot=rot, bevel=.025)


def turret_wreck():
    b = fp.Builder()
    radial(b, [(2.36, 0), (2.50, .13), (2.42, .23), (2.11, .32), (1.81, .72), (1.50, .85)],
           ['Metal', 'Burnt', 'Burnt', 'Burnt', 'Paint2'], (0, 0, 0), (0, 0, 0),
           16, ('Burnt', 'Burnt'))
    collapsed = fp.Builder()
    armor(collapsed, [(-1.38, 1.08, -.31, .40, .21), (-.69, 1.44, -.37, .67, .24),
                      (.39, 1.16, -.40, .40, .22), (.96, .84, -.31, .15, .15)],
          ['Burnt', 'Paint2', 'Burnt'], ('Recess', 'Burnt'))
    b.add(collapsed, (.15, -.15, 1.02), (-.18, .27, -.18))
    collapsed.bm.free()
    for x, tip in [(-.64, (-1.05, 2.96, .49)), (.55, (1.25, 2.30, .26))]:
        elbow = (x * 1.17, 1.57, .84)
        b.beam((x, .20, 1.07), elbow, .16, 'Burnt', 12, radius2=.124)
        b.beam(elbow, tip, .107, 'Metal', 12, radius2=.086)
    for x, rot in [(-1.64, (.16, 1.34, .23)), (1.63, (.05, 1.85, -.34))]:
        b.lathe([(.46, -.39), (.66, -.27), (.67, .21), (.48, .37)], 'Burnt',
                (x, -.49, .86), rot, segments=14, smooth=False)
    broken_plate(b, [(-.49, -.35), (.59, -.20), (.41, .32), (.09, .23), (-.25, .50)],
                 .22, (.17, 1.31, .69), (.63, -.20, .40))
    b.beam((.33, -.71, 1.09), (-.13, -1.54, 1.47), .12, 'Burnt', 8)
    broken_plate(b, [(-.52, -.19), (-.30, -.50), (.22, -.47), (.55, -.15),
                     (.39, .14), (.08, .10), (-.16, .39), (-.45, .27)],
                 .10, (-.15, -1.56, 1.49), (.54, -.37, .41))
    return b


def aa_turret():
    fp.reset()
    materials()
    pivot = (0, .09, 2.53)
    base = fp.node('Base', turret_base())
    yaw = fp.node('Yaw', turret_head(pivot), pivot=(0, 0, 1.17), parent=base)
    mount_pitch(yaw, turret_guns(pivot), pivot, .16,
                [(x, pivot[1] + 3.30, pivot[2]) for x in (-.55, .55)])
    fp.node('Wreck', turret_wreck(), parent=base)
    fp.finish('aa_turret')


def road_wheel(wreck=False):
    b = fp.Builder()
    tire = 'Burnt' if wreck else 'Rubber'
    hub = 'Burnt' if wreck else 'Paint2'
    # Circumferential tread blocks are built into the skin, including the shoulder
    # grooves. The largest radius is .73, which puts the contact patch at z=0.
    profile = [(-.233, .50, 0), (-.252, .639, .013), (-.104, .724, .038),
               (.104, .724, -.038), (.252, .639, -.013), (.233, .50, 0)]
    rings = []
    for x, radius, stagger in profile:
        ring = []
        for i in range(20):
            angle = math.tau * i / 20 - math.pi / 2
            r = radius + (.006 if i % 2 == 0 and radius == .724 else 0)
            if i % 2 and stagger:
                r -= .035
            ring.append((x + (stagger if i % 2 else -stagger) * .70,
                         r * math.cos(angle), r * math.sin(angle)))
        rings.append(ring)
    shell(b, rings, [tire] * 5, (tire, tire))
    radial(b, [(.489, .230), (.461, .267), (.352, .280), (.245, .307)],
           ['Metal', hub, 'Edge'], (0, 0, 0), ALONG_X, 12, ('Metal', hub))
    if not wreck:
        for z in (-.386, .386):
            b.prism(octagon(-.023, .023, -.070, .070, .011), .031, 'GlowPurple',
                    (.280, 0, z), rot=ALONG_X)
    return b


def truck_base():
    b = fp.Builder()
    armor(b, [(-4.90, 1.08, .78, 1.50, .20), (-4.61, 1.39, .65, 1.69, .24),
              (-2.82, 1.39, .64, 1.73, .24), (1.40, 1.37, .63, 1.73, .23),
              (2.53, 1.44, .61, 1.94, .24), (3.18, 1.41, .60, 1.97, .24),
              (4.32, 1.22, .65, 1.61, .21), (4.94, .88, .79, 1.27, .16)],
          ['Paint2', 'Paint', 'Paint', 'Paint2', 'Paint', 'Paint', 'Paint2'], ('Metal', 'Metal'))
    b.box((1.74, 7.96, .43), (0, -.25, .79), 'Metal', bevel=.092)
    wheel = road_wheel()
    for y in AXLES:
        b.cylinder(.128, 2.45, (0, y, .73), 'Metal', ALONG_X, segments=10)
        for sign in (-1, 1):
            b.add(wheel, offset=(sign * 1.29, y, .73), scale=(sign, 1, 1))
    wheel.bm.free()

    side = fp.Builder()
    armor(side, [(-4.82, .11, 1.27, 1.59, .06), (-4.55, .17, 1.34, 1.73, .09),
                 (.84, .17, 1.36, 1.76, .09), (1.38, .13, 1.44, 1.76, .065)],
          ['Paint2', 'Paint', 'Paint2'], ('Metal', 'Metal'))
    b.add(side, offset=(1.38, 0, 0))
    b.add(side, offset=(-1.38, 0, 0))
    side.bm.free()
    side = fp.Builder()
    for y, length in [(-3.56, 1.33), (-1.42, 1.42), (.50, 1.04)]:
        plate(side, (.093, length, .16), (1.52, y, 1.54), 'Metal', .033)
        plate(side, (.034, length * .76, .051), (1.566, y, 1.55), 'GlowPurple', .011)
    # A single armoured shoulder sweeps outward above each front tire.
    side.skin([[(x - w, y, low), (x + w, y, low), (x + w, y, high), (x - w, y, high)]
               for y, x, w, low, high in [(1.24, 1.31, .14, 1.39, 1.63),
                                            (2.05, 1.36, .24, 1.52, 1.91),
                                            (2.83, 1.38, .22, 1.54, 1.88),
                                            (3.50, 1.35, .175, 1.41, 1.69),
                                            (4.16, 1.16, .15, .81, 1.53),
                                            (4.70, 1.05, .047, .58, 1.19)]],
              'Paint2', smooth=False)
    plate(side, (.052, .77, .067), (1.606, 2.48, 1.75), 'GlowPurple', .014,
          rot=(0, 0, .015))
    side.fin([(1.71, 3.93, 1.43, .12), (1.97, 3.75, .91, .14),
              (2.16, 3.46, .62, .12), (2.28, 3.12, .32, .10),
              (2.30, 2.92, .11, .11)], 'Paint', x=.71, cant=.28, n=5)
    b.add(side)
    b.add(side, scale=(-1, 1, 1))
    side.bm.free()
    plate(b, (1.21, .36, .49), (0, 4.80, 1.14), 'Recess', .077)
    optic(b, 0, 4.988, 1.18, .225)
    for x in (-.394, .394):
        optic(b, x, 4.984, 1.18, .098, 8)
    plate(b, (1.44, .52, .17), (0, 4.60, .82), 'Metal', .047)
    plate(b, (1.29, .14, .16), (0, -4.88, 1.20), 'Metal', .035)
    for x in (-.47, .47):
        plate(b, (.39, .035, .063), (x, -4.946, 1.21), 'GlowPurple', .014)
    return b


def launcher_mount(pivot):
    b = fp.Builder()
    _, y, z = pivot
    radial(b, [(1.02, 1.63), (1.14, 1.72), (1.14, 1.82), (.98, 1.89)],
           ['Metal', 'Edge', 'Paint2'], (0, y, 0), (0, 0, 0), 16, ('Metal', 'Metal'))
    for x in (-.86, .86):
        plate(b, (.35, 1.39, .43), (x, y + .09, 1.91), 'Paint2', .065)
        b.cylinder(.225, .25, (x, y, z), 'Edge', ALONG_X, segments=12)
        b.cylinder(.135, .08, (x + math.copysign(.15, x), y, z), 'Metal',
                   ALONG_X, segments=10)
    return b


def launch_cell(b, x, y, z):
    # Rectangular tile perimeter, circular throat, recessed violet ring.
    # The four tiles share the front plane and meet edge-to-edge.
    boundary = [(.608, .193), (.608, .371), (.304, .371), (0, .371),
                (-.304, .371), (-.608, .371), (-.608, .193), (-.608, 0),
                (-.608, -.193), (-.608, -.371), (-.304, -.371), (0, -.371),
                (.304, -.371), (.608, -.371), (.608, -.193), (.608, 0)]
    boundary.reverse()
    angles = [math.atan2(v, u) for u, v in boundary]
    rings = [[(x + u, y, z + v) for u, v in boundary]]
    for radius, depth in [(.336, .017), (.317, .048), (.280, .050),
                          (.263, .006), (.249, -.24), (.238, -.38),
                          (.178, -.39)]:
        rings.append([(x + radius * math.cos(a), y + depth, z + radius * math.sin(a))
                      for a in angles])
    shell(b, rings, ['Paint2', 'Metal', 'Edge', 'Recess', 'Lens', 'Lens', 'GlowPurple'],
          (None, 'Recess'))


def launcher(pivot):
    local = fp.Builder()
    armor(local, [(-.64, 1.09, .03, .99, .15), (-.47, 1.28, -.20, 1.10, .13),
                  (.04, 1.31, -.47, 1.11, .12), (2.99, 1.31, -.47, 1.11, .12),
                  (3.24, 1.26, -.44, 1.08, .10)],
          ['Metal', 'Paint2', 'Paint', 'Paint2'], ('Metal', None))
    rings = [[(x, y, z) for x, z in reversed(octagon(-w, w, low, high, cut))]
             for y, w, low, high, cut in [(3.24, 1.26, -.44, 1.08, .10),
                                           (3.24, 1.19, -.408, 1.048, .013),
                                           (3.206, 1.19, -.408, 1.048, .013)]]
    shell(local, rings, ['Metal', 'Recess'])
    for x in (-.608, .608):
        for z in (-.051, .691):
            launch_cell(local, x, 3.206, z)
    for s in (-1, 1):
        x = s * 1.31
        plate(local, (.12, 2.59, .31), (x, 1.50, .62), 'Paint2', .048)
        plate(local, (.052, 1.41, .067), (s * 1.378, 1.47, .62), 'GlowPurple', .014)
        plate(local, (.069, .66, .066), (s * .74, -.36, 1.103), 'Lens',
              .012, rot=(0, 0, math.pi / 2))
    # Concentric supports run back to the hinge axis so they maintain contact
    # with Yaw as the rack elevates.
    for x in (-.78, .78):
        local.beam((x, 0, 0), (x, .54, -.40), .123, 'Metal', 10)
        local.beam((x, .49, -.37), (x, 1.09, -.38), .074, 'Edge', 10)
    b = fp.Builder().add(local, offset=pivot)
    local.bm.free()
    return b, [(x, pivot[1] + 3.261, pivot[2] + .691) for x in (-.608, .608)]


def truck_wreck():
    b = fp.Builder()
    hull = fp.Builder()
    armor(hull, [(-4.86, .96, .64, 1.34, .19), (-4.42, 1.29, .58, 1.53, .24),
                 (-.70, 1.27, .47, 1.28, .24), (1.78, 1.24, .49, 1.32, .21),
                 (3.73, 1.19, .47, 1.20, .22), (4.80, .77, .62, .98, .15)],
          ['Burnt', 'Burnt', 'Paint2', 'Burnt', 'Burnt'], ('Recess', 'Metal'))
    b.add(hull, rot=(0, .06, -.025))
    hull.bm.free()
    wheel = road_wheel(wreck=True)
    for i, y in enumerate(AXLES):
        for s in (-1, 1):
            tilt = 0 if i < 2 else s * (.11 if i == 2 else -.26)
            b.add(wheel, offset=(s * (1.16 + .06 * i), y, .58 if i < 2 else .61),
                  rot=(0, tilt, s * .035 * i), scale=(s, .91, .82))
    wheel.bm.free()
    rack = fp.Builder()
    armor(rack, [(-.60, 1.08, -.46, .91, .16), (-.16, 1.24, -.48, 1.06, .13),
                 (2.11, 1.15, -.50, .83, .22), (3.26, .97, -.43, .69, .20)],
          ['Burnt', 'Burnt', 'Paint2'], ('Metal', None))
    for x, z in [(-.52, -.10), (.48, -.05), (-.49, .49), (.43, .43)]:
        radial(rack, [(.29, 3.02), (.275, 3.28), (.225, 3.32), (.198, 3.20),
                      (.174, 2.94)], ['Burnt', 'Metal', 'Burnt', 'Recess'],
               (x, 0, z), ALONG_Y, 12, ('Burnt', 'Recess'))
    b.add(rack, offset=(.03, -3.20, 1.60), rot=(-.08, .32, -.19))
    rack.bm.free()
    broken_plate(b, [(-.70, -.56), (.46, -.46), (.71, .24), (.30, .18), (-.18, .59),
                     (-.49, .32)], .16, (.41, 3.02, 1.12), (.42, -.32, -.22))
    b.beam((-.56, -1.08, 1.08), (-1.12, -.11, .68), .079, 'Burnt', 8)
    return b


def sam_truck():
    fp.reset()
    materials()
    pivot = (0, -3.19, 2.30)
    angle = .35
    base = fp.node('Base', truck_base())
    yaw = fp.node('Yaw', launcher_mount(pivot), pivot=(0, pivot[1], 1.68), parent=base)
    rack, exits = launcher(pivot)
    mount_pitch(yaw, rack, pivot, angle, exits)
    fp.node('Wreck', truck_wreck(), parent=base)
    fp.finish('sam_truck')


if __name__ == '__main__':
    aa_turret()
    sam_truck()
