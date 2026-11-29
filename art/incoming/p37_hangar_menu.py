"""Seven ground props for the Packet Squadron hangar, in metres and facing +Y."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


QUARTER_TURN = math.pi / 2
ALONG_Y = (-QUARTER_TURN, 0, 0)
ALONG_X = (0, QUARTER_TURN, 0)
FRONT_SCREEN = (0, 0, math.pi)
TAU = math.tau


def ring_face(builder, vertices, material, smooth=False):
    face = builder.bm.faces.new(vertices)
    face.material_index = builder._mi(material)
    face.smooth = smooth


def turned_shell(builder, profile, segments, *, centre=(0, 0, 0), along_y=False, closed=False):
    """Profile stations are (radius, axial position, material of the following band)."""
    cx, cy, cz = centre
    rings = []
    for radius, axial, _ in profile:
        ring = []
        for step in range(segments):
            angle = TAU * step / segments
            x, radial_y = radius * math.cos(angle), radius * math.sin(angle)
            point = (cx + x, cy + axial, cz - radial_y) if along_y else (cx + x, cy + radial_y, cz + axial)
            ring.append(builder.bm.verts.new(point))
        rings.append(ring)
    for index in range(len(rings) if closed else len(rings) - 1):
        following = (index + 1) % len(rings)
        band = rings[index]
        next_band = rings[following]
        smooth = profile[index][1] != profile[following][1]
        for step in range(segments):
            next_step = (step + 1) % segments
            ring_face(builder, (band[step], band[next_step], next_band[next_step], next_band[step]),
                      profile[index][2], smooth)


def caster(builder, x, y, radius, tyre, steel, frame, *, compact=False):
    """Fixed fork with a through axle. The wheel is tangent to z=0."""
    builder.lathe(((radius * .79, -.058), (radius, -.045), (radius, .045),
                   (radius * .79, .058)), tyre, (x, y, radius), ALONG_X, segments=12)
    builder.cylinder(radius * .48, .156, (x, y, radius), steel, ALONG_X, segments=6 if compact else 8)
    fork_top = 2 * radius + (.064 if compact else .019)
    fork_bottom = radius - .007
    for side in (-1, 1):
        builder.box((.024, .083, fork_top - fork_bottom),
                    (x + side * .066, y, (fork_top + fork_bottom) / 2),
                    frame, bevel=0 if compact else .004)
    if compact:
        builder.box((.178, .123, .025), (x, y, fork_top), steel)
    else:
        builder.box((.178, .123, .035), (x, y, 2 * radius + .02), steel, bevel=.006)
        builder.cylinder(.037, .058, (x, y, 2 * radius + .057), steel, segments=8)


def map_table():
    fp.reset()
    steel = fp.mat('Steel', '#444e5a', .37, .72)
    alloy = fp.mat('MachinedAlloy', '#8d9eab', .33, .74)
    dark = fp.mat('Graphite', '#252e38', .55, .32)
    deck = fp.mat('Deck', '#344c57', .63, .18)
    enamel = fp.mat('PetrolEnamel', '#24626d', .42, .38)
    lens = fp.mat('DisplaySurface', '#143842', .29, .32, .15)
    cyan = fp.mat('GlowCyan', '#4ac9e0', .31, .15, 1.55)
    amber = fp.mat('GlowAmber', '#dc9949', .38, .12, .70)
    body = fp.Builder()

    body.lathe(((.89, 0), (1.02, .052), (1.02, .116), (.95, .161),
                (.74, .195), (.67, .214)), dark, segments=48)
    body.lathe(((.63, .19), (.62, .24), (.545, .31), (.465, .43),
                (.451, .81), (.55, 1.005), (.74, 1.13), (.79, 1.158)),
               enamel, segments=40)
    body.lathe(((.638, .20), (.69, .216), (.684, .242), (.612, .292)),
               steel, segments=36)
    turned_shell(body, (
        (.68, 1.104, dark), (1.24, 1.104, dark), (1.62, 1.15, steel),
        (1.89, 1.205, steel), (1.973, 1.242, alloy), (2.0, 1.270, dark),
        (2.0, 1.302, alloy), (1.995, 1.325, enamel), (1.969, 1.366, alloy),
        (1.944, 1.385, alloy), (1.920, 1.373, deck),
    ), 64)

    # Circular worktop with a square opening and a recessed, upward-facing display.
    rims = [[], [], [], []]
    for step in range(64):
        angle = TAU * step / 64
        u, v = math.cos(angle), math.sin(angle)
        square = max(abs(u), abs(v))
        for rim, radius, z in zip(rims, (1.920, 1.305 / square, 1.265 / square, 1.265 / square),
                                  (1.373, 1.371, 1.337, 1.315)):
            rim.append(body.bm.verts.new((radius * u, radius * v, z)))
    for outer, inner, material in zip(rims, rims[1:], (deck, steel, dark)):
        for step in range(64):
            end = (step + 1) % 64
            ring_face(body, (outer[step], outer[end], inner[end], inner[step]), material)

    for sector in range(4):
        angle = sector * QUARTER_TURN
        u, v = math.cos(angle), math.sin(angle)
        body.box((.23, .45, .037), (1.57 * u, 1.57 * v, 1.378),
                 dark, (0, 0, angle), bevel=.012)
        for shift, material in ((-.12, cyan), (0, cyan), (.12, amber)):
            body.box((.036, .083, .012), (1.59 * u - shift * v, 1.59 * v + shift * u, 1.394),
                     material, (0, 0, angle), bevel=.003)
        body.box((.16, .29, .25), (.457 * u, .457 * v, .617), dark,
                 (0, 0, angle), bevel=.016)
        for z in (.545, .592, .639, .686):
            body.box((.034, .236, .014), (.538 * u, .538 * v, z),
                     steel, (0, 0, angle), bevel=.003)
    for step in range(12):
        angle = TAU * (step + .5) / 12
        body.cylinder(.019, .012, (1.884 * math.cos(angle), 1.884 * math.sin(angle), 1.376),
                      alloy, segments=8)

    root = fp.node('Body', body)
    panel = fp.Builder().screen(2.536, 2.536, (0, 0, 1.335), lens, (-QUARTER_TURN, 0, 0))
    fp.node('Screen', panel, pivot=(0, 0, 1.335), parent=root)
    fp.finish('map_table')


def tool_cart():
    fp.reset()
    enamel = fp.mat('OxideEnamel', '#9b4938', .46, .38)
    edge = fp.mat('CornerTrim', '#743126', .46, .45)
    steel = fp.mat('SatinSteel', '#a5afb3', .36, .72)
    frame = fp.mat('Charcoal', '#313942', .46, .52)
    rubber = fp.mat('Rubber', '#25282a', .86, .03)
    grip = fp.mat('OchreGrip', '#bc8d42', .64, .08)
    body = fp.Builder()
    for x in (-.528, .528):
        for y in (-.265, .265):
            caster(body, x, y, .092, rubber, steel, frame)
    body.box((1.33, .74, .09), (0, 0, .278), frame, bevel=.025)
    body.box((1.28, .69, .738), (0, -.012, .683), enamel, bevel=.031)
    body.box((1.213, .045, .663), (0, .325, .677), frame, bevel=.012)
    for z, height in ((.424, .149), (.594, .166), (.752, .134), (.902, .134)):
        body.box((1.151, .055, height), (0, .354, z), enamel, bevel=.013)
        body.box((1.072, .039, .04), (0, .390, z + height * .27), steel, bevel=.007)
    body.box((1.342, .78, .065), (0, 0, 1.069), frame, bevel=.014)
    body.box((1.25, .683, .019), (0, 0, 1.106), rubber, bevel=.006)
    for x in (-.653, .653):
        body.box((.031, .74, .073), (x, 0, 1.107), edge, bevel=.007)
    body.box((1.282, .03, .069), (0, -.369, 1.105), edge, bevel=.006)

    # Side push bar, a ratchet and sockets, and a screwdriver with an insulated grip.
    for y in (-.23, .23):
        body.beam((.618, y, .93), (.753, y, .954), .023, steel, 8)
    body.beam((.748, -.245, .953), (.748, .245, .953), .026, rubber, 8)
    body.beam((-.48, -.116, 1.141), (-.084, -.025, 1.141), .025, steel, 8)
    body.cylinder(.059, .05, (-.084, -.025, 1.142), steel, segments=8)
    body.box((.043, .035, .019), (-.084, -.025, 1.172), frame, bevel=.003)
    for index in range(3):
        radius = .025 + .005 * index
        x = .086 + .092 * index
        height = .046 + .013 * index
        turned_shell(body, ((radius, 1.114, steel), (radius, 1.114 + height, steel),
                            (radius * .67, 1.114 + height, frame),
                            (radius * .67, 1.118, steel)), 8, centre=(x, -.140, 0), closed=True)
    body.beam((.44, .18, 1.141), (.165, .145, 1.137), .012, steel, 8)
    body.beam((.505, .188, 1.141), (.342, .167, 1.139), .028, grip, 8)
    fp.node('Body', body)
    fp.finish('tool_cart')


def perforated_panel(builder, material):
    """Build the sheet and the walls of its holes, with shared vertices between cells."""
    columns, rows = 10, 4
    pitch_x, pitch_z = .2592, .128
    shape = ((1, 0), (1, -1), (0, -1), (-1, -1),
             (-1, 0), (-1, 1), (0, 1), (1, 1))
    vertices = {}
    for row in range(rows):
        for col in range(columns):
            x = (col - (columns - 1) / 2) * pitch_x
            z = 1.462 + (row - (rows - 1) / 2) * pitch_z
            outside, rims, bores = [], [], []
            for index, (dx, dz) in enumerate(shape):
                key = (2 * col + dx, 2 * row + dz)
                if key not in vertices:
                    vertices[key] = builder.bm.verts.new((x + dx * pitch_x / 2, -.392,
                                                         z + dz * pitch_z / 2))
                outside.append(vertices[key])
                angle = -TAU * index / 8
                hx, hz = x + .021 * math.cos(angle), z + .021 * math.sin(angle)
                rims.append(builder.bm.verts.new((hx, -.392, hz)))
                bores.append(builder.bm.verts.new((hx, -.405, hz)))
            for i in range(8):
                j = (i + 1) % 8
                ring_face(builder, (outside[i], outside[j], rims[j], rims[i]), material)
                ring_face(builder, (rims[i], rims[j], bores[j], bores[i]), material)


def workbench():
    fp.reset()
    frame = fp.mat('BlueSteel', '#3d5460', .45, .55)
    shelf = fp.mat('PowderCoat', '#5a716f', .64, .25)
    panel = fp.mat('Pegboard', '#9b9e86', .72, .27)
    steel = fp.mat('Zinc', '#939da0', .38, .70)
    dark = fp.mat('Charcoal', '#2c3338', .65, .30)
    wood = fp.mat('SealedBeech', '#946d47', .68, .05)
    grip = fp.mat('RedGrip', '#a34f38', .62, .10)
    glow = fp.mat('GlowTaskLamp', '#ffe5be', .42, .06, 1.3)
    body = fp.Builder()
    for x in (-1.315, 1.315):
        for y in (-.452, .452):
            body.box((.166, .17, .045), (x, y, .0225), dark, bevel=.010)
            body.box((.112, .116, .985), (x, y, .5145), frame, bevel=.011)
        body.box((.094, .88, .075), (x, 0, .297), frame, bevel=.009)
        body.box((.094, .104, .742), (x, -.455, 1.365), frame, bevel=.008)
    body.box((2.69, .071, .089), (0, -.435, .291), frame)
    body.box((2.69, .86, .064), (0, -.015, .337), shelf, bevel=.012)
    body.box((2.85, 1.04, .096), (0, -.005, .957), frame, bevel=.014)
    body.box((3.0, 1.2, .105), (0, 0, 1.027), wood, bevel=.017)
    body.box((2.63, .043, .53), (0, -.437, 1.462), dark, bevel=.009)
    perforated_panel(body, panel)
    for z in (1.197, 1.727):
        body.box((2.72, .108, .043), (0, -.435, z), frame, bevel=.007)

    # Articulated task lamp with a capped diffuser inside the shade.
    body.cylinder(.107, .041, (1.139, -.238, 1.094), dark, segments=16)
    body.beam((1.139, -.238, 1.102), (1.139, -.24, 1.529), .023, steel, 8)
    body.beam((1.139, -.24, 1.529), (.939, .03, 1.719), .026, frame, 8)
    body.beam((.939, .03, 1.719), (.774, .204, 1.729), .024, steel, 8)
    body.cylinder(.041, .082, (1.139, -.24, 1.529), dark, ALONG_X, segments=8)
    body.cylinder(.038, .073, (.939, .03, 1.719), dark, ALONG_X, segments=8)
    body.lathe(((.144, 1.652), (.146, 1.669), (.102, 1.744), (.045, 1.795)),
               frame, (.774, .204, 0), segments=16)
    body.cylinder(.128, .012, (.774, .204, 1.649), glow, segments=16)

    # Two peg-mounted tools and a retaining tray on the worktop.
    for x, tool_z, length in ((-.9072, 1.526, .25), (-.3888, 1.526, .32)):
        body.beam((x, -.428, tool_z), (x, -.313, tool_z), .017, dark, 6)
        body.beam((x, -.342, tool_z + .04), (x, -.342, tool_z - length + .04), .022, steel, 8)
        body.beam((x, -.342, tool_z - .105), (x, -.342, tool_z - length), .032, grip, 8)
    body.box((.686, .411, .032), (-.935, .104, 1.092), shelf, bevel=.009)
    for y in (-.085, .294):
        body.box((.648, .029, .076), (-.935, y, 1.13), shelf, bevel=.007)
    for x in (-1.259, -.611):
        body.box((.026, .354, .069), (x, .104, 1.1265), shelf, bevel=.006)
    for x, y, radius, height in ((-.95, .12, .077, .073), (-.78, .17, .055, .046),
                                  (.306, .295, .095, .049)):
        body.cylinder(radius, height, (x, y, 1.078 + height / 2), steel, segments=12)
    fp.node('Body', body)
    fp.finish('workbench')


def engine_rotor(builder, blades, sections, centre_z, material, phase=0):
    """Sweep an airfoil section along the span of each blade."""
    for blade in range(blades):
        clock = TAU * blade / blades + phase
        rings = []
        for radius, axial, sweep, chord in sections:
            a = clock + sweep
            outline = ((-.42, -.28), (-.22, -.56), (.37, -.13),
                       (.58, .32), (.13, .46), (-.31, .28))
            rings.append([
                (radius * math.cos(a) - chord * tangent * math.sin(a),
                 axial + chord * depth,
                 centre_z + radius * math.sin(a) + chord * tangent * math.cos(a))
                for tangent, depth in outline
            ])
        builder.skin(rings, material)


def pipe_run(builder, x, stops, radius, material):
    """Sweep a round pipe at constant X through a series of (Y, Z) bends."""
    rings = []
    for i, (y, z) in enumerate(stops):
        a, b = stops[max(i - 1, 0)], stops[min(i + 1, len(stops) - 1)]
        dy, dz = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dy, dz)
        ring = []
        for k in range(8):
            angle = TAU * k / 8
            radial = radius * math.sin(angle) / length
            ring.append((x + radius * math.cos(angle), y - dz * radial, z + dy * radial))
        rings.append(ring)
    builder.skin(rings, material)


def transverse_brace(builder, y, start, end, width, depth, material):
    """Rectangular brace between two (X, Z) points in one transverse plane."""
    dx, dz = end[0] - start[0], end[1] - start[1]
    builder.box((width, depth, math.hypot(dx, dz)),
                ((start[0] + end[0]) / 2, y, (start[1] + end[1]) / 2),
                material, (0, math.atan2(dx, dz), 0), bevel=.009)


def jet_engine_stand():
    fp.reset()
    case = fp.mat('TitaniumCase', '#78848a', .42, .77)
    milled = fp.mat('MachinedAlloy', '#a4aeb1', .32, .8)
    fan = fp.mat('FanAlloy', '#697b87', .36, .77)
    dark = fp.mat('GraphiteSteel', '#323c42', .52, .62)
    hot = fp.mat('HeatStainedAlloy', '#70594c', .49, .65)
    olive = fp.mat('StandEnamel', '#576556', .57, .40)
    ochre = fp.mat('SaddleEnamel', '#b58340', .52, .36)
    rubber = fp.mat('Rubber', '#2c302e', .88, .03)
    body = fp.Builder()
    z = 1.200

    # The return path forms the inner inlet, fan duct and exhaust throat.
    turned_shell(body, (
        (.486, -2.0, hot), (.522, -1.965, milled), (.530, -1.918, hot),
        (.515, -1.85, hot), (.559, -1.50, hot), (.619, -1.274, dark),
        (.620, -1.243, case), (.610, -.89, case), (.589, -.59, milled),
        (.628, -.558, milled), (.629, -.496, case), (.609, -.467, case),
        (.641, .165, case), (.724, .767, milled), (.748, .802, milled),
        (.749, .858, case), (.724, .884, case), (.766, 1.52, case),
        (.778, 1.827, milled), (.800, 1.921, milled), (.786, 1.975, milled),
        (.757, 2.0, milled), (.711, 1.982, milled), (.686, 1.923, fan),
        (.651, 1.642, dark), (.647, 1.152, dark), (.495, .688, dark),
        (.385, -1.24, hot), (.407, -1.56, hot), (.453, -1.91, hot),
        (.460, -1.99, hot),
    ), 32, centre=(0, 0, z), along_y=True, closed=True)

    body.cylinder(.664, .075, (0, 1.144, z), dark, ALONG_Y, segments=32)
    body.lathe(((.214, 1.137), (.214, 1.565), (.177, 1.624), (.101, 1.689), (.022, 1.714)),
               milled, (0, 0, z), ALONG_Y, segments=28)
    engine_rotor(body, 16, ((.169, 1.442, 0, .081), (.295, 1.461, .056, .109),
                           (.468, 1.474, .185, .163), (.644, 1.449, .34, .148)),
                 z, fan)
    body.cylinder(.422, .050, (0, -1.527, z), dark, ALONG_Y, segments=24)
    body.lathe(((.035, -1.824), (.106, -1.788), (.137, -1.695), (.147, -1.507)),
               hot, (0, 0, z), ALONG_Y, segments=20)
    engine_rotor(body, 10, ((.126, -1.67, 0, .073), (.248, -1.653, -.109, .104),
                           (.416, -1.642, -.267, .090)), z, hot, phase=.14)

    for side in (-1, 1):
        x = side * .568
        body.box((.199, 3.328, .144), (x, 0, .151), olive, bevel=.022)
        for y in (-1.327, 1.327):
            body.box((.204, .318, .103), (x, y, .0515), rubber, bevel=.013)
        for y, inner_x, top in ((-1.063, .350, .759), (1.038, .463, .740)):
            transverse_brace(body, y, (x, .201), (side * inner_x, top), .130, .17, olive)
            body.box((.203, .284, .079), (side * inner_x, y, top), ochre,
                     rot=(0, -side * .60, 0), bevel=.013)
        body.box((.237, .383, .134), (side * .626, -.110, 1.312), dark, bevel=.025)
        pipe_run(body, side * .642, ((-.761, 1.461), (-.656, 1.471), (-.542, 1.493),
                                    (-.143, 1.483), (.071, 1.403), (.159, 1.331), (.596, 1.312),
                                    (.703, 1.296)), .031, milled)
        for y in (-.615, .596):
            body.cylinder(.044, .055, (side * .644, y, 1.469 if y < 0 else 1.312),
                          hot, ALONG_Y, segments=8)
        body.beam((side * .50, -.656, 1.465), (side * .647, -.656, 1.471), .027, dark, 6)
    for y in (-1.063, 1.038):
        body.box((1.257, .155, .122), (0, y, .207), olive, bevel=.011)
    for step in range(12):
        angle = TAU * step / 12
        u, v = math.cos(angle), math.sin(angle)
        body.beam((.742 * u, .829, z + .742 * v), (.765 * u, .829, z + .765 * v),
                  .018, dark, 6)
    fp.node('Body', body)
    fp.finish('jet_engine_stand')


def lockers():
    fp.reset()
    outer = fp.mat('CabinetEnamel', '#555f54', .58, .38)
    door = fp.mat('DoorEnamel', '#737e70', .56, .31)
    frame = fp.mat('RecessSteel', '#354039', .59, .42)
    louver = fp.mat('LouvreSteel', '#637164', .49, .45)
    dark = fp.mat('VentShadow', '#272e2b', .83, .12)
    bright = fp.mat('NickelSteel', '#9da6a2', .39, .71)
    body = fp.Builder()
    body.box((2.88, .634, .126), (0, -.004, .063), frame, bevel=.014)
    body.box((3.0, .622, 2.032), (0, -.027, 1.132), outer, bevel=.024)
    body.box((2.929, .063, 1.961), (0, .272, 1.133), frame, bevel=.012)
    body.box((2.978, .662, .066), (0, -.014, 2.167), outer, bevel=.014)
    handle_shape = ((-.035, 0), (.028, 0), (.028, .169), (-.035, .169),
                    (-.035, .145), (.003, .145), (.003, .024), (-.035, .024))
    for index in range(5):
        x = (index - 2) * .577
        body.box((.552, .047, 1.943), (x, .319, 1.132), door, bevel=.010)
        body.prism(handle_shape, .031, bright, (x + .180, .367, 1.046),
                   (QUARTER_TURN, 0, QUARTER_TURN))
        body.box((.081, .020, .051), (x + .148, .348, 1.287), frame)
        for z in (.60, 1.56):
            body.cylinder(.012, .093, (x - .265, .343, z), frame, segments=4)
        for z in (.332, .484, 1.662, 1.735, 1.808, 1.881):
            half = .16
            edge_points = ((.340, z + .017), (.362, z + .006), (.362, z - .003), (.340, z - .011))
            pairs = [tuple(body.bm.verts.new((x + side * half, y, h)) for side in (-1, 1))
                     for y, h in edge_points]
            for top, bottom, material in zip(pairs, pairs[1:], (louver, louver, dark)):
                ring_face(body, (top[0], top[1], bottom[1], bottom[0]), material)
            ring_face(body, (pairs[0][0], pairs[1][0], pairs[2][0], pairs[3][0]), louver)
            ring_face(body, (pairs[3][1], pairs[2][1], pairs[1][1], pairs[0][1]), louver)
    fp.node('Body', body)
    fp.finish('lockers')


def briefing_board():
    fp.reset()
    stand = fp.mat('StandEnamel', '#424e57', .50, .46)
    frame = fp.mat('ScreenAnodize', '#566a73', .44, .48)
    edge = fp.mat('Graphite', '#252d33', .59, .28)
    steel = fp.mat('MachinedAlloy', '#8d9b9d', .36, .70)
    display = fp.mat('DisplaySurface', '#163540', .32, .23, .13)
    cyan = fp.mat('GlowStatus', '#6cb9c8', .45, .15, .75)
    body = fp.Builder()
    for x in (-1.438, 1.438):
        body.box((.363, .4, .045), (x, 0, .0225), edge, bevel=.009)
        body.box((.325, .379, .061), (x, 0, .064), stand, bevel=.015)
        body.box((.127, .123, 1.972), (x, -.053, 1.069), stand, bevel=.012)
        body.box((.255, .219, .125), (x, -.023, .141), frame, bevel=.015)
        body.box((.183, .077, .290), (x, -.038, .767), steel, bevel=.013)
        for y in (-.137, .139):
            body.cylinder(.021, .019, (x, y, .101), steel, segments=8)
    body.box((2.878, .077, .107), (0, -.058, .364), stand)
    body.box((3.915, .147, 1.781), (0, -.024, 1.675), edge, bevel=.038)
    for x in (-1.958, 1.958):
        body.box((.084, .123, 1.776), (x, .046, 1.678), frame, bevel=.017)
    body.box((3.85, .117, .064), (0, .05, 2.568), frame, bevel=.014)
    body.box((3.85, .117, .092), (0, .05, .814), frame, bevel=.016)
    body.box((1.46, .185, .059), (0, .098, .724), stand, bevel=.011)
    body.box((1.385, .032, .037), (0, .167, .761), frame, bevel=.007)
    body.box((.127, .032, .019), (1.740, .112, .812), cyan, bevel=.004)
    for x in (-1.54, 1.54):
        body.box((.317, .085, 1.106), (x, -.106, 1.682), stand, bevel=.019)
    root = fp.node('Body', body)
    panel = fp.Builder().screen(3.84, 1.691, (0, .098, 1.687), display, FRONT_SCREEN)
    fp.node('Screen', panel, pivot=(0, .098, 1.687), parent=root)
    fp.finish('briefing_board')


def ammo_rack():
    fp.reset()
    frame = fp.mat('StandEnamel', '#555d4f', .55, .44)
    cradle = fp.mat('CradleEnamel', '#ad7a3b', .55, .40)
    pad = fp.mat('CradleRubber', '#3a3830', .83, .06)
    tyre = fp.mat('TyreRubber', '#272c2b', .83, .02)
    steel = fp.mat('ZincSteel', '#929a96', .38, .72)
    dark = fp.mat('GraphiteSteel', '#3a4646', .47, .56)
    body = fp.Builder()
    saddle = ((-.490, .19), (-.49, .361), (-.447, .393), (-.388, .283),
              (-.276, .128), (-.135, .069), (.135, .069), (.276, .128),
              (.388, .283), (.447, .393), (.49, .361), (.490, .19),
              (.391, -.019), (.245, -.061), (-.245, -.061), (-.391, -.019))
    liner = ((-.446, .389), (-.465, .399), (-.486, .392), (-.499, .372),
             (-.401, .260), (-.296, .105), (-.145, .045), (.145, .045),
             (.296, .105), (.401, .260), (.499, .372), (.486, .392), (.465, .399),
             (.446, .389), (.368, .301), (.259, .151), (.129, .094),
             (-.129, .094), (-.259, .151), (-.368, .301))
    saddle_rotation = (QUARTER_TURN, 0, QUARTER_TURN)
    for y in (-.469, .469):
        body.box((3.0, .148, .124), (0, y, .330), frame, bevel=.013)
        for x in (-1.279, 1.279):
            caster(body, x, y, .105, tyre, steel, dark, compact=True)
    for x in (-1.174, 0, 1.174):
        body.box((.139, 1.015, .113), (x, 0, .338), frame, bevel=.010)
        body.box((.154, .149, .606), (x, 0, .677), frame, bevel=.012)
        body.box((.285, .392, .087), (x, 0, .939), dark, bevel=.012)
        body.prism(saddle, .161, cradle, (x, 0, 1.001), saddle_rotation)
        body.prism(liner, .174, pad, (x, 0, 1.001), saddle_rotation)
        for y in (-.133, .133):
            body.cylinder(.023, .021, (x + .105, y, .983), steel, segments=6)
    body.box((2.486, .115, .102), (0, 0, .814), frame, bevel=.009)
    for side in (-1, 1):
        body.beam((side * 1.16, 0, .375), (side * .59, 0, .804), .036, dark, 4)
        body.box((.109, .90, .085), (side * 1.432, 0, .323), dark)
    fp.node('Body', body)
    fp.finish('ammo_rack')


if __name__ == '__main__':
    map_table()
    tool_cart()
    workbench()
    jet_engine_stand()
    lockers()
    briefing_board()
    ammo_rack()
