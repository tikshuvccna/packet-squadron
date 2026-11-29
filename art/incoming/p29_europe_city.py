"""Six European city scenery assets for Packet Squadron, Blender 5.2."""

import math
import os
import sys


ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def panel(body, points, material):
    face = body.bm.faces.new([body.bm.verts.new(point) for point in points])
    face.material_index = body._mi(material)


def rectangle(hx, hy):
    return [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]


def outline(plan, z):
    return [(x, y, z) for x, y in plan]


def transition(body, lower, upper, material):
    for i in range(len(lower)):
        j = (i + 1) % len(lower)
        panel(body, (lower[i], lower[j], upper[j], upper[i]), material)


def foundation(body, plan, z, material):
    foot = outline(plan, 0)
    panel(body, foot[::-1], material)
    transition(body, foot, outline(plan, z), material)


def molding(body, plan, z, height, projection, material):
    """A wall course with sloped upper and lower edges, mitred at corners."""
    outside = []
    for i, (x, y) in enumerate(plan):
        px, py = plan[i - 1]
        qx, qy = plan[(i + 1) % len(plan)]
        before = math.hypot(x - px, y - py)
        after = math.hypot(qx - x, qy - y)
        nx, ny = (y - py) / before, (px - x) / before
        mx, my = (qy - y) / after, (x - qx) / after
        offset = projection / (1 + nx * mx + ny * my)
        outside.append((x + offset * (nx + mx), y + offset * (ny + my)))
    lower = outline(outside, z + height * .24)
    upper = outline(outside, z + height * .78)
    transition(body, outline(plan, z), lower, material)
    transition(body, lower, upper, material)
    transition(body, upper, outline(plan, z + height), material)


def facade_point(a, b, t, z, inset=0):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    return (a[0] + t * dx - inset * dy / length,
            a[1] + t * dy + inset * dx / length, z)


def course(body, a, b, low, high, material, recess, openings=()):
    """Openings are (fraction along wall, width, sill, spring, rise, infill)."""
    length = math.dist(a, b)

    def point(t, z, inset=0):
        return facade_point(a, b, t, z, inset)

    def strip(left, right, bottom, top):
        panel(body, (point(left, bottom), point(right, bottom),
                     point(right, top), point(left, top)), material)

    cursor = 0.0
    for mid, width, sill, spring, rise, infill in openings:
        half = width / (2 * length)
        left, right = mid - half, mid + half
        strip(cursor, left, low, high)
        strip(left, right, low, sill)
        head = [(left, spring), (right, spring)]
        if rise:
            head = [(mid - half * math.cos(i * math.pi / 6),
                     spring + rise * math.sin(i * math.pi / 6)) for i in range(7)]
            head[0], head[-1] = (left, spring), (right, spring)
        for (u, z), (v, w) in zip(head, head[1:]):
            panel(body, (point(u, z), point(v, w), point(v, high), point(u, high)), material)
        opening = [(left, sill), (right, sill), *reversed(head)]
        rim = [point(t, z) for t, z in opening]
        back = [point(t, z, .18) for t, z in opening]
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            panel(body, (rim[i], rim[j], back[j], back[i]), recess)
        panel(body, back, infill)
        cursor = right
    strip(cursor, 1, low, high)


def stories(body, plan, low, high, bays, width, wall, trim, glass):
    """One row of grouped window openings. Bay lists start at the rear wall."""
    for i, (a, b) in enumerate(zip(plan, plan[1:] + plan[:1])):
        openings = [(mid, width, low + .64, high - .44, 0, glass) for mid in bays[i]]
        course(body, a, b, low, high, wall, trim, openings)


def pitched_roof(body, half_span, rear, front, eave, ridge, roof, edge, turned=False):
    """A thin, closed roof whose ridge runs along local Y."""
    section = [(-half_span, eave - .16), (0, ridge - .16),
               (half_span, eave - .16), (half_span, eave),
               (0, ridge), (-half_span, eave)]

    def point(x, y, z):
        return (-y, x, z) if turned else (x, y, z)

    back = [point(x, rear, z) for x, z in section]
    nose = [point(x, front, z) for x, z in section]
    panel(body, back, edge)
    panel(body, nose[::-1], edge)
    for i, material in enumerate((edge, edge, edge, roof, roof, edge)):
        j = (i + 1) % len(section)
        panel(body, (back[j], back[i], nose[i], nose[j]), material)


