"""Desert village, lakeside hotel and salt deposits for Packet Squadron."""
import math
import os
import random
import sys

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def face(body, points, material):
    verts = [body.bm.verts.new(point) for point in points]
    body.bm.faces.new(verts).material_index = body._mi(material)


def quad(body, point, u0, u1, v0, v1, depth, material):
    face(body, [point(u0, v0, depth), point(u1, v0, depth),
                point(u1, v1, depth), point(u0, v1, depth)], material)


def wall(body, origin, direction, width, bands, stone, reveal, courses=None):
    """Build a wall in horizontal bands with true recessed panes and doors.

    Openings are (centre, width, inset material, mullion material or None).
    The cross product of U and Z points out of the wall.
    """
    x, y = origin
    dx, dy = direction

    def point(u, z, d):
        return x + dx * u + dy * d, y + dy * u - dx * d, z

    def blank(left, right, lo, hi):
        if courses is None or right - left < 1.05:
            quad(body, point, left, right, lo, hi, 0, stone)
            return
        joint, accents = courses
        bottom = lo
        for j in range(math.ceil((hi - lo) / .76)):
            top = min(hi, lo + (j + 1) * .76)
            if hi - top < .10:
                top = hi
            if top - bottom < .001:
                break
            if top < hi:
                quad(body, point, left, right, top - .025, top, 0, joint)
            stone_top = top - .025 if top < hi else top
            if j % 3 == 1 and right - left > 2.1:
                start = left + (.44 if j % 2 else .82)
                end = start + min(1.1, (right - left) * .32)
                quad(body, point, left, start, bottom, stone_top, 0, stone)
                quad(body, point, start, end, bottom, stone_top, 0, accents)
                quad(body, point, end, right, bottom, stone_top, 0, stone)
            else:
                quad(body, point, left, right, bottom, stone_top, 0, stone)
            bottom = top

    for lo, hi, openings in bands:
        cursor = -width / 2
        for centre, span, panel, mullion in sorted(openings):
            left, right = centre - span / 2, centre + span / 2
            blank(cursor, left, lo, hi)
            outer = [point(left, lo, 0), point(right, lo, 0),
                     point(right, hi, 0), point(left, hi, 0)]
            d = min(.23, span * .22)
            inset = .045
            low, high = lo + inset, hi - inset
            a, b = left + inset, right - inset
            inner = [point(a, low, -d), point(b, low, -d),
                     point(b, high, -d), point(a, high, -d)]
            for k in range(4):
                n = (k + 1) % 4
                face(body, [outer[k], outer[n], inner[n], inner[k]], reveal)
            if isinstance(panel, tuple):
                for t0, t1, mat in panel:
                    quad(body, point, a + (b - a) * t0, a + (b - a) * t1,
                         low, high, -d, mat)
            elif mullion is None:
                face(body, inner, panel)
            else:
                bar = min(.045, span * .07)
                for u0, u1, mat in ((a, centre - bar, panel),
                                    (centre - bar, centre + bar, mullion),
                                    (centre + bar, b, panel)):
                    quad(body, point, u0, u1, low, high, -d, mat)
            cursor = right
        blank(cursor, width / 2, lo, hi)


def window_row(base, top, bottom, head, openings):
    return [(base, bottom, ()), (bottom, head, openings), (head, top, ())]


def shell(body, bounds, base, top, material, roof, reveal, layouts, courses=None):
    x0, x1, y0, y1 = bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    sides = [((cx, y1), (-1, 0), x1 - x0), ((x1, cy), (0, 1), y1 - y0),
             ((cx, y0), (1, 0), x1 - x0), ((x0, cy), (0, -1), y1 - y0)]
    for side, bands in zip(sides, layouts):
        wall(body, *side, bands or [(base, top, ())], material, reveal, courses)
    face(body, [(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)], roof)


