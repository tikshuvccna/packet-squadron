"""Six modern city scenery assets for Packet Squadron."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def palette(*rows):
    return {name: fp.mat(name, color, rough, metal)
            for name, color, rough, metal in rows}


def face(body, verts, material, smooth=False):
    polygon = body.bm.faces.new(verts)
    polygon.material_index = body._mi(material)
    polygon.smooth = smooth


def connect(body, lower, upper, material, smooth=False):
    for i in range(len(lower)):
        j = (i + 1) % len(lower)
        face(body, (lower[i], lower[j], upper[j], upper[i]), material, smooth)


def rect_ring(body, z, half_x, half_y, center, corner):
    x, y = center
    if corner:
        points = ((-half_x + corner, -half_y), (half_x - corner, -half_y),
                  (half_x, -half_y + corner), (half_x, half_y - corner),
                  (half_x - corner, half_y), (-half_x + corner, half_y),
                  (-half_x, half_y - corner), (-half_x, -half_y + corner))
    else:
        points = ((-half_x, -half_y), (half_x, -half_y),
                  (half_x, half_y), (-half_x, half_y))
    return [body.bm.verts.new((x + u, y + v, z)) for u, v in points]


def envelope(body, levels, roof, *, center=(0, 0), corner=0):
    """Levels are (z, half-width, half-depth, material below the level)."""
    rings = [rect_ring(body, z, hx, hy, center, corner)
             for z, hx, hy, _ in levels]
    face(body, rings[0][::-1], levels[0][3])
    for lower, upper, (_, _, _, material) in zip(rings, rings[1:], levels[1:]):
        connect(body, lower, upper, material)
    face(body, rings[-1], roof)


def parapet(body, hx, hy, roof, top, wall, coping, *, center=(0, 0), corner=0):
    sections = ((roof - .08, hx, hy), (top - .10, hx, hy),
                (top, hx - .04, hy - .04), (top, hx - .28, hy - .28),
                (top - .11, hx - .33, hy - .33), (roof - .09, hx - .33, hy - .33))
    rings = [rect_ring(body, z, x, y, center, corner) for z, x, y in sections]
    for lower, upper, material in zip(rings, rings[1:], (wall, coping, coping, coping, wall)):
        connect(body, lower, upper, material)


def facade_point(side, u, v, z, center):
    x, y = ((u, v), (-v, u), (-u, -v), (v, -u))[side]
    return (x + center[0], y + center[1], z)


def trim_box(body, side, u, plane, z, width, depth, height, material,
             *, center=(0, 0), bevel=0):
    body.box((width, depth, height), facade_point(side, u, plane, z, center),
             material, rot=(0, 0, side * math.pi / 2), bevel=bevel)


def facade_panel(body, side, u0, u1, plane, z0, z1, material, *, center=(0, 0)):
    points = ((u0, z0), (u0, z1), (u1, z1), (u1, z0))
    face(body, [body.bm.verts.new(facade_point(side, u, plane, z, center))
                for u, z in points], material)


def rooftop_unit(body, x, y, roof, width, depth, height, metal, dark):
    body.box((width, depth, height), (x, y, roof + height / 2 - .05),
             metal, bevel=.095)
    top = roof + height - .05
    body.cylinder(min(width, depth) * .30, .10, (x, y, top + .025), dark, segments=8)
    grille = y + depth / 2 + .018
    facade_panel(body, 0, x - width * .36, x + width * .36, grille,
                 roof + height * .21, roof + height * .70, dark)
    for fraction in (.32, .45, .58):
        z = roof + fraction * height
        facade_panel(body, 0, x - width * .34, x + width * .34, grille + .012,
                     z, z + .032, metal)


def balcony(body, side, u, wall, deck, width, slab, guard, cap):
    trim_box(body, side, u, wall + .73, deck - .14, width, 1.83, .32, slab)
    left, right = u - width / 2 + .11, u + width / 2 - .11
    front, back = wall + 1.59, wall + .05
    # One folded solid guard with returns and an integral metal handrail.
    outline = ((left, back), (left + .11, back), (left + .11, front - .11),
               (right - .11, front - .11), (right - .11, back), (right, back),
               (right, front), (left, front))
    rings = [[body.bm.verts.new(facade_point(side, x, y, z, (0, 0)))
              for x, y in outline] for z in (deck, deck + .93, deck + 1.01)]
    face(body, rings[0][::-1], guard)
    connect(body, rings[0], rings[1], guard)
    connect(body, rings[1], rings[2], cap)
    face(body, rings[2], cap)


def city_block_a():
    fp.reset()
    m = palette(('Limestone', '#c4b9a3', .78, 0), ('Terracotta', '#9f6d54', .77, 0),
                ('Glass', '#415a61', .29, .24), ('RailGlass', '#597276', .35, .15),
                ('Concrete', '#a39c90', .82, 0), ('Roof', '#6c6a63', .89, 0),
                ('Aluminium', '#aeb5ad', .43, .48), ('Shadow', '#414748', .71, .12))
    body = fp.Builder()
    levels = [(0, 11.90, 11.90, m['Concrete']), (.10, 12, 12, m['Concrete']),
              (.29, 12, 12, m['Concrete']), (.40, 11.81, 11.81, m['Concrete']),
              (.40, 10.34, 10.34, m['Concrete']), (3.96, 10.34, 10.34, m['Terracotta'])]
    # Each story has a deep ribbon recess and a pale concrete spandrel.
    for story in range(7):
        z = 4.24 + story * 3.32
        levels.extend(((z, 10.34, 10.34, m['Limestone']),
                       (z + .16, 10.14, 10.14, m['Shadow']),
                       (z + 2.34, 10.14, 10.14, m['Glass']),
                       (z + 2.47, 10.34, 10.34, m['Concrete'])))
    levels.extend(((28.56, 10.34, 10.34, m['Limestone']),
                   (28.68, 10.52, 10.52, m['Concrete']),
                   (28.92, 10.52, 10.52, m['Concrete'])))
    envelope(body, levels, m['Roof'])
    for side in range(4):
        for u in (-9.32, -3.42, 3.42, 9.32):
            trim_box(body, side, u, 10.22, 16.40, .47, .32, 24.85, m['Terracotta'])
        for u in (-6.38, -.86, .86, 6.38):
            facade_panel(body, side, u - .045, u + .045, 10.163, 4.40, 26.50, m['Aluminium'])
        for u in (-6.35, .0, 6.35):
            facade_panel(body, side, u - 2.13, u + 2.13, 10.361, .68, 3.23, m['Glass'])
    for side in (0, 2):
        for story in range(1, 7):
            offset = -3.44 if side == 0 else 3.44
            balcony(body, side, offset, 10.34, 4.36 + story * 3.32, 6.70,
                    m['Concrete'], m['RailGlass'], m['Aluminium'])
        trim_box(body, side, 0, 10.59, 3.47, 4.86, 1.17, .26, m['Concrete'], bevel=.075)
    parapet(body, 10.46, 10.46, 28.92, 30, m['Limestone'], m['Aluminium'], corner=.26)
    rooftop_unit(body, -4.1, -3.5, 28.92, 2.4, 1.55, .84, m['Aluminium'], m['Shadow'])
    body.box((3.8, 3.1, .88), (3.9, 2.4, 29.30), m['Limestone'], bevel=.09)
    fp.node('Body', body)
    fp.finish('city_block_a')


def city_block_b():
    fp.reset()
    m = palette(('Stone', '#b4ab98', .78, 0), ('Facade', '#c6c2b7', .69, .05),
                ('Zinc', '#a4adb0', .49, .43), ('Frame', '#4c555b', .55, .35),
                ('Glass', '#3b5661', .25, .23), ('Clerestory', '#657e83', .33, .21),
                ('Roof', '#5e6160', .89, 0), ('Canopy', '#82745c', .63, .25))
    body = fp.Builder()
    envelope(body, [(0, 14.88, 9.88, m['Stone']), (.13, 15, 10, m['Stone']),
                    (.30, 15, 10, m['Stone']), (.41, 14.86, 9.86, m['Stone']),
                    (.41, 14.35, 9.23, m['Stone']), (4.76, 14.35, 9.23, m['Frame']),
                    (5.09, 14.68, 9.48, m['Stone']), (11.42, 14.68, 9.48, m['Facade']),
                    (11.58, 14.48, 9.28, m['Frame']), (13.34, 14.48, 9.28, m['Clerestory']),
                    (13.49, 14.78, 9.58, m['Zinc']), (15.63, 14.78, 9.58, m['Facade']),
                    (15.80, 14.88, 9.68, m['Zinc']), (16.05, 14.88, 9.68, m['Zinc'])],
             m['Roof'], corner=.44)
    for side, distance, spans in ((0, 9.23, (-9, 0, 9)), (2, 9.23, (-9, 0, 9)),
                                  (1, 14.35, (-4.15, 4.15)), (3, 14.35, (-4.15, 4.15))):
        width = 8.22 if side % 2 == 0 else 7.43
        for u in spans:
            facade_panel(body, side, u - width / 2, u + width / 2, distance + .022,
                         .72, 4.46, m['Glass'])
            for divider in (-.25, 0, .25):
                offset = u + divider * width
                trim_box(body, side, offset, distance + .015, 2.58,
                         .072, .095, 3.79, m['Zinc'])
            facade_panel(body, side, u - width / 2, u + width / 2,
                         distance + .067, 4.018, 4.102, m['Frame'])
        long = side % 2 == 0
        wall = 9.48 if long else 14.68
        for u in ((-12.8, -8.55, -4.3, 0, 4.3, 8.55, 12.8) if long else (-7.55, -3.8, 0, 3.8, 7.55)):
            facade_panel(body, side, u - .027, u + .027, wall + .018, 5.15, 11.38, m['Stone'])
    for u in (-9, 0, 9):
        trim_box(body, 0, u, 9.44, 4.54, 8.42, 1.04, .30, m['Canopy'], bevel=.085)
    parapet(body, 14.80, 9.60, 16.05, 17.12, m['Facade'], m['Zinc'], corner=.44)
    body.box((8.0, 4.50, 1.99), (-5.3, -3.3, 17.005), m['Facade'], bevel=.15)
    for x in (-7.0, -4.7):
        facade_panel(body, 0, x - .78, x + .78, -1.03, 16.48, 17.47, m['Frame'])
    for x, y in ((5.8, -3.4), (9.7, -3.4), (7.7, 3.3), (-2.9, 4.8)):
        rooftop_unit(body, x, y, 16.05, 3.0, 2.0, 1.35, m['Zinc'], m['Frame'])
    body.box((9.6, .55, .44), (5.65, -.26, 16.24), m['Zinc'])
    fp.node('Body', body)
    fp.finish('city_block_b')


def city_block_c():
    fp.reset()
    m = palette(('Stone', '#aeb6b5', .75, 0), ('Glass', '#416f83', .25, .27),
                ('Spandrel', '#37525f', .43, .27), ('Aluminium', '#a4b5bb', .39, .52),
                ('Graphite', '#424b51', .57, .34), ('CrownGlass', '#335764', .30, .31),
                ('Roof', '#626b70', .83, .05))
    body = fp.Builder()
    levels = [(0, 9.86, 9.86, m['Stone']), (.14, 10, 10, m['Stone']),
              (.46, 10, 10, m['Stone']), (.58, 9.86, 9.86, m['Stone']),
              (.58, 8.86, 8.86, m['Stone']), (5.08, 8.86, 8.86, m['CrownGlass']),
              (5.40, 9.54, 9.54, m['Aluminium']), (5.85, 9.54, 9.54, m['Graphite'])]
    for story in range(14):
        z = 5.85 + story * 3.45
        levels.extend(((z + .10, 9.46, 9.46, m['Aluminium']),
                       (z + 2.73, 9.46, 9.46, m['Glass']),
                       (z + 3.34, 9.46, 9.46, m['Spandrel']),
                       (z + 3.45, 9.54, 9.54, m['Graphite'])))
    levels.extend(((54.52, 9.54, 9.54, m['Aluminium']),
                   (54.72, 9.24, 9.24, m['Graphite']),
                   (57.96, 9.24, 9.24, m['CrownGlass']),
                   (58.12, 9.50, 9.50, m['Aluminium']),
                   (58.50, 9.50, 9.50, m['Aluminium'])))
    envelope(body, levels, m['Roof'], corner=1.26)
    for side in range(4):
        for u in (-7.88, -5.92, -3.94, -1.97, 0, 1.97, 3.94, 5.92, 7.88):
            if u in (-7.88, 0, 7.88):
                trim_box(body, side, u, 9.49, 30.00, .19, .25, 48.28, m['Aluminium'])
            else:
                facade_panel(body, side, u - .044, u + .044, 9.483,
                             5.96, 54.14, m['Aluminium'])
        for u in (-6.25, -3.15, 0, 3.15, 6.25):
            trim_box(body, side, u, 8.87, 2.86, .16, .18, 4.45, m['Graphite'])
        for u in (-7.60, -5.7, -3.8, -1.9, 0, 1.9, 3.8, 5.7, 7.60):
            facade_panel(body, side, u - .046, u + .046, 9.261, 54.81, 57.94, m['Aluminium'])
    trim_box(body, 0, 0, 9.12, 3.91, 7.1, 1.42, .28, m['Aluminium'], bevel=.073)
    parapet(body, 9.43, 9.43, 58.50, 59.36, m['Graphite'], m['Aluminium'], corner=1.25)
    body.box((5.6, 4.1, 1.58), (1.7, -1.6, 59.21), m['Graphite'], bevel=.12)
    rooftop_unit(body, -4.4, -2.5, 58.50, 2.6, 1.5, .94, m['Aluminium'], m['Graphite'])
    fp.node('Body', body)
    fp.finish('city_block_c')


def residential_tier(body, m, center, hx, hy, bottom, floors):
    levels = [(bottom, hx, hy, m['Stone'])]
    for floor in range(floors):
        z = bottom + floor * 3.36
        levels.extend(((z + .56, hx, hy, m['Stone']),
                       (z + .70, hx - .14, hy - .14, m['Trim']),
                       (z + 2.80, hx - .14, hy - .14, m['Glass']),
                       (z + 2.92, hx, hy, m['Trim']), (z + 3.36, hx, hy, m['Stone'])))
    roof = bottom + floors * 3.36
    envelope(body, levels, m['Roof'], center=center)
    for side in range(4):
        span, plane = (hx, hy) if side % 2 == 0 else (hy, hx)
        for ratio, width, mat in ((-.77, .62, m['Bronze']), (0, .29, m['Pier']),
                                  (.77, .62, m['Bronze'])):
            trim_box(body, side, span * ratio, plane - .067, (bottom + roof) / 2,
                     width, .27, roof - bottom - .36, mat, center=center)
        for u in (-span * .36, span * .36):
            facade_panel(body, side, u - .06, u + .06, plane - .116,
                         bottom + .18, roof - .18, m['Trim'], center=center)
    parapet(body, hx - .05, hy - .05, roof, roof + .92, m['Stone'], m['Trim'],
            center=center, corner=.33)
    return roof


def city_block_d():
    fp.reset()
    m = palette(('Stone', '#d1c3ac', .77, 0), ('Pier', '#ac9b82', .73, .04),
                ('Bronze', '#856b56', .56, .37), ('Trim', '#b4aba0', .53, .29),
                ('Glass', '#465b68', .28, .21), ('Roof', '#75716a', .85, 0),
                ('Pavers', '#a39781', .82, 0), ('Dark', '#53564f', .64, .20))
    body = fp.Builder()
    envelope(body, [(0, 8.89, 12.89, m['Pier']), (.11, 9, 13, m['Pier']),
                    (.32, 9, 13, m['Pier']), (.43, 8.89, 12.89, m['Pier']),
                    (.43, 8.55, 12.55, m['Pavers']),
                    (3.60, 8.55, 12.55, m['Pier'])], m['Roof'], corner=.36)
    for side in range(4):
        plane = 12.55 if side % 2 == 0 else 8.55
        for u in (-4.8, 0, 4.8):
            facade_panel(body, side, u - 1.9, u + 1.9, plane + .021, .67, 3.22, m['Glass'])
    trim_box(body, 0, 0, 12.58, 3.18, 4.44, .82, .24, m['Bronze'], bevel=.067)
    lower = residential_tier(body, m, (0, 0), 8.39, 12.30, 3.51, 5)
    middle = residential_tier(body, m, (-.66, -1.97), 7.12, 9.34, lower - .09, 4)
    upper = residential_tier(body, m, (-1.22, -3.33), 5.70, 6.84, middle - .09, 3)
    for roof, y, xs, width, bevel in ((lower, 9.63, (-4.6, 2.4), 4.9, .09),
                                      (middle, 4.99, (-3.9, 1.6), 3.8, 0)):
        for x in xs:
            body.box((width, 2.8, .11), (x, y, roof + .041), m['Pavers'])
            body.box((width - .9, .48, .50), (x, y + .95, roof + .23), m['Pier'], bevel=bevel)
    body.box((4.5, 3.3, 45 - upper + .08), (-2.1, -4.8, (45 + upper - .08) / 2),
             m['Stone'], bevel=.13)
    rooftop_unit(body, 1.43, -.24, upper, 1.9, 1.4, .95, m['Trim'], m['Dark'])
    fp.node('Body', body)
    fp.finish('city_block_d')


def sawtooth_hall(body, m):
    xs = (-20, -14.13, -14, -7.13, -7, -.13, 0, 6.87, 7, 13.87, 14, 20)
    eave = 6.20
    profile = [(-12, eave)]
    for y in (-6, 0, 6, 12):
        profile.extend(((y, 10), (y, eave)))
    rows = [[body.bm.verts.new((x, y, z)) for x in xs] for y, z in profile]
    for i, (back, front) in enumerate(zip(rows, rows[1:])):
        for j in range(len(xs) - 1):
            if i % 2:
                material = m['Steel'] if j % 2 else m['Glass']
            else:
                material = m['Seam'] if j % 2 else m['Roof']
            face(body, (back[j], back[j + 1], front[j + 1], front[j]), material)
    base_back = [body.bm.verts.new((x, -12, 0)) for x in xs]
    base_front = [body.bm.verts.new((x, 12, 0)) for x in xs]
    for j in range(len(xs) - 1):
        face(body, (base_back[j], base_back[j + 1], rows[0][j + 1], rows[0][j]), m['Wall'])
        face(body, (base_front[j + 1], base_front[j], rows[-1][j], rows[-1][j + 1]), m['Wall'])
    face(body, base_back[::-1] + base_front, m['Concrete'])
    for col, rear, front in ((0, base_back[0], base_front[0]), (-1, base_back[-1], base_front[-1])):
        wall = [rear, front] + [row[col] for row in rows[::2][::-1]]
        face(body, wall if col == -1 else wall[::-1], m['Wall'])
        for i in range(0, len(rows) - 1, 2):
            end = (rows[i][col], rows[i + 2][col], rows[i + 1][col])
            face(body, end if col == -1 else end[::-1], m['Cladding'])


def warehouse():
    fp.reset()
    m = palette(('Wall', '#9c9b8f', .81, 0), ('Concrete', '#827e72', .86, 0),
                ('Cladding', '#7b888a', .60, .27), ('Roof', '#6e7c80', .65, .25),
                ('Seam', '#899699', .50, .39), ('Steel', '#4f5a5d', .55, .35),
                ('Glass', '#829e9f', .31, .19), ('Door', '#5c6668', .60, .26))
    body = fp.Builder()
    sawtooth_hall(body, m)
    for y in (-6, 0, 6, 12):
        for z in (6.30, 9.76):
            facade_panel(body, 0, -19.97, 19.97, y + .021, z, z + .13, m['Steel'])
    for side in (0, 2):
        facade_panel(body, side, -19.85, 19.85, 12.019, .10, .65, m['Concrete'])
        for u in (-12, 0, 12):
            if side == 0 or u == 0:
                trim_box(body, side, u, 12.045, 2.38, 5.85, .23, 4.53, m['Steel'])
                trim_box(body, side, u, 12.153, 2.34, 5.42, .105, 4.16, m['Door'])
                for z in (1.00, 1.75, 2.5, 3.25, 4.00):
                    facade_panel(body, side, u - 2.65, u + 2.65, 12.230, z, z + .047, m['Steel'])
                trim_box(body, side, u, 12.24, 4.85, 6.12, .62, .27, m['Seam'], bevel=.064)
            else:
                facade_panel(body, side, u - 2.98, u + 2.98, 12.023, 2.54, 4.09, m['Glass'])
        for u in (-18, -6, 6, 18):
            trim_box(body, side, u, 11.994, 3.11, .30, .21, 6.11, m['Cladding'])
    for side in (1, 3):
        facade_panel(body, side, -11.86, 11.86, 20.018, .10, .68, m['Concrete'])
        for u in (-9, -3, 3, 9):
            facade_panel(body, side, u - 2.17, u + 2.17, 20.024, 4.43, 5.46, m['Glass'])
            facade_panel(body, side, u - 2.275, u + 2.275, 20.028, 5.46, 5.57, m['Seam'])
        for u in (-11.8, -6, 0, 6, 11.8):
            trim_box(body, side, u, 19.997, 3.11, .19, .17, 6.10, m['Cladding'])
    for x, y in ((-10.2, -9.5), (10.2, 8.5)):
        z = 6.20 + 2.5 * 3.80 / 6
        body.lathe([(.42, z - .31), (.42, z + .42), (.59, z + .50),
                    (.43, z + .65)], m['Seam'], (x, y, 0), segments=8)
    fp.node('Body', body)
    fp.finish('warehouse')


def chimney(body, m, x, y, foot, top, scale):
    # The striping shares rings with the flue. The rim turns down into an open bore.
    height = top - foot
    sections = [(1.86, foot, 'Concrete'), (1.86, foot + .46, 'Concrete'),
                (1.59, foot + .59, 'Zinc'), (1.39, foot + height * .53, 'Flue'),
                (1.34, foot + height * .65, 'Oxide'), (1.29, foot + height * .76, 'Flue'),
                (1.24, foot + height * .87, 'Oxide'), (1.19, top - .44, 'Flue'),
                (1.30, top - .31, 'Zinc'), (1.30, top - .08, 'Zinc'),
                (1.22, top, 'Zinc'), (.92, top, 'Zinc'), (.88, top - .16, 'Soot'),
                (.86, top - 1.5, 'Soot')]
    segments = 12
    rings = [[body.bm.verts.new((x + radius * scale * math.cos(math.tau * i / segments),
                                y + radius * scale * math.sin(math.tau * i / segments), z))
              for i in range(segments)] for radius, z, _ in sections]
    face(body, rings[0][::-1], m['Concrete'])
    for lower, upper, (_, _, material) in zip(rings, rings[1:], sections[1:]):
        connect(body, lower, upper, m[material], smooth=material in ('Flue', 'Oxide', 'Soot'))
    face(body, rings[-1], m['Soot'])


def factory_stacks():
    fp.reset()
    m = palette(('Concrete', '#aaa59a', .81, 0), ('Wall', '#ae9a83', .76, 0),
                ('Flue', '#c0b8a8', .74, 0), ('Oxide', '#a45c49', .72, 0),
                ('Zinc', '#869093', .47, .45), ('Soot', '#3c4141', .82, .10),
                ('Roof', '#626767', .87, .08), ('Glass', '#4c686e', .31, .21),
                ('Door', '#666e68', .61, .28))
    body = fp.Builder()
    envelope(body, [(0, 17.39, 14.89, m['Concrete']), (.12, 17.5, 15, m['Concrete']),
                    (.32, 17.5, 15, m['Concrete']), (.44, 17.38, 14.88, m['Concrete'])],
             m['Concrete'], corner=.38)
    center = (0, -4.9)
    envelope(body, [(.34, 15.8, 9.1, m['Concrete']), (1.34, 15.8, 9.1, m['Concrete']),
                    (8.4, 15.8, 9.1, m['Wall']), (8.52, 15.68, 8.98, m['Zinc']),
                    (11.93, 15.68, 8.98, m['Glass']), (12.08, 15.82, 9.12, m['Zinc']),
                    (14.29, 15.82, 9.12, m['Wall']), (14.48, 16.01, 9.31, m['Zinc']),
                    (14.74, 16.01, 9.31, m['Zinc'])], m['Roof'], center=center, corner=.30)
    parapet(body, 15.94, 9.24, 14.74, 15.42, m['Wall'], m['Zinc'], center=center, corner=.29)
    for side in range(4):
        span, plane = (15.8, 9.1) if side % 2 == 0 else (9.1, 15.8)
        for ratio in (-.87, -.29, .29, .87):
            trim_box(body, side, span * ratio, plane - .02, 7.91,
                     .22, .33, 12.68, m['Concrete'], center=center)
        for ratio in (-.58, 0, .58):
            u = span * ratio
            facade_panel(body, side, u - .075, u + .075, plane - .098,
                         8.56, 11.89, m['Zinc'], center=center)
    # The loading annex overlaps the south wall below the clerestory.
    body.box((27.25, 11.4, 7.99), (0, 7.68, 4.34), m['Wall'], bevel=.13)
    body.box((27.72, 11.72, .34), (0, 7.65, 8.37), m['Zinc'], bevel=.071)
    for x in (-8.6, 0, 8.6):
        trim_box(body, 0, x, 13.39, 2.99, 5.84, .21, 5.07, m['Concrete'])
        trim_box(body, 0, x, 13.507, 2.93, 5.49, .115, 4.77, m['Door'], bevel=.038)
        for z in (1.3, 2.35, 3.4, 4.45):
            facade_panel(body, 0, x - 2.67, x + 2.67, 13.58, z, z + .055, m['Soot'])
        facade_panel(body, 0, x - 2.8, x + 2.8, 13.401, 6.10, 7.42, m['Glass'])
    rooftop_unit(body, -8.8, 9.4, 8.54, 3.65, 1.85, 1.02, m['Zinc'], m['Soot'])
    body.lathe([(.62, 8.46), (.62, 9.18), (.81, 9.30)],
               m['Zinc'], (9.3, 9.0, 0), segments=8)
    body.box((7.1, 3.14, 2.8), (-.4, -9.5, 16.07), m['Wall'], bevel=.12)
    rooftop_unit(body, -.5, -1.2, 14.74, 4.2, 2.5, 1.65, m['Zinc'], m['Soot'])
    chimney(body, m, -8.3, -6.4, 14.67, 45, 1)
    chimney(body, m, 7.85, -5.05, 14.67, 41.60, .90)
    root = fp.node('Body', body)
    fp.collision_box(1, (32, 27.6, 14.74), (0, -.5, 7.37), parent=root)
    fp.finish('factory_stacks')


if __name__ == '__main__':
    city_block_a()
    city_block_b()
    city_block_c()
    city_block_d()
    warehouse()
    factory_stacks()
