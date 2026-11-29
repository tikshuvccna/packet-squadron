"""Hoover Dam for Packet Squadron, in metres with downstream facing +Y."""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


# Elevation, half span, and the upstream/downstream ordinates on the centreline.
DAM = (
    (0, 61, -101, 69), (4, 62, -100.6, 68), (10, 65, -100, 64.6),
    (18, 69, -99.2, 58), (28, 74, -98, 48), (40, 81, -96.5, 36),
    (53, 89, -95, 23.5), (67, 98, -93.5, 10.8),
    (81, 107, -92, -1), (95, 117, -90.4, -12),
    (109, 127, -88.7, -22), (123, 137, -87, -31),
    (137, 147, -85.1, -38.5), (151, 157, -83.3, -45),
    (164, 166, -81.7, -49.8), (176, 174, -80.4, -53.6),
    (187, 180, -79, -56.2), (197, 185, -77.7, -58),
    (204, 188, -76.5, -58.9), (208, 190, -76, -59.2),
)
CREST = DAM[-1]
RESERVOIR_LEVEL = 164


def section(row, u):
    z, half, rear, front = row
    x = half * u
    sag = 266 - math.sqrt(266**2 - x**2)
    # The gravity section thins into the abutments below the crest.
    front_relief = 17 * (1 - z / CREST[0]) * u**2
    return x, rear + sag, front + sag - front_relief


def face(builder, vertices, material, smooth=False):
    polygon = builder.bm.faces.new(vertices)
    polygon.material_index = builder._mi(material)
    polygon.smooth = smooth


def panel(builder, points, material):
    face(builder, [builder.bm.verts.new(p) for p in points], material)


def facade_panel(builder, x, y, z, width, height, material):
    panel(builder, ((x + width / 2, y, z - height / 2), (x - width / 2, y, z - height / 2),
                    (x - width / 2, y, z + height / 2), (x + width / 2, y, z + height / 2)),
          material)


def dam_shell(builder, m, detailed):
    if detailed:
        # Full-height pour joints, bounded by vertices of the concrete skin.
        samples = [-1.0]
        joints = set()
        for bay in range(20):
            samples.append(-.95 + .1 * bay)
            if bay < 19:
                seam = -.9 + .1 * bay
                samples.extend((seam - .00045, seam + .00045))
                joints.add(len(samples) - 2)
        samples.append(1.0)
        rows = tuple(row for row in DAM if row[0] not in (176, 204))
    else:
        samples = [i / 8 for i in range(-8, 9)]
        joints = set()
        rows = tuple(DAM[i] for i in (0, 3, 6, 8, 10, 12, 14, 16, 19))

    rear, front = [], []
    for row in rows:
        points = [section(row, u) for u in samples]
        z = row[0]
        rear.append([builder.bm.verts.new((x, a, z)) for x, a, _ in points])
        front.append([builder.bm.verts.new((x, b, z)) for x, _, b in points])

    for level, (a, b, c, d) in enumerate(zip(rear, rear[1:], front, front[1:])):
        for i in range(len(samples) - 1):
            mid = (samples[i] + samples[i + 1]) / 2
            upstream = m['Buff'] if rows[level][0] < RESERVOIR_LEVEL else m['Concrete']
            downstream = m['Concrete']
            if detailed and (-.70 < mid < -.60 or .20 < mid < .30 or .60 < mid < .70):
                downstream = m['Pale']
            if i in joints:
                downstream = m['Seam']
                upstream = m['Seam']
            face(builder, (a[i], a[i + 1], b[i + 1], b[i]), upstream, True)
            face(builder, (c[i + 1], c[i], d[i], d[i + 1]), downstream, True)
        face(builder, (c[0], a[0], b[0], d[0]), m['Buff'])
        face(builder, (a[-1], c[-1], d[-1], b[-1]), m['Buff'])

    for i in range(len(samples) - 1):
        face(builder, (rear[0][i], front[0][i], front[0][i + 1], rear[0][i + 1]), m['Buff'])

    # The two shoulders and cambered carriageway share the edges of the dam mesh.
    bands = ((.16, .10), (.23, .10), (.25, .075), (.50, .19),
             (.75, .075), (.77, .10), (.84, .10)) if detailed else ((.23, .10), (.77, .10))
    top = [rear[-1]]
    for fraction, rise in bands:
        top.append([builder.bm.verts.new((a.co.x, a.co.y + fraction * (b.co.y - a.co.y),
                                         CREST[0] + rise))
                    for a, b in zip(rear[-1], front[-1])])
    top.append(front[-1])
    for index, (a, b) in enumerate(zip(top, top[1:])):
        road = (3 <= index <= 4) if detailed else index == 1
        material = m['Asphalt'] if road else m['Limestone']
        for i in range(len(samples) - 1):
            face(builder, (a[i], a[i + 1], b[i + 1], b[i]), material)
    for i in (0, -1):
        edge = [ring[i] for ring in top]
        face(builder, edge[::-1] if i == -1 else edge, m['Limestone'])


