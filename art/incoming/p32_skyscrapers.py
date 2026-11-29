"""Five flight-scale skyscrapers for Packet Squadron."""

import math
import os
import sys

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def palette(rows):
    return {name: fp.mat(name, color, rough, metal, emit)
            for name, color, rough, metal, emit in rows}


def face(builder, points, material):
    poly = builder.bm.faces.new([builder.bm.verts.new(p) for p in points])
    poly.material_index = builder._mi(material)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def side_point(side, x, y, z):
    return ((x, y, z), (-y, x, z), (-x, -y, z), (y, -x, z))[side]


def octagon(z, hx, hy, cut):
    return [side_point(side, x, y, z) for side in range(4)
            for x, y in (((hx - cut, hy), (-hx + cut, hy)) if side % 2 == 0
                         else ((hy - cut, hx), (-hy + cut, hx)))]


def profile(builder, sections):
    """CCW rings with the material for each incoming band on its upper ring."""
    rings = [[builder.bm.verts.new(p) for p in points] for points, _ in sections]
    count = len(rings[0])
    for lower, upper, (_, material) in zip(rings, rings[1:], sections[1:]):
        index = builder._mi(material)
        for j in range(count):
            k = (j + 1) % count
            poly = builder.bm.faces.new((lower[j], lower[k], upper[k], upper[j]))
            poly.material_index = index
    for ring, (_, material) in ((rings[0][::-1], sections[0]), (rings[-1], sections[-1])):
        builder.bm.faces.new(ring).material_index = builder._mi(material)


def masonry(builder, stages, cut, wall, trim, roof=()):
    """Stitch the walls and the sloping stone coping on each setback."""
    sections = []
    for i, (bottom, top, hx, hy) in enumerate(stages):
        sections.append((octagon(bottom, hx, hy, cut), trim if i else wall))
        if i < len(stages) - 1:
            sections.append((octagon(top - .65, hx, hy, cut), wall))
        sections.append((octagon(top, hx, hy, cut), trim if i < len(stages) - 1 else wall))
    sections.extend((octagon(z, hx, hy, cut), material) for z, hx, hy, material in roof)
    profile(builder, sections)


def window_module(glass, jamb):
    """Unit bay on +Y. The two jambs start inside the masonry."""
    builder = fp.Builder()
    for left, right, y0, y1, mat in ((-.5, -.42, -.07, .022, jamb),
                                     (-.42, .42, .022, .022, glass),
                                     (.42, .5, .022, -.07, jamb)):
        face(builder, [(right, y1, -.5), (left, y0, -.5),
                       (left, y0, .5), (right, y1, .5)], mat)
    return builder


def masonry_bays(builder, stage, cut, layout, windows, margin=2.2):
    bottom, top, hx, hy = stage
    nx, ny, rows, width_ratio, height_ratio = layout
    floor = (top - bottom - 2.0) / rows
    for side, count, half, depth in ((0, nx, hx, hy), (1, ny, hy, hx),
                                     (2, nx, hx, hy), (3, ny, hy, hx)):
        pitch = 2 * (half - cut - margin) / count
        rotation = (0, 0, side * math.pi / 2)
        for bay in range(count):
            x = (bay + .5 - count / 2) * pitch
            for row in range(rows):
                z = bottom + 1.0 + (row + .5) * floor
                # Sparse occupied rooms, with longer runs of matching glazing within a bay.
                code = (bay * 17 + row * 31 + side * 13 + row * row * 3) % 97
                window = windows[2 if code in (1, 46, 88) else int((bay + side * 2) % 6 == 2)]
                builder.add(window, offset=side_point(side, x, depth, z), rot=rotation,
                            scale=(pitch * width_ratio, 1, floor * height_ratio))


def wall_box(builder, side, x, depth, z, size, material, bevel):
    builder.box(size, side_point(side, x, depth, z), material,
                rot=(0, 0, side * math.pi / 2), bevel=bevel)


def pier(builder, side, x, depth, bottom, top, width, material):
    section = [(-.5, -.11), (-.37, .12), (.37, .12), (.5, -.11)]
    rings = [[side_point(side, x + width * u, depth + v, z) for u, v in section]
             for z in (bottom, top)]
    builder.skin(rings, material, smooth=False, caps=True)


