"""Packet Squadron underwing props. Run with Blender 5.2."""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ART_DIR = os.path.dirname(SCRIPT_DIR) if os.path.basename(SCRIPT_DIR) == 'incoming' else SCRIPT_DIR
sys.path[:0] = [SCRIPT_DIR, os.path.join(ART_DIR, 'gpt-kit')]
os.environ.setdefault('FP_OUT', os.path.join(ART_DIR, 'out'))
import fpkit as fp


PALETTE = {
    'Paint': ('#768da4', .48, .34),
    'Paint2': ('#1f426b', .46, .36),
    'Panel': ('#546e84', .58, .33),
    'Metal': ('#8b8f95', .37, .75),
    'DarkMetal': ('#252e38', .47, .47),
    'Liner': ('#141a21', .83, .16),
    'Glass': ('#74aabd', .14, .10, 0, .90),
    'Yellow': ('#e7be57', .49, .22),
    'Copper': ('#bb7954', .36, .72),
    'GlowBlue': ('#649bff', .25, .15, 3),
}


def material(name):
    return fp.mat(name, *PALETTE[name])


def axial_skin(body, profile, sides=16, center=(0, 0), outline=None, loop=False):
    """Build a continuous skin along Y. Each row gives y, radius, and the outgoing material."""
    smooth = outline is None
    if smooth:
        outline = [(math.cos(math.tau * k / sides), math.sin(math.tau * k / sides))
                   for k in range(sides)]
    cx, cz = center
    rings = []
    for y, radius, _ in profile:
        if radius:
            ring = [body.bm.verts.new((cx + radius * x, y, cz + radius * z))
                    for x, z in outline]
        else:
            ring = [body.bm.verts.new((cx, y, cz))]
        rings.append(ring)
    next_rings = rings[1:] + rings[:1] if loop else rings[1:]
    for row, first, second in zip(profile, rings, next_rings):
        slot = body._mi(material(row[2]))
        for k in range(len(outline)):
            following = (k + 1) % len(outline)
            if len(first) == 1:
                verts = (first[0], second[k], second[following])
            elif len(second) == 1:
                verts = (first[k], second[0], first[following])
            else:
                verts = (first[k], second[k], second[following], first[following])
            face = body.bm.faces.new(verts)
            face.material_index = slot
            face.smooth = smooth


def quarter_turn(x, z, index):
    return ((x, z), (z, -x), (-x, -z), (-z, x))[index]


def fins(body, stations, names, diagonal=False):
    """Sweep a six-point foil section along the positive Z axis, then copy it around Y."""
    section = ((0, 0), (.22, 1), (.76, .63), (1, 0), (.76, -.63), (.22, -1))
    base = body._mi(material(names[0]))
    tip = body._mi(material(names[-1]))
    for index in range(4):
        rings = []
        for span, lead, chord, half_thick in stations:
            ring = []
            for along, across in section:
                x, z = across * half_thick, span
                if diagonal:
                    x, z = (x + z) / math.sqrt(2), (z - x) / math.sqrt(2)
                x, z = quarter_turn(x, z, index)
                ring.append(body.bm.verts.new((x, lead - along * chord, z)))
            rings.append(ring)
        body.bm.faces.new(rings[0]).material_index = base
        for station, (first, second) in enumerate(zip(rings, rings[1:]), start=2):
            slot = tip if station == len(rings) else base
            for k in range(len(section)):
                following = (k + 1) % len(section)
                face = body.bm.faces.new((first[k], second[k], second[following], first[following]))
                face.material_index = slot
        body.bm.faces.new(list(reversed(rings[-1]))).material_index = tip


def msl_air():
    fp.reset()
    body = fp.Builder()
    axial_skin(body, [
        (-1.39, 0, 'Liner'), (-1.39, .052, 'Liner'), (-1.50, .067, 'Metal'),
        (-1.50, .092, 'DarkMetal'), (-1.45, .103, 'Metal'), (-1.32, .112, 'Paint2'),
        (-1.22, .118, 'Paint'), (-.44, .118, 'Panel'), (-.40, .122, 'Panel'),
        (-.35, .118, 'Paint'),
        (.64, .118, 'Paint2'), (.77, .118, 'Paint'), (.96, .115, 'Paint'),
        (1.13, .101, 'Paint2'), (1.33, .066, 'Paint2'), (1.45, .026, 'Paint2'),
        (1.50, 0, None),
    ])
    fins(body, [(.084, -.79, .59, .013), (.248, -1.09, .27, .009),
                (.300, -1.18, .17, .003)], ('Paint', 'Paint2'))
    fins(body, [(.086, .98, .38, .010), (.191, .81, .23, .006),
                (.226, .74, .16, .003)], ('Paint2', 'Metal'))
    root = fp.node('Body', body)
    fp.empty('Exhaust_1', (0, -1.50, 0), parent=root)
    fp.finish('msl_air')


