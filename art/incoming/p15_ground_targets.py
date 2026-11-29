"""Five unmanned ground targets for Packet Squadron, built in metres for Blender."""
import math
import os
import sys

from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def materials():
    return {
        'armor': fp.mat('Graphite', '#343841', .42, .59),
        'edge': fp.mat('Gunmetal', '#626671', .39, .70),
        'rust': fp.mat('OxidizedSteel', '#665049', .68, .40),
        'black': fp.mat('Recess', '#15161d', .57, .34),
        'base': fp.mat('BasaltConcrete', '#48464a', .88, .08),
        'glow': fp.mat('GlowPurple', '#a03cff', .30, .25, 4.0),
        'bright': fp.mat('GlowPurpleHot', '#dfa4ff', .25, .15, 5.0),
        'burnt': fp.mat('Burnt', '#21191a', .90, .21),
    }


def footprint(z, half_x, half_y, cut):
    return [(half_x-cut, half_y, z), (-half_x+cut, half_y, z),
            (-half_x, half_y-cut, z), (-half_x, -half_y+cut, z),
            (-half_x+cut, -half_y, z), (half_x-cut, -half_y, z),
            (half_x, -half_y+cut, z), (half_x, half_y-cut, z)]


def slab(b, width, length, height, m, cut=.65):
    b.skin([footprint(0, width/2-.12, length/2-.12, cut),
            footprint(.12, width/2, length/2, cut),
            footprint(height-.12, width/2, length/2, cut),
            footprint(height, width/2-.16, length/2-.16, cut)], m, smooth=False)


def strut(b, start, end, width, depth, mat, bevel=0):
    a, c = Vector(start), Vector(end)
    delta = c - a
    rotation = delta.to_track_quat('Z', 'Y').to_euler()
    b.box((width, depth, delta.length), (a+c)/2, mat, rot=rotation, bevel=bevel)


def collar(b, centre, radius, height, mat, n=24, thickness=.18):
    x, y, z = centre
    profile = [(radius-thickness, -height/2), (radius-.06, -height/2),
               (radius, -height*.29), (radius, height*.29),
               (radius-.06, height/2), (radius-thickness, height/2)]
    rings = [[(x+r*math.cos(math.tau*k/n), y+r*math.sin(math.tau*k/n), z+h)
              for k in range(n)] for r, h in profile]
    b.skin(rings + rings[:1], mat, caps=False)


def louvres(b, x, y, z, width, height, angle, count, m):
    """A recessed bank, with the local outer face along +Y."""
    def place(depth, dz=0):
        return (x-depth*math.sin(angle), y+depth*math.cos(angle), z+dz)

    b.box((width, .43, height), place(0), m['edge'], rot=(0, 0, angle), bevel=.15)
    b.box((width-.36, .14, height-.34), place(.22), m['black'], rot=(0, 0, angle))
    pitch = (height-.40) / count
    for i in range(count):
        b.box((width-.50, .30, pitch*.47), place(.32, (i-(count-1)/2)*pitch),
              m['armor'], rot=(.34, 0, angle))


def export_target(name, body, wreck, collision, moving=()):
    root = fp.node('Body', body)
    for node_name, geometry, pivot in moving:
        fp.node(node_name, geometry, pivot=pivot, parent=root)
    fp.node('Wreck', wreck)
    fp.collision_box(1, collision[0], collision[1], parent=root)
    fp.finish(name)