def euro_house_a():
    fp.reset()
    brick = fp.mat('PressedBrick', '#955647', .86)
    pale = fp.mat('Sandstone', '#c9ad92', .8)
    base = fp.mat('BlueBrick', '#696462', .88)
    tile = fp.mat('RoofTile', '#773e33', .82)
    ridge_tile = fp.mat('RidgeTile', '#ab6951', .78)
    glass = fp.mat('Glass', '#374b53', .36, .22)
    door = fp.mat('PaintedWood', '#384f4c', .68)
    soot = fp.mat('FlueIron', '#413936', .85)
    body = fp.Builder()
    plan = rectangle(5.82, 4.79)
    foundation(body, plan, .47, base)
    for i, (a, b) in enumerate(zip(plan, plan[1:] + plan[:1])):
        openings = ()
        if i in (0, 2):
            openings = [(t, 1.04, .52, 2.71, 0, door) if j == 1 else
                        (t, 1.52, 1.03, 2.67, 0, glass)
                        for j, t in enumerate((.18, .39, .63, .82))]
        course(body, a, b, .47, 3.56, brick, pale, openings)
    for low, high in ((3.56, 6.78), (6.78, 10.05)):
        stories(body, plan, low, high, ((.17, .39, .61, .83), (.50,),
                                       (.17, .39, .61, .83), (.50,)),
                1.39, brick, pale, glass)
    molding(body, plan, 3.39, .17, .088, pale)
    molding(body, plan, 9.73, .30, .14, pale)
    for x, sign in ((-5.82, -1), (5.82, 1)):
        gable = [(x, -4.79, 10.05), (x, 4.79, 10.05), (x, 0, 12.76)]
        panel(body, gable if sign > 0 else gable[::-1], brick)
    pitched_roof(body, 5, -6, 6, 10.075, 12.915, tile, ridge_tile, turned=True)
    body.box((11.96, .24, .16), (0, 0, 12.93), ridge_tile, bevel=.035)
    for x, y, height in ((-3.6, -.65, 13.77), (3.45, .80, 13.64)):
        body.box((1.31, .77, height - 11.78), (x, y, (height + 11.78) / 2), brick, bevel=.035)
        body.box((1.48, .91, .13), (x, y, height - .025), pale, bevel=.028)
        for dx in (-.32, .32):
            body.lathe([(.155, height), (.125, height + .13), (.145, height + .23),
                        (.085, height + .23), (.085, height + .035)],
                       soot, (x + dx, y, 0), segments=8)
    fp.node('Body', body)
    fp.finish('euro_house_a')


