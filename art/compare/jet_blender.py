"""Comparison demo, version A: the fighter built with Blender (through fpkit)."""
import math
import fpkit as fp

fp.reset()
paint = fp.mat('Paint', '#7f93a6', 0.42, 0.45)
paint2 = fp.mat('Paint2', '#1f4e86', 0.4, 0.4)
glass = fp.mat('Glass', '#d8a54a', 0.04, 0.5, alpha=0.4)
metal = fp.mat('Metal', '#9a9690', 0.3, 0.9)
dark = fp.mat('DarkMetal', '#25282d', 0.45, 0.7)
rubber = fp.mat('Rubber', '#121212', 0.9)
suit = fp.mat('Suit', '#4c5c3c', 0.85)
white = fp.mat('Helmet', '#e6e3da', 0.35)
red = fp.mat('GlowRed', '#ff3020', 0.5, emit=2.0)
green = fp.mat('GlowGreen', '#30ff60', 0.5, emit=2.0)
blue = fp.mat('GlowBlue', '#50a8ff', 0.5, emit=4.0)

FUSE = [(7.9, 0.0, 0.0, 0.0), (7.5, 0.12, 0.11, 0.0), (6.8, 0.27, 0.25, 0.01), (5.8, 0.43, 0.42, 0.04),
        (4.8, 0.54, 0.55, 0.08), (3.8, 0.62, 0.62, 0.1), (2.6, 0.72, 0.62, 0.1, 2.4), (1.2, 0.95, 0.62, 0.08, 2.8),
        (-0.4, 1.1, 0.62, 0.06, 3.0), (-2.2, 1.05, 0.62, 0.06, 2.8), (-4.0, 0.88, 0.6, 0.08, 2.4),
        (-5.4, 0.7, 0.57, 0.1, 2.2), (-6.4, 0.57, 0.53, 0.1, 2.0)]


def section(y):
    """Fuselage cross-section at any y, so seams can follow the surface."""
    s = [t if len(t) > 4 else (*t, 2.0) for t in FUSE]
    for a, b in zip(s, s[1:]):
        if b[0] <= y <= a[0]:
            k = (a[0] - y) / (a[0] - b[0])
            return tuple(a[i] + (b[i] - a[i]) * k for i in range(5))
    raise ValueError(y)


def mirrored(right):
    return fp.Builder().add(right, scale=(-1, 1, 1))


body_b = fp.Builder()
body_b.loft(FUSE, paint, 40)
# radome and panel seams
nose = [(y, hw + 0.004, hh + 0.004, zc, 2.0) for y, hw, hh, zc in (t[:4] for t in FUSE[:3])]
body_b.loft(nose, paint2, 40, caps=False)
for y in (5.6, 4.2, 0.2, -1.4, -3.2, -4.8):
    a, b = section(y + 0.012), section(y - 0.012)
    body_b.loft([(a[0], a[1] + 0.003, a[2] + 0.003, a[3], a[4]), (b[0], b[1] + 0.003, b[2] + 0.003, b[3], b[4])],
                dark, 40, caps=False)
# dorsal spine
body_b.loft([(2.3, 0.05, 0.05, 0.62), (1.7, 0.36, 0.34, 0.58, 2.2), (0.2, 0.42, 0.34, 0.52, 2.4),
             (-2.0, 0.32, 0.28, 0.52, 2.4), (-4.2, 0.14, 0.18, 0.58)], paint, 28)
# chin intake with lip, dark throat and splitter
body_b.loft([(3.6, 0.55, 0.32, -0.64, 3.2), (2.5, 0.64, 0.41, -0.6, 3.2), (1.0, 0.7, 0.43, -0.46, 3.0),
             (-0.8, 0.62, 0.36, -0.3, 2.6), (-2.6, 0.4, 0.2, -0.28, 2.2)], paint, 32)
body_b.loft([(3.7, 0.575, 0.34, -0.64, 3.2), (3.56, 0.585, 0.35, -0.638, 3.2)], metal, 32, caps=False)
body_b.loft([(3.7, 0.575, 0.34, -0.64, 3.2), (3.7, 0.49, 0.265, -0.64, 3.2), (3.3, 0.4, 0.2, -0.62, 3.0)], dark, 32,
            caps=False)