def coping(body, bounds, base, top, thickness, masonry, cap):
    """Open rectangular parapet with a continuous, slightly overhung coping."""
    x0, x1, y0, y1 = bounds

    def loop(inset, z):
        return [(x0 + inset, y0 + inset, z), (x1 - inset, y0 + inset, z),
                (x1 - inset, y1 - inset, z), (x0 + inset, y1 - inset, z)]

    loops = [loop(0, base), loop(0, top - .15), loop(-.045, top - .15),
             loop(-.045, top - .045), loop(0, top), loop(thickness, top),
             loop(thickness + .045, top - .045), loop(thickness + .045, top - .15),
             loop(thickness, top - .15), loop(thickness, base)]
    for i, (a, b) in enumerate(zip(loops, loops[1:])):
        for k in range(4):
            n = (k + 1) % 4
            face(body, [a[k], a[n], b[n], b[k]], masonry if i in (0, 8) else cap)


def house_palette():
    return [fp.mat('Limestone', '#c7ad89', .88),
            fp.mat('CutStone', '#b9a081', .88),
            fp.mat('Mortar', '#ad987d', .95),
            fp.mat('Stucco', '#dfc7a3', .87),
            fp.mat('RoofGravel', '#ad9476', .96),
            fp.mat('CopingStone', '#e8d6b8', .83),
            fp.mat('Glass', '#354c50', .31, .10),
            fp.mat('Cedar', '#695043', .74),
            fp.mat('Galvanized', '#aeb4ad', .46, .50),
            fp.mat('SolarAbsorber', '#243b4b', .29, .32)]


def house_desert_a():
    fp.reset()
    stone, cut, joint, stucco, gravel, cap, glass, wood, metal, solar = house_palette()
    body = fp.Builder()
    body.box((10, 10, .23), (0, 0, .115), cut, bevel=.05)
    bounds = (-4.82, 4.82, -4.66, 4.52)
    base, roof = .22, 5.27
    front = [(base, 2.72, ((.25, 1.35, wood, None),)),
             (2.72, 3.19, ()),
             (3.19, 4.64, ((-2.50, 1.48, glass, wood), (2.69, 1.48, glass, wood))),
             (4.64, roof, ())]
    east = window_row(base, roof, 2.05, 3.67, ((-.86, 1.29, glass, None),))
    rear = window_row(base, roof, 2.22, 3.67, ((-2.34, 1.3, glass, None),
                                               (2.23, 1.3, glass, None)))
    west = window_row(base, roof, 2.00, 3.44, ((1.14, 1.28, glass, None),))
    shell(body, bounds, base, roof, stone, gravel, cut, (front, east, rear, west), (joint, stucco))
    coping(body, bounds, roof, 6.00, .35, stone, cap)
    body.box((1.73, .44, .11), (-.25, 4.55, .29), cap, bevel=.024)
    body.box((1.82, .58, .18), (-.25, 4.71, 2.85), cap, bevel=.031)
    for x in (-2.69, 2.50):
        body.box((1.58, .19, .11), (x, 4.54, 3.16), cap)

    # Thermosiphon heater. The tank and the absorber share the same two frames.
    for x in (.20, 1.82):
        body.box((.14, .14, .95), (x, -.79, 5.72), metal)
        body.box((.14, .14, .30), (x, .96, 5.40), metal)
        body.box((.15, 1.94, .12), (x, .14, 5.86), metal, rot=(-.365, 0, 0))
        body.box((.19, .18, .37), (x, -.79, 6.36), metal)
    plate_y, plate_z, tilt = .17, 5.95, -.365
    body.box((2.22, 1.95, .105), (1.01, plate_y, plate_z), metal,
             rot=(tilt, 0, 0), bevel=.021)
    for x in (.49, 1.53):
        body.box((1.01, 1.80, .034), (x, plate_y + .023, plate_z + .054), solar,
                 rot=(tilt, 0, 0))
    body.cylinder(.32, 2.44, (1.01, -.80, 6.63), metal, (0, math.pi / 2, 0), segments=12)
    body.beam((2.11, -.82, 6.61), (2.11, -.64, 6.27), .044, metal, segments=6)
    body.box((.81, .72, .42), (-2.79, -2.89, 5.46), stucco, bevel=.045)
    body.box((.91, .82, .115), (-2.79, -2.89, 5.71), cap, bevel=.025)
    fp.node('Body', body)
    fp.finish('house_desert_a')