def jammer_tower():
    fp.reset()
    m = materials()
    b, emitter, wreck = fp.Builder(), fp.Builder(), fp.Builder()
    slab(b, 10, 10, .56, m['base'])
    levels = [(1.20, 3.76), (6.10, 3.33), (11.45, 2.80), (16.85, 2.28),
              (22.28, 1.81), (27.85, 1.47), (30.18, 1.41)]
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    for sx, sy in corners:
        b.box((1.84, 1.84, .81), (sx*3.76, sy*3.76, .91), m['base'], bevel=.12)
        b.box((1.18, 1.18, .28), (sx*3.76, sy*3.76, 1.35), m['rust'], bevel=.064)
        for dx in (-.40, .40):
            for dy in (-.40, .40):
                b.cylinder(.095, .13, (sx*3.76+dx, sy*3.76+dy, 1.52), m['edge'], segments=6)
    for bay, ((base_z, lower), (top_z, upper)) in enumerate(zip(levels, levels[1:])):
        for i, (sx, sy) in enumerate(corners):
            tx, ty = corners[(i+1) % 4]
            end_i = (sx*upper, sy*upper, top_z)
            end_j = (tx*upper, ty*upper, top_z)
            start_i = (sx*lower, sy*lower, base_z)
            start_j = (tx*lower, ty*lower, base_z)
            strut(b, start_i, end_i, .59-bay*.047, .59-bay*.047, m['armor'], .035)
            strut(b, end_i, end_j, .28, .33, m['edge'])
            if bay < 5:
                low, high = (start_i, end_j) if bay % 2 == 0 else (start_j, end_i)
                strut(b, low, high, .28, .26, m['rust'])
                centre = (Vector(low)+Vector(high))/2
                other_low, other_high = (start_j, end_i) if bay % 2 == 0 else (start_i, end_j)
                strut(b, other_low, centre, .20, .21, m['armor'])
                strut(b, centre, other_high, .20, .21, m['armor'])
            if bay % 2 == 0:
                b.box((.68-bay*.038, .68-bay*.038, .33), end_i, m['edge'])
    b.box((3.15, 2.64, 2.41), (0, .21, 1.71), m['armor'], bevel=.19)
    louvres(b, 0, 1.53, 1.86, 2.64, 1.19, 0, 5, m)
    for x in (-.43, .43):
        b.beam((x, 0, 2.83), (x, 0, 30.05), .14, m['black'], 8)
    for z, half in levels[1:-1]:
        for s in (-1, 1):
            strut(b, (s*half, -half, z+.12), (0, 0, z+.12), .21, .22, m['armor'])
        b.box((1.21, .57, .37), (0, 0, z+.12), m['edge'], bevel=.06)
    for z in (9.0, 16.0, 23.0):
        b.cylinder(.56, 3.8, (0, 0, z), m['black'], segments=12)
        b.cylinder(.59, 3.30, (0, 0, z), m['glow'], segments=12)
    b.lathe([(2.23, 29.99), (2.82, 30.28), (2.82, 30.63),
             (2.57, 30.83), (1.38, 30.90), (1.38, 31.36)], m['armor'], segments=24)
    emitter.lathe([(1.25, 31.32), (1.31, 31.68), (1.83, 31.93), (1.87, 34.11),
                   (1.47, 34.37), (.82, 34.46), (.69, 34.80)], m['black'], segments=32)
    collar(emitter, (0, 0, 32.17), 2.36, .31, m['edge'], 20, .62)
    collar(emitter, (0, 0, 33.99), 2.67, .30, m['edge'], 20, .89)
    collar(emitter, (0, 0, 33.45), 2.47, .30, m['bright'], 20, .68)
    collar(emitter, (0, 0, 32.82), 2.42, .27, m['glow'], 20, .65)
    for i in range(6):
        a = math.tau*i/6
        c, s = math.cos(a), math.sin(a)
        strut(emitter, (2.14*c, 2.14*s, 32.08), (2.48*c, 2.48*s, 34.15),
              .40, .37, m['armor'], .07)
        emitter.box((.12, .31, .87), (2.43*c, 2.43*s, 34.29), m['rust'],
                    rot=(0, -.17, a))
    emitter.cylinder(.55, .26, (0, 0, 34.85), m['glow'], segments=24)

    slab(wreck, 10, 10, .56, m['base'])
    for i, (sx, sy) in enumerate(corners):
        x, y = sx*3.76, sy*3.76
        wreck.box((1.84, 1.84, .81), (x, y, .91), m['base'], bevel=.12)
        p = (x+.55, y-.30, 3.1+i*.68)
        q = (x-sx*1.72, y-sy*1.15, 3.35+i*.59)
        strut(wreck, (x, y, 1.2), p, .55, .55, m['burnt'], .05)
        strut(wreck, p, q, .54, .48, m['burnt'], .05)
        strut(wreck, p, (-.4+i*.37, .3, 1.04), .26, .30, m['rust'])
    for i in range(3):
        x, y = -3+i*1.15, -.75+i*.81
        low = (x, y, .28)
        kink = (x+2.6, y+.68, 1.0+i*.46)
        strut(wreck, low, kink, .34, .41, m['burnt'], .05)
        strut(wreck, kink, (x+4.75, y-.84, 1.65), .34, .41, m['burnt'], .05)
    wreck.lathe([(1.44, -.51), (2.16, -.32), (2.35, .17), (1.85, .64)], m['burnt'],
                loc=(2.75, -.4, 1.28), rot=(.18, .31, .2), segments=18)
    export_target('jammer_tower', b, wreck, ((8.3, 8.3, 34.98), (0, 0, 17.49)),
                  [('Emitter', emitter, (0, 0, 31.34))])


def radar_rings(b, profile, point, mat, segments=48, tube=False):
    rings = [[point(r, math.tau*i/segments, axis) for i in range(segments)]
             for r, axis in profile]
    b.skin(rings + rings[:1] if tube else rings, mat, caps=not tube)