def publish(asset_id, body, lod, colliders):
    parent = fp.node('Body', body)
    fp.node('LOD1', lod, parent=parent)
    for index, (size, centre) in enumerate(colliders, 1):
        fp.collision_box(index, size, centre, parent=parent)
    fp.finish(asset_id)


def sky_deco_spire():
    fp.reset()
    m = palette((('Limestone', '#b4a38a', .78, 0, 0),
                 ('CarvedStone', '#cab99b', .69, 0, 0),
                 ('StoneReveal', '#68645e', .78, 0, 0),
                 ('Glass', '#394650', .31, .24, 0),
                 ('BlueGlazing', '#455763', .32, .26, 0),
                 ('AmberGlazing', '#9a7950', .45, .08, .16),
                 ('Aluminium', '#a2a8a9', .35, .68, 0),
                 ('MastSteel', '#6e797e', .42, .62, 0),
                 ('GlowBeacon', '#ff5137', .37, .15, 1.4)))
    stone, coping = m['Limestone'], m['CarvedStone']
    body, lod = fp.Builder(), fp.Builder()
    stages = [(0, 4, 30, 30), (4.7, 20, 29.35, 29.35), (21, 69, 27, 27),
              (70, 104, 25, 25), (105, 235, 22.8, 22.8), (236, 250, 20, 20),
              (251, 272, 16.8, 16.8), (273, 287, 13, 13), (288, 303, 9.4, 9.4)]
    masonry(body, stages, 1.3, stone, coping)
    windows = [window_module(m[key], m['StoneReveal'])
               for key in ('Glass', 'BlueGlazing', 'AmberGlazing')]
    for stage, (bays, floors) in zip(stages[1:], ((6, 4), (7, 9), (7, 6), (7, 25),
                                                 (6, 3), (5, 4), (4, 3), (3, 3))):
        masonry_bays(body, stage, 1.3, (bays, bays, floors, .59, .81), windows, margin=.9)

    # Corner piers mark the edges of the setbacks.
    for side in range(4):
        for bottom, top, half in ((22, 68.1, 27), (71, 103.1, 25), (106, 234.1, 22.8),
                                   (252, 271.1, 16.8), (274, 286.1, 13)):
            for x in (-half + 1.85, half - 1.85):
                pier(body, side, x, half, bottom, top, .70, coping)
    # Three entrance screens are framed within the street-level base.
    for x in (-3.9, 0, 3.9):
        body.add(windows[0], offset=(x, 30, 2.1), scale=(3.15, 1, 3.25))

    body.lathe([(7.1, 302.6), (7.1, 310), (5.3, 312.7), (4.0, 317.6), (3.4, 322.2),
                (2.55, 328)], m['Aluminium'], segments=16)
    body.lathe([(2.15, 327.8), (2.15, 335), (1.45, 338), (1.45, 348), (1.05, 349),
                (.99, 361), (.61, 363), (.46, 379.55)], m['MastSteel'], segments=12)
    body.cylinder(.52, .5, (0, 0, 379.75), m['GlowBeacon'], segments=10)
    for angle in range(8):
        a = angle * math.pi / 4
        x, y = math.cos(a), math.sin(a)
        body.beam((6.93 * x, 6.93 * y, 309.9), (3.26 * x, 3.26 * y, 322.2),
                  .21, m['MastSteel'], segments=5)

    masonry(lod, [stages[i] for i in (0, 2, 3, 4, 6, 7, 8)], 1.3, stone, coping)
    lod.lathe([(7.1, 302.6), (7.1, 310), (3.4, 322), (1.65, 337), (.46, 380)],
              m['Aluminium'], segments=8)
    publish('sky_deco_spire', body, lod, [((54, 54, 104), (0, 0, 52)),
                                          ((44, 44, 131), (0, 0, 169.5))])


def crown_ring(z, half, rise, divisions):
    ring = []
    for side in range(4):
        for i in range(divisions):
            t = 1 - 2 * i / divisions
            ring.append(side_point(side, .94 * half * t, half * (1 - .06 * t ** 4),
                                   z + rise * (1 - t * t)))
    return ring


