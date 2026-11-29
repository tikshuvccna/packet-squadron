"""Unmanned patrol gunboat and drone carrier for Packet Squadron.

Visible triangle counts by construction: up to 5,808 and 12,748.
Both assets place the waterline at world Z=0.
"""
import math
import os
import sys

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))

import bmesh
import fpkit as fp

FORWARD = (-math.pi / 2, 0, 0)


def materials():
    return {
        'Paint': fp.mat('Paint', '#41464e', .56, .48),
        'Paint2': fp.mat('Paint2', '#6e5c55', .63, .36),
        'Deck': fp.mat('Deck', '#2d3038', .78, .22),
        'BootTop': fp.mat('BootTop', '#28272b', .59, .28),
        'Underwater': fp.mat('Underwater', '#493634', .75, .23),
        'Steel': fp.mat('Steel', '#747b86', .43, .68),
        'Recess': fp.mat('Recess', '#1c1c26', .66, .29),
        'GlowPurple': fp.mat('GlowPurple', '#b351fc', .32, .23, 3.3),
        'Burnt': fp.mat('Burnt', '#292529', .89, .16),
        'Scorched': fp.mat('Scorched', '#53423e', .83, .25),
    }


def hull(builder, stations, bands, full=False, heel=0, break_end=None, drop=0):
    """Build watertight hull plating from keel to sheer, with a flat deck."""
    # (half-beam fraction, height) pairs from the port keel to port sheer.
    rings = []
    for y, width, keel, deck in stations:
        shoulder = .64 if full else .52
        half = [(.22 if full else .09, keel),
                (shoulder, keel * .74), (.91, -.28), (1.0, .18),
                (1.025, deck * .70), (.99, deck)]
        section = [(-width * f, z) for f, z in half]
        section.extend((width * f, z) for f, z in reversed(half))
        damaged = (break_end == 'first' and not rings
                   or break_end == 'last' and len(rings) == len(stations) - 1)
        # Cut the two bulkheads along different jagged profiles.
        fracture = (.20, -.16, .27, -.23, .16, -.17, .31, -.18, .12, -.30, .11, -.08)
        roll = .62 + .38 * abs(y) / max(abs(stations[0][0]), abs(stations[-1][0]))
        rings.append([
            builder.bm.verts.new((
                x * math.cos(heel * roll) + z * math.sin(heel * roll),
                y + (width * fracture[i] if damaged else 0),
                z * math.cos(heel * roll) - x * math.sin(heel * roll) - drop,
            ))
            for i, (x, z) in enumerate(section)
        ])

    n = len(rings[0])
    face_bands = (0, 0, 1, 2, 3, 4, 3, 2, 1, 0, 0, 0)
    faces = []
    for a, b in zip(rings, rings[1:]):
        for i, band in enumerate(face_bands):
            j = (i + 1) % n
            f = builder.bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = builder._mi(bands[band])
            faces.append(f)
    for end, ring in (('first', rings[0]), ('last', rings[-1])):
        if end == break_end:
            # Triangulate the nonplanar broken bulkhead against an inset core.
            center = sum((v.co for v in ring), ring[0].co * 0) / n
            center.y += (-1 if end == 'last' else 1) * stations[0][1] * .19
            hub = builder.bm.verts.new(center)
            for i in range(n):
                f = builder.bm.faces.new((hub, ring[i], ring[(i + 1) % n]))
                f.material_index = builder._mi(bands[1 if i in (1, 2, 3, 7, 8) else 0])
                faces.append(f)
        else:
            f = builder.bm.faces.new(ring)
            f.material_index = builder._mi(bands[2])
            faces.append(f)
    bmesh.ops.recalc_face_normals(builder.bm, faces=faces)