def house_desert_b():
    fp.reset()
    stone, cut, _, stucco, gravel, cap, glass, wood, metal, _ = house_palette()
    body = fp.Builder()
    body.box((14, 10, .24), (0, 0, .12), cut, bevel=.05)
    base, deck = .22, 3.60
    bounds = (-6.78, 6.78, -4.79, 4.67)
    front = [(base, 2.64, ((-3.64, 2.03, glass, wood), (.75, 1.40, wood, None),
                           (4.13, 2.27, glass, wood))), (2.64, deck, ())]
    east = window_row(base, deck, 1.34, 2.65, ((.63, 1.65, glass, wood),))
    rear = window_row(base, deck, 1.34, 2.63, ((-4.1, 1.7, glass, None),
                                               (.5, 1.5, glass, None), (3.85, 1.5, glass, None)))
    west = window_row(base, deck, 1.34, 2.63, ((-1.25, 2.12, glass, wood),))
    shell(body, bounds, base, deck, stone, gravel, cut, (front, east, rear, west))
    coping(body, bounds, deck, 4.26, .28, stucco, cap)

    upper = (-6.08, 1.48, -3.92, 3.78)
    roof = 7.28
    upper_front = window_row(deck, roof, 4.65, 6.47, ((-2.21, 1.62, glass, wood),
                                                      (2.14, 1.62, glass, wood)))
    upper_east = [(deck, deck + .10, ()), (deck + .10, 6.10, ((.68, 1.32, glass, wood),)),
                  (6.10, roof, ())]
    upper_rear = window_row(deck, roof, 4.77, 6.30, ((-1.96, 1.52, glass, None),
                                                    (1.96, 1.52, glass, None)))
    upper_west = window_row(deck, roof, 4.56, 6.29, ((-.86, 1.35, glass, None),))
    shell(body, upper, deck, roof, stucco, gravel, cut,
          (upper_front, upper_east, upper_rear, upper_west))
    coping(body, upper, roof, 7.91, .31, stucco, cap)
    body.box((1.28, .91, .38), (-4.51, -2.52, 7.44), stone, bevel=.06)
    body.box((.78, .36, .055), (-4.51, -2.48, 7.65), metal)
    body.box((1.89, .58, .115), (-.75, 4.71, .279), cap, bevel=.025)

    for x in (2.12, 6.04):
        body.box((.23, 6.61, .23), (x, -.26, 6.23), wood, bevel=.026)
        for y in (-3.24, 2.72):
            body.box((.35, .35, .22), (x, y, 3.69), stone, bevel=.035)
            body.box((.21, .21, 2.53), (x, y, 4.94), wood)
    for j in range(12):
        body.box((4.64, .125, .145), (4.08, -3.48 + .585 * j, 6.405), wood)
    fp.node('Body', body)
    fp.finish('house_desert_b')


