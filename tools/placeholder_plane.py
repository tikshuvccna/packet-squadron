"""Temporary trainer plane until the real model arrives. Run through tools/sync_models.py --placeholder."""
import math
import fpkit as fp

fp.reset()
paint = fp.mat('Paint', '#e9e6df', 0.38, 0.25)
paint2 = fp.mat('Paint2', '#e2742c', 0.42, 0.2)
glass = fp.mat('Glass', '#5fa8d8', 0.05, 0.1, alpha=0.35)
dark = fp.mat('DarkMetal', '#2c3036', 0.45, 0.7)
rubber = fp.mat('Rubber', '#141414', 0.9)
suit = fp.mat('Suit', '#46603f', 0.8)

b = fp.Builder()
b.loft([(5.15, 0.2, 0.2, 0), (4.9, 0.34, 0.34, 0), (4.4, 0.48, 0.5, 0), (3.6, 0.6, 0.63, 0, 2.3),
        (2.5, 0.68, 0.72, 0.02, 2.4), (1.6, 0.72, 0.76, 0.02, 2.4), (0.6, 0.72, 0.74, 0.02, 2.4),
        (-0.4, 0.68, 0.72, 0.06, 2.3), (-1.4, 0.58, 0.66, 0.1), (-2.4, 0.45, 0.52, 0.15), (-3.2, 0.34, 0.42, 0.2),
        (-4.0, 0.24, 0.3, 0.25), (-4.7, 0.14, 0.2, 0.28), (-5.2, 0.05, 0.09, 0.3)], paint, 32)
b.loft([(4.92, 0.352, 0.352, 0), (4.62, 0.44, 0.45, 0)], paint2, 32, caps=False)
b.wing([(0.55, 1.2, -0.38, 2.0, 0.13), (1.4, 1.07, -0.31, 1.8, 0.12), (2.5, 0.9, -0.22, 1.6, 0.11),
        (4.2, 0.65, -0.08, 1.16, 0.1), (5.15, 0.5, 0.0, 0.92, 0.09), (5.25, 0.35, 0.01, 0.65, 0.05)], paint, mirror=True)
b.wing([(4.55, 0.62, -0.045, 1.09, 0.115), (5.17, 0.51, 0.005, 0.93, 0.105)], paint2, mirror=True)
b.wing([(0.2, -3.85, 0.27, 1.15, 0.09), (1.9, -4.3, 0.31, 0.66, 0.08), (2.05, -4.45, 0.31, 0.42, 0.04)], paint, mirror=True)
b.fin([(0.35, -3.5, 1.6, 0.09), (1.2, -4.0, 1.15, 0.08), (2.0, -4.45, 0.75, 0.07), (2.1, -4.62, 0.45, 0.04)], paint2)
b.loft([(2.0, 0.05, 0.03, -0.74), (1.5, 0.28, 0.14, -0.7), (0.4, 0.26, 0.12, -0.68), (-0.4, 0.05, 0.03, -0.62)], dark, 16)
for s in (-1, 1):
    b.cylinder(0.11, 0.9, (s * 0.52, 3.6, -0.35), dark, (math.pi / 2, 0, s * 0.18))
    b.beam((s * 0.58, 3.2, 0.12), (s * 0.69, 1.2, 0.14), 0.025, paint2)
for y in (1.35, 0.1):
    b.box((0.42, 0.5, 0.5), (0, y - 0.28, 0.72), suit, bevel=0.16, segments=2)
    b.sphere(0.2, (0, y, 1.05), paint, segments=20, rings=14)
    b.sphere(0.15, (0, y + 0.1, 1.04), dark, scale=(1.05, 0.75, 0.72))
b.beam((0, -0.7, 0.75), (0, -0.9, 1.55), 0.015, dark)
body = fp.node('Body', b)
c = fp.Builder().loft([(2.65, 0.02, 0.02, 0.68), (2.1, 0.34, 0.34, 0.76), (1.3, 0.45, 0.56, 0.82),
                       (0.3, 0.45, 0.58, 0.82), (-0.5, 0.38, 0.4, 0.78), (-1.35, 0.02, 0.02, 0.68)], glass, 24)
