"""Mosquito and Wasp swarm drones for Packet Squadron. Blender 5.2."""
import math
import os
import sys

import bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


def palette():
    for name, color, rough, metal, emit in (
        ('Paint', '#36353c', .59, .33, 0),
        ('Paint2', '#29282f', .63, .33, 0),
        ('Recess', '#121319', .59, .20, 0),
        ('Machined', '#29282f', .52, .58, 0),
        ('GlowPurple', '#9b18f5', .42, .10, 3.6),
        ('GlowPurpleCore', '#bd4bff', .37, .09, 4.5),
    ):
        fp.mat(name, color, rough, metal, emit)


def shell(builder, rings, material, face_material=None, loop=False, end_material=None):
    """Loft a panelled shell with shared edges, or close an annular profile."""
    vertices = [[builder.bm.verts.new(point) for point in ring] for ring in rings]
    count = len(vertices[0])
    faces = []
    skin_index = builder._mi(material)
    links = len(vertices) if loop else len(vertices) - 1
    for layer in range(links):
        low, high = vertices[layer], vertices[(layer + 1) % len(vertices)]
        for edge in range(count):
            following = (edge + 1) % count
            face = builder.bm.faces.new((low[edge], low[following],
                                         high[following], high[edge]))
            face.smooth = False
            name = face_material(layer, edge) if face_material else material
            face.material_index = builder._mi(name)
            faces.append(face)
    if not loop:
        start = builder.bm.faces.new(vertices[0][::-1])
        end = builder.bm.faces.new(vertices[-1])
        start.material_index = skin_index
        end.material_index = builder._mi(end_material) if end_material else skin_index
        faces.extend((start, end))
    bmesh.ops.recalc_face_normals(builder.bm, faces=faces)


def mirrored(builder, component):
    builder.add(component)
    builder.add(component, scale=(-1, 1, 1))


LIGHT_HULL = ((0, 1), (.30, .975), (.63, .82), (.93, .46), (1, .10), (.68, -.80), (0, -1))
WASP_SECTION = ((0, 1), (.35, .945), (.68, .55), (1, .24), (.965, -.19), (.59, -.78), (0, -1))


def interpolate(rows, position):
    for a, b in zip(rows, rows[1:]):
        if position <= b[0]:
            t = (position - a[0]) / (b[0] - a[0])
            return tuple(start + (end - start) * t for start, end in zip(a[1:], b[1:]))
    return rows[-1][1:]


def full_ring(right):
    return list(right) + [(-x, y, z) for x, y, z in right[-2:0:-1]]


def hull(builder, rows, section=LIGHT_HULL, face=None):
    rings = [full_ring([(width * x, y, middle + height * z) for x, z in section])
             for y, width, height, middle in rows]
    armor_bands = len(rings) - 1
    if face:
        lip, rear, center_z = face
        inner = [(x * .91, y - .043, center_z + (z - center_z) * .92) for x, y, z in lip]
        floor = [(x * .88, rear, center_z + (z - center_z) * .85) for x, _, z in lip]
        rings.extend(full_ring(row) for row in (lip, inner, floor))

    def panel(layer, edge):
        lane = min(edge, len(rings[0]) - 1 - edge)
        if face and layer > armor_bands:
            return 'Recess'
        return 'Paint2' if lane == 1 or lane >= 4 else 'Paint'

    shell(builder, rings, 'Paint', panel, end_material='Recess' if face else None)


def fitted_ring(rows, section, lane, y0, y1, across0, across1, lift, chamfer=True):
    """Place a chamfered outline on a particular face of the right hull."""
    a, b = section[lane:lane + 2]
    ring = []
    outline = ((0, .14), (.12, 0), (.88, 0), (1, .14), (1, .86),
               (.88, 1), (.12, 1), (0, .86)) if chamfer else ((0, 0), (1, 0), (1, 1), (0, 1))
    for u, v in outline:
        y = y0 + u * (y1 - y0)
        blend = across0 + v * (across1 - across0)
        width, height, middle = interpolate(rows, y)
        x = width * (a[0] + (b[0] - a[0]) * blend)
        z = middle + height * (a[1] + (b[1] - a[1]) * blend)
        ring.append((x + lift * .72, y, z + lift * .70))
    return ring