def house_desert_c():
    fp.reset()
    stone, cut, joint, stucco, gravel, cap, glass, wood, _, _ = house_palette()
    body = fp.Builder()
    body.box((8.0, 14.0, .22), (0, 0, .11), cut, bevel=.06)
    bounds = (-3.82, 3.82, -6.76, -.22)
    base, roof = .20, 4.88
    front = [(base, .28, ()),
             (.28, 2.63, ((-.20, 1.53, wood, None), (2.55, 1.29, glass, wood))),
             (2.63, 3.05, ()), (3.05, 4.03, ((-2.25, 1.22, glass, None),)), (4.03, roof, ())]
    east = window_row(base, roof, 1.97, 3.49, ((.30, 1.63, glass, wood),))
    rear = window_row(base, roof, 1.97, 3.49, ((-2.09, 1.34, glass, None),
                                               (2.09, 1.34, glass, None)))
    west = window_row(base, roof, 2.18, 3.67, ((-.45, 1.33, glass, None),))
    shell(body, bounds, base, roof, stucco, gravel, cut, (front, east, rear, west))
    coping(body, bounds, roof, 5.60, .32, stucco, cap)
    body.box((.61, .66, .99), (2.58, -5.07, 5.34), stone, bevel=.050)
    body.box((.75, .80, .14), (2.58, -5.07, 5.89), cap, bevel=.041)
    body.box((2.05, .61, .19), (.20, -.08, 2.82), cap, bevel=.038)

    # Two continuous L walls leave a wide, open approach to the courtyard.
    for sign in (-1, 1):
        outline = [(.99, 6.86), (3.79, 6.86), (3.79, -.27),
                   (3.48, -.27), (3.48, 6.46), (.99, 6.46)]
        body.prism([(sign * x, y) for x, y in outline], 2.18, stone, (0, 0, 1.29))
        cap_outline = [(.96, 6.91), (3.87, 6.91), (3.87, -.25),
                       (3.43, -.25), (3.43, 6.41), (.96, 6.41)]
        body.prism([(sign * x, y) for x, y in cap_outline], .13, cap,
                   (0, 0, 2.425), bevel=.036)
    for y in (1.1, 2.3, 3.5, 4.7, 5.9):
        body.box((1.62, 1.13, .055), (.12, y, .237), cap)
    body.box((.66, 2.92, .45), (-3.24, 3.08, .425), stone, bevel=.039)
    body.box((.76, 3.08, .12), (-3.24, 3.08, .680), cap, bevel=.036)
    body.box((.53, 1.50, .36), (3.28, 4.77, .39), cut, bevel=.042)
    body.box((.58, 1.59, .12), (3.28, 4.77, .60), cap, bevel=.030)
    # Small, darker service paving inside the gate.
    body.box((1.90, .39, .071), (0, 6.67, .245), joint)
    fp.node('Body', body)
    fp.finish('house_desert_c')


def water_tower():
    fp.reset()
    concrete = fp.mat('Concrete', '#b8ad9c', .91)
    footing = fp.mat('Footing', '#958a7b', .91)
    rim = fp.mat('RimConcrete', '#d1c7b6', .87)
    steel = fp.mat('Galvanized', '#8b9390', .49, .53)
    door = fp.mat('ServiceSteel', '#5e6962', .59, .28)
    body = fp.Builder()
    body.lathe([(2.12, 0), (2.22, .10), (2.22, .32), (2.09, .46)], footing, segments=16)
    # Bell-shaped underside and its slender support are one continuous shell.
    profile = [(1.72, .43), (1.50, 1.33), (1.19, 13.80), (1.26, 15.43),
               (1.57, 16.34), (2.25, 17.28), (3.13, 18.09), (4.03, 18.92),
               (4.69, 19.80), (4.93, 20.43), (4.96, 21.01), (4.96, 22.19),
               (5.0, 22.24), (5.0, 22.49), (4.93, 22.56), (4.88, 22.85),
               (4.40, 23.19), (3.11, 23.48), (.62, 23.62)]
    segments = 20
    rings = [[body.bm.verts.new((r * math.cos(a), r * math.sin(a), z))
              for a in (math.tau * k / segments for k in range(segments))] for r, z in profile]
    for band, (lower, upper) in enumerate(zip(rings, rings[1:])):
        for k in range(segments):
            n = (k + 1) % segments
            panel = body.bm.faces.new((lower[k], lower[n], upper[n], upper[k]))
            panel.smooth = True
            panel.material_index = body._mi(rim if 11 <= band <= 13 else concrete)
    for cap_ring in (list(reversed(rings[0])), rings[-1]):
        body.bm.faces.new(cap_ring).material_index = body._mi(concrete)
    body.lathe([(.46, 23.59), (.46, 23.72), (.22, 23.76), (.22, 23.94),
                (.28, 23.95), (.28, 24.0)], steel, segments=10)
    body.box((1.22, .61, 2.30), (0, 1.51, 1.56), rim, bevel=.066)
    body.box((.98, .18, 1.96), (0, 1.80, 1.47), door, bevel=.028)
    body.box((.095, .068, .16), (.315, 1.914, 1.44), steel)
    body.box((1.52, .42, .15), (0, 1.62, .43), rim, bevel=.030)
    body.beam((1.27, -.52, .39), (1.27, -.52, 16.42), .095, steel, 9)
    for z in (5.6, 8.8, 12, 14.9):
        body.box((.31, .155, .14), (1.15, -.52, z), door)
    fp.node('Body', body)
    fp.finish('water_tower')


