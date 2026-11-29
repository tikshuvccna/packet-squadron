"""Tower Bridge landmark for Packet Squadron, in metres with Z up."""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


TOWER_X = 38.5
HINGE_X = 31.3
HINGE_Z = 9.59
ROAD_Z = 10.8
DECK_HALF = 7.8
PORTAL_HALF = 7.95
PORTAL_SPRING = 14.75
PORTAL_RISE = 6.55


def palette():
    return {name: fp.mat(name, color, rough, metal) for name, color, rough, metal in (
        ('Granite', '#77736b', .86, 0),
        ('Stone', '#ae9d86', .88, 0),
        ('Dressing', '#c5b7a0', .83, 0),
        ('DeepStone', '#8a7e6e', .9, 0),
        ('Slate', '#4b5c69', .75, .05),
        ('Glass', '#26383f', .31, .28),
        ('BridgeBlue', '#427999', .46, .38),
        ('SteelBlue', '#31546a', .54, .34),
        ('Ivory', '#e1dfd2', .57, .19),
        ('Road', '#464748', .94, 0),
    )}


def chamfered(builder, x, y, profiles, material):
    """Vertical rings given as (z, half X, half Y, corner cut)."""
    rings = []
    for z, hx, hy, c in profiles:
        corners = ((hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c),
                   (-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c))
        rings.append([(x + u, y + v, z) for u, v in corners])
    builder.skin(rings, material, smooth=False)


def octagonal(builder, x, y, profiles, material, caps=True):
    rings = [[(x + r * math.cos(math.pi / 8 + i * math.pi / 4),
               y + r * math.sin(math.pi / 8 + i * math.pi / 4), z)
              for i in range(8)] for z, r in profiles]
    builder.skin(rings, material, smooth=False, caps=caps)


def span_box(builder, lo, hi, y, z, width, depth, material, bevel=0):
    builder.box((hi - lo, width, depth), ((lo + hi) / 2, y, z), material, bevel=bevel)


def ogive(half, spring, rise, steps):
    # Circular halves meeting at a point, with a vertical tangent at each jamb.
    offset = half * .57
    radius = half + offset
    angle = math.acos(offset / radius)
    right = [(radius * math.cos(angle * i / steps) - offset,
              spring + rise * math.sin(angle * i / steps) / math.sin(angle))
             for i in range(steps)]
    return [(-u, z) for u, z in right] + [(0, spring + rise)] + right[::-1]


def facing_prism(builder, profile, y, depth, material):
    # The profile is (horizontal, height). Its extrusion lies along Y.
    builder.prism(profile, depth, material, loc=(0, y, 0), rot=(math.pi / 2, 0, 0))


def arch_strip(builder, inner, outer, back, front, material):
    rings = [[(u, back, z), (u, front, z), (v, front, w), (v, back, w)]
             for (u, z), (v, w) in zip(inner, outer)]
    builder.skin(rings, material, smooth=False)


def facade_face(builder, vertices, material):
    polygon = builder.bm.faces.new([builder.bm.verts.new(co) for co in vertices])
    polygon.material_index = builder._mi(material)


def lancet(m, detailed=True):
    """Recess-coloured glazing with a projecting stone surround and sill."""
    b = fp.Builder()
    steps = 4 if detailed else 2
    profiles = []
    for w, rise, depth in ((.76, 1.30, -.14), (.68, 1.20, .23), (.55, 1.03, .15)):
        outline = [(-w, .06), *ogive(w, 2.48, rise, steps), (w, .06)]
        profiles.append([(u, depth, z) for u, z in outline])
    for outer, inner, material in zip(profiles, profiles[1:], (m['Dressing'], m['Stone'])):
        for a, c, d, e in zip(outer, outer[1:], inner[1:], inner):
            facade_face(b, (a, c, d, e), material)
    facade_face(b, profiles[-1], m['Glass'])
    b.box((1.53, .39, .17), (0, .065, .03), m['Dressing'])
    if detailed:
        for x, z, w, h in ((0, 1.71, .102, 3.29), (-.30, 1.16, .496, .071),
                           (.30, 1.16, .496, .071), (-.30, 2.17, .496, .071),
                           (.30, 2.17, .496, .071)):
            l, r, low, high = x - w / 2, x + w / 2, z - h / 2, z + h / 2
            facade_face(b, ((l, .169, low), (l, .169, high),
                            (r, .169, high), (r, .169, low)), m['Dressing'])
    return b


