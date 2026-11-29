"""Five original waist-up character models for Packet Squadron."""
import math
import os
import sys

import bmesh
from mathutils import Vector

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ART, 'gpt-kit'))
os.environ.setdefault('FP_OUT', os.path.join(ART, 'out'))
import fpkit as fp


TAU = math.tau
NECK = (0, -.011, .531)


def material(name, color, rough=.7, metal=0, emit=0, alpha=1):
    return fp.mat(name, color, rough, metal, emit, alpha)


def gaussian(value, centre, width):
    return math.exp(-((value - centre) / width) ** 2)


def section(rows, z):
    """Interpolate a dimensioned horizontal section using Hermite slopes."""
    if z <= rows[0][0]:
        return rows[0][1:]
    if z >= rows[-1][0]:
        return rows[-1][1:]
    for i, (low, high) in enumerate(zip(rows, rows[1:])):
        if z <= high[0]:
            break
    before = rows[max(i - 1, 0)]
    after = rows[min(i + 2, len(rows) - 1)]
    span = high[0] - low[0]
    t = (z - low[0]) / span
    result = []
    for j in range(1, len(low)):
        start = (high[j] - before[j]) * span / (high[0] - before[0])
        end = (after[j] - low[j]) * span / (after[0] - low[0])
        result.append((1 - t)**2 * ((1 + 2*t)*low[j] + t*start)
                      + t*t * ((3 - 2*t)*high[j] + (t - 1)*end))
    return result


def ellipse(builder, rows, mat, sides=24, shape=1):
    """Rows are (z, width radius, depth radius, centre Y)."""
    rings = []
    for z, width, depth, cy in rows:
        ring = []
        for i in range(sides):
            a = TAU * i / sides
            c, s = math.cos(a), math.sin(a)
            ring.append((width * math.copysign(abs(c)**shape, c),
                         cy + depth * math.copysign(abs(s)**shape, s), z))
        rings.append(ring)
    builder.skin(rings, mat)


def tube(builder, points, radius, mat, sides=8, guide=(0, 1, 0)):
    """Sweep round stock through centreline points using a fixed frame guide."""
    points = [Vector(p) for p in points]
    reference = Vector(guide)
    rings = []
    for i, point in enumerate(points):
        tangent = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
        u = reference.cross(tangent).normalized()
        v = tangent.cross(u)
        r = radius if isinstance(radius, (float, int)) else radius[i]
        rings.append([point + r * (u * math.cos(TAU*k/sides) + v * math.sin(TAU*k/sides))
                      for k in range(sides)])
    builder.skin(rings, mat)


def ball(builder, loc, radii, mat, sides=12, rings=7):
    builder.sphere(1, loc, mat, scale=radii, segments=sides, rings=rings)


def curved_disc(builder, outline, centre, depth, mat, rings=2):
    """An oval or polygon on a continuous depth surface, facing forward."""
    cx, cz = centre
    layers = [[(x, depth(x, z), z) for x, z in outline]]
    for i in range(rings - 1, -1, -1):
        t = i / rings
        layer = [(cx + t*(x-cx), cz + t*(z-cz)) for x, z in outline]
        layers.append([(x, depth(x, z), z) for x, z in layer])
    builder.skin(layers, mat, caps=False)


def lens_rim(builder, outline, depth, mat, width=.004):
    outer, bevel, inner, back = [], [], [], []
    cx = sum(x for x, _ in outline) / len(outline)
    cz = sum(z for _, z in outline) / len(outline)
    for x, z in outline:
        radius = math.hypot(x - cx, z - cz)
        dx, dz = (x - cx) / radius * width, (z - cz) / radius * width
        y = depth(x, z)
        outer.append((x + dx, y - .002, z + dz))
        bevel.append((x + .5*dx, y + .003, z + .5*dz))
        inner.append((x - .42*dx, y + .002, z - .42*dz))
        back.append((x - .42*dx, y - .004, z - .42*dz))
    builder.skin([outer, bevel, inner, back, outer], mat, caps=False)


