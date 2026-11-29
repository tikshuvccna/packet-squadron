"""Nile landmarks and scenery for Packet Squadron, in metres."""
import math
import os
import sys

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def face(builder, points, material, smooth=False):
    polygon = builder.bm.faces.new(points)
    polygon.material_index = builder._mi(material)
    polygon.smooth = smooth


def panel(builder, points, material):
    face(builder, [builder.bm.verts.new(p) for p in points], material)


def round_profile(builder, profile, segments):
    """Profile entries are (radius, height, material of the following surface)."""
    rings = [[builder.bm.verts.new((r * math.cos(math.tau * i / segments),
                                   r * math.sin(math.tau * i / segments), z))
              for i in range(segments)] for r, z, _ in profile]
    face(builder, rings[0][::-1], profile[0][2])
    for ((_, z0, material), (_, z1, _)), a, b in zip(
            zip(profile, profile[1:]), rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            face(builder, (a[i], a[j], b[j], b[i]), material, smooth=z0 != z1)
    face(builder, rings[-1], profile[-1][2])


def tower_lattice(body, stone, bevel, reveal):
    # A staggered stone screen. Terminal half diamonds close the top and bottom.
    levels = [(12.25 + 4.6 * i, 7.77) for i in range(29)]
    levels += [(145.82, 7.95), (151.68, 8.34), (157.53, 9.14),
               (163.17, 10.42), (168.26, 11.92), (172.25, 13.10)]
    bays = 20
    step = math.tau / bays

    def radius(z):
        for (z0, r0), (z1, r1) in zip(levels, levels[1:]):
            if z <= z1:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return levels[-1][1]

    for row, (z, _) in enumerate(levels):
        coords = []
        if row:
            coords.append((0, levels[row - 1][0]))
        coords.append((step / 2, z))
        if row < len(levels) - 1:
            coords.append((0, levels[row + 1][0]))
        coords.append((-step / 2, z))
        cell = fp.Builder()
        center_z = sum(h for _, h in coords) / len(coords)
        rings = []
        contours = [(0, 0)]
        if 29 <= row < len(levels) - 1:
            contours.append((.22, .045))
        contours.append((.36, .88))
        for inset, recess in contours:
            ring = []
            for a, h in coords:
                a *= 1 - inset
                h += (center_z - h) * inset
                r = radius(h) - recess
                ring.append(cell.bm.verts.new((r * math.cos(a), r * math.sin(a), h)))
            rings.append(ring)
        for depth, (a, b) in enumerate(zip(rings, rings[1:])):
            for i in range(len(coords)):
                j = (i + 1) % len(coords)
                material = bevel if depth or (len(rings) == 2 and i in (1, 2)) else stone
                face(cell, (a[i], a[j], b[j], b[i]), material)
        # The recess stays dark in the game's flat lighting, behind the cut stone.
        face(cell, rings[-1], reveal)
        for i in range(bays):
            body.add(cell, rot=(0, 0, (i + (row % 2) / 2) * step))


def cairo_tower():
    fp.reset()
    sandstone = fp.mat('Sandstone', '#c4a683', .85)
    stone = fp.mat('LatticeStone', '#d5b999', .81)
    bevel = fp.mat('CutStone', '#bda082', .85)
    recess = fp.mat('InsetStone', '#917761', .93)
    base = fp.mat('Granite', '#a39583', .88)
    glazing = fp.mat('Glass', '#535e59', .30, .15)
    metal = fp.mat('Bronze', '#7e6c54', .57, .43)
    beacon = fp.mat('GlowAviation', '#b9472b', .35, 0, 1.1)
    body = fp.Builder()

    # Broad low podium, slender shaft, then the widening lotus and observation deck.
    round_profile(body, [
        (14.72, 0, base), (15, .22, base), (15, 1.25, base), (14.65, 1.51, base),
        (12.95, 1.51, sandstone), (10.78, 1.74, sandstone),
        (10.78, 8.12, sandstone), (11.00, 8.24, stone), (11.00, 8.50, stone),
        (8.05, 11.52, sandstone), (8.05, 12.44, stone),
        (6.32, 12.46, recess), (6.32, 141.05, recess), (6.82, 151.68, recess),
        (7.68, 157.53, recess), (8.99, 163.17, recess), (10.43, 168.26, recess),
        (11.51, 171.99, recess), (13.19, 171.99, stone),
        (13.42, 172.36, stone), (13.42, 172.87, sandstone),
        (12.33, 173.13, metal),
        (12.38, 173.39, glazing), (12.55, 175.74, glazing),
        (13.08, 175.74, metal), (13.58, 175.99, stone),
        (13.58, 176.61, sandstone), (12.87, 177.11, stone), (12.72, 178.14, stone), (12.44, 178.32, stone),
        (12.13, 178.32, sandstone), (12.10, 177.33, sandstone),
        (5.25, 177.33, sandstone),
        (4.79, 179.27, sandstone), (4.30, 179.51, sandstone),
    ], 40)
    tower_lattice(body, stone, bevel, recess)

    mullion = fp.Builder()
    mullion.beam((12.33, 0, 173.28), (12.57, 0, 175.87), .105, metal, 4)
    for i in range(40):
        body.add(mullion, rot=(0, 0, math.tau * i / 40))

    # Stone entrance head, shadowed bronze doors and a few narrow podium openings.
    body.box((3.26, .49, 3.59), (0, 10.80, 3.50), recess, bevel=.11)
    body.box((2.94, .16, 3.40), (0, 11.025, 3.44), metal, bevel=.055)
    body.box((.057, .041, 3.22), (0, 11.122, 3.43), glazing)
    body.box((4.27, 1.08, .32), (0, 10.96, 5.43), stone, bevel=.066)
    for i in range(10):
        a = math.tau * (i + .5) / 10
        body.box((1.04, .19, 2.26), (-10.71 * math.sin(a), 10.71 * math.cos(a), 5.40),
                 metal, rot=(0, 0, a), bevel=.035)

    body.lathe([(1.22, 179.42), (1.22, 180.04), (.70, 180.50), (.66, 181.65),
                (.35, 182.03)], stone, segments=16)
    body.beam((0, 0, 181.87), (0, 0, 186.76), .31, metal, 10, radius2=.115)
    body.cylinder(.17, .30, (0, 0, 186.85), beacon, segments=10)
    for i in range(4):
        a = math.tau * i / 4
        x, y = 3.58 * math.cos(a), 3.58 * math.sin(a)
        body.cylinder(.13, .40, (x, y, 179.54), metal, segments=8)
        body.cylinder(.16, .18, (x, y, 179.79), beacon, segments=8)

    root = fp.node('Body', body)
    lod = fp.Builder()
    round_profile(lod, [
        (15, 0, base), (15, 1.45, base), (10.78, 1.62, sandstone),
        (10.78, 8.48, sandstone), (7.77, 12.30, bevel), (7.77, 139.0, bevel),
        (8.34, 151.68, bevel), (9.14, 157.53, bevel), (10.42, 163.17, bevel),
        (11.92, 168.26, bevel), (13.42, 172.36, stone), (13.42, 172.87, stone),
        (12.38, 173.39, glazing), (12.55, 175.74, glazing),
        (13.58, 175.99, sandstone), (13.58, 176.61, sandstone),
        (12.70, 178.27, sandstone), (5.08, 178.27, sandstone),
        (4.30, 179.51, sandstone),
    ], 28)
    lod.cylinder(.31, 7.55, (0, 0, 183.225), metal, radius2=.13, segments=8)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (10.9, 10.9, 158.0), (0, 0, 83.5), parent=root)
    fp.collision_box(2, (20.0, 20.0, 1.5), (0, 0, .75), parent=root)
    fp.collision_box(3, (15.2, 15.2, 8.6), (0, 0, 5.2), parent=root)
    fp.collision_box(4, (14.0, 14.0, 9.0), (0, 0, 165.8), parent=root)
    fp.collision_box(5, (17.5, 17.5, 10.0), (0, 0, 174.0), parent=root)
    fp.finish('cairo_tower')


