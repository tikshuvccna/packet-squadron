"""Eiffel Tower for Packet Squadron, in metres."""
import math
import os
import sys

from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


# Elevation, centre coordinate of the positive corner leg, and leg half-width.
LEGS = (
    (2.45, 50.2, 8.0), (9, 47.2, 7.9), (17, 43.5, 7.65),
    (26, 39.6, 7.4), (36, 35.5, 7.1), (46, 31.7, 6.75),
    (53, 29.3, 6.5), (57, 28.0, 6.35), (65, 25.4, 6.1),
    (74, 22.7, 5.85), (83, 20.2, 5.55), (93, 17.7, 5.25),
    (104, 15.2, 4.95), (116, 12.7, 4.65),
)

# Elevation and half-span of the four main chords above the second platform.
SHAFT = (
    (115.9, 17.35), (125, 15.75), (134, 14.35), (144, 13.0),
    (154, 11.9), (164, 10.9), (174, 10.0), (184, 9.23),
    (194, 8.55), (204, 7.95), (215, 7.36), (226, 6.85),
    (237, 6.4), (247, 6.0), (256, 5.65), (264, 5.36), (275.15, 5.05),
)

SIDES = ((0, 1), (-1, 0), (0, -1), (1, 0))


def outline(x, y, half, cut, z):
    edge = half - cut
    return [(x + u, y + v, z) for u, v in (
        (edge, half), (-edge, half), (-half, edge), (-half, -edge),
        (-edge, -half), (edge, -half), (half, -edge), (half, edge),
    )]


def tier(builder, x, y, profiles, material):
    builder.skin([outline(x, y, half, cut, z) for z, half, cut in profiles],
                 material, smooth=False)


def four_copies(builder, part):
    for side in range(4):
        builder.add(part, rot=(0, 0, side * math.pi / 2))
    part.bm.free()


def square_ring(x, y, z, half):
    return [(x - half, y - half, z), (x + half, y - half, z),
            (x + half, y + half, z), (x - half, y + half, z)]


def chords(builder, frames, lower, upper, material):
    start, end = frames[0][0], frames[-1][0]
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        rings = []
        for z, cx, cy, half in frames:
            t = (z - start) / (end - start)
            rings.append(square_ring(cx + sx * half, cy + sy * half, z,
                                     lower + (upper - lower) * t))
        builder.skin(rings, material, smooth=False)


def face_point(frame, side, u, offset=0.0, lift=0.0):
    z, cx, cy, half = frame
    nx, ny = side
    return (cx + ny * u * half + nx * (half + offset),
            cy - nx * u * half + ny * (half + offset), z + lift)


def web(builder, frames, side, main, secondary, scale, detailed, rivets=None):
    columns = (-1, 0, 1) if detailed else (-1, 1)
    if detailed:
        rings = [square_ring(*face_point(frame, side, 0), 0.27 * scale)
                 for frame in frames]
        builder.skin(rings, main, smooth=False)

    for frame in frames if detailed else frames[1:-1]:
        builder.beam(face_point(frame, side, -1), face_point(frame, side, 1),
                     0.39 * scale, main, segments=4)
    for index, (a, b) in enumerate(zip(frames, frames[1:])):
        for left, right in zip(columns, columns[1:]):
            if not detailed:
                low, high = (left, right) if index % 2 == 0 else (right, left)
                builder.beam(face_point(a, side, low), face_point(b, side, high),
                             0.36 * scale, main, segments=4)
                continue
            # The crossed flats run on opposite sides of the web plane.
            outer, inner = (left, right) if left < 0 else (right, left)
            builder.beam(face_point(a, side, outer, 0.16 * scale),
                         face_point(b, side, inner, 0.16 * scale),
                         0.32 * scale, main, segments=4)
            builder.beam(face_point(a, side, inner, -0.19 * scale),
                         face_point(b, side, outer, -0.19 * scale),
                         0.24 * scale, secondary, segments=4)

    if rivets is not None:
        _, ny = side
        size = (0.92, 0.24, 1.43) if ny else (0.24, 0.92, 1.43)
        for frame in frames[2:-1:4]:
            builder.box(size, face_point(frame, side, 0, 0.29), main)
            for lift in (-0.45, 0.45):
                builder.beam(face_point(frame, side, 0, 0.38, lift),
                             face_point(frame, side, 0, 0.47, lift),
                             0.126, rivets, segments=5)