def crest_y(x, fraction):
    _, a, b = section(CREST, x / CREST[1])
    return a + fraction * (b - a)


def crest_trim(builder, m, detailed):
    for side in (0, 1):
        inward = 1 if side == 0 else -1
        # The parapet stops at the tower approaches along each side.
        crossings = ((-113, -65, 65, 113) if side == 0 else (-76, 76))
        opening = 2.66 if side == 0 else 3.60
        starts = [-189.98] + [x + opening for x in crossings]
        ends = [x - opening for x in crossings] + [189.98]
        for start, end in zip(starts, ends):
            count = math.ceil((end - start) / (9.5 if detailed else 20))
            if detailed:
                profile = ((-.65, 205.92), (.52, 205.92), (.81, 207.73),
                           (.75, 209.36), (.57, 209.57), (-.53, 209.57),
                           (-.58, 207.86), (-.96, 207.32))
            else:
                profile = ((-.44, 207.6), (.77, 207.6), (.77, 209.35), (-.44, 209.35))
            rings = []
            for i in range(count + 1):
                x = start + (end - start) * i / count
                rings.append([(x, crest_y(x, side) + inward * offset, z) for offset, z in profile])
            builder.skin(rings, m['Limestone'], smooth=False)
        if not detailed:
            continue
        for x in range(-180, 181, 15):
            if any(abs(x - crossing) < opening + 1 for crossing in crossings):
                continue
            angle = math.atan2(x, math.sqrt(266**2 - x**2))
            builder.box((.92, 1.16, 1.83), (x, crest_y(x, side) + .08 * inward, 208.83),
                        m['Pale'], rot=(0, 0, angle), taper=(.9, .88))

    if not detailed:
        return
    for x in range(-183, 184, 9):
        for offset in (-.105, .105):
            p, q = x - 2.05, x + 2.05
            y0, y1 = crest_y(p, .5) + offset, crest_y(q, .5) + offset
            panel(builder, ((p, y0 - .036, 208.207), (q, y1 - .036, 208.207),
                            (q, y1 + .036, 208.207), (p, y0 + .036, 208.207)), m['Stripe'])

    lamp = fp.Builder()
    lamp.cylinder(.20, .26, (0, 0, .08), m['Steel'], segments=6)
    lamp.beam((0, 0, .14), (0, 0, 3.22), .10, m['Steel'], 5, radius2=.065)
    lamp.beam((0, 0, 3.18), (0, -.83, 3.49), .064, m['Steel'], 5)
    lamp.box((.29, .52, .17), (0, -.99, 3.46), m['Steel'], taper=(.84, .80))
    lamp.box((.19, .33, .061), (0, -1.01, 3.382), m['Limestone'])
    for x in range(-168, 169, 28):
        angle = math.atan2(x, math.sqrt(266**2 - x**2))
        builder.add(lamp, (x, crest_y(x, 1) - 1.77, 208.09), rot=(0, 0, angle))
    lamp.bm.free()


def tower_box(builder, x, y, angle, radius, z, size, material, bevel=0):
    builder.box(size, (x + radius * math.cos(angle), y + radius * math.sin(angle), z),
                material, rot=(0, 0, angle - math.pi / 2), bevel=bevel)


def tower_panel(builder, x, y, angle, radius, z, width, height, material, offset=0):
    sine, cosine = math.sin(angle), math.cos(angle)
    lo, hi = offset - width / 2, offset + width / 2
    panel(builder, [(x + radius * cosine - u * sine, y + radius * sine + u * cosine, z + v)
                    for u, v in ((lo, -height / 2), (hi, -height / 2),
                                 (hi, height / 2), (lo, height / 2))], material)