# Y station, half beam, sheer height, and keel height, from stern to bow.
FELUCCA_STATIONS = [
    (-7.44, .055, 1.48, .58), (-6.83, .66, 1.26, -.14),
    (-5.63, 1.45, 1.08, -.65), (-3.86, 2.12, .93, -1.02),
    (-1.87, 2.44, .87, -1.17), (.15, 2.49, .86, -1.22),
    (2.15, 2.33, .94, -1.12), (4.18, 1.78, 1.13, -.85),
    (5.86, .98, 1.45, -.31), (6.93, .36, 1.74, .42), (7.46, .05, 1.97, 1.05),
]


def boat_hull(body, m, stations):
    rings = []
    for y, width, sheer, keel in stations:
        draft = sheer - keel
        # Follow the outer planking, then return through the open cockpit lining.
        section = [
            (1, 0), (.994, .058), (.961, .133), (.81, .47), (.49, .83),
            (0, 1), (-.49, .83), (-.81, .47), (-.961, .133), (-.994, .058),
            (-1, 0), (-.82, -.012), (-.70, .30), (-.41, .64),
            (.41, .64), (.70, .30), (.82, -.012),
        ]
        rings.append([body.bm.verts.new((width * x, y, sheer - f * draft))
                      for x, f in section])
    materials = [m[k] for k in ('Rail', 'Ochre', 'Hull', 'Hull', 'Keel', 'Keel',
                                'Hull', 'Hull', 'Ochre', 'Rail', 'Rail', 'Timber',
                                'Timber', 'Rail', 'Timber', 'Timber', 'Rail')]
    for a, b in zip(rings, rings[1:]):
        for i, mat in enumerate(materials):
            j = (i + 1) % len(a)
            face(body, (a[i], a[j], b[j], b[i]), mat, smooth=i in (2, 3, 4, 5, 6, 7))
    face(body, rings[0][::-1], m['Rail'])
    face(body, rings[-1], m['Rail'])