def fan_band(builder, low, high, divisions, cladding, glazing):
    for j, a in enumerate(low):
        k = (j + 1) % len(low)
        b, c, d = low[k], high[k], high[j]
        if glazing is None or j % divisions in (0, divisions - 1):
            face(builder, (a, b, c, d), cladding)
            continue
        crest = mix(d, c, .5)
        foot_a = mix(mix(a, b, .23), crest, .17)
        foot_b = mix(mix(a, b, .77), crest, .17)
        peak = mix(mix(a, b, .5), crest, .87)
        face(builder, (a, b, foot_b, foot_a), cladding)
        face(builder, (b, crest, peak, foot_b), cladding)
        face(builder, (crest, a, foot_a, peak), cladding)
        face(builder, (a, crest, d), cladding)
        face(builder, (b, c, crest), cladding)
        face(builder, (foot_a, foot_b, peak), glazing)


def sky_crown():
    fp.reset()
    m = palette((('IvoryStone', '#c9b9a4', .74, 0, 0), ('StoneBelt', '#dfd0b5', .66, 0, 0),
                 ('WindowJamb', '#746c65', .78, 0, 0), ('Glass', '#39444e', .27, .28, 0),
                 ('BlueWindow', '#4a5965', .34, .27, 0), ('AmberWindow', '#987854', .45, .1, .12),
                 ('StainlessSteel', '#b8bfc0', .30, .76, 0), ('FoldedSteel', '#dce1dd', .23, .73, 0),
                 ('CrownGlass', '#263743', .3, .36, 0)))
    stone, trim = m['IvoryStone'], m['StoneBelt']
    steel, edge = m['StainlessSteel'], m['FoldedSteel']
    body, lod = fp.Builder(), fp.Builder()
    stages = [(0, 4, 22.5, 22.5), (4.6, 25, 22, 22), (26, 63, 20.8, 20.8),
              (64, 194, 18.6, 18.6), (195, 229, 17.1, 17.1)]
    masonry(body, stages, 1.65, stone, trim)
    windows = [window_module(m[key], m['WindowJamb'])
               for key in ('Glass', 'BlueWindow', 'AmberWindow')]
    for stage, (bays, rows) in zip(stages[1:], ((6, 4), (6, 8), (6, 23), (5, 7))):
        masonry_bays(body, stage, 1.65, (bays, bays, rows, .68, .71), windows, margin=.8)
    for side in range(4):
        for x in (-14.7, 0, 14.7):
            pier(body, side, x, 18.6, 65, 193, .47, trim)
        for x in (-14.45, 14.45):
            wall_box(body, side, x, 17.05, 225.7, (1.0, .42, 4.1), steel, .16)
    body.add(windows[0], offset=(0, 22.5, 2.1), scale=(4.8, 1, 3.5))

    # Each curved tier has a bright folded lip and triangular sunburst windows.
    tiers = [(227, 16.65, 0), (235, 14.3, 5.4), (243, 11.85, 5.2),
             (250.5, 9.55, 4.8), (257.4, 7.2, 4.3), (264, 5.05, 3.7),
             (270, 3.2, 2.8), (276.2, 1.48, 0)]
    divisions = 6
    for (z, r, rise), (next_z, next_r, next_rise) in zip(tiers, tiers[1:]):
        low = crown_ring(z, r, rise, divisions)
        lip = crown_ring(z + .72, r + .16, rise, divisions)
        shoulder = crown_ring(next_z - .56, next_r + .68, next_rise, divisions)
        high = crown_ring(next_z, next_r, next_rise, divisions)
        fan_band(body, low, lip, divisions, edge, None)
        fan_band(body, lip, shoulder, divisions, steel, m['CrownGlass'])
        fan_band(body, shoulder, high, divisions, edge, None)
    mast = [(1.31, 275.5), (1.31, 281), (.87, 283), (.63, 290), (.18, 300)]
    face(body, high, edge)
    body.lathe(mast, edge, segments=12)
    masonry(lod, stages, 1.65, stone, trim)
    profile(lod, [(crown_ring(z, radius, rise, 4), steel) for z, radius, rise in tiers])
    lod.lathe(mast, edge, segments=8)
    publish('sky_crown', body, lod, [((37.2, 37.2, 229), (0, 0, 114.5))])


def glass_palette(twisted):
    glass = '#526b79' if twisted else '#346582'
    return palette((('Glass', glass, .24, .43, 0), ('LightGlass', '#5b8498', .26, .38, 0),
                    ('DarkGlass', '#304e65', .29, .36, 0), ('OccupiedGlass', '#927e61', .33, .16, .16),
                    ('Mullion', '#849aa2', .38, .54, 0), ('Spandrel', '#425763', .37, .49, 0),
                    ('RoofZinc', '#737e80', .57, .42, 0), ('RoofGrille', '#35454c', .52, .46, 0)))