body_b.loft([(3.32, 0.4, 0.2, -0.62, 3.0), (3.3, 0.4, 0.2, -0.62, 3.0)], dark, 32)
body_b.box((0.9, 0.5, 0.05), (0, 3.2, -0.29), dark, bevel=0.015)
# leading-edge extensions and main wing
body_b.wing([(0.5, 4.7, 0.03, 4.3, 0.03), (0.85, 3.1, 0.02, 3.8, 0.035), (1.5, 1.0, 0.0, 2.8, 0.035)], paint, mirror=True)
body_b.wing([(1.0, 1.2, -0.02, 4.7, 0.055), (2.2, -0.15, -0.035, 3.5, 0.055), (3.2, -1.2, -0.05, 2.65, 0.05),
             (5.0, -3.1, -0.08, 1.05, 0.05), (5.22, -3.38, -0.085, 0.78, 0.04)], paint, n=10, mirror=True)
for s in (-1, 1):
    # wing-tip launch rail and navigation light
    body_b.cylinder(0.075, 1.9, (s * 5.27, -3.85, -0.085), metal, (math.pi / 2, 0, 0), segments=14)
    body_b.cylinder(0.075, 0.28, (s * 5.27, -2.76, -0.085), paint2, (-math.pi / 2, 0, 0), radius2=0.0, segments=14)
    body_b.sphere(0.06, (s * 5.33, -3.55, -0.085), red if s < 0 else green, segments=10, rings=6)
    for x, y in ((2.2, -1.9), (3.6, -2.7)):
        body_b.box((0.08, 1.35, 0.24), (s * x, y, -0.22), metal, bevel=0.03)
    # ventral strakes
    body_b.fin([(-1.08, -4.95, 0.65, 0.07), (-0.42, -4.35, 1.5, 0.06)], paint2, x=s * 0.76, cant=-s * 0.34)
    # gun port, side vents, formation strip
    body_b.box((0.07, 0.5, 0.07), (-0.93 if s < 0 else 0.93, 2.0, 0.1), dark, bevel=0.02)
    for k in range(4):
        body_b.box((0.04, 0.07, 0.3), (s * (0.905 - k * 0.025), -3.55 - k * 0.2, 0.1), dark, bevel=0.012)
    body_b.beam((s * 0.5, 6.1, 0.13), (s * 0.66, 4.7, 0.2), 0.018, paint2)
# vertical tail and its fairing
body_b.fin([(0.52, -3.3, 3.0, 0.055), (0.95, -4.0, 2.45, 0.05), (1.4, -4.6, 1.85, 0.048), (2.75, -6.1, 0.75, 0.045),
            (2.9, -6.35, 0.52, 0.03)], paint2, n=10)
body_b.loft([(-3.0, 0.04, 0.04, 0.62), (-4.2, 0.2, 0.2, 0.62), (-6.3, 0.17, 0.16, 0.66), (-6.9, 0.03, 0.03, 0.66)], paint, 16)
body_b.sphere(0.05, (0, -6.62, 2.93), red, segments=10, rings=6)
# engine nozzle: outer ring, petals, inner tube
ry = (math.pi / 2, 0, 0)
body_b.lathe([(0.58, 0.0), (0.6, 0.08), (0.545, 0.2)], metal, (0, -6.36, 0.1), ry, 40)
for k in range(16):
    a = fp.TAU * k / 16
    body_b.beam((0.525 * math.cos(a), -6.52, 0.1 + 0.49 * math.sin(a)),
                (0.42 * math.cos(a), -7.42, 0.1 + 0.4 * math.sin(a)), 0.088, metal if k % 2 else dark, 6, 0.058)
body_b.lathe([(0.46, 0.1), (0.38, 0.95)], dark, (0, -6.36, 0.1), ry, 32)
body_b.lathe([(0.001, 0.0), (0.36, 0.01)], dark, (0, -6.8, 0.1), ry, 32)
# pitot, antennas
body_b.beam((0, 7.85, 0.0), (0, 8.4, 0.0), 0.022, metal, 8, 0.006)
body_b.fin([(0.78, -0.4, 0.42, 0.08), (1.12, -0.62, 0.18, 0.06)], dark)
body_b.fin([(-0.98, 0.2, 0.18, 0.06), (-0.68, 0.34, 0.36, 0.08)], dark)
# cockpit contents
body_b.box((0.5, 0.45, 0.62), (0, 2.85, 0.72), dark, bevel=0.07, segments=2)
body_b.box((0.46, 0.34, 0.42), (0, 3.12, 0.68), suit, bevel=0.13, segments=2)
body_b.sphere(0.185, (0, 3.2, 1.0), white, segments=22, rings=14)
body_b.sphere(0.14, (0, 3.29, 0.99), dark, scale=(1.05, 0.75, 0.72), segments=18, rings=10)
body_b.box((0.52, 0.28, 0.16), (0, 4.2, 0.68), dark, bevel=0.05, segments=2)
body = fp.node('Body', body_b)