def euro_house_b():
    fp.reset()
    stone = fp.mat('Limestone', '#c7b49c', .84)
    cream = fp.mat('CarvedStone', '#e2cfb3', .77)
    base = fp.mat('RusticatedStone', '#a69887', .86)
    slate = fp.mat('MansardSlate', '#3e4956', .76, .06)
    zinc = fp.mat('StandingSeamZinc', '#65737b', .68, .26)
    glass = fp.mat('Glass', '#455d6b', .32, .2)
    iron = fp.mat('BalconyIron', '#343b3e', .63, .42)
    body = fp.Builder()
    plan = rectangle(9.76, 6.76)
    foundation(body, plan, .53, base)
    long_bays, short_bays = (.13, .315, .50, .685, .87), (.20, .50, .80)
    bays = (long_bays, short_bays, long_bays, short_bays)
    for i, (a, b) in enumerate(zip(plan, plan[1:] + plan[:1])):
        openings = [(t, 2.13, .65, 2.29, .48, glass) if t == .5 and i in (0, 2) else
                    (t, 2.05, .88, 2.67, 0, glass) for t in bays[i]]
        course(body, a, b, .53, 4.04, base, cream, openings)
    for low, high in ((4.04, 7.54), (7.54, 10.99), (10.99, 14.60)):
        stories(body, plan, low, high, (long_bays, (.30, .70), long_bays, (.30, .70)),
                1.45, stone, cream, glass)
    for z, height, overhang in ((3.79, .25, .15), (7.35, .15, .09), (10.72, .28, .22),
                                (14.21, .39, .24)):
        molding(body, plan, z, height, overhang, cream)
    body.box((17.95, .63, .17), (0, 7.01, 10.85), cream, bevel=.033)
    body.box((17.85, .08, .10), (0, 7.28, 11.58), iron)
    for x in (-8.86, -5.30, -1.78, 1.78, 5.30, 8.86):
        body.box((.075, .07, .68), (x, 7.28, 11.20), iron)
    lower = outline(plan, 14.60)
    break_line = outline(rectangle(8.05, 5.10), 18.30)
    upper = outline(rectangle(6.05, 3.56), 19.38)
    transition(body, lower, break_line, slate)
    transition(body, break_line, upper, zinc)
    panel(body, upper, zinc)
    # The zinc aprons start inside the slate slope and rise to pitched dormer caps.
    for y_sign, columns in ((-1, (-5.5, 0, 5.5)), (1, (-6.35, -3.18, 0, 3.18, 6.35))):
        for x in columns:
            y = y_sign * 6.06
            back, front = sorted((y - y_sign * 1.12, y + y_sign * .30))
            dormer = [(x - .62, back), (x + .62, back),
                      (x + .62, front), (x - .62, front)]
            panel(body, outline(dormer, 15.45)[::-1], cream)
            for i, (a, b) in enumerate(zip(dormer, dormer[1:] + dormer[:1])):
                openings = [(.5, .83, 15.94, 17.11, 0, glass)] if i == (0 if y_sign < 0 else 2) else ()
                course(body, a, b, 15.45, 17.35, cream, cream, openings)
            cap = [(-.75, 0), (.75, 0), (0, .46)]
            body.prism(cap, 1.53, zinc, (x, y - y_sign * .41, 17.34), rot=(math.pi / 2, 0, 0))
    for x in (-5.0, 5.0):
        body.box((1.26, .84, .9), (x, -.8, 19.49), base, bevel=.045)
        body.box((1.41, 1.0, .15), (x, -.8, 19.925), cream)
    fp.node('Body', body)
    fp.finish('euro_house_b')


def euro_house_c():
    fp.reset()
    wall = fp.mat('WarmStucco', '#bd9878', .84)
    base = fp.mat('RoseGranite', '#8d7771', .86)
    trim = fp.mat('DressedLimestone', '#dac1a6', .78)
    roof = fp.mat('ZincRoof', '#54686d', .72, .24)
    copper = fp.mat('WeatheredCopper', '#436762', .68, .27)
    seam = fp.mat('CopperSeams', '#567d74', .74, .19)
    glass = fp.mat('Glass', '#3c5059', .34, .21)
    door = fp.mat('OakDoor', '#51443f', .73)
    body = fp.Builder()
    cx = cy = 4.20
    radius = 2.68 / math.cos(math.pi / 8)
    turret = [(cx + radius * math.cos((2 * i - 1) * math.pi / 8),
               cy + radius * math.sin((2 * i - 1) * math.pi / 8)) for i in range(8)]
    plan = [(-6.88, -6.88), (6.88, -6.88), *turret[:4], (-6.88, 6.88)]
    foundation(body, plan, .58, base)
    bays = ((.23, .50, .77), (.28, .69), (), (.50,), (), (.31, .72), (.23, .50, .77))
    for i, (a, b) in enumerate(zip(plan, plan[1:] + plan[:1])):
        openings = [(t, 1.47, 1.00, 2.85, 0, glass) for t in bays[i]]
        if i == 3:
            openings = [(.50, 1.84, .66, 2.96, .47, door)]
        course(body, a, b, .58, 4.11, base, trim, openings)
    upper_bays = (bays[0], (.50,), (.50,), (.50,), (.50,), (.50,), (.32, .68))
    for low, high in ((4.11, 7.34), (7.34, 10.56), (10.56, 13.77), (13.77, 17.22)):
        row = upper_bays if low < 13 else ((.32, .68), *upper_bays[1:])
        stories(body, plan, low, high, row, 1.28, wall, trim, glass)
    for z, height, ledge in ((3.82, .29, .105), (10.35, .21, .092), (16.90, .32, .12)):
        molding(body, plan, z, height, ledge, trim)
    # The continuous deck supports the upper drum. The terrace is deepest to its rear.
    panel(body, outline(plan, 17.22), roof)
    for i, (a, b) in enumerate(zip(turret, turret[1:] + turret[:1])):
        openings = ()
        if i in (0, 1, 2):
            openings = [(.5, .83, 18.03, 19.32, .23 if i == 1 else 0, glass)]
        course(body, a, b, 17.22, 20.08, wall, trim, openings)
    molding(body, turret, 19.78, .30, .115, trim)
    # Polygonal bell-shaped seam roof with a small copper knop.
    tiers = ((20.08, 1.0), (20.30, 1.024), (20.51, .82), (21.35, .65),
             (22.34, .46), (23.21, .22), (23.68, .062))
    rings = [outline([(cx + (x - cx) * scale, cy + (y - cy) * scale) for x, y in turret], z)
             for z, scale in tiers]
    for tier, (lower, upper) in enumerate(zip(rings, rings[1:])):
        if tier in (0, 1):
            transition(body, lower, upper, copper)
            continue
        for i, (a, b) in enumerate(zip(lower, upper)):
            p, q = lower[(i + 1) % 8], upper[(i + 1) % 8]
            c = tuple(start + .028 * (end - start) for start, end in zip(a, p))
            d = tuple(start + .028 * (end - start) for start, end in zip(b, q))
            panel(body, (a, c, d, b), seam)
            panel(body, (c, p, q, d), copper)
    panel(body, rings[-1], copper)
    body.lathe([(.185, 23.65), (.153, 23.77), (.174, 23.87), (.106, 24)],
               copper, (cx, cy, 0), segments=8)
    for x, y in ((-4.28, -3.75), (1.25, -3.75)):
        body.box((1.12, .84, .64), (x, y, 17.51), base, bevel=.039)
        body.box((1.24, .96, .13), (x, y, 17.86), trim)
    fp.node('Body', body)
    fp.finish('euro_house_c')