def boat_sail(body, cloth, seam):
    head = (-.24, -5.68, 16.00)
    tack = (.10, 6.25, 3.22)
    clew = (1.14, -5.63, 2.50)

    def cloth_point(u, v):
        w = 1 - u - v
        x, y, z = (u * a + v * b + w * c for a, b, c in zip(head, clew, tack))
        fullness = 3.7 * v * (1 - v) * (w + .55 * u)
        return (x + fullness, y + .45 * u * v - .11 * v * w,
                z - 1.22 * v * w - .38 * u * v)

    # Narrow seams are built into the sail mesh and follow the cut of its panels.
    cuts = (0, .009, .12, .255, .263, .38, .51, .518, .64, .757, .765, .88, 1)
    n = len(cuts) - 1
    rows = [[body.bm.verts.new(cloth_point(u, (1 - u) * j / max(1, n - i)))
             for j in range(n + 1 - i)] for i, u in enumerate(cuts)]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        mat = seam if i in (0, 3, 6, 9) else cloth
        for j in range(len(b)):
            face(body, (a[j], b[j], a[j + 1]), mat, smooth=True)
            if j + 1 < len(b):
                face(body, (b[j], b[j + 1], a[j + 1]), mat, smooth=True)
    return head, tack, clew


def felucca():
    fp.reset()
    m = {
        'Hull': fp.mat('HullEnamel', '#315d59', .68),
        'Keel': fp.mat('KeelTar', '#343936', .89),
        'Ochre': fp.mat('OchreStrake', '#b88744', .76),
        'Rail': fp.mat('Gunwale', '#795640', .76),
        'Timber': fp.mat('DeckTimber', '#aa7951', .82),
        'Cloth': fp.mat('CottonSail', '#eee1bc', .92),
        'Seam': fp.mat('CottonBinding', '#d8c7a4', .94),
        'Line': fp.mat('Hemp', '#8e795b', .91),
    }
    body = fp.Builder()
    boat_hull(body, m, FELUCCA_STATIONS)
    for y, widths, z in ((-5.92, (.57, 1.13, 1.39), .94),
                         (5.85, (1.22, .85, .44), 1.24)):
        body.prism([(-widths[0], -.75), (widths[0], -.75), (widths[1], 0),
                    (widths[2], .68), (-widths[2], .68), (-widths[1], 0)],
                   .12, m['Timber'], loc=(0, y, z))

    for y, w, z in ((-4.30, 3.37, .59), (-2.68, 3.80, .52),
                    (-.95, 4.09, .49), (1.12, 4.00, .51), (3.32, 3.33, .72)):
        body.box((w, .41, .14), (0, y, z), m['Timber'])
    body.box((.54, .62, .27), (-.21, 1.15, .40), m['Rail'])

    head, tack, clew = boat_sail(body, m['Cloth'], m['Seam'])
    body.beam((-.21, 1.09, .12), (-.23, 1.48, 9.22), .205, m['Timber'],
              10, radius2=.098)
    body.beam((.105, 6.50, 2.97), (-.25, -5.90, 16.24), .147, m['Timber'],
              10, radius2=.062)
    for z in (8.27, 8.36, 8.45):
        body.cylinder(.179, .061, (-.14, 1.47, z), m['Line'], segments=6)
    for x, y, z in ((.09, 6.43, 1.30), (.37, -5.95, 1.00)):
        body.lathe([(.11, z - .025), (.063, z + .057), (.063, z + .133),
                    (.115, z + .16)], m['Rail'], (x, y, 0), segments=6)
    body.beam(tack, (.03, 6.43, 1.36), .029, m['Line'], 5)
    body.beam(clew, (.31, -5.95, 1.06), .036, m['Line'], 5)
    body.beam((-.23, 1.48, 9.10), (-2.13, -.85, .83), .038, m['Line'], 5)
    body.beam((-.19, 1.48, 9.09), (2.13, -.82, .83), .038, m['Line'], 5)
    body.beam((0, -7.51, .40), (0, -7.49, 1.77), .081, m['Rail'], 7)
    body.beam((0, -7.49, 1.71), (0, -6.12, 1.46), .076, m['Timber'], 7)
    for z, width in ((.77, .18), (1.22, .28)):
        body.box((width, .23, .11), (0, -7.43, z), m['Rail'])
    body.prism([(-.57, -.25), (.68, -.31), (.82, .02), (.55, .14), (-.50, .14)],
               .096, m['Rail'], loc=(0, -7.45, .53), rot=(0, math.pi / 2, 0))

    root = fp.node('Body', body)
    lod = fp.Builder()
    lod.skin([[(0, y, keel), (width, y, sheer), (-width, y, sheer)]
              for y, width, sheer, keel in FELUCCA_STATIONS[::2]], m['Hull'])
    panel(lod, (head, tack, clew), m['Cloth'])
    lod.beam((-.21, 1.09, .12), (-.23, 1.48, 9.22), .19, m['Timber'], 5)
    lod.beam((.105, 6.50, 2.97), (-.25, -5.90, 16.24), .14, m['Timber'], 5)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (3.7, 8.5, 1.6), (0, -.23, -.06), parent=root)
    fp.collision_box(2, (1.4, 4.4, 1.14), (0, 5.02, .41), parent=root)
    fp.collision_box(3, (1.4, 3.8, .95), (0, -5.05, .50), parent=root)
    fp.finish('felucca')