def radar_station():
    fp.reset()
    m = materials()
    b, dish, wreck = fp.Builder(), fp.Builder(), fp.Builder()
    slab(b, 14, 14, .64, m['base'], 1.05)
    b.skin([footprint(.52, 4.54, 4.71, .94), footprint(.92, 4.40, 4.57, .94),
            footprint(3.15, 3.93, 4.28, 1.0), footprint(3.63, 3.16, 3.54, .78)],
           m['armor'], smooth=False)
    b.box((1.90, .34, 2.23), (0, 4.51, 1.81), m['black'], bevel=.12)
    b.box((1.58, .18, 1.99), (0, 4.69, 1.81), m['rust'], bevel=.08)
    b.box((.10, .12, 1.65), (.43, 4.80, 1.81), m['edge'], bevel=.02)
    for s in (-1, 1):
        louvres(b, s*2.53, 4.41, 1.86, 1.79, 1.32, 0, 5, m)
        louvres(b, s*4.22, -.53, 1.80, 3.92, 1.55, -s*math.pi/2, 6, m)
        b.box((1.17, 1.13, .47), (s*4.77, 4.69, .85), m['black'], bevel=.09)
        b.box((.88, .71, .19), (s*4.77, 4.69, 1.11), m['glow'], bevel=.06)
    b.lathe([(2.36, 3.50), (2.28, 3.85), (1.94, 4.16), (1.49, 4.22),
             (1.46, 5.52), (1.72, 5.86), (1.72, 6.19)], m['edge'], segments=28)
    collar(b, (0, 0, 4.79), 1.60, .30, m['glow'], 24)
    b.lathe([(1.48, 6.12), (1.29, 6.70), (1.22, 7.27), (.88, 8.58),
             (.88, 9.52), (.62, 9.86)], m['armor'], segments=20)
    for s in (-1, 1):
        strut(b, (s*1.12, -.46, 6.25), (s*.63, -.63, 9.54), .49, .83, m['rust'], .09)

    pivot = Vector((0, -.68, 9.82))
    inclination = math.radians(24)
    normal = Vector((0, math.cos(inclination), math.sin(inclination)))
    vertical = Vector((0, -math.sin(inclination), math.cos(inclination)))
    horizontal = Vector((1, 0, 0))

    def point(r, a, d):
        return pivot + horizontal*(r*math.cos(a)) + vertical*(r*math.sin(a)) + normal*d

    def curve(r):
        return .0505*r*r

    # Two sides of the reflector shell, connected through its rolled perimeter.
    radii = (.28, 1.55, 3.05, 4.42, 5.45, 6.05)
    profile = [(r, curve(r)-.21) for r in radii]
    profile += [(6.21, curve(6.05)-.10), (6.23, curve(6.05)+.06)]
    profile += [(r, curve(r)) for r in reversed(radii)]
    radar_rings(dish, profile, point, m['armor'])
    rim = curve(6.05)
    radar_rings(dish, [(6.13, rim-.15), (6.26, rim-.12), (6.29, rim+.055),
                       (6.23, rim+.14), (6.11, rim+.12)], point, m['edge'], tube=True)
    radar_rings(dish, [(5.74, curve(5.74)-.038), (5.99, curve(5.99)-.036),
                       (6.00, curve(5.99)+.070), (5.74, curve(5.74)+.066)],
                point, m['glow'], tube=True)
    dish.beam(point(0, 0, -.84), point(0, 0, .54), .74, m['edge'], 20)
    for i in range(10):
        a = math.tau*i/10
        for r0, r1 in zip((.61, 2.46, 4.30), (2.46, 4.30, 6.10)):
            start = point(r0, a, curve(r0)-.27)
            end = point(r1, a, curve(r1)-.27)
            strut(dish, start, end, .23, .25, m['rust'])
        if i % 2 == 0:
            dish.box((.25, .30, .25), point(5.91, a, curve(5.91)+.084), m['black'], bevel=.025)
    feed = point(0, 0, 4.79)
    for i in range(3):
        a = math.tau*i/3 + math.pi/2
        root = point(4.92, a, curve(4.92)+.04)
        dish.beam(root, feed, .115, m['edge'], 8)
        dish.beam(root-normal*.09, root+normal*.18, .24, m['black'], 10)
    dish.beam(feed-normal*.52, feed+normal*.67, .48, m['black'], 18)
    dish.beam(feed-normal*.22, feed+normal*.26, .54, m['glow'], 20)
    dish.beam(feed+normal*.61, feed+normal*.75, .32, m['bright'], 16)

    slab(wreck, 14, 14, .64, m['base'], 1.05)
    wreck.skin([footprint(.53, 4.55, 4.72, .94), footprint(.97, 4.40, 4.57, .94),
                [(x+.37, y-.08, z) for (x, y, _), z in
                 zip(footprint(0, 3.6, 3.87, 1), (2.6, 2.1, 3.3, 3.8, 3.6, 3.1, 2.8, 2.9))]],
               m['burnt'], smooth=False)
    strut(wreck, (1.1, -.31, 2.81), (2.5, -1.54, 4.45), 1.37, 1.23, m['burnt'], .15)
    # Flattened and torn reflector resting across the collapsed plinth and yoke.
    def torn_point(r, a, d):
        kink = .30*math.sin(3*a) + .23*math.cos(5*a)
        return (1.4+r*.96*math.cos(a), -1.0+r*.91*math.sin(a),
                2.87+.37*r*math.cos(a)+d+kink*r/5.1)

    radar_rings(wreck, [(.28, -.25), (2.25, -.23), (4.02, -.15), (4.9, .05),
                        (5.0, .18), (4.02, .14), (2.25, .02), (.28, -.03)],
                torn_point, m['burnt'], 25)
    for i in range(5):
        a = math.tau*i/5
        strut(wreck, torn_point(.45, a, -.29), torn_point(4.5, a, -.15), .16, .24, m['rust'])
    strut(wreck, (-3.65, 1.7, .62), (-2.95, .96, 1.36), .37, .75, m['burnt'], .06)
    export_target('radar_station', b, wreck, ((13.1, 12.7, 16.2), (0, -.25, 8.1)),
                  [('Dish', dish, pivot)])


