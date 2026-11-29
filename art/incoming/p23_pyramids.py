"""The three Giza pyramids for Packet Squadron."""

import os
import random
import sys

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def limestone():
    return {
        'core': fp.mat('Buff Limestone', '#b99a70', rough=.91),
        'ochre': fp.mat('Ochre Limestone', '#ad8d65', rough=.93),
        'sand': fp.mat('Pale Limestone', '#c3a782', rough=.89),
        'weathered': fp.mat('Weathered Limestone', '#a98a67', rough=.96),
        'ledge': fp.mat('Worn Limestone Beds', '#b39874', rough=.94),
    }


def face(builder, verts, material):
    polygon = builder.bm.faces.new(verts)
    polygon.material_index = builder._mi(material)


def point(side, x, y, z):
    return ((x, y, z), (-y, x, z), (-x, -y, z), (y, -x, z))[side]


def levels(start, end, count, rng):
    # The lower courses are taller, with irregular bed heights throughout.
    weights = [(1.34 - .64 * i / count) * rng.uniform(.72, 1.27)
               for i in range(count)]
    scale = (end - start) / sum(weights)
    heights = [start]
    for weight in weights[:-1]:
        heights.append(heights[-1] + scale * weight)
    return heights + [end]


def half_width(base, tip, height, z):
    return base + (tip - base) * z / height


ENTRANCE_LEVELS = (
    (0.0, 0.0, 0.0),
    (1.72, .40, .08),
    (3.20, 3.90, .25),
    (4.70, 3.95, .38),
    (6.25, 3.72, .45),
    (6.54, 1.10, .50),
    (7.82, .94, .52),
    (9.23, .72, .56),
    (10.78, .57, .46),
    (12.16, .40, .30),
    (13.45, .22, .14),
    (14.70, 0.0, 0.0),
)


def entrance_profile(z):
    for (lo, deep, outer), (hi, next_deep, next_outer) in zip(
            ENTRANCE_LEVELS, ENTRANCE_LEVELS[1:]):
        if lo <= z <= hi:
            t = (z - lo) / (hi - lo)
            return deep + t * (next_deep - deep), outer + t * (next_outer - outer)
    return 0.0, 0.0


def masonry_marks(half, base, rng, groove):
    count = int(1 + 7 * half / base)
    centers = [(i + rng.uniform(-.33, .33)) / (count + 1)
               for i in range(1, count + 1)]
    marks = [(u, 0.0) for u in centers]
    if half > 6 and groove:
        index = rng.randrange(count)
        center = centers[index]
        shoulder = rng.uniform(.07, .15) / (2 * half)
        marks[index:index + 1] = [
            (center - shoulder, 0.0),
            (center, rng.uniform(.045, .105)),
            (center + shoulder, 0.0),
        ]
    return marks


def bed_ring(builder, z, half, marks, entrance_base=0.0, corner_drop=None):
    drops = corner_drop or (0.0, 0.0, 0.0, 0.0)
    corners = [builder.bm.verts.new(point(s, half, half, z - drops[s]))
               for s in range(4)]
    ring = []
    for side in range(4):
        next_side = (side + 1) % 4
        front = entrance_base > 0.0 and side == 0
        notch = front and z <= ENTRANCE_LEVELS[-1][0]
        interior = []
        for u, recess in marks[side]:
            x = half * (1 - 2 * u)
            if notch and abs(x) < 4.05:
                continue
            drop = (1 - u) * drops[side] + u * drops[next_side]
            key = -x if front else u
            interior.append((key, x, recess, drop))
        if notch:
            deep, outer = entrance_profile(z)
            interior += [(-x, x, depth, 0.0) for x, depth in (
                (3.62, 0.0), (2.52, outer), (1.61, outer + .09 * (deep - outer)),
                (1.32, deep), (-1.32, deep), (-1.65, outer + .07 * (deep - outer)),
                (-2.68, outer), (-3.74, 0.0),
            )]
        begin, end = (-entrance_base, entrance_base) if front else (0.0, 1.0)
        row = [(begin, corners[side])]
        for key, x, recess, drop in sorted(interior):
            vertex = builder.bm.verts.new(point(side, x, half - recess, z - drop))
            row.append((key, vertex))
        row.append((end, corners[next_side]))
        ring.append(row)
    return ring


