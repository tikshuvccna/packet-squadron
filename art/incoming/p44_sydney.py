"""Sydney Opera House and Sydney Harbour Bridge for Packet Squadron."""

import math
import os
import sys

from mathutils import Vector


ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def palette(rows):
    return {name: fp.mat(name, color, rough, metal)
            for name, color, rough, metal in rows}


def face(builder, vertices, material, smooth=False):
    polygon = builder.bm.faces.new(vertices)
    polygon.material_index = builder._mi(material)
    polygon.smooth = smooth


def vertices(builder, points):
    return [builder.bm.verts.new(point) for point in points]


def chamfered_rectangle(width, length, cut, y=0):
    x, d = width / 2, length / 2
    return [(-x + cut, y - d), (x - cut, y - d), (x, y - d + cut),
            (x, y + d - cut), (x - cut, y + d), (-x + cut, y + d),
            (-x, y + d - cut), (-x, y - d + cut)]


def podium(builder, m, detail):
    courses = (
        # Width, length, corner cut, centre Y, bottom and top.
        (120, 185, 8, 0, 0, 4.4, 'Foundation'),
        (115, 175, 7, -1, 4.37, 4.9, 'StoneEdge'),
        (110, 162, 6, 0, 4.87, 8.4, 'Sandstone'),
        (97, 130, 5, -16, 8.37, 11.23, 'Sandstone'),
        (98, 131, 5, -16, 11.20, 11.5, 'StoneEdge'),
    )
    for width, length, cut, y, bottom, top, material in courses:
        builder.prism(chamfered_rectangle(width, length, cut, y), top - bottom,
                      m[material], loc=(0, 0, (bottom + top) / 2))

    stair_flights = ((49.18, 8.4, 3.075, 18, 1.58, 65),
                     (80.9, 4.9, 3.475, 16, .69, 62))
    for y, base, rise, count, tread, width in stair_flights:
        if not detail:
            tread *= count / 3
            count = 3
        # One solid stepped profile, so adjacent risers share edges.
        section = [(y - .08, base - .04), (y + count * tread, base - .04)]
        for step in reversed(range(count)):
            high = base + rise * (count - step) / count
            section.extend(((y + (step + 1) * tread, high), (y + step * tread, high)))
        section.append((y - .08, base + rise))
        # Local prism X/Y/Z maps to world Y/Z/X.
        builder.prism(section, width, m['StoneEdge'], loc=(-9, 0, 0),
                      rot=(math.pi / 2, 0, math.pi / 2))

    if not detail:
        return

    bay = fp.Builder()
    bay.box((.18, 3.80, 1.58), (0, 0, 9.78), m['Glass'])
    bay.box((.23, .10, 1.57), (.03, 0, 9.78), m['Mullion'])
    bay.box((.34, 3.84, .14), (.05, 0, 8.98), m['StoneEdge'])
    bay.box((.33, .24, 1.69), (.04, -1.94, 9.77), m['StoneEdge'])
    for side in (-1, 1):
        for index in range(27):
            builder.add(bay, offset=(side * 48.53, -68.5 + index * 4.16, 0),
                        scale=(side, 1, 1))
        for z in (1.46, 2.92):
            builder.box((.045, 168, .052), (side * 60.002, 0, z), m['Sandstone'])


def sail_point(shape, t, u, inside=False, rib=0):
    x, y, base, length, half_width, height, setback, lean, heading = shape
    progress = math.sin(t * (.78 if inside else 1)) / math.sin(1)
    lift = progress ** 2 * (2.55 - 1.55 * progress)
    across = math.sin(1.14 * u) / math.sin(1.14)
    shoulder = (1 - math.cos(1.38 * u)) / (1 - math.cos(1.38))
    arch = math.cos(.19 + (math.pi / 2 - .19) * abs(u)) / math.cos(.19)
    span = half_width * (.88 if inside else 1) + rib
    rise = height * (.78 if inside else 1)
    px = x + heading * progress * (lean + span * across)
    py = y + heading * progress * (length - setback * shoulder)
    pz = base + (-.13 if inside else .14) + (rise * lift + rib * progress) * arch
    return px, py, pz