def euro_office():
    fp.reset()
    concrete = fp.mat('LightConcrete', '#b3ada4', .84)
    frame = fp.mat('AnodisedAluminium', '#75878d', .46, .56)
    spandrel = fp.mat('CeramicSpandrel', '#435c66', .48, .18)
    glass = fp.mat('Glass', '#577985', .24, .35)
    deep_glass = fp.mat('RecessedGlass', '#41616d', .26, .31)
    roof = fp.mat('RoofMembrane', '#727675', .92)
    equipment = fp.mat('MechanicalHousing', '#8c9694', .69, .26)
    dark = fp.mat('Louvre', '#37444a', .74, .24)
    body = fp.Builder()
    plan = rectangle(11.82, 9.82)
    foundation(body, plan, .46, concrete)
    for i, (a, b) in enumerate(zip(plan, plan[1:] + plan[:1])):
        def strip(left, right, low, high, material):
            panel(body, (facade_point(a, b, left, low), facade_point(a, b, right, low),
                         facade_point(a, b, right, high), facade_point(a, b, left, high)), material)

        bays = 9 if i in (0, 2) else 7
        for floor in range(10):
            low = .46 + floor * 3.40
            glass_low, glass_high = low + .13, low + (3.03 if floor else 2.91)
            strip(0, 1, low, glass_low, frame)
            strip(0, 1, glass_high, low + 3.40, spandrel)
            if i == 2:
                strip(0, 3 / bays, glass_low, glass_high, glass)
                strip(3 / bays, 6 / bays, glass_low, glass_high, deep_glass)
                strip(6 / bays, 1, glass_low, glass_high, glass)
            else:
                strip(0, 1, glass_low, glass_high, deep_glass if i == 3 else glass)
        for j in range(1, bays):
            t = j / bays
            angle = math.atan2(b[1] - a[1], b[0] - a[0])
            body.box((.085, .14, 33.93), facade_point(a, b, t, 17.47, -.034),
                     frame, rot=(0, 0, angle))
    for x, y in plan:
        body.box((.32, .32, 33.91), (x, y, 17.46), frame, bevel=.05)
    molding(body, plan, 34.30, .36, .18, frame)
    outer = outline(rectangle(11.82, 9.82), 34.92)
    inner = outline(rectangle(11.53, 9.53), 34.92)
    terrace = outline(rectangle(11.53, 9.53), 34.39)
    transition(body, outline(plan, 34.46), outer, frame)
    transition(body, outer, inner, frame)
    transition(body, inner, terrace, frame)
    panel(body, terrace, roof)
    for x, y, width, length in ((-5.84, -3.94, 4.6, 2.4), (.05, -3.94, 4.6, 2.4),
                                (6.22, -3.94, 3.6, 2.4)):
        body.box((width, length, 1.30), (x, y, 35.00), equipment, bevel=.13)
        body.box((width * .76, .035, .65), (x, y + length / 2, 35.00), dark)
        for dx in (-.27, .27):
            body.cylinder(.47, .085, (x + width * dx, y, 35.66), dark, segments=12)
    body.box((6.4, 4.0, 1.68), (2.62, 3.64, 35.16), concrete, bevel=.10)
    body.box((5.65, .43, .87), (0, 4.86, 34.82), equipment, bevel=.058)
    body.box((6.70, 1.57, .25), (0, 9.99, 3.62), frame, bevel=.065)
    body.box((4.2, .26, .15), (0, 9.90, 2.98), frame)
    for x in (-2.05, -.64, .64, 2.05):
        body.box((.13, .26, 2.52), (x, 9.90, 1.73), frame)
    fp.node('Body', body)
    fp.finish('euro_office')