c = fp.Builder().loft([(5.35, 0.02, 0.02, 0.56), (4.85, 0.28, 0.27, 0.6), (4.0, 0.45, 0.55, 0.64),
                       (3.1, 0.47, 0.6, 0.65), (2.2, 0.4, 0.45, 0.66), (1.35, 0.03, 0.03, 0.68)], glass, 32)
c.loft([(2.34, 0.425, 0.485, 0.66), (2.22, 0.41, 0.462, 0.66)], dark, 32, caps=False)
fp.node('Canopy', c, pivot=(0, 1.35, 0.68), parent=body)

flap = fp.Builder().wing([(1.15, -3.54, -0.025, 0.72, 0.12), (3.12, -3.87, -0.05, 0.62, 0.1)], paint)
aileron = fp.Builder().wing([(3.18, -3.88, -0.05, 0.57, 0.1), (5.0, -4.18, -0.08, 0.48, 0.09)], paint2)
tail = fp.Builder().wing([(0.78, -5.0, -0.03, 2.15, 0.05), (2.75, -6.45, -0.07, 1.05, 0.04),
                          (2.95, -6.68, -0.075, 0.75, 0.03)], paint)
tail.wing([(2.3, -6.12, -0.058, 1.31, 0.056), (2.76, -6.46, -0.07, 1.06, 0.046)], paint2)
for side, s in (('R', 1), ('L', -1)):
    pick = (lambda b: b) if s > 0 else mirrored
    fp.node('Flap' + side, pick(flap), pivot=(s * 2.1, -3.72, -0.04), parent=body)
    fp.node('Aileron' + side, pick(aileron), pivot=(s * 4.1, -4.03, -0.065), parent=body)
    fp.node('Elevator' + side, pick(tail), pivot=(s * 0.85, -5.95, -0.03), parent=body)
rudder = fp.Builder().fin([(0.8, -6.33, 0.58, 0.1), (2.72, -6.84, 0.44, 0.08)], paint)
fp.node('Rudder', rudder, pivot=(0, -6.63, 1.75), axis=(0, 0, 1), parent=body)

for name, top, bottom, r in (('GearF', (0, 2.6, -0.9), (0, 2.75, -1.63), 0.27),
                             ('GearL', (-0.75, -1.5, -0.45), (-1.25, -1.4, -1.54), 0.36),
                             ('GearR', (0.75, -1.5, -0.45), (1.25, -1.4, -1.54), 0.36)):
    g = fp.Builder().beam(top, bottom, 0.075, metal, 12)
    g.beam((top[0], top[1] - 0.55, top[2]), ((top[0] + bottom[0]) / 2, bottom[1], (top[2] + bottom[2]) / 2), 0.035, dark)
    g.cylinder(r, 0.2, bottom, rubber, (0, math.pi / 2, 0), segments=28)
    g.cylinder(r * 0.5, 0.225, bottom, white, (0, math.pi / 2, 0), segments=20)
    g.cylinder(r * 0.18, 0.25, bottom, metal, (0, math.pi / 2, 0), segments=10)
    side = 0.19 if bottom[0] >= 0 else -0.19
    g.box((0.035, 0.75, 0.6), ((top[0] + bottom[0]) / 2 + side, top[1], top[2] - 0.38), paint, bevel=0.012)
    fp.node(name, g, pivot=top, parent=body)

ab = fp.Builder().lathe([(0.36, 0.0), (0.27, 0.7), (0.13, 1.7), (0.01, 2.6)], blue, (0, -7.15, 0.1), ry, 24)
fp.node('Afterburner', ab, pivot=(0, -7.15, 0.1), parent=body)

for n, loc in {'Gun_1': (-0.95, 2.3, 0.1), 'Hardpoint_1': (-3.6, -2.7, -0.35), 'Hardpoint_2': (-2.2, -1.9, -0.35),
               'Hardpoint_3': (2.2, -1.9, -0.35), 'Hardpoint_4': (3.6, -2.7, -0.35), 'Trail_L': (-5.3, -4.6, -0.085),
               'Trail_R': (5.3, -4.6, -0.085), 'Cam_cockpit': (0, 3.25, 1.05), 'Exhaust_1': (0, -7.4, 0.1)}.items():
    fp.empty(n, loc, parent=body)
fp.finish('plane_fighter')
