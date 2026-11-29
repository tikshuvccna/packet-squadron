"""Westminster river frontage and London Eye for Packet Squadron."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
import fpkit as fp


TAU = 2 * math.pi
ALONG_Y = (math.pi / 2, 0, 0)


def story(builder, width, depth, bottom, top, material, x=0, y=0, bevel=0):
    builder.box((width, depth, top - bottom), (x, y, (top + bottom) / 2),
                material, bevel=bevel)


def terraced(builder, x, y, sections, material):
    """Square or rectangular horizontal sections in (height, width, depth) order."""
    rings = [[(x + sx * width / 2, y + sy * depth / 2, z)
              for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
             for z, width, depth in sections]
    builder.skin(rings, material, smooth=False)


def face(builder, vertices, material, smooth=False):
    polygon = builder.bm.faces.new(vertices)
    polygon.material_index = builder._mi(material)
    polygon.smooth = smooth


def panel(builder, points, material):
    face(builder, [builder.bm.verts.new(point) for point in points], material)


def lancet_outline(x, base, width, height):
    return [(x + u * width, base + v * height)
            for u, v in ((-.5, 0), (-.5, .60), (-.40, .79), (-.23, .91), (0, 1),
                         (.23, .91), (.40, .79), (.5, .60), (.5, 0))]


def glazing(builder, x, base, width, height, m, lights=2, transom=False, sill=True):
    """A pointed window on a +Y face, with a sloped stone surround and flush tracery."""
    outer = lancet_outline(x, base - .12, width + .42, height + .42)
    inner = lancet_outline(x, base, width, height)
    rings = [[builder.bm.verts.new((px, y, z)) for px, z in outline]
             for outline, y in ((outer, -.018), (inner, .20))]
    stone, pane = rings
    for i in range(len(stone)):
        j = (i + 1) % len(stone)
        face(builder, (stone[i], stone[j], pane[j], pane[i]), m['Carving'])
    face(builder, pane, m['Window'])

    def line(ax, az, bx, bz, thickness, y=.222):
        dx, dz = bx - ax, bz - az
        ratio = thickness / (2 * math.hypot(dx, dz))
        ox, oz = dz * ratio, -dx * ratio
        panel(builder, [(ax - ox, y, az - oz), (bx - ox, y, bz - oz),
                        (bx + ox, y, bz + oz), (ax + ox, y, az + oz)],
              m['Carving'])

    for i in range(1, lights):
        cx = x + width * (i / lights - .5)
        spring = base + .67 * height
        crest = base + .787 * height
        left, right = cx - width * .14, cx + width * .14
        line(cx, base, cx, spring, .105)
        panel(builder, [(cx - .0525, .222, spring), (left - .047, .222, crest),
                        (left + .047, .222, crest), (cx, .222, spring)], m['Carving'])
        panel(builder, [(cx, .222, spring), (right - .047, .222, crest),
                        (right + .047, .222, crest), (cx + .0525, .222, spring)], m['Carving'])
    if transom:
        line(x - width * .5, base + height * .42, x + width * .5,
             base + height * .42, .11, y=.244)
    if sill:
        builder.box((width + .53, .42, .19), (x, .14, base - .15), m['Carving'])


def palace_palette():
    return {
        'Stone': fp.mat('AnstonStone', '#b89a71', .86),
        'Carving': fp.mat('CarvedLimestone', '#cfb68b', .79),
        'Plinth': fp.mat('WeatheredStone', '#998365', .9),
        'Slate': fp.mat('Slate', '#41484a', .79),
        'Lead': fp.mat('Lead', '#626666', .64, .25),
        'Window': fp.mat('BronzeGlazing', '#424442', .36, .22),
        'Dial': fp.mat('IvoryClockEnamel', '#f4e8c6', .32),
        'Gold': fp.mat('GildedBronze', '#bc9650', .42, .63),
        'Iron': fp.mat('BlueBlackIron', '#243135', .5, .28),
    }


def palace_masses(builder, m):
    story(builder, 224, 70, 0, 2.3, m['Plinth'], x=4, y=-1, bevel=.23)
    story(builder, 223.4, 69.6, 1.65, 25.6, m['Stone'], x=4, y=-1, bevel=.19)
    # Wall crowns and two long parallel roof ranges with a lead valley.
    for z, width, depth in ((2.35, 224.8, 70.8), (8.0, 224.3, 70.4),
                            (17.55, 224.5, 70.6), (23.25, 224.35, 70.45),
                            (25.0, 225.0, 71.15)):
        story(builder, width, depth, z - .23, z + .23, m['Carving'],
              x=4, y=-1, bevel=.09)
    for y in (-18.2, 16.2):
        terraced(builder, 4, y, ((25.08, 221.7, 33.7), (26.4, 221.0, 32.2),
                               (33.45, 207.0, 1.14)), m['Slate'])
        story(builder, 207.3, 1.12, 33.30, 33.67, m['Lead'], x=4, y=y, bevel=.08)
    # Central river pavilion and the corresponding cross range on the rear elevation.
    for y, depth in ((31.4, 10.0), (-34.0, 12.0)):
        story(builder, 31.9, depth, 0, 2.13, m['Plinth'], x=4, y=y, bevel=.18)
        story(builder, 31.6, depth - .26, 1.94, 26.2, m['Stone'],
              x=4, y=y, bevel=.12)
        for z in (2.36, 8, 17.55, 23.25, 25.4):
            story(builder, 32.32, depth + .30, z - .24, z + .24, m['Carving'],
                  x=4, y=y, bevel=.085)
        terraced(builder, 4, y * .75, ((25.8, 32.4, 23), (26.9, 31.7, 22.5),
                                     (36.5, 2.8, 21.4)), m['Slate'])
        story(builder, 2.86, 21.5, 36.38, 36.75, m['Lead'], x=4, y=y * .75, bevel=.09)


def palace_facade(builder, m):
    typical = fp.Builder()
    glazing(typical, 0, 3.0, 3.45, 4.15, m, sill=False)
    glazing(typical, 0, 8.85, 4.36, 7.95, m, lights=3, transom=True)
    glazing(typical, 0, 18.1, 3.72, 4.43, m, sill=False)
    for x in (-2.62, 2.62):
        story(typical, .21, .33, 8.55, 17.22, m['Carving'], x=x, y=.035)

    pier = fp.Builder()
    terraced(pier, 0, -.10, ((.13, 1.42, 1.12), (2.32, 1.42, 1.12),
                            (2.77, 1.08, .86), (17.93, .93, .77),
                            (18.34, .70, .62), (25.3, .70, .62)), m['Stone'])
    terraced(pier, 0, -.1, ((24.85, 1.55, 1.26), (26.1, 1.48, 1.22),
                           (26.32, .91, .83), (27.94, .77, .69),
                           (29.05, .12, .12)), m['Carving'])

    parapet = fp.Builder()
    story(parapet, 7.40, .61, 25.10, 26.06, m['Stone'], y=-.23)
    for x in (-2.49, 0, 2.49):
        parapet.box((.84, .67, .71), (x, -.23, 26.335), m['Carving'], taper=(.82, .87))

    for side in (-1, 1):
        rotation = (0, 0, 0 if side == 1 else math.pi)
        for i in range(28):
            x = -104 + 8 * i
            if side == 1 and (i < 2 or i == 27):
                continue
            projection = 12 <= i <= 15
            y = (36.27 if side == 1 else -39.87) if projection else (-1 + 34.8 * side)
            builder.add(typical, (x, y, 0), rotation)
            builder.add(parapet, (x, y, 0), rotation)
            # Fit the buttress to each right-hand joint, including the pavilion returns.
            pier_y = y
            if i == 11:
                pier_y = 36.27 if side == 1 else -39.87
            builder.add(pier, (x + 4, pier_y, 0), rotation)
    for side in (-1, 1):
        x = 4 + 111.7 * side
        rotation = (0, 0, -side * math.pi / 2)
        for y in (-30, -22, -14, -6, 2, 10, 18, 26):
            if (side == -1 and y >= 10) or (side == 1 and y >= 26):
                continue
            builder.add(typical, (x, y, 0), rotation)
            builder.add(pier, (x, y + 4, 0), rotation)
            builder.add(parapet, (x, y, 0), rotation)


def clock_dial(m):
    dial = fp.Builder()
    dial.cylinder(4.87, .35, (0, .075, 58.8), m['Iron'], ALONG_Y, segments=32)
    dial.cylinder(4.26, .20, (0, .27, 58.8), m['Gold'], ALONG_Y, segments=32)
    dial.cylinder(3.89, .15, (0, .414, 58.8), m['Dial'], ALONG_Y, segments=32)

    for i in range(12):
        a = TAU * i / 12
        s, c = math.sin(a), math.cos(a)
        panel(dial, [(r * s + w * c, .505, 58.8 + r * c - w * s)
                     for r, w in ((3.73, 0), (3.52, .092), (3.29, 0), (3.52, -.092))],
              m['Iron'])
    for a, length, half in ((TAU * 8 / 60, 3.28, .105), (TAU * (10 + 8 / 60) / 12, 2.34, .16)):
        s, c = math.sin(a), math.cos(a)
        points = [(r * s + w * c, r * c - w * s)
                  for r, w in ((-.44, -half), (.70, -half), (length * .80, -half * 1.39),
                               (length, 0), (length * .80, half * 1.39),
                               (.70, half), (-.44, half))]
        dial.prism(points, .065, m['Iron'], (0, .55, 58.8), ALONG_Y)
    dial.cylinder(.265, .16, (0, .605, 58.8), m['Gold'], ALONG_Y, segments=12)
    return dial


def elizabeth_tower(builder, m, simple=False):
    x, y = 120, 30.8
    story(builder, 20, 18.4, 0, 2.5, m['Plinth'], x, y, .26)
    story(builder, 14.2, 14.2, 1.8, 53.0, m['Stone'], x, y, .18)
    story(builder, 15.6, 15.6, 52.3, 65.3, m['Stone'], x, y, .23)
    story(builder, 13.0, 13.0, 65.0, 75.6, m['Stone'], x, y, .17)
    terraced(builder, x, y, ((75.05, 15.3, 15.3), (77.7, 14.7, 14.7),
                            (80.0, 11.4, 11.4), (88.25, 3.45, 3.45),
                            (91.6, 2.24, 2.24)), m['Slate'])
    terraced(builder, x, y, ((91.5, 2.26, 2.26), (93.0, 1.98, 1.98),
                            (94.15, 1.62, 1.62), (97.55, .34, .34),
                            (98, .10, .10)), m['Lead'])
    if simple:
        for side in range(4):
            a = side * math.pi / 2
            position = (x - 7.83 * math.sin(a), y + 7.83 * math.cos(a), 58.8)
            builder.cylinder(4.05, .23, position, m['Dial'],
                             (math.pi / 2, 0, a), segments=16)
        return

    for z, w, h in ((2.5, 17.4, .70), (13.3, 14.8, .43), (28.48, 14.75, .44),
                    (46.55, 14.75, .55), (52.5, 15.72, .62), (64.6, 16.35, .78),
                    (66.25, 14.75, .50), (72.83, 14.25, .52), (75.07, 15.85, .59)):
        story(builder, w, w, z - h / 2, z + h / 2, m['Carving'], x, y, .10)

    shaft = fp.Builder()
    for z, h in ((4.25, 7.4), (15.3, 10.75), (30.3, 13.8), (47.14, 3.55)):
        for px in (-3.42, 0, 3.42):
            glazing(shaft, px, z, 1.45 if px else 1.85, h, m,
                    lights=1 if px else 2, sill=False)
    for px in (-5.68, -1.75, 1.75, 5.68):
        story(shaft, .37, .57, 2.78, 52.11, m['Carving'], px, .11)

    belfry = fp.Builder()
    for px in (-3.87, 0, 3.87):
        glazing(belfry, px, 66.78, 2.08, 5.41, m, lights=3, transom=True)
    for px in (-5.84, -1.95, 1.95, 5.84):
        story(belfry, .59, .69, 65.35, 74.87, m['Carving'], px, .06, .09)

    dial = clock_dial(m)
    for px in (-6.03, 6.03):
        story(dial, .82, .66, 53.31, 64.32, m['Carving'], px, .11, .095)
    for dx in (-1, 1):
        for dz in (-1, 1):
            dial.prism([(0, -.31), (.31, 0), (0, .31), (-.31, 0)], .095, m['Gold'],
                       (dx * 4.9, .032, 58.8 + dz * 4.48), ALONG_Y)

    for i in range(4):
        a = i * math.pi / 2
        for section, radius in ((shaft, 7.098), (dial, 7.798), (belfry, 6.498)):
            builder.add(section, (x - radius * math.sin(a), y + radius * math.cos(a), 0),
                        (0, 0, a))
    for dx in (-1, 1):
        for dy in (-1, 1):
            tx, ty = x + dx * 5.84, y + dy * 5.84
            terraced(builder, tx, ty, ((73.25, 2.55, 2.55), (76.2, 2.34, 2.34),
                                      (77.0, 1.66, 1.66), (81.0, 1.26, 1.26),
                                      (83.5, .14, .14)), m['Carving'])
            seams = [(x + dx * h, y + dy * h, z)
                     for z, h in ((77.7, 7.35), (80, 5.70), (88.25, 1.725), (91.6, 1.12))]
            for start, end in zip(seams, seams[1:]):
                builder.beam(start, end, .105, m['Lead'], 5)


def victoria_tower(builder, m, simple=False):
    x, y = -113, 19.5
    story(builder, 34, 31.8, 0, 2.4, m['Plinth'], x, y, .25)
    story(builder, 30, 29.6, 1.9, 23.0, m['Stone'], x, y, .25)
    story(builder, 25.6, 25.6, 22.2, 84.5, m['Stone'], x, y, .24)
    story(builder, 27.2, 27.2, 84.15, 87.83, m['Carving'], x, y, .16)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = x + 11.7 * sx, y + 11.7 * sy
            builder.lathe([(2.43, 20.8), (2.42, 83.4), (2.74, 84.1), (2.74, 86.0),
                           (2.05, 86.65), (1.92, 90.1), (1.18, 90.9), (.06, 96)],
                          m['Carving'], (px, py, 0), segments=8, smooth=False)
    if simple:
        return
    for z, w, h in ((2.45, 32.5, .72), (22.2, 30.3, .75), (37.7, 26.55, .59),
                    (52.9, 26.55, .63), (68.25, 26.55, .68), (82.75, 27.1, .79),
                    (86.35, 27.8, .54)):
        story(builder, w, w, z - h / 2, z + h / 2, m['Carving'], x, y, .12)

    bays = fp.Builder()
    for z, h in ((24.5, 11.9), (39.08, 12.35), (54.25, 12.7), (69.3, 12.45)):
        for px in (-7.68, 0, 7.68):
            glazing(bays, px, z, 4.15 if px else 4.63, h, m, lights=3, transom=True)
    for px in (-9.42, -5.00, -2.7, 2.7, 5.0, 9.42):
        story(bays, .55, .66, 22.53, 82.5, m['Carving'], px, .045)
    for px in (-9, -6, -3, 0, 3, 6, 9):
        bays.box((1.72, 1.25, 1.55), (px, .24, 88.275), m['Carving'], taper=(.84, .90))

    entry = fp.Builder()
    glazing(entry, 0, 2.78, 8.95, 17.3, m, lights=3, transom=True)
    story(entry, 6.72, .19, 2.79, 10.3, m['Iron'], y=.276, bevel=.085)
    for px in (-9.85, 9.85):
        glazing(entry, px, 8.42, 3.36, 10.65, m)
        story(entry, 1.10, 1.13, 2.35, 21.7, m['Carving'], px * .64, .14, .15)

    for i in range(4):
        a = i * math.pi / 2
        builder.add(bays, (x - 12.797 * math.sin(a), y + 12.797 * math.cos(a), 0),
                    (0, 0, a))
    builder.add(entry, (x, y + 14.798, 0))
    builder.add(entry, (x - 14.998, y, 0), (0, 0, math.pi / 2))


def fleche(builder, m):
    x, y = 4, -1
    story(builder, 7.8, 7.8, 24.6, 38.3, m['Stone'], x, y, .20)
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        a = math.atan2(-dx, dy)
        detail = fp.Builder()
        for px in (-2.15, 0, 2.15):
            glazing(detail, px, 34.05, 1.11, 3.61, m, lights=1, sill=False)
        builder.add(detail, (x + 3.898 * dx, y + 3.898 * dy, 0), (0, 0, a))
    builder.lathe([(5.48, 38), (5.12, 39.35), (3.27, 41), (2.48, 47),
                   (.19, 54.9), (.075, 55.8)], m['Slate'],
                  (x, y, 0), segments=8, smooth=False)
    for dx in (-1, 1):
        for dy in (-1, 1):
            tx, ty = x + 3.12 * dx, y + 3.12 * dy
            builder.lathe([(.97, 36), (.71, 41), (.07, 44.1)], m['Carving'], (tx, ty, 0),
                          segments=8, smooth=False)


def westminster():
    fp.reset()
    m = palace_palette()
    body = fp.Builder()
    palace_masses(body, m)
    palace_facade(body, m)
    victoria_tower(body, m)
    elizabeth_tower(body, m)
    fleche(body, m)
    fp.node('Body', body)

    lod = fp.Builder()
    palace_masses(lod, m)
    victoria_tower(lod, m, simple=True)
    elizabeth_tower(lod, m, simple=True)
    story(lod, 7.8, 7.8, 25.8, 38.3, m['Stone'], 4, -1)
    lod.lathe([(5.48, 38), (3.27, 41), (.07, 55.8)], m['Slate'], (4, -1, 0), segments=8)
    fp.node('LOD1', lod)

    fp.collision_box(1, (223.4, 69.6, 25.6), (4, -1, 12.8))
    fp.collision_box(2, (25.6, 25.6, 88), (-113, 19.5, 44))
    fp.collision_box(3, (14.2, 14.2, 75.1), (120, 30.8, 37.55))
    fp.finish('westminster')


HUB_Z = 67.4
RIM = 61.6
INNER_RIM = 59
RIM_Y = 1.76


def radial(radius, a, y=0, z=HUB_Z):
    return (radius * math.cos(a), y, z + radius * math.sin(a))


def hoop(builder, radius, y, tube, material, steps, sides):
    rings = [list(radial(radius + tube * math.cos(TAU * j / sides), TAU * i / steps,
                         y + tube * math.sin(TAU * j / sides))
                  for j in range(sides)) for i in range(steps)]
    builder.skin(rings + [rings[0]], material, caps=False)


def eye_palette():
    return {
        'Steel': fp.mat('PearlStructuralSteel', '#e2e3dc', .46, .28),
        'Cable': fp.mat('ZincWireRope', '#a5adae', .58, .40),
        'Pods': fp.mat('PearlCapsuleShell', '#e2e3df', .40, .30),
        'Glass': fp.mat('Glass', '#3c626a', .21, .22),
        'Seal': fp.mat('WindowSeals', '#31474b', .54),
        'Joint': fp.mat('MachinedSteel', '#777f81', .46, .58),
        'Concrete': fp.mat('RiverConcrete', '#a8a59a', .84),
        'Deck': fp.mat('CharcoalPavers', '#686c69', .84),
    }


def capsule(m):
    """One glazed cabin, long axis parallel to the drive shaft."""
    pod = fp.Builder()
    sections = ((-4.28, .47), (-3.88, .73), (-2.93, .93), (-2.75, .95),
                (-.11, 1.025), (.11, 1.025), (2.75, .95), (2.93, .93),
                (3.88, .73), (4.28, .47))
    rings = [[pod.bm.verts.new((r * 1.84 * math.cos(TAU * k / 12), y,
                              r * 1.77 * math.sin(TAU * k / 12))) for k in range(12)]
             for y, r in sections]
    for i in range(len(rings) - 1):
        for k in range(12):
            j = (k + 1) % 12
            # The lowered opaque sill follows the underside of the observation pod.
            if k in (7, 8, 9, 10) or i in (0, 2, 4, 6, 8):
                material = m['Pods']
            else:
                material = m['Glass']
            face(pod, (rings[i][k], rings[i + 1][k], rings[i + 1][j], rings[i][j]),
                 material, smooth=True)
    face(pod, rings[0], m['Pods'])
    face(pod, list(reversed(rings[-1])), m['Pods'])
    # Two surface-mounted door seams wrap across the glazing without duplicate faces.
    for angle in (TAU / 12, 5 * TAU / 12):
        for i in (3, 5):
            y0, r0 = sections[i]
            y1, r1 = sections[i + 1]
            points = [(r * 1.84 * math.cos(angle + a), y, r * 1.77 * math.sin(angle + a))
                      for y, r, a in ((y0, r0 + .018, -.026), (y1, r1 + .018, -.026),
                                      (y1, r1 + .018, .026), (y0, r0 + .018, .026))]
            panel(pod, points, m['Seal'])
    return pod


def eye_frame(builder, m, simple=False):
    story(builder, 53.6, 35, 0, .79, m['Concrete'], bevel=.24)
    story(builder, 51.8, 31.8, .63, .98, m['Deck'], bevel=.09)
    for sx in (-1, 1):
        x = sx * 23
        story(builder, 6.2, 6.7, .74, 2.10, m['Concrete'], x, 13.5, .28)
        story(builder, 4.52, 4.75, 1.95, 2.62, m['Joint'], x, 13.5, .20)
        foot = (x, 13.5, 2.34)
        knee = (sx * 8.4, 8.8, 44.4)
        head = (sx * 1.72, 6.26, HUB_Z - .68)
        if simple:
            builder.beam(foot, head, 1.92, m['Steel'], 6, radius2=1.09)
        else:
            builder.beam(foot, knee, 1.92, m['Steel'], 10, radius2=1.44)
            builder.beam(knee, head, 1.44, m['Steel'], 10, radius2=1.09)
            builder.sphere(1.44, knee, m['Steel'], segments=10, rings=6)
            builder.beam(foot, (sx * 21.97, 13.17, 5.3), 2.05, m['Joint'], 10,
                         radius2=1.87)
    builder.beam((-2.29, 6.28, HUB_Z - .68), (2.29, 6.28, HUB_Z - .68),
                 1.26, m['Steel'], 10)
    builder.cylinder(2.03, 3.65, (0, 6.32, HUB_Z), m['Steel'], ALONG_Y, segments=16)
    builder.cylinder(1.46, 1.10, (0, 8.46, HUB_Z), m['Joint'], ALONG_Y, segments=16)
    if not simple:
        # Low boarding terrace on the far side of the rim, beside the boarding clearance.
        story(builder, 25.6, 5.1, .78, 1.57, m['Concrete'], 0, -9.2, .18)
        story(builder, 24.9, 4.67, 1.44, 1.72, m['Deck'], 0, -9.2, .10)
        story(builder, 17.2, 1.65, .83, 1.33, m['Concrete'], 0, -12.45, .14)
        for x in (-11.8, -8.0, -4.0, 0, 4.0, 8.0, 11.8):
            builder.beam((x, -11.22, 1.64), (x, -11.22, 2.8), .058, m['Joint'], 5)
        for z in (2.32, 2.8):
            builder.beam((-11.9, -11.22, z), (11.9, -11.22, z), .061, m['Joint'], 6)


def eye_wheel(builder, m):
    count = 64
    hoop(builder, RIM, 0, .28, m['Steel'], count, 6)
    for sy in (-1, 1):
        hoop(builder, INNER_RIM, sy * RIM_Y, .247, m['Steel'], count, 6)
        for i in range(count):
            a = TAU * i / count
            b = TAU * (i + 1) / count
            outside = radial(RIM, a)
            builder.beam(outside, radial(INNER_RIM, a, sy * RIM_Y), .116, m['Steel'], 4)
            builder.beam(outside, radial(INNER_RIM, b, sy * RIM_Y), .104, m['Steel'], 4)
            if i % 2 == 0:
                start = radial(2.56, a + (-.20 if (i // 2) % 2 else .20), sy * 4.05)
                builder.beam(start, radial(INNER_RIM, a, sy * RIM_Y), .055, m['Cable'], 4)
        builder.cylinder(2.72, .67, (0, sy * 3.99, HUB_Z), m['Steel'], ALONG_Y, segments=20)
        builder.cylinder(1.86, 1.08, (0, sy * 4.22, HUB_Z), m['Joint'], ALONG_Y, segments=16)
    builder.cylinder(1.62, 8.74, (0, 0, HUB_Z), m['Joint'], ALONG_Y, segments=18)

    pod = capsule(m)
    for i in range(32):
        a = TAU * i / 32
        b = a + TAU / count
        builder.beam(radial(INNER_RIM, a, -RIM_Y), radial(INNER_RIM, b, RIM_Y),
                     .099, m['Cable'], 4)
        gx, gy, gz = radial(RIM + 2.38, a)
        # Keep each cabin level in the wheel's authored pose.
        builder.add(pod, (gx, gy, gz))
        builder.beam(radial(RIM - .16, a), (gx, 0, gz), .25, m['Joint'], 6)
        for sy in (-1, 1):
            builder.beam(radial(RIM - .48, a), (gx, sy * 2.83, gz), .13, m['Steel'], 4)


def london_eye():
    fp.reset()
    m = eye_palette()
    body = fp.Builder()
    eye_frame(body, m)
    fixed = fp.node('Body', body)
    wheel = fp.Builder()
    eye_wheel(wheel, m)
    # fp.node preserves the Blender axes when axis is omitted. Local +Y is the axle.
    fp.node('Wheel', wheel, pivot=(0, 0, HUB_Z), parent=fixed)

    lod = fp.Builder()
    eye_frame(lod, m, simple=True)
    hoop(lod, RIM, 0, .51, m['Steel'], 40, 4)
    hoop(lod, INNER_RIM, 0, .27, m['Steel'], 40, 4)
    for i in range(32):
        a = TAU * i / 32
        lod.cylinder(1.72, 6.65, radial(RIM + 2.38, a), m['Glass'], ALONG_Y, segments=5)
        if i % 2 == 0:
            lod.beam((0, 0, HUB_Z), radial(INNER_RIM, a), .09, m['Cable'], 4)
    lod.cylinder(2.5, 8.74, (0, 0, HUB_Z), m['Steel'], ALONG_Y, segments=12)
    fp.node('LOD1', lod)
    fp.collision_box(1, (53.6, 35, .79), (0, 0, .395))
    fp.finish('london_eye')


if __name__ == '__main__':
    westminster()
    london_eye()
