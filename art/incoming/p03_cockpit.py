"""Single-seat cockpit for Packet Squadron. Dimensions are in metres."""
import math
import os
import sys

from mathutils import Euler, Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


EYE = (0, 0, 0)
STICK_PIVOT = (0, .32, -.667)
THROTTLE_PIVOT = (-.50, .025, -.566)
PANEL_ORIGIN = (0, .706, -.302)
PANEL_TILT = -.13
CONSOLE_TILT = .185
FACE_Y = (math.pi / 2, 0, 0)

# Y, outer half-width, sill height and keel height.
TUB = (
    (-1.10, .49, -.350, -.820), (-1.01, .58, -.345, -.853),
    (-.86, .65, -.337, -.893), (-.64, .71, -.333, -.925),
    (-.32, .74, -.333, -.940), (.05, .75, -.336, -.940),
    (.36, .744, -.340, -.936), (.56, .725, -.347, -.930),
    (.73, .684, -.356, -.912), (.92, .624, -.352, -.875),
    (1.10, .535, -.320, -.821),
)


def local(origin, angle, x, y, z):
    c, s = math.cos(angle), math.sin(angle)
    return (origin[0] + x, origin[1] + c * y - s * z, origin[2] + s * y + c * z)


def clipped(width, height, corner):
    x, y = width / 2, height / 2
    return [(-x + corner, -y), (x - corner, -y), (x, -y + corner),
            (x, y - corner), (x - corner, y), (-x + corner, y),
            (-x, y - corner), (-x, -y + corner)]


def block(b, size, loc, material, edge, angle=0):
    """A chamfered rectangular solid, 60 triangles with eight vertices per ring."""
    w, d, h = size
    rings = []
    for z, inset in ((-h / 2, edge), (-h / 2 + edge, 0),
                     (h / 2 - edge, 0), (h / 2, edge)):
        outline = clipped(w - 2 * inset, d - 2 * inset, edge if inset else 1.5 * edge)
        rings.append([local(loc, angle, x, y, z) for x, y in outline])
    b.skin(rings, material, smooth=False)