# Stations around the hangar cross-section, from outer left foot, over the roof,
# then around the inside of the clear doorway. This profile leaves the bay open.
HANGAR_SECTION = [(-17.4, .66), (-17.4, 8.98), (-15.23, 12.35), (-8.70, 14.42),
                  (8.70, 14.42), (15.23, 12.35), (17.4, 8.98), (17.4, .66),
                  (12.1, .66), (12.1, 8.61), (9.62, 11.18), (-9.62, 11.18),
                  (-12.1, 8.61), (-12.1, .66)]


def drone_factory():
    fp.reset()
    m = materials()
    b, door, wreck = fp.Builder(), fp.Builder(), fp.Builder()
    slab(b, 40, 60, .75, m['base'], 2.45)
    b.skin([[(x, y, z) for x, z in HANGAR_SECTION] for y in (-25.7, 15.5)],
           m['armor'], smooth=False)
    # Chamfer each portal face and let the frame project around the opening.
    for stations in ((13.9, 15.65, 17.3, 17.78), (-25.95, -25.62, -24.4)):
        rings = []
        for i, y in enumerate(stations):
            lip = (i in (1, 2))
            rings.append([(x*(1.036 if j < 8 else .962) if lip else x,
                           y, z*(1.038 if j < 8 else .968) if lip else z)
                          for j, (x, z) in enumerate(HANGAR_SECTION)])
        # End rings stay just inside the main shell unless exposed as face bevels.
        for i, ring in enumerate(rings):
            if i not in (1, 2):
                rings[i] = [(x*(.997 if j < 8 else 1.003), y,
                             z*(.996 if j < 8 else 1.004))
                            for j, (x, y, z) in enumerate(ring)]
        b.skin(rings, m['edge'], smooth=False)
    b.box((25.6, 1.4, 10.6), (0, -25.35, 5.89), m['black'], bevel=.25)
    louvres(b, 0, -26.04, 7.25, 14.6, 1.52, math.pi, 6, m)
    for s in (-1, 1):
        # Heavy ribs rake towards the roof and wrap over the side haunch.
        for y in (-19.8, -11.75, -3.7, 4.35, 12.4):
            b.box((.74, .80, 8.69), (s*17.38, y, 5.07), m['rust'], bevel=.11)
            strut(b, (s*17.43, y, 8.82), (s*15.29, y, 12.35), .68, .80, m['rust'], .10)
            strut(b, (s*15.52, y, 12.28), (s*8.48, y, 14.50), .60, .80, m['rust'], .09)
        for y in (-15.75, -7.65, .40, 8.50):
            louvres(b, s*17.38, y, 5.02, 5.86, 3.36, -s*math.pi/2, 7, m)
            b.box((.19, 4.55, .26), (s*17.46, y, 7.47), m['glow'], bevel=.055)
        for y in (-19, -6, 7):
            b.box((4.35, 7.08, .80), (s*5.67, y, 14.73), m['black'], bevel=.22)
            for j in range(8):
                b.box((3.87, .55, .26), (s*5.67, y+(j-3.5)*.77, 15.13),
                      m['edge'], rot=(.24, 0, 0))
        b.box((3.10, 4.13, 1.65), (s*2.09, -20.85, 15.16), m['armor'], bevel=.22)
        b.box((2.14, 2.91, .15), (s*2.09, -20.85, 16.01), m['black'], bevel=.06)
        b.box((1.65, .45, 7.72), (s*13.94, 17.87, 5.25), m['black'], bevel=.16)
        b.box((.72, .25, 6.66), (s*13.94, 18.08, 5.25), m['glow'], bevel=.08)
        louvres(b, s*15.27, -25.87, 4.7, 2.83, 3.28, math.pi, 7, m)
        # Low rail bed, projecting rails and intermittent powered guide strips.
        b.box((2.17, 36.76, .35), (s*5.97, 10.3, .85), m['black'], bevel=.105)
        for dx in (-.68, .68):
            x = s*5.97+dx
            b.box((.29, 36.28, .41), (x, 10.34, 1.03), m['edge'], bevel=.063)
            for y in (20.1, 22.2, 24.3, 26.4):
                b.box((.14, 1.5, .065), (x, y, 1.25), m['bright'], bevel=.018)
        b.box((.39, 8.2, .17), (s*5.97, 21.6, 1.06), m['glow'], bevel=.043)
        for y in (19, 24, 28.1):
            b.box((1.05, 1.09, .51), (s*10.3, y, .95), m['rust'], bevel=.095)
            b.box((.73, .79, .12), (s*10.3, y, 1.23), m['glow'], bevel=.028)
        b.box((5.06, 6.9, .65), (s*15.46, 22.42, 1.01), m['base'], bevel=.18)
        b.box((3.95, 5.55, 1.60), (s*15.46, 22.42, 2.02), m['armor'], bevel=.23)
        louvres(b, s*15.46, 25.14, 2.04, 2.83, 1.27, 0, 5, m)
        b.box((2.31, 3.77, .27), (s*15.46, 22.42, 2.87), m['rust'], bevel=.09)
        b.box((.46, 2.82, .14), (s*15.46, 22.42, 3.03), m['glow'], bevel=.045)

    # The shutter translates in its guides at the +Y opening.
    for s in (-1, 1):
        b.box((.81, .89, 9.46), (s*11.75, 16.5, 5.48), m['black'], bevel=.10)
    b.box((22.91, 1.38, 1.13), (0, 16.47, 10.04), m['black'], bevel=.12)
    for i in range(8):
        z = 2.92+i*.84
        door.box((22.66, .66, .83), (0, 16.46, z), m['armor'], bevel=.095)
        door.box((22.39, .21, .13), (0, 16.80, z-.26), m['edge'], bevel=.024)
    door.box((22.57, .72, .44), (0, 16.45, 2.44), m['rust'], bevel=.085)
    for x in (-7.12, 7.12):
        door.box((.37, .33, 7.47), (x, 16.10, 5.92), m['black'], bevel=.05)
        door.box((2.93, .22, .29), (x, 16.84, 5.46), m['glow'], bevel=.055)

    slab(wreck, 40, 60, .75, m['base'], 2.45)
    sections = []
    for y, lean, drop in ((-25.7, 0, 0), (-10, .9, .8), (2.2, 2.2, 4.8), (4.8, 2.9, 6.4)):
        sections.append([(x+lean*(z/14.42), y+(.075*x if y > -15 else 0),
                          .66+(z-.66)*(1-(drop+.055*(x+17.4))/15))
                         for x, z in HANGAR_SECTION])
    wreck.skin(sections, m['burnt'], smooth=False)
    for s in (-1, 1):
        wreck.box((2.17, 34.6, .34), (s*5.97, 10.7, .88), m['burnt'], bevel=.10)
        for i, ang in enumerate((.42, -.35, .65)):
            x, y = s*(8.0+i*2.9), 17.0-i*5.7
            wreck.box((5.0, 6.9, .61), (x, y, .98), m['burnt'], rot=(0, 0, ang*s), bevel=.18)
            strut(wreck, (x, y-2.45, 1.10), (x+s*2.9, y+2.05, 2.3+i*.8),
                  .46, .81, m['rust'], .06)
    strut(wreck, (-14.1, 4.3, 1.0), (-11.3, 9.1, 4.3), 1.20, 2.06, m['burnt'], .19)
    strut(wreck, (-11.3, 9.1, 4.3), (-4.2, 14.72, 1.5), 1.20, 2.06, m['burnt'], .19)
    strut(wreck, (15.8, 5.1, 2.5), (13.1, 18.25, .95), .68, .91, m['rust'], .08)
    for i in range(5):
        wreck.box((10.4, .66, .80), (1.55+i*.26, 18.7+i*.58, 1.19+i*.14),
                  m['burnt'], rot=(.09, .065, -.17+i*.06), bevel=.065)
    export_target('drone_factory', b, wreck, ((36, 45, 16.1), (0, -4, 8.05)),
                  [('Door', door, (0, 16.46, 2.22))])