def portal(builder, m, steps):
    arch = ogive(PORTAL_HALF, PORTAL_SPRING, PORTAL_RISE, steps)
    # A single concave shell runs through the tower along X. The roadway void
    # and its underside are part of the shell's outline.
    outline = [(-10.05, 9.4), (-PORTAL_HALF, 9.4), *arch,
               (PORTAL_HALF, 9.4), (10.05, 9.4), (10.05, 22.55), (-10.05, 22.55)]
    builder.prism(outline, 14.64, m['Stone'], rot=(math.pi / 2, 0, math.pi / 2))


def portal_dressing(builder, m):
    trim = fp.Builder()
    half = PORTAL_HALF - .025
    inner = [(-half, 10.18), *ogive(half, PORTAL_SPRING, PORTAL_RISE - .025, 8),
             (half, 10.18)]
    outer = [(-8.59, 10.18), *ogive(8.59, PORTAL_SPRING, 7.32, 8), (8.59, 10.18)]
    arch_strip(trim, inner, outer, -.10, .37, m['Dressing'])
    for u in (-8.29, 8.29):
        trim.box((1.04, .54, .27), (u, .16, PORTAL_SPRING - .21), m['Dressing'], bevel=.048)
    for sign in (-1, 1):
        builder.add(trim, (sign * 7.32, 0, 0), rot=(0, 0, -sign * math.pi / 2))


def tower_masses(builder, m, simple):
    if simple:
        chamfered(builder, 0, 0, ((0, 12.65, 14, 3), (2.25, 12.11, 13.62, 2.8),
                                 (9.53, 10.97, 12.44, 2.1)), m['Granite'])
        portal(builder, m, 3)
        chamfered(builder, 0, 0, ((22.49, 7.19, 9.96, .68), (51.84, 7.54, 10.2, .76)),
                  m['Stone'])
        chamfered(builder, 0, 0, ((51.73, 7.41, 9.99, .67), (55.12, 5.4, 7.62, .57),
                                 (62.48, .16, 1.69, .10)), m['Slate'])
        return
    chamfered(builder, 0, 0, (
        (0, 12.65, 14, 3.0), (1.25, 12.65, 14, 3.0), (2.25, 12.11, 13.62, 2.8),
        (5.95, 11.7, 13.12, 2.42), (7.2, 11.7, 13.12, 2.42),
        (8.12, 10.97, 12.44, 2.1), (9.53, 10.97, 12.44, 2.1),
    ), m['Granite'])
    portal(builder, m, 8)
    chamfered(builder, 0, 0, (
        (22.49, 7.19, 9.96, .68), (26.8, 7.19, 9.96, .68),
        (40.65, 7.02, 9.78, .68), (49.94, 7.02, 9.78, .68),
        (50.65, 7.54, 10.2, .76), (51.84, 7.54, 10.2, .76),
    ), m['Stone'])
    chamfered(builder, 0, 0, (
        (51.73, 7.41, 9.99, .67), (52.2, 7.46, 10.04, .67),
        (55.12, 5.4, 7.62, .57), (58.33, 3.06, 5.14, .44),
        (62.35, .24, 1.76, .16), (62.48, .16, 1.69, .10),
    ), m['Slate'])


def turret(m, simple):
    b = fp.Builder()
    if simple:
        octagonal(b, 0, 0, ((8.0, 3.12), (23.49, 2.27), (49.36, 2.17),
                            (54.02, 2.48)), m['Stone'])
        octagonal(b, 0, 0, ((53.85, 2.49), (55.01, 2.18), (65, .035)), m['Slate'])
        return b
    octagonal(b, 0, 0, (
        (8.0, 3.12), (10.65, 3.12), (11.4, 2.7), (20.68, 2.63),
        (23.49, 2.27), (39.73, 2.17), (49.36, 2.17), (50.66, 2.61),
        (53.57, 2.61), (54.02, 2.48),
    ), m['Stone'])
    octagonal(b, 0, 0, ((53.85, 2.49), (54.46, 2.51), (55.01, 2.18),
                         (58.32, 1.42), (63.82, .16), (64.21, .11)), m['Slate'])
    b.lathe(((.13, 64.05), (.21, 64.34), (.18, 64.63), (.035, 65)),
            m['Dressing'], segments=8)
    for z, r in ((12.18, 2.83), (22.76, 2.51), (48.0, 2.32), (53.49, 2.70)):
        octagonal(b, 0, 0, ((z, r - .27), (z + .16, r), (z + .40, r - .27)),
                  m['Dressing'], caps=False)
    slit = lancet(m, detailed=False)
    # Two exposed cardinal facets carry tall stair slits and a belfry light.
    for ang in (0, math.pi / 2):
        for z, radius in ((25.1, 2.07), (43.55, 2.03), (51.9, 2.43)):
            b.add(slit, (-radius * math.sin(ang), radius * math.cos(ang), z),
                  rot=(0, 0, ang), scale=(.47, .75, .41 if z > 50 else .82))
    return b