def msl_ground():
    fp.reset()
    body = fp.Builder()
    axial_skin(body, [
        (-1.16, 0, 'Liner'), (-1.16, .082, 'Liner'), (-1.30, .111, 'Metal'),
        (-1.30, .145, 'DarkMetal'), (-1.25, .173, 'Metal'), (-1.09, .185, 'Paint2'),
        (-.90, .199, 'Paint'), (-.39, .199, 'Panel'), (-.33, .199, 'Paint'),
        (.44, .199, 'Paint'), (.69, .184, 'Paint2'), (.81, .164, 'Metal'),
        (.92, .153, 'Glass'), (1.08, .132, 'Glass'), (1.21, .089, 'Glass'),
        (1.28, .041, 'Glass'), (1.30, 0, None),
    ])
    axial_skin(body, [(.92, .153, 'DarkMetal'), (1.04, 0, None)])
    fins(body, [(.147, -.43, .82, .026), (.334, -.82, .40, .018),
                (.400, -.93, .23, .006)], ('Paint', 'Paint2'))
    fins(body, [(.155, .48, .76, .022), (.263, .25, .50, .015),
                (.294, .18, .32, .006)], ('Paint2', 'Metal'))
    root = fp.node('Body', body)
    fp.empty('Exhaust_1', (0, -1.30, 0), parent=root)
    fp.finish('msl_ground')


def rocket_pod():
    fp.reset()
    body = fp.Builder()
    axial_skin(body, [
        (-1.00, 0, 'DarkMetal'), (-1.00, .131, 'Metal'), (-.97, .159, 'Paint2'),
        (-.87, .194, 'Paint2'), (-.69, .214, 'Paint'), (-.34, .219, 'Panel'),
        (-.27, .220, 'Paint'), (.63, .220, 'Paint2'), (.76, .225, 'Paint2'),
        (.90, .225, 'Metal'), (1.00, .210, 'Metal'), (1.00, .188, 'DarkMetal'),
        (.67, .185, 'DarkMetal'), (.67, 0, None),
    ], sides=20)
    centers = [(0, 0)] + [(.116 * math.cos(math.tau * k / 6),
                           .116 * math.sin(math.tau * k / 6)) for k in range(6)]
    for center in centers:
        axial_skin(body, [
            (.65, .052, 'DarkMetal'), (.92, .052, 'Metal'), (.975, .049, 'Metal'),
            (.975, .036, 'Liner'), (.735, .034, 'Liner'), (.735, 0, None),
        ], sides=8, center=center)
    root = fp.node('Body', body)
    fp.empty('Muzzle_1', (0, 1.00, 0), parent=root)
    fp.finish('rocket_pod')


def rocket():
    fp.reset()
    body = fp.Builder()
    axial_skin(body, [
        (-.65, 0, 'Liner'), (-.65, .022, 'Liner'), (-.70, .028, 'Metal'),
        (-.70, .049, 'DarkMetal'), (-.63, .057, 'Metal'), (-.52, .057, 'Paint'),
        (.36, .057, 'Paint2'), (.44, .057, 'Paint2'), (.52, .057, 'Paint'),
        (.62, .043, 'Paint'), (.68, .021, 'Metal'), (.70, 0, None),
    ], sides=12)
    fins(body, [(.039, -.34, .32, .008), (.125, -.53, .12, .003)], ('Paint2',))
    root = fp.node('Body', body)
    fp.empty('Exhaust_1', (0, -.70, 0), parent=root)
    fp.finish('rocket')


def bomb_standard():
    fp.reset()
    body = fp.Builder()
    axial_skin(body, [
        (-1.20, 0, 'DarkMetal'), (-1.20, .084, 'Metal'), (-1.11, .106, 'Paint2'),
        (-.83, .137, 'Paint'), (-.55, .222, 'Paint'), (-.25, .286, 'Paint'),
        (.20, .307, 'Paint'), (.40, .298, 'Paint'), (.54, .281, 'Yellow'),
        (.64, .262, 'Paint'),
        (.89, .189, 'Paint2'), (1.06, .111, 'Paint2'), (1.16, .044, 'Paint2'),
        (1.20, 0, None),
    ])
    fins(body, [(.069, -.60, .58, .020), (.445, -.84, .33, .009)], ('Paint2',),
         diagonal=True)
    # A single chamfered square shroud ties the four diagonal fins together.
    corners = ((1, .87), (.87, 1), (-.87, 1), (-1, .87),
               (-1, -.87), (-.87, -1), (.87, -1), (1, -.87))
    axial_skin(body, [
        (-1.18, .332, 'Metal'), (-1.18, .343, 'Metal'), (-1.15, .350, 'Paint2'),
        (-.88, .350, 'Metal'), (-.82, .333, 'Metal'), (-.82, .312, 'DarkMetal'),
        (-.87, .315, 'DarkMetal'), (-1.16, .315, 'DarkMetal'),
    ], outline=corners, loop=True)
    fp.node('Body', body)
    fp.finish('bomb_standard')