def pipe(b, points, radius, mat, n=8):
    path = [Vector(p) for p in points]
    tangents = [(end-start).normalized() for start, end in zip(path, path[1:])]
    normals = [tangents[0]]
    normals += [(a+c).normalized() for a, c in zip(tangents, tangents[1:])]
    normals.append(tangents[-1])
    rings = []
    for p, axis in zip(path, normals):
        u = Vector((0, 1, 0))  # All bends are in planes parallel to XZ.
        v = axis.cross(u)
        rings.append([p+radius*(u*math.cos(math.tau*i/n)+v*math.sin(math.tau*i/n))
                      for i in range(n)])
    b.skin(rings, mat)


def banded_shell(b, rings, bands, smooth):
    """Share vertices between material bands while keeping the end caps flat."""
    verts = [[b.bm.verts.new(p) for p in ring] for ring in rings]
    for a, c, mat in zip(verts, verts[1:], bands):
        index = b._mi(mat)
        for i in range(len(a)):
            j = (i+1) % len(a)
            face = b.bm.faces.new((a[i], a[j], c[j], c[i]))
            face.material_index = index
            face.smooth = smooth
    for ring, mat in ((list(reversed(verts[0])), bands[0]), (verts[-1], bands[-1])):
        b.bm.faces.new(ring).material_index = b._mi(mat)