class Jacket:
    sides = 24

    def __init__(self, builder, fabric, width, depth, shoulders):
        self.builder = builder
        rows = [(0, .227*width, .157*depth, 0),
                (.025, .230*width, .163*depth, -.002),
                (.105, .244*width, .174*depth, -.003),
                (.208, .275*width, .191*depth, -.004),
                (.314, .303*width, .200*depth, -.003),
                (.387, .290*width, .195*depth, -.007),
                (.436+shoulders, .246*width, .170*depth, -.013),
                (.474+shoulders, .173*width, .130*depth, -.017),
                (.497+shoulders, .101, .091, -.014),
                (.512+shoulders, .072, .070, -.011)]
        heights = sorted({row[0] for row in rows}
                         | {(rows[i][0]+rows[i+1][0])/2 for i in (2,3,4,5,6)})
        self.rows = [(z, *section(rows,z)) for z in heights]
        quarter = [TAU*i/self.sides for i in range(self.sides//4+1)]
        self.quarter = [(max(0,math.cos(a))**.83,max(0,math.sin(a))**.83) for a in quarter]
        ellipse(builder, self.rows, fabric, sides=self.sides, shape=.83)

    def dimensions(self, z):
        for low, high in zip(self.rows,self.rows[1:]):
            if z <= high[0]:
                break
        t = max(0,min(1,(z-low[0])/(high[0]-low[0])))
        return [a+t*(b-a) for a,b in zip(low[1:],high[1:])]

    def front(self, x, z):
        width, depth, cy = self.dimensions(z)
        u = min(1, abs(x)/width)
        for (ax,ay), (bx,by) in zip(self.quarter,self.quarter[1:]):
            if u >= bx:
                break
        return cy + depth*(ay+(by-ay)*(ax-u)/(ax-bx))

    def seam(self, path, mat, radius=.0026):
        samples = []
        for (ax, az), (bx, bz) in zip(path, path[1:]):
            steps = max(1, math.ceil(math.hypot(bx-ax,bz-az)/.037))
            samples.extend((ax+(bx-ax)*i/steps, az+(bz-az)*i/steps) for i in range(steps))
        x, z = path[-1]
        samples.append((x,z))
        points = [(x, self.front(x,z)+.001, z) for x,z in samples]
        tube(self.builder, points, radius, mat, sides=5)

    def panel(self, rows, mat, lift=.0045, backing=-.004):
        """A sewn-on facing following the curvature of the cloth."""
        samples = []
        for (az, al, ar), (bz, bl, br) in zip(rows, rows[1:]):
            steps = max(1, math.ceil((bz-az)/.043))
            for i in range(steps):
                t = i/steps
                samples.append((az+t*(bz-az), al+t*(bl-al), ar+t*(br-ar)))
        samples.append(rows[-1])
        across = max(2, math.ceil(max(right-left for _,left,right in rows)/.051))
        front, back = [], []
        for z, left, right in samples:
            xs = [left + (right-left)*k/across for k in range(across+1)]
            front.append([(x, self.front(x,z)+lift, z) for x in xs])
            back.append([(x, self.front(x,z)+backing, z) for x in xs])
        loops = [a + list(reversed(b)) for a, b in zip(front, back)]
        self.builder.skin(loops, mat)

    def pocket(self, x, z, width, height, mat, trim, lift=.0045):
        half = width/2
        self.panel([(z-height, x-.75*half, x+.75*half),
                    (z-height+.012, x-half, x+half),
                    (z-.018, x-half, x+half), (z, x-half, x+half)], mat, lift)
        points = [(x+half*k/3, self.front(x+half*k/3, z-.012)+lift, z-.012)
                  for k in range(-3, 4)]
        tube(self.builder, points, .0032, trim, sides=5)

    def yoke(self, mat, width):
        """Long sleeve seams cross the deltoid and turn toward the back."""
        for sign in (-1, 1):
            points = []
            for i in range(9):
                a = -1.14 + 2.28*i/8
                z = .241 + .157*math.cos(a)**1.6
                rx, ry, cy = self.dimensions(z)
                j = abs(a)*self.sides/TAU
                index = int(j)
                t = j-index
                ax,ay = self.quarter[index]
                bx,by = self.quarter[index+1]
                points.append((sign*(rx+.001)*(ax+t*(bx-ax)),
                               cy+(ry+.001)*math.copysign(ay+t*(by-ay),a), z))
            tube(self.builder, points, width, mat, sides=5, guide=(1, 0, 0))


def collar(builder, mat, z, width, depth, rise=.047):
    ellipse(builder, [(z, width+.019, depth+.018, -.011),
                      (z+.015, width+.008, depth+.008, -.011),
                      (z+rise-.007, width, depth, -.011),
                      (z+rise, width-.004, depth-.004, -.011),
                      (z+rise-.003, width-.010, depth-.010, -.011),
                      (z+.011, width-.012, depth-.012, -.011)], mat, sides=16)


class Face:
    """A single facial surface with continuous cheeks, sockets, nose and chin."""
    levels = (.550, .559, .574, .600, .637, .668, .695, .722, .749,
              .777, .801, .822, .839, .850, .854)

    def __init__(self, widths, jaw, nose, mouth, smile, eye, brow):
        centres = (.041, .040, .029, .014, .003, -.002, -.005, -.006,
                   -.007, -.009, -.011, -.013, -.017, -.018, -.018)
        fronts = (.032, .058, .077, .091, .103, .106, .105, .108,
                  .108, .104, .093, .079, .056, .033, .003)
        backs = (.034, .045, .060, .077, .094, .103, .108, .110,
                 .112, .108, .100, .085, .063, .036, .003)
        self.rows = [(z, w, cy, f + jaw*gaussian(z, .585, .036), b)
                     for z, w, cy, f, b in zip(self.levels, widths, centres, fronts, backs)]
        self.nose = nose
        self.mouth = mouth
        self.smile = smile
        self.eye = eye
        self.brow = brow

    def relief(self, x, z):
        x = abs(x)
        bridge, tip, wings = self.nose
        return (
            bridge * gaussian(x, 0, .016) * gaussian(z, .704, .039)
            + tip * gaussian(x, 0, .022) * gaussian(z, .671, .016)
            + .014 * gaussian(x, wings, .013) * gaussian(z, .658, .009)
            + .009 * gaussian(x, .057, .031) * gaussian(z, .680, .024)
            - .013 * gaussian(x, .046, .028) * gaussian(z, .714, .017)
            + .008 * gaussian(x, .047, .037) * gaussian(z, .738, .012)
            + .009 * gaussian(x, 0, .042) * gaussian(z, .624, .018)
            + .008 * gaussian(x, 0, .042) * gaussian(z, .579, .016))

    def point(self, angle, z, width, cy, front, back):
        x, c = width * math.sin(angle), math.cos(angle)
        y = cy + c*(front if c >= 0 else back)
        return x, y + max(0, c)**2 * self.relief(x, z), z

    def front(self, x, z):
        width, cy, front, back = section(self.rows, z)
        angle = math.asin(max(-1, min(1, x/width)))
        return self.point(angle, z, width, cy, front, back)[1]

    def mesh(self, builder, mat):
        # More rings through the lips, nose and eye sockets than at the scalp.
        heights = (.550,.559,.574,.588,.600,.612,.620,.628,.638,.648,.656,
                   .664,.672,.680,.689,.698,.706,.714,.722,.731,.741,.751,
                   .765,.780,.799,.821,.839,.850,.854)
        angles = ([-math.pi/2+math.pi*i/30 for i in range(30)]
                  + [math.pi/2+math.pi*i/6 for i in range(6)])
        rings = []
        for z in heights:
            profile = section(self.rows, z)
            rings.append([self.point(a,z,*profile) for a in angles])
        builder.skin(rings, mat)
        ellipse(builder, [(.481, .056, .053, -.012), (.517, .058, .056, -.011),
                          (.551, .058, .058, -.002), (.578, .066, .061, .004)],
                mat, sides=20)

    def details(self, builder, skin, lip, dark, white, iris, brows, age=False):
        self.mesh(builder, skin)
        for side in (-1, 1):
            self.eye_detail(builder, side, dark, white, iris, brows)
        half = self.mouth
        for lower in (False, True):
            rings = []
            for i in range(13):
                u = -1 + i/6
                x = half*u
                z = .622 + self.smile*u*u + .0018*u
                fullness = max(0, 1-u*u)**.65
                dz = -.009*fullness if lower else (.006+.003*gaussian(abs(u), .30, .23))*fullness
                ring = []
                for j in range(4):
                    v = j/3
                    h = z + dz*v
                    y = self.front(x, h) + (.002 + .0055*math.sin(math.pi*v))*fullness
                    ring.append((x, y, h))
                rings.append(ring)
            builder.skin(list(reversed(rings)) if lower else rings, lip, closed=False)
        smile = []
        for i in range(13):
            u = -1 + i/6
            x, z = half*u, .622 + self.smile*u*u + .0018*u
            smile.append((x, self.front(x,z)+.0024, z))
        tube(builder, smile, [.00065+.00115*math.sin(math.pi*i/12) for i in range(13)],
             dark, sides=5)
        for side in (-1, 1):
            centre = self.nose[2]*side
            points = [(centre+side*dx, .657+dz)
                      for dx, dz in ((-.005, -.001), (-.002, .001), (.002, .0014), (.006, -.0004))]
            tube(builder, [(x, self.front(x,z)+.0001, z) for x,z in points],
                 [.0007, .0016, .0014, .00065], lip, sides=5)
        if age:
            for side in (-1, 1):
                for line in range(2):
                    points = [(side*(.068+.004*i), .711-.006*line-.002*i) for i in range(4)]
                    tube(builder, [(x, self.front(x,z)+.0004, z) for x,z in points],
                         [.0006, .0012, .001, .0005], lip, sides=5)

    def eye_detail(self, builder, side, dark, white, iris, brows):
        width, height, tilt = self.eye
        cx, cz = .045*side, .714

        def point(a):
            u = math.cos(a)
            x = cx + side*width*u
            z = cz + tilt*u + height*math.sin(a)*(.93 if a < math.pi else .72)
            return x, z

        def depth(x, z):
            u = (x-cx)/(side*width)
            v = (z-cz-tilt*u)/height
            return self.front(x,z) + .0021 + .0065*max(0, 1-u*u-v*v)

        outline = [point(TAU*i/16) for i in range(16)]
        curved_disc(builder, outline if side < 0 else outline[::-1], (cx,cz), depth, white)
        for upper in (True, False):
            angles = [math.pi*i/6 + (0 if upper else math.pi) for i in range(7)]
            lid = []
            for a in angles:
                x, z = point(a)
                lid.append((x, depth(x,z)-.0006, z))
            thick = .0026 if upper else .0017
            tube(builder, lid, [.0012+thick*math.sin(math.pi*i/6) for i in range(7)],
                 dark if upper else brows[1], sides=5)
        px, pz = cx - side*.002, cz + .001
        for w, h, lift, mat in ((.010, .0074, .0009, iris),
                                (.0047, .0052, .0017, dark)):
            ellipse_xz = [(px+w*math.cos(-TAU*i/12), pz+h*math.sin(-TAU*i/12)) for i in range(12)]
            curved_disc(builder, ellipse_xz, (px,pz), lambda x,z: depth(x,z)+lift, mat, rings=1)
        x, z = px-.0025, pz+.0027
        ball(builder, (x,depth(x,z)+.0019,z), (.0018,.0011,.0017), white, sides=6, rings=3)
        arch, slant, weight, lift = self.brow
        path = []
        for i in range(8):
            u = -1 + 2*i/7
            x = cx + side*.032*u
            z = cz + .023 + lift*side + arch*(1-u*u) + slant*u
            path.append((x, self.front(x,z)+.0015, z))
        tube(builder, path, [.0014+weight*math.sin(math.pi*i/7)**.65 for i in range(8)],
             brows[0], sides=6)


COMMANDER = Face(
    (.030,.050,.068,.084,.097,.100,.103,.105,.105,.104,.097,.085,.065,.042,.004),
    .006, (.023,.037,.018), .035, .005, (.025,.010,-.002), (.006,-.004,.004,.001))
MECHANIC = Face(
    (.035,.054,.072,.091,.105,.112,.111,.109,.107,.102,.094,.079,.058,.036,.004),
    -.003, (.014,.035,.022), .044, .012, (.026,.011,.002), (.009,.002,.0045,.001))
RADIO = Face(
    (.022,.039,.055,.073,.086,.096,.100,.099,.098,.097,.091,.078,.058,.038,.004),
    -.007, (.018,.027,.016), .034, .008, (.026,.012,.004), (.011,.004,.0035,.001))
WINGMAN = Face(
    (.029,.049,.069,.092,.098,.098,.100,.099,.098,.097,.091,.078,.060,.037,.004),
    .009, (.017,.034,.017), .037, .008, (.025,.011,.003), (.005,.007,.004,.003))


def crown(builder, face, cut, height, padding, mat):
    """Fit a shell over the scalp with a shaped hairline or helmet opening."""
    steps, sides = 9, 24
    angles = [TAU*i/sides for i in range(sides)]
    rings = []
    for j in range(steps + 1):
        t = j/steps
        ring = []
        for a in angles:
            c, s = math.cos(a), math.sin(a)
            edge = cut(c)
            z = edge + t*(.854-edge)
            w, cy, f, b = section(face.rows, z)
            pad = padding*(.72+.28*math.sin(math.pi*t))*math.sqrt(1-t)
            y = cy + c*((f if c >= 0 else b)+pad)
            x = (w+pad)*s
            zz = z + height*math.sin(t*math.pi/2)
            ring.append((x,y,zz))
        rings.append(ring)
    # Roll the lower edge back into the underlying head and close the tip.
    inside = [(x*.90, -.014+(y+.014)*.87, z+.004) for x,y,z in rings[0]]
    tip = [(0, -.018, .854+height+.0008)] * sides
    builder.skin([inside]+rings+[tip], mat)
    return rings


def edge_binding(builder, edge, mat, radius):
    """A closed sweep with no coincident end caps."""
    points = [Vector(p) for p in edge]
    rings = []
    for i, point in enumerate(points):
        tangent = (points[(i+1) % len(points)]-points[i-1]).normalized()
        u = tangent.cross(Vector((0,0,1))).normalized()
        v = tangent.cross(u)
        rings.append([point + radius*(u*math.cos(TAU*k/5)+v*math.sin(TAU*k/5))
                      for k in range(5)])
    builder.skin(rings+[rings[0]], mat, caps=False)


def brim(builder, height, length, width, mat):
    rings = []
    for i in range(15):
        t = (i-7)/7
        x = width*t
        inside = .019 + .078*math.sqrt(max(0, 1-(x/(width*1.13))**2))
        reach = length*(.10+.90*max(0, 1-t*t)**.72)
        z = height-.012*t*t
        rings.append([(x*.96,inside,z+.004), (x,inside+reach*.60,z+.007),
                      (x,inside+reach,z-.001), (x,inside+reach-.003,z-.008),
                      (x,inside+reach*.53,z-.006), (x*.96,inside,z-.005)])
    builder.skin(rings, mat)


def headset(builder, shell, pad, metal, large=False):
    y = -.032 if large else -.021
    z = .701 if large else .711
    span = .129 if large else .121
    height = .208 if large else .184
    arc = [(span*math.cos(math.pi*i/12), y, z+height*math.sin(math.pi*i/12))
           for i in range(13)]
    tube(builder, arc, .009 if large else .0065, shell, sides=6)
    for side in (-1, 1):
        x = span*side
        bearing = (0, side*math.pi/2, 0)
        r = .050 if large else .038
        profile = [(r*.79,-.023), (r*.99,-.015), (r,.005), (r*.93,.021), (r*.76,.028)]
        builder.lathe(profile, pad, loc=(x,y,z), rot=bearing, segments=12)
        builder.lathe([(r*.79,.023), (r*.82,.030), (r*.75,.037), (r*.63,.041)],
                      shell, loc=(x,y,z), rot=bearing, segments=12)
        builder.cylinder(r*.42, .006, (x+side*.042,y,z), metal, rot=bearing, segments=12)


def boot_mic(builder, shell, pad, side):
    path = [(side*.139,.003,.693), (side*.141,.023,.675),
            (side*.127,.059,.654), (side*.093,.100,.635),
            (side*.064,.111,.632)]
    tube(builder, path, .0036, shell)
    ball(builder, (side*.058,.112,.632), (.016,.008,.007), pad, sides=10, rings=5)


def place_character(body, head, visor, visor_pivot, neck=NECK):
    torso = fp.node('Body', body)
    skull = fp.node('Head', head, pivot=neck, parent=torso)
    fp.node('Visor', visor, pivot=visor_pivot, parent=skull)


def char_commander():
    fp.reset()
    uniform = material('SlateUniform', '#2e414e')
    trim = material('WovenTrim', '#212d36')
    cloth = material('CapFelt', '#465968')
    dark = material('Graphite', '#27282b')
    skin = material('Skin', '#aa735c', .66)
    lip = material('WarmSkin', '#935b50')
    hair = material('ChestnutHair', '#593b30', .62)
    white = material('EyeIvory', '#e0d5bf', .42)
    iris = material('Iris', '#54645c', .36)
    amber = material('AmberCollarTab', '#c58b48')

    body, head, visor = fp.Builder(), fp.Builder(), fp.Builder()
    jacket = Jacket(body, uniform, .90, .99, -.006)
    jacket.yoke(trim, .0024)
    collar(body, trim, .487, .063, .066, .048)
    jacket.panel([(.047,-.016,.016), (.230,-.017,.016),
                  (.397,-.018,.015), (.498,-.017,.013)], trim)
    jacket.seam([(.005,.055),(.005,.184),(.005,.308),(.004,.418),(.003,.487)],
                cloth, .0020)
    for x in (-.104, .104):
        jacket.pocket(x, .345, .089, .078, uniform, cloth)
    body.box((.025, .008, .016), (.024, .058, .514), amber,
             rot=(0, 0, -.32), bevel=.002)

    face = Face(
        (.028,.045,.063,.076,.088,.096,.101,.103,.104,.103,.096,.083,.064,.042,.004),
        -.003, (.020,.030,.017), .035, .005,
        (.027,.012,.002), (.010,.002,.002,.0005))
    face.details(head, skin, lip, dark, white, iris, (hair, lip))
    # Taper the neck into the jaw, below the separately modelled facial details.
    for vert in head.bm.verts:
        blend = max(0, min(1, (.590 - vert.co.z) / .039))
        scale = 1 - .19 * blend
        vert.co.x *= scale
        vert.co.y = -.011 + (vert.co.y + .011) * scale

    # A high side part drops into fuller temple sections and a gathered nape.
    hairline = [(-math.pi,.603), (-1.37,.603), (-1.18,.630),
                (-.98,.672), (-.79,.721), (-.59,.754), (-.39,.770),
                (-.20,.784), (0,.800), (.20,.817), (.39,.800),
                (.59,.777), (.79,.741), (.98,.694), (1.18,.641),
                (1.57,.607), (math.pi,.603)]
    hair_rings = []
    for t in (0, .10, .23, .41, .62, .81, 1):
        ring = []
        for i in range(32):
            angle = -math.pi + TAU*i/32
            c, s = math.cos(angle), math.sin(angle)
            edge, = section(hairline, angle)
            z = edge + t*(.854-edge)
            x, y, _ = face.point(angle, z, *section(face.rows, z))
            fullness = (.012 + .012*s*s) * (1-t)**.85
            ring.append((x + s*fullness, y + c*fullness, z + .006*t))
        hair_rings.append(ring)
    tucked_edge = [(x*.88, -.014 + (y+.014)*.88, z+.004)
                   for x, y, z in hair_rings[0]]
    head.skin([tucked_edge] + hair_rings, hair)
    ball(head, (.106, -.106, .607), (.059, .054, .050), hair, sides=14, rings=8)

    cap = crown(head, face, lambda c: .783+.035*c, .033, .022, cloth)
    edge_binding(head, cap[0], trim, .0032)
    bill = []
    for i in range(-4, 5):
        x, y, z = cap[0][i]
        reach = .039*(1-(i/4)**2) + .005
        bill.append([(x*.97, y-.008, z+.002), (x, y+.55*reach, z+.002),
                     (x, y+reach, z-.005), (x, y+reach-.002, z-.009),
                     (x, y+.55*reach, z-.004), (x*.97, y-.008, z-.003)])
    visor.skin(bill, trim)
    headset(head, trim, dark, cloth)
    boot_mic(head, trim, dark, -1)
    place_character(body, head, visor, (0, cap[0][0][1], cap[0][0][2]))
    fp.finish('char_commander')


def char_mechanic():
    fp.reset()
    sleeves = material('CanvasSleeves', '#924d31')
    denim = material('WorkwearTwill', '#344b51')
    cap = material('DuckCotton', '#806044')
    metal = material('BrassHardware', '#a78f64', .41, .58)
    dark = material('Gasket', '#342826')
    skin = material('Skin', '#c28b65', .65)
    lip = material('WarmSkin', '#9a5746')
    white = material('EyeIvory', '#efdeca', .43)
    iris = material('Iris', '#64533a', .38)
    glass = material('Glass', '#9b6639', .23, .42)
    body, head, visor = fp.Builder(), fp.Builder(), fp.Builder()
    jacket = Jacket(body, sleeves, 1.01, 1.02, -.003)
    jacket.yoke(cap, .0034)
    collar(body, sleeves, .473, .076,.071, .053)
    jacket.panel([(.014,-.141,.141),(.135,-.160,.160),(.249,-.142,.142),
                  (.347,-.117,.117),(.386,-.095,.095)], denim)
    for side in (-1, 1):
        strap = []
        for z, x in ((.348,.099),(.390,.110),(.426,.116),(.462,.110),(.476,.103)):
            strap.append((z, side*x-.019, side*x+.019))
        jacket.panel(strap, denim, lift=.010)
        x = .110*side
        y = jacket.front(x,.364)+.015
        body.box((.035,.014,.029), (x,y,.364), metal, bevel=.004)
        body.box((.022,.005,.013), (x,y+.008,.364), dark, bevel=.002)
    jacket.pocket(0, .294, .147, .097, denim, cap, lift=.011)
    MECHANIC.details(head, skin, lip, dark, white, iris, (dark, lip))
    for side in (-1, 1):
        ball(head, (side*.105,-.007,.681), (.019,.027,.040), skin, sides=10, rings=6)
        ball(head, (side*.116,.005,.686), (.008,.016,.023), lip, sides=8, rings=5)
    cap_rings = crown(head, MECHANIC, lambda c: .747+.014*c, .030, .017, cap)
    edge_binding(head, cap_rings[0], denim, .0031)
    brim(head, .759, .095, .108, cap)
    for side in (-1,1):
        cx, cz = side*.055, .794
        outline = [(cx+.039*math.cos(-TAU*i/18), cz+.034*math.sin(-TAU*i/18))
                   for i in range(18)]

        def depth(x,z):
            return .137-.62*(z-.794)-.35*(abs(x)-.055)

        lens_rim(visor, outline, depth, dark, width=.007)
        curved_disc(visor, outline, (cx,cz),
                    lambda x,z: depth(x,z)+.0007+.008*max(0,1-((x-cx)/.039)**2
                                                        -((z-cz)/.034)**2), glass)
        tube(visor, [(side*.092,.126,.795), (side*.110,.090,.792),
                     (side*.121,.050,.785), (side*.113,.005,.775)],
             .008, denim, guide=(0,0,1))
    tube(visor, [(-.021,.143,.791),(0,.150,.798),(.021,.143,.791)], .006, metal)
    place_character(body, head, visor, (0,-.013,.775))
    fp.finish('char_mechanic')


def char_radio():
    fp.reset()
    cardigan = material('CardiganKnit', '#43574d')
    ribbing = material('RibbedKnit', '#314239')
    wrap = material('MustardWrap', '#bd8c36')
    binding = material('MustardBinding', '#785520')
    headset_pad = material('WrapBinding', '#67392f')
    shell = material('HeadsetGraphite', '#272c33', .54)
    alloy = material('OliveHardware', '#a79b77', .48, .46)
    skin = material('Skin', '#885139', .65)
    lip = material('WarmSkin', '#6b3c2d')
    white = material('EyeIvory', '#e4d2ac', .43)
    glass = material('Glass', '#d4e5df', .22, 0, 0, .18)
    body, head, visor = fp.Builder(), fp.Builder(), fp.Builder()
    jacket = Jacket(body, cardigan, .91, .97, -.007)
    jacket.yoke(ribbing, .003)
    collar(body, ribbing, .474, .081,.079, .068)
    jacket.panel([(.022,-.024,.024),(.155,-.024,.024),(.305,-.022,.022),
                  (.452,-.022,.022),(.501,-.021,.021)], ribbing)
    for z in (.152,.235,.316,.397,.457):
        body.cylinder(.008,.006, (0,jacket.front(0,z)+.008,z), alloy,
                      rot=(math.pi/2,0,0), segments=10)
    jacket.pocket(.121,.294,.081,.071, cardigan, ribbing)
    RADIO.details(head, skin, lip, shell, white, shell, (shell, lip))
    wrap_rings = crown(head, RADIO, lambda c: .676+.098*max(0,c)**1.15-.075*max(0,-c),
                       .026, .020, wrap)
    edge_binding(head, wrap_rings[0], binding, .0055)
    points = [(x*1.007,y*1.007,z) for x,y,z in wrap_rings[2][6:19]]
    tube(head, points, .003, wrap, sides=5, guide=(0,0,1))
    headset(head, shell, headset_pad, alloy, large=True)
    boot_mic(head, shell, headset_pad, 1)
    for side in (-1, 1):
        cx, cz = side*.045, .716
        outline = []
        for i in range(16):
            a = -TAU*i/16
            c, s = math.cos(a), math.sin(a)
            outline.append((cx+.034*math.copysign(abs(c)**.76,c),
                            cz+.023*math.copysign(abs(s)**.78,s)))

        def depth(x,z):
            return .132-.38*abs(x)

        lens_rim(visor, outline, depth, alloy, width=.003)
        curved_disc(visor, outline, (cx,cz), depth, glass, rings=1)
        tube(visor, [(side*.077,.106,.725),(side*.103,.067,.723),
                     (side*.117,.023,.719),(side*.124,-.006,.710)],
             .0029, shell, sides=7, guide=(0,0,1))
    tube(visor, [(-.013,.129,.722),(0,.139,.730),(.013,.129,.722)], .0028, alloy)
    place_character(body, head, visor, (0,.125,.725))
    fp.finish('char_radio')


def char_wingman():
    fp.reset()
    suit = material('SageFlightCloth', '#5b665c')
    trim = material('FlightClothTrim', '#384740')
    scarf = material('RustScarf', '#a75339')
    helmet = material('BoneComposite', '#c8c0aa', .47)
    dark = material('GraphiteSeal', '#282e34', .53)
    metal = material('HingeHardware', '#737e84', .33, .66)
    skin = material('Skin', '#cf997a', .65)
    lip = material('WarmSkin', '#9d6054')
    iris = material('Iris', '#4e635e', .36)
    glass = material('Glass', '#3e626e', .22, .27, 0, .86)
    body, head, visor = fp.Builder(), fp.Builder(), fp.Builder()
    jacket = Jacket(body, suit, .99, 1.05, .001)
    jacket.yoke(trim, .003)
    collar(body, trim, .473, .087,.079, .057)
    ellipse(body, [(.506,.082,.077,-.009),(.515,.087,.081,-.006),
                   (.528,.083,.078,-.008),(.538,.080,.076,-.009),
                   (.546,.075,.070,-.012),(.543,.068,.062,-.012),
                   (.515,.068,.065,-.011)], scarf, sides=26)
    jacket.panel([(.041,-.021,.014),(.205,-.018,.013),(.353,-.017,.015),
                  (.451,-.014,.019),(.488,-.025,.015)], trim)
    jacket.seam([(0,.042),(.001,.170),(.002,.300),(0,.414),(-.003,.475)],
                helmet, .0018)
    jacket.pocket(.134,.357,.104,.092,suit,trim)
    jacket.pocket(-.124,.323,.105,.078,suit,trim)
    jacket.panel([(.320,-.178,-.079),(.336,-.183,-.076),(.362,-.176,-.082)],
                 trim, lift=.010)
    body.box((.014,.010,.026), (-.003,jacket.front(-.003,.445)+.006,.445),
             metal, bevel=.003)
    WINGMAN.details(head, skin, lip, dark, helmet, iris, (dark, lip))

    def helmet_cut(c):
        return .670+.110*max(0,c)**3-.037*max(0,-c)

    helmet_rings = crown(head, WINGMAN, helmet_cut, .063, .036, helmet)
    edge_binding(head, helmet_rings[0], dark, .006)
    for side in (-1,1):
        rot = (0,side*math.pi/2,0)
        where = (side*.123,-.004,.735)
        head.lathe([(.043,-.014),(.048,-.006),(.041,.008),
                    (.025,.018)], dark, loc=where, rot=rot, segments=12)
        head.cylinder(.024,.008,(side*.142,-.004,.735), metal, rot=rot, segments=12)
        head.cylinder(.010,.004,(side*.147,-.004,.735), dark, rot=rot, segments=12)
    visor_rings = []
    for i in range(17):
        a = 1.55*(i/8-1)
        u = math.cos(a)
        x, y = .146*math.sin(a), -.006+.183*u
        base = .733+.025*u
        top = base+.026+.039*u
        visor_rings.append([(x,y-.006,base), (x,y+.001,base+.002),
                            (x,y+.007,base+.016), (x,y+.009,(base+top)/2),
                            (x,y+.005,top-.007), (x,y-.001,top),
                            (x,y-.007,top-.003), (x,y-.005,(base+top)/2)])
    bm = visor.bm
    rings = [[bm.verts.new(p) for p in ring] for ring in visor_rings]
    slots = [visor._mi(m) for m in (metal,glass,glass,glass,dark,dark,dark,metal)]
    faces = []
    for left,right in zip(rings,rings[1:]):
        for k, slot in enumerate(slots):
            j = (k+1) % len(slots)
            face = bm.faces.new((left[k],left[j],right[j],right[k]))
            face.material_index = slot
            face.smooth = 1 <= k <= 3
            faces.append(face)
    for ring in (list(reversed(rings[0])),rings[-1]):
        face = bm.faces.new(ring)
        face.material_index = slots[0]
        faces.append(face)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    place_character(body, head, visor, (0,-.004,.735))
    fp.finish('char_wingman')


def shard(builder, perimeter, ridge, inset, outer, facets):
    """Build a bevel-rimmed armor plate and fan its crown into planar facets."""
    centre = Vector(ridge)
    bevel = [tuple(Vector(p).lerp(centre,.105)) for p in perimeter]
    back = [(x*.88, y+inset, z*.91+ridge[2]*.09) for x,y,z in perimeter]
    bm = builder.bm
    rings = [[bm.verts.new(p) for p in ring] for ring in (back,perimeter,bevel)]
    crest = bm.verts.new(centre)
    outer_slot = builder._mi(outer)
    faces = [bm.faces.new(list(reversed(rings[0])))]
    faces[0].material_index = outer_slot
    for i in range(len(bevel)):
        j = (i+1) % len(bevel)
        for low, high in zip(rings,rings[1:]):
            face = bm.faces.new((low[i],low[j],high[j],high[i]))
            face.material_index = outer_slot
            faces.append(face)
        face = bm.faces.new((rings[-1][i],rings[-1][j],crest))
        face.material_index = builder._mi(facets[i % len(facets)])
        faces.append(face)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return bevel


def cable_path(knots, steps=4):
    result = []
    points = [Vector(p) for p in knots]
    for i, (a,b) in enumerate(zip(points,points[1:])):
        before = points[max(i-1,0)]
        after = points[min(i+2,len(points)-1)]
        for j in range(steps):
            t = j/steps
            result.append((1-t)**2 * ((1+2*t)*a + .5*t*(b-before))
                          + t*t * ((3-2*t)*b + .5*(t-1)*(after-a)))
    return result+[points[-1]]


def char_static():
    fp.reset()
    carbon = material('CarbonCore', '#23242e', .66, .22)
    shell = material('BlackenedTitanium', '#474958', .44, .66)
    edge = material('ColdEdgeAlloy', '#7f8295', .42, .72)
    ceramic = material('BruisedCeramic', '#513d60', .51, .35)
    rubber = material('CableJacket', '#252631', .71)
    braid = material('BraidedSleeve', '#555664', .60, .28)
    collars = material('GunmetalCollar', '#3d3948', .47, .62)
    glow = material('GlowPurple', '#b549ff', .29, 0, 2.6)
    body, head, visor = fp.Builder(), fp.Builder(), fp.Builder()
    # The suspension hub overlaps both the face housing and the cable roots.
    ellipse(body, [(.294,.046,.050,-.046),(.318,.080,.076,-.040),
                   (.350,.093,.083,-.036),(.384,.082,.077,-.031),
                   (.407,.065,.060,-.029)], carbon, sides=16)
    ellipse(body, [(.340,.094,.084,-.036),(.348,.098,.088,-.035),
                   (.361,.097,.087,-.034),(.370,.089,.082,-.032)],
            collars, sides=16)
    cables = (
        ((-.051,-.006,.365),(-.098,.007,.268),(-.136,.051,.174),
         (-.104,.014,.079),(-.094,0,.040),(-.094,0,.016)),
        ((.055,-.016,.373),(.117,.029,.267),(.148,.062,.176),
         (.114,.037,.078),(.094,0,.043),(.094,0,.016)),
        ((-.039,-.075,.366),(-.131,-.115,.296),(-.208,-.100,.201),
         (-.225,-.042,.138),(-.197,.019,.098)),
        ((.035,-.083,.359),(.122,-.118,.299),(.190,-.132,.224),
         (.213,-.102,.153),(.214,-.056,.117)),
        ((.006,-.068,.361),(.022,-.146,.273),(-.022,-.218,.189),
         (-.066,-.243,.102),(-.041,-.212,.058)),
        ((-.064,-.007,.351),(-.163,.033,.297),(-.238,.088,.239),
         (-.258,.066,.178),(-.242,.035,.156)),
        ((.057,.016,.353),(.165,.056,.315),(.244,.079,.257),
         (.263,.047,.197),(.252,.017,.177)))
    for i, knots in enumerate(cables):
        path = cable_path(knots, 6)
        count = len(path)
        main = i < 2
        radius = .016 if main else .011
        radii = [radius*(1-.28*j/(count-1))*(1+.10*(j%2)) for j in range(count)]
        tube(body, path, radii, rubber if i%2 else braid, sides=10, guide=(1,0,0))
        for j in (2,3,4):
            direction = (path[j+1]-path[j-1]).normalized()*.003
            body.beam(path[j]-direction,path[j]+direction,radius*1.22,collars,segments=10)
        if main:
            x,y,_ = knots[-1]
            body.lathe([(.011,0),(.015,.005),(.015,.018),(.013,.030),(.012,.035)],
                       collars, loc=(x,y,0), segments=12)
        else:
            tip, before = path[-1], path[-3]
            body.beam(before,tip,radii[-1]*1.28,collars,segments=10,radius2=radii[-1]*.88)
    ellipse(head, [(.357,.060,.055,-.032),(.385,.124,.084,-.023),
                   (.430,.167,.129,-.023),(.502,.189,.163,-.021),
                   (.588,.223,.189,-.020),(.668,.223,.166,-.024),
                   (.749,.186,.140,-.035),(.823,.132,.120,-.040),
                   (.864,.068,.075,-.040),(.877,.026,.043,-.046)],
            carbon, sides=12, shape=.82)
    # Split cheek and brow plates key into the housing beneath their visible bevels.
    shard(head, [(-.269,.077,.655),(-.233,.092,.777),(-.113,.041,.883),
                 (.021,.088,.828),(.094,.147,.704),(.013,.204,.669),
                 (-.130,.186,.671)],
          (-.091,.201,.789), -.065, edge, (shell,shell,ceramic,shell,edge,ceramic,shell))
    shard(head, [(.028,.062,.857),(.154,.027,.905),(.257,.015,.810),
                 (.291,.065,.693),(.197,.147,.670),(.116,.153,.700)],
          (.170,.173,.788), -.065, edge, (shell,ceramic,shell,edge,shell))
    shard(head, [(-.290,.066,.601),(-.163,.163,.577),(-.021,.202,.567),
                 (.022,.125,.475),(-.066,.108,.399),(-.209,.084,.454)],
          (-.140,.178,.506), -.077, shell, (ceramic,shell,edge,shell))
    shard(head, [(.025,.199,.567),(.162,.174,.579),(.283,.078,.611),
                 (.234,.060,.503),(.115,.125,.421),(.034,.128,.481)],
          (.126,.186,.522), -.078, edge, (shell,shell,ceramic,shell))
    for side in (-1,1):
        shard(head, [(side*.194,.002,.735),(side*.320,-.081,.779),
                     (side*.350,-.042,.668),(side*.283,.033,.538),
                     (side*.180,.034,.522),(side*.162,-.088,.614)],
              (side*.277,.016,.647), -.094, shell, (ceramic,shell,edge,shell))
        rear_crest = Vector((side*.155,-.249,.675))
        rear_edge = shard(head, [(side*.068,-.190,.828),(side*.200,-.172,.810),
                                 (side*.265,-.135,.705),(side*.216,-.157,.586),
                                 (side*.136,-.182,.463),(side*.056,-.188,.552)],
                          rear_crest, .088, shell, (shell,edge,ceramic,shell))
        left, right = Vector(rear_edge[2]), Vector(rear_edge[3])
        for offset in (.21,.33,.45,.57):
            a = left.lerp(rear_crest,offset)
            b = right.lerp(rear_crest,offset)
            points = [a.lerp(b,t)+Vector((0,-.001,0)) for t in (.25,.75)]
            tube(head, points, .0027, collars, sides=6)
    # One continuous luminous strip, with a chamfered black recess behind it.
    track = [(-.293,.064,.624,.018),(-.252,.130,.621,.027),
             (-.178,.175,.620,.029),(-.091,.204,.616,.026),
             (0,.222,.613,.025),(.098,.208,.619,.026),
             (.182,.176,.626,.026),(.250,.129,.632,.023),(.295,.058,.639,.016)]
    frames, light = [], []
    for x,y,z,h in track:
        frames.append([(x,y-.036,z-h-.009),(x,y-.036,z+h+.010),
                       (x,y-.004,z+h+.006),(x,y+.003,z+h),
                       (x,y+.003,z-h),(x,y-.004,z-h-.006)])
        light.append([(x,y+.001,z-h+.004),(x,y+.001,z+h-.004),
                      (x,y+.011,z+h-.008),(x,y+.012,z-h+.008)])
    head.skin(frames, carbon, smooth=False)
    visor.skin(light, glow)
    place_character(body, head, visor, (0,.198,.621), neck=(0,-.033,.382))
    fp.finish('char_static')


if __name__ == '__main__':
    char_commander()
    char_mechanic()
    char_radio()
    char_wingman()
    char_static()