def tower_details(b, m):
    portal_dressing(b, m)
    for z, hx, hy, depth in (
        (7.12, 11.78, 13.20, .27), (9.06, 11.04, 12.51, .34),
        (22.46, 7.46, 10.22, .64), (23.16, 7.31, 10.13, .27),
        (31.23, 7.29, 10.07, .36), (39.39, 7.23, 10.01, .52),
        (48.31, 7.34, 10.11, .39), (50.77, 7.70, 10.38, .47),
        (51.61, 7.65, 10.31, .27),
    ):
        chamfered(b, 0, 0, ((z, hx - .19, hy - .19, .8),
                            (z + .12, hx, hy, .85),
                            (z + depth, hx, hy, .85)), m['Dressing'])
    window = lancet(m)
    slit = lancet(m, detailed=False)
    for sign in (-1, 1):
        angle = 0 if sign == 1 else math.pi
        # Triplets of recessed Gothic lights beneath the main cornice.
        for z, surface, width, height in ((24.02, 9.97, 1.08, 1.50),
                                          (32.05, 9.91, 1.13, 1.53),
                                          (41.30, 9.78, 1.21, 1.64)):
            for u in (-3.04, 0, 3.04):
                b.add(slit if z < 25 else window, (u, sign * surface, z), rot=(0, 0, angle),
                      scale=(width, 1, height))
        for u in (-3.1, 0, 3.1):
            b.add(slit, (u, sign * 10.05, 12.2), rot=(0, 0, angle),
                  scale=(.71, .9, 1.67))
        for u in (-4.75, 4.75):
            b.box((.45, .38, 16.25), (u, sign * 9.9, 31.21), m['Stone'], bevel=.07)
            b.box((.68, .44, .24), (u, sign * 10.05, 39.12), m['Dressing'], bevel=.05)
        for u in (-3.8, -2.53, -1.26, 0, 1.26, 2.53, 3.8):
            b.box((.48, .55, .55), (u, sign * 9.93, 50.46), m['DeepStone'],
                  taper=(1.18, 1.1))
        # Quiet banding and occasional long ashlar faces on the lower masonry.
        for row in range(5):
            z = 11.18 + row * 1.34
            for u in (-4.5, -1.49, 1.49, 4.5):
                x = u + (.46 if row % 2 else -.38)
                if abs(x) < .82 or 2.36 < abs(x) < 3.83:
                    continue
                b.box((1.02 + .19 * (row % 3), .035, .24),
                      (x, sign * 10.055, z), m['DeepStone'])
        angle = -sign * math.pi / 2
        # Passage entries occupy the outer bays at the skybridge level.
        for z, surface, height in ((24.02, 7.19, 1.48), (32.05, 7.14, 1.54)):
            for u in (-4.83, -1.56, 1.56, 4.83):
                b.add(slit if z < 25 else window, (sign * surface, u, z), rot=(0, 0, angle),
                      scale=(1.06, 1, height))
        b.add(window, (sign * 7.03, 0, 41.30), rot=(0, 0, angle),
              scale=(1.32, 1, 1.65))
        for u in (-5.55, 5.55):
            b.add(slit, (sign * 7.04, u, 41.82), rot=(0, 0, angle),
                  scale=(1.25, 1, 1.36))
        for u in (-5.0, -3.75, -2.5, -1.25, 0, 1.25, 2.5, 3.75, 5.0):
            b.box((.53, .48, .56), (sign * 7.13, u, 50.48), m['DeepStone'])
    # Standing seams on the long slopes of the central leaded roof.
    for sign in (-1, 1):
        for u in (-1, 1):
            for f in (.34, .68):
                a = (u * 5.12 * f, sign * 7.64, 55.12)
                c = (u * 2.63 * f, sign * 5.16, 58.33)
                d = (u * .074 * f, sign * 1.79, 62.35)
                b.beam(a, c, .042, m['SteelBlue'], 4)
                b.beam(c, d, .042, m['SteelBlue'], 4)
    for y in (-1.52, 1.52):
        b.lathe(((.21, 62.28), (.25, 62.58), (.13, 62.9), (.035, 63.53)),
                m['Slate'], loc=(0, y, 0), segments=8)