def clock_hall():
    fp.reset()
    wall = fp.mat('HoneyLimestone', '#b8a085', .83)
    base = fp.mat('DarkerAshlar', '#927d6f', .87)
    trim = fp.mat('CarvedLimestone', '#d7c0a3', .80)
    tile = fp.mat('WeatheredMarseilleTile', '#87523e', .83)
    ridge = fp.mat('TerracottaCoping', '#9f6248', .79)
    glass = fp.mat('Glass', '#456267', .33, .22)
    timber = fp.mat('MarketDoors', '#554c42', .76)
    dial = fp.mat('EnamelClockFace', '#e3d8be', .52)
    bronze = fp.mat('ClockBronze', '#514b40', .65, .44)
    body = fp.Builder()
    plan = [(-14.78, -8.64), (14.78, -8.64), (14.78, 7.62), (4.08, 7.62),
            (4.08, 8.77), (-4.08, 8.77), (-4.08, 7.62), (-14.78, 7.62)]
    foundation(body, plan, .44, base)
    lower_bays = ((.21, .40, .60, .79), (.16, .33, .50, .67, .84), (.29, .70), (),
                  (.50,), (), (.30, .71), (.16, .33, .50, .67, .84))
    upper_bays = ((.21, .40, .60, .79), (.16, .33, .50, .67, .84), (.29, .70), (),
                  (.26, .50, .74), (), (.30, .71), (.16, .33, .50, .67, .84))
    for i, (a, b) in enumerate(zip(plan, plan[1:] + plan[:1])):
        openings = [(t, 1.84, 1.14, 5.18, .77, glass) for t in lower_bays[i]]
        if i == 4:
            openings = [(.50, 4.40, .51, 5.05, 1.33, timber)]
        course(body, a, b, .44, 7.28, wall, trim, openings)
        openings = [(t, 1.48, 8.32, 10.02, 0, glass) for t in upper_bays[i]]
        course(body, a, b, 7.28, 12.05, wall, trim, openings)
    molding(body, plan, 6.91, .32, .12, trim)
    molding(body, plan, 11.66, .34, .16, trim)

    def gable_height(x):
        return 17.47 - abs(x) * (17.58 - 12.10) / 15

    panel(body, [(-14.78, -8.64, 12.05), (14.78, -8.64, 12.05),
           (14.78, -8.64, gable_height(14.78)),
           (0, -8.64, gable_height(0)), (-14.78, -8.64, gable_height(14.78))], wall)
    for right, left in ((14.78, 4.08), (-4.08, -14.78)):
        panel(body, [(right, 7.62, 12.05), (left, 7.62, 12.05),
                     (left, 7.62, gable_height(left)), (right, 7.62, gable_height(right))], wall)
    pitched_roof(body, 15, -9, 7.64, 12.10, 17.58, tile, ridge)
    body.box((.26, 16.52, .16), (0, -.69, 17.58), ridge, bevel=.036)
    for y in (-5.50, .85):
        for sign in (-1, 1):
            x = 4.55 * sign
            z = 17.58 - abs(x) * (17.58 - 12.10) / 15
            body.box((.78, 2.20, .25), (x, y, z + .04), bronze,
                     rot=(0, sign * math.atan((17.58 - 12.10) / 15), 0), bevel=.055)

    # The raised entrance gable meets the main roof at the slope on its rear face.
    front, rear = 8.77, 7.62
    panel(body, [(4.08, front, 12.05), (-4.08, front, 12.05), (-4.08, front, 18.80),
                 (0, front, 21.86), (4.08, front, 18.80)], wall)
    panel(body, [(4.08, rear, gable_height(4.08)), (4.08, rear, 18.80),
                 (0, rear, 21.86), (-4.08, rear, 18.80),
                 (-4.08, rear, gable_height(4.08)), (0, rear, gable_height(0))], wall)
    for sign in (-1, 1):
        x = 4.08 * sign
        side = [(x, rear, 12.05), (x, front, 12.05), (x, front, 18.80), (x, rear, 18.80)]
        panel(body, side if sign > 0 else side[::-1], wall)
    pitched_roof(body, 4.32, 7.48, 9, 18.75, 22, ridge, trim)
    body.box((7.15, .34, .23), (0, 8.79, 14.25), trim, bevel=.045)

    z = 17.12
    lay_flat = (math.pi / 2, 0, 0)
    body.cylinder(1.55, .23, (0, 8.78, z), trim, rot=lay_flat, segments=24, smooth=False)
    body.cylinder(1.35, .095, (0, 8.92, z), bronze, rot=lay_flat, segments=24, smooth=False)
    body.cylinder(1.23, .046, (0, 8.974, z), dial, rot=lay_flat, segments=24, smooth=False)
    y = 9.003
    for i in range(12):
        angle = i * math.tau / 12
        body.box((.053, .025, .145 if i % 3 == 0 else .086),
                 (1.036 * math.sin(angle), y, z + 1.036 * math.cos(angle)),
                 bronze, rot=(0, angle, 0))
    for angle, length, width in ((-math.pi * .30, .66, .103), (math.pi * .267, .91, .069)):
        body.box((width, .033, length), (math.sin(angle) * length * .45, y + .018,
                 z + math.cos(angle) * length * .45), bronze, rot=(0, angle, 0))
    body.cylinder(.10, .058, (0, y + .019, z), bronze, rot=lay_flat, segments=10)
    fp.node('Body', body)
    fp.finish('clock_hall')