def bomb_guided():
    fp.reset()
    body = fp.Builder()
    axial_skin(body, [
        (-1.40, 0, 'DarkMetal'), (-1.40, .144, 'Metal'), (-1.36, .164, 'Metal'),
        (-1.33, .167, 'Paint2'), (-1.14, .179, 'Paint2'), (-.95, .223, 'Paint'),
        (-.66, .260, 'Paint'), (-.29, .299, 'Panel'), (-.21, .303, 'Paint'),
        (.44, .303, 'Paint'), (.70, .267, 'Paint2'), (.88, .246, 'Paint2'),
        (.92, .222, 'Metal'), (1.01, .220, 'Glass'), (1.15, .192, 'Glass'),
        (1.28, .141, 'Glass'), (1.37, .066, 'Glass'), (1.40, 0, None),
    ], sides=20)
    axial_skin(body, [(1.01, .220, 'DarkMetal'), (1.15, 0, None)], sides=20)
    fins(body, [(.141, -.58, .78, .032), (.325, -.86, .47, .024),
                (.450, -1.00, .28, .007)], ('Paint', 'Paint2'))
    fins(body, [(.205, .80, .72, .025), (.315, .55, .51, .018),
                (.382, .37, .30, .006)], ('Paint2', 'Metal'))
    fp.node('Body', body)
    fp.finish('bomb_guided')


def bomb_emp():
    fp.reset()
    body = fp.Builder()
    axial_skin(body, [
        (-1.00, 0, 'Metal'), (-.98, .111, 'Metal'), (-.92, .207, 'Paint2'),
        (-.82, .282, 'Paint2'), (-.71, .330, 'Paint'), (-.59, .354, 'DarkMetal'),
        (-.54, .377, 'GlowBlue'), (-.49, .377, 'DarkMetal'), (-.46, .356, 'Paint'),
        (-.35, .356, 'Copper'), (-.31, .400, 'Copper'), (-.22, .400, 'Copper'),
        (-.18, .356, 'DarkMetal'), (-.085, .356, 'Copper'), (-.045, .400, 'Copper'),
        (.045, .400, 'Copper'), (.085, .356, 'DarkMetal'), (.18, .356, 'Copper'),
        (.22, .400, 'Copper'), (.31, .400, 'Copper'), (.35, .356, 'Paint'),
        (.46, .356, 'DarkMetal'), (.49, .377, 'GlowBlue'), (.54, .377, 'DarkMetal'),
        (.59, .354, 'Paint'), (.71, .330, 'Paint2'), (.82, .282, 'Paint2'),
        (.92, .207, 'Metal'), (.98, .111, 'Metal'), (1.00, 0, None),
    ], sides=18)
    fp.node('Body', body)
    fp.finish('bomb_emp')


def drop_tank():
    fp.reset()
    body = fp.Builder()
    axial_skin(body, [
        (-2.50, 0, 'Metal'), (-2.46, .074, 'Paint2'), (-2.27, .154, 'Paint2'),
        (-2.02, .239, 'Paint'), (-1.67, .331, 'Paint'), (-1.13, .410, 'Paint'),
        (-.57, .449, 'Panel'), (-.49, .450, 'Paint'), (.68, .450, 'Paint'),
        (1.27, .425, 'Paint'), (1.72, .358, 'Paint'), (2.04, .268, 'Paint2'),
        (2.29, .175, 'Paint2'), (2.44, .085, 'Paint2'), (2.50, 0, None),
    ])
    fins(body, [(.143, -1.68, .56, .016), (.435, -1.97, .24, .008)], ('Paint2',))
    fp.node('Body', body)
    fp.finish('drop_tank')


if __name__ == '__main__':
    msl_air()
    msl_ground()
    rocket_pod()
    rocket()
    bomb_standard()
    bomb_guided()
    bomb_emp()
    drop_tank()