def tower(m, simple=False):
    b = fp.Builder()
    tower_masses(b, m, simple)
    stair = turret(m, simple)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.add(stair, (sx * 5.97, sy * 8.14, 0), scale=(-sx, sy, 1))
    if not simple:
        tower_details(b, m)
    return b


def road(builder, m, lo, hi, detailed=True):
    if not detailed:
        span_box(builder, lo, hi, 0, 10.34, 2 * DECK_HALF, .92, m['SteelBlue'])
        span_box(builder, lo + .004, hi - .004, 0, 10.79, 11.62, .056, m['Road'])
        return
    span_box(builder, lo, hi, 0, 10.32, 2 * DECK_HALF, .80, m['SteelBlue'], .105)
    span_box(builder, lo + .004, hi - .004, 0, 10.73, 11.62, .14, m['Road'])
    for sign in (-1, 1):
        span_box(builder, lo + .015, hi - .015, sign * 6.76, 10.78, 1.92, .23,
                 m['DeepStone'], .055)
        span_box(builder, lo + .025, hi - .025, sign * 5.84, 10.85, .18, .17,
                 m['Dressing'])
    dashes = max(1, int((hi - lo) / 4.32))
    for i in range(dashes):
        x = lo + (hi - lo) * (i + .5) / dashes
        facade_face(builder, [(x + u, v, ROAD_Z + .013)
                              for u, v in ((-.61, -.055), (.61, -.055),
                                           (.61, .055), (-.61, .055))], m['Ivory'])


def rail_bay(builder, m, length):
    for i in range(1, 5):
        x = length * (i / 5 - .5)
        for p, q in (((x - .034, 0), (x + .034, 0)),
                     ((x, -.029), (x, .029))):
            facade_face(builder, ((*p, .225), (*q, .225), (*q, .953), (*p, .953)),
                        m['Ivory'])
    builder.box((.16, .17, 1.11), (-length / 2, 0, .50), m['BridgeBlue'])


def deck_guard(builder, m, lo, hi, bays):
    length = (hi - lo) / bays
    bay = fp.Builder()
    rail_bay(bay, m, length)
    for y in (-7.57, 7.57):
        span_box(builder, lo, hi, y, 11.88, .12, .10, m['BridgeBlue'])
        span_box(builder, lo, hi, y, 11.10, .085, .08, m['BridgeBlue'])
        for i in range(bays):
            builder.add(bay, (lo + (i + .5) * length, y, 10.9))
        builder.box((.17, .17, 1.11), (hi, y, 11.40), m['BridgeBlue'])


def leaf(m, simple=False):
    b = fp.Builder()
    lo, hi = .045, HINGE_X + .035
    road(b, m, lo, hi, not simple)
    for y in (-7.46, 7.46):
        section = [(lo, 10.04), (hi, 10.04), (hi, 6.68), (hi - 5.3, 6.91),
                   (hi - 13, 7.68), (hi - 22, 8.65), (lo, 9.10)]
        facing_prism(b, section, y, .53, m['BridgeBlue'])
    if simple:
        return b
    deck_guard(b, m, lo + .12, hi - .64, 8)
    for i in range(1, 9):
        x = lo + (hi - lo) * i / 9
        z = 9.10 - 2.42 * (x / hi) ** 1.35
        b.box((.36, 14.7, .53), (x, 0, z + .41), m['SteelBlue'])
        for s in (-1, 1):
            b.box((.16, .14, 9.58 - z), (x, s * 7.735, (9.58 + z) / 2),
                  m['SteelBlue'])
    for s in (-1, 1):
        b.cylinder(.66, .47, (HINGE_X, s * 7.50, HINGE_Z), m['SteelBlue'],
                   rot=(math.pi / 2, 0, 0), segments=12)
        b.cylinder(.39, .083, (HINGE_X, s * 7.77, HINGE_Z), m['Dressing'],
                   rot=(math.pi / 2, 0, 0), segments=10)
    return b