def corner_leg(materials, detailed):
    part = fp.Builder()
    stone, coping, iron, web_iron, trim, _, _ = materials
    if detailed:
        tier(part, 51, 51, ((0, 11.5, 1.45), (0.35, 11.5, 1.45),
                           (0.74, 10.95, 1.35), (1.95, 10.4, 1.25)), stone)
        tier(part, 51, 51, ((1.94, 10.22, 1.2), (2.04, 10.55, 1.3),
                           (2.55, 10.55, 1.3), (2.76, 10.1, 1.2)), coping)
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            part.box((2.85, 2.85, 0.43), (50.2 + sx * 8.0, 50.2 + sy * 8.0, 2.87),
                     iron, bevel=0.09)
    else:
        tier(part, 51, 51, ((0, 11.5, 1.45), (0.42, 11.5, 1.45), (2.76, 10.1, 1.2)), stone)

    stations = LEGS if detailed else LEGS[::3] + (LEGS[-1],)
    frames = [(z, centre, centre, half) for z, centre, half in stations]
    chords(part, frames, 0.78, 0.58, iron)
    outward = (SIDES[0], SIDES[3])
    for side in SIDES if detailed else outward:
        web(part, frames, side, iron, web_iron, 1.0, detailed,
            rivets=trim if detailed and side in outward else None)
    return part


def arch_point(angle, rib):
    c, s = math.cos(angle), math.sin(angle)
    # The web sweeps inwards in plan, meeting the raked legs at its springings.
    return (39.5 * c + rib * c, 31.9 + 11.6 * (1 - s), 17.0 + 35.8 * s + rib * s)


def arch(materials, detailed):
    part = fp.Builder()
    _, _, iron, web_iron, trim, _, _ = materials
    steps = 16 if detailed else 8
    angles = [math.pi * k / steps for k in range(steps + 1)]
    ribs = (-1.19, 1.19) if detailed else (0.0,)
    for rib in ribs:
        rings = []
        for a in angles:
            x, y, z = arch_point(a, rib)
            thick = 0.43 if detailed else 1.47
            dx, dz = thick * math.cos(a), thick * math.sin(a)
            rings.append([(x - dx, y - 0.84, z - dz), (x + dx, y - 0.84, z + dz),
                          (x + dx, y + 0.84, z + dz), (x - dx, y + 0.84, z - dz)])
        part.skin(rings, iron, smooth=False)

    for sx in (-1, 1):
        # A transverse seat ties the springing into both sides of the hollow pier.
        part.beam((sx * 35.85, 43.5, 17.0), (sx * 51.15, 43.5, 17.0),
                  0.54, iron, segments=4)

    if detailed:
        for i, a in enumerate(angles):
            low, high = arch_point(a, ribs[0]), arch_point(a, ribs[1])
            part.beam(low, high, 0.34, trim, segments=4)
            if i + 1 < len(angles):
                if i < steps // 2:
                    start, end = low, arch_point(angles[i + 1], ribs[1])
                else:
                    start, end = high, arch_point(angles[i + 1], ribs[0])
                part.beam(start, end, 0.32, web_iron, segments=4)

    shoulder = steps // 5 if detailed else steps // 4
    for i in range(shoulder, steps - shoulder + 1, 1 if detailed else 2):
        x, y, z = arch_point(angles[i], ribs[-1])
        top = (x * 0.93, min(y, 33.4), 55.95)
        part.beam((x, y, z), top, 0.39 if detailed else 0.54, iron, segments=4)
        if detailed and i < steps // 2:
            end_x, end_y, end_z = arch_point(angles[i + 1], ribs[-1])
            for mirror in (-1, 1):
                part.beam((mirror * end_x, end_y, end_z), (mirror * top[0], *top[1:]),
                          0.23, web_iron, segments=4)
    return part