def tier(builder, x, y, levels, material):
    """Stack chamfered rectangular outlines. Levels are (z, width, length, cut, y_shift)."""
    rings = []
    for z, width, length, cut, shift in levels:
        a, b = width / 2, length / 2
        corners = ((a - cut, b), (-a + cut, b), (-a, b - cut), (-a, -b + cut),
                   (-a + cut, -b), (a - cut, -b), (a, -b + cut), (a, b - cut))
        rings.append([(x + u, y + shift + v, z) for u, v in corners])
    builder.skin(rings, material, smooth=False)


def tube(builder, x, y, z, length, radius, material, segments=16):
    """A sculpted tube with a bore visible from +Y."""
    builder.lathe([
        (radius * 1.10, 0), (radius * 1.12, length * .11),
        (radius * .91, length * .26), (radius * .82, length * .79),
        (radius, length * .83), (radius, length * .97),
        (radius * .91, length), (radius * .61, length),
        (radius * .61, length - radius * 1.75), (radius * .43, length - radius * 1.93),
    ], material, loc=(x, y, z), rot=FORWARD, segments=segments)


def turret(base, y, deck, scale, m):
    def at(x, dy, dz):
        return x * scale, y + dy * scale, deck + dz * scale

    def box(builder, size, offset, material, bevel):
        builder.box(tuple(d * scale for d in size), at(*offset), material,
                    bevel=bevel * scale)

    yaw = fp.Builder()
    yaw.lathe([(r * scale, z * scale) for r, z in (
        (1.33, -.08), (1.42, .08), (1.42, .21), (1.26, .32), (1.11, .38)
    )], m['Steel'], loc=at(0, 0, 0), segments=20)
    tier(yaw, 0, y, [
        (deck + z * scale, w * scale, l * scale, c * scale, dy * scale)
        for z, w, l, c, dy in (
            (.29, 2.50, 2.45, .32, -.12), (.50, 2.59, 2.42, .34, -.16),
            (.67, 2.36, 2.09, .40, -.25), (.78, 2.12, 1.79, .30, -.30)
        )
    ], m['Paint2'])
    for side in (-1, 1):
        x = side * 1.015
        box(yaw, (.39, 1.26, .83), (x, .01, .99), m['Paint'], .12)
        yaw.cylinder(.35 * scale, .15 * scale, at(side * 1.23, .04, 1.23),
                     m['Steel'], rot=(0, math.pi / 2, 0), segments=14)
        yaw.cylinder(.21 * scale, .035 * scale, at(side * 1.31, .04, 1.23),
                     m['GlowPurple'], rot=(0, math.pi / 2, 0), segments=14)
    yaw_node = fp.node('Yaw', yaw, pivot=at(0, 0, .20), parent=base)

    pitch = fp.Builder()
    pitch.cylinder(.19 * scale, 2.17 * scale, at(0, .04, 1.23),
                   m['Steel'], rot=(0, math.pi / 2, 0), segments=16)
    box(pitch, (1.53, 1.68, .92), (0, .03, 1.30), m['Paint'], .19)
    box(pitch, (.97, .92, .21), (0, -.18, 1.79), m['Paint2'], .06)
    box(pitch, (.92, .45, .08), (0, -.04, 1.90), m['GlowPurple'], .037)
    tube(pitch, *at(0, .68, 1.23), 2.93 * scale, .24 * scale, m['Steel'])
    for dy in (1.15, 1.34, 1.53):
        pitch.cylinder(.267 * scale, .071 * scale, at(0, dy, 1.23),
                       m['GlowPurple'], rot=FORWARD, segments=16)
    pitch_node = fp.node('Pitch', pitch, pivot=at(0, .04, 1.23), parent=yaw_node)
    fp.empty('Muzzle_1', at(0, 3.61, 1.23), parent=pitch_node)


def rail(builder, points, height, radius, m):
    """Two rail tubes carried by individual stanchions."""
    for x, y, z in points:
        builder.beam((x, y, z - .045), (x, y, z + height), radius * 1.28, m['Steel'], 6)
    for a, b in zip(points, points[1:]):
        for h in (.47 * height, height):
            builder.beam((a[0], a[1], a[2] + h), (b[0], b[1], b[2] + h),
                         radius, m['Steel'], 6)