def fuel_depot():
    fp.reset()
    m = materials()
    b, wreck = fp.Builder(), fp.Builder()
    for target, damaged in ((b, False), (wreck, True)):
        slab(target, 25, 20, .47, m['base'], .95)
        for s in (-1, 1):
            if damaged and s > 0:
                segments = ((-5.5, 6.9), (5.9, 4.7))
            else:
                segments = ((0, 16.8),)
            for y, length in segments:
                target.box((1.04, length, 2.02), (s*11.48, y, 1.41),
                           m['burnt' if damaged else 'base'], bevel=.15)
            for y in (-7.82, 7.82):
                target.box((1.53, 1.38, 2.53), (s*11.48, y, 1.65), m['base'], bevel=.14)
            target.box((8.58, .97, 1.95-.66*(s > 0 and damaged)),
                       (s*7.19, 8.56, 1.37-.33*(s > 0 and damaged)),
                       m['burnt' if damaged else 'base'], bevel=.13)
        target.box((23.06, .92, 2.20), (0, -8.57, 1.51),
                   m['burnt' if damaged else 'base'], bevel=.14)

    tank_profile = [(2.99, .52), (3.49, .94), (3.59, 1.20), (3.59, 1.78), (3.59, 6.15),
                    (3.59, 6.29), (3.59, 6.90), (3.59, 7.04), (3.43, 7.71),
                    (2.91, 8.30), (1.88, 8.71), (.78, 8.88)]
    tank_bands = [m[key] for key in ('armor', 'edge', 'rust', 'armor', 'black', 'glow',
                                     'black', 'armor', 'armor', 'armor', 'armor')]
    for x in (-5.52, 5.52):
        for y in (-4.05, 4.05):
            b.cylinder(3.69, .24, (x, y, .56), m['base'], segments=12)
            rings = [[(x+r*math.cos(math.tau*i/16), y+r*math.sin(math.tau*i/16), z)
                      for i in range(16)] for r, z in tank_profile]
            banded_shell(b, rings, tank_bands, smooth=True)
            b.lathe([(.91, 8.79), (.78, 9.47), (.92, 9.54), (.82, 9.83)],
                    m['edge'], loc=(x, y, 0), segments=10)
            b.cylinder(.57, .19, (x, y, 9.86), m['glow'], segments=8)
            sign = -1 if x < 0 else 1
            route = [(sign*1.10, y, 1.22), (sign*1.55, y, 1.22), (sign*1.87, y, 1.36),
                     (sign*2.08, y, 1.63), (sign*2.08, y, 3.31), (sign*2.20, y, 3.52),
                     (sign*2.62, y, 3.56)]
            pipe(b, route, .28, m['rust'], 6)
            b.beam((sign*2.17, y, 3.56), (sign*2.51, y, 3.56), .47, m['edge'], 8)
    for x in (-1.17, 1.17):
        b.beam((x, -5.44, 1.22), (x, 7.74, 1.22), .34, m['edge'], 10)
        b.box((.76, 1.04, .96), (x, 6.92, .88), m['black'], bevel=.095)
        b.box((.93, 1.28, 1.14), (x, 7.77, 1.13), m['rust'], bevel=.13)
        b.box((.57, .27, .56), (x, 8.42, 1.28), m['glow'], bevel=.08)
        for y in (-5.26, -.35, 4.77):
            b.box((.75, .34, .77), (x, y, .78), m['armor'])

    for x, y, tall, phase in ((-5.52, -4.05, 4.86, .1), (5.52, -4.05, 6.14, 1.6),
                              (-5.52, 4.05, 3.75, .8), (5.52, 4.05, 2.86, 2.9)):
        def torn_ring(radius, z, dent, n=18):
            result = []
            for i in range(n):
                a = math.tau*i/n
                d = math.cos(3*a+phase)*.45 + math.sin(5*a+phase)*.26
                r = radius+dent*d
                result.append((x+r*math.cos(a), y+r*math.sin(a), z+dent*(d-.28)))
            return result

        rings = [torn_ring(3.24, .50, 0), torn_ring(3.58, 1.11, .15),
                 torn_ring(3.46, tall, 1.57), torn_ring(3.31, tall-.07, 1.57),
                 torn_ring(3.35, 1.12, .15), torn_ring(3.07, .59, 0)]
        wreck.skin(rings+rings[:1], m['burnt'], caps=False)
        wreck.cylinder(3.17, .28, (x, y, .56), m['burnt'], segments=16)
        strut(wreck, (x-.60, y-.8, .55), (x+1.15, y+.45, 1.28), .49, .32, m['rust'], .05)
    pipe(wreck, [(-4.2, .15, 1.76), (-2.42, .15, 2.19), (-1.67, .15, 1.79),
                 (-.38, .15, .65), (1.37, .15, .68)], .31, m['burnt'])
    pipe(wreck, [(1.44, 6.6, .73), (3.36, 6.6, .83), (4.53, 6.6, 1.71),
                 (5.88, 6.6, 1.55)], .29, m['rust'])
    wreck.box((2.7, 2.9, .61), (10.7, -.43, .70), m['burnt'], rot=(0, 0, .34), bevel=.13)
    export_target('fuel_depot', b, wreck, ((24.0, 18.0, 9.95), (0, 0, 4.975)))