c.beam((-0.44, 0.75, 0.9), (0, 0.75, 1.42), 0.025, dark).beam((0, 0.75, 1.42), (0.44, 0.75, 0.9), 0.025, dark)
fp.node('Canopy', c, pivot=(0, -1.35, 0.68), parent=body)
for side, s in (('R', 1), ('L', -1)):
    a = fp.Builder().wing([(2.85, -0.66, -0.19, 0.42, 0.09), (4.9, -0.45, -0.025, 0.34, 0.08)], paint2)
    if s < 0:
        a = fp.Builder().add(a, scale=(-1, 1, 1))
    fp.node('Aileron' + side, a, pivot=(s * 3.9, -0.55, -0.1), axis=(1, s * 0.1, s * 0.08), parent=body)
    f = fp.Builder().wing([(0.75, -0.77, -0.36, 0.42, 0.09), (2.75, -0.67, -0.2, 0.4, 0.09)], paint)
    if s < 0:
        f = fp.Builder().add(f, scale=(-1, 1, 1))
    fp.node('Flap' + side, f, pivot=(s * 1.75, -0.72, -0.28), parent=body)
    e = fp.Builder().wing([(0.22, -5.0, 0.27, 0.36, 0.07), (1.85, -4.95, 0.31, 0.28, 0.06)], paint2)
    if s < 0:
        e = fp.Builder().add(e, scale=(-1, 1, 1))
    fp.node('Elevator' + side, e, pivot=(s * 1.0, -5.0, 0.29), parent=body)
rud = fp.Builder().fin([(0.4, -5.1, 0.42, 0.1), (2.0, -5.2, 0.28, 0.08)], paint2)
fp.node('Rudder', rud, pivot=(0, -5.12, 1.1), axis=(0, 0, 1), parent=body)
for name, x, y in (('GearF', 0, 3.2), ('GearL', -1.45, 0.05), ('GearR', 1.45, 0.05)):
    g = fp.Builder().beam((x, y, -0.4), (x, y, -1.5), 0.07, dark, 10)
    g.beam((x, y - 0.4, -0.45), (x, y, -1.05), 0.035, dark)
    g.cylinder(0.32, 0.22, (x, y, -1.52), rubber, (0, math.pi / 2, 0), segments=24)
    g.cylinder(0.13, 0.25, (x, y, -1.52), paint, (0, math.pi / 2, 0), segments=16)
    g.box((0.04, 0.5, 0.65), (x + (0.17 if x >= 0 else -0.17), y, -0.95), paint)
    fp.node(name, g, pivot=(x, y, -0.4), parent=body)
p = fp.Builder().loft([(5.62, 0, 0, 0), (5.5, 0.09, 0.09, 0), (5.3, 0.17, 0.17, 0), (5.12, 0.2, 0.2, 0)], paint2, 20)
for k in range(5):
    a = fp.TAU * k / 5
    p.beam((0, 5.25, 0), (1.18 * math.cos(a), 5.25, 1.18 * math.sin(a)), 0.065, dark, 8, 0.025)
fp.node('Prop', p, pivot=(0, 5.25, 0), parent=body)
for n, loc in {'Gun_1': (0.75, 0.7, -0.5), 'Hardpoint_1': (-3, 0, -0.5), 'Hardpoint_2': (-2, 0, -0.55),
               'Hardpoint_3': (2, 0, -0.55), 'Hardpoint_4': (3, 0, -0.5), 'Trail_L': (-5.25, 0, 0),
               'Trail_R': (5.25, 0, 0), 'Cam_cockpit': (0, 1.3, 1.1), 'Exhaust_1': (0.5, 2.9, -0.35)}.items():
    fp.empty(n, loc, parent=body)
fp.finish('plane_trainer')