def grilles(builder, x, y, z, width, length, m, slats):
    builder.box((width, length, .12 * width), (x, y, z), m['Recess'], bevel=.05 * width)
    for i in range(slats):
        v = y + length * ((i + .5) / slats - .5)
        builder.box((width * .84, .48 * length / slats, .088 * width),
                    (x, v, z + .061 * width), m['Steel'])


def ruptured_hull(builder, stations, fore_cut, aft_cut, m, full, drop):
    bands = [m['Burnt'], m['Scorched'], m['Burnt'], m['Scorched'], m['Burnt']]
    hull(builder, [*stations[:3], aft_cut], bands, full,
         heel=-.14, break_end='last', drop=drop)
    hull(builder, [fore_cut, *stations[4:]], bands, full,
         heel=.19, break_end='first', drop=drop)


def collapsed_structure(builder, x, y, z, s, m):
    # Low crushed shell, peeled roof plate and bent mast still fixed to the roof.
    builder.box((4.7 * s, 6.5 * s, 1.8 * s), (x, y, z + .42 * s), m['Burnt'],
                rot=(.12, -.24, -.16), taper=(.78, .79), bevel=.25 * s)
    builder.prism([(-2.0 * s, -2.3 * s), (1.9 * s, -2.0 * s), (2.18 * s, .70 * s),
                   (.5 * s, .24 * s), (-.14 * s, 1.58 * s), (-1.78 * s, 1.43 * s)],
                  .20 * s, m['Scorched'], loc=(x, y - .7 * s, z + 1.02 * s),
                  rot=(.29, -.21, -.27), bevel=.04 * s)
    foot = (x + .56 * s, y - 1.28 * s, z + .80 * s)
    kink = (x + .97 * s, y - 1.49 * s, z + 2.56 * s)
    tip = (x + 2.61 * s, y - 2.17 * s, z + 2.12 * s)
    builder.beam(foot, kink, .14 * s, m['Steel'], 8)
    builder.beam(kink, tip, .13 * s, m['Scorched'], 8, radius2=.065 * s)
    for sx in (-1, 1):
        builder.box((.23 * s, 1.62 * s, .16 * s),
                    (x + sx * 1.35 * s, y - 2.8 * s, z + .67 * s),
                    m['Scorched'], rot=(.18, sx * -.19, .08), bevel=.04 * s)


