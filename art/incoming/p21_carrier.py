"""Fleet carrier for Packet Squadron. Dimensions are in metres at the waterline."""
import math
import os
import sys

from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


DECK_Z = 18.0
# Y, port edge, starboard edge. Keep the broad, angled port shoulder distinct
# from the long straight starboard deck and the tapered bow.
DECK = [
    (-150, -19, 18), (-147, -23, 24), (-132, -24, 28),
    (-101, -25, 33), (-76, -28, 35), (-27, -37.5, 37.5),
    (42, -37.5, 37.5), (71, -34.7, 36), (96, -26, 30),
    (122, -23, 26), (141, -18, 22), (149, -11, 15), (150, -7, 11),
]

# Y, half breadths at the keel, bilge, boot stripe, shoulder and weather deck.
# The narrower waterplane leaves room for the deck-edge elevators and galleries.
HULL_Z = (-9, -7.9, -4.4, -.48, .72, 6, 12.2, 16.55)
HULL = [
    (-146, (3.8, 7, 10.9, 13.9, 14.6, 16.3, 17.7, 19.0)),
    (-141, (5.7, 10.8, 14.3, 16.2, 16.9, 18.3, 19.6, 21.0)),
    (-125, (9.0, 14.8, 17.4, 19.0, 19.3, 20.0, 21.0, 22.0)),
    (-102, (12.0, 17.7, 19.7, 20.7, 20.9, 21.4, 22.0, 23.0)),
    (-74, (14.3, 19.5, 21.0, 21.6, 21.8, 22.1, 22.5, 23.3)),
    (-39, (15.4, 20.6, 21.7, 22.1, 22.3, 22.6, 22.9, 23.5)),
    (-4, (15.7, 21.0, 22.1, 22.4, 22.6, 22.8, 23.1, 23.6)),
    (39, (15.4, 20.8, 22.0, 22.3, 22.5, 22.8, 23.1, 23.6)),
    (75, (14.1, 19.1, 20.3, 20.8, 21.0, 21.8, 22.8, 23.5)),
    (97, (10.6, 15.5, 16.9, 17.8, 18.1, 19.6, 21.8, 23.1)),
    (115, (6.7, 10.7, 12.6, 13.8, 14.2, 16.3, 19.1, 21.6)),
    (129, (3.1, 5.8, 7.6, 9.1, 9.5, 12.1, 15.5, 19.0)),
    (140, (1.2, 2.7, 4.2, 5.4, 5.8, 8.0, 11.4, 15.8)),
    (146, (.63, 1.55, 2.9, 3.95, 4.3, 6.05, 8.9, 12.6)),
    (148, (.50, 1.21, 2.38, 3.33, 3.65, 5.17, 7.45, 10.5)),
]


def face(builder, vertices, material, smooth=False):
    polygon = builder.bm.faces.new(vertices)
    polygon.material_index = builder._mi(material)
    polygon.smooth = smooth


def panel(builder, points, material):
    face(builder, [builder.bm.verts.new(point) for point in points], material)


def lerp(a, b, t):
    return a + (b - a) * t


def deck_edge(y, side):
    column = 1 if side < 0 else 2
    for a, b in zip(DECK, DECK[1:]):
        if y <= b[0]:
            return lerp(a[column], b[column], (y - a[0]) / (b[0] - a[0]))
    raise ValueError('Outside the flight deck')


def hull_side(y, z):
    for (ya, a), (yb, b) in zip(HULL, HULL[1:]):
        if y <= yb:
            along = (y - ya) / (yb - ya)
            for i, (za, zb) in enumerate(zip(HULL_Z, HULL_Z[1:])):
                if z <= zb:
                    return lerp(lerp(a[i], b[i], along), lerp(a[i + 1], b[i + 1], along),
                                (z - za) / (zb - za))
    raise ValueError('Outside the hull')