def rotate_outline(points, angle):
    c, s = math.cos(angle), math.sin(angle)
    return [(c * x - s * y, s * x + c * y, z) for x, y, z in points]


def curtain_wall(builder, outline, base, top, floors, chamfered, m):
    for row in range(floors):
        floor = (top - base) / floors
        start = base + row * floor
        low, head, upper = (outline(z) for z in (start, start + .86 * floor, start + floor))
        for j, a in enumerate(low):
            k = (j + 1) % len(low)
            corner = chamfered and j % 2 == 1
            face(builder, (head[j], head[k], upper[k], upper[j]), m['Spandrel'])
            if corner:
                face(builder, (a, low[k], head[k], head[j]), m['DarkGlass'])
                continue
            # Five full panes between four narrow anodized mullions.
            boundaries = (0, .193, .207, .393, .407, .593, .607, .793, .807, 1)
            for strip, (t0, t1) in enumerate(zip(boundaries, boundaries[1:])):
                code = (row * row * 7 + row * 19 + (j * 11 + strip * 7)) % 101
                glass = ('OccupiedGlass' if code in (3, 19) and row > 2 else
                         'DarkGlass' if strip == 0 else 'LightGlass' if strip == 6 else 'Glass')
                face(builder, (mix(a, low[k], t0), mix(a, low[k], t1),
                               mix(head[j], head[k], t1), mix(head[j], head[k], t0)),
                     m['Mullion'] if strip % 2 else m[glass])


def taper_outline(z):
    t = z / 260
    return octagon(z, 25 - 8.1 * t, 20 - 5.6 * t, 1.9 + 1.3 * t)


def sky_glass_a():
    fp.reset()
    m = glass_palette(False)
    body, lod = fp.Builder(), fp.Builder()
    profile(body, [(taper_outline(0), m['RoofZinc']), (taper_outline(4.2), m['Spandrel'])])
    curtain_wall(body, taper_outline, 4.2, 255.6, 42, True, m)
    profile(body, [(taper_outline(255.6), m['Spandrel']), (taper_outline(257.4), m['RoofZinc'])])
    body.box((19, 13, 2.85), (0, 0, 258.575), m['RoofZinc'], bevel=.27)
    for x in (-5.9, 0, 5.9):
        body.box((3.6, .18, 1.24), (x, 6.48, 258.62), m['RoofGrille'], bevel=.065)
    profile(lod, [(taper_outline(z), m[key]) for z, key in
                  ((0, 'RoofZinc'), (4.2, 'Spandrel'), (255.6, 'Glass'), (257.4, 'RoofZinc'))])
    lod.box((19, 13, 2.85), (0, 0, 258.575), m['RoofZinc'], bevel=.27)
    publish('sky_glass_a', body, lod, [((40, 32, 257.4), (0, 0, 128.7))])


def twist_outline(z):
    t = min(z / 189.9, 1)
    h = 20 * (1 - .07 * t) / (math.cos(.72 * t) + math.sin(.72 * t))
    return rotate_outline([(h, h, z), (-h, h, z), (-h, -h, z), (h, -h, z)], .72 * t)


def sky_glass_b():
    fp.reset()
    m = glass_palette(True)
    body, lod = fp.Builder(), fp.Builder()
    profile(body, [(twist_outline(0), m['RoofZinc']), (twist_outline(3.3), m['Spandrel'])])
    curtain_wall(body, twist_outline, 3.3, 186.4, 39, False, m)
    profile(body, [(twist_outline(186.4), m['Spandrel']), (twist_outline(188.25), m['RoofZinc'])])
    body.box((14, 11, 1.9), (0, 0, 189.05), m['RoofZinc'], rot=(0, 0, .72), bevel=.23)
    for x in (-3.8, 3.8):
        pos = rotate_outline([(x, 5.49, 189.14)], .72)[0]
        body.box((4.5, .16, .88), pos, m['RoofGrille'], rot=(0, 0, .72), bevel=.065)
    profile(lod, [(twist_outline(z), m['RoofZinc'] if z in (0, 188.25) else m['Glass'])
                  for z in (0, 19, 38, 57, 76, 95, 114, 133, 152, 171, 186.4, 188.25)])
    lod.box((14, 11, 1.9), (0, 0, 189.05), m['RoofZinc'], rot=(0, 0, .72), bevel=.23)
    publish('sky_glass_b', body, lod, [((29, 29, 187), (0, 0, 93.5))])