def sail_skin(builder, shape, m, rows, columns, detail):
    across = [2 * index / columns - 1 for index in range(columns + 1)]
    outer, inner = [], []
    for row in range(1, rows + 1):
        t = row / rows
        outer_points = []
        for column, u in enumerate(across):
            # Continuous raised ribs and slightly bowed tile courses follow the shell.
            rib = .15 if detail and column % 4 == 0 else 0
            course = t
            if detail:
                course += .22 * math.sin(math.pi * t) * (1 - abs(u)) / rows
            outer_points.append(sail_point(shape, course, u, rib=rib))
        outer.append(vertices(builder, outer_points))
        inner.append(vertices(builder, [sail_point(shape, t, u, inside=True) for u in across]))

    outer_heel = builder.bm.verts.new(sail_point(shape, 0, 0))
    inner_heel = builder.bm.verts.new(sail_point(shape, 0, 0, inside=True))
    # A rounded white fascia turns back to the narrower, recessed ceramic throat.
    lip = vertices(builder, [tuple(a.co[k] + (b.co[k] - a.co[k]) * weight
                                   for k, weight in enumerate((.30, .16, .34)))
                             for a, b in zip(outer[-1], inner[-1])])
    for column in range(columns):
        roof = m['Tile']
        if detail and (column // 4) % 3 == 1:
            roof = m['CreamTile']
        face(builder, (outer_heel, outer[0][column + 1], outer[0][column]), roof, True)
        face(builder, (inner_heel, inner[0][column], inner[0][column + 1]), m['Soffit'], True)
        for row in range(1, rows):
            tile = m['TileCourse'] if detail and row % 7 == 0 else roof
            face(builder, (outer[row - 1][column], outer[row - 1][column + 1],
                           outer[row][column + 1], outer[row][column]), tile, True)
            face(builder, (inner[row - 1][column + 1], inner[row - 1][column],
                           inner[row][column], inner[row][column + 1]), m['Soffit'], True)
        for rim, inset, tile in ((outer[-1], lip, 'Tile'), (lip, inner[-1], 'CreamTile')):
            face(builder, (rim[column], rim[column + 1], inset[column + 1], inset[column]),
                 m[tile], True)

    for column in (0, columns):
        edge = [outer_heel] + [ring[column] for ring in outer] + [lip[column]]
        edge.extend(ring[column] for ring in reversed(inner))
        edge.append(inner_heel)
        # The outside and the shorter underside share the heel and close at the eave.
        for row in range(rows):
            polygon = (edge[row], edge[row + 1], edge[-row - 2], edge[-row - 1])
            face(builder, polygon if column == 0 else polygon[::-1], m['Soffit'])
        polygon = (outer[-1][column], lip[column], inner[-1][column])
        face(builder, polygon if column == 0 else polygon[::-1], m['Tile'])
    return inner[-1]


def sail_glazing(builder, shape, m, throat, detail):
    # Follow every vertex of the ceramic throat so the glazing seals against the reveal.
    columns = len(throat) - 1
    stops = [(0, False)]
    for index in range(1, columns):
        mullion = detail and index % 2 == 0
        if mullion:
            stops.append((index - .071, False))
        stops.append((index, mullion))
        if mullion:
            stops.append((index + .071, True))
    stops.append((columns, False))
    levels = (0, .43, .443) if detail else (0,)
    grid = []
    base = shape[2] - .18
    for stop, _ in stops:
        index = int(stop)
        fraction = stop - index
        top = throat[index]
        if fraction:
            top = builder.bm.verts.new(top.co.lerp(throat[index + 1].co, fraction))
        x, y, z = top.co
        column = vertices(builder, [(x, y - shape[-1] * (1 - level) * 1.05, base + (z - base) * level)
                                    for level in levels])
        grid.append(column + [top])
    for j in range(1, len(stops)):
        for i in range(1, len(levels) + 1):
            mat = m['Tile'] if stops[j][1] or i == 2 else m['SailGlass']
            polygon = (grid[j][i - 1], grid[j - 1][i - 1], grid[j - 1][i], grid[j][i])
            face(builder, polygon, mat)


def opera_house():
    fp.reset()
    m = palette((
        ('Foundation', '#a48c70', .88, 0), ('Sandstone', '#b29a7e', .83, 0),
        ('StoneEdge', '#c9b89e', .75, 0), ('Tile', '#f1eee2', .33, 0),
        ('CreamTile', '#eae4d4', .41, 0), ('TileCourse', '#e4dece', .43, 0),
        ('Soffit', '#ddd6c6', .61, 0), ('Glass', '#35464a', .27, .23),
        ('Mullion', '#62564a', .59, .28), ('SailGlass', '#8da9b4', .33, .14),
    ))
    sails = (
        # Heel X/Y, deck Z, reach, half span, rise, lip setback, lean, north/south.
        ((-24, -44, 11.5, 65, 22, 55.20, 17, -.7, 1), 19, 32),
        ((22, -38, 11.5, 62, 20, 48.5, 15, 1.0, 1), 19, 32),
        ((-24, -34, 11.5, 39, 16, 32, 13, .9, -1), 17, 32),
        ((22, -28, 11.5, 37, 14.5, 28.5, 11, -1.2, -1), 15, 28),
        ((-24, 12, 11.5, 35.5, 17.5, 33, 10, 1.4, 1), 15, 28),
        ((22, 16, 11.5, 30.5, 14.5, 27, 9, -1.2, 1), 15, 28),
        ((31, 50, 8.4, 23, 6.5, 12.3, 6.5, 1.0, 1), 11, 24),
        ((45.25, 51, 8.4, 18, 5.8, 9.8, 5, .35, 1), 11, 24),
    )
    body, lod = fp.Builder(), fp.Builder()
    for builder, detail in ((body, True), (lod, False)):
        podium(builder, m, detail)
        # Opposing roofs spring from a shared low stone hall volume at their heels.
        for x, y in ((-24, -39), (22, -33)):
            builder.prism(chamfered_rectangle(14, 25, 2.4, y), 2.45, m['Sandstone'],
                          loc=(x, 0, 12.675))
        for shape, rows, columns in sails:
            throat = sail_skin(builder, shape, m, rows if detail else 5, columns if detail else 8, detail)
            sail_glazing(builder, shape, m, throat, detail)

    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (109, 172, 8.3), (0, 0, 4.15), parent=root)
    fp.collision_box(2, (85, 116, 19), (-1, -13, 17.7), parent=root)
    fp.finish('opera_house')