def grille(builder, rows, section, lane, y0, y1, rise, blades):
    """An armored shoulder vent with a dark floor and individually pitched slats."""
    span = y1 - y0
    outer = fitted_ring(rows, section, lane, y0, y1, .04, .96, -.025)
    rim = fitted_ring(rows, section, lane, y0 + .02 * span, y1 - .02 * span, .07, .93, rise)
    lip = fitted_ring(rows, section, lane, y0 + .085 * span, y1 - .085 * span, .20, .80, rise)
    floor = fitted_ring(rows, section, lane, y0 + .11 * span, y1 - .11 * span, .23, .77, .013)
    shell(builder, [outer, rim, lip, floor], 'Recess',
          lambda layer, edge: ('Paint2', 'Paint2', 'Recess')[layer])
    pitch = .78 * span / blades
    for blade in range(blades):
        y = y0 + .11 * span + blade * pitch
        foot = fitted_ring(rows, section, lane, y, y + pitch * .73, .16, .84, .004, chamfer=False)
        crest = fitted_ring(rows, section, lane, y + pitch * .29, y + pitch * .65,
                            .19, .81, rise * .81, chamfer=False)
        shell(builder, [foot, crest], 'Machined', lambda layer, edge: 'Recess')


def cheek_strip(builder, rows, lane, y0, y1):
    foot = fitted_ring(rows, LIGHT_HULL, lane, y0, y1, .04, .96, -.024)
    bezel = fitted_ring(rows, LIGHT_HULL, lane, y0 + .014, y1 - .014, .08, .92, .021)
    lamp = fitted_ring(rows, LIGHT_HULL, lane, y0 + .032, y1 - .032, .30, .73, .023)
    shell(builder, [foot, bezel, lamp], 'Paint2',
          lambda layer, edge: ('Paint2', 'Recess')[layer], end_material='GlowPurple')


def round_rings(profile, center, segments, yaw=0, flatten=1):
    """Axial stations specified as (distance along the axis, radius)."""
    cx, cy, cz = center
    sn, cs = math.sin(yaw), math.cos(yaw)
    circle = [(round(math.cos(math.tau * k / segments), 12),
               round(math.sin(math.tau * k / segments), 12)) for k in range(segments)]
    return [[(cx + sn * along + cs * radius * x, cy + cs * along - sn * radius * x,
              cz + flatten * radius * z) for x, z in circle] for along, radius in profile]


def eye(builder, center, radius, segments, yaw=0):
    # A continuous cup puts the glowing lens behind the rim, even at grazing angles.
    profile = ((-1.90, 1.10), (-.21, 1.23), (0, 1.16), (-.04, 1.075),
               (-.32, 1.00), (-.23, .78), (-.16, .37), (-.15, .105))
    rings = round_rings([(along * radius, r * radius) for along, r in profile], center, segments, yaw)
    colors = ('Recess', 'Machined', 'Recess', 'Recess', 'GlowPurple', 'GlowPurple', 'GlowPurpleCore')
    shell(builder, rings, 'Recess', lambda layer, edge: colors[layer], end_material='GlowPurpleCore')


def muzzle(builder, center, radius, segments):
    profile = ((-1.9, .91), (-.88, 1.16), (.18, 1.10), (.53, .84),
               (.53, .62), (.01, .54), (-.92, .48), (-1.24, .38))
    rings = round_rings([(along * radius, r * radius) for along, r in profile],
                        center, segments)
    shell(builder, rings, 'Recess',
          lambda layer, edge: ('Paint2', 'Recess', 'Machined', 'Machined',
                              'Recess', 'Recess', 'Recess')[layer])
    return (center[0], center[1] + .55 * radius, center[2])


# Chord fraction and half-thickness profile. The paired near-edge points form narrow bevels.
FOIL = ((0, .045), (.045, .51), (.14, .88), (.29, 1), (.46, .91),
        (.64, .68), (.78, .43), (.91, .19), (1, .025))