def intake_tower(builder, m, x, y, base, crown, detailed):
    tall = crown - base
    rear = crest_y(x, 0)
    # The concrete intake gallery keys into the dam, supporting the shaft below the bridge.
    anchor_y = rear + (8 if abs(x) > 90 else 2)
    builder.skin([
        [(x - half, low, z), (x + half, low, z), (x + half, anchor_y, z), (x - half, anchor_y, z)]
        for z, half, low in ((base - 9, 9, y - 8), (base - 3, 12, y - 12),
                             (base + 4, 12.2, y - 12.5), (base + 5.5, 11.8, y - 12))
    ], m['Buff'], smooth=False)

    if not detailed:
        builder.lathe([(11.5, base + 3), (10.1, base + tall * .34), (6.25, 204),
                       (6.3, crown - 9), (7.85, crown - 8), (7.7, crown - 1.5),
                       (4.85, crown)], m['Concrete'], (x, y, 0), segments=10)
        builder.box((4.9, rear - y - 4.6, 2.0), (x, (rear + y + 6.9) / 2, 207.16), m['Pale'])
        return

    shaft = [(11.64, base + 3.5), (11.64, base + 7), (11.08, base + 8.2),
             (10.72, base + tall * .30), (9.03, base + tall * .55),
             (7.47, base + tall * .73), (6.31, 201.4), (6.26, 205.06),
             (6.84, 205.58), (7.51, 206.2), (7.64, 207.7), (7.48, 208.31)]
    builder.lathe(shaft, m['Concrete'], (x, y, 0), segments=24)

    # An octagonal service house sits on the circular shaft's projecting cornice.
    house_top = crown - 3.15
    house = [(7.14, 207.93), (7.48, 208.45), (7.48, 209.03), (7.12, 209.49),
             (7.12, house_top - .76), (7.57, house_top - .29), (7.57, house_top + .25),
             (7.23, house_top + .55)]
    builder.lathe(house, m['Pale'], (x, y, 0), segments=8, smooth=False)
    builder.lathe([(6.91, house_top + .35), (6.84, house_top + .74),
                   (5.14, crown - .58), (4.83, crown)], m['Zinc'],
                  (x, y, 0), segments=8, smooth=False)

    window_z = (house_top - .76 + 209.49) / 2
    for i in range(8):
        angle = (i + .5) * math.pi / 4
        window_h = house_top - 210.84
        tower_box(builder, x, y, angle, 6.56, window_z, (2.58, .34, window_h + .40),
                  m['Limestone'])
        tower_panel(builder, x, y, angle, 6.751, window_z + .06, 2.17, window_h, m['Window'])
        for offset in (-.39, .39):
            tower_panel(builder, x, y, angle, 6.777, window_z + .06, .09, window_h,
                        m['Steel'], offset)
        tower_panel(builder, x, y, angle, 6.783, window_z + .60, 2.16, .11, m['Steel'])

    # Concrete staves and narrow steel trash racks on the open upstream half of the intake.
    low, high = base + 8.35, base + tall * .30 - .9
    delta = tall * .30 - 8.2
    r0, r1 = ((11.08 - .36 * t / delta) * math.cos(math.pi / 24) + .026 for t in (.15, delta - .9))
    for i in range(12, 24, 2):
        angle = (i + .5) * math.tau / 24
        radial = (math.cos(angle), math.sin(angle))
        tangent = (-radial[1], radial[0])

        def point(r, across, z):
            return (x + r * radial[0] + across * tangent[0],
                    y + r * radial[1] + across * tangent[1], z)

        panel(builder, (point(r0, -.81, low), point(r0, .81, low),
                        point(r1, .81, high), point(r1, -.81, high)), m['Window'])
        for across in (-.71, 0, .71):
            panel(builder, (point(r0 + .024, across - .05, low), point(r0 + .024, across + .05, low),
                            point(r1 + .024, across + .05, high), point(r1 + .024, across - .05, high)),
                  m['Steel'])

    y0, y1 = y + 5.8, rear + 1.1
    builder.box((5.02, y1 - y0, 1.91), (x, (y0 + y1) / 2, 207.21),
                m['Pale'], bevel=.23)
    for side in (-1, 1):
        sx = x + side * 2.27
        builder.beam((sx, y0 + .7, 209.39), (sx, y1 - .62, 209.39), .083, m['Steel'], 6)
        for i in range(5):
            ty = y0 + .79 + (y1 - y0 - 1.52) * i / 4
            builder.box((.14, .15, 1.30), (sx, ty, 208.77), m['Steel'])
        builder.beam((x + side * 1.65, y0 + 2.1, 206.8),
                     (x + side * 1.65, y0 - 1.26, 199.9), .38, m['Pale'], 4)