def front_panel(builder, points, material, offset=0):
    """A front wall in local coordinates, viewed from negative Y."""
    panel(builder, [(x, offset, z) for x, z in points], material)


def wall_rect(builder, x0, x1, z0, z1, material, offset=0):
    if x1 - x0 > .0001 and z1 - z0 > .0001:
        front_panel(builder, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)],
                    material, offset)


def window_wall(builder, width, bands, surface, reveal, dark, wood):
    """Build solid-looking recessed openings into each elevation, course by course.

    Openings are (x centre, width, sill, spring height, arch rise, infill).
    """
    for low, high, openings in bands:
        left = -width / 2
        for center, w, sill, head, rise, fill in openings:
            a, b = center - w / 2, center + w / 2
            wall_rect(builder, left, a, low, high, surface)
            wall_rect(builder, a, b, low, sill, surface)
            crown = [(b, head)]
            if rise:
                crown += [(center + w / 4, head + rise * .76), (center, head + rise),
                          (center - w / 4, head + rise * .76)]
            crown += [(a, head)]
            front_panel(builder, crown[::-1] + [(b, high), (a, high)], surface)

            shape = [(a, sill), (b, sill)] + crown
            outer = [(x, 0, z) for x, z in shape]
            inner = [(center + (x - center) * .91, .19,
                      z + (.036 if i < 2 else -.042)) for i, (x, z) in enumerate(shape)]
            for i in range(len(shape)):
                j = (i + 1) % len(shape)
                panel(builder, (outer[i], outer[j], inner[j], inner[i]), reveal)
            panel(builder, inner, fill)
            if fill == wood:
                wall_rect(builder, center - .024, center + .024, sill + .039,
                          head - .049, dark, .174)
                if head - sill > 1.7:
                    wall_rect(builder, b - .25, b - .12, sill + .90, sill + .95, reveal, .174)
            elif head - sill > .8:
                if rise:
                    wall_rect(builder, a + .065, b - .065, sill + .068, sill + .122, wood, .168)
                wall_rect(builder, center - .027, center + .027, sill + .123,
                          head - .045, wood, .168)
            left = b
        wall_rect(builder, left, width / 2, low, high, surface)