def sky_brick():
    fp.reset()
    m = palette((('Brick', '#875344', .88, 0, 0), ('Sandstone', '#b6a084', .77, 0, 0),
                 ('BrickReveal', '#5e3e35', .85, 0, 0), ('Glass', '#3b4650', .35, .2, 0),
                 ('BlueWindow', '#50606b', .34, .22, 0), ('AmberWindow', '#9f805c', .44, .12, .13),
                 ('Roof', '#564e49', .88, .04, 0), ('TankCedar', '#8d6d4d', .82, 0, 0),
                 ('GalvanizedSteel', '#555d59', .47, .60, 0), ('PatinatedZinc', '#697a75', .54, .58, 0)))
    brick, stone, steel = m['Brick'], m['Sandstone'], m['GalvanizedSteel']
    body, lod = fp.Builder(), fp.Builder()
    stages = [(0, 3.1, 25, 17.5), (3.6, 18.5, 24.65, 17.15),
              (19, 83.6, 24.37, 16.87), (84.35, 97.6, 23.45, 15.95)]
    windows = [window_module(m[key], m['BrickReveal'])
               for key in ('Glass', 'BlueWindow', 'AmberWindow')]
    for stage, rows in zip(stages[1:], (4, 16, 3)):
        masonry_bays(body, stage, .81, (5, 4, rows, .63, .69), windows, margin=1.25)
    body.add(windows[0], offset=(0, 17.5, 1.64), scale=(4.6, 1, 2.65))

    # Continuous parapet enclosing a shallow roof recess.
    parapet = [(98.32, 23.45, 15.95, brick), (98.65, 23.37, 15.87, stone),
               (98.65, 22.61, 15.11, stone), (98.32, 22.53, 15.03, stone),
               (97.64, 22.53, 15.03, m['Roof'])]
    masonry(body, stages, .81, brick, stone, roof=parapet)
    body.box((9.5, 6.4, 3.65), (10.5, -6.2, 99.405), brick, bevel=.17)
    body.box((9.9, 6.8, .40), (10.5, -6.2, 101.33), stone, bevel=.10)
    body.box((4.7, 4.0, 1.48), (11, 7.8, 98.33), steel, bevel=.15)
    for x in (9.95, 12.05):
        body.box((.34, 2.9, .18), (x, 7.8, 99.10), m['Roof'], bevel=.05)

    cx, cy = -9.1, 4.0
    posts = [(cx + x, cy + y) for x, y in ((-2.2, -2.2), (2.2, -2.2),
                                           (2.2, 2.2), (-2.2, 2.2))]
    for j, (x, y) in enumerate(posts):
        u, v = posts[(j + 1) % 4]
        body.beam((x, y, 97.55), (x, y, 102.12), .18, steel, segments=5)
        body.beam((x, y, 98.05), (u, v, 101.77), .11, steel, segments=5)
    body.box((6.3, 6.3, .37), (cx, cy, 102.10), steel, bevel=.11)
    zinc, cedar = m['PatinatedZinc'], m['TankCedar']
    tank = [(2.66, 102.22, cedar), (2.83, 102.49, cedar), (2.83, 102.84, cedar),
            (2.83, 103.03, steel), (2.83, 105.58, cedar), (2.83, 105.77, steel),
            (2.83, 108.12, cedar), (2.83, 108.31, steel), (2.83, 108.57, cedar),
            (2.98, 108.62, zinc), (2.98, 108.76, zinc), (.27, 110, zinc)]
    profile(body, [([(cx + radius * math.cos(i * math.tau / 12),
                     cy + radius * math.sin(i * math.tau / 12), z) for i in range(12)], mat)
                   for radius, z, mat in tank])

    masonry(lod, stages, .81, brick, stone)
    lod.box((5.1, 5.1, 4.65), (cx, cy, 99.9), steel, bevel=.12)
    lod.lathe([(2.83, 102.18), (2.83, 108.65), (.27, 110)], m['TankCedar'],
              loc=(cx, cy, 0), segments=8, smooth=False)
    publish('sky_brick', body, lod, [((48, 33, 97.6), (0, 0, 48.8))])


if __name__ == '__main__':
    sky_deco_spire()
    sky_crown()
    sky_glass_a()
    sky_glass_b()
    sky_brick()