WASP_SAMPLES = (0, .045, .14, .29, .53, .80, .955, 1)
LIGHT_SAMPLES = (0, .075, .24, .51, .79, 1)
AILERON_AXIS = (1, .67, .14)
HINGE_CLEARANCE = .008


def lifting_surface(builder, rows, samples, panel, cant=0):
    """Rows carry span, leading edge, height, chord, half-thickness and optional hinge data."""
    rings = []
    up_x, up_z = -math.sin(cant), math.cos(cant)
    for x, leading, z, chord, thick, *joint in rows:
        start, end = 0, 1
        hinge_sample = None
        if joint:
            hinge_y, hinge_z, taper, cut = joint
            if cut == 'fixed':
                end = (leading - hinge_y - HINGE_CLEARANCE) / chord
            elif cut == 'moving':
                start = (leading - hinge_y + HINGE_CLEARANCE) / chord
            else:
                q = (leading - hinge_y - HINGE_CLEARANCE) / chord
                if .10 < q < .95:
                    hinge_sample = q
        profile = []
        for sample in samples:
            q = start + sample * (end - start)
            if hinge_sample is not None:
                if sample <= .80:
                    q = hinge_sample * sample / .80
                else:
                    q = hinge_sample + (1 - hinge_sample) * (sample - .80) / .20
            height, = interpolate(FOIL, q)
            y = leading - chord * q
            height *= thick
            if joint and cut:
                height = min(height, .003 + .85 * abs(y - hinge_y))
            profile.append((y, height))
        section = profile + [(y, -height) for y, height in reversed(profile)]
        ring = []
        for y, height in section:
            point_x, point_z = x + up_x * height, z + up_z * height
            if joint:
                # Aileron end faces are perpendicular to the hinge and retain their end gaps in motion.
                aft = hinge_y - y
                blend = taper * min(1, max(0, 1 + (aft + HINGE_CLEARANCE) / .11))
                point_x += blend * (AILERON_AXIS[1] * aft - AILERON_AXIS[2] * (point_z - hinge_z))
            ring.append((point_x, y, point_z))
        rings.append(ring)
    shell(builder, rings, 'Paint', panel)


def wing_panels(samples, lamp_bands=(), blade_band=None):
    trailing = len(samples) - 1

    def panel(layer, edge):
        lane = min(edge, 2 * trailing - edge)
        if layer in lamp_bands and lane <= 0:
            return 'GlowPurple'
        if blade_band is not None and layer >= blade_band:
            return 'Paint2' if lane <= 1 or lane >= trailing - 1 else 'Paint'
        return 'Paint2' if lane <= 0 or edge >= trailing else 'Paint'
    return panel