def facade(body, front, angle, distance):
    body.add(front, offset=(distance * math.sin(angle), -distance * math.cos(angle), 0),
             rot=(0, 0, angle))


def terrace(body, width, depth, z, height, material):
    half_w, half_d = width / 2, depth / 2
    bottom, top = z - height / 2, z + height / 2
    rings = []
    for inset, h in ((0, bottom), (0, top - .043), (.04, top),
                     (.24, top), (.28, top - .043), (.28, bottom)):
        a, b = half_w - inset, half_d - inset
        rings.append([body.bm.verts.new((x, y, h)) for x, y in
                      ((a, b), (-a, b), (-a, -b), (a, -b))])
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(4):
            j = (i + 1) % 4
            face(body, (a[i], a[j], b[j], b[i]), material)


def clay_pot(body, x, y, z, material):
    body.lathe([(.18, z - .018), (.30, z + .22), (.285, z + .40),
                (.19, z + .62), (.145, z + .62), (.139, z + .43)],
               material, (x, y, 0), segments=7)


def house_nile_a():
    fp.reset()
    mud = fp.mat('AdobePlaster', '#c29c6e', .94)
    adobe = fp.mat('ExposedAdobe', '#a77c56', .95)
    lintel = fp.mat('SandRender', '#d7b88d', .89)
    stone = fp.mat('RiverStone', '#9b8870', .94)
    palm = fp.mat('PalmTimber', '#674934', .85)
    shutter = fp.mat('FadedTurquoise', '#54796d', .78)
    dark = fp.mat('DarkRecess', '#413930', .94)
    clay = fp.mat('BurntClay', '#a65c40', .87)
    body = fp.Builder()
    body.box((11.90, 11.80, .28), (0, 0, .14), stone, bevel=.095)

    elevations = [
        (math.pi, 5.42, 11.04,
         [(-3.40, 1.05, 1.03, 2.25, .22, dark), (.68, 1.48, .28, 2.48, .21, shutter),
          (3.68, .99, 1.18, 2.33, .18, shutter)],
         [(-3.30, 1.08, 3.98, 5.10, .20, shutter), (0, .96, 4.15, 5.21, .17, dark),
          (3.18, 1.10, 4.05, 5.09, .21, shutter)]),
        (0, 5.42, 11.04,
         [(-2.85, .97, 1.34, 2.43, .16, dark), (2.16, .91, 1.27, 2.32, .17, dark)],
         [(1.03, 1.11, 4.02, 5.14, .21, shutter)]),
        (math.pi / 2, 5.52, 10.84,
         [(-2.57, .84, 1.38, 2.43, .20, dark)],
         [(-2.85, 1.02, 4.02, 5.12, .18, shutter), (2.05, .88, 4.28, 5.18, .15, dark)]),
        (-math.pi / 2, 5.52, 10.84,
         [(2.77, .84, 1.41, 2.38, .18, shutter)],
         [(-2.70, .95, 4.15, 5.19, .18, dark)]),
    ]
    for angle, depth, width, bottom, top in elevations:
        wall = fp.Builder()
        window_wall(wall, width, [(.21, 3.23, bottom), (3.23, 6.02, top)],
                    mud, lintel, dark, shutter)
        # Small irregular areas of worn render and exposed adobe courses.
        for x, z, w in ((-4.71, .36, .51), (4.64, 3.31, .49)):
            front_panel(wall, [(x - w, z), (x + w, z), (x + .71 * w, z + .19),
                               (x + .24 * w, z + .23), (x - .67 * w, z + .40)],
                        adobe, -.014)
            wall_rect(wall, x - .68 * w, x + .68 * w, z + .096, z + .118, lintel, -.024)
        facade(body, wall, angle, depth)

    body.box((11.20, 11.03, .24), (0, 0, 6.02), lintel, bevel=.069)
    terrace(body, 11.00, 10.82, 6.49, .73, mud)
    # The roof access room rises from the back corner of the terrace.
    sx, sy = -2.68, -2.76
    body.box((4.06, 3.67, 2.54), (sx, sy, 7.32), mud)
    body.box((4.32, 3.96, .20), (sx, sy, 8.65), lintel, bevel=.047)
    body.box((1.17, .05, 1.88), (sx + .67, sy + 1.850, 7.07), dark)
    body.box((.98, .061, 1.78), (sx + .67, sy + 1.887, 7.05), palm)
    clay_pot(body, 3.90, -3.52, 6.14, clay)
    clay_pot(body, 3.25, -3.75, 6.14, clay)

    # A small palmwood shade over the entrance, socketed into the adobe wall.
    for x in (-1.76, .38):
        body.beam((x, 5.40, 2.59), (x, 6.19, 3.02), .075, palm, 4)
    for i in range(4):
        x = -1.91 + i * .807
        body.box((.106, .86, .13), (x, 5.79, 3.04), palm)
    body.box((2.58, .084, .17), (-.695, 6.19, 3.075), palm)
    body.box((2.63, .88, .058), (-.695, 5.80, 3.122), lintel, bevel=.017)

    root = fp.node('Body', body)
    lod = fp.Builder()
    lod.box((11.90, 11.80, .28), (0, 0, .14), stone)
    lod.box((11.08, 10.86, 6.58), (0, 0, 3.54), mud)
    lod.box((4.32, 3.96, 2.73), (sx, sy, 7.38), lintel)
    lod.box((1.39, .08, 2.39), (-.68, 5.46, 1.49), shutter)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (11.04, 10.84, 6.14), (0, 0, 3.07), parent=root)
    fp.collision_box(2, (4.06, 3.67, 2.59), (sx, sy, 7.41), parent=root)
    fp.finish('house_nile_a')


