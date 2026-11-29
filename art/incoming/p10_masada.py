"""Masada's summit ruins for Packet Squadron (Blender 5.2)."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, "gpt-kit"))
os.environ.setdefault("FP_OUT", os.path.join(ART, "out"))
import fpkit as fp


# Walk the outer wall with the compound on the left. The breaks mark the
# western approach and the eastern Snake Path gate. +Y is the northern spur.
WEST = [
    (-34, 130), (-48, 111), (-52, 87), (-63, 76), (-72, 47),
    (-79, 24), (-82, -2), (-88, -24), (-87, -43),
]
SOUTH = [
    (-87, -49), (-84, -71), (-77, -91), (-76, -110), (-62, -135),
    (-47, -145), (-43, -169), (-27, -186), (-8, -198.8),
    (9, -191), (26, -172), (36, -144), (52, -128), (62, -107),
    (67, -85), (79, -66), (87, -35), (88.6, -11), (83, 14),
    (79, 34), (76, 51),
]
EAST = [
    (75, 57), (72, 76), (62, 89), (47, 110), (32, 119), (17, 129),
    (10.7, 130.6),
]


def point(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def shifted(p, direction, distance):
    return (p[0] + direction[0] * distance, p[1] + direction[1] * distance)


def direction(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    return d, (dx / d, dy / d), (-dy / d, dx / d)


def face(builder, vertices, material):
    polygon = builder.bm.faces.new(vertices)
    polygon.material_index = builder._mi(material)


def collision_run(collisions, a, b, width, base, height):
    length, tangent, _ = direction(a, b)
    x, y = point(a, b, 0.5)
    collisions.append(((length, width, height), (x, y, base + height / 2),
                       math.atan2(tangent[1], tangent[0])))


def masonry(body, lod, collisions, rng, stone, path, width, height,
            *, base=0.0, pitch=4.2, weather=0.26, courses=2, core=False, proxy=True, collide=False):
    """Build a battered wall of continuous courses with mitred turns."""
    edges = [direction(a, b) for a, b in zip(path, path[1:])]
    normals = [entry[2] for entry in edges]
    mitres = [normals[0]]
    for n, m in zip(normals, normals[1:]):
        divisor = 1 + n[0] * m[0] + n[1] * m[1]
        mitres.append(((n[0] + m[0]) / divisor, (n[1] + m[1]) / divisor))
    mitres.append(normals[-1])

    stations = []
    for i, (length, tangent, normal) in enumerate(edges):
        a, b = path[i:i + 2]
        size = math.ceil(length / pitch)
        for j in range(size):
            t = j / size
            if j:
                t += rng.uniform(-0.21, 0.21) / size
            stations.append((point(a, b, t), mitres[i] if j == 0 else normal,
                             tangent, j == 0))
        if collide:
            # A narrow box sits inside each solid wall run, including its true doorway cuts.
            collision_run(collisions, shifted(a, tangent, 0.04), shifted(b, tangent, -0.04),
                          width * 0.72, base, max(0.22, height - weather - 0.10))
    stations.append((path[-1], mitres[-1], edges[-1][1], True))

    # The dark band follows the conservation seam. The upper courses have
    # broken shoulders and exposed core stone instead of a flat, even coping.
    profiles = {
        1: ((0, 1.0, 0), (1, .82, 0)),
        2: ((0, 1.0, 0), (.53, .94, -.18), (1, .82, 0)),
        3: ((0, 1.0, 0), (.47, .94, -.16), (.515, .93, -.16), (1, .82, 0)),
    }
    levels = profiles[courses]
    rings = []
    for p, across, along, corner in stations:
        crest = height + rng.uniform(-weather, weather)
        sides = []
        for sign in (-1, 1):
            side = []
            for k, (level, batter, offset) in enumerate(levels):
                q = shifted(p, along, 0 if corner else offset * sign)
                w = width * batter / 2
                if k:
                    w += rng.uniform(-0.045, 0.045)
                x, y = shifted(q, across, sign * w)
                h = level * crest
                if k and not (courses == 3 and k < 3):
                    h += rng.uniform(-0.035, 0.035)
                side.append(body.bm.verts.new((x, y, base + h)))
            sides.append(side)
        rings.append(sides)

    for i, (left, right) in enumerate(rings[:-1]):
        left_next, right_next = rings[i + 1]
        for k in range(len(levels) - 1):
            for polygon in ((left[k], left_next[k], left_next[k + 1], left[k + 1]),
                            (right_next[k], right[k], right[k + 1], right_next[k + 1])):
                if courses == 3 and k == 1:
                    mat = stone["seam"]
                elif rng.random() < 0.22:
                    mat = rng.choice((stone["pale"], stone["weather"], stone["sand"]))
                else:
                    mat = stone["sand"] if (k == 0 or core) else stone["restored"]
                face(body, polygon, mat)
        face(body, (left[-1], left_next[-1], right_next[-1], right[-1]),
             stone["heart"] if rng.random() < 0.34 else stone["restored"])
        if base > 0:
            face(body, (right[0], right_next[0], left_next[0], left[0]), stone["sand"])
    for left, right, reverse in ((*rings[0], False), (*rings[-1], True)):
        for k in range(len(levels) - 1):
            cap = (left[k], left[k + 1], right[k + 1], right[k])
            face(body, cap[::-1] if reverse else cap, stone["heart"])

    if proxy:
        rings = []
        for p, across in zip(path, mitres):
            left = shifted(p, across, -width * .445)
            right = shifted(p, across, width * .445)
            corners = ((*left, base), (*right, base),
                       (*right, base + height), (*left, base + height))
            rings.append(corners)
        # A single mitred mesh also keeps the distant wall crest continuous.
        lod.skin(rings, stone["sand"], smooth=False)


def add_casemates(body, lod, collisions, rng, stone):
    for path in (WEST, SOUTH, EAST):
        masonry(body, lod, collisions, rng, stone, path, 2.62, 4.0,
                pitch=3.55, weather=0.44, courses=3, collide=True)
        for i, (a, b) in enumerate(zip(path, path[1:])):
            length, _, inward = direction(a, b)
            if length < 10:
                continue
            # Inward-facing rooms in two or three bays. The partial inner
            # curtain preserves doorways and the long ruined breaks.
            bay_count = max(1, round((length - 3.0) / 8.1))
            inset = (6.9, 7.7, 6.5, 8.8, 7.2)[i % 5]
            margin = min(3.4, length * 0.20)
            axial = [point(a, b, (margin + j * (length - 2 * margin) / bay_count) / length)
                     for j in range(bay_count + 1)]
            inner = [shifted(p, inward, inset) for p in axial]
            for j, (p, q) in enumerate(zip(axial, inner)):
                height = rng.uniform(1.55, 2.73)
                masonry(body, lod, collisions, rng, stone, [shifted(p, inward, 0.95), q],
                        1.48, height, pitch=7.9, weather=0.22, courses=1, core=True, proxy=False,
                        collide=height > 2.15)
                if j == bay_count:
                    continue
                if (i + 2 * j) % 9 == 5:
                    continue
                r = inner[j + 1]
                room_length, along, _ = direction(q, r)
                door = min(2.4, room_length * 0.39)
                centre = point(q, r, (0.37, 0.62, 0.52)[(i + j) % 3])
                for end_a, end_b in ((q, shifted(centre, along, -door / 2)),
                                     (shifted(centre, along, door / 2), r)):
                    masonry(body, lod, collisions, rng, stone, [end_a, end_b],
                            1.22, rng.uniform(0.85, 1.40), pitch=4.5, weather=0.13,
                            courses=1, core=True, proxy=False)

    # Bent gate returns, an interior gatehouse and isolated tower shoulders.
    for path, width, height in (
        ([(-85.9, -43), (-76, -44), (-72, -38)], 1.9, 3.3),
        ([(-85.9, -49), (-76, -50), (-72, -54)], 2.0, 3.5),
        ([(75, 51), (65, 48), (59, 50)], 2.1, 3.5),
        ([(74, 57), (65, 55), (60, 57)], 2.1, 3.4),
        ([(54, 49), (54, 42), (63, 39)], 1.7, 2.6),
        ([(-70, 46), (-64, 43), (-59, 46), (-61, 53)], 1.85, 3.2),
        ([(77, -65), (70, -69), (65, -65), (67, -58)], 1.85, 3.5),
        ([(30, -160), (23, -157), (19, -160), (22, -166)], 1.9, 3.0),
    ):
        masonry(body, lod, collisions, rng, stone, path, width, height, collide=True)


def storeroom_range(body, lod, collisions, rng, stone, xs, south, north, door_end):
    """Roofless parallel magazines with a continuous back and separate entries."""
    front = north if door_end == "north" else south
    rear = south if door_end == "north" else north
    for i, x in enumerate(xs):
        end = front + rng.uniform(-0.22, 0.22)
        height = rng.uniform(2.55, 3.8)
        masonry(body, lod, collisions, rng, stone, [(x, rear), (x, end)],
                1.55, height, collide=True, weather=0.32)
        if i < len(xs) - 1:
            next_x = xs[i + 1]
            door = x + 0.5 * (next_x - x)
            for a, b in ((x, door - 1.30), (door + 1.30, next_x)):
                masonry(body, lod, collisions, rng, stone, [(a, front), (b, front)],
                        1.28, rng.uniform(1.30, 2.3), collide=True, proxy=False, weather=0.18)
    masonry(body, lod, collisions, rng, stone, [(xs[0], rear), (xs[-1], rear)],
            1.7, 2.36, weather=0.24, collide=True)


def slab(builder, outline, lo, hi, material):
    builder.prism(outline, hi - lo, material, loc=(0, 0, (lo + hi) / 2))


def ellipse(cx, cy, rx, ry, count, start=0, arc=math.tau):
    steps = count if arc == math.tau else count + 1
    return [(cx + rx * math.cos(start + arc * i / count),
             cy + ry * math.sin(start + arc * i / count)) for i in range(steps)]


def chamfered(x0, x1, y0, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
            (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def retaining_deck(body, lod, rng, stone, outline, top, contraction):
    """Continuous footing, battered face and lip of an architectural podium."""
    cx = sum(p[0] for p in outline) / len(outline)
    cy = sum(p[1] for p in outline) / len(outline)
    levels = ((0, 1), (top * 0.18, 0.998), (top * 0.43, 1 - contraction * .45),
              (top * 0.69, 1 - contraction * .76), (top - .32, 1 - contraction),
              (top - .25, 1 - contraction * .79), (top, 1 - contraction * .83))
    rings = [[body.bm.verts.new((cx + (x - cx) * scale, cy + (y - cy) * scale, z))
              for x, y in outline] for z, scale in levels]
    for k, (low, high) in enumerate(zip(rings, rings[1:])):
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            material = stone["pale"] if k == 5 else stone["sand"]
            if k < 4 and rng.random() < .36:
                material = rng.choice((stone["restored"], stone["weather"]))
            face(body, (low[i], low[j], high[j], high[i]), material)
    face(body, rings[-1], stone["paving"])
    slab(lod, outline, 0, top, stone["sand"])


def stairs(builder, x, y, width, run, high, low, count, material):
    """Stair on a solid stone stringer. Extrude the stepped YZ profile across X."""
    profile = [(y, 0), (y + run, 0), (y + run, low)]
    dz = (high - low) / (count - 1)
    for i in range(count):
        edge = y + run * (count - 1 - i) / count
        profile.append((edge, low + i * dz))
        if i < count - 1:
            profile.append((edge, low + (i + 1) * dz))
    builder.skin([[(x + side * width / 2, t, z) for t, z in profile]
                  for side in (-1, 1)], material, smooth=False)


def column_set(body, stone, sites, z):
    templates = []
    for height in (0.74, 1.47, 2.32, 3.90):
        col = fp.Builder()
        col.lathe([(0.62, 0), (0.61, 0.19), (0.43, 0.32), (0.36, height)],
                  stone["pale"], segments=7, smooth=False)
        templates.append(col)
    for x, y, variant in sites:
        body.add(templates[variant], offset=(x, y, z - .035),
                 rot=(0, 0, variant * .19 + .17 * x))
    for template in templates:
        template.bm.free()


def northern_palace(body, lod, collisions, rng, stone):
    # Upper residential terrace, middle circular pavilion and lower
    # rectangular peristyle. Heights descend toward the tip of the spur.
    upper = [(-34, 106), (11, 106)]
    upper += ellipse(-11.5, 136, 22.5, 18, 20, 0, math.pi)
    mid = ellipse(-11.5, 166, 13.6, 13.9, 32)
    lower = chamfered(-30, 7, 180, 200, 1.15)
    z_upper, z_mid, z_lower = 10.135, 6.82, 3.12
    for plan, z, taper in ((upper, z_upper, .036), (mid, z_mid, .052), (lower, z_lower, .038)):
        retaining_deck(body, lod, rng, stone, plan, z, taper)

    # Inscribed slices cover the podiums without boxing in the open space
    # beside the curved edges or between the three levels.
    for x0, x1, y0, y1, z in (
        (-33.2, 10.2, 106.8, 135, z_upper),
        (-31, 8, 135, 143.5, z_upper),
        (-27, 4, 143.5, 148, z_upper),
        (-20, -3, 148, 151.5, z_upper),
        (-18.7, -4.3, 155.2, 157.3, z_mid),
        (-21.5, -1.5, 157.3, 159.5, z_mid),
        (-24, 1, 159.5, 172.5, z_mid),
        (-21.5, -1.5, 172.5, 174.7, z_mid),
        (-18.7, -4.3, 174.7, 176.8, z_mid),
        (-29, 6, 181.2, 198.8, z_lower),
    ):
        collision_run(collisions, (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2), y1 - y0, 0, z - .12)

    # The narrow western stair and its two masonry landings.
    stairs(body, -30.0, 137.0, 3.0, 23.9, z_upper - .11, z_mid - .05, 21, stone["paving"])
    slab(body, chamfered(-31.47, -21.8, 160.88, 163.42, .18), 0, z_mid - .052, stone["sand"])
    stairs(body, -28.6, 163.4, 3.0, 18.2, z_mid - .13, z_lower - .08, 21, stone["paving"])
    for x, y, run, z in ((-30, 137.0, 23.9, z_mid - .08), (-28.6, 163.4, 18.2, z_lower - .12)):
        collision_run(collisions, (x, y), (x, y + run), 2.76, 0, z)

    lookout = ellipse(-11.5, 134.1, 20.8, 17.4, 18, 0, math.pi)
    masonry(body, lod, collisions, rng, stone, lookout, 1.12, 1.13, base=z_upper - .055,
            pitch=3.15, weather=.20)
    for wall, w, h in (
        ([(-30.5, 133), (-30.5, 110), (7.0, 110), (7.0, 132.5)], 1.32, 2.14),
        ([(-30.5, 119), (-17.0, 119), (-17.0, 110)], 1.12, 1.71),
        ([(7.0, 119.8), (-5.9, 119.8), (-5.9, 110)], 1.16, 1.48),
        ([(-24.7, 127), (-16, 127), (-16, 134.7)], 1.15, 1.24),
        ([(2.0, 127), (-6.1, 127), (-6.1, 134.5)], 1.15, 1.38),
    ):
        masonry(body, lod, collisions, rng, stone, wall, w, h, base=z_upper - .044,
                pitch=3.15, weather=.20, collide=True)
    arc = ellipse(-11.5, 134.1, 17.7, 14.45, 10, .14, math.pi - .28)
    column_set(body, stone, [(x, y, v) for (x, y), v in
                             zip(arc, (1, 0, 1, 2, 0, 3, 1, 2, 0, 1, 0))], z_upper)

    # Concentric foundations of the middle circular pavilion, with openings.
    for start, end, r, h, n in ((.12, 2.69, 11.83, 1.11, 12),
                                (3.03, 5.91, 11.83, 1.04, 13),
                                (.22, 2.74, 7.72, .83, 10),
                                (3.05, 5.84, 7.72, .91, 11)):
        masonry(body, lod, collisions, rng, stone,
                ellipse(-11.5, 166, r, r, n, start, end - start), .98, h,
                base=z_mid - .04, pitch=3.15, weather=.15, proxy=r > 10)
    drum = [(-11.5 + 9.68 * math.cos(a), 166 + 9.68 * math.sin(a), i % 3)
            for i, a in enumerate((.41, 1.02, 1.63, 2.21, 2.81, 3.39, 4.05, 4.68, 5.32, 5.92))]
    column_set(body, stone, drum, z_mid)
    for radius, lo, hi in ((6.80, -.03, .20), (5.92, .18, .39)):
        slab(body, ellipse(-11.5, 166, radius, radius, 26), z_mid + lo, z_mid + hi, stone["paving"])

    # Low plaster remnants and freestanding column stumps around the court.
    for wall, w, h, tone in (
        ([(-28.55, 184.7), (-28.55, 198), (5.55, 198), (5.55, 181.5)], 1.22, 2.15, 0),
        ([(-25.6, 181.5), (-15.9, 181.5)], 1.12, 1.82, 1),
        ([(-12.3, 181.5), (5.54, 181.5)], 1.2, 1.52, 1),
    ):
        masonry(body, lod, collisions, rng, stone, wall, w, h, base=z_lower - .035,
                pitch=3.15, weather=.22, core=tone, collide=True)
    sites = [(x, 194.38, v) for x, v in zip((-24.7, -19.5, -14.3, -9.1, -3.9, 1.3),
                                           (2, 0, 1, 0, 2, 1))]
    sites += [(x, y, v) for x, indices in ((-24.7, (1, 0)), (1.3, (0, 2)))
              for y, v in zip((185.1, 189.75), indices)]
    column_set(body, stone, sites, z_lower)
    slab(body, chamfered(-22.85, -0.7, 184.5, 192.6, .47), z_lower - .026,
         z_lower + .045, stone["plaster"])


def cistern(body, lod, collisions, rng, stone, x, y, rx, ry, angle):
    cosine, sine = math.cos(angle), math.sin(angle)

    def plan(width, length):
        return [(x + u * cosine - v * sine, y + u * sine + v * cosine)
                for u, v in chamfered(-width, width, -length, length, min(width, length) * .37)]

    outer = plan(rx, ry)
    lip = plan(rx - .12, ry - .12)
    mouth = plan(rx - 1.0, ry - 1.05)
    floor = plan(rx - 1.32, ry - 1.34)
    rings = (outer, lip, mouth, floor)
    z = (0, 1.52, 1.44, .075)
    verts = [[body.bm.verts.new((u, v, level)) for u, v in outline]
             for level, outline in zip(z, rings)]
    for j, (a, b) in enumerate(zip(verts, verts[1:])):
        for i in range(8):
            k = (i + 1) % 8
            mat = (stone["sand"], stone["restored"], stone["cistern"])[j]
            face(body, (a[i], a[k], b[k], b[i]), mat)
    face(body, verts[-1], stone["cistern"])
    midwall = [point(a, b, .43) for a, b in zip(lip, mouth)]
    for i, a in enumerate(midwall):
        b = midwall[(i + 1) % len(midwall)]
        length, tangent, _ = direction(a, b)
        collision_run(collisions, a, b, .45, 0, 1.36)
        if i % 2 == 0:
            u, v = point(a, b, .5)
            lod.box((length, .74, 1.38), (u, v, .69), stone["sand"],
                    rot=(0, 0, math.atan2(tangent[1], tangent[0])))
    # Broken wellhead masonry at the uphill end.
    a, b = midwall[4], midwall[5]
    p = point(a, b, .20)
    q = point(a, b, .74)
    masonry(body, lod, collisions, rng, stone, [p, q], .61, .73,
            base=1.39, pitch=1.8, weather=.12, proxy=False)


def scatter_rubble(body, rng, stone, patches, exclusions):
    templates = []
    for i in range(5):
        rock = fp.Builder()
        outline = ellipse(0, 0, .57, .39, 5)
        outline = [(x * rng.uniform(.83, 1.16), y * rng.uniform(.84, 1.15)) for x, y in outline]
        base = [(x, y, 0) for x, y in outline]
        shoulder = [(x * .94, y * .94, rng.uniform(.14, .23)) for x, y in outline]
        crest = [(x * .60 + .05, y * .68, rng.uniform(.27, .40)) for x, y in outline]
        rock.skin([base, shoulder, crest], (stone["heart"], stone["weather"], stone["restored"],
                                          stone["sand"], stone["pale"])[i], smooth=False)
        templates.append(rock)
    for x, y, dx, dy, count in patches:
        placed = []
        for _ in range(count * 3):
            if len(placed) >= count:
                break
            u = x + rng.triangular(-dx, dx)
            v = y + rng.triangular(-dy, dy)
            s = rng.uniform(.35, 1.24)
            if any(x0 < u < x1 and y0 < v < y1 for x0, x1, y0, y1 in exclusions):
                continue
            if any(math.hypot(u - a, v - b) < .55 * (s + t) for a, b, t in placed):
                continue
            placed.append((u, v, s))
            body.add(rng.choice(templates), offset=(u, v, 0), rot=(0, 0, rng.uniform(0, math.tau)),
                     scale=(s, s * rng.uniform(.69, 1.21), rng.uniform(.56, 1.7) * s))
    for template in templates:
        template.bm.free()


def build_masada_ruins():
    fp.reset()
    rng = random.Random(1073)
    stone = {key: fp.mat(name, color, rough=.91) for key, name, color in (
        ("sand", "Honey Limestone", "#b59972"),
        ("restored", "Buff Limestone", "#cbb28c"),
        ("weather", "Weathered Limestone", "#a88863"),
        ("pale", "Dressed Limestone", "#d6c1a0"),
        ("heart", "Rubble Core", "#a4896b"),
        ("seam", "Conservation Seam", "#8e7559"),
        ("paving", "Lime Paving", "#bca381"),
        ("plaster", "Worn Rose Plaster", "#b28369"),
        ("cistern", "Cistern Lining", "#796b55"),
    )}
    body, lod = fp.Builder(), fp.Builder()
    collisions = []

    add_casemates(body, lod, collisions, rng, stone)
    northern_palace(body, lod, collisions, rng, stone)
    storeroom_range(body, lod, collisions, rng, stone,
                    [-30.5, -24.3, -18.0, -11.7, -5.6, .5, 6.8, 13.0], 67, 96, "south")
    storeroom_range(body, lod, collisions, rng, stone,
                    [22.5, 28.9, 35.3, 42.0, 48.2], 63.5, 90, "south")
    storeroom_range(body, lod, collisions, rng, stone,
                    [-3.5, 3.0, 9.2, 15.6], 29, 53, "north")

    # Western palace: the larger residence with a central court and offsets
    # of service rooms. The scattered low houses continue down the summit.
    for plan, width, height in (
        ([(-64, -70), (-64, -29), (-31, -29), (-31, -41)], 1.7, 3.4),
        ([(-31, -46), (-31, -70), (-45, -70)], 1.62, 3.0),
        ([(-50, -70), (-64, -70)], 1.64, 2.65),
        ([(-64, -51), (-52, -51), (-52, -29)], 1.38, 2.5),
        ([(-64, -60), (-52, -60), (-52, -65)], 1.48, 1.72),
        ([(-43, -29), (-43, -40), (-31, -40)], 1.41, 2.0),
        ([(-31, -59), (-44, -59), (-44, -70)], 1.46, 2.67),
        ([(-65, -79), (-50, -79), (-50, -101), (-62, -101)], 1.46, 2.24),
        ([(-42, -89), (-29, -89), (-29, -105)], 1.36, 1.88),
        ([(-16, -124), (-16, -145), (1, -145), (1, -133)], 1.46, 2.52),
        ([(1, -128), (1, -124), (-16, -124)], 1.43, 1.98),
        ([(-16, -134), (-8, -134), (-8, -145)], 1.30, 1.58),
        ([(40, 3), (40, 20), (57, 20), (57, 9)], 1.5, 2.12),
        ([(45, 4), (56, 4)], 1.34, 1.77),
        ([(-45, 12), (-45, 31), (-27, 31), (-27, 17)], 1.5, 2.12),
        ([(-44, 13), (-32, 13)], 1.31, 1.75),
        ([(-25, 40), (-41, 40), (-41, 49), (-32, 49)], 1.37, 1.90),
    ):
        masonry(body, lod, collisions, rng, stone, plan, width, height,
                weather=.29, core=True, collide=True)

    cistern(body, lod, collisions, rng, stone, -11, -109, 5.6, 9.8, -.22)
    cistern(body, lod, collisions, rng, stone, 31, -105, 6.0, 10.6, .36)
    cistern(body, lod, collisions, rng, stone, 51.5, -39, 4.3, 6.65, -.32)
    scatter_rubble(body, rng, stone, (
        (-46, 60, 8, 5, 5), (53, 65, 6, 5, 6), (-14, 60, 12, 5, 5),
        (-38, -53, 5, 4, 6), (-57, -108, 5, 4, 6), (-70, -59, 3, 6, 6),
        (69, -44, 5, 8, 7), (45, -94, 5, 8, 5), (-21, -163, 6, 7, 6),
        (10, -154, 6, 8, 5), (-11, -177, 5, 6, 5), (61, 15, 4, 11, 5),
        (-57, 22, 5, 6, 5), (-65, -11, 5, 10, 6), (3, -88, 8, 5, 4),
        (-35, 147, 5, 6, 3), (11, 116, 4, 5, 2),
    ), (
        (-32, 14, 65, 98), (21, 50, 62, 92), (-35, 12.2, 105, 156),
        (-26, 3, 151, 181), (-32, -25, 136, 183), (18, 39, -117, -93),
        (-19, -3, -120, -98),
    ))

    # Centre all three representations on the measured base footprint.
    xs, ys = zip(*((v.co.x, v.co.y) for v in body.bm.verts))
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    for builder in (body, lod):
        for vertex in builder.bm.verts:
            vertex.co.x -= cx
            vertex.co.y -= cy
    root = fp.node("Body", body)
    fp.node("LOD1", lod, parent=root)
    for index, (size, (x, y, z), yaw) in enumerate(collisions, 1):
        obj = fp.collision_box(index, size, (x - cx, y - cy, z), parent=root)
        obj.rotation_euler.z = yaw
    body.bm.free()
    lod.bm.free()
    fp.finish("masada_ruins")


if __name__ == "__main__":
    build_masada_ruins()
