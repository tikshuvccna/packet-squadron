"""Paris landmarks and Alpine cableway scenery for Packet Squadron."""
import math
import os
import sys

from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def palette(rows):
    return {name: fp.mat(name, color, *properties)
            for name, color, *properties in rows}


class Surface:
    """Build shared polygon edges and orient faces toward the supplied normal."""

    def __init__(self, builder):
        self.builder = builder
        self.vertices = {}

    def face(self, points, material, normal):
        keys = list(dict.fromkeys(tuple(round(value, 7) for value in point)
                                  for point in points))
        if len(keys) < 3:
            return
        vertices = []
        for key in keys:
            if key not in self.vertices:
                self.vertices[key] = self.builder.bm.verts.new(key)
            vertices.append(self.vertices[key])
        polygon = self.builder.bm.faces.new(vertices)
        polygon.normal_update()
        if polygon.normal.dot(Vector(normal)) < 0:
            polygon.normal_flip()
        polygon.material_index = self.builder._mi(material)


def chamfered_rect(x, y, cut, z):
    return [(x-cut, y, z), (-x+cut, y, z), (-x, y-cut, z), (-x, -y+cut, z),
            (-x+cut, -y, z), (x-cut, -y, z), (x, -y+cut, z), (x, y-cut, z)]


def arch_curve(radius, spring, segments):
    return [(radius * math.cos(math.pi * i / segments),
             spring + radius * math.sin(math.pi * i / segments))
            for i in range(segments + 1)]


ARC_MOULDINGS = (
    # z, exterior half-width, exterior half-depth
    (0, 22.50, 11.00), (.45, 22.50, 11.00), (.63, 22.22, 10.78),
    (1.22, 22.22, 10.78), (1.46, 21.88, 10.44), (2.45, 21.88, 10.44),
    (2.70, 21.40, 10.05), (3.00, 21.40, 10.05), (3.17, 21.12, 9.87),
    (30.55, 21.12, 9.87), (30.72, 21.43, 10.11), (31.03, 21.43, 10.11),
    (31.27, 21.12, 9.87), (36.95, 21.12, 9.87), (37.12, 21.48, 10.15),
    (37.45, 21.48, 10.15), (37.73, 21.14, 9.88), (41.35, 21.14, 9.88),
    (41.56, 21.53, 10.22), (42.78, 21.53, 10.22), (43.05, 22.47, 10.91),
    (43.57, 22.47, 10.91), (43.84, 21.94, 10.62), (44.12, 21.22, 10.13),
    (44.15, 20.35, 9.17), (48.85, 20.35, 9.17), (49.11, 20.92, 9.63),
    (49.66, 20.92, 9.63), (50.00, 20.63, 9.36),
)