def platform(builder, materials, z, half, cut, rise, bays, detailed):
    _, _, iron, web_iron, trim, glazing, deck = materials
    tier(builder, 0, 0, ((z - 0.55, half - 0.72, cut), (z - 0.24, half, cut),
                         (z + 0.46, half, cut), (z + 0.64, half - 0.3, cut)), deck)
    tier(builder, 0, 0, ((z + 0.56, half - 2.2, cut), (z + 0.79, half - 2.2, cut),
                         (z + rise - 0.22, half - 2.2, cut),
                         (z + rise, half - 2.45, cut)), glazing)
    tier(builder, 0, 0, ((z + rise - 0.17, half - 2.38, cut),
                         (z + rise + 0.08, half - 1.66, cut),
                         (z + rise + 0.36, half - 1.66, cut),
                         (z + rise + 0.58, half - 2.12, cut)), iron)
    if not detailed:
        return

    side = fp.Builder()
    edge = half - cut - 0.6
    posts = [edge * (2 * i / bays - 1) for i in range(bays + 1)]
    rail = outline(0, 0, half - 0.47, cut, z + 1.62)
    for i, a in enumerate(rail):
        b = rail[(i + 1) % len(rail)]
        builder.beam(a, b, 0.095, trim, segments=4)
        if i % 2:
            x, y = ((a[j] + b[j]) / 2 for j in range(2))
            builder.beam((x, y, z + 0.49), (x, y, z + 1.64), 0.085, trim, segments=4)

    for x in posts:
        side.box((0.23, 0.21, rise - 0.59), (x, half - 2.19, z + (rise + 0.53) / 2), trim)
        side.beam((x, half - 0.47, z + 0.49), (x, half - 0.47, z + 1.64),
                  0.085, trim, segments=4)
    side.box((2 * edge, 0.27, 0.18), (0, half - 2.17, z + 0.98), iron)
    side.box((2 * edge, 0.32, 0.23), (0, half - 2.16, z + rise - 0.38), iron)

    fascia_low, fascia_high = z - 2.65, z - 0.28
    side.beam((-edge, half - 0.86, fascia_low), (edge, half - 0.86, fascia_low),
              0.24, iron, segments=4)
    for x in (posts[0], posts[-1]):
        side.beam((x, half - 0.86, fascia_low), (x, half - 0.86, fascia_high),
                  0.27, iron, segments=4)
    for i, (a, b) in enumerate(zip(posts, posts[1:])):
        high, low = (a, b) if i % 2 == 0 else (b, a)
        side.beam((high, half - 0.86, fascia_high), (low, half - 0.86, fascia_low),
                  0.22, web_iron, segments=4)
    four_copies(builder, side)


def upper_shaft(builder, materials, detailed):
    _, _, iron, web_iron, trim, _, _ = materials
    stations = SHAFT if detailed else SHAFT[::3] + (SHAFT[-1],)
    frames = [(z, 0, 0, half) for z, half in stations]
    chords(builder, frames, 0.69, 0.36, iron)
    side = fp.Builder()
    web(side, frames, SIDES[0], iron, web_iron, 0.86, detailed)
    four_copies(builder, side)
    if detailed:
        for x in (-0.96, 0.96):
            builder.beam((x, 0, 118), (x, 0, 274), 0.19, web_iron, segments=4)
        for z, half in SHAFT[2::2]:
            builder.beam((-half, 0, z), (half, 0, z), 0.24, iron, segments=4)
        builder.box((2.6, 2.15, 3.1), (0, 0, 213), trim, bevel=0.12)