def sectional_hull(body, m):
    rings = []
    for y, widths in HULL:
        profile = list(zip(widths, HULL_Z))
        profile += [(-x, z) for x, z in reversed(profile)]
        rings.append([body.bm.verts.new((x, y, z)) for x, z in profile])
    # Material boundaries share hull vertices. The ends have matching bands.
    bands = [m['Antifouling']] * 3 + [m['Steel']] + [m['Paint']] * 4
    bands += list(reversed(bands[:7])) + [m['Antifouling']]
    for a, b in zip(rings, rings[1:]):
        for i, material in enumerate(bands):
            j = (i + 1) % len(a)
            face(body, (a[i], b[i], b[j], a[j]), material, i not in (7, 15))
    for ring, reverse in ((rings[0], False), (rings[-1], True)):
        for i in range(7):
            vertices = (ring[i], ring[i + 1], ring[14 - i], ring[15 - i])
            face(body, vertices[::-1] if reverse else vertices, bands[i])


def flight_deck(body, m):
    outline = [(right, y) for y, _, right in DECK]
    outline += [(left, y) for y, left, _ in reversed(DECK)]
    rings = [[body.bm.verts.new((x + (-inset if x > 0 else inset), y * scale, z))
              for x, y in outline] for z, inset, scale in
             ((15.25, .64, .997), (16.06, 0, 1), (17.73, 0, 1), (DECK_Z, .16, .9996))]
    for lower, upper, material in zip(rings, rings[1:], (m['Paint'], m['Paint2'], m['Deck'])):
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            face(body, (lower[i], lower[j], upper[j], upper[i]), material)
    face(body, rings[0][::-1], m['Paint'])
    face(body, rings[-1], m['Deck'])
    return outline


def strip(body, start, end, width, material, z=DECK_Z + .018):
    x, y = start
    u, v = end
    length = math.hypot(u - x, v - y)
    dx, dy = (v - y) * width / (2 * length), (x - u) * width / (2 * length)
    panel(body, [(x - dx, y - dy, z), (x + dx, y + dy, z),
                 (u + dx, v + dy, z), (u - dx, v - dy, z)], material)


def lane(y, across=0):
    return (-3 - .155 * (y + 45) + across, y)


def inset_light(body, x, y, m):
    body.cylinder(.246, .055, (x, y, 18.003), m['Steel'], segments=6)
    body.cylinder(.169, .024, (x, y, 18.036), m['GlowDeck'], segments=6)