def fan(builder, center, radius, count, sweep):
    """Radial rotor with each side mirrored about the fuselage plane."""
    cx, cy, cz = center
    half = fp.Builder()
    for blade in range(count // 2):
        angle = math.pi * ((blade + .5) / (count // 2) - .5)
        ca, sa = math.cos(angle), math.sin(angle)
        rings = []
        for radial, width, lead, depth in ((.16, .055, .00, .039), (.31, .083, .01, .041),
                                          (.68, .093, .056, .025),
                                          (.985, .038, .095, .009)):
            rings.append([(cx + radius * (ca * radial - sa * tangent),
                           cy + radius * (lead * sweep + axial),
                           cz + radius * (sa * radial + ca * tangent))
                          for tangent, axial in ((-width, 0), (0, depth),
                                                 (width, 0), (0, -depth))])
        shell(half, rings, 'Paint2',
              lambda layer, edge: 'Machined' if edge in (1, 2) else 'Paint2')
    mirrored(builder, half)


MOSQUITO_HULL = (
    (-1.55, .095, .085, .045), (-1.30, .146, .118, .037),
    (-1.05, .184, .144, .021), (-.83, .241, .181, .008),
    (-.58, .294, .219, .004), (-.36, .327, .244, -.009),
    (-.18, .346, .256, -.021), (0, .352, .26, -.025),
    (.34, .306, .242, -.022), (.52, .273, .213, -.017),
    (.77, .211, .161, -.023), (.88, .178, .133, -.028), (.97, .147, .088, -.027),
    (1.04, .104, .048, .035), (1.20, .063, .028, .046),
    (1.48, .015, .009, .021), (1.60, .001, .001, .007),
)

MOSQUITO_COWL = ((.49, .078, .060, -.133), (.71, .119, .080, -.113),
                 (.89, .139, .115, -.105), (.982, .135, .112, -.104))
MOSQUITO_LIP = ((0, 1.227, .052), (.075, 1.202, .046), (.125, 1.156, .014),
                (.146, 1.117, -.060), (.136, 1.138, -.127), (.082, 1.192, -.185),
                (0, 1.219, -.209))

MOSQUITO_UPPER = (
    (.14, .76, .035, .95, .060),
    (.43, .67, .113, .67, .046), (.69, .77, .201, .54, .035),
    (.97, .91, .295, .419, .025), (1.23, 1.04, .389, .31, .018),
    (1.34, 1.088, .432, .26, .017), (1.43, 1.115, .460, .212, .018),
    (1.50, 1.075, .466, .132, .010),
)

MOSQUITO_LOWER = (
    (.12, .19, -.083, .98, .056),
    (.41, -.003, -.160, .73, .046), (.67, -.18, -.223, .61, .036),
    (.95, -.43, -.307, .49, .027), (1.18, -.71, -.374, .365, .021),
    (1.33, -.90, -.420, .31, .018), (1.43, -1.01, -.467, .263, .017),
    (1.50, -1.095, -.489, .157, .009),
)


def drone_mosquito():
    fp.reset()
    palette()
    body = fp.Builder()
    hull(body, MOSQUITO_HULL)
    for rows in (MOSQUITO_UPPER, MOSQUITO_LOWER):
        wing = fp.Builder()
        lifting_surface(wing, rows, LIGHT_SAMPLES, wing_panels(LIGHT_SAMPLES, (4, 5, 6), 5))
        mirrored(body, wing)

    cheeks = fp.Builder()
    grille(cheeks, MOSQUITO_HULL, LIGHT_HULL, 2, .013, .329, .031, 5)
    cheek_strip(cheeks, MOSQUITO_HULL, 3, .451, .806)
    cheeks.beam((.087, -1.05, .047), (.297, -1.43, .236), .044, 'Paint2', 6, .027)
    cheeks.beam((.082, -1.13, -.048), (.287, -1.435, -.163), .036, 'Machined', 6, .025)
    mirrored(body, cheeks)

    hull(body, MOSQUITO_COWL, face=(MOSQUITO_LIP, 1.016, -.080))
    eye(body, (0, 1.152, -.088), .093, 12)
    shot = muzzle(body, (0, 1.066, -.219), .027, 8)

    duct_center = (0, -1.45, .062)
    duct = ((-.15, .368), (-.139, .395), (-.101, .421), (.033, .430),
            (.105, .412), (.13, .369), (.104, .352),
            (.013, .341), (-.075, .345), (-.139, .354))
    def duct_panel(layer, edge):
        if layer == 2 and edge in (2, 7, 12, 17):
            return 'GlowPurple'
        return 'Paint' if layer in (1, 2, 3) else 'Paint2'

    shell(body, round_rings(duct, duct_center, 20), 'Paint', duct_panel, loop=True)
    fan(body, (0, -1.466, .062), .334, 10, 1)
    hub = ((-.119, .041), (-.100, .077), (-.069, .100), (.020, .105), (.108, .058))
    shell(body, round_rings(hub, duct_center, 10), 'Machined',
          lambda layer, edge: 'Paint2' if layer in (2, 3) else 'Machined')

    root = fp.node('Body', body)
    fp.empty('Muzzle_1', shot, parent=root)
    fp.empty('Exhaust_1', (0, -1.601, .062), parent=root)
    fp.finish('drone_mosquito')


WASP_HULL = (
    (-3.98, .388, .309, -.269), (-3.65, .546, .409, -.266), (-3.10, .692, .539, -.244),
    (-2.51, .771, .645, -.190), (-1.36, .903, .712, -.164), (-.54, 1.008, .734, -.201),
    (.04, 1.046, .766, -.229), (1.23, .986, .748, -.207), (1.72, .922, .698, -.255),
    (2.35, .810, .621, -.272), (2.91, .697, .515, -.247), (3.28, .584, .421, -.248),
)

WASP_LIP = ((0, 4.25, -.129), (.232, 4.14, -.174), (.425, 3.98, -.243),
            (.576, 3.74, -.333), (.550, 3.77, -.554), (.320, 3.99, -.777),
            (0, 4.145, -.870))

WASP_POD = (
    (-3.64, .114, .105, -.333), (-3.43, .169, .136, -.363),
    (-3.05, .208, .176, -.410), (-2.48, .245, .223, -.474),
    (-1.64, .294, .259, -.524), (-.65, .316, .259, -.570),
    (.38, .294, .251, -.597), (1.22, .266, .220, -.617),
    (1.71, .214, .184, -.641), (1.98, .149, .123, -.696),
    (2.105, .084, .063, -.738),
)

# Both the hinge and the section centre follow straight lines across the moving panel.
AILERON_WING = (
    (1.57, 1.15, 2.87, .132), (1.87, 1.31, 2.87, .120),
    (2.17, 1.49, 2.83, .106), (2.54, 1.69, 2.78, .091),
    (2.85, 1.86, 2.59, .074), (3.14, 2.02, 2.41, .055),
    (3.40, 2.17, 2.28, .043),
)

WASP_WING_ROOT = (
    (.31, .60, -.337, 3.37, .148), (.62, .68, -.312, 3.35, .158),
    (.85, .76, -.269, 3.31, .167), (1.07, .88, -.236, 3.20, .157),
    (1.31, 1.02, -.208, 3.06, .147), (1.549, 1.13, -.183, 2.87, .135),
)

WASP_WING_BLADE = (
    (3.421, 2.19, .079, 2.30, .043, 1), (3.48, 2.28, .109, 2.41, .045, .96),
    (3.54, 2.53, .140, 2.70, .057, .802), (3.60, 3.12, .166, 3.35, .056, .620),
    (3.66, 3.60, .176, 3.91, .051, .469), (3.72, 3.08, .137, 3.47, .044, .342),
    (3.78, 2.28, .078, 2.80, .035, .238), (3.86, 1.13, -.012, 1.81, .026, .131),
    (3.94, -.05, -.104, .78, .017, .050), (4.00, -.93, -.171, .025, .004, 0),
)

WASP_TAIL = (
    (.20, -1.75, -.028, 1.74, .142), (.37, -1.93, .177, 1.68, .120),
    (.56, -2.17, .379, 1.58, .102), (.75, -2.43, .576, 1.46, .087),
    (.95, -2.75, .759, 1.27, .070), (1.15, -3.03, .921, 1.13, .052),
    (1.31, -3.30, 1.042, .84, .036), (1.41, -3.53, 1.109, .55, .025),
    (1.46, -3.65, 1.123, .27, .011),
)


def aileron_hinge(x):
    s = x - AILERON_WING[0][0]
    return -.90 + AILERON_AXIS[1] * s, -.180 + AILERON_AXIS[2] * s


def aileron_station(x, leading, chord, thick, cut):
    hinge_y, hinge_z = aileron_hinge(x)
    return x, leading, hinge_z, chord, thick, hinge_y, hinge_z, 1, cut


def wasp_surfaces(body):
    wing = fp.Builder()
    root = [(*row, *aileron_hinge(row[0]), taper, None)
            for row, taper in zip(WASP_WING_ROOT, (0, .16, .41, .72, 1, 1))]
    fixed = [aileron_station(*row, cut='fixed') for row in AILERON_WING]
    blade = [(x, leading, z, chord, thick, *aileron_hinge(x), taper, None)
             for x, leading, z, chord, thick, taper in WASP_WING_BLADE]
    blade_start = len(root) + len(fixed)
    lifting_surface(wing, root + fixed + blade, WASP_SAMPLES,
                    wing_panels(WASP_SAMPLES, range(blade_start + 2, blade_start + 4), blade_start + 1))
    lo_pin, hi_pin = 1.55, 3.419
    wing.beam((lo_pin, *aileron_hinge(lo_pin)), (hi_pin, *aileron_hinge(hi_pin)), .014, 'Recess', 8)
    mirrored(body, wing)

    tail = fp.Builder()
    lifting_surface(tail, WASP_TAIL, LIGHT_SAMPLES, wing_panels(LIGHT_SAMPLES, blade_band=6),
                    cant=.80)
    mirrored(body, tail)

    aileron = fp.Builder()
    low, high = 1.577, 3.393
    span = (low, *(row[0] for row in AILERON_WING[1:-1]), high)
    moving = [aileron_station(x, *interpolate(AILERON_WING, x), cut='moving') for x in span]
    lifting_surface(aileron, moving, WASP_SAMPLES, wing_panels(WASP_SAMPLES))
    pivot_x = 2.4845
    return aileron, (pivot_x, *aileron_hinge(pivot_x))


def wasp_nozzle(body):
    center = (0, -3.71, -.281)
    nozzle = ((-.54, .429), (-.53, .475), (-.48, .512), (-.39, .532),
              (-.29, .546), (-.14, .500), (.02, .478), (.12, .416),
              (.10, .332), (-.06, .304), (-.22, .314), (-.36, .356),
              (-.49, .394), (-.54, .401))

    def nozzle_panel(layer, edge):
        if (2 <= layer <= 4 or layer in (11, 12)) and edge in (1, 4, 7, 10):
            return 'GlowPurple'
        return 'Paint' if layer in (0, 1, 5, 6) else 'Paint2' if layer <= 7 else 'Recess'

    shell(body, round_rings(nozzle, center, 24, flatten=.85), 'Paint2', nozzle_panel, loop=True)
    shaft = ((-.476, .048), (-.461, .077), (-.416, .102), (-.320, .111),
             (-.241, .085), (-.224, .070))
    shell(body, round_rings(shaft, center, 14), 'Machined',
          lambda layer, edge: 'Paint2' if layer in (1, 3) else 'Machined')
    fan(body, (0, -4.095, -.281), .268, 10, -1)
    baffle = ((-.247, .265), (-.230, .321), (-.195, .333))
    shell(body, round_rings(baffle, center, 18, flatten=.88), 'Recess')


def drone_wasp():
    fp.reset()
    palette()
    body = fp.Builder()
    hull(body, WASP_HULL, WASP_SECTION, face=(WASP_LIP, 3.66, -.461))
    aileron, pivot = wasp_surfaces(body)

    side = fp.Builder()
    pod = fp.Builder()
    hull(pod, WASP_POD, WASP_SECTION)
    side.add(pod, offset=(.689, 0, 0))
    shot = muzzle(side, (.689, 2.097, -.763), .085, 8)
    grille(side, WASP_HULL, WASP_SECTION, 2, .065, 1.129, .043, 9)
    grille(side, WASP_HULL, WASP_SECTION, 1, -2.358, -1.441, .035, 7)
    eye(side, (.381, 3.844, -.437), .099, 10, yaw=.31)
    mirrored(body, side)

    eye(body, (0, 3.989, -.472), .215, 14)
    hull(body, ((-1.60, .129, .035, -.867), (-1.03, .276, .055, -.913),
                (-.18, .312, .080, -.992), (.44, .285, .073, -.988),
                (1.34, .234, .058, -.898), (1.91, .127, .044, -.868)))
    wasp_nozzle(body)

    root = fp.node('Body', body)
    fp.node('AileronR', aileron, pivot=pivot, axis=AILERON_AXIS, parent=root)
    left = fp.Builder().add(aileron, scale=(-1, 1, 1))
    fp.node('AileronL', left, pivot=(-pivot[0], pivot[1], pivot[2]),
            axis=(1, -.67, -.14), parent=root)
    fp.empty('Muzzle_1', (-shot[0], shot[1], shot[2]), parent=root)
    fp.empty('Muzzle_2', shot, parent=root)
    fp.empty('Exhaust_1', (0, -4.251, -.281), parent=root)
    fp.finish('drone_wasp')


if __name__ == '__main__':
    drone_mosquito()
    drone_wasp()