def skybridge(m, simple=False):
    b = fp.Builder()
    lo, hi = -31.92, 31.92
    b.box((hi - lo, 3.02, .51), (0, 0, 42.00), m['BridgeBlue'])
    for y in (-1.43, 1.43):
        span_box(b, lo, hi, y, 44.06, .14, 3.90, m['Glass'])
        if not simple:
            span_box(b, lo, hi, y, 41.24, .25, .32, m['SteelBlue'])
            span_box(b, lo, hi, y, 42.48, .27, .56, m['BridgeBlue'])
            span_box(b, lo, hi, y, 45.93, .25, .28, m['BridgeBlue'])
            span_box(b, lo, hi, y * 1.085, 44.87, .086, .096, m['Ivory'])
    b.skin([[(x, -1.66, 46.0), (x, 1.66, 46.0), (x, 1.66, 46.22),
             (x, 0, 46.86), (x, -1.66, 46.22)] for x in (lo, hi)],
           m['Slate'], smooth=False)
    if simple:
        return b
    bay = fp.Builder()
    pitch = 3.95
    for y in (-1.47, 1.47):
        s = 1 if y > 0 else -1
        for u in (-pitch / 6, pitch / 6):
            z0, z1, yy = 42.74, 45.84, y + s * .08
            face = ((u - .052, yy, z0), (u - .052, yy, z1),
                    (u + .052, yy, z1), (u + .052, yy, z0))
            facade_face(bay, face if s > 0 else face[::-1], m['Ivory'])
        bay.box((.23, .235, 4.79), (-pitch / 2, y + s * .04, 43.62),
                m['BridgeBlue'])
        bay.beam((-pitch / 2, y, 41.22), (pitch / 2, y, 42.01), .104, m['BridgeBlue'], 4)
    bay.box((.27, 3.1, .28), (-pitch / 2, 0, 41.25), m['SteelBlue'])
    for i in range(16):
        b.add(bay, ((i - 7.5) * pitch, 0, 0))
    for s in (-1, 1):
        for y in (-1.42, 1.42):
            b.beam((s * 31.79, y, 38.72), (s * 23.92, y, 41.45), .24, m['BridgeBlue'], 6)
            b.beam((s * 31.79, y, 40.22), (s * 26.29, y, 41.44), .14, m['Ivory'], 4)
    return b


def chain_height(t):
    return 16.26 + 22.15 * (1 - t) ** 3 + 2.26 * t ** 6


def chain_strap(builder, material, start, length, y, steps, lower=False):
    end = .51 if lower else 1
    rings = []
    for i in range(steps + 1):
        t = end * i / steps
        x = start + length * t
        z = chain_height(t) - (3.15 * (1 - t / end) if lower else 0)
        slope = (-66.45 * (1 - t) ** 2 + 13.56 * t ** 5) / length
        if lower:
            slope += 3.15 / (end * length)
        h = .19 if lower else .51 + .38 * (1 - t) ** 2
        w = .22 if lower else .38
        dx = -slope * h / math.sqrt(1 + slope ** 2)
        dz = h / math.sqrt(1 + slope ** 2)
        rings.append([(x + dx, y - w, z + dz), (x + dx, y + w, z + dz),
                      (x - dx, y + w, z - dz), (x - dx, y - w, z - dz)])
    builder.skin(rings, material, smooth=False)


def chain(builder, m, y, simple):
    start, length = 45.32, 71.25
    chain_strap(builder, m['BridgeBlue'], start, length, y, 9 if simple else 26)
    if not simple:
        chain_strap(builder, m['BridgeBlue'], start, length, y, 12, lower=True)
    count = 5 if simple else 15
    for i in range(count):
        t = (i + .68) / (count + .18)
        x = start + length * t
        z = chain_height(t)
        builder.beam((x, y, 10.26), (x, y, z), .112, m['Ivory'], 4)
        if not simple:
            if i % 2 == 0:
                builder.cylinder(.29, .90, (x, y, z), m['SteelBlue'],
                                 rot=(math.pi / 2, 0, 0), segments=6)
            if i < 6:
                tx = t + .045
                builder.beam((x, y, z - 3.15 * (1 - t / .51)),
                             (start + length * tx, y, chain_height(tx) - .21),
                             .135, m['BridgeBlue'], 4)