def summit(builder, materials, detailed):
    _, _, iron, web_iron, trim, glazing, deck = materials
    platform(builder, materials, 275.5, 7.8, 1.8, 3.1, 6, detailed)
    tier(builder, 0, 0, ((278.8, 5.04, 1.02), (281.25, 4.95, 1.04),
                         (282.05, 4.35, 1.18)), glazing)
    tier(builder, 0, 0, ((281.96, 4.68, 1.18), (282.28, 4.68, 1.18),
                         (283.18, 3.75, 1.06)), trim)
    tier(builder, 0, 0, ((282.92, 2.78, 0.62), (287.5, 2.4, 0.56),
                         (291.1, 1.8, 0.49)), iron)
    builder.lathe(((1.79, 290.95), (1.79, 295.1), (1.46, 297.5), (1.12, 300.2),
                   (0.82, 301.1), (0.7, 310.5), (0.46, 310.9), (0.37, 319.5),
                   (0.24, 320.1), (0.15, 330.0)), iron, segments=12 if detailed else 8)
    if detailed:
        for z, radius in ((286.8, 2.85), (292.8, 2.16), (297.3, 1.77), (307.5, 1.0), (317.0, 0.65)):
            builder.cylinder(radius, 0.24, (0, 0, z), trim, segments=12)
            for nx, ny in SIDES:
                reach = radius + 0.57
                builder.beam((nx * radius * 0.83, ny * radius * 0.83, z),
                             (nx * reach, ny * reach, z), 0.12, web_iron, segments=4)
                builder.beam((nx * reach, ny * reach, z - 0.85),
                             (nx * reach, ny * reach, z + 1.1), 0.12, trim, segments=6)
        for nx, ny in SIDES:
            builder.beam((nx * 3.9, ny * 3.9, 282.44), (nx * 2.36, ny * 2.36, 287.5),
                         0.23, iron, segments=4)


def tower_mesh(materials, detailed):
    builder = fp.Builder()
    four_copies(builder, corner_leg(materials, detailed))
    four_copies(builder, arch(materials, detailed))
    platform(builder, materials, 56.0, 35.4, 4.1, 3.8, 12, detailed)
    platform(builder, materials, 116.1, 20.6, 2.65, 3.1, 8, detailed)
    upper_shaft(builder, materials, detailed)
    summit(builder, materials, detailed)
    return builder


def eiffel_tower():
    fp.reset()
    materials = (
        fp.mat('PierStone', '#a19480', rough=0.83),
        fp.mat('DressedStone', '#c0b29a', rough=0.75),
        fp.mat('PuddledIron', '#80644d', rough=0.61, metal=0.32),
        fp.mat('WebIron', '#745944', rough=0.64, metal=0.28),
        fp.mat('IronFittings', '#9a7c5e', rough=0.56, metal=0.36),
        fp.mat('ObservationWindows', '#454442', rough=0.36, metal=0.24),
        fp.mat('PlatformDeck', '#7f7261', rough=0.72, metal=0.16),
    )
    body = fp.node('Body', tower_mesh(materials, detailed=True))
    fp.node('LOD1', tower_mesh(materials, detailed=False))

    for index, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)), 1):
        a = Vector((sx * 48.3, sy * 48.3, 6.6))
        b = Vector((sx * 28.0, sy * 28.0, 57.0))
        direction = b - a
        collider = fp.collision_box(index, (14.8, 14.8, direction.length), (a + b) / 2, parent=body)
        collider.rotation_mode = 'QUATERNION'
        collider.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction.normalized())
    fp.collision_box(5, (69.0, 69.0, 4.6), (0, 0, 57.7), parent=body)
    fp.collision_box(6, (9.4, 9.4, 163.0), (0, 0, 197.0), parent=body)
    fp.finish('eiffel_tower')


if __name__ == '__main__':
    eiffel_tower()