def elevator_block(builder, m, x, detailed):
    y = crest_y(x, 1)
    concrete = m['Concrete']
    builder.skin([
        [(x - half, y - 2.0, z), (x + half, y - 2.0, z),
         (x + half, y + front, z), (x - half, y + front, z)]
        for z, half, front in ((164, 2.95, 10.0), (170, 3.84, 7.8), (199, 3.84, 7.8),
                               (215.1, 3.84, 7.8), (215.5, 3.61, 7.52))
    ], concrete, smooth=False)
    builder.box((8.35, 10.3, 1.17), (x, y + 2.92, 215.65), m['Limestone'],
                bevel=.22 if detailed else 0)
    builder.box((6.96, 8.42, 1.38), (x, y + 2.88, 216.55), m['Pale'],
                bevel=.24 if detailed else 0)
    if detailed:
        # Repeated vertical glazing is framed by shallow flush concrete piers.
        for dx in (-2.31, 0, 2.31):
            facade_panel(builder, x + dx, y + 7.823, 203.70, 1.12, 17.4, m['Window'])
            for z in (196.6, 200.45, 204.3, 208.15, 212.0):
                facade_panel(builder, x + dx, y + 7.845, z, 1.12, .18, m['Steel'])
        for dx in (-3.35, 3.35):
            builder.box((.57, .59, 23.26), (x + dx, y + 7.73, 202.93), m['Limestone'], bevel=.17)


def window_bay(m):
    bay = fp.Builder()
    bay.box((3.93, .50, 9.18), (0, .03, 0), m['Limestone'], bevel=.19)
    facade_panel(bay, 0, .306, .07, 3.34, 7.89, m['Window'])
    for x in (-.56, .56):
        facade_panel(bay, x, .327, .07, .10, 7.89, m['Steel'])
    for z in (-1.82, .13, 2.06):
        facade_panel(bay, 0, .333, z, 3.34, .11, m['Steel'])
    bay.box((3.86, .78, .31), (0, .22, -4.49), m['Pale'], taper=(.95, .89))
    return bay


def powerhouse(m, detailed):
    hall = fp.Builder()
    bevel = .46 if detailed else 0
    hall.box((29, 51.0, 3.2), (0, 0, 1.88), m['Buff'], bevel=bevel)
    hall.box((25, 47, 12.7), (0, -.12, 9.60), m['Concrete'], bevel=bevel)
    hall.box((25.9, 47.75, 1.22), (0, -.10, 15.98), m['Limestone'], bevel=bevel)
    hall.box((23.4, 44.8, 1.44), (0, -.64, 16.85), m['Pale'], bevel=bevel)
    hall.box((13.5, 29, 2.15), (0, -2.1, 18.08), m['Pale'], bevel=bevel)
    if not detailed:
        return hall

    bay = window_bay(m)
    for side in (-1, 1):
        for i in range(8):
            hall.add(bay, (side * 12.49, -20.26 + i * 5.76, 9.75),
                     rot=(0, 0, -side * math.pi / 2))
        for i in range(9):
            hall.box((.65, .59, 11.85), (side * 12.42, -23.14 + i * 5.76, 9.52),
                     m['Pale'], taper=(.87, .96))
    for x in (-9.0, -4.5, 0, 4.5, 9.0):
        hall.add(bay, (x, 23.35, 9.75))
    hall.box((16.0, 1.02, 1.39), (0, 23.66, 14.97), m['Pale'], bevel=.16)
    hall.box((8.8, 5.30, 2.78), (0, 12.99, 18.38), m['Pale'], bevel=.22)
    for y in (-10.5, -2.4, 5.7):
        for x in (-4.6, 4.6):
            hall.box((2.58, 5.02, .64), (x, y, 19.26), m['Zinc'], bevel=.24)
    bay.bm.free()
    return hall