def section_bar(builder, start, end, width, depth, material, flanged=False):
    """Width lies across the member and depth in the perpendicular direction."""
    a, b = Vector(start), Vector(end)
    direction = (b - a).normalized()
    across = Vector((0, 1, 0)).cross(direction).normalized()
    normal = direction.cross(across)
    w, d = width / 2, depth / 2
    if flanged:
        web = .29 * w
        inset = .70 * d
        outline = [(-w, -d), (w, -d), (w, -inset), (web, -inset), (web, inset),
                   (w, inset), (w, d), (-w, d), (-w, inset), (-web, inset),
                   (-web, -inset), (-w, -inset)]
    else:
        outline = [(-w, -d), (w, -d), (w, d), (-w, d)]
    builder.skin([[origin + across * x + normal * y for x, y in outline]
                  for origin in (a, b)], material, smooth=False)


def arch_height(x, upper):
    f = (x / 221.5) ** 2
    return (132.35 - 73.35 * f) if upper else (116.5 - 83.5 * f)


def bridge_arch(builder, m, detail):
    bays = 28 if detail else 12
    xs = [-221.5 + 443 * index / bays for index in range(bays + 1)]
    rail_y = 15.25
    for y in (-rail_y, rail_y):
        for upper in (False, True):
            width, depth = (3.3, 3.3) if upper else (4.0, 3.6)
            rings = [[(x, y + sy * width / 2, arch_height(x, upper) + sz * depth / 2)
                      for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x in xs]
            builder.skin(rings, m['ArchSteel'], smooth=False)
        for index, x in enumerate(xs):
            lo, hi = arch_height(x, False), arch_height(x, True)
            if detail or index % 2 == 0:
                section_bar(builder, (x, y, lo), (x, y, hi), 1.12, 1.70, m['ArchSteel'])
            if index < bays:
                neighbor = xs[index + 1]
                left_upper = min(index, bays - index - 1) % 2 == 0
                section_bar(builder, (x, y, arch_height(x, left_upper)),
                            (neighbor, y, arch_height(neighbor, not left_upper)),
                            1.32, 1.85, m['ArchSteel'], detail)
            if lo > 53 and (detail or index % 2 == 0):
                section_bar(builder, (x, y, 48.6), (x, y, lo),
                            .79, .87, m['HangerSteel'])
                if detail:
                    builder.box((1.40, 1.56, 1.6), (x, y, 51.35), m['ArchSteel'])
                    builder.box((1.27, 1.45, 1.35), (x, y, lo - 1.5), m['ArchSteel'])
            if detail:
                builder.box((2.52, .20, 2.64), (x, y + math.copysign(1.94, y), lo), m['JointSteel'])

    for index, x in enumerate(xs):
        lo, hi = arch_height(x, False), arch_height(x, True)
        if detail or index % 2 == 0:
            for z, radius in ((lo, .68), (hi, .59)):
                builder.beam((x, -rail_y, z), (x, rail_y, z), radius, m['ArchSteel'], 4)
        if index < bays and detail:
            neighbor = xs[index + 1]
            side = -rail_y if index % 2 else rail_y
            for upper in (False, True):
                z = arch_height(x, upper)
                tz = arch_height(neighbor, upper)
                builder.beam((x, side, z), (neighbor, -side, tz), .48, m['HangerSteel'], 4)


def deck_strip(builder, x, y, z, length, width, material):
    face(builder, vertices(builder, [(x + sx * length / 2, y + sy * width / 2, z)
                                    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), material)


def bridge_deck(builder, m, detail):
    builder.box((500, 38.5, 1.75), (0, 0, 49.45), m['JointSteel'])
    builder.box((499.8, 22.8, .28), (0, -2.89, 50.39), m['Asphalt'])
    builder.box((499.62, 10.35, .24), (0, 13.85, 50.37), m['RailBed'])
    for y in (-18.34, 17.95):
        builder.box((499.76, 1.74, .38), (0, y, 50.51), m['GraniteTrim'])
    for y in (-17.6, 17.6):
        builder.box((499.5, .87, .85), (0, y, 45.35), m['ArchSteel'])
        builder.box((499.5, .64, .55), (0, y, 48.55), m['ArchSteel'])
    if not detail:
        for y in (-17.6, 17.6):
            for x in range(-225, 250, 50):
                section_bar(builder, (x - 24, y, 45.5), (x + 24, y, 48.4),
                            .4, .35, m['ArchSteel'])
        return

    bay_width = 500 / 56
    bay = fp.Builder()
    for y in (-17.6, 17.6):
        section_bar(bay, (0, y, 45.35), (0, y, 48.65), .38, .48, m['JointSteel'])
        section_bar(bay, (0, y, 45.47), (bay_width / 2, y, 48.65), .36, .40, m['ArchSteel'])
        section_bar(bay, (bay_width / 2, y, 48.65), (bay_width, y, 45.47), .36, .40, m['ArchSteel'])
    for y in (-18.96, 18.73):
        for x in (2.22, 6.67):
            bay.box((.12, .15, 1.11), (x, y, 51.22), m['HangerSteel'])
    for y in (-10.5, -6.6, -2.7, 1.2, 5.1):
        deck_strip(bay, 4.45, y, 50.552, 2.95, .095, m['RoadLine'])
    for index in range(56):
        builder.add(bay, offset=(-250 + index * bay_width, 0, 0))
    for index in range(41):
        x = -244 + 488 * index / 40
        builder.box((.7, 36.6, .93), (x, 0, 48.23), m['JointSteel'])
        if index % 2 == 0:
            builder.box((.47, 35.4, .41), (x, 0, 45.33), m['JointSteel'])
    for y in (-18.96, 18.73):
        for z in (51.16, 51.76):
            builder.box((499.7, .10, .115), (0, y, z), m['HangerSteel'])
    for y in (-14.18, 8.42):
        deck_strip(builder, 0, y, 50.552, 499.7, .09, m['RoadLine'])
    for y in (9.52, 10.96, 12.54, 13.98):
        builder.box((499.6, .092, .115), (0, y, 50.543), m['HangerSteel'])
    tie_pair = fp.Builder()
    for y in (10.24, 13.26):
        deck_strip(tie_pair, 0, y, 50.512, .29, 2.04, m['Asphalt'])
    for index in range(251):
        builder.add(tie_pair, offset=(-249.5 + index * 1.996, 0, 0))


def bridge_pylon(builder, m, detail):
    # Profile is given as Z, X width, Y depth, and clipped corner length.
    tiers = ((0, 25.6, 15.0, 1.0), (5.8, 25.6, 15.0, 1.0),
             (7, 24.6, 14.5, .9), (33, 21.4, 13.3, .72),
             (36, 19.2, 12.1, .62), (74, 18.2, 11.7, .58),
             (75, 19.8, 12.9, .51), (77, 20.3, 13.4, .46),
             (78, 19.0, 12.7, .42), (82, 18.85, 12.62, .42),
             (82.6, 17.1, 11.8, .37), (87.3, 16.8, 11.5, .33),
             (87.7, 18.2, 12.4, .36), (89, 18.2, 12.4, .36),
             (89.5, 17.1, 11.3, .36))
    if not detail:
        tiers = tuple(tiers[index] for index in (0, 2, 4, 5, 7, 10, 13, 14))
    rings = [[(x, y, z) for x, y in chamfered_rectangle(width, depth, cut)]
             for z, width, depth, cut in tiers]
    builder.skin(rings, m['Granite'], smooth=False)
    if not detail:
        return

    for sx in (-1, 1):
        for sy in (-1, 1):
            rings = [[(x + sx * centre_x, y + sy * centre_y, z)
                      for x, y in chamfered_rectangle(width, depth, .24)]
                     for z, width, depth, centre_x, centre_y in
                     ((33, 2.60, 2.46, 8.33, 4.92), (36, 2.37, 2.28, 8.21, 5.32),
                      (73.7, 2.26, 2.07, 7.99, 5.20), (75.7, 2.80, 2.55, 7.95, 5.15))]
            builder.skin(rings, m['GraniteTrim'], smooth=False)
        # Narrow inspection windows with projecting lintels and sills.
        for z in (59.5, 65.3, 70.8, 84.3):
            if z < 74:
                dx, dy = -.50 / 38, -.20 / 38
                x_edge, y_edge = 9.60 + dx * (z - 36), 6.05 + dy * (z - 36)
            else:
                dx = dy = -.15 / 4.7
                x_edge, y_edge = 8.55 + dx * (z - 82.6), 5.90 + dy * (z - 82.6)
            for window in (-1.51, 1.51):
                corners = ((-.395, -.96), (.395, -.96), (.395, .96), (-.395, .96))
                x_face = [(sx * (x_edge + .026 + dx * h), window + w, z + h) for w, h in corners]
                y_face = [(window * 1.35 + w, sx * (y_edge + .026 + dy * h), z + h) for w, h in corners]
                face(builder, vertices(builder, x_face if sx > 0 else x_face[::-1]), m['Window'])
                face(builder, vertices(builder, y_face if sx < 0 else y_face[::-1]), m['Window'])
                builder.box((.22, 1.05, .14), (sx * (x_edge + .08), window, z - .93), m['GraniteTrim'])
                builder.box((1.06, .22, .14), (window * 1.35, sx * (y_edge + .08), z - .93), m['GraniteTrim'])
        for z in (10, 13, 16, 19, 22, 25, 28, 31, 38, 41, 44, 47, 50, 53, 56, 62.3, 68.2, 72.7):
            if z < 33:
                f = (z - 7) / 26
                x_edge, y_edge = 12.30 - 1.60 * f, 7.25 - .60 * f
            else:
                f = (z - 36) / 38
                x_edge, y_edge = 9.60 - .50 * f, 6.05 - .20 * f
            fx, fy = (x_edge - 1.02, y_edge - 1.02) if z < 33 else (6.9, 3.95)
            for coordinates in (
                [(x, sx * (y_edge + .025), z + h) for x, h in
                 ((-fx, -.023), (fx, -.023), (fx, .023), (-fx, .023))],
                [(sx * (x_edge + .025), y, z + h) for y, h in
                 ((-fy, -.023), (fy, -.023), (fy, .023), (-fy, .023))],
            ):
                outward = (sx < 0) if coordinates[0][1] == coordinates[1][1] else (sx > 0)
                face(builder, vertices(builder, coordinates if outward else coordinates[::-1]), m['Mortar'])


def harbour_bridge():
    fp.reset()
    m = palette((
        ('ArchSteel', '#545b5c', .55, .50), ('HangerSteel', '#747c7d', .49, .55),
        ('JointSteel', '#42494a', .59, .46), ('Granite', '#aa9b88', .83, 0),
        ('GraniteTrim', '#b9ab99', .79, 0), ('Mortar', '#918576', .88, 0),
        ('Window', '#333b3a', .47, .17), ('Asphalt', '#484747', .91, 0),
        ('RailBed', '#686762', .90, 0), ('RoadLine', '#c9c2a8', .83, 0),
    ))
    body, lod = fp.Builder(), fp.Builder()
    for builder, detail in ((body, True), (lod, False)):
        bridge_arch(builder, m, detail)
        bridge_deck(builder, m, detail)
        pylon = fp.Builder()
        bridge_pylon(pylon, m, detail)
        for x in (-229, 229):
            for y in (-20.5, 20.5):
                builder.add(pylon, offset=(x, y, 0))

    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (500, 38.5, 5.95), (0, 0, 47.925), parent=root)
    index = 2
    for x in (-229, 229):
        for y in (-20.5, 20.5):
            fp.collision_box(index, (20.5, 12.4, 89.5), (x, y, 44.75), parent=root)
            index += 1
    fp.finish('harbour_bridge')


if __name__ == '__main__':
    opera_house()
    harbour_bridge()