def lamp(m):
    b = fp.Builder()
    b.lathe(((.18, 0), (.18, .28), (.075, .65), (.061, 2.85),
             (.12, 2.99)), m['SteelBlue'], segments=6)
    b.lathe(((.12, 2.92), (.21, 3.09), (.25, 3.49)), m['Ivory'], segments=6)
    b.lathe(((.29, 3.48), (.29, 3.55), (.09, 3.76), (.022, 3.83)),
            m['SteelBlue'], segments=6)
    return b


def approach(m, simple=False):
    b = fp.Builder()
    # The deck continues through the portal over the masonry pier.
    road(b, m, HINGE_X + .085, 122, not simple)
    if not simple:
        span_box(b, 46.05, 120.9, 0, 9.46, 13.6, 1.19, m['SteelBlue'], .104)
    chamfered(b, 119.65, 0, ((0, 2.35, 10.25, .35), (1.20, 2.35, 10.25, .35),
                            (7.75, 2.17, 9.77, .35), (10.6, 2.28, 9.89, .35)),
              m['Granite'])
    for y in (-7.58, 7.58):
        chain(b, m, y, simple)
        chamfered(b, 118.67, y, ((8.94, 2.04, 1.15, .18), (14.87, 1.88, 1.08, .15),
                                 (15.27, 2.06, 1.22, .18), (15.73, 2.05, 1.20, .18)),
                  m['Stone'])
        b.box((1.25, .96, 2.94), (117.09, y, 17.04), m['BridgeBlue'],
              bevel=0 if simple else .11)
        if not simple:
            span_box(b, 47.38, 118.6, y, 8.92, .33, .25, m['SteelBlue'])
            b.cylinder(.565, 1.13, (116.66, y, 18.44), m['SteelBlue'],
                       rot=(math.pi / 2, 0, 0), segments=12)
            for i in range(12):
                x = 47.86 + i * 5.75
                b.beam((x, y, 10.02), (x + 2.64, y, 8.92), .097, m['BridgeBlue'], 4)
                b.beam((x + 2.64, y, 8.92), (x + 5.28, y, 10.02), .097, m['BridgeBlue'], 4)
    if not simple:
        deck_guard(b, m, 47.1, 116.2, 18)
        lantern = lamp(m)
        for x in (62.5, 96.3):
            for y in (-7.40, 7.40):
                b.add(lantern, (x, y, 10.88))
    return b


def bridge_body(m, simple=False):
    body = fp.Builder()
    masonry = tower(m, simple)
    side = approach(m, simple)
    gallery = skybridge(m, simple)
    for sign in (-1, 1):
        body.add(masonry, (sign * TOWER_X, 0, 0))
        body.add(side, scale=(sign, 1, 1))
        body.add(gallery, (0, sign * 5.52, 0))
    return body


def tower_bridge():
    fp.reset()
    m = palette()
    body = fp.node('Body', bridge_body(m))
    right = leaf(m)
    left = fp.Builder().add(right, scale=(-1, 1, 1))
    fp.node('BasculeL', left, pivot=(-HINGE_X, 0, HINGE_Z), axis=(0, -1, 0), parent=body)
    fp.node('BasculeR', right, pivot=(HINGE_X, 0, HINGE_Z), axis=(0, 1, 0), parent=body)

    distant = bridge_body(m, simple=True)
    slab = leaf(m, simple=True)
    distant.add(slab)
    distant.add(slab, scale=(-1, 1, 1))
    fp.node('LOD1', distant, parent=body)

    # Two solids per tower bracket the road portal vertically.
    for i, x in enumerate((-TOWER_X, TOWER_X)):
        fp.collision_box(2 * i + 1, (21.90, 24.82, 9.53),
                         (x, 0, 4.765), parent=body)
        fp.collision_box(2 * i + 2, (14.02, 19.55, 30.32),
                         (x, 0, 36.63), parent=body)

    fp.finish('tower_bridge')


if __name__ == '__main__':
    tower_bridge()