def tailrace(builder, m, detailed):
    # Paired generator halls angle outward from the toe, leaving the tailrace open.
    hall = powerhouse(m, detailed)
    for side in (-1, 1):
        builder.add(hall, (side * 51, 73, 0), rot=(0, 0, -side * .19))
        builder.box((4.16, 29.5, 2.8), (side * 29, 80.0, 1.67), m['Buff'],
                    rot=(0, 0, -side * .14), bevel=.35 if detailed else 0)
    hall.bm.free()
    builder.box((39, 28, 4.84), (0, 68, 2.66), m['Buff'], bevel=.5 if detailed else 0)
    builder.box((32.4, 19.3, 6.12), (0, 68.5, 6.80), m['Concrete'], bevel=.29 if detailed else 0)
    if detailed:
        builder.box((33.4, 19.6, .87), (0, 68.35, 10), m['Pale'], bevel=.20)
        for x in (-11.4, -3.8, 3.8, 11.4):
            # Arched steel gates in the service apron at the toe.
            ring = [(x - 2.55, 78.175, 3.3), (x + 2.55, 78.175, 3.3)]
            ring.extend((x + 2.55 * math.cos(t), 78.175, 6.15 + 2.55 * math.sin(t))
                        for t in (math.pi * i / 10 for i in range(11)))
            panel(builder, ring[::-1], m['Window'])
            for dx in (-1.67, -.84, 0, .84, 1.67):
                top = 6.15 + math.sqrt(2.55**2 - dx**2)
                builder.box((.12, .11, top - 3.38), (x + dx, 78.198, (top + 3.38) / 2),
                            m['Steel'])


def collision(root, towers):
    boxes = []

    def volume(x0, x1, y0, y1, z0, z1):
        boxes.append(((x1 - x0, y1 - y0, z1 - z0),
                      ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))

    # Inset rectangular cells track the battered wall. Each cell fits inside
    # both limiting sections so the empty space behind the arch stays open.
    for i, j in ((0, 4), (4, 7), (7, 10), (10, 13), (13, 16), (16, 18), (18, 19)):
        low, high = DAM[i], DAM[j]
        count = math.ceil(2 * low[1] / (11 if i >= 16 else 26))
        for k in range(count):
            x0 = low[1] * (2 * k / count - 1)
            x1 = low[1] * (2 * (k + 1) / count - 1)
            near = max(x0, min(0, x1))
            back = max(section(r, x / r[1])[1] for r in (low, high) for x in (x0, x1))
            front = min(section(r, x / r[1])[2] for r in (low, high) for x in (x0, near, x1))
            if front - back > 1:
                volume(x0, x1, back, front, low[0], high[0])

    for x, y, base, crown in towers:
        rear = crest_y(x, 0)
        volume(x - 8.7, x + 8.7, y - 7.7, rear + 1.7, base - 8.8, base + 4)
        volume(x - 7.2, x + 7.2, y - 7.2, y + 7.2, base + 4, base + (crown - base) * .49)
        volume(x - 4.4, x + 4.4, y - 4.4, y + 4.4, base + (crown - base) * .49, crown - .85)
        volume(x - 2.45, x + 2.45, y + 5.8, rear + .65, 206.27, 208.14)
    for side in (-1, 1):
        x = side * 51
        volume(x - 8, x + 8, 54, 92, .28, 16.6)
        x = side * 76
        y = crest_y(x, 1)
        volume(x - 3.5, x + 3.5, y + .6, y + 7.6, 201, 215)
    volume(-16, 16, 59, 78, .27, 9.8)
    for i, (size, location) in enumerate(boxes, 1):
        fp.collision_box(i, size, location, parent=root)


def hoover_dam():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal) for name, color, rough, metal in (
        ('Concrete', '#c4b7a5', .91, 0),
        ('Pale', '#c9bca9', .89, 0),
        ('Buff', '#a99b86', .94, 0),
        ('Seam', '#a99d8d', .93, 0),
        ('Limestone', '#d5c9b3', .86, 0),
        ('Asphalt', '#585957', .94, 0),
        ('Stripe', '#c8b17a', .85, 0),
        ('Steel', '#505855', .61, .43),
        ('Window', '#2c3a3a', .31, .13),
        ('Zinc', '#798781', .57, .37),
    )}
    towers = ((-113, -75, 135, 219), (-65, -88, 94, 220),
              (65, -88, 94, 220), (113, -75, 135, 219))

    body, lod = fp.Builder(), fp.Builder()
    for builder, detailed in ((body, True), (lod, False)):
        dam_shell(builder, m, detailed)
        crest_trim(builder, m, detailed)
        for x, y, base, crown in towers:
            intake_tower(builder, m, x, y, base, crown, detailed)
        for x in (-76, 76):
            elevator_block(builder, m, x, detailed)
        tailrace(builder, m, detailed)
    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    collision(root, towers)
    fp.finish('hoover_dam')


if __name__ == '__main__':
    hoover_dam()