def stitch(builder, lower, upper, material_for):
    # Join rows with different stone widths without leaving T-junctions.
    for side, (low, high) in enumerate(zip(lower, upper)):
        i = j = 0
        while i < len(low) - 1 or j < len(high) - 1:
            a = low[i + 1][0] if i < len(low) - 1 else float('inf')
            b = high[j + 1][0] if j < len(high) - 1 else float('inf')
            verts = [low[i][1]]
            if a <= b:
                i += 1
                verts.append(low[i][1])
            if b <= a:
                j += 1
                verts.append(high[j][1])
            verts.append(high[j - 1][1] if b <= a else high[j][1])
            face(builder, verts, material_for(side, verts))


def cap(builder, ring, z, material, bottom=False):
    center = builder.bm.verts.new((0, 0, z))
    for row in ring:
        for (_, a), (_, b) in zip(row, row[1:]):
            verts = (center, b, a) if bottom else (center, a, b)
            face(builder, verts, material)


def plain(material):
    return lambda side, verts: material


def masonry(builder, base, tip, height, heights, materials, rng=None,
            entrance=False, worn_top=False):
    previous = None
    entrance_base = base if entrance else 0.0
    for index, (lo, hi) in enumerate(zip(heights, heights[1:])):
        half = half_width(base, tip, height, lo)
        next_half = half_width(base, tip, height, hi)
        # The battered faces take up a small part of each course's setback.
        upper_half = half - .19 * (half - next_half)
        groove_start = rng.randrange(4) if rng else 0
        marks = [masonry_marks(upper_half, base, rng, (side - groove_start) % 4 < 2)
                 if rng else [] for side in range(4)]
        drop = None
        if worn_top and hi == height:
            upper_half = tip
            drop = (.29, .19, .37, .25)
        lower = bed_ring(builder, lo, half, marks, entrance_base)
        upper = bed_ring(builder, hi, upper_half, marks, entrance_base, drop)
        granite = entrance and lo < ENTRANCE_LEVELS[-1][0]
        if previous is None:
            cap(builder, lower, 0.0, materials['plinth' if granite else 'core'], bottom=True)
        else:
            stitch(builder, previous, lower, plain(materials['granite_bed' if granite else 'ledge']))

        bed_tone = 'core'
        if granite:
            bed_tone = 'plinth'
        elif index % 13 in (4, 5):
            bed_tone = 'ochre'

        def stone(side, verts):
            if entrance and side == 0 and 3.20 <= lo < 6.54:
                x = sum(v.co.x for v in verts) / len(verts)
                if abs(x) < 1.37:
                    return materials['recess']
                if abs(x) < 1.70:
                    return materials['weathered']
            if rng is None:
                return materials[bed_tone]
            roll = rng.random()
            if granite:
                return materials['granite_bed' if roll < .22 else 'plinth']
            tone = ('sand' if roll < .16 else 'weathered' if roll < .23
                    else 'ochre' if roll < .38 else bed_tone)
            return materials[tone]

        stitch(builder, lower, upper, stone)
        previous = upper
    return previous


def casing(builder, lower, base, tip, height, materials, detailed):
    # The remaining dressed casing lies on the pyramid's original slope.
    if detailed:
        stations = (0.0, .11, .22, .40, .52, .65, .74, .89, 1.0)
        edge_heights = (
            (110.2, 111.6, 110.5, 114.4, 113.0, 114.1, 111.9, 112.5, 110.8),
            (110.8, 112.8, 111.8, 113.4, 112.1, 113.8, 112.7, 111.2, 110.0),
            (110.0, 111.3, 113.0, 112.6, 114.0, 113.7, 114.4, 111.6, 109.9),
            (109.9, 111.7, 112.1, 111.4, 113.6, 114.1, 112.4, 111.1, 110.2),
        )

        def edge_ring(lift, inset):
            corners = []
            for side, heights in enumerate(edge_heights):
                z = heights[0] + lift
                half = half_width(base, tip, height, z)
                corners.append(builder.bm.verts.new(point(side, half - inset, half - inset, z)))
            ring = []
            for side, heights in enumerate(edge_heights):
                row = [(0.0, corners[side])]
                for u, z in zip(stations[1:-1], heights[1:-1]):
                    z += lift
                    half = half_width(base, tip, height, z) - inset
                    row.append((u, builder.bm.verts.new(point(side, half * (1 - 2 * u), half, z))))
                row.append((1.0, corners[(side + 1) % 4]))
                ring.append(row)
            return ring

        shadow_edge = edge_ring(0.0, .21)
        pale_edge = edge_ring(.32, 0.0)
        stitch(builder, lower, shadow_edge, plain(materials['core']))
        stitch(builder, shadow_edge, pale_edge, plain(materials['casing_edge']))
        lower = pale_edge
    crown = bed_ring(builder, height, tip, [()] * 4)
    stitch(builder, lower, crown, plain(materials['casing']))
    cap(builder, crown, height, materials['casing_edge'])