def arch_masonry(builder, m, segments):
    main = arch_curve(7.3, 21.7, segments)
    side_segments = 16 if segments == 24 else 6
    side = arch_curve(4.05, 14.65, side_segments)
    levels = {z for z, _, _ in ARC_MOULDINGS}
    levels.update(z for _, z in main[:segments // 2 + 1])
    levels.update(z for _, z in side[:side_segments // 2 + 1])
    # Interpolate the sampled curve so the two intersecting vaults share rings.
    def width(curve, z):
        if z <= curve[0][1]:
            return curve[0][0]
        crest = len(curve) // 2
        for (a, low), (b, high) in zip(curve[:crest], curve[1:crest+1]):
            if z < high - 1e-7:
                return a + (b-a) * (z-low) / (high-low)
        return 0.0

    def ring(z):
        for (low, a, b), (high, c, d) in zip(ARC_MOULDINGS, ARC_MOULDINGS[1:]):
            if low <= z <= high:
                t = (z-low) / (high-low)
                return (z, a+(c-a)*t, b+(d-b)*t, width(main, z), width(side, z))

    def point(row, ix, iy, sx, sy):
        z, hx, hy, cx, cy = row
        return (sx * (hx if ix else cx), sy * (hy if iy else cy), z)

    shell = Surface(builder)
    rings = [ring(z) for z in sorted(levels)]
    for lo, hi in zip(rings, rings[1:]):
        z = (lo[0] + hi[0]) / 2
        outer = m['Frieze'] if 37.73 < z < 41.35 else m['Limestone']
        if z < 3.17 or 41.35 < z < 44.15 or z > 48.85:
            outer = m['Moulding']
        for sx in (-1, 1):
            for sy in (-1, 1):
                def strip(a, b, material, normal):
                    shell.face([point(lo, *a, sx, sy), point(lo, *b, sx, sy),
                                point(hi, *b, sx, sy), point(hi, *a, sx, sy)],
                               material, normal)

                strip((0, 1), (1, 1), outer, (0, sy, 0))
                strip((1, 0), (1, 1), outer, (sx, 0, 0))
                if lo[3] > 0:
                    strip((0, 0), (0, 1), m['Vault'], (-sx, 0, 0))
                if lo[4] > 0:
                    strip((0, 0), (1, 0), m['Vault'], (0, -sy, 0))
    for row, sign in ((rings[0], -1), (rings[-1], 1)):
        for sx in (-1, 1):
            for sy in (-1, 1):
                shell.face([point(row, ix, iy, sx, sy)
                            for ix, iy in ((0, 0), (1, 0), (1, 1), (0, 1))],
                           m['Moulding'], (0, 0, sign))


def arc_portal(builder, m, radius, spring, run, segments):
    # Local elevation faces +Y. The trim follows the same chord edges as the vault.
    bevel_depth = .40 if radius > 5 else .27
    band = 1.18 if radius > 5 else .83
    outlet = 9.87 if radius > 5 else 21.12
    for row in range(2):
        inside = radius + row * band + .024
        outside = radius + (row+1) * band - .015
        inner = arch_curve(inside, spring, segments)
        outer = arch_curve(outside, spring, segments)
        for j in range(segments):
            a, b = Vector(inner[j]), Vector(inner[j+1])
            c, d = Vector(outer[j]), Vector(outer[j+1])
            outline = [a.lerp(b, .012), a.lerp(b, .988),
                       c.lerp(d, .988), c.lerp(d, .012)]
            depth = bevel_depth * (1 if row == 0 else .72)
            mat = m['Limestone'] if (j + 2 * row) % 7 == 2 else m['Moulding']
            # The radial joints are open to the recessed stone face, behind the trim.
            bevel = .025 if row == 0 and j in (segments//2 - 1, segments//2) else 0
            builder.prism(outline, depth, mat, (0, outlet + depth/2 - .08, 0),
                          (math.pi/2, 0, 0), bevel=bevel)
        for sign in (-1, 1):
            base = 3.12
            span = (spring-base) / run
            for j in range(run):
                depth = bevel_depth * (1 if row == 0 else .72)
                builder.box((outside-inside, depth, span-.026),
                            (sign*(inside+outside)/2, outlet+depth/2-.08, base+(j+.5)*span),
                            m['Moulding'])
    for x in (-radius-band, radius+band):
        builder.box((2*band+.38, .57, .47), (x, outlet+.17, spring-.31),
                    m['Moulding'])


def pier_relief(m):
    relief = fp.Builder()
    relief.box((7.85, .31, 10.75), (0, .08, 0), m['Moulding'], bevel=.12)
    relief.box((7.16, .13, 10.04), (0, .25, 0), m['Frieze'])
    relief.box((6.65, .22, 8.94), (0, .36, .08), m['Limestone'])
    for z in (-4.56, 4.72):
        relief.box((7.65, .49, .34), (0, .27, z), m['Moulding'])
    # Layered abstract stonework in place of the original figural sculptures.
    outlines = [
        [(-2.78, -3.35), (-.73, -3.72), (1.40, -2.40), (2.63, -.88),
         (1.53, -.68), (-.32, -1.32), (-2.62, -1.80)],
        [(-2.50, -1.23), (-.58, -.88), (1.12, .27), (2.75, 2.67),
         (1.95, 3.30), (.35, 2.91), (-1.43, 1.72)],
        [(-2.60, .32), (-1.59, .74), (-.42, 2.15), (.12, 3.54),
         (-.81, 3.93), (-2.23, 2.58)],
    ]
    for i, outline in enumerate(outlines):
        relief.prism(outline, .37+.04*i, m['Relief'], (0, .59, 0),
                     (math.pi/2, 0, 0), bevel=.075 if i == 1 else 0)
    for x, z, angle in ((-1.73, -2.43, -.32), (.39, -2.06, -.54),
                        (-.94, .23, -.65), (.28, 1.16, -.64), (1.5, 2.11, -.67),
                        (-1.88, 1.43, -.54), (-1.3, 2.45, -.44)):
        relief.box((.30, .56, 1.31), (x, .64, z), m['Moulding'],
                   rot=(0, angle, 0))
    return relief


def frieze_panel(m):
    panel = fp.Builder()
    panel.box((1.94, .28, 2.87), (0, .09, 0), m['Relief'])
    panel.box((1.60, .13, 2.42), (0, .26, 0), m['Frieze'])
    panel.prism([(-.65, -1.08), (-.13, -.86), (-.46, -.44), (.12, .02),
                 (-.13, .54), (.24, .94), (.61, .64), (.39, .12),
                 (.68, -.46), (.21, -.96)], .25, m['Relief'],
                (0, .34, 0), (math.pi/2, 0, 0))
    return panel


def arc_facades(body, m):
    relief = pier_relief(m)
    side_panel = fp.Builder()
    side_panel.box((3.62, .22, 6.26), (0, .06, 0), m['Moulding'])
    side_panel.box((3.31, .10, 5.94), (0, .16, 0), m['Frieze'])
    side_panel.box((3.13, .09, 5.67), (0, .22, 0), m['Limestone'])
    frieze = frieze_panel(m)
    dentil = fp.Builder().box((.90, .72, .72), (0, .21, -.12), m['Moulding'])
    for face in range(4):
        angle = math.pi * face / 2
        wide = face % 2 == 0
        plane = 9.87 if wide else 21.12

        def place(x, y, z):
            return (x * math.cos(angle) - y * math.sin(angle),
                    x * math.sin(angle) + y * math.cos(angle), z)

        radius, spring, segments = (7.3, 21.7, 24) if wide else (4.05, 14.65, 16)
        portal = fp.Builder()
        arc_portal(portal, m, radius, spring, 5 if wide else 4, segments)
        body.add(portal, rot=(0, 0, angle))
        portal.bm.free()
        for sign in (-1, 1):
            x = sign * (15.10 if wide else 7.66)
            panel = relief if wide else side_panel
            body.add(panel, place(x, plane, 10.0 if wide else 8.97), rot=(0, 0, angle))
            body.box((7.90 if wide else 3.98, .42, 4.40), place(x, plane+.09, 23.9 if wide else 22.5),
                     m['Moulding'], rot=(0, 0, angle))
            body.box((7.22 if wide else 3.44, .13, 3.76), place(x, plane+.34, 23.9 if wide else 22.5),
                     m['Frieze'], rot=(0, 0, angle))
            for i in range(5 if wide else 3):
                dx = (i-(2 if wide else 1)) * (1.27 if wide else .98)
                body.box((.54, .21, 2.84), place(x+dx, plane+.41, 23.9 if wide else 22.5),
                         m['Relief'], rot=(0, -.27*sign, angle))
        for i in range(14 if wide else 6):
            x = (i-(6.5 if wide else 2.5)) * 2.85
            body.add(frieze, place(x, plane+.012, 39.52), rot=(0, 0, angle))
        for i in range(26 if wide else 12):
            x = (i-(12.5 if wide else 5.5)) * 1.61
            body.add(dentil, place(x, plane+.32, 42.24), rot=(0, 0, angle))
        # The attic's broad shield-like plaques sit in a recessed horizontal field.
        count = 10 if wide else 4
        for i in range(count):
            x = (i-(count-1)/2) * (3.96 if wide else 4.20)
            y = 9.17 if wide else 20.35
            body.box((3.71, .27, 3.57), place(x, y+.08, 46.58),
                     m['Moulding'], rot=(0, 0, angle))
            body.box((3.19, .15, 3.03), place(x, y+.263, 46.58),
                     m['Frieze'], rot=(0, 0, angle))
            body.box((2.56, .13, 2.42), place(x, y+.36, 46.58),
                     m['Relief'], rot=(0, 0, angle))
    for template in (dentil, frieze, relief, side_panel):
        template.bm.free()


def vault_coffers(body, m):
    curve = arch_curve(7.3, 21.7, 24)
    surface = Surface(body)
    for a, b in zip(curve, curve[1:]):
        a, b = Vector(a), Vector(b)
        middle = a.lerp(b, .5)
        inward = (Vector((0, 21.7)) - middle).normalized()
        normal = (inward.x, 0, inward.y)
        for y in (-7.76, -3.88, 0, 3.88, 7.76):
            # A shallow raised rim and a darker inset in each rectangular vault bay.
            def corners(u0, u1, width, offset):
                p = a.lerp(b, u0) + inward*offset
                q = a.lerp(b, u1) + inward*offset
                return [(p.x, y-width, p.y), (q.x, y-width, q.y),
                        (q.x, y+width, q.y), (p.x, y+width, p.y)]

            outside = corners(.10, .90, 1.68, -.018)
            inside = corners(.23, .77, 1.43, .033)
            for j in range(4):
                k = (j+1) % 4
                surface.face([outside[j], outside[k], inside[k], inside[j]],
                             m['Moulding'], normal)
            surface.face(inside, m['Coffer'], normal)


def arc_triomphe():
    fp.reset()
    m = palette([
        ('Limestone', '#c5b597', .83), ('Moulding', '#d1c0a0', .75),
        ('Frieze', '#a9987c', .87), ('Relief', '#b7a58b', .82),
        ('Vault', '#aa957a', .89), ('Coffer', '#907b62', .86),
    ])
    body, lod = fp.Builder(), fp.Builder()
    arch_masonry(body, m, 24)
    arc_facades(body, m)
    vault_coffers(body, m)
    root = fp.node('Body', body)
    arch_masonry(lod, m, 8)
    fp.node('LOD1', lod, parent=root)
    # The three upper colliders span the two pier heads and the attic.
    fp.collision_box(1, (13.6, 19.7, 10.3), (-14.3, 0, 23.85), root)
    fp.collision_box(2, (13.6, 19.7, 10.3), (14.3, 0, 23.85), root)
    fp.collision_box(3, (40.6, 18.3, 21.0), (0, 0, 39.5), root)
    # Four separate feet keep the transverse barrel vault open at ground level.
    for index, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)), 4):
        fp.collision_box(index, (13.6, 5.7, 18.7), (sx*14.3, sy*7.0, 9.35), root)
    fp.finish('arc_triomphe')


def flat_bar(builder, start, end, width, depth, axis, material):
    """Rectangular metal or timber member with its depth along the given normal."""
    a, b = Vector(start), Vector(end)
    direction = (b-a).normalized()
    side = direction.cross(Vector(axis)).normalized()
    up = side.cross(direction)
    u, v = side * (width/2), up * (depth/2)
    builder.skin([[p-u-v, p+u-v, p+u+v, p-u+v] for p in (a, b)],
                 material, smooth=False)


def pyramid_shell(builder, m, divisions):
    base, height = 17.36, 21.90
    sole, apex = .17, Vector((0, 0, height))
    corners = [Vector(point) for point in ((base, base, sole), (-base, base, sole),
                                          (-base, -base, sole), (base, -base, sole))]
    glazing = Surface(builder)
    for k, a in enumerate(corners):
        b = corners[(k+1) % 4]
        normal = (b-a).cross(apex-a).normalized()

        def point(i, j):
            return apex + (a-apex)*(i/divisions) + (b-apex)*(j/divisions)

        for i in range(divisions):
            for j in range(divisions-i):
                pane = 'Glass'
                # Sparse tint changes reflect the replacement panes of a large glazed roof.
                if (37*i+17*j+13*k) % 61 < 5:
                    pane = 'GlassPale'
                elif (19*i+29*j+17*k) % 59 < 7:
                    pane = 'GlassCool'
                points = [point(i, j), point(i+1, j)]
                if i+j+2 <= divisions:
                    points.append(point(i+1, j+1))
                points.append(point(i, j+1))
                glazing.face(points, m[pane], normal)

        for i in range(1, divisions):
            for offset, start, end in ((.013, point(i, 0), point(i, divisions-i)),
                                       (.025, point(0, i), point(divisions-i, i))):
                flat_bar(builder, start+normal*offset, end+normal*offset,
                         .054, .074, normal, m['Mullion'])
        builder.beam(a, apex, .068, m['Hip'], segments=5)
        flat_bar(builder, a, b, .18, .20, normal, m['Hip'])

    builder.skin([chamfered_rect(w, w, .18, z)
                  for z, w in ((0, 17.50), (.11, 17.50), (.20, 17.32))],
                 m['Foundation'], smooth=False)
    builder.skin([chamfered_rect(w, w, w*.5, z)
                  for z, w in ((21.63, .23), (21.90, .088), (22., .025))],
                 m['Hip'], smooth=False)


def glass_pyramid():
    fp.reset()
    m = palette([
        ('Glass', '#92aeb4', .22, .12, 0, .72),
        ('GlassPale', '#a9bdc0', .24, .12, 0, .72),
        ('GlassCool', '#7a9ba3', .22, .14, 0, .74),
        ('Mullion', '#8c9695', .37, .63),
        ('Hip', '#596e74', .31, .68), ('Foundation', '#b7b3a9', .79),
    ])
    body, lod = fp.Builder(), fp.Builder()
    pyramid_shell(body, m, 18)
    pyramid_shell(lod, m, 2)
    root = fp.node('Body', body)
    fp.node('LOD1', lod, parent=root)
    fp.collision_box(1, (23.8, 23.8, 6.90), (0, 0, 3.45), root)
    fp.finish('glass_pyramid')


def chalet_window(m, width, height, shutters):
    window = fp.Builder()
    surface = Surface(window)
    w, h = width/2, height/2

    def plate(points, material, depth=.026):
        surface.face([(x, depth, z) for x, z in points], material, (0, 1, 0))

    xs = (-w+.065, -.032, .032, w-.065)
    zs = (-h+.065, .06*height-.034, .06*height+.034, h-.065)
    outer = [(-w, -h), (w, -h), (w, h), (-w, h)]
    inner = [(xs[0], zs[0]), (xs[-1], zs[0]), (xs[-1], zs[-1]), (xs[0], zs[-1])]
    for i in range(4):
        j = (i+1) % 4
        plate((outer[i], outer[j], inner[j], inner[i]), m['Frame'])
    for i in range(3):
        for j in range(3):
            mat = m['Frame'] if i == 1 or j == 1 else m['Glass']
            plate(((xs[i], zs[j]), (xs[i+1], zs[j]),
                   (xs[i+1], zs[j+1]), (xs[i], zs[j+1])), mat)
    if shutters:
        for sign in (-1, 1):
            x = sign * (w+.22)
            plate(((x-.18, -h), (x+.18, -h), (x+.18, h), (x-.18, h)), m['Shutter'])
            plate(((x-.16, -.36*h), (x+.16, -.36*h), (x+.16, -.22*h), (x-.16, -.22*h)),
                  m['Frame'], .032)
    if shutters or height < 1.0:
        window.box((width+.21, .19, .095), (0, .035, -h-.052), m['Frame'])
    return window


def chalet():
    fp.reset()
    m = palette([
        ('Stone', '#aa9b86', .90), ('StoneDark', '#8e8271', .91),
        ('Larch', '#77503a', .80), ('Frame', '#4d3428', .75),
        ('EndGrain', '#9a6b47', .83), ('Shutter', '#485c4d', .75),
        ('Glass', '#729097', .27, .18),
        ('Slate', '#454740', .84), ('SlateEdge', '#52554d', .88),
    ])
    body = fp.Builder()
    stone = (8.62, 9.78, 2.35)
    body.box(stone, (0, 0, stone[2]/2), m['Stone'], bevel=.045)
    body.box((8.79, 9.91, .20), (0, 0, 2.30), m['StoneDark'])
    gable = [(-4.26, 2.34), (4.26, 2.34), (4.26, 6.94), (0, 8.87), (-4.26, 6.94)]
    body.prism(gable, 9.68, m['Larch'], rot=(math.pi/2, 0, 0))
    roof = [(-5.50, 6.35), (0, 8.84), (5.50, 6.35),
            (5.50, 6.59), (0, 9.00), (-5.50, 6.59)]
    body.prism(roof, 13.0, m['Slate'], rot=(math.pi/2, 0, 0))
    cladding = Surface(body)
    for sign in (-1, 1):
        for run in range(1, 8):
            x = run * .71
            def course(dx, y, lift):
                return (sign*(x+dx), y, 9.0-(x+dx)*2.41/5.5+lift)

            for a, b, low, high in ((-.035, 0, 0, .041), (0, .031, .041, 0)):
                cladding.face((course(a, -6.46, low), course(a, 6.46, low),
                               course(b, 6.46, high), course(b, -6.46, high)),
                              m['SlateEdge'], (0, 0, 1))
        body.box((.16, 12.98, .18), (sign*5.40, 0, 6.43), m['Frame'])
        for z in (2.57, 3.16, 3.77, 5.80, 6.39):
            x = sign*4.278
            cladding.face(((x, -4.84, z), (x, 4.84, z),
                           (x, 4.84, z+.045), (x, -4.84, z+.045)),
                          m['EndGrain'], (sign, 0, 0))
        for y in (-3.60, 0, 3.60):
            x = sign*4.326
            cladding.face(((x, y-.24, 1.53), (x, y+.24, 1.53),
                           (x, y+.20, 1.60), (x, y-.22, 1.62)),
                          m['StoneDark'], (sign, 0, 0))
    body.box((.19, 12.98, .095), (0, 0, 8.95), m['SlateEdge'], bevel=.035)
    body.box((.82, .91, 1.43), (2.49, -2.63, 8.15), m['Stone'], bevel=.040)
    body.box((1.00, 1.06, .11), (2.49, -2.63, 8.86), m['StoneDark'])

    lower = chalet_window(m, 1.20, .92, False)
    upper = chalet_window(m, 1.08, 1.28, True)
    balcony_door = chalet_window(m, .94, 1.57, False)
    loft = chalet_window(m, .74, .64, False)
    for sign in (-1, 1):
        angle = 0 if sign == 1 else math.pi
        for x in (-2.58, 2.58):
            body.add(lower, (x, sign*4.89, 1.38), rot=(0, 0, angle))
            body.add(balcony_door if sign == 1 else upper, (x, sign*4.84, 5.20 if sign == 1 else 5.29),
                     rot=(0, 0, angle))
        body.add(loft, (0, sign*4.84, 7.36), rot=(0, 0, angle))
        body.box((8.49, .16, .19), (0, sign*4.867, 6.62), m['Frame'])
        for x in (-1.45, 1.45):
            body.box((.13, .14, 1.40), (x, sign*4.87, 7.33), m['EndGrain'])
        for y in (-2.22, 2.22):
            body.add(upper, (sign*4.26, y, 4.84), rot=(0, 0, -sign*math.pi/2))
    for template in (lower, upper, balcony_door, loft):
        template.bm.free()

    body.box((1.39, .17, 2.02), (0, 4.92, 1.02), m['Frame'])
    body.box((1.14, .07, 1.84), (0, 5.008, 1.01), m['Shutter'])
    body.box((1.48, .48, .16), (0, 5.06, .08), m['StoneDark'])
    body.box((8.82, 1.55, .20), (0, 5.45, 4.29), m['Frame'])
    body.box((8.85, .18, .52), (0, 6.17, 4.75), m['Larch'])
    body.box((8.89, .23, .105), (0, 6.17, 5.29), m['EndGrain'])
    for i in range(13):
        x = (i-6)*.715
        body.box((.084, .15, .96), (x, 6.15, 4.78), m['Frame'])
    for sign in (-1, 1):
        x = sign * 4.34
        for z, width, thick in ((4.75, .18, .52), (5.29, .23, .105)):
            body.box((width, 1.23, thick), (x, 5.45, z), m['Larch'])
        for x in (sign*2.01, sign*3.88):
            flat_bar(body, (x, 4.78, 3.32), (x, 5.98, 4.27),
                     .19, .19, (1, 0, 0), m['Frame'])
    fp.node('Body', body)
    fp.finish('chalet')


def cable_pylon():
    fp.reset()
    m = palette([
        ('Concrete', '#a49e91', .88), ('Galvanized', '#88918c', .54, .67),
        ('Braces', '#727f7c', .60, .55), ('DarkSteel', '#495857', .48, .53),
        ('Sheave', '#555f60', .54, .66), ('Hub', '#899695', .39, .72),
        ('ServiceRail', '#a88a48', .64, .36),
    ])
    body = fp.Builder()
    heights = (1.04, 6.45, 11.99, 17.90, 23.80, 29.65, 34.43)
    signs = ((1, 1), (-1, 1), (-1, -1), (1, -1))

    def corner(index, z):
        sx, sy = signs[index]
        half = 4.16 + (1.18-4.16)*(z-heights[0])/(heights[-1]-heights[0])
        return Vector((half*sx, half*sy, z))

    footing = fp.Builder().skin([chamfered_rect(.84, .84, .10, 0),
                                 chamfered_rect(.73, .73, .09, 1.15)],
                                m['Concrete'], smooth=False)
    for i, (sx, sy) in enumerate(signs):
        body.add(footing, (4.16*sx, 4.16*sy, 0))
        flat_bar(body, corner(i, heights[0]), corner(i, heights[-1]),
                 .35, .30, (sx, sy, 0), m['Galvanized'])
        j = (i+1) % 4
        normal = (sx+signs[j][0], sy+signs[j][1], 0)
        for level, (low, high) in enumerate(zip(heights, heights[1:])):
            first, second = (i, j) if level % 2 == 0 else (j, i)
            flat_bar(body, corner(first, low), corner(second, high),
                     .171, .145, normal, m['Braces'])
            flat_bar(body, corner(i, high), corner(j, high),
                     .187, .153, normal, m['Galvanized'])
    footing.bm.free()

    body.box((3.15, 3.04, .16), (0, 0, 34.46), m['DarkSteel'])
    body.box((9.27, .73, .53), (0, 0, 37.08), m['Galvanized'])
    for sign in (-1, 1):
        x = sign*4.15
        flat_bar(body, (sign*1.14, 0, 34.43), (x, 0, 37.0),
                 .35, .32, (0, 1, 0), m['Galvanized'])
        body.box((.47, 2.77, .57), (x, 0, 37.46), m['DarkSteel'])
        for dx in (-.31, .31):
            body.box((.15, 6.47, .80), (x+dx, 0, 38.72), m['Galvanized'])
            bay = 1 if dx*sign > 0 else -1
            flat_bar(body, (x+dx, bay*.96, 37.54), (x+dx, bay*2.55, 38.53),
                     .19, .20, (1, 0, 0), m['Braces'])
        body.box((.81, 2.20, 1.15), (x, 0, 38.08), m['Galvanized'])

    wheels = fp.Builder()
    for y in (-2.27, 0, 2.27):
        wheels.cylinder(.72, .23, (0, y, 39.28), m['Sheave'],
                        rot=(0, math.pi/2, 0), segments=8)
        wheels.cylinder(.26, .80, (0, y, 39.28), m['Hub'],
                        rot=(0, math.pi/2, 0), segments=4)
    for x in (-4.15, 4.15):
        body.add(wheels, (x, 0, 0))
    wheels.bm.free()
    for z in (31.02, 31.71, 32.40, 33.09, 33.78, 34.47):
        body.box((.61, .09, .065), (0, 1.37+(34.43-z)*.09, z), m['ServiceRail'])
    for x in (-.30, .30):
        flat_bar(body, (x, 1.81, 29.65), (x, 1.32, 35.04), .075, .075,
                 (1, 0, 0), m['ServiceRail'])
    # Angle brackets tie the ladder into the front lattice chords.
    for z in (29.65, 34.43):
        y = corner(0, z).y
        body.box((2*y+.06, .17, .10), (0, y+.13, z), m['Braces'])
    root = fp.node('Body', body)
    fp.collision_box(1, (2.9, 2.9, 37.3), (0, 0, 18.65), root)
    fp.finish('cable_pylon')


def gondola_shell(builder, m):
    profiles = [
        # z, half-width, half-length, corner chamfer
        (-2.00, 1.46, 1.95, .36),
        (-1.87, 1.63, 2.11, .39),
        (-1.43, 1.74, 2.24, .43),
        (-.96, 1.75, 2.25, .46),
        (.35, 1.68, 2.16, .43),
        (.58, 1.63, 2.01, .43),
        (.73, 1.46, 1.82, .41),
    ]
    rings = [chamfered_rect(x, y, cut, z) for z, x, y, cut in profiles]
    shell = Surface(builder)
    lower, upper = [], []
    for edge in range(8):
        following = (edge+1) % 8
        if edge in (0, 4):
            stops = (0, .025, .484, .516, .975, 1)
        elif edge in (2, 6):
            stops = (0, .021, .305, .326, .674, .695, .979, 1)
        else:
            stops = (0, .11, .89, 1)
        rows = []
        for ring in rings:
            a, b = Vector(ring[edge]), Vector(ring[following])
            rows.append([a.lerp(b, t) for t in stops])
        lower.extend(rows[0][:-1])
        upper.extend(rows[-1][:-1])
        mid = (rows[2][0]+rows[2][-1])/2
        normal = (mid.x, mid.y, 0)
        for band, (lo, hi) in enumerate(zip(rows, rows[1:])):
            for j in range(len(stops)-1):
                material = ('Undertray', 'CherryRed', 'CherryRed',
                            'WindowPost', 'CherryDark', 'Roof')[band]
                if band == 3 and j % 2:
                    material = 'Glass' if edge % 2 == 0 else 'GlassCorner'
                if band == 2 and edge in (0, 4) and j == 2:
                    material = 'DoorGasket'
                shell.face((lo[j], lo[j+1], hi[j+1], hi[j]), m[material], normal)
    shell.face(lower, m['Undertray'], (0, 0, -1))
    shell.face(upper, m['Roof'], (0, 0, 1))


def cable_cabin():
    fp.reset()
    m = palette([
        ('CherryRed', '#b5272c', .38, .24),
        ('CherryDark', '#92262b', .39, .23),
        ('Glass', '#3c6069', .23, .25),
        ('GlassCorner', '#466974', .25, .22),
        ('WindowPost', '#343a39', .43, .28),
        ('DoorGasket', '#49272b', .55, .14),
        ('Undertray', '#4f5150', .64, .46),
        ('Roof', '#a9aa9f', .59, .44), ('Hanger', '#666f6c', .44, .58),
    ])
    body = fp.Builder()
    gondola_shell(body, m)
    for sign in (-1, 1):
        body.box((.92, .16, .086), (0, sign*2.135, -1.78), m['Undertray'])
        body.box((.21, .07, .081), (sign*.25, 2.272, -1.16), m['WindowPost'])
    body.box((.66, 1.52, .21), (0, -.27, .80), m['Hanger'], bevel=.033)
    # The head of the hanger is parallel to travel, with the link bolted to the roof spine.
    hanger = [(-.79, .87), (-.41, .87), (-.19, 1.21), (.27, 1.55),
              (.69, 1.58), (.76, 1.85), (.19, 1.87), (-.38, 1.55)]
    body.prism(hanger, .27, m['Hanger'], rot=(math.pi/2, 0, math.pi/2), bevel=.028)
    body.box((.34, 1.24, .18), (0, .41, 1.91), m['Undertray'], bevel=.032)
    for y in (.21, .71):
        body.cylinder(.092, .42, (0, y, 1.875), m['Roof'],
                      rot=(0, math.pi/2, 0), segments=6)
    fp.node('Body', body)
    fp.finish('cable_cabin')


if __name__ == '__main__':
    arc_triomphe()
    glass_pyramid()
    chalet()
    cable_pylon()
    cable_cabin()