def balcony(body, half, front, rear, z, rail):
    """Continuous front and rear balustrades with short returns onto the slab."""
    for sign, edge in ((1, front), (-1, rear)):
        y = edge - sign * .17
        points = [(-half, y - sign * 1.22), (-half, y), (half, y),
                  (half, y - sign * 1.22), (half - .09, y - sign * 1.22),
                  (half - .09, y - sign * .09), (-half + .09, y - sign * .09),
                  (-half + .09, y - sign * 1.22)]
        body.prism(points, 1.04, rail, (0, 0, z + .48))


def glazing_strip(span, bays, glass, pier, trim):
    modules = []
    for i in range(bays):
        for lo, hi, material in ((0, .10, pier), (.10, .495, glass),
                                 (.495, .505, trim), (.505, .90, glass), (.90, 1, pier)):
            # Share the pier between adjacent sliding-door pairs.
            if lo == 0 and i:
                continue
            end = i + hi + (.10 if hi == 1 and i < bays - 1 else 0)
            modules.append(((i + lo) / bays, end / bays, material))
    return ((0, span, tuple(modules), None),)


def balcony_slab(body, half, front, rear, z, material):
    rings = []
    for inset, height in ((.08, 0), (0, .08), (0, .30), (.08, .38)):
        x = half - inset
        y0, y1 = rear + inset, front - inset
        rings.append([(-x, y0, z + height), (x, y0, z + height),
                      (x, y1, z + height), (-x, y1, z + height)])
    body.skin(rings, material, smooth=False)