def gunboat():
    fp.reset()
    m = materials()
    stations = [
        (-15, 3.12, -.98, 2.07), (-13.8, 3.58, -1.45, 2.20),
        (-9.7, 3.85, -1.65, 2.28), (-3.7, 3.90, -1.65, 2.30),
        (3.8, 3.87, -1.57, 2.30), (8.7, 3.35, -1.36, 2.44),
        (11.9, 2.36, -1.00, 2.67), (14.1, 1.09, -.64, 2.91),
        (15, .12, -.41, 3.04),
    ]
    b = fp.Builder()
    hull(b, stations, [m['Underwater'], m['BootTop'], m['Paint'], m['Paint2'], m['Deck']])
    tier(b, 0, -3.9, [
        (2.25, 5.13, 9.2, .62, 0), (2.86, 5.38, 8.75, .76, .05),
        (4.12, 4.66, 7.10, .72, -.18), (4.31, 4.36, 6.75, .63, -.25)
    ], m['Paint'])
    tier(b, 0, -2.72, [
        (4.22, 4.06, 3.84, .51, 0), (4.54, 4.01, 3.74, .50, 0),
        (5.72, 3.58, 3.28, .45, -.47), (5.89, 3.57, 3.25, .44, -.49)
    ], m['Paint2'])
    # The front electro-optic strip follows the slope of the armored fascia.
    for x in (-.91, 0, .91):
        b.box((.84, .16, .75), (x, -1.22, 5.14), m['Recess'],
              rot=(.53, 0, 0), bevel=.07)
        b.box((.66, .09, .35), (x, -1.12, 5.18), m['GlowPurple'],
              rot=(.53, 0, 0), bevel=.037)
    tier(b, 0, -3.75, [
        (5.77, 1.48, 1.62, .22, 0), (6.12, 1.40, 1.39, .21, 0),
        (7.44, .56, .70, .13, -.41)
    ], m['Paint'])
    b.lathe([(.29, 7.37), (.50, 7.49), (.53, 7.79), (.40, 7.95)],
            m['Recess'], loc=(0, -4.16, 0), segments=16)
    b.lathe([(.513, 7.58), (.536, 7.61), (.536, 7.71), (.517, 7.74)],
            m['GlowPurple'], loc=(0, -4.16, 0), segments=16)
    for x in (-.37, .37):
        b.beam((x, -4.09, 7.69), (x * 1.36, -4.30, 8.37), .036, m['Steel'], 8,
               radius2=.018)
    b.box((2.40, .27, .24), (0, -4.06, 7.98), m['Paint2'], bevel=.064)
    b.box((1.92, .085, .10), (0, -3.90, 7.99), m['GlowPurple'], bevel=.024)

    tier(b, 0, -10.04, [
        (2.21, 4.01, 4.14, .45, 0), (2.47, 4.06, 4.18, .43, 0),
        (2.75, 3.37, 3.65, .44, .06)
    ], m['Paint2'])
    for side in (-1, 1):
        grilles(b, side * .88, -10.26, 2.75, 1.36, 2.64, m, 7)
        for y in (-6.52, -5.96, -5.40, -4.84, -4.28):
            b.box((.20, .31, .80), (side * 2.48, y, 3.24), m['Recess'],
                  rot=(0, side * -.26, -.10), bevel=.064)
        for y in (-7.52, .14):
            b.box((.39, 1.24, .44), (side * 2.78, y, 2.43), m['Paint2'], bevel=.093)
            b.box((.12, .71, .22), (side * 2.979, y, 2.48), m['GlowPurple'], bevel=.031)
        for y, z in ((-13.2, 2.21), (2.8, 2.29), (8.1, 2.42)):
            x = side * (2.01 if y != 2.8 else 3.19)
            b.cylinder(.17, .22, (x, y, z + .05), m['Steel'], segments=10)
            b.cylinder(.23, .105, (x, y, z + .17), m['Paint'], segments=10)
        rail(b, [(side * x, y, z) for x, y, z in (
            (2.64, -14.5, 2.11), (3.04, -13.0, 2.22), (3.28, -11.1, 2.25),
            (3.44, -9.0, 2.28), (3.49, -7.0, 2.29), (3.51, -5.0, 2.30)
        )], .76, .037, m)
        rail(b, [(side * x, y, z) for x, y, z in (
            (3.41, 2.3, 2.30), (3.39, 4.1, 2.31), (3.15, 6.1, 2.37),
            (2.87, 7.9, 2.42), (2.52, 9.45, 2.49), (1.92, 11.1, 2.62)
        )], .72, .033, m)
        # Recessed-looking stern outlets are seated into the transom.
        b.lathe([(.60, 0), (.61, .20), (.52, .32), (.41, .32),
                 (.39, .12), (.27, .10)], m['Recess'],
                loc=(side * 1.42, -14.90, .31), rot=(math.pi / 2, 0, 0), segments=16)
        b.lathe([(.53, .24), (.53, .29), (.495, .32), (.45, .32),
                 (.44, .27)], m['Steel'], loc=(side * 1.42, -14.925, .31),
                rot=(math.pi / 2, 0, 0), segments=16)
    tier(b, 0, 6.55, [
        (2.29, 3.72, 3.59, .56, 0), (2.47, 3.57, 3.37, .53, 0),
        (2.61, 3.26, 3.04, .47, -.04)
    ], m['Paint'])
    base = fp.node('Base', b)
    turret(base, 6.55, 2.61, 1.10, m)

    w = fp.Builder()
    ruptured_hull(w, stations, (.85, 3.79, -1.52, 1.96),
                 (-2.12, 3.83, -1.57, 2.03), m, False, .31)
    collapsed_structure(w, -.58, -6.48, 1.85, .95, m)
    w.box((2.77, 2.61, .84), (.52, 6.53, 2.08), m['Burnt'],
          rot=(.23, .20, .40), bevel=.25, taper=(.75, .89))
    w.beam((.75, 6.88, 2.23), (1.77, 8.63, 1.85), .30, m['Scorched'], 12, radius2=.18)
    w.beam((1.71, 8.52, 1.87), (1.57, 9.81, 1.37), .18, m['Burnt'], 10)
    fp.node('Wreck', w)
    fp.finish('gunboat')