def stone_bridge():
    fp.reset()
    ashlar = fp.mat('BridgeAshlar', '#a89b88', .91)
    base = fp.mat('WetStone', '#83796e', .93)
    pale = fp.mat('DressedArchStone', '#c1b29a', .86)
    middle = fp.mat('ArchStone', '#b3a48f', .88)
    joint = fp.mat('MortarJoints', '#938570', .95)
    coping = fp.mat('CopingStone', '#d0c0a6', .86)
    road = fp.mat('WornRoad', '#76716b', .93)
    paving = fp.mat('WalkwayStone', '#a09382', .92)
    body = fp.Builder()
    length, width, deck = 40, 5.18, 10.34
    spring = 1.56
    inner_rx, inner_rz = 10.35, 6.36
    outer_rx, outer_rz = 11.58, 7.51
    centers = (-24.4, 0, 24.4)
    segments = 20

    def arch_profile(center, rx, rz):
        arc = [(center - rx * math.cos(i * math.pi / segments),
                spring + rz * math.sin(i * math.pi / segments)) for i in range(segments + 1)]
        arc[0], arc[-1] = (center - rx, spring), (center + rx, spring)
        return [(center - rx, 0), *arc, (center + rx, 0)]

    def elevation(points, material):
        panel(body, [(x, -width, z) for x, z in points], material)
        panel(body, [(x, width, z) for x, z in reversed(points)], material)

    def masonry(strip_a, strip_b):
        x, z = strip_a
        u, v = strip_b
        elevation((strip_a, strip_b, (u, deck), (x, deck)), ashlar)

    def underside(a, b, material):
        x, z = a
        u, v = b
        panel(body, ((x, -width, z), (x, width, z), (u, width, v), (u, -width, v)), material)

    def interpolate(a, b, t):
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))

    outer_end = inner_end = -length
    for center in centers:
        inner = arch_profile(center, inner_rx, inner_rz)
        outer = arch_profile(center, outer_rx, outer_rz)
        masonry((outer_end, 0), outer[0])
        underside((inner_end, 0), inner[0], base)
        for i, ((a, b), (p, q)) in enumerate(zip(zip(inner, inner[1:]), zip(outer, outer[1:]))):
            underside(a, b, base if i in (0, segments + 1) else middle)
            if i in (0, segments + 1):
                elevation((a, b, q, p), middle)
                continue
            # Narrow mortar joints read along the arch without dividing the spandrel into tiles.
            edge = interpolate(a, b, .037)
            edge_outer = interpolate(p, q, .037)
            elevation((a, edge, edge_outer, p), joint)
            elevation((edge, b, q, edge_outer), pale if i in (9, 10, 11, 12) else middle)
            masonry(p, q)
        outer_end, inner_end = outer[-1][0], inner[-1][0]
    masonry((outer_end, 0), (length, 0))
    underside((inner_end, 0), (length, 0), base)
    for x, sign in ((-length, -1), (length, 1)):
        end = [(x, -width, 0), (x, width, 0), (x, width, deck), (x, -width, deck)]
        panel(body, end if sign > 0 else end[::-1], ashlar)

    # Two piers carry tapered cutwaters on both sides of the river.
    for center in (-12.20, 12.20):
        for side in (-1, 1):
            rings = []
            for z, half, shoulder, tip in ((0, 1.48, 5.28, 6), (.52, 1.48, 5.28, 6),
                                          (.73, 1.30, 5.28, 5.92), (5.26, 1.28, 5.28, 5.91),
                                          (6.17, 1.21, 5.20, 5.30)):
                ring = [(center - half, side * 4.98, z), (center + half, side * 4.98, z),
                        (center + half, side * shoulder, z), (center, side * tip, z),
                        (center - half, side * shoulder, z)]
                rings.append(ring if side > 0 else ring[::-1])
            underside_cutwater = [(x, side * max(abs(y), width), z) for x, y, z in rings[0]]
            panel(body, underside_cutwater[::-1], base)
            for i, (lower, upper) in enumerate(zip(rings, rings[1:])):
                transition(body, lower, upper, base if i < 2 else ashlar if i == 2 else pale)
            panel(body, rings[-1], pale)

    deck_edge = outline(rectangle(length, 5.66), 10.76)
    transition(body, outline(rectangle(length, width), deck),
               outline(rectangle(length, 5.45), 10.54), pale)
    transition(body, outline(rectangle(length, 5.45), 10.54), deck_edge, coping)
    # One raised centerline gives the carriageway a slight drainage crown.
    road_sections = [(-5.66, 10.76), (-3.90, 10.77), (0, 10.87), (3.90, 10.77), (5.66, 10.76)]
    for i, ((y, z), (v, w)) in enumerate(zip(road_sections, road_sections[1:])):
        material = paving if i in (0, 3) else road
        panel(body, ((-40, y, z), (40, y, z), (40, v, w), (-40, v, w)), material)
    for x, sign in ((-40, -1), (40, 1)):
        end = [(x, y, z) for y, z in reversed(road_sections)]
        panel(body, [(x, -5.66, 10.76), (x, 5.66, 10.76), *end[1:-1]]
              if sign > 0 else [(x, 5.66, 10.76), (x, -5.66, 10.76), *end[1:-1][::-1]], paving)
    parapet = [(-.31, 0), (.31, 0), (.31, .19), (.23, .27), (.23, 1.00),
               (.33, 1.08), (.33, 1.17), (.27, 1.22), (-.27, 1.22), (-.33, 1.17),
               (-.33, 1.08), (-.23, 1.00), (-.23, .27), (-.31, .19)]
    for y in (-5.31, 5.31):
        body.prism(parapet, 79.70, pale, (0, y, 10.72), rot=(math.pi / 2, 0, math.pi / 2))
        for x in (-39.46, -12.20, 12.20, 39.46):
            body.box((.94, .77, 1.11), (x, y, 11.25), ashlar, bevel=.042)
            body.box((1.02, .89, .25), (x, y, 11.875), coping, bevel=.055)
    root = fp.node('Body', body)
    fp.collision_box(1, (80, 10.9, 1.30), (0, 0, 10.21), parent=root)
    fp.finish('stone_bridge')


if __name__ == '__main__':
    euro_house_a()
    euro_house_b()
    euro_house_c()
    euro_office()
    clock_hall()
    stone_bridge()