def nodes(body, lod, base, tip, height, slices):
    fp.node('Body', body)
    fp.node('LOD1', lod)
    bottom = 0.0
    for index, fraction in enumerate(slices, start=1):
        top = height * fraction
        width = 2 * (half_width(base, tip, height, top) - .24)
        fp.collision_box(index, (width, width, top - bottom),
                         (0, 0, (bottom + top) / 2))
        bottom = top


def pyramid_great():
    fp.reset()
    base, tip, height = 115.0, 4.85, 139.0
    materials = limestone()
    rng = random.Random(230139)
    heights = levels(0.0, height, 101, rng)
    body = fp.Builder()
    summit = masonry(body, base, tip, height, heights, materials, rng, worn_top=True)
    cap(body, summit, height, materials['ledge'])
    lod = fp.Builder()
    summit = masonry(lod, base, tip, height, heights[::3] + [height],
                      materials, worn_top=True)
    cap(lod, summit, height, materials['ledge'])
    nodes(body, lod, base, tip, height, (.29, .59, .87))
    fp.finish('pyramid_great')


def pyramid_second():
    fp.reset()
    base, tip, height = 107.5, .55, 143.0
    materials = limestone()
    materials['casing'] = fp.mat('Dressed Limestone Casing', '#d7c39e', rough=.79)
    materials['casing_edge'] = fp.mat('Chipped Casing Edge', '#c7ac83', rough=.91)
    rng = random.Random(215143)
    heights = levels(0.0, 107.8, 91, rng)
    body = fp.Builder()
    lower = masonry(body, base, tip, height, heights, materials, rng)
    casing(body, lower, base, tip, height, materials, detailed=True)
    lod = fp.Builder()
    lower = masonry(lod, base, tip, height, heights[::3] + [heights[-1]], materials)
    casing(lod, lower, base, tip, height, materials, detailed=False)
    nodes(body, lod, base, tip, height, (.28, .58, .86))
    fp.finish('pyramid_second')


def pyramid_small():
    fp.reset()
    base, tip, height = 52.5, 1.55, 65.0
    materials = limestone()
    materials['recess'] = fp.mat('Entrance Back Stone', '#544437', rough=.96)
    materials['plinth'] = fp.mat('Rosy Granite Courses', '#a07d6c', rough=.92)
    materials['granite_bed'] = fp.mat('Weathered Granite', '#ac8d78', rough=.95)
    rng = random.Random(105065)
    foot = [z for z, _, _ in ENTRANCE_LEVELS]
    heights = foot[:-1] + levels(foot[-1], height, 44, rng)
    body = fp.Builder()
    summit = masonry(body, base, tip, height, heights, materials, rng,
                      entrance=True, worn_top=True)
    cap(body, summit, height, materials['ledge'])
    lod = fp.Builder()
    lod_heights = [foot[i] for i in (0, 1, 2, 4, 5, 8)] + heights[len(foot) - 1::4]
    summit = masonry(lod, base, tip, height, lod_heights,
                      materials, entrance=True, worn_top=True)
    cap(lod, summit, height, materials['ledge'])
    nodes(body, lod, base, tip, height, (.42, .80))
    fp.finish('pyramid_small')


if __name__ == '__main__':
    pyramid_great()
    pyramid_second()
    pyramid_small()