def carrier_island(builder, m):
    tier(builder, 12.8, 4, [
        (9.97, 10.2, 42.5, 2.5, 0), (11.4, 10.4, 42.0, 2.5, 0),
        (16.25, 9.2, 35.8, 2.2, -1.5), (17.04, 8.5, 32.0, 2.1, -2.0)
    ], m['Paint'])
    tier(builder, 12.8, 5, [
        (16.89, 7.9, 21.4, 1.75, 0), (17.6, 8.5, 21.1, 1.8, .16),
        (20.45, 7.2, 18.1, 1.72, -.89), (21.00, 6.9, 17.45, 1.60, -.97)
    ], m['Paint2'])

    # Flush optics on the inclined front and both sides of the upper module.
    for x in (10.54, 12.8, 15.06):
        builder.box((2.07, .41, 1.90), (x, 14.49, 18.89), m['Recess'],
                    rot=(.72, 0, 0), bevel=.19)
        builder.box((1.66, .19, 1.17), (x, 14.61, 19.03), m['GlowPurple'],
                    rot=(.72, 0, 0), bevel=.09)
    for sign in (-1, 1):
        for y in (-1.8, 1.15, 4.1, 7.05):
            builder.box((.31, 2.66, 1.36), (12.8 + sign * 4.04, y, 18.8),
                        m['Recess'], rot=(0, sign * -.22, 0), bevel=.12)
            builder.box((.15, 2.19, .78), (12.8 + sign * 4.24, y, 18.85),
                        m['GlowPurple'], rot=(0, sign * -.22, 0), bevel=.065)
        for y in (-10.2, -7.8, -5.4, 8.3, 10.7, 13.1):
            builder.box((.58, 1.42, 1.65), (12.8 + sign * 4.98, y, 13.25),
                        m['Recess'], rot=(0, sign * -.123, 0), bevel=.14)

    tier(builder, 12.8, -9.05, [
        (16.67, 6.8, 5.6, 1.13, 0), (19.25, 6.3, 5.05, 1.0, -.27),
        (20.54, 5.68, 4.6, .88, -.74)
    ], m['Paint2'])
    grilles(builder, 12.8, -9.69, 20.54, 3.14, 3.08, m, 6)
    tier(builder, 12.8, -2.1, [
        (20.84, 4.17, 4.49, .61, 0), (21.9, 3.68, 4.1, .63, -.22),
        (26.45, 1.52, 1.98, .31, -1.34), (26.86, 1.34, 1.75, .26, -1.43)
    ], m['Paint'])
    for sign in (-1, 1):
        builder.beam((12.8 + 1.72 * sign, -3.27, 20.94),
                     (12.8 + .78 * sign, -3.47, 25.32), .13, m['Steel'], 8)
    builder.lathe([(.83, 26.62), (1.46, 26.93), (1.71, 27.37), (1.71, 27.85),
                   (1.42, 28.44), (.78, 28.79), (.29, 28.90)],
                  m['Paint'], loc=(12.8, -3.56, 0), segments=24)
    builder.lathe([(1.70, 27.37), (1.735, 27.43), (1.735, 27.70), (1.70, 27.76)],
                  m['GlowPurple'], loc=(12.8, -3.56, 0), segments=24)
    builder.beam((9.66, -3.53, 26.51), (15.94, -3.53, 26.51), .135, m['Steel'], 8)
    for x in (9.9, 15.7):
        builder.box((.57, .26, .83), (x, -3.53, 26.84), m['Paint2'], bevel=.096)