def balcony(body, x, z, concrete):
    body.box((5.24, 1.09, .19), (x, 5.75, z), concrete)
    outline = [(-2.54, 0), (-2.39, 0), (-2.39, .87), (2.39, .87),
               (2.39, 0), (2.54, 0), (2.54, 1.01), (-2.54, 1.01)]
    body.prism(outline, .67, concrete, loc=(x, 5.29, z + .42))


def house_nile_b():
    fp.reset()
    brick = fp.mat('FiredBrick', '#aa6952', .91)
    mortar = fp.mat('LimeMortar', '#c1977c', .95)
    plaster = fp.mat('DustyRender', '#c2a78e', .91)
    concrete = fp.mat('PrecastConcrete', '#b7a997', .86)
    aluminum = fp.mat('OxidizedAluminum', '#77756d', .68, .24)
    wood = fp.mat('ShutterWood', '#65695c', .83)
    glass = fp.mat('Glass', '#4e5c5b', .35, .12)
    roof = fp.mat('RoofMembrane', '#82766b', .94)
    tank = fp.mat('PolyWaterTank', '#726658', .77)
    body = fp.Builder()
    body.box((15.86, 11.31, .27), (0, -.06, .135), concrete, bevel=.084)

    for angle, distance, width, centers in (
            (math.pi, 5.30, 15.46, (-5.03, -2.40, 2.40, 5.03)),
            (0, 5.30, 15.46, (-5.17, 0, 5.17)),
            (math.pi / 2, 7.73, 10.60, (-.56,)),
            (-math.pi / 2, 7.73, 10.60, (.63,))):
        wall = fp.Builder()
        if angle == math.pi:
            ground = [(-5.06, 1.77, .63, 2.21, 0, glass), (0, 1.57, .26, 2.37, 0, wood),
                      (5.06, 1.77, .63, 2.21, 0, glass)]
        else:
            ground = [(centers[0], 1.32, .92, 2.12, 0, glass)]
            if angle == 0:
                ground.append((centers[-1], 1.32, .92, 2.12, 0, glass))
        window_wall(wall, width, [(.23, 2.67, ground)], plaster, concrete, glass, wood)
        floors = []
        for i in range(3):
            low = 2.67 + 3.04 * i
            openings = [(x, 1.45 if angle in (0, math.pi) else 1.37,
                         low + (.22 if angle == math.pi else .81), low + 2.42,
                         0, glass if i != 1 or x > 0 else wood) for x in centers]
            floors.append((low, low + 3.04, openings))
        window_wall(wall, width, floors, brick, mortar, glass, wood)

        # Short stretches of exposed mortar at the corners and around the top floor.
        for x, low in ((-.41 * width, floors[1][0]), (.39 * width, floors[2][0])):
            for n in range(4):
                z = low + .43 + .181 * n
                wall_rect(wall, x - .40, x + .40, z, z + .020, mortar, -.014)
                if n == 1:
                    u = x - .08
                    wall_rect(wall, u - .010, u + .010, z + .020, z + .181, mortar, -.014)
        facade(body, wall, angle, distance)

    body.box((15.66, 10.82, .21), (0, 0, 11.72), concrete, bevel=.038)
    body.box((15.18, 10.34, .09), (0, 0, 11.835), roof)
    terrace(body, 15.56, 10.72, 12.18, .79, brick)
    for z in (2.68, 5.72, 8.76):
        for x in (-3.715, 3.715):
            balcony(body, x, z, concrete)

    sx, sy = -4.14, -2.10
    body.box((3.46, 3.22, 2.02), (sx, sy, 12.875), plaster)
    body.box((3.72, 3.44, .18), (sx, sy, 13.92), concrete)
    body.box((.93, .075, 1.83), (sx + .56, sy + 1.621, 12.77), wood)
    body.box((1.86, 1.68, .31), (3.70, -2.64, 12.00), concrete)
    body.lathe([(.70, 12.142), (.76, 12.28), (.76, 13.29), (.69, 13.42),
                (.39, 13.53), (.33, 13.61)], tank, (3.70, -2.64, 0), segments=8)
    body.beam((4.44, -2.64, 12.44), (4.70, -2.64, 12.44), .049, aluminum, 5)
    body.beam((4.70, -2.64, 12.45), (4.70, -2.64, 11.84), .049, aluminum, 5)

    root = fp.node('Body', body)
    lod = fp.Builder()
    lod.box((15.86, 11.31, .27), (0, -.06, .135), concrete)
    lod.box((15.46, 10.60, 2.51), (0, 0, 1.47), plaster)
    lod.box((15.56, 10.72, 9.88), (0, 0, 7.62), brick)
    for z in (2.68, 5.72, 8.76):
        for x in (-3.715, 3.715):
            lod.box((5.24, 1.0, .34), (x, 5.72, z + .10), concrete)
    lod.box((3.72, 3.44, 2.15), (sx, sy, 12.93), plaster)
    lod.cylinder(.75, 1.5, (3.70, -2.64, 12.85), tank, segments=6)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (15.46, 10.60, 11.88), (0, 0, 5.94), parent=root)
    fp.collision_box(2, (3.46, 3.22, 2.06), (sx, sy, 12.91), parent=root)
    fp.finish('house_nile_b')


if __name__ == '__main__':
    cairo_tower()
    felucca()
    house_nile_a()
    house_nile_b()
