"""Rome landmarks for Packet Squadron. Build both assets with Blender and fpkit."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


BAYS = 80
TURN = math.tau / BAYS


def stone_palette():
    return {name: fp.mat(name, color, rough=rough)
            for name, color, rough in (
                ('Travertine', '#B8A283', .88),
                ('WeatheredStone', '#A89174', .93),
                ('DressedStone', '#C7B193', .86),
                ('PaleStone', '#D0BC9E', .88),
                ('Rubble', '#91765D', .96),
                ('RomanBrick', '#A57E63', .94),
                ('ArenaEarth', '#AA8D69', .98),
                ('Timber', '#947653', .91),
            )}


def vertices(builder, points):
    return [builder.bm.verts.new(point) for point in points]


def face(builder, corners, material):
    builder.bm.faces.new(corners).material_index = builder._mi(material)


def straight(x, depth, z):
    return x, depth, z


def oval(station, depth, z):
    angle = -station * TURN
    return (94 + depth) * math.cos(angle), (78 + depth) * math.sin(angle), z


def oval_bay(index):
    # Each facade is a planar chord, with shared endpoints at the radial joints.
    def place(x, depth, z):
        ax, ay, _ = oval(index, depth, z)
        bx, by, _ = oval(index + 1, depth, z)
        return ax + (bx - ax) * (x + .5), ay + (by - ay) * (x + .5), z
    return place


def rectangle(back, front, bottom, top):
    return [(back, bottom), (front, bottom), (front, top), (back, top)]


def sweep(builder, place, stations, profile, material, loop=False):
    """Sweep a closed depth/height section along a straight or oval wall."""
    rings = [vertices(builder, [place(x, depth, z) for depth, z in profile])
             for x in stations]
    for a, b in zip(rings, rings[1:] + (rings[:1] if loop else [])):
        for i in range(len(profile)):
            j = (i + 1) % len(profile)
            face(builder, (a[i], a[j], b[j], b[i]), material)
    if not loop:
        face(builder, list(reversed(rings[0])), material)
        face(builder, rings[-1], material)


def ring_band(builder, start, end, profile, material, step=1):
    if end - start == BAYS:
        sweep(builder, oval, range(BAYS), profile, material, loop=True)
    else:
        stations = [start + .006, *range(start + step, end, step), end - .006]
        sweep(builder, oval, stations, profile, material)


def arch(builder, place, half_bay, radius, rise, z0, spring, top,
         back, front, segments, material, ends=(False, False),
         bottom_faces=True, top_face=True):
    arc = [(-radius * math.cos(math.pi * i / segments),
            spring + rise * math.sin(math.pi * i / segments))
           for i in range(segments + 1)]
    outline = [(-half_bay, z0), (-radius, z0), *arc,
               (radius, z0), (half_bay, z0), (half_bay, top), (-half_bay, top)]
    rear = vertices(builder, [place(x, back, z) for x, z in outline])
    fore = vertices(builder, [place(x, front, z) for x, z in outline])
    face(builder, rear, material)
    face(builder, list(reversed(fore)), material)
    for i in range(len(outline)):
        if (not bottom_faces and i in (0, len(outline) - 4)
                or not top_face and i == len(outline) - 2):
            continue
        if (i == len(outline) - 3 and not ends[1]) or (i == len(outline) - 1 and not ends[0]):
            continue
        j = (i + 1) % len(outline)
        face(builder, (rear[j], rear[i], fore[i], fore[j]), material)
    return arc


def archivolt(builder, place, arc, spring, width, height, plane, projection,
              dressed, pale, back=False, beveled=False):
    """A projecting stone ring with a continuous intrados and tapered voussoirs."""
    scale_x = 1 + width / abs(arc[0][0])
    scale_z = 1 + height / (max(z for _, z in arc) - spring)
    outer = [(x * scale_x, spring + (z - spring) * scale_z) for x, z in arc]
    lip_depth = plane + (-projection if back else projection)
    inner_lip = vertices(builder, [place(x, lip_depth, z) for x, z in arc])
    outer_lip = vertices(builder, [place(x, plane if beveled else lip_depth, z) for x, z in outer])
    inner_foot = vertices(builder, [place(x, plane, z) for x, z in arc])
    outer_foot = outer_lip if beveled else vertices(builder, [place(x, plane, z) for x, z in outer])

    def surface(corners, material):
        face(builder, tuple(reversed(corners)) if back else corners, material)

    for i in range(len(arc) - 1):
        j = i + 1
        surface((inner_lip[i], outer_lip[i], outer_lip[j], inner_lip[j]),
                pale if i in (1, len(arc) // 2 - 1) else dressed)
        if not beveled:
            surface((outer_lip[i], outer_foot[i], outer_foot[j], outer_lip[j]), dressed)
        surface((inner_lip[j], inner_foot[j], inner_foot[i], inner_lip[i]), dressed)
    left = (inner_lip[0], inner_foot[0], outer_foot[0])
    right = (outer_foot[-1], inner_foot[-1], inner_lip[-1])
    surface(left if beveled else (*left, outer_lip[0]), dressed)
    surface(right if beveled else (outer_lip[-1], *right), dressed)


def engaged_column(height, order, material):
    column = fp.Builder()
    # Back chord sits inside the wall. The orders get progressively finer.
    radius = (.57, .49, .43)[order]
    profile = [(radius * 1.22, 0), (radius, .60),
               (radius * .79, height - .80), (radius * 1.15, height - .28),
               (radius * 1.19, height)]
    rings = [vertices(column, [(r * math.cos(math.pi * i / 3),
                                r * math.sin(math.pi * i / 3), z) for i in range(4)])
             for r, z in profile]
    for bottom, top in zip(rings, rings[1:]):
        for i in range(3):
            face(column, (bottom[i], bottom[i+1], top[i+1], top[i]), material)
    face(column, list(reversed(rings[0])), material)
    face(column, rings[-1], material)
    return column


def facade_tier(body, materials, start, end, z0, spring, top, order):
    stone, aged, dressed, pale = (materials[name] for name in
                                    ('Travertine', 'WeatheredStone', 'DressedStone', 'PaleStone'))
    column = engaged_column(top - z0 - .70, order, dressed)
    for i in range(start, end):
        place = oval_bay(i)
        chord = math.dist(place(-.5, -.36, 0), place(.5, -.36, 0))
        opening = (2.18, 2.11, 2.06)[order] / chord
        arc = arch(body, place, .5, opening, opening * chord, z0, spring, top,
                   -3.95, -.36, 6 if order else 8, stone if i % 17 < 14 else aged,
                   (i == start, i == end - 1), bottom_faces=order != 0)
        archivolt(body, place, arc, spring, .49 / chord, .51,
                  -.36, .17, dressed, pale, beveled=True)
        if i != start:
            # The smaller ellipse radius gives the local outward normal.
            angle = -i * TURN
            normal = math.atan2(math.sin(angle) / 78, math.cos(angle) / 94)
            body.add(column, offset=oval(i, -.47, z0 + .19),
                     rot=(0, 0, normal - math.pi / 2))
    column.bm.free()
    ring_band(body, start, end,
              [(-4.10, top - .49), (-.31, top - .49), (-.23, top - .37),
               (-.23, top - .18), (0, top - .13), (0, top + .09),
               (-4.10, top + .09)], dressed)


def end_wall(body, place, x, back, front, bottom, top, material, left):
    points = [place(x, d, z) for d, z in rectangle(back, front, bottom, top)]
    face(body, vertices(body, reversed(points) if left else points), material)


def inner_arcades(body, m):
    courses = ((0, BAYS, .52, 6.8, 12.9, -19.3, -13.1),
               (-6, 57, 12.78, 18.1, 24.6, -19.55, -13.4))
    for level, (start, end, z0, spring, top, back, front) in enumerate(courses):
        # The middle wall remained after most of the outer southern shell fell.
        for i in range(start, end):
            rough = level and not -2 <= i <= 49
            actual_top = top - (1.30 if rough else 0)
            place = oval_bay(i)
            arch(body, place, .5, .327, 1.63, z0, spring,
                 actual_top, back, front, 5 if level else 4,
                 m['RomanBrick'] if rough or i % 23 >= 20 else m['WeatheredStone'],
                 (level == 1 and i == start, level == 1 and i == end - 1),
                 bottom_faces=level == 1)
            if level and i in (-2, 49):
                left = i == -2
                end_wall(body, place, -.5 if left else .5, back, front,
                         top - 1.30, top, m['Rubble'], left)
        a, b = (0, BAYS) if level == 0 else (-2, 50)
        ring_band(body, a, b, rectangle(back - .15, front + .23, top - .33, top + .15),
                  m['DressedStone'])


def attic(body, m):
    back, front = -3.65, -.56
    z0 = 34.08
    tops = {-32: z0, -31: 40.8, -30: 45.4, -1: 46.2, 0: 40.3, 1: z0}
    for i in range(-31, 1):
        place = oval_bay(i)
        top = tops.get(i, 48.95)
        if i % 2 or top < 43:
            a, b = (vertices(body, [place(x, d, z)
                                     for d, z in rectangle(back, front, z0, top)])
                    for x in (-.5, .5))
            for k in range(4):
                j = (k + 1) % 4
                face(body, (a[k], a[j], b[j], b[k]), m['Travertine'])
        else:
            xs, zs = (-.5, -.098, .098, .5), (z0, 39.1, 42.25, top)
            rear, fore = ([vertices(body, [place(x, d, z) for x in xs]) for z in zs]
                          for d in (back, front))
            for j in range(3):
                for k in range(3):
                    if (j, k) == (1, 1):
                        continue
                    face(body, (rear[j][k], rear[j][k+1], rear[j+1][k+1], rear[j+1][k]),
                         m['Travertine'])
                    face(body, (fore[j+1][k], fore[j+1][k+1], fore[j][k+1], fore[j][k]),
                         m['Travertine'])
            for k in range(3):
                face(body, (rear[0][k], fore[0][k], fore[0][k+1], rear[0][k+1]), m['Travertine'])
                face(body, (rear[3][k+1], fore[3][k+1], fore[3][k], rear[3][k]), m['Rubble'])
            for a, b in (((2, 1), (2, 2)), ((1, 2), (1, 1)),
                         ((1, 1), (2, 1)), ((2, 2), (1, 2))):
                face(body, (rear[a[0]][a[1]], fore[a[0]][a[1]],
                            fore[b[0]][b[1]], rear[b[0]][b[1]]), m['WeatheredStone'])
        for offset in (-1, 1):
            neighbor = tops.get(i + offset, 48.95)
            if neighbor < top:
                end_wall(body, place, .5 * offset, back, front, neighbor, top,
                         m['Rubble'], offset < 0)
        if -30 < i < 0:
            sweep(body, place, (-.043, .043),
                  rectangle(-.70, -.32, 34.35, top - .38), m['DressedStone'])
    ring_band(body, -29, -1,
              [(-3.70, 47.95), (-.48, 47.95), (-.30, 48.15), (-.30, 48.75),
               (-.09, 48.88), (-.09, 49.22), (-3.70, 49.22)], m['DressedStone'])
    ring_band(body, -29, -1, rectangle(-3.54, -.24, 49.12, 50.0), m['Travertine'])


def arena_and_seating(body, m):
    # The seating rises from the podium toward the surviving middle arcade.
    for a, b, height in ((-30, -6, 18.7), (-5, 10, 15.7),
                         (11, 25, 13.1), (26, 39, 15.5), (40, 49, 18.0)):
        inner, outer = -49, -18.25
        steps = [(inner, 3.15)]
        for j in range(8):
            d = inner + (outer - inner) * j / 8
            z = 4.25 + (height - 4.25) * j / 7
            steps.extend(((d, z), (d + (outer - inner) / 8, z)))
        profile = [(inner, .04), (outer, .04), *reversed(steps)]
        ring_band(body, a, b, profile, m['WeatheredStone'], step=3)
    ring_band(body, 0, BAYS, rectangle(-49.45, -48.88, .02, 3.33), m['DressedStone'])

    floor = [(45.6 * math.cos(i * TURN), 29.6 * math.sin(i * TURN)) for i in range(BAYS)]
    body.prism(floor, .32, m['ArenaEarth'], loc=(0, 0, .16))

    # Longitudinal service corridors with surviving cross-walls and short cells.
    for j, (y, start, end) in enumerate((
            (-19.3, -31.0, 28.5), (-14.4, -36.0, 34.5), (-9.0, -39.7, 37.0),
            (-3.3, -42.0, 38.5), (3.3, -42.2, 39.3), (8.8, -39.0, 37.2),
            (14.0, -35.1, 32.9), (19.1, -29.7, 26.3))):
        sections = [(start, end)]
        if j not in (3, 4):
            opening = (j % 4 - 1.5) * 6.4
            sections = [(start, opening - 1.25), (opening + 1.25, end)]
        for k, (a, b) in enumerate(sections):
            h = 1.83 + .32 * ((j + 2 * k) % 5)
            body.box((b - a, .74 + .11 * (j % 3), h), ((a + b) / 2, y, .23 + h / 2),
                     m['RomanBrick'] if j in (2, 3, 6) else m['Rubble'], bevel=.065)
        if j in (2, 3, 4, 5, 6):
            previous = (-19.3, -14.4, -9.0, -3.3, 3.3, 8.8, 14.0)[j - 1]
            for x in range(-26 + j % 2 * 3, 28, 7):
                span = (y - previous) * (.65 if (x + j) % 3 == 0 else 1.0)
                h = 1.24 + .15 * ((x + j) % 5)
                body.box((.61, span + .15, h), (x, y - span / 2, .23 + h / 2),
                         m['WeatheredStone'], bevel=.046)

    # A short deck at one end leaves most of the excavated hypogeum visible.
    deck = [(-44.8, 0), (-43.1, -8.0), (-39.0, -14.2), (-32.2, -18.2),
            (-31.0, -18.45), (-31.0, 18.45), (-32.2, 18.2),
            (-39.0, 14.2), (-43.1, 8.0)]
    for y, width in ((-12.0, 8.9), (-5.5, 12.2), (5.5, 12.2), (12.0, 8.9)):
        body.box((width, .32, .32), (-31.1 - width / 2, y, 3.00), m['Timber'], bevel=.035)
        for x in (-33.8, -30.95 - width + 1.0):
            body.box((.33, .33, 2.73), (x, y, 1.62), m['Timber'], bevel=.035)
    body.prism(deck, .24, m['Timber'], loc=(0, 0, 3.22))

    # Radial buttresses remain where the low facade gives way to the inner wall.
    for i in range(1, 40, 2):
        place = oval_bay(i)
        h = 5.9 + .75 * (i % 5)
        sweep(body, place, (.34, .5),
              [(-15.0, .04), (-5.8, .04), (-5.8, 2.3), (-7.2, h * .55),
               (-10.8, h * .70), (-12.4, h), (-15.0, h)], m['Rubble'])


def colosseum():
    fp.reset()
    m = stone_palette()
    body = fp.Builder()
    ring_band(body, 0, BAYS, rectangle(-6.1, 0, 0, .91), m['WeatheredStone'])
    ring_band(body, 0, BAYS, rectangle(-19.52, -12.84, 0, .66), m['WeatheredStone'])
    facade_tier(body, m, -43, 8, .8, 7.62, 12.55, 0)
    facade_tier(body, m, -39, 3, 12.52, 18.68, 23.52, 1)
    facade_tier(body, m, -34, 2, 23.49, 29.43, 34.55, 2)
    attic(body, m)
    inner_arcades(body, m)
    arena_and_seating(body, m)
    fp.node('Body', body)

    lod = fp.Builder()
    sweep(lod, oval, range(0, BAYS, 2), rectangle(-6.1, 0, 0, .91),
          m['WeatheredStone'], loop=True)
    # Broader bays preserve the silhouette and openings at distant flight speeds.
    for back, front, start, end, step, z0, spring, top in (
            (-3.95, -.36, -43, 8, 3, .8, 7.62, 12.55),
            (-3.95, -.36, -39, 3, 3, 12.52, 18.68, 23.52),
            (-3.95, -.36, -34, 2, 3, 23.49, 29.43, 34.55),
            (-19.3, -13.1, 0, 80, 4, 0, 6.8, 12.9),
            (-19.55, -13.4, -2, 50, 4, 12.78, 18.1, 24.6),
    ):
        for i in range(start, end, step):
            span = min(step, end - i)

            def place(x, depth, z):
                a, b = oval(i, depth, z), oval(i + span, depth, z)
                return a[0] + (b[0] - a[0]) * (x + .5), a[1] + (b[1] - a[1]) * (x + .5), z

            arch(lod, place, .5, .335, 2.0, z0, spring, top, back, front, 3,
                 m['Travertine'], (i == start and end - start < BAYS,
                                   i + span == end and end - start < BAYS))
    sweep(lod, oval, range(-29, 1, 2), rectangle(-3.65, -.24, 34.08, 50.0), m['Travertine'])
    sweep(lod, oval, range(0, BAYS, 2),
          [(-49, .04), (-19, .04), (-19, 16), (-49, 3.3)],
          m['WeatheredStone'], loop=True)
    floor = [(45.4 * math.cos(i * TURN), 29.4 * math.sin(i * TURN)) for i in range(0, BAYS, 4)]
    lod.prism(floor, .32, m['ArenaEarth'], loc=(0, 0, .16))
    fp.node('LOD1', lod)

    # Cardinal middle-ring piers. Each box stays inside the stone between apertures.
    for index, (x, y, sx, sy) in enumerate((
            (77.9, 0, 4.4, 1.48), (0, 61.9, 1.87, 4.4),
            (-77.9, 0, 4.4, 1.48), (0, -61.9, 1.87, 4.4)), 1):
        fp.collision_box(index, (sx, sy, 12.33), (x, y, 6.57))
    fp.finish('colosseum')


def aqueduct_bay(m, upper):
    bay = fp.Builder()
    if upper:
        z0, spring, rise, top = 19.48, 25.14, 5.27, 32.10
        radius, back, front, trim = 5.47, -2.27, 2.27, .42
    else:
        z0, spring, rise, top = .38, 11.76, 5.44, 19.6
        radius, back, front, trim = 5.18, -2.64, 2.64, .61
    arc = arch(bay, straight, 7, radius, rise, z0, spring, top,
               back, front, 8 if upper else 10, m['Travertine'])
    for plane, rear in ((front, False), (back, True)):
        archivolt(bay, straight, arc, spring, trim, trim, plane, .19,
                  m['DressedStone'], m['PaleStone'], back=rear)
    return bay


def ashlar(body, x, y, z, width, height, side, material):
    # Shallow exposed faces, with the back entirely within the pier.
    rings = []
    for depth, inset in ((-.024, 0), (.10, .045)):
        rings.append(vertices(body, [(x + u * (width / 2 - inset), y + side * depth,
                                      z + v * (height / 2 - inset))
                                     for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    a, b = rings
    faces = [(b[3], b[2], b[1], b[0])]
    for i in range(4):
        k = (i + 1) % 4
        faces.append((a[k], a[i], b[i], b[k]))
    for corners in faces:
        face(body, tuple(reversed(corners)) if side < 0 else corners, material)


def aqueduct():
    fp.reset()
    m = stone_palette()
    body = fp.Builder()
    lower, upper = aqueduct_bay(m, False), aqueduct_bay(m, True)
    for center in range(-91, 92, 14):
        body.add(lower, offset=(center, 0, 0))
        body.add(upper, offset=(center, 0, 0))
    lower.bm.free()
    upper.bm.free()

    # Squared piers, stepped plinths and shallow, staggered ashlar courses.
    for i, x in enumerate(range(-98, 99, 14)):
        end = i in (0, 14)
        if end:
            body.box((2.20, 5.47, 19.15), (x * 1.005, 0, 9.99), m['WeatheredStone'], bevel=.08)
            body.box((2.18, 4.72, 12.59), (x * 1.005, 0, 25.75), m['Travertine'], bevel=.07)
        width = 3.78 if end else 4.11
        body.box((width, 6.0, .67), (x, 0, .335), m['WeatheredStone'], bevel=.105)
        body.box((width - .20, 5.76, .72), (x, 0, .88), m['DressedStone'], taper=(.91, .93))
        if not end:
            for side in (-1, 1):
                ashlar(body, x, side * 2.64, 11.54, 3.58, .48, side, m['DressedStone'])
                ashlar(body, x, side * 2.27, 24.95, 2.99, .40, side, m['DressedStone'])
                for j in range(2):
                    z = (3.2, 7.5)[j] + .17 * (i % 3)
                    width = (1.26, 1.64, 1.05)[(j + i) % 3]
                    dx = ((i * 3 + j * 5) % 7 - 3) * .19
                    ashlar(body, x + dx, side * 2.64, z, width, .86, side,
                           m['WeatheredStone'] if (i + j) % 4 else m['DressedStone'])

    sweep(body, straight, (-99.58, 99.58),
          [(-2.73, 19.03), (2.73, 19.03), (2.84, 19.17), (2.84, 19.43),
           (2.52, 19.62), (-2.52, 19.62), (-2.84, 19.43), (-2.84, 19.17)], m['DressedStone'])
    sweep(body, straight, (-99.68, 99.68),
          [(-2.56, 31.63), (2.56, 31.63), (2.63, 31.80), (2.63, 32.13),
           (2.18, 32.34), (-2.18, 32.34), (-2.63, 32.13), (-2.63, 31.80)], m['DressedStone'])
    # Solid channel bed with the open specus and dressed coping above it.
    sweep(body, straight, (-99.55, 99.55),
          [(-2.07, 32.24), (2.07, 32.24), (2.07, 34.75), (1.16, 34.75),
           (1.16, 33.02), (-1.16, 33.02), (-1.16, 34.75), (-2.07, 34.75)],
          m['WeatheredStone'])
    for side in (-1, 1):
        d = side * 1.62
        sweep(body, straight, (-99.6, 99.6), rectangle(d - .52, d + .52, 34.66, 35.0),
              m['DressedStone'])
    fp.node('Body', body)

    lod = fp.Builder()
    for z0, spring, top, radius, rise, depth, upper_tier in (
            (0, 11.76, 19.6, 5.18, 5.44, 2.64, False),
            (19.6, 25.14, 32.1, 5.47, 5.27, 2.27, True)):
        for i, center in enumerate(range(-91, 92, 14)):
            def place(x, y, z):
                if (i == 0 and x == -7) or (i == 13 and x == 7):
                    x *= 1.27
                return center + x, y, z

            arch(lod, place, 7, radius, rise, z0, spring, top, -depth, depth, 3,
                 m['Travertine'], (i == 0, i == 13), bottom_faces=False,
                 top_face=not upper_tier)
    sweep(lod, straight, (-99.6, 99.6),
          rectangle(-2.30, 2.30, 32.10, 35.0), m['DressedStone'])
    fp.node('LOD1', lod)
    fp.collision_box(1, (198.0, 4.10, 1.0), (0, 0, 32.47))
    fp.finish('aqueduct')


if __name__ == '__main__':
    colosseum()
    aqueduct()