def launch_deck(builder, m):
    # Low armored catapult bed and flush guide lights leave the flight deck clear.
    tier(builder, -2.8, 2.5, [
        (10.02, 11.83, 124.0, 2.1, 0), (10.19, 11.62, 123.7, 2.08, 0)
    ], m['Recess'])
    for x in (-7.14, 1.54):
        builder.box((.79, 120.4, .12), (x, 2.5, 10.212), m['Steel'], bevel=.051)
        builder.box((.37, 117.0, .032), (x, 2.5, 10.285), m['BootTop'])
        for y in (-51, -41, -31, -21, -11, -1, 9, 19, 29, 39, 49, 59):
            builder.box((.43, 1.32, .044), (x, y, 10.294), m['GlowPurple'])
        for y in (-55.4, -35.4, -15.4, 4.6, 24.6, 44.6):
            builder.box((1.43, .46, .13), (x, y, 10.224), m['Paint2'])
    for y in (-60.3, -56.7):
        builder.box((6.72, .48, .06), (-2.8, y, 10.205), m['Paint2'], bevel=.023)

    # Retracted hangar lift, defined by its lip, seal and textured door leaves.
    tier(builder, -11.9, 3, [
        (10.02, 6.21, 24.75, .82, 0), (10.175, 6.14, 24.64, .78, 0)
    ], m['Steel'])
    tier(builder, -11.9, 3, [
        (10.125, 5.84, 24.32, .69, 0), (10.195, 5.74, 24.25, .66, 0)
    ], m['Paint2'])
    for y in (-7.1, -3.1, .9, 4.9, 8.9, 12.9):
        builder.box((5.24, .16, .039), (-11.9, y, 10.205), m['Recess'])
    for y in (-12.9, 19.0):
        builder.box((3.4, .53, .12), (-11.9, y, 10.15), m['Recess'], bevel=.044)
        builder.box((2.62, .23, .067), (-11.9, y, 10.21), m['GlowPurple'], bevel=.022)


def power_module(base, index, x, y, m):
    # The hot core is an independent node inside the fixed flight-deck armor.
    core = fp.Builder()
    tier(core, x, y, [
        (10.46, 3.85, 8.15, .58, 0), (11.10, 4.02, 8.41, .64, 0),
        (11.81, 3.58, 7.45, .63, 0), (11.92, 3.32, 7.12, .57, 0)
    ], m['Recess'])
    for v in (-2.67, -1.34, 0, 1.34, 2.67):
        core.box((3.28, .91, .37), (x, y + v, 11.97), m['GlowPurple'], bevel=.145)
    for sign in (-1, 1):
        core.box((.30, 6.68, .69), (x + sign * 1.89, y, 11.46),
                 m['GlowPurple'], rot=(0, sign * -.31, 0), bevel=.12)
    for v in (-3.50, 3.50):
        core.box((3.47, .92, .54), (x, y + v, 11.87), m['Steel'], bevel=.17)
    fp.node('WeakPoint_%d' % index, core, pivot=(x, y, 11.15), parent=base)


