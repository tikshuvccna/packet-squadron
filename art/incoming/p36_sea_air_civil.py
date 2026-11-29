"""Six original civil scenery assets for Packet Squadron."""

import math
import os
import sys

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def ring_surface(builder, rings, material_at, bottom=None, top=None, smooth=True):
    """Join oriented sections, sharing vertices across material boundaries."""
    vertices = [[builder.bm.verts.new(point) for point in ring] for ring in rings]
    count = len(vertices[0])
    for level, (low, high) in enumerate(zip(vertices, vertices[1:])):
        for index in range(count):
            next_index = (index + 1) % count
            face = builder.bm.faces.new((low[index], low[next_index],
                                         high[next_index], high[index]))
            face.material_index = builder._mi(material_at(level, index))
            face.smooth = smooth
    for ring, material in ((vertices[0][::-1], bottom), (vertices[-1], top)):
        if material is not None:
            builder.bm.faces.new(ring).material_index = builder._mi(material)


def hull(builder, stations, hull_paint, boot, antifoul, deck):
    # Stations are stern to bow: y, sheer half-width, deck height, keel height, flatness.
    # The two middle chine heights define the continuous stripe around the waterline.
    sections = []
    for y, width, sheer, keel, flatness in stations:
        sections.append([(x * width, y, z) for x, z in (
            (-1, sheer), (1, sheer), (.98, (sheer + .18) / 2), (.94, .18),
            (.925, -.22), (.81, .65 * keel), (flatness, keel),
            (-flatness, keel), (-.81, .65 * keel), (-.925, -.22),
            (-.94, .18), (-.98, (sheer + .18) / 2),
        )])
    bands = (deck, hull_paint, hull_paint, boot, antifoul, antifoul,
             antifoul, antifoul, antifoul, boot, hull_paint, hull_paint)
    ring_surface(builder, sections, lambda level, edge: bands[edge], hull_paint, hull_paint)


def chamfered_plan(width, aft, fore, cut):
    return [(-width + cut, aft), (width - cut, aft), (width, aft + cut),
            (width, fore - cut), (width - cut, fore), (-width + cut, fore),
            (-width, fore - cut), (-width, aft + cut)]


def cabin(builder, plan, levels, panes, wall, glass, roof):
    """Window bands share their wall vertices. Levels set z, plan scale, and Y offset."""
    outline = []
    glazing = []
    for index, (x, y) in enumerate(plan):
        other_x, other_y = plan[(index + 1) % len(plan)]
        count = panes[index]
        if not count:
            outline.append((x, y))
            glazing.append(False)
            continue
        outline.append((x, y))
        glazing.append(False)
        for pane in range(count):
            for position, is_glass in ((.10, True), (.90, False)):
                t = (pane + position) / count
                outline.append((x + t * (other_x - x), y + t * (other_y - y)))
                glazing.append(is_glass)

    center_y = (min(y for _, y in plan) + max(y for _, y in plan)) / 2
    rings = [[(x * scale, center_y + (y - center_y) * scale + shift, z)
              for x, y in outline] for z, scale, shift, _ in levels]

    def panel(level, edge):
        return glass if levels[level][3] and glazing[edge] else wall

    ring_surface(builder, rings, panel, top=roof, smooth=False)


def rail(builder, points, material, height, radius, segments=5):
    for x, y, z in points:
        builder.beam((x, y, z - .035), (x, y, z + height), radius * .86, material, segments=segments)
    for start, end in zip(points, points[1:]):
        builder.beam((start[0], start[1], start[2] + height),
                     (end[0], end[1], end[2] + height), radius, material, segments=segments)


def bow_rail(builder, points, material, height, radius):
    rail(builder, points + [(-x, y, z) for x, y, z in points[-2::-1]], material, height, radius)