def ribbon(b, points, width, depth, across, material, smooth=True):
    """A swept rectangular strip with one continuous edge on either side."""
    path = [Vector(p) for p in points]
    rings = []
    for i, point in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
        u = tangent.cross(Vector(across)).normalized()
        v = u.cross(tangent).normalized()
        rings.append([point + a * width / 2 * u + d * depth / 2 * v
                      for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    b.skin(rings, material, smooth=smooth)


def face(b, vertices, material):
    polygon = b.bm.faces.new([b.bm.verts.new(vertex) for vertex in vertices])
    polygon.material_index = b._mi(material)


def relief(b, rings, material):
    """An exposed cap and side walls, with the open base seated in its mounting surface."""
    b.skin(rings, material, smooth=False, caps=False)
    face(b, rings[-1], material)


def cap(b, place, width, height, bottom, top, chamfer, material):
    rings = []
    for y, inset in ((bottom, 0), (top, chamfer)):
        w, h = width - 2 * inset, height - 2 * inset
        outline = clipped(w, h, chamfer) if chamfer else [(-w / 2, -h / 2), (w / 2, -h / 2),
                                                          (w / 2, h / 2), (-w / 2, h / 2)]
        rings.append([place(x, z, y) for x, z in outline])
    relief(b, rings, material)


def graphic(b, vertices, material):
    """A face with its normal toward the pilot, independent of the source winding."""
    a, v, w = (Vector(p) for p in vertices[:3])
    if (v - a).cross(w - a).y > 0:
        vertices = list(reversed(vertices))
    face(b, vertices, material)


def line(b, place, a, end, width, material):
    dx, dz = end[0] - a[0], end[1] - a[1]
    scale = width / (2 * math.hypot(dx, dz))
    n = (-dz * scale, dx * scale)
    graphic(b, [place(p[0] + s * n[0], p[1] + s * n[1])
                for p, s in ((a, -1), (end, -1), (end, 1), (a, 1))], material)


def arc(b, place, center, radius, start, end, steps, width, material):
    pairs = []
    for i in range(steps + 1):
        a = start + (end - start) * i / steps
        pairs.append([place(center[0] + r * math.cos(a), center[1] + r * math.sin(a))
                      for r in (radius - width / 2, radius + width / 2)])
    for (a, v), (w, x) in zip(pairs, pairs[1:]):
        graphic(b, [a, v, x, w], material)


def fastener(b, point, normal, radius, m):
    base = Vector(point)
    normal = Vector(normal).normalized()
    rotation = Vector((0, 0, 1)).rotation_difference(normal)
    rings = [[base + rotation @ Vector((r * math.cos(a), r * math.sin(a), height))
              for a in (math.tau * i / 6 for i in range(6))]
             for r, height in ((radius, -.0017), (radius * .82, .0016))]
    relief(b, rings, m['steel'])
    face(b, [base + rotation @ Vector((radius * x, radius * y, .00172))
             for x, y in ((-.61, -.14), (.61, -.14), (.61, .14), (-.61, .14))], m['grip'])


def arch_point(a, radial=0, forward=0):
    return ((.684 + radial) * math.cos(a), .526 - .068 * math.sin(a) + forward,
            -.377 + (.798 + radial) * math.sin(a))


def build_frame(m):
    frame = fp.Builder()
    rings = []
    for y, w, sill, keel in TUB:
        outer = [(w - .033, sill), (w, sill - .051), (.965 * w, sill - .215),
                 (.845 * w, keel + .112), (.58 * w, keel + .022), (0, keel)]
        inner = [(.55 * w, keel + .054), (.80 * w, keel + .140),
                 (.907 * w, sill - .216), (w - .074, sill - .057), (w - .072, sill - .009)]
        outline = outer + [(-x, z) for x, z in reversed(outer[:-1])]
        outline += [(-x, z) for x, z in reversed(inner)] + [(0, keel + .038)] + inner
        rings.append([(x, y, z) for x, z in outline])
    frame.skin(rings, m['alloy'])

    side = fp.Builder()
    rail = [(w - .039, y, z - .007) for y, w, z, _ in TUB]
    seal = [(w - .068, y, z + .001) for y, w, z, _ in TUB]
    ribbon(side, rail, .061, .042, (0, 0, 1), m['structure'])
    ribbon(side, seal, .022, .018, (0, 0, 1), m['grip'])
    for y, w, z, _ in TUB[1:-1]:
        fastener(side, (w - .033, y, z + .013), (0, 0, 1), .0048, m)
    for y, w, z in ((-.75, .680, -.353), (-.35, .735, -.354),
                    (.08, .746, -.358), (.55, .724, -.368), (.82, .655, -.374)):
        latch = fp.Builder()
        block(latch, (.041, .118, .039), (w - .068, y, z - .019), m['structure'], .005)
        cap(latch, lambda u, v, h: (w - .073 + u, y + v, z + h),
            .027, .073, -.001, .016, .003, m['alloy'])
        fastener(latch, (w - .073, y - .024, z + .016), (0, 0, 1), .0041, m)
        fastener(latch, (w - .073, y + .024, z + .016), (0, 0, 1), .0041, m)
        side.add(latch)
    frame.add(side)
    frame.add(side, scale=(-1, 1, 1))

    section = ((-.037, -.030), (-.029, -.042), (.026, -.042), (.036, -.030),
               (.036, .031), (.027, .041), (-.029, .041), (-.037, .029))
    angles = [math.pi * i / 36 for i in range(37)]
    frame.skin([[arch_point(a, r, y) for r, y in section] for a in angles], m['alloy'])
    frame.skin([[arch_point(a, r, y) for r, y in ((-.0375, -.028), (-.046, -.016), (-.0375, .021))]
                for a in reversed(angles)], m['grip'], caps=False, closed=False)
    frame.skin([[arch_point(a, r, -.0425) for r in (.020, .025)] for a in angles],
               m['steel'], caps=False, closed=False)
    for i in range(1, 24):
        a = math.pi * i / 24
        fastener(frame, arch_point(a, .005, -.042), (0, -1, 0), .0048, m)
    for a in (math.radians(43), math.radians(137)):
        x, y, z = arch_point(a, -.030, -.052)
        hardware = fp.Builder()
        block(hardware, (.116, .033, .061), (0, 0, 0), m['structure'], .005)
        block(hardware, (.091, .012, .039), (0, -.017, 0), m['alloy'], .003)
        for u in (-.047, .047):
            fastener(hardware, (u, -.0165, 0), (0, -1, 0), .0041, m)
        roll = math.atan2(.798 * math.cos(a), .684 * math.sin(a))
        frame.add(hardware, offset=(x, y, z), rot=(0, roll, 0))
    for sign in (-1, 1):
        block(frame, (.084, .112, .224), (sign * .671, .521, -.433), m['structure'], .012)
        for z in (-.482, -.427, -.372):
            fastener(frame, (sign * .652, .465, z), (0, -1, 0), .0055, m)
    return frame


def build_windscreen(m):
    # Order the open skin from the nose aft so the outer normals face out.
    stations = ((1.095, .524, -.312, .248, .000), (1.034, .560, -.333, .375, .016),
                (.957, .600, -.351, .513, .032), (.854, .637, -.357, .652, .047),
                (.725, .664, -.355, .741, .059), (.625, .674, -.351, .773, .065),
                (.553, .681, -.377, .797, .068))
    rings = [[(w * math.cos(a), y - rake * math.sin(a), z + h * math.sin(a))
              for a in (math.pi * i / 36 for i in range(37))]
             for y, w, z, h, rake in stations]
    return fp.Builder().skin(rings, m['glass'], caps=False, closed=False)


def build_cowl(m):
    cowl = fp.Builder()
    stations = ((.633, .606, -.363, .271), (.658, .618, -.364, .300),
                (.719, .612, -.357, .307), (.827, .591, -.350, .300),
                (.956, .558, -.333, .282), (1.095, .524, -.315, .254))
    sectors = 24
    angles = [math.pi * i / sectors for i in range(sectors + 1)]
    rings = []
    for y, w, z, h in stations:
        crown = [(w * math.cos(a), y, z + h * math.sin(a) ** .78) for a in angles]
        underside = [(x * .99, y, height - .034) for x, y, height in reversed(crown)]
        rings.append(crown + underside)
    # Both end loops are narrow crescent sections. Connect their two edges explicitly.
    cowl.skin(list(reversed(rings)), m['structure'], caps=False)
    for ring in (rings[0], rings[-1]):
        for i in range(sectors):
            ends = [ring[i], ring[i + 1], ring[-i - 2], ring[-i - 1]]
            if ring is rings[-1]:
                ends.reverse()
            face(cowl, ends, m['structure'])
    ribbon(cowl, rings[0][:sectors + 1], .025, .044, (0, 1, 0), m['grip'])
    for x in (-.47, -.36, -.25, -.14, .14, .25, .36, .47):
        h = -.364 + .300 * (1 - (x / .618) ** 2) ** .39
        fastener(cowl, (x, .658, h), (0, 0, 1), .0047, m)
    return cowl


def panel_point(x, y, z):
    return local(PANEL_ORIGIN, PANEL_TILT, x, y, z)


def panel_box(b, size, x, y, z, material, edge):
    # Its thickness is the local Y dimension, so the bevel rings follow the display surface.
    w, d, h = size
    block(b, (w, h, d), panel_point(x, y, z), material, edge, math.pi / 2 + PANEL_TILT)


def frame_display(b, x, z, w, h, edge, m):
    rings = []
    profiles = ((w + .064, h + .064, -.011), (w + .060, h + .060, -.043),
                (w + .048, h + .048, -.050), (w - .005, h - .005, -.050),
                (w - .006, h - .006, -.039), (w - .006, h - .006, -.026))
    for width, height, y in profiles:
        rings.append([panel_point(x + u, y, z + v) for u, v in clipped(width, height, edge)])
    b.skin(rings, m['grip'], smooth=False, caps=False)


def key(b, x, z, width, height, lit, m, *, mounting_y=-.050):
    place = lambda u, v, y: panel_point(x + u, y, z + v)
    cap(b, place, width, height, mounting_y + .0008, mounting_y - .007, .0018, m[lit])
    if lit == 'steel':
        graphic(b, [place(u, v, mounting_y - .00715) for u, v in ((-.0032, -.0015), (.0032, -.0015),
                                                                 (.0032, .0015), (-.0032, .0015))],
                m['instrument'])


def build_screen(panel, name, x, z, width, height, columns, m):
    frame_display(panel, x, z, width, height, .0055, m)
    for side in (-1, 1):
        for j in range(columns):
            u = x + width * .82 * (j / (columns - 1) - .5)
            key(panel, u, z + side * (height / 2 + .0155), .017, .016, 'steel', m)
        for j in range(5):
            v = z + height * .79 * (j / 4 - .5)
            key(panel, x + side * (width / 2 + .0155), v, .013, .019, 'steel', m)
        key(panel, x + side * (width / 2 + .017), z - height / 2 - .016,
            .008, .008, 'green' if side == 1 else 'structure', m)

    p = panel_point(x, -.046, z)
    screen = fp.Builder().screen(width, height, p, m['instrument'], rot=(PANEL_TILT, 0, 0))
    sym = fp.Builder()
    place = lambda u, v: panel_point(x + u, -.0467, z + v)
    blue, dim = m['blue'], m['alloy']
    if name == 'Screen_Radar':
        center = (0, -.087)
        for radius, color in ((.042, dim), (.082, dim), (.123, blue)):
            arc(sym, place, center, radius, math.radians(18), math.radians(162), 28, .00135, color)
        for a in (35, 65, 90, 115, 145):
            angle = math.radians(a)
            u, v = math.cos(angle), math.sin(angle)
            line(sym, place, (u * .022, center[1] + v * .022),
                 (u * .121, center[1] + v * .121), .00085, dim)
        for u, v in ((-.056, -.018), (.043, -.038), (0, .037), (.078, -.010), (0, -.087)):
            graphic(sym, [place(u, v + .0035), place(u + .0035, v),
                          place(u, v - .0035), place(u - .0035, v)], blue)
    elif name == 'Screen_Left':
        for u, v, w, color in ((-.030, .050, .068, dim), (-.042, .026, .044, blue),
                               (.042, .026, .046, dim), (.055, .050, .020, blue)):
            line(sym, place, (u - w / 2, v), (u + w / 2, v), .010, color)
        arc(sym, place, (0, -.070), .054, .32, math.pi - .32, 18, .0018, blue)
        graphic(sym, [place(-.010, -.071), place(.010, -.071), place(0, -.056)], blue)
    else:
        terrain = lambda u, v: panel_point(x + u, -.0464, z + v)
        graphic(sym, [terrain(-.070, -.067), terrain(-.016, -.011), terrain(.070, .020),
                      terrain(.070, -.036), terrain(.021, -.060)], dim)
        graphic(sym, [terrain(-.059, .055), terrain(.070, .052), terrain(.037, .024)], m['structure'])
        line(sym, place, (-.069, -.064), (.068, .041), .0015, blue)
        for u, v in ((-.054, .058), (.054, -.060)):
            line(sym, place, (u - .010, v), (u + .010, v), .0017, blue)
            line(sym, place, (u, v - .005), (u, v - .00085), .0012, blue)
            line(sym, place, (u, v + .00085), (u, v + .005), .0012, blue)
    return name, screen, p, sym


def dial(b, x, z, phase, m):
    r = .040
    n = 20
    ring = []
    for radius, y in ((r, -.026), (r, -.053), (r - .004, -.059),
                      (r - .008, -.059), (r - .010, -.050)):
        ring.append([panel_point(x + radius * math.cos(a), y, z + radius * math.sin(a))
                     for a in (math.tau * i / n for i in range(n))])
    b.skin(ring, m['grip'], caps=False)
    normal_rot = (math.pi / 2 + PANEL_TILT, 0, 0)
    b.cylinder(.031, .008, panel_point(x, -.0485, z), m['instrument'], normal_rot, segments=20)
    place = lambda u, v: panel_point(x + u, -.0528, z + v)
    for i in range(19):
        a = math.radians(-37 + 14 * i)
        c, s = math.cos(a), math.sin(a)
        inner = .0205 if i % 3 == 0 else .025
        line(b, place, (inner * c, inner * s), (.028 * c, .028 * s),
             .00145 if i % 3 == 0 else .0009, m['steel'])
    a = math.radians(phase)
    u, v = math.cos(a), math.sin(a)
    graphic(b, [place(-.007 * u, -.007 * v), place(-.002 * v, .002 * u),
                place(.024 * u, .024 * v), place(.002 * v, -.002 * u)], m['steel'])
    b.cylinder(.0045, .004, panel_point(x, -.054, z), m['alloy'], normal_rot, segments=10)


def knob(b, loc, rot, radius, m, material='alloy'):
    rotation = Euler(rot).to_matrix()
    base = Vector(loc)
    profile = ((radius, -.004), (radius, .001), (radius * .83, .013), (radius * .67, .017))
    relief(b, [[base + rotation @ Vector((r * math.cos(a), r * math.sin(a), z))
                for a in (math.tau * i / 8 for i in range(8))] for r, z in profile], m[material])
    face(b, [base + rotation @ Vector((radius * x, y, .01715))
             for x, y in ((.16, -.0011), (.54, -.0011), (.54, .0011), (.16, .0011))], m['steel'])


def build_panel(m):
    panel = fp.Builder()
    outline = [(-.576, -.274), (.576, -.274), (.579, -.077), (.552, .028),
               (.500, .123), (.419, .174), (.333, .190), (-.333, .190),
               (-.419, .174), (-.500, .123), (-.552, .028), (-.579, -.077)]
    panel.skin([[panel_point(x * scale, y, z * scale) for x, z in outline]
                for scale, y in ((.98, -.014), (1, -.003), (1, .117), (.94, .140))],
               m['instrument'], smooth=False)
    panel_box(panel, (.837, .029, .093), 0, -.014, -.209, m['structure'], .008)
    screens = [build_screen(panel, 'Screen_Radar', 0, .033, .292, .222, 7, m),
               build_screen(panel, 'Screen_Left', -.294, -.001, .170, .183, 5, m),
               build_screen(panel, 'Screen_Right', .294, -.001, .170, .183, 5, m)]
    panel_normal = (0, -math.cos(PANEL_TILT), -math.sin(PANEL_TILT))
    normal_rot = (math.pi / 2 + PANEL_TILT, 0, 0)
    for sign in (-1, 1):
        x = sign * .468
        panel_box(panel, (.105, .026, .291), x, -.016, -.057, m['structure'], .008)
        dial(panel, x, .023, 57, m)
        dial(panel, x, -.077, 229, m)
        for i in (-1, 1):
            key(panel, x + i * .019, -.156, .014, .013,
                'green' if i == sign else 'steel', m, mounting_y=-.029)
        for u in (-.041, .041):
            for v in (-.184, .072):
                fastener(panel, panel_point(x + u, -.029, v), panel_normal, .0045, m)
        for u, v in ((.533, -.034), (.552, -.126), (.544, -.227),
                     (.461, -.239), (.403, .145), (.200, .173)):
            fastener(panel, panel_point(sign * u, -.014, v), panel_normal, .0046, m)
        for x_pos in (.098, .14, .312, .356):
            fastener(panel, panel_point(sign * x_pos, -.0285, -.244), panel_normal, .0042, m)
    for x in (-.278, -.239, -.200):
        for z in (-.194, -.227):
            key(panel, x, z, .018, .015, 'steel', m, mounting_y=-.0285)
    for x in (-.156, .153, .213, .273):
        knob(panel, panel_point(x, -.026, -.202), normal_rot, .014, m)
    panel_box(panel, (.032, .027, .049), -.329, -.037, -.211, m['red'], .004)
    panel_box(panel, (.043, .027, .037), .344, -.038, -.212, m['grip'], .004)
    return panel, screens


def build_hud(m):
    base, glass, marks = fp.Builder(), fp.Builder(), fp.Builder()
    block(base, (.273, .159, .050), (0, .736, -.038), m['grip'], .013)
    block(base, (.199, .109, .022), (0, .724, -.014), m['structure'], .006)
    block(base, (.133, .051, .008), (0, .736, -.002), m['instrument'], .002)
    for sign in (-1, 1):
        x = .138 * sign
        block(base, (.037, .116, .055), (x, .721, -.034), m['alloy'], .005)
        outline = [(.104, -.033), (.147, -.032), (.164, .152), (.149, .165),
                   (.139, .123), (.121, .014)]
        base.skin([[(sign * u, .718 + .125 * z + d, z) for u, z in outline]
                   for d in (-.011, .012)], m['structure'], smooth=False)
        for y in (.678, .763):
            fastener(base, (x, y, -.0065), (0, 0, 1), .005, m)
    outline = [(-.109, .002), (.109, .002), (.137, .034), (.158, .177),
               (.149, .196), (.107, .242), (.090, .246), (-.090, .246),
               (-.107, .242), (-.149, .196), (-.158, .177), (-.137, .034)]
    graphic(glass, [(x, .718 + .125 * z, z) for x, z in outline], m['glass'])
    place = lambda x, z: (x, .7173 + .125 * z, z)
    green = m['green']
    arc(marks, place, (0, .078), .099, math.radians(68), math.radians(112), 16, .0014, green)
    for i in range(-3, 4):
        x = .011 * i
        z = .078 + math.sqrt(.099 ** 2 - x ** 2)
        line(marks, place, (x, z), (x, z - (.007 if i == 0 else .004)), .00125, green)
    for sign in (-1, 1):
        line(marks, place, (sign * .095, .066), (sign * .112, .066), .0032, green)
        line(marks, place, (sign * .100, .058), (sign * .112, .058), .0022, green)
        line(marks, place, (sign * .103, .127), (sign * .116, .127), .0014, green)
        line(marks, place, (sign * .017, .112), (sign * .027, .117), .0016, green)
    line(marks, place, (-.011, .116), (.011, .116), .00155, green)
    line(marks, place, (0, .105), (0, .131), .00155, green)
    arc(marks, place, (0, .118), .078, math.radians(248), math.radians(292), 14, .00145, green)
    return base, glass, marks


def console_point(x, y, z=0):
    return local((0, .012, -.492), CONSOLE_TILT, x, y, z)


def console_box(b, x, y, z, size, material, edge):
    block(b, size, console_point(x, y, z), material, edge, CONSOLE_TILT)


def toggle(b, x, y, lean, m):
    point = Vector(console_point(x, y, .0085))
    axis = Vector((0, -math.sin(CONSOLE_TILT), math.cos(CONSOLE_TILT)))
    for profile, direction, segments, material in (
        (((.012, 0), (.009, .005)), axis, 8, m['alloy']),
        (((.0048, .003), (.0046, .023), (.0060, .031)),
         (.031 * axis + Vector((0, lean, 0))).normalized(), 6, m['steel']),
    ):
        rot = Vector((0, 0, 1)).rotation_difference(direction)
        rings = [[point + rot @ Vector((r * math.cos(a), r * math.sin(a), z))
                  for a in (math.tau * i / segments for i in range(segments))] for r, z in profile]
        relief(b, rings, material)


def console_key(b, x, y, material, m):
    cap(b, lambda u, v, z: console_point(x + u, y + v, z),
        .019, .022, -.001, .019, .002, material)


def build_consoles(m):
    deck = fp.Builder()
    sections = ((-.703, .397, .608, -.235, .624), (-.640, .374, .651, -.282, .648),
                (-.382, .359, .643, -.326, .679), (-.09, .360, .639, -.372, .695),
                (.23, .354, .634, -.405, .698), (.52, .376, .599, -.405, .677),
                (.672, .417, .554, -.290, .647))
    deck.skin([[console_point(x, y, z) for x, z in
                ((inner + .015, 0), (outer - .014, 0), (outer, -.013), (flange, -.021),
                 (outer - .041, k + .095), (inner + .041, k), (inner + .005, -.016))]
               for y, inner, outer, k, flange in sections], m['structure'], smooth=False)
    ribbon(deck, [console_point(inner + .008, y, -.008) for y, inner, _, _, _ in sections],
           .018, .027, (0, 0, 1), m['alloy'])
    normal = (0, -math.sin(CONSOLE_TILT), math.cos(CONSOLE_TILT))
    for x, y, w, length in ((.497, -.536, .208, .225), (.492, -.278, .229, .253),
                             (.489, -.006, .234, .268), (.487, .250, .223, .229),
                             (.483, .492, .186, .211)):
        console_box(deck, x, y, .001, (w, length, .017), m['instrument'], .005)
        for sx in (-1, 1):
            for sy in (-1, 1):
                fastener(deck, console_point(x + sx * (w / 2 - .012),
                                             y + sy * (length / 2 - .013), .0095), normal, .0048, m)
    pair = fp.Builder().add(deck).add(deck, scale=(-1, 1, 1))

    for sign in (-1, 1):
        for x, y in ((.430, .455), (.485, .455), (.535, .455), (.433, -.586),
                     (.485, -.586), (.550, -.467)):
            toggle(pair, sign * x, y, -.009 if y > 0 else .009, m)
        for x, y, r in ((.436, .527, .015), (.492, .528, .015), (.538, .518, .012),
                        (.443, -.540, .0118), (.496, -.542, .0118)):
            knob(pair, console_point(sign * x, y, .012), (CONSOLE_TILT, 0, 0), r, m)
        for x, y, lit in ((.447, -.488, False), (.489, -.488, False), (.527, -.488, True),
                         (.455, .583, True), (.507, .582, False)):
            console_key(pair, sign * x, y, m['green'] if lit else m['alloy'], m)

    # Left quadrant, with the moving throttle attached to the hub at its true hinge.
    axis_x = (0, math.pi / 2, 0)
    for x in (-.559, -.441):
        pair.cylinder(.109, .024, (x, .025, -.566), m['grip'], axis_x, segments=24)
        pair.cylinder(.090, .013, (x, .025, -.563), m['alloy'], axis_x, segments=24)
    pair.beam((-.569, .025, -.566), (-.429, .025, -.566), .028,
              m['alloy'], segments=16)
    for j in range(11):
        a = math.radians(38 + 10 * j)
        face(pair, [(-.4288, .025 + r * math.cos(a + d), -.566 + r * math.sin(a + d))
                    for r, d in ((.094, -.014), (.105, -.014), (.105, .014), (.094, .014))], m['steel'])
    for y in (-.217, -.169, .180, .230, .278, .326):
        console_key(pair, -.587, y, m['green'] if y in (-.217, .230, .326) else m['alloy'], m)

    for x, y in ((.436, .280), (.480, .281), (.534, .284), (.432, .139),
                 (.500, -.139), (.559, -.295), (.558, -.346)):
        toggle(pair, x, y, -.008, m)
    for x, y, radius in ((.450, .337, .017), (.507, .338, .015),
                         (.545, -.142, .022), (.431, -.165, .014)):
        knob(pair, console_point(x, y, .012), (CONSOLE_TILT, 0, 0), radius, m)
    for x in (.425, .469, .515):
        for y in (.213, .174, .048, .005, -.037, -.242):
            console_key(pair, x, y, m['green'] if (x, y) in ((.425, .213), (.469, .048),
                        (.515, -.242)) else m['alloy'], m)
    console_box(pair, .548, .089, .014, (.060, .096, .022), m['grip'], .006)
    console_box(pair, .548, .087, .034, (.038, .064, .032), m['red'], .007)
    console_box(pair, .455, -.314, .012, (.095, .061, .011), m['grip'], .003)
    console_box(pair, .455, -.314, .017, (.075, .039, .008), m['structure'], .0018)
    return pair


def build_floor(m):
    floor = fp.Builder()
    block(floor, (.862, 1.51, .044), (0, .052, -.884), m['grip'], .012)
    block(floor, (1.028, .103, .467), (0, .884, -.678), m['structure'], .022, -.07)
    block(floor, (.792, .136, .285), (0, -.939, -.672), m['structure'], .018, .08)
    block(floor, (.257, .570, .153), (0, .376, -.801), m['instrument'], .022)
    block(floor, (.218, .246, .056), (0, .326, -.707), m['alloy'], .012)
    for x in (-.088, .088):
        for y in (.230, .421):
            fastener(floor, (x, y, -.679), (0, 0, 1), .0057, m)
    floor.cylinder(.083, .024, (0, .32, -.674), m['grip'], segments=16)
    for sign in (-1, 1):
        x = .243 * sign
        block(floor, (.116, .275, .063), (x, .613, -.841), m['structure'], .009)
        floor.beam((x, .698, -.857), (x, .710, -.714), .019, m['alloy'], segments=10)
        block(floor, (.131, .216, .027), (x, .652, -.756), m['alloy'], .008, .76)
        for i in range(8):
            loc = local((x, .652, -.756), .76, 0, -.084 + .024 * i, .013)
            cap(floor, lambda u, v, z: local(loc, .76, u, v, z),
                .113, .0064, 0, .003, 0, m['steel'])
        for y in (.33, .41, .49, .57, .65, .73, .798):
            fastener(floor, (.366 * sign, y, -.862), (0, 0, 1), .0046, m)
        ribbon(floor, [(sign * .313, -.55, -.855), (sign * .313, -.48, -.850),
                       (sign * .312, .08, -.853), (sign * .328, .35, -.852),
                       (sign * .357, .60, -.847), (sign * .362, .775, -.852)],
               .026, .031, (0, 0, 1), m['structure'])
    return floor


def build_stick(m):
    stick = fp.Builder()
    boot = ((.076, -.013), (.076, -.005), (.064, .004), (.068, .013),
            (.054, .022), (.059, .031), (.045, .040), (.050, .050),
            (.039, .060), (.041, .068), (.034, .075))
    stick.lathe(boot, m['grip'], STICK_PIVOT, segments=16)
    stick.cylinder(.041, .017, (0, .320, -.588), m['alloy'], segments=16)
    stations = ((-.595, .320, .027, .032), (-.567, .315, .030, .034),
                (-.524, .305, .030, .033), (-.470, .296, .033, .034),
                (-.420, .289, .039, .038), (-.377, .284, .065, .038),
                (-.342, .283, .064, .034), (-.319, .286, .049, .027),
                (-.314, .289, .030, .018))
    stick.skin([[(w * math.cos(a), y + d * math.sin(a), z)
                 for a in (math.tau * i / 14 for i in range(14))] for z, y, w, d in stations],
               m['grip'])
    for x, y, z, r, color in ((-.024, .252, -.346, .0131, 'alloy'),
                               (.029, .251, -.351, .0125, 'red'),
                               (-.030, .254, -.375, .0097, 'alloy'),
                               (.020, .254, -.380, .0066, 'structure')):
        stick.cylinder(r + .0031, .012, (x, y, z), m['structure'], FACE_Y, segments=12)
        stick.cylinder(r, .007, (x, y - .008, z), m[color], FACE_Y,
                       radius2=r * .86, segments=12)
    block(stick, (.028, .026, .035), (0, .321, -.392), m['red'], .004, -.24)
    for z, y in ((-.501, .273), (-.482, .270), (-.463, .268), (-.444, .265)):
        ribbon(stick, [(-.019, y, z), (0, y - .004, z + .002), (.019, y, z)],
               .005, .0035, (0, 1, 0), m['structure'])
    return stick


def build_throttle(m):
    throttle = fp.Builder()
    x, y, z = THROTTLE_PIVOT
    axis_x = (0, math.pi / 2, 0)
    throttle.cylinder(.044, .089, (x, y, z), m['alloy'], axis_x, segments=16)
    outline = [(y - .022, z - .031), (y + .034, z - .024), (y + .045, -.475),
               (y + .024, -.427), (y - .024, -.425), (y - .038, -.460)]
    throttle.skin([[(u, v, w) for v, w in outline] for u in (x - .036, x + .037)],
                  m['structure'], smooth=False)
    grip = ((.035, -.079), (.043, -.071), (.047, -.061), (.047, .040),
            (.043, .055), (.035, .061))
    throttle.lathe(grip, m['grip'], (x, y - .003, -.423), axis_x, segments=18)
    # Narrow raised grip rings use open skirts seated into the handle.
    for offset in (-.057, -.047, -.037, -.027, .029):
        rings = [[(x + offset + d, y - .003 + r * math.cos(a), -.423 + r * math.sin(a))
                  for a in (math.tau * i / 12 for i in range(12))]
                 for r, d in ((.045, -.0022), (.049, 0), (.045, .0022))]
        throttle.skin(rings, m['structure'], caps=False)
    throttle.cylinder(.017, .014, (x + .061, y - .013, -.420), m['red'], axis_x, segments=12)
    return throttle


def cushion(b, sections, material):
    rings = [[local((0, y, z), angle, u, 0, v) for u, v in clipped(w, h, chamfer)]
             for y, z, w, h, chamfer, angle in sections]
    b.skin(rings, material)


def build_seat(m):
    seat = fp.Builder()
    for x in (-.232, .232):
        block(seat, (.076, .666, .074), (x, -.440, -.844), m['alloy'], .008)
    cushion(seat, ((-.800, -.731, .536, .181, .041, 0), (-.744, -.723, .604, .192, .049, 0),
                   (-.48, -.725, .612, .186, .049, 0), (-.17, -.721, .595, .183, .049, 0),
                   (.004, -.714, .582, .166, .041, 0), (.079, -.704, .538, .114, .040, 0),
                   (.104, -.708, .490, .069, .025, 0)), m['fabric'])
    spine = ((-.824, -.742, .556, .208), (-.818, -.648, .614, .213),
             (-.803, -.499, .577, .199), (-.779, -.323, .540, .175),
             (-.747, -.176, .491, .153), (-.724, -.062, .448, .147),
             (-.711, .041, .355, .139), (-.704, .072, .282, .106))
    seat.skin([[(u, y + v, z) for u, v in clipped(w, d, .031)] for y, z, w, d in spine],
              m['structure'])
    pad = ((-.752, -.644, .507, .113), (-.742, -.598, .553, .135),
           (-.721, -.459, .495, .155), (-.697, -.284, .462, .149),
           (-.678, -.134, .418, .131), (-.672, -.035, .370, .120),
           (-.667, -.005, .306, .084))
    seat.skin([[(u, y + v, z) for u, v in clipped(w, d, .030)] for y, z, w, d in pad],
              m['fabric'])
    block(seat, (.270, .206, .178), (0, -.712, .104), m['structure'], .026, -.13)
    block(seat, (.231, .102, .133), (0, -.620, .101), m['fabric'], .017, -.13)
    for sign in (-1, 1):
        side = [(sign * x, y, z) for x, y, z in ((.199, -.655, -.069), (.171, -.613, -.142),
                (.152, -.626, -.300), (.149, -.641, -.456), (.172, -.665, -.565),
                (.206, -.630, -.626), (.253, -.521, -.640), (.270, -.374, -.634),
                (.267, -.228, -.631), (.263, -.116, -.641))]
        ribbon(seat, side, .055, .009, (0, 1, -.10), m['alloy'])
        x = sign * .266
        block(seat, (.070, .083, .017), (x, -.310, -.628), m['steel'], .005)
        block(seat, (.049, .052, .016), (x, -.310, -.620), m['grip'], .004)
        block(seat, (.049, .022, .007), (x, -.309, -.610), m['alloy'], .0015)
        for y, z in ((-.925, -.655), (-.907, -.531), (-.885, -.404), (-.859, -.273)):
            fastener(seat, (sign * .093, y, z), (0, -1, 0), .0049, m)
    return seat


def cockpit():
    # Construction count is about 19,700 triangles, including the standby graphics.
    fp.reset()
    m = {
        'alloy': fp.mat('Alloy', '#536071', .44, .55),
        'structure': fp.mat('Structure', '#343e4b', .50, .28),
        'instrument': fp.mat('Instrument', '#192638', .46, .14),
        'grip': fp.mat('Rubber', '#25292d', .70, .05),
        'steel': fp.mat('Steel', '#a4adb3', .36, .66),
        'fabric': fp.mat('Upholstery', '#555848', .88, 0),
        'glass': fp.mat('Glass', '#9fc3ca', .20, .10, alpha=.15),
        'blue': fp.mat('GlowBlue', '#5eb2e8', .40, .05, emit=.85),
        'green': fp.mat('GlowGreen', '#b1e6a0', .43, .05, emit=1.15),
        'red': fp.mat('Safety', '#ad3d34', .45, .17),
    }
    frame = fp.node('Frame', build_frame(m))
    fp.node('Windscreen', build_windscreen(m), parent=frame)
    fp.node('GlareShield', build_cowl(m), parent=frame)
    fp.node('Consoles', build_consoles(m), parent=frame)
    fp.node('Footwell', build_floor(m), parent=frame)
    fp.node('Seat', build_seat(m), parent=frame)

    panel, displays = build_panel(m)
    panel_node = fp.node('Panel', panel, pivot=PANEL_ORIGIN, parent=frame)
    for name, surface, center, symbology in displays:
        screen = fp.node(name, surface, pivot=center, parent=panel_node)
        fp.node(name + '_Symbology', symbology, pivot=center, parent=screen)

    hud_mount, glass, hud_marks = build_hud(m)
    fp.node('HudMount', hud_mount, parent=frame)
    hud = fp.node('Hud_Glass', glass, pivot=(0, .718, 0), parent=frame)
    fp.node('HudSymbology', hud_marks, pivot=(0, .718, 0), parent=hud)
    fp.node('Stick', build_stick(m), pivot=STICK_PIVOT, axis=(1, 0, 0), parent=frame)
    fp.node('Throttle', build_throttle(m), pivot=THROTTLE_PIVOT, axis=(1, 0, 0), parent=frame)
    fp.empty('Cam_cockpit', EYE, parent=frame)
    fp.finish('cockpit')


if __name__ == '__main__':
    cockpit()