def malware_core():
    fp.reset()
    m = materials()
    b, core, wreck = fp.Builder(), fp.Builder(), fp.Builder()
    slab(b, 20, 20, .87, m['base'], 1.26)
    b.lathe([(4.57, .74), (4.64, 1.11), (4.46, 1.53), (3.48, 1.89),
             (3.29, 2.17), (2.37, 2.21)], m['armor'], segments=24)
    collar(b, (0, 0, 1.84), 3.72, .31, m['glow'], 24, .40)
    b.lathe([(2.26, 2.15), (1.86, 2.65), (1.39, 2.75)], m['black'], segments=20)
    b.cylinder(1.32, .16, (0, 0, 2.73), m['bright'], segments=20)
    weak_points = []
    for sx, sy in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
        rack = ((6.65, 6.74, .74), (6.65, 6.74, 2.30), (6.64, 6.72, 6.89),
                (6.54, 6.64, 17.84), (6.34, 6.44, 21.01), (5.76, 5.86, 23.90))
        rings = []
        sections = ((2.87, 2.76, .52), (2.78, 2.69, .48), (2.27, 2.24, .39),
                    (2.27, 2.24, .39), (2.11, 2.06, .41), (1.48, 1.51, .62))
        for (x, y, z), (hx, hy, cut) in zip(rack, sections):
            rings.append([(sx*x+u, sy*y+v, z) for u, v, _ in footprint(z, hx, hy, cut)])
        b.skin(rings, m['black'], smooth=False)
        for k in (-1, 1):
            x = sx*6.54+k*1.45
            strut(b, (x, sy*8.99, 6.3), (x-sx*.12, sy*8.98, 17.85), .56, .42, m['armor'])
            strut(b, (x-sx*.12, sy*8.98, 17.85), (x-sx*.47, sy*7.58, 23.78),
                  .56, .39, m['rust'], .09)
        for z, y in ((9.29, 8.94), (15.36, 8.89)):
            louvres(b, sx*6.54, sy*y, z, 2.44, 4.4, 0 if sy > 0 else math.pi, 4, m)
            louvres(b, sx*8.87, sy*6.62, z, 3.21, 4.44, -sx*math.pi/2, 4, m)
        for z, y in ((9.12, 4.43), (13.26, 4.39), (17.40, 4.39)):
            b.box((2.79, .49, 3.46), (sx*6.53, sy*y, z), m['armor'], bevel=.16)
            b.box((1.88, .18, 2.70), (sx*6.53, sy*(y-.29), z), m['glow'], bevel=.095)
            b.box((2.19, .17, .17), (sx*6.53, sy*(y-.42), z), m['edge'])
        strut(b, (sx*6.66, sy*8.77, 17.95), (sx*5.80, sy*7.45, 23.37),
              .97, .77, m['armor'], .16)
        strut(b, (sx*6.57, sy*8.99, 18.22), (sx*5.81, sy*7.65, 23.31),
              .36, .48, m['glow'], .065)
        for y in (5.78, 7.45):
            b.beam((sx*8.88, sy*y, 1.98), (sx*8.95, sy*y, 6.86), .215, m['rust'], 8)
            b.box((.49, .63, .52), (sx*8.98, sy*y, 5.69), m['edge'], bevel=.06)
        # Cables feed the floor projector from each rack pedestal.
        for offset in (-.71, .71):
            start = (sx*4.73, sy*(4.64+offset), 1.04)
            end = (sx*2.93, sy*(2.93+offset*.4), 1.04)
            b.beam(start, end, .18, m['rust'], 8)
        if sy > 0:
            wx, wy, wz = sx*6.65, 9.02, 5.55
            pivot = (wx, wy, wz)
            wp = fp.Builder()
            forward = (-math.pi/2, 0, 0)
            wp.lathe([(1.31, -.28), (1.47, .02), (1.47, .25), (1.20, .56),
                      (1.08, .61)], m['edge'], loc=pivot, rot=forward, segments=20)
            wp.lathe([(1.065, .57), (1.035, .64), (.81, .76), (.49, .80)],
                     m['glow'], loc=pivot, rot=forward, segments=20)
            wp.cylinder(.49, .09, (wx, wy+.813, wz), m['bright'], rot=forward, segments=16)
            for i in range(4):
                a = math.tau*(i+.5)/4
                dx, dz = 1.28*math.cos(a), 1.28*math.sin(a)
                wp.cylinder(.102, .24, (wx+dx, wy+.35, wz+dz), m['rust'], rot=forward, segments=6)
            weak_points.append((f'WeakPoint_{len(weak_points)+1}', wp, pivot))

    # Floating faceted reactor and an enclosing equatorial restraint assembled as one node.
    profile = [(.28, 5.94, .02), (1.35, 7.72, .10), (3.43, 12.77, .22),
               (3.62, 14.47, .22), (3.06, 16.42, .14), (.87, 20.50, .07), (.22, 21.20, .01)]
    rings = [[(r*math.cos(math.tau*i/8+a), r*math.sin(math.tau*i/8+a), z) for i in range(8)]
             for r, z, a in profile]
    banded_shell(core, rings, [m[k] for k in ('bright', 'glow', 'bright', 'glow', 'glow', 'bright')], False)
    collar(core, (0, 0, 13.65), 4.42, .90, m['armor'], 24, .36)
    collar(core, (0, 0, 13.64), 4.53, .23, m['glow'], 24, .20)
    for i in range(8):
        a = math.tau*i/8+.22
        c, s = math.cos(a), math.sin(a)
        strut(core, (3.30*c, 3.30*s, 13.39), (4.23*c, 4.23*s, 13.63), .24, .38, m['edge'])
        strut(core, (4.19*c, 4.19*s, 13.6), (3.67*c, 3.67*s, 15.48), .39, .27, m['armor'], .06)
        strut(core, (3.67*c, 3.67*s, 15.48), (2.63*c, 2.63*s, 17.10), .33, .24, m['rust'])
        strut(core, (4.22*c, 4.22*s, 13.52), (2.99*c, 2.99*s, 11.56), .31, .31, m['edge'])

    slab(wreck, 20, 20, .87, m['base'], 1.26)
    for sx, sy, height in ((-1, 1, 10.4), (1, 1, 5.4), (-1, -1, 17.2), (1, -1, 13.4)):
        x, y = sx*6.65, sy*6.74
        base = footprint(.75, 2.87, 2.76, .52)
        knee = footprint(height*.71, 2.38, 2.27, .41)
        lip = footprint(height, 2.23, 2.31, .40)
        rings = [[(x+u, y+v, z) for u, v, z in base],
                 [(x+u*.97-sx*.50, y+v-sy*.44, z) for u, v, z in knee],
                 [(x+u-sx*1.27, y+v-sy*1.44, z-t*min(3.2, height*.26))
                  for (u, v, z), t in zip(lip, (0, .83, .64, .36, 1, .50, .70, .24))]]
        wreck.skin(rings, m['burnt'], smooth=False)
        strut(wreck, (x, y-sy*2.3, height*.53), (x-sx*2.75, y-sy*2.94, height*.84),
              .64, .77, m['rust'], .08)
        strut(wreck, (x-sx*1.86, y-sy*1.23, 1.17), (x-sx*4.58, y-sy*3.65, 2.62),
              .55, .68, m['burnt'], .08)
    wreck.lathe([(4.17, .76), (4.55, 1.05), (4.15, 1.71), (3.82, 1.79),
                 (3.01, 1.93)], m['burnt'], segments=20)
    wreck.lathe([(.91, -1.4), (2.44, -.77), (2.59, .23), (.96, 1.81)], m['burnt'],
                loc=(.89, .35, 2.66), rot=(.27, -.48, .30), segments=10, smooth=False)
    strut(wreck, (-3.69, -.75, 1.08), (-2.30, .29, 2.42), .57, 1.03, m['rust'], .10)
    strut(wreck, (-2.30, .29, 2.42), (.49, 1.21, 3.08), .58, .97, m['burnt'], .10)
    export_target('malware_core', b, wreck, ((19.8, 19.8, 23.9), (0, 0, 11.95)),
                  [('Core', core, (0, 0, 13.65)), *weak_points])


if __name__ == '__main__':
    jammer_tower()
    radar_station()
    drone_factory()
    fuel_depot()
    malware_core()