def runway(body, m):
    for offset in (-10.8, 10.8):
        strip(body, lane(-144, offset), lane(71, offset), .43, m['Marking'])
        for y in range(-141, 69, 7):
            inset_light(body, *lane(y, offset * 1.085), m)
    for y in range(-103, 63, 12):
        strip(body, lane(y), lane(y + 6.25), .57, m['Marking'])
    for offset in (-8.6, -6.9, -5.2, 5.2, 6.9, 8.6):
        strip(body, lane(-142, offset), lane(-135.5, offset), .63, m['Marking'])
    for y in (-132.3, -129.8):
        strip(body, lane(y, -8.9), lane(y, 8.9), .52, m['Marking'])
    for offset in (-6.5, -4.8, 4.8, 6.5):
        strip(body, lane(-112, offset), lane(-102, offset), .72, m['Marking'])
        strip(body, lane(-78, offset), lane(-72, offset), .47, m['Marking'])
    # Faint, narrow rubber deposits in the touchdown zone, with broken ends.
    for i in range(22):
        offset = (i % 11 - 5) * .62 + (i // 11) * .18
        y = -123 + (i * 13 % 28)
        strip(body, lane(y, offset), lane(y + 2.8 + (i % 5) * .88, offset + .05),
              .05 + .017 * (i % 4), m['Steel'], 18.011)
    wires = []
    for y in (-119, -106, -93, -80):
        x, _ = lane(y)
        # The span is perpendicular to the landing heading and the pivot is its centre.
        a = (x - 9.6, y - 9.6 * .155, 18.045)
        b = (x + 9.6, y + 9.6 * .155, 18.045)
        body.beam(a, b, .037, m['Steel'], 8)
        for px, py, _ in (a, b):
            body.box((.69, 1.26, .094), (px, py, 18.022), m['Paint2'], bevel=.043)
        wires.append((x, y, DECK_Z))
    return wires


def elevator_markings(body, side, y0, y1, m):
    for y in (y0, y1):
        outer = deck_edge(y, side) - side * 1.25
        inner = side * 21.6
        strip(body, (inner, y), (outer, y), .16, m['Steel'])
        for i in range(1, int(abs(outer - inner) / 1.25)):
            x = inner + side * i * 1.25
            toward = 1 if y == y0 else -1
            strip(body, (x, y + toward * .21), (x - side * .53, y + toward * .96),
                  .20, m['Safety'])
    strip(body, (side * 21.6, y0 + .08), (side * 21.6, y1 - .08), .16, m['Steel'])


def deck_operations(body, m):
    for x, start, end in ((-6.8, 65, 144), (11.5, 52, 143)):
        strip(body, (x, start), (x, end), .25, m['Steel'])
        for side in (-1, 1):
            u = x + side * 1.02
            strip(body, (u, start + 1), (u, end - 1), .22, m['Safety'])
            for y in range(start + 8, end - 4, 9):
                strip(body, (u + side * .16, y), (u + side * 1.00, y), .19, m['Marking'])
        body.box((.78, .80, .085), (x, start + 2.4, 18.024), m['Paint2'], bevel=.038)
        for y in (start + .65, end + .60):
            for dx in (-.56, .56):
                inset_light(body, x + dx, y, m)
        # Blast deflector outline in its flush, stowed position.
        for y in (start - 3.8, start - 7.8):
            strip(body, (x - 3.4, y), (x + 3.4, y), .12, m['Steel'])
        for i in range(6):
            u = x - 3.4 + i * 1.36
            strip(body, (u, start - 7.71), (u, start - 3.89), .085, m['Steel'])
    for side, y0, y1 in ((1, -68, -45), (1, 44, 65), (-1, -121, -102)):
        elevator_markings(body, side, y0, y1, m)
    for side, spots in ((-1, (-98, -78, -58)), (1, (-34, -16, 2, 20))):
        for y in spots:
            x = side * (18.5 if side < 0 else 16.6)
            for dy in (-3.45, 3.45):
                strip(body, (x, y + dy), (x + side * 2.5, y + dy), .26, m['Safety'])
            strip(body, (x, y - 3.26), (x, y + 3.26), .23, m['Safety'])
    for side in (-1, 1):
        for (a, _, _), (b, _, _) in zip(DECK, DECK[1:]):
            if b - a < 7:
                continue
            x0 = deck_edge(a + .3, side) - side * .87
            x1 = deck_edge(b - .3, side) - side * .87
            strip(body, (x0, a + .3), (x1, b - .3), .24, m['Safety'])
            for i in range(int((b - a) / 7)):
                y = a + 3.5 + i * 7
                inset_light(body, deck_edge(y, side) - side * 1.43, y, m)


def railing(body, a, b, m, spacing=2.8):
    breaks = max(1, math.ceil(math.dist(a, b) / spacing))
    for height in (.49, .96):
        body.beam((a[0], a[1], a[2] + height), (b[0], b[1], b[2] + height),
                  .041 if height < .9 else .052, m['Paint2'], 6)
    for i in range(breaks + 1):
        x, y, z = (lerp(u, v, i / breaks) for u, v in zip(a, b))
        body.beam((x, y, z - .08), (x, y, z + .99), .053, m['Paint2'], 6)


def galleries(body, m):
    runs = {
        -1: [(-138, -124), (-100, -78), (-74, -29), (-25, 39), (44, 69), (73, 94)],
        1: [(-142, -134), (-130, -104), (-98, -78), (-74, -71), (-43, -30),
            (-25, 39), (68, 70), (73, 95), (98, 120)],
    }
    for side, spans in runs.items():
        for a, b in spans:
            outer_a = deck_edge(a, side) - side * .25
            outer_b = deck_edge(b, side) - side * .25
            walk = [(outer_a - side * 2.12, a), (outer_a, a), (outer_b, b),
                    (outer_b - side * 2.12, b)]
            body.prism(walk, .36, m['Paint2'], loc=(0, 0, 14.03), bevel=.075)
            railing(body, (outer_a - side * .12, a + .12, 14.18),
                    (outer_b - side * .12, b - .12, 14.18), m)
            for x, y in ((outer_a, a + .13), (outer_b, b - .13)):
                railing(body, (x - side * 1.89, y, 14.18), (x - side * .18, y, 14.18),
                        m, spacing=2.5)
            count = max(1, math.ceil((b - a) / 7))
            for i in range(count):
                y = lerp(a, b, (i + .5) / count)
                x = deck_edge(y, side)
                root = side * (hull_side(y, 10.6) - .32)
                outer = x - side * .64
                body.skin([[(root, v, 10.45), (outer, v, 13.89),
                            (outer, v, 15.45), (root, v, 15.45)]
                           for v in (y - .42, y + .42)], m['Paint'], smooth=False)
                # Deck fascia ties the catwalk back into the overhang.
                body.beam((outer, y, 13.96), (outer, y, 15.46), .27, m['Paint2'], 6)
    for side, y, depth in ((-1, -111.5, 18), (1, -56.5, 20), (1, 54.5, 18)):
        a, b = y - depth / 2, y + depth / 2
        end_a = deck_edge(a, side) - side * .24
        end_b = deck_edge(b, side) - side * .24
        outline = [(side * 19, a), (end_a, a), (end_b, b), (side * 19, b)]
        body.prism(outline, .92, m['Paint2'], loc=(0, 0, 15.05), bevel=.17)
        for v in (y - depth * .35, y, y + depth * .35):
            root = side * (hull_side(v, 9) - .42)
            end = deck_edge(v, side) - side * 1.0
            body.skin([[(root, u, 8.8), (end, u, 14.7), (end, u, 15.2),
                        (root, u, 14.94)] for u in (v - .82, v + .82)],
                      m['Paint'], smooth=False)


def side_rectangle(body, side, y0, y1, z0, z1, offset, material):
    levels = (z0, *(z for z in HULL_Z if z0 < z < z1), z1)
    rings = [[body.bm.verts.new((side * (hull_side(y, z) + offset), y, z))
              for y in (y0, y1)] for z in levels]
    for lower, upper in zip(rings, rings[1:]):
        vertices = lower + upper[::-1]
        face(body, vertices if side > 0 else vertices[::-1], material)


def hull_fittings(body, m):
    for side in (-1, 1):
        for y in (-114, -89, -60, -25, 14, 57, 84, 106, 123):
            side_rectangle(body, side, y - 3, y + 3, 7.1, 7.9, .022, m['Paint2'])
            for i in range(6):
                u = y - 2.18 + i * .87
                side_rectangle(body, side, u - .23, u + .23, 7.31, 7.69, .043, m['Steel'])
        for y in ((-111, -54, 47) if side < 0 else (-56, 54)):
            # Closed hangar shutters and repeating corrugations behind the lift trays.
            side_rectangle(body, side, y - 7.8, y + 7.8, 9.1, 13.9, .041, m['Steel'])
            for i in range(15):
                z = 9.31 + i * .30
                side_rectangle(body, side, y - 7.55, y + 7.55, z, z + .16, .068, m['Paint2'])
            for u in (y - 7.78, y + 7.78):
                side_rectangle(body, side, u - .17, u + .17, 8.87, 14.16, .096, m['Paint'])
        y, z = 125.5, 9.4
        x = side * hull_side(y, z)
        yaw = math.atan2(hull_side(y, z) - hull_side(y - 1, z), 1)
        body.box((.62, 3.2, 1.66), (x, y, z), m['Steel'], rot=(0, 0, -side * yaw), bevel=.24)
        body.box((.48, .51, 1.39), (x + side * .28, y - .45, z - .35), m['Paint2'],
                 rot=(0, side * .16, -side * yaw), bevel=.12)
        body.box((.55, 2.22, .41), (x + side * .25, y - .45, z - .93), m['Paint2'],
                 rot=(0, 0, -side * yaw), bevel=.12)

    # Low fantail promenade embedded into the upper transom.
    body.prism([(-15, -146.85), (15, -146.85), (18, -143), (-18, -143)], .64,
               m['Paint2'], loc=(0, 0, 11.38), bevel=.16)
    railing(body, (-14.8, -146.63, 11.68), (14.8, -146.63, 11.68), m)
    for x in (-12, -7, 7, 12):
        body.cylinder(.37, .66, (x, -146.04, 11.91), m['Steel'], segments=12)
        body.cylinder(.48, .15, (x, -146.04, 12.24), m['Paint2'], segments=12)


def island_ring(z, x, y, width, length, chamfer):
    a, b = width / 2, length / 2
    return [(x + u, y + v, z) for u, v in
            ((a - chamfer, -b), (a, -b + chamfer), (a, b - chamfer), (a - chamfer, b),
             (-a + chamfer, b), (-a, b - chamfer), (-a, -b + chamfer), (-a + chamfer, -b))]


def island_skin(body, levels, material):
    body.skin([island_ring(*level) for level in levels], material, smooth=False)


def bridge(body, levels, m):
    rings = [[body.bm.verts.new(point) for point in island_ring(*level)] for level in levels]
    for lower, upper, material in zip(rings, rings[1:], (m['Paint2'], m['Glass'], m['Paint2'])):
        for i in range(8):
            j = (i + 1) % 8
            face(body, (lower[i], lower[j], upper[j], upper[i]), material)
    face(body, rings[0][::-1], m['Paint2'])
    face(body, rings[-1], m['Paint2'])
    sill, header = (island_ring(*level) for level in levels[1:3])
    for i in range(8):
        j = (i + 1) % 8
        fractions = (0, .2, .4, .6, .8) if i in (1, 5) else ((0, .33, .67) if i % 2 == 0 else (0,))
        for t in fractions:
            a = tuple(lerp(u, v, t) for u, v in zip(sill[i], sill[j]))
            b = tuple(lerp(u, v, t) for u, v in zip(header[i], header[j]))
            body.beam(a, b, .087, m['Paint2'], 6)


def island(body, m):
    island_skin(body, [(17.94, 29, 3, 11.8, 34, 2.2), (19, 29, 3, 11.8, 34, 2.2),
                       (22.9, 29.2, 3, 10.4, 31.7, 2.2), (24.45, 29.5, 5, 9.0, 27.8, 2.0),
                       (27.95, 29.5, 7.2, 8.2, 22.1, 2.0)], m['Paint'])
    bridge(body, [(26.91, 28.8, 9.1, 9.7, 23, 1.95),
                  (27.55, 28.65, 9.5, 10.78, 23.6, 1.99),
                  (30.08, 28.49, 9.58, 12.07, 24.7, 2.1),
                  (30.68, 28.49, 9.58, 12.43, 24.9, 2.18)], m)
    bridge(body, [(22.24, 26.6, -6.7, 6.9, 10.6, 1.25),
                  (22.94, 26.05, -6.85, 7.6, 11.2, 1.28),
                  (24.42, 25.7, -6.98, 8.1, 11.58, 1.34),
                  (24.81, 25.69, -6.98, 8.4, 11.81, 1.4)], m)
    island_skin(body, [(30.5, 29.55, 3.9, 6.5, 13.5, .98), (33.95, 29.86, 3.4, 5.35, 10, .91),
                       (34.42, 29.86, 3.4, 5.56, 10.1, 1.0)], m['Paint'])
    rail = island_ring(30.65, 28.49, 9.58, 12.08, 24.52, 2.09)
    for a, b in zip(rail, rail[1:] + rail[:1]):
        # Move adjoining post centres apart at the corner joints.
        a1 = tuple(lerp(u, v, .045) for u, v in zip(a, b))
        b1 = tuple(lerp(u, v, .955) for u, v in zip(a, b))
        railing(body, a1, b1, m, spacing=2.15)

    for side in (-1, 1):
        x = 29 + side * 5.81
        for y in (-2.1, 4.32, 11.2):
            body.box((.35, 1.23, 2.05), (x - side * .14, y, 19.42), m['Steel'], bevel=.10)
            body.box((.14, 1.06, 1.88), (x + side * .036, y, 19.42), m['Paint2'], bevel=.08)
            body.box((.16, .26, .08), (x + side * .11, y - .27, 19.46), m['Marking'], bevel=.026)
        for y in (-8.4, 1.0, 12.9):
            body.box((.37, 2.2, .68), (x - side * .20, y, 20.02), m['Steel'], bevel=.105)
            for i in range(7):
                body.box((.094, .13, .49), (x - side * .011, y - .82 + .274 * i, 20.02), m['Paint2'])

    # Inclined mast, with braces and an independent rotating search array.
    mast_x, mast_y = 29.86, 3.4
    island_skin(body, [(34.27, mast_x, 2.3, 4.7, 5.95, .62),
                       (38.94, mast_x, 3.05, 2.75, 3.48, .45),
                       (42.45, mast_x, mast_y, 1.17, 1.63, .23)], m['Paint2'])
    for z, span, y in ((37.2, 8.9, 2.67), (40.2, 6.4, 3.16)):
        body.box((span, .44, .44), (mast_x, y, z), m['Paint2'], bevel=.09)
        for sign in (-1, 1):
            tip = mast_x + sign * (span / 2 - .17)
            body.beam((mast_x + sign * .74, y, z - 1.28), (tip, y, z), .15, m['Paint2'], 8)
            body.lathe([(.163, z + .19), (.168, z + .49), (.105, z + .62)],
                       m['GlowDeck'], (tip, y, 0), segments=10)
    for x, y, z in ((26.0, 16.3, 42.3), (32.0, 17.1, 40.9), (31.7, -1.02, 43.7),
                    (27.69, 1.45, 46.0), (33.12, 5.8, 37.9), (24.05, 9.15, 36.5)):
        base = 34.34 if abs(x - mast_x) < 2.4 and -1.5 <= y <= 7.5 else 30.6
        body.cylinder(.19, .24, (x, y, base + .06), m['Steel'], segments=12)
        body.beam((x, y, base + .14), (x, y, z), .083, m['Paint2'], 8, radius2=.032)
    for x, y in ((26.44, 12.6), (31.64, 14.4)):
        body.lathe([(.57, 30.60), (.58, 30.79), (.46, 30.91), (.46, 31.42),
                    (.74, 31.52), (.82, 31.85), (.69, 32.16), (.35, 32.34), (.01, 32.39)],
                   m['Paint2'], (x, y, 0), segments=20)
    body.cylinder(.73, .46, (mast_x, mast_y, 42.55), m['Steel'], segments=20)
    return mast_x, mast_y, 42.74


def radar_array(pivot, m):
    radar = fp.Builder()
    x, y, z = pivot
    radar.lathe([(.47, z - .05), (.47, z + .2), (.33, z + .52), (.33, z + .70)],
                m['Paint2'], (x, y, 0), segments=16)
    radar.box((7.72, .43, 1.27), (x, y, z + 1.14), m['Paint2'],
              rot=(.13, 0, 0), bevel=.18)
    radar.box((7.35, .16, .93), (x, y + .187, z + 1.165), m['Steel'],
              rot=(.13, 0, 0), bevel=.075)
    for i in range(24):
        u = x - 3.43 + i * .298
        radar.box((.115, .075, .67), (u, y + .27, z + 1.167), m['Paint2'],
                  rot=(.13, 0, 0), bevel=.027)
    for sign in (-1, 1):
        radar.beam((x + sign * .32, y - .24, z + .38), (x + sign * 3.34, y - .23, z + .95),
                   .115, m['Paint2'], 8)
    return radar


def carrier():
    fp.reset()
    m = {name: fp.mat(name, color, rough, metal, emit) for name, color, rough, metal, emit in [
        ('Paint', '#87949d', .51, .24, 0),
        ('Paint2', '#a3afb4', .47, .28, 0),
        ('Steel', '#303a42', .54, .39, 0),
        ('Antifouling', '#624645', .78, .12, 0),
        ('Deck', '#4e565c', .86, .07, 0),
        ('Marking', '#ebe9df', .71, 0, 0),
        ('Safety', '#d2a64f', .70, 0, 0),
        ('Glass', '#2f515c', .21, .27, 0),
        ('GlowDeck', '#bde7da', .29, .03, 2.35),
    ]}
    body = fp.Builder()
    sectional_hull(body, m)
    outline = flight_deck(body, m)
    wires = runway(body, m)
    deck_operations(body, m)
    galleries(body, m)
    hull_fittings(body, m)
    pivot = island(body, m)
    root = fp.node('Body', body)
    fp.node('Radar', radar_array(pivot, m), pivot=pivot, parent=root)
    for i, loc in enumerate(wires, 1):
        fp.empty(f'Wire_{i}', loc, parent=root, axis=(1, .155, 0))
    fp.empty('Catapult_1', (-6.8, 65, DECK_Z), parent=root)
    fp.empty('Catapult_2', (11.5, 52, DECK_Z), parent=root)
    fp.empty('Spawn', (8.5, 30, DECK_Z), parent=root)
    slab = fp.Builder().prism(outline, 2.75, fp.mat('Collision', '#ff00ff'), loc=(0, 0, 16.625))
    fp.node('Col_1', slab, parent=root)
    fp.collision_box(2, (13.8, 36.3, 16.45), (28.3, 4.0, 26.225), parent=root)
    fp.finish('carrier')


if __name__ == '__main__':
    carrier()