def cargo_ship():
    fp.reset()
    navy = fp.mat('Paint', '#233b4b', .62, .25)
    antifoul = fp.mat('Antifoul', '#964136', .74, .07)
    boot = fp.mat('BootStripe', '#262b30', .72)
    deck = fp.mat('WeatherDeck', '#626665', .79, .10)
    white = fp.mat('Paint2', '#e2ded0', .56, .12)
    glass = fp.mat('Glass', '#253d49', .28, .18)
    cargo = [fp.mat('OxideContainer', '#a04a3a', .72, .13),
             fp.mat('BlueContainer', '#426589', .66, .17),
             fp.mat('SandContainer', '#b79463', .76, .10),
             fp.mat('JadeContainer', '#527877', .67, .15)]

    body = fp.Builder()
    hull(body, [(-90, 7.8, 8.4, -2.4, .38), (-86, 11.9, 8.4, -4.8, .49),
                (-77, 14.1, 8.4, -6.6, .61), (-61, 15, 8.4, -7.1, .69),
                (-36, 15, 8.4, -7.2, .71), (30, 15, 8.4, -7.2, .71),
                (52, 14.9, 8.4, -7.1, .65), (66, 12.9, 8.7, -6.7, .57),
                (76, 8.9, 9.4, -5.7, .46), (83, 4.8, 10.5, -4.6, .37),
                (88, 1.9, 11.8, -3.3, .27), (90, .32, 12, -2.0, .30)],
         navy, boot, antifoul, deck)

    # ISO-width stacks on individual hatch covers, with offset heights by bay.
    for bay in range(8):
        y = -31.5 + 12.7 * bay
        spread = 10 if bay < 7 else 8
        body.box((spread * 2.65 + .45, 12.28, .62), (0, y, 8.62), boot, bevel=.12)
        for column in range(spread):
            x = (column - (spread - 1) / 2) * 2.65
            rows = 2 + (bay + column // 3) % 2 + int(1 <= column < spread - 1 and bay in (1, 3, 4, 5))
            paint = [cargo[(bay * 3 + (column + level) // 2 + level) % len(cargo)]
                     for level in range(rows)]
            foot = 8.91
            outline = [(x - 1.22, y - 6.03), (x + 1.22, y - 6.03),
                       (x + 1.22, y + 6.03), (x - 1.22, y + 6.03)]
            rings = [[(u, v, foot + row * 2.59) for u, v in outline] for row in range(rows + 1)]
            ring_surface(body, rings, lambda level, edge: paint[level], top=paint[-1], smooth=False)
            if column in (0, spread - 1) and bay in (0, 1, 3, 5, 7):
                side = -1 if column == 0 else 1
                outer_x = x + side * 1.22
                for rib in range(7):
                    cy = y - 5.1 + 1.7 * rib
                    low = foot + (rows - 1) * 2.59 + .17
                    high = low + 2.24
                    rib_profile = [(outer_x, cy - .075), (outer_x + side * .075, cy),
                                   (outer_x, cy + .075)]
                    base, peak = [[body.bm.verts.new((u, v, z)) for u, v in rib_profile]
                                  for z in (low, high)]
                    for edge in range(2):
                        face = (base[edge], base[edge + 1], peak[edge + 1], peak[edge])
                        body.bm.faces.new(face if side > 0 else face[::-1]).material_index = body._mi(paint[-1])
                    for cap in (base[::-1], peak):
                        body.bm.faces.new(cap if side > 0 else cap[::-1]).material_index = body._mi(paint[-1])

    body.box((24.9, 27.0, 5.4), (0, -53, 11.0), white, bevel=.45)
    body.box((19.8, 15.3, 10.4), (0, -51.8, 18.4), white, bevel=.35)
    cabin(body, chamfered_plan(12.7, -60.6, -41.4, 1.7),
          [(22.9, .94, -.3, False), (24.5, 1, 0, True), (27.0, 1.025, .3, False),
           (27.8, 1.04, .3, False)], (3, 1, 3, 1, 7, 1, 3, 1), white, glass, deck)
    body.box((6.5, 5.1, 6.0), (0, -63.4, 16.1), navy, bevel=.65, taper=(.82, .84))
    body.box((5.32, 4.32, .48), (0, -63.4, 19.1), boot, bevel=.14)
    for x in (-1.18, 1.18):
        body.cylinder(.54, .66, (x, -63.4, 19.57), boot, segments=8)
        body.box((2.2, 1.65, .63), (x * 3.5, -55.4, 28.03), white, bevel=.1)
    body.beam((0, -48.5, 27.65), (0, -48.5, 32.7), .27, white, segments=8, radius2=.12)
    body.beam((-2.80, -48.5, 30.3), (2.80, -48.5, 30.3), .12, white)
    body.box((3.8, .44, .36), (0, -48.5, 32.05), white, bevel=.08)
    for side in (-1, 1):
        body.box((1.7, 2.9, .87), (side * 3.65, 72.0, 9.43), boot, bevel=.15)
        body.cylinder(.40, .65, (side * 3.65, 72, 10.04), white, segments=8)
    bow_rail(body, [(12.4, 65.5, 8.69), (8.58, 75.8, 9.38), (4.50, 82.9, 10.48),
                    (1.60, 87.8, 11.73), (0, 89.6, 11.95)], white, .91, .09)
    body.beam((0, 77.8, 9.55), (0, 77.8, 15.1), .19, white, segments=8, radius2=.075)
    root = fp.node('Body', body)
    fp.collision_box(1, (28, 170, 24), (0, -2, 5), parent=root)
    fp.finish('cargo_ship')


def ferry():
    fp.reset()
    white = fp.mat('Paint', '#edece4', .48, .12)
    trim = fp.mat('Paint2', '#226a7e', .55, .17)
    keel = fp.mat('Antifoul', '#293c47', .69, .10)
    glass = fp.mat('Glass', '#213d4b', .28, .20)
    deck = fp.mat('Deck', '#788b8b', .72, .06)
    metal = fp.mat('Rails', '#c9ceca', .46, .38)
    rescue = fp.mat('Safety', '#cf6536', .67)

    body = fp.Builder()
    hull(body, [(-25, 5.1, 3.2, -1.4, .44), (-23.2, 6.9, 3.2, -2.1, .53),
                (-18, 7.8, 3.2, -2.5, .58), (-9, 8, 3.2, -2.65, .61),
                (3, 7.9, 3.2, -2.65, .58), (11, 7.15, 3.2, -2.55, .49),
                (17, 5.7, 3.35, -2.35, .40), (21.4, 3.6, 3.65, -1.88, .30),
                (24, 1.6, 4.1, -1.45, .25), (25, .16, 4.34, -1.12, .25)],
         white, trim, keel, deck)
    cabin(body, chamfered_plan(6.6, -19.1, 14.6, 2.5),
          [(3.15, 1, 0, False), (4.02, 1, 0, True), (5.67, 1, 0, False),
           (6.38, .985, 0, False)], (4, 1, 12, 1, 5, 1, 12, 1), white, glass, deck)
    body.prism(chamfered_plan(6.62, -19.0, 14.3, 2.5), .26, trim, loc=(0, 0, 6.40), bevel=.045)
    cabin(body, chamfered_plan(5.94, -13.5, 12.7, 2),
          [(6.49, 1, 0, False), (7.24, 1, 0, True), (8.63, 1, 0, False),
           (9.40, .98, -.15, False)], (3, 1, 9, 1, 4, 1, 9, 1), white, glass, deck)
    body.prism(chamfered_plan(6.02, -14.1, 12.9, 2), .27, white, loc=(0, 0, 9.43), bevel=.065)
    cabin(body, chamfered_plan(4.58, 1.6, 11.7, 1.30),
          [(9.47, .96, -.1, False), (10.30, 1, 0, True), (11.68, 1.045, .31, False),
           (12.02, 1.07, .37, False)], (2, 1, 4, 1, 6, 1, 4, 1), white, glass, white)
    body.box((4.1, 4.0, 1.86), (0, -7.4, 10.35), white, bevel=.38, taper=(.8, .82))
    for side in (-1, 1):
        body.beam((side * .88, -7.7, 11.02), (side * .88, -8.03, 12.13), .35, keel, segments=8)
        body.cylinder(.52, 2.6, (side * 4.25, -10.5, 9.88), rescue, (math.pi / 2, 0, 0), segments=10)
        body.box((1.16, 2.82, .34), (side * 4.25, -10.5, 9.67), metal, bevel=.065)
        rail(body, [(side * 3.8, -23.9, 3.2), (side * 5.6, -23.15, 3.2),
                    (side * 6.65, -21.0, 3.2), (side * 7.06, -18.2, 3.2)], metal, .86, .061)
    bow_rail(body, [(5.33, 16.1, 3.32), (3.5, 20.9, 3.61), (1.45, 23.7, 4.04),
                    (0, 24.8, 4.29)], metal, .84, .051)
    body.beam((-3.8, -23.9, 4.06), (3.8, -23.9, 4.06), .064, metal, segments=5)
    body.beam((0, 5.7, 11.98), (0, 5.30, 15.35), .16, metal, segments=8, radius2=.065)
    body.beam((-1.56, 5.48, 13.76), (1.56, 5.48, 13.76), .075, metal, segments=6)
    body.box((1.86, .30, .22), (0, 5.43, 14.64), white, bevel=.052)
    fp.node('Body', body)
    fp.finish('ferry')


def sailboat():
    fp.reset()
    white = fp.mat('Paint', '#e3e6df', .53, .10)
    blue = fp.mat('Paint2', '#284c5d', .60, .12)
    teak = fp.mat('Teak', '#a98763', .80)
    spar = fp.mat('Spars', '#9da9ab', .39, .48)
    glass = fp.mat('Glass', '#28434b', .27, .15)
    cloth = fp.mat('Sailcloth', '#f1ebd9', .84)
    reinforced = fp.mat('SailPanel', '#c9d1ca', .86)

    body = fp.Builder()
    hull(body, [(-6, 1.29, 1.10, -.53, .31), (-4.7, 1.68, 1.09, -.64, .45),
                (-2.7, 1.93, 1.05, -.77, .45), (-.3, 2, 1.05, -.80, .41),
                (2.1, 1.73, 1.14, -.73, .37), (3.9, 1.23, 1.30, -.59, .30),
                (5.22, .62, 1.43, -.49, .25), (6, .065, 1.49, -.40, .25)],
         white, blue, blue, teak)
    body.fin([(-1.98, .34, .62, .13), (-1.74, .49, .81, .14),
              (-.68, .87, 1.25, .15)], blue, n=4)
    body.fin([(-1.2, -4.65, .46, .13), (-.44, -4.45, .69, .13)], blue, n=4)
    cabin(body, chamfered_plan(1.17, -2.42, 2.23, .48),
          [(.95, 1, 0, False), (1.33, 1, 0, True), (1.62, .87, -.15, False),
           (1.77, .80, -.13, False)], (0, 0, 2, 0, 0, 0, 2, 0), white, glass, white)
    body.box((1.55, 1.76, .13), (0, -3.29, 1.095), blue, bevel=.063)
    for side in (-1, 1):
        body.box((.31, 1.86, .22), (side * .91, -3.29, 1.16), white, bevel=.050)
        body.beam((0, 1.04, 10.9), (side * 1.49, .49, 1.04), .019, spar, segments=4)
    rail(body, [(.86, 4.42, 1.35), (.15, 5.81, 1.47), (-.15, 5.81, 1.47),
                (-.86, 4.42, 1.35)], spar, .42, .025, segments=4)
    body.beam((0, 1.13, 1.61), (0, .88, 13.04), .092, spar, segments=8, radius2=.049)
    body.beam((0, 1.11, 2.36), (.43, -4.60, 2.37), .066, spar, segments=6, radius2=.044)
    body.beam((0, .88, 12.93), (0, 5.56, 1.45), .023, spar, segments=5)
    body.beam((0, .88, 12.95), (0, -5.73, 1.08), .018, spar, segments=4)

    # Sections run from luff to leech. A small camber puts shape into the cloth.
    main = [(2.40, 1.05, -4.56, .43, .34), (3.12, 1.04, -4.28, .47, .46),
            (5.12, 1.00, -3.33, .47, .43), (7.62, .94, -2.10, .42, .36),
            (10.19, .89, -.86, .30, .21), (12.82, .85, .62, .063, .022)]
    jib = [(2.54, 5.12, -.24, .32, .22), (3.16, 4.86, -.17, .33, .34),
           (5.54, 3.89, .19, .32, .31), (8.27, 2.78, .49, .25, .23),
           (10.56, 1.85, .77, .16, .14), (12.65, .994, .89, .027, .018)]
    for profile, offset in ((main, 0), (jib, .017)):
        grids = [[body.bm.verts.new((offset + t * tip + bow * math.sin(math.pi * t),
                                   front + t * (rear - front), z)) for t in (0, .25, .5, .75, 1)]
                 for z, front, rear, tip, bow in profile]
        for band, (low, high) in enumerate(zip(grids, grids[1:])):
            for edge in range(4):
                face = body.bm.faces.new((low[edge], low[edge + 1], high[edge + 1], high[edge]))
                face.material_index = body._mi(reinforced if band == 0 else cloth)
                face.smooth = True
    body.beam((.337, -.24, 2.54), (.83, -2.14, 1.07), .016, spar, segments=4)
    fp.node('Body', body)
    fp.finish('sailboat')


def circular_ring(radius, z, count):
    return [(radius * math.cos(math.tau * k / count),
             radius * math.sin(math.tau * k / count), z) for k in range(count)]


def lighthouse():
    fp.reset()
    stucco = fp.mat('Paint', '#e1ded0', .76)
    red = fp.mat('Paint2', '#aa4237', .69, .07)
    stone = fp.mat('Stone', '#92948d', .89)
    bronze = fp.mat('LanternMetal', '#31464a', .50, .36)
    copper = fp.mat('Roof', '#567570', .61, .43)
    glass = fp.mat('Glass', '#91b9b8', .22, .08, alpha=.31)
    light = fp.mat('GlowLamp', '#ffe3a0', .30, .05, emit=3.7)

    body = fp.Builder()
    body.lathe([(6.64, 0), (7, .20), (7, .56), (6.66, .79), (5.48, 1.02)],
               stone, segments=16, smooth=False)
    body.lathe([(4.91, .93), (4.89, 1.70), (4.48, 1.98)], stucco, segments=16)
    shaft = [(4.48, 1.87), (4.39, 3.7), (4.12, 7.7), (3.75, 13.6),
             (3.40, 19.4), (3.10, 25.05), (3.12, 25.57)]
    stripes = (stucco, stucco, red, stucco, red, stucco)
    ring_surface(body, [circular_ring(r, z, 16) for r, z in shaft],
                 lambda level, edge: stripes[level])
    body.lathe([(3.07, 25.23), (3.30, 25.61), (4.12, 26.08), (5.08, 26.37),
                (5.08, 26.83), (4.94, 27.00)], stucco, segments=16)
    body.lathe([(3.09, 26.93), (3.09, 27.30), (2.81, 27.45), (2.77, 27.89)], bronze, segments=12)

    count = 12
    # The lantern glass has open ends inside its sill and roof, with mullions on the corners.
    ring_surface(body, [circular_ring(2.75, z, count) for z in (27.78, 31.55)],
                 lambda level, edge: glass, smooth=False)
    for x, y, _ in circular_ring(2.75, 0, count):
        body.beam((x, y, 27.72), (x, y, 31.63), .096, bronze, segments=4)
    body.lathe([(2.81, 31.43), (3.17, 31.66), (3.17, 31.78), (2.96, 31.99),
                (2.29, 32.86), (1.35, 33.51), (.25, 34.06)], copper, segments=16)
    body.lathe([(.24, 34.02), (.30, 34.20), (.075, 34.60), (.071, 35.0)], bronze, segments=8)

    for x, y, _ in circular_ring(4.74, 27, 12):
        body.beam((x, y, 26.94), (x, y, 28.17), .065, bronze, segments=4)
    for z, width in ((27.52, .043), (28.16, .061)):
        profile = [(4.74 - width, z - width), (4.74 + width, z - width),
                   (4.74 + width, z + width), (4.74 - width, z + width)]
        ring_surface(body, [circular_ring(r, h, 12) for r, h in profile + profile[:1]],
                     lambda level, edge: bronze, smooth=False)

    arch = [(-.69, 0), (.69, 0), (.69, 1.59), (.54, 1.95), (.28, 2.16),
            (0, 2.25), (-.28, 2.16), (-.54, 1.95), (-.69, 1.59)]
    body.prism(arch, .29, bronze, loc=(0, 4.35, 1.66), rot=(math.pi / 2, 0, 0), bevel=.04)
    body.box((1.96, .89, .20), (0, 4.52, 1.56), stone, bevel=.06)
    for z, radius in ((10.7, 3.93), (16.65, 3.58), (22.4, 3.26)):
        body.box((.66, .21, 1.05), (0, radius, z), bronze)
        body.box((.42, .063, .79), (0, radius + .10, z + .035), glass)
        body.box((.82, .34, .15), (0, radius + .025, z - .57), stucco)

    root = fp.node('Body', body)
    lamp = fp.Builder()
    lamp.lathe([(.54, 27.38), (.46, 27.60), (.39, 28.56), (.68, 28.89)], bronze, segments=10)
    lamp.cylinder(.91, 1.20, (0, .09, 29.60), bronze, (-math.pi / 2, 0, 0), segments=12)
    lamp.lathe([(.81, .66), (.77, .74), (.63, .87), (.38, .92)], light,
               loc=(0, 0, 29.60), rot=(-math.pi / 2, 0, 0), segments=12)
    fp.node('Lamp', lamp, pivot=(0, 0, 29.60), parent=root)
    fp.collision_box(1, (8.4, 8.4, 27), (0, 0, 13.5), parent=root)
    fp.finish('lighthouse')


def wind_turbine():
    fp.reset()
    white = fp.mat('Paint', '#e0e3df', .50, .15)
    tip_paint = fp.mat('Paint2', '#bf5341', .54, .12)
    concrete = fp.mat('Concrete', '#9c9b90', .86)
    dark = fp.mat('Gaskets', '#4b5a5c', .60, .23)
    steel = fp.mat('Fittings', '#a2aeb0', .44, .45)
    lamp = fp.mat('GlowBeacon', '#fa7859', .28, emit=2.2)

    body = fp.Builder()
    body.lathe([(4.44, 0), (4.70, .15), (4.70, .48), (4.35, .68), (2.84, .77)],
               concrete, segments=20, smooth=False)
    tower = [(2.69, .66), (2.65, 1.07), (2.46, 10), (2.21, 25), (1.98, 41),
             (1.72, 58), (1.51, 72), (1.31, 81.9), (1.35, 82.45)]
    body.lathe(tower, white, segments=20)
    body.box((1.05, .23, 2.20), (0, 2.56, 2.13), dark, bevel=.092)
    body.box((.85, .18, 1.99), (0, 2.67, 2.14), steel, bevel=.076)
    body.box((1.28, .82, .27), (0, 2.72, .89), concrete, bevel=.07)
    body.cylinder(1.50, .48, (0, -.25, 82.29), dark, segments=16)
    body.loft([(-5.2, .63, .55, 84.02, 3.8), (-4.91, 1.52, 1.20, 84.04, 4.4),
               (-3.90, 1.72, 1.54, 84.10, 4.6), (-2.10, 1.76, 1.64, 84.12, 4.6),
               (.85, 1.69, 1.63, 84.10, 4.6), (1.93, 1.52, 1.42, 84.03, 4.0),
               (2.37, 1.25, 1.17, 84, 3.5)], white, segments=12)
    body.cylinder(1.20, .62, (0, 2.45, 84), dark, (math.pi / 2, 0, 0), segments=16)
    for side in (-1, 1):
        body.box((.62, 1.68, .20), (side * .77, -3.37, 85.58), steel, bevel=.06)
        for grille in range(4):
            body.box((.48, .07, .034), (side * .77, -3.90 + grille * .28, 85.685), dark)
    body.beam((0, -3.61, 85.57), (0, -3.61, 86.57), .061, steel, segments=6)
    body.cylinder(.13, .19, (0, -3.61, 86.55), lamp, segments=8)
    root = fp.node('Body', body)

    rotor = fp.Builder()
    hub_y, hub_z = 3.34, 84.0
    rotor.lathe([(1.25, -.70), (1.49, -.30), (1.52, .14), (1.33, .73),
                 (.97, 1.19), (.43, 1.54), (.105, 1.64)], white,
                loc=(0, hub_y, hub_z), rot=(-math.pi / 2, 0, 0), segments=16)
    # Radius, chord, chordwise sweep, axial prebend, thickness ratio, twist in degrees.
    blade = [(.78, 1.00, 0, 0, .29, 15), (2.0, 1.28, 0, 0, .25, 14),
             (4.15, 2.02, .06, .05, .22, 13), (8.3, 3.62, .17, .12, .18, 11),
             (13.5, 4.25, .27, .25, .15, 8), (22, 3.63, .12, .42, .14, 5),
             (32, 2.63, -.29, .65, .13, 3), (40, 1.84, -.68, .78, .12, 1),
             (45.4, 1.34, -1.02, .86, .11, 0), (47.0, 1.13, -1.17, .92, .11, 0),
             (50.1, .70, -1.57, 1.03, .10, -1), (51, .24, -1.86, 1.11, .12, -1)]
    for index in range(3):
        angle = index * math.tau / 3
        sine, cosine = math.sin(angle), math.cos(angle)
        rings = []
        for radius, chord, sweep, prebend, thickness, degrees in blade:
            twist = math.radians(degrees)
            points = []
            for along, depth in fp.airfoil(chord, thickness, n=5):
                u = along + .36 * chord
                chordwise = u * math.cos(twist) - depth * math.sin(twist) + sweep
                axial = u * math.sin(twist) + depth * math.cos(twist) + prebend
                points.append((radius * sine + chordwise * cosine, hub_y + axial,
                               hub_z + radius * cosine - chordwise * sine))
            rings.append(points)
        ring_surface(rotor, rings, lambda level, edge: tip_paint if level in (8, 10) else white,
                     bottom=white, top=tip_paint)
    # Keep local Y aligned with world Y for the game rotor animation.
    fp.node('Rotor', rotor, pivot=(0, hub_y, hub_z), parent=root)
    fp.finish('wind_turbine')


def hot_air_balloon():
    fp.reset()
    fabric = [fp.mat('Paint', '#d46540', .84), fp.mat('ApricotNylon', '#e5ac55', .84),
              fp.mat('Paint2', '#297f82', .84), fp.mat('BlueNylon', '#2f536e', .84),
              fp.mat('IvoryNylon', '#e6d2a1', .84)]
    skirt = fp.mat('HeatSkirt', '#45444a', .83)
    willow = fp.mat('Wicker', '#ab8458', .91)
    bindings = fp.mat('Bindings', '#71523c', .80)
    steel = fp.mat('BurnerFrame', '#818b8d', .48, .55)

    body = fp.Builder()
    # A continuous surface models the open mouth, bulging gores, and crown.
    profile = [(.86, 3.78), (.93, 4.33), (1.39, 5.25), (2.58, 6.71),
               (4.05, 8.12), (5.80, 9.88), (7.32, 11.80), (8.40, 13.81),
               (8.91, 15.77), (9.00, 17.14), (8.72, 18.79), (7.97, 20.36),
               (6.76, 21.76), (5.23, 22.79), (3.47, 23.52), (1.74, 23.91), (.15, 24.0)]
    gores = (0, 0, 1, 4, 2, 2, 3, 3, 4, 1, 0, 0, 1, 4, 2, 2, 3, 3, 4, 1)
    count = 2 * len(gores)
    envelope = [[(r * (1 if k % 2 else .985) * math.cos(math.tau * k / count),
                  r * (1 if k % 2 else .985) * math.sin(math.tau * k / count), z)
                 for k in range(count)] for r, z in profile]

    def nylon(level, edge):
        if level < 2:
            return skirt
        if level >= 15:
            return fabric[3]
        return fabric[gores[edge // 2]]

    ring_surface(body, envelope, nylon, top=fabric[3])

    basket = [(1.12, -.81, .81, .16, 0), (1.17, -.85, .85, .17, .12),
              (1.17, -.85, .85, .17, .24), (1.14, -.83, .83, .16, .30),
              (1.14, -.83, .83, .16, .58), (1.16, -.85, .85, .17, .62),
              (1.16, -.85, .85, .17, .69), (1.14, -.83, .83, .16, .73),
              (1.13, -.82, .82, .16, 1.17), (1.18, -.87, .87, .19, 1.21),
              (1.17, -.86, .86, .19, 1.32), (1.05, -.73, .73, .15, 1.34),
              (1.00, -.70, .70, .13, 1.29), (.99, -.69, .69, .13, .22)]
    basket_rings = [[(x, y, z) for x, y in chamfered_plan(width, aft, fore, cut)]
                    for width, aft, fore, cut, z in basket]
    ring_surface(body, basket_rings,
                 lambda level, edge: bindings if level in (0, 1, 5, 9, 10, 11) else willow,
                 bottom=bindings, top=willow, smooth=False)
    for x_sign in (-1, 1):
        for y_sign in (-1, 1):
            low = (x_sign * 1.01, y_sign * .69, 1.15)
            bracket = (x_sign * .73, y_sign * .51, 2.63)
            throat = (x_sign * .66, y_sign * .55, 3.79)
            body.beam(low, bracket, .054, bindings, segments=6)
            body.beam(bracket, throat, .032, steel, segments=5)
        body.beam((x_sign * .74, -.54, 2.63), (x_sign * .74, .54, 2.63), .046, steel, segments=6)
        body.cylinder(.18, .64, (x_sign * .71, -.45, .52), steel, radius2=.157, segments=9)
        body.cylinder(.21, .30, (x_sign * .34, 0, 2.77), steel, segments=10)
    for sign in (-1, 1):
        body.beam((-.75, sign * .51, 2.63), (.75, sign * .51, 2.63), .054, steel, segments=6)
    for x in (-.34, .34):
        body.beam((x, -.52, 2.63), (x, .52, 2.63), .046, steel, segments=6)
    fp.node('Body', body)
    fp.finish('hot_air_balloon')


if __name__ == '__main__':
    cargo_ship()
    ferry()
    sailboat()
    lighthouse()
    wind_turbine()
    hot_air_balloon()