def drone_ship():
    fp.reset()
    m = materials()
    stations = [
        (-89.35, 13.3, -3.7, 8.42), (-78, 15.7, -5.05, 8.46),
        (-58, 17.35, -5.92, 8.49), (-28, 18.25, -6.10, 8.51),
        (21, 18.10, -6.02, 8.51), (51, 15.75, -5.60, 8.49),
        (70, 11.2, -4.53, 8.47), (81.5, 6.25, -3.16, 8.44),
        (88.95, .55, -1.14, 8.39),
    ]
    b = fp.Builder()
    hull(b, stations, [m['Underwater'], m['BootTop'], m['Paint'], m['Paint2'], m['Deck']],
         full=True)
    edge = [(-14.3, -90), (14.3, -90), (19.45, -78.0), (20, -57),
            (20, 41), (17.6, 62), (10.8, 79.5), (3.25, 88.5), (.74, 90),
            (-.74, 90), (-3.25, 88.5), (-10.8, 79.5), (-17.6, 62), (-20, 41),
            (-20, -57), (-19.45, -78.0)]
    b.skin([[(x * shrink, y * stretch, z) for x, y in edge]
            for z, shrink, stretch in (
                (7.83, .862, .995), (8.80, .976, 1.0),
                (9.76, 1.0, 1.0), (10.10, .99, .999)
            )], m['Paint2'], smooth=False)
    b.prism([(x * .989, y * .9988) for x, y in edge], .48, m['Deck'],
            loc=(0, 0, 9.877), bevel=.052)

    launch_deck(b, m)
    carrier_island(b, m)
    for side in (-1, 1):
        x = side * 12.65
        tier(b, x, -42, [
            (10.02, 6.55, 11.9, .85, 0), (10.43, 6.67, 11.62, .86, 0),
            (10.89, 5.78, 10.85, .79, 0)
        ], m['Paint'])
        for v in (-4.1, 4.1):
            b.box((5.45, .57, .72), (x, -42 + v, 10.89), m['Paint2'], bevel=.13)
        for y in (-68, -58, -32, -22, 33, 45, 57, 68, 76):
            xx = side * (17.75 if y < 40 else 18.6 - (y - 41) * .268)
            b.box((1.06, 2.09, .25), (xx, y, 10.19), m['Recess'], bevel=.086)
            b.box((.50, 1.41, .098), (xx, y, 10.326), m['GlowPurple'], bevel=.038)
        rail(b, [(side * u, v, 10.1) for u, v in (
            (14.1, -86.6), (16.53, -81), (17.78, -76), (18.15, -67),
            (18.35, -58), (18.35, -50)
        )], .91, .061, m)
        rail(b, [(side * u, v, 10.1) for u, v in (
            (18.25, 35), (18.15, 42), (17, 52), (15.94, 61),
            (13.05, 69), (10.03, 77), (6.7, 81.7)
        )], .90, .061, m)
        for y, i in ((-68, 1), (-43, 2), (-15, 3), (11, 3), (40, 4), (61, 5)):
            y0, w0, _, deck0 = stations[i]
            y1, w1, _, _ = stations[i + 1]
            belt_factor = 1 + .025 * (4.64 - .18) / (deck0 * .70 - .18)
            slope = belt_factor * (w1 - w0) / (y1 - y0)
            u = w0 * belt_factor + slope * (y - y0) + .07
            angle = -math.atan(slope)
            b.box((.84, 12.7, 1.16), (side * u, y, 4.64), m['Recess'],
                  rot=(0, 0, side * angle), bevel=.26)
            for offset in (-4.10, 0, 4.10):
                # Advance the detail along the same sweep as its backing plate.
                x = side * (u + .43 * math.cos(angle) - math.sin(angle) * offset)
                yy = y + .43 * math.sin(angle) + math.cos(angle) * offset
                b.box((.28, 3.53, .44), (x, yy, 4.66), m['GlowPurple'],
                      rot=(0, 0, side * angle), bevel=.09)
        for x in (side * 4.27, side * 8.77):
            b.lathe([(1.78, 0), (1.81, .7), (1.56, 1.4), (1.16, 1.4),
                     (1.06, .73), (.62, .49)], m['Recess'], loc=(x, -88.87, .47),
                    rot=(math.pi / 2, 0, 0), segments=20)
        grilles(b, side * 10.83, -70.6, 10.12, 3.2, 6.48, m, 6)

    tier(b, 0, 67.96, [
        (10.02, 10.8, 8.91, 1.54, 0), (10.52, 10.12, 8.51, 1.5, 0),
        (10.96, 8.49, 7.48, 1.37, -.13)
    ], m['Paint'])
    base = fp.node('Base', b)
    turret(base, 67.96, 10.96, 2.42, m)
    power_module(base, 1, -12.65, -42, m)
    power_module(base, 2, 12.65, -42, m)
    fp.collision_box(1, (35.8, 176.0, 15.7), (0, 0, 2.15), parent=base)

    w = fp.Builder()
    ruptured_hull(w, stations, (7.4, 17.94, -5.98, 7.97),
                 (-8.8, 17.86, -5.91, 7.70), m, True, 1.36)
    # Buckled flight-deck slabs with torn edges. Inner ends dive into the break.
    w.skin([
        [(-14, -87, 5.48), (14, -87, 8.63), (18, -48, 8.83), (16.6, -15.2, 7.94),
         (10, -11.7, 5.70), (3.2, -16.1, 6.72), (-6.2, -10.4, 4.76),
         (-18, -17.1, 4.30), (-19.3, -55, 4.48)],
        [(-14, -87, 6.56), (14, -87, 9.71), (18, -48, 9.91), (16.6, -15.2, 9.02),
         (10, -11.7, 6.78), (3.2, -16.1, 7.80), (-6.2, -10.4, 5.84),
         (-18, -17.1, 5.38), (-19.3, -55, 5.56)],
    ], m['Scorched'], smooth=False)
    w.skin([
        [(17.6, 11.8, 4.03), (18.7, 39, 4.29), (14.2, 61, 4.88), (2.1, 87, 6.99),
         (-8.8, 76, 8.67), (-16.5, 55, 9.10), (-18.2, 19.2, 9.18),
         (-14, 12.0, 8.1), (-7.3, 13.2, 6.72), (-1.2, 7.8, 6.11), (8.4, 14, 5.66)],
        [(17.6, 11.8, 5.06), (18.7, 39, 5.32), (14.2, 61, 5.91), (2.1, 87, 8.02),
         (-8.8, 76, 9.70), (-16.5, 55, 10.13), (-18.2, 19.2, 10.21),
         (-14, 12.0, 9.13), (-7.3, 13.2, 7.75), (-1.2, 7.8, 7.14), (8.4, 14, 6.69)],
    ], m['Scorched'], smooth=False)
    collapsed_structure(w, 9.55, -26, 8.05, 2.44, m)
    for x, y, z in ((-10.8, -43, 5.93), (12.2, -47, 8.73), (1.8, 65, 6.95)):
        w.box((5.1, 7.62, 1.19), (x, y, z), m['Burnt'],
              rot=(.17, -.28, .22), bevel=.31, taper=(.78, .89))
        w.box((4.37, 5.31, .43), (x + .38, y - .45, z + .61), m['Scorched'],
              rot=(.26, -.30, -.24), bevel=.15)
    for a, mid, end in (
        ((-13.3, -22, 5.25), (-12.5, -14.5, 5.65), (-9.8, -8.2, 2.55)),
        ((8.5, -18, 7.72), (8.7, -12.9, 7.04), (11.1, -6.8, 5.30)),
        ((-8.25, 20, 8.45), (-9.25, 13.2, 8.64), (-6.55, 5.72, 6.20)),
    ):
        w.beam(a, mid, .19, m['Steel'], 8)
        w.beam(mid, end, .19, m['Scorched'], 8, radius2=.11)
    fp.node('Wreck', w)
    fp.finish('drone_ship')


if __name__ == '__main__':
    gunboat()
    drone_ship()