def hotel_level(body, z, half, front, rear, bays, m):
    white, _, deck, glass, recess, trim, rail = m
    balcony_slab(body, half + .38, front + 1.715, rear - 1.715, z, white)
    balcony(body, half + .22, front + 1.715, rear - 1.715, z + .38, rail)
    base, top = z + .36, z + 3.625
    front_windows = glazing_strip(2 * half - 1.8, bays, glass, white, trim)
    back_windows = glazing_strip(2 * half - 2.5, bays // 2, glass, white, trim)
    front_row = window_row(base, top, z + .67, z + 3.16, front_windows)
    rear_row = window_row(base, top, z + .86, z + 3.11, back_windows)
    side_row = window_row(base, top, z + 1.0, z + 3.09,
                          ((0, 3.25, glass, None),))
    shell(body, (-half, half, rear, front), base, top, white, deck, recess,
          (front_row, side_row, rear_row, side_row))


def resort_hotel():
    fp.reset()
    white = fp.mat('WhiteRender', '#e9e7df', .78)
    limestone = fp.mat('PodiumStone', '#c6b9a8', .85)
    deck = fp.mat('TerraceDeck', '#ccc7ba', .90)
    glass = fp.mat('Glass', '#43626c', .28, .15)
    recess = fp.mat('WindowReveal', '#9f9f96', .74)
    trim = fp.mat('AnodizedAluminum', '#b1b8b5', .43, .49)
    rail = fp.mat('FrostedBalustrade', '#8ea6ad', .43, .12)
    m = white, limestone, deck, glass, recess, trim, rail
    body = fp.Builder()
    body.box((60, 24, .24), (0, 0, .12), limestone, bevel=.09)
    base, top = .22, 4.525
    front = window_row(base, top, .46, 3.75,
                       ((-22, 5.1, glass, trim), (-12, 6.0, glass, trim),
                        (0, 7.5, glass, trim), (12, 6.0, glass, trim),
                        (22, 5.1, glass, trim)))
    rear = window_row(base, top, .76, 3.41,
                      ((-18, 6.6, glass, trim), (0, 6.6, glass, trim), (18, 6.6, glass, trim)))
    sides = window_row(base, top, 1.14, 3.49, ((-4.3, 3.3, glass, trim), (4.3, 3.3, glass, trim)))
    shell(body, (-29.65, 29.65, -11.65, 10.35), base, top, limestone, deck, recess,
          (front, sides, rear, sides))
    balcony_slab(body, 29.95, 11.79, -11.83, 4.40, white)
    body.box((10.65, 2.18, .34), (0, 10.75, 3.92), white, bevel=.068)
    pier_outline = [(-.16, -.23), (.16, -.23), (.20, -.19), (.20, .19),
                    (.16, .23), (-.16, .23), (-.20, .19), (-.20, -.19)]
    for x in (-4.87, 4.87):
        body.prism(pier_outline, 3.59, limestone, (x, 11.56, 2.00))

    # Each tier sets back on all four sides, with a deeper deck on the lake face.
    for z0, half, front_y, rear_y, bays in ((4.5, 28.0, 8.25, -8.60, 10),
                                          (15.3, 22.7, 6.50, -7.20, 8),
                                          (26.1, 16.8, 4.95, -5.65, 6)):
        for level in range(3):
            hotel_level(body, z0 + 3.6 * level, half, front_y, rear_y, bays, m)
    for z, half, front_y, rear_y in ((15.19, 28.35, 9.65, -9.96),
                                    (25.99, 23.05, 7.9, -8.6)):
        balcony_slab(body, half, front_y, rear_y, z, deck)

    body.box((34.46, 11.46, .44), (0, -.35, 37.12), white, bevel=.12)
    coping(body, (-16.99, 16.99, -5.90, 5.2), 37.34, 38.14, .24, white, limestone)
    plant = (-5.66, 5.66, -4.00, -.12)
    shell(body, plant, 37.33, 39.40, white, deck, recess,
          (window_row(37.33, 39.40, 38.06, 38.9, ((0, 4.96, recess, trim),)), (), (), ()))
    body.box((11.60, 4.16, .33), (0, -2.06, 39.54), white, bevel=.09)
    for x in (-11.3, 10.9):
        body.box((2.50, 1.64, .63), (x, -.85, 37.63), limestone, bevel=.045 if x < 0 else 0)
    fp.node('Body', body)
    fp.finish('resort_hotel')


def salt_mound(body, rng, centre, radii, height, segments, materials):
    """Nonuniform, flattened strata with broken crystalline faces on the shoulders."""
    crust, salt, white, cleft = materials
    x, y = centre
    rx, ry = radii
    phase = rng.uniform(0, math.tau)
    angles = [phase + math.tau * i / segments + rng.uniform(-.16, .16) for i in range(segments)]
    edge = [rng.uniform(.87, 1.14) for _ in angles]
    profiles = [(1, .06), (.87, .20), (.68, .46), (.42, .76), (.18, 1.0)]
    dx, dy = rng.uniform(-.22, .22) * rx, rng.uniform(-.22, .22) * ry
    rings = []
    for i, (scale, rise) in enumerate(profiles):
        ring = []
        for k, angle in enumerate(angles):
            r = scale * edge[k] * rng.uniform(.91, 1.08)
            a = angle + rng.uniform(-.12, .12)
            z = rise * height if i == 0 else rise * height + rng.uniform(-.06, .06) * height
            ring.append(body.bm.verts.new((x + dx * rise + r * rx * math.cos(a),
                                          y + dy * rise + r * ry * math.sin(a), z)))
        rings.append(ring)
    for level, (lower, upper) in enumerate(zip(rings, rings[1:])):
        for i in range(segments):
            j = (i + 1) % segments
            main = (crust, salt, salt, white)[level]
            variation = cleft if level in (0, 2) and rng.random() < .20 else main
            for verts, material in (((lower[i], lower[j], upper[j]), main),
                                    ((lower[i], upper[j], upper[i]), variation)):
                body.bm.faces.new(verts).material_index = body._mi(material)
    peak = body.bm.verts.new((x + dx * 1.06, y + dy * 1.06, height * 1.07))
    for i, vertex in enumerate(rings[-1]):
        triangle = (vertex, rings[-1][(i + 1) % segments], peak)
        body.bm.faces.new(triangle).material_index = body._mi(white)
    return tuple(rings[3][i].co.copy() for i in (0, segments // 3))


def salt_formation():
    fp.reset()
    crust = fp.mat('BrineCrust', '#d6cfc1', .94)
    salt = fp.mat('Salt', '#eee8da', .84)
    white = fp.mat('FreshHalite', '#faf7ef', .62)
    cleft = fp.mat('CrystalCleft', '#c2bcad', .85)
    body = fp.Builder()
    rng = random.Random(79)
    # Thin, irregular evaporite apron from which the mounds emerge.
    contour = [(-9.85, -1.82), (-9.22, -5.26), (-7.13, -7.8), (-4.38, -8.03),
               (-1.21, -9.63), (2.11, -9.37), (4.54, -8.18), (7.7, -7.14),
               (9.44, -4.36), (9.88, -.85), (9.42, 3.44), (7.72, 5.88),
               (5.21, 6.84), (2.82, 8.58), (-.28, 9.84), (-3.93, 9.13),
               (-7.15, 7.48), (-8.77, 5.48), (-8.61, 2.94), (-9.52, 1.18)]
    body.skin([[(x * .985, y * .985, 0) for x, y in contour],
               [(x, y, .075) for x, y in contour],
               [(x * .974, y * .974, .18) for x, y in contour]], crust, smooth=False)
    crystals = [(-7.36, -.88, .25, .37), (6.77, -5.19, .32, .47)]
    for centre, radii, height, size in (((-2.57, .56), (4.25, 3.51), 2.79, .75),
                                         ((4.39, 2.12), (2.95, 2.61), 2.29, .63),
                                         ((2.29, -4.26), (3.00, 2.52), 1.98, .59),
                                         ((-4.83, -4.74), (2.19, 1.57), 1.38, .49),
                                         ((-4.95, 5.65), (2.27, 1.66), 1.48, .50),
                                         ((6.57, -1.26), (1.43, 1.17), 1.08, .40),
                                         ((1.29, 6.28), (2.18, 1.35), 1.28, .46)):
        segments = 8 if height > 1.8 else 7
        anchors = salt_mound(body, rng, centre, radii, height, segments, (crust, salt, white, cleft))
        for j, (x, y, z) in enumerate(anchors[:2 if segments == 8 else 1]):
            # Halite's cubic habit shows through the crust along the shoulder.
            crystals.append((x, y, z - .06 * size, size * (1 - .24 * j)))
    for i, (x, y, z, size) in enumerate(crystals):
        body.box((size, size * .85, size * .88), (x, y, z), white if i % 4 else salt,
                 rot=(rng.uniform(-.22, .22), rng.uniform(-.24, .24), rng.uniform(-1.3, 1.3)),
                 bevel=.04 if i == 2 else 0)
    fp.node('Body', body)
    fp.finish('salt_formation')


if __name__ == '__main__':
    house_desert_a()
    house_desert_b()
    house_desert_c()
    water_tower()
    resort_hotel()
    salt_formation()
