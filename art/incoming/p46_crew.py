"""Four standing squadron crew members for Packet Squadron."""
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

    def __init__(self, builder, fabric, width, depth, shoulders, long_hem=False):
        self.builder = builder
        self.fabric = builder._mi(fabric)
        self.faces = []
        self.shoulder_edges = set()
        rows = [(0, .227*width, .157*depth, 0),
                (.025, .230*width, .163*depth, -.002),
                (.105, .244*width, .174*depth, -.003),
                (.208, .275*width-.025, .191*depth, -.004),
                (.314, .303*width-.070, .200*depth, -.003),
                (.387, .290*width-.087, .195*depth, -.007),
                (.436+shoulders, .246*width-.049, .170*depth, -.013),
                (.474+shoulders, .173*width, .130*depth, -.017),
                (.497+shoulders, .101, .091, -.014),
                (.512+shoulders, .072, .070, -.011)]
        if long_hem:
            rows = [(-.160,.290*width,.180*depth,-.008),
                    (-.144,.287*width,.177*depth,-.010),
                    (-.105,.270*width,.170*depth,-.010),
                    (-.052,.247*width,.158*depth,-.008)] + rows
        sample_rows = range(6, 11) if long_hem else range(2, 7)
        heights = sorted({row[0] for row in rows}
                         | {(rows[i][0]+rows[i+1][0])/2 for i in sample_rows})
        self.rows = [(z, *section(rows,z)) for z in heights]
        quarter = [TAU*i/self.sides for i in range(self.sides//4+1)]
        self.quarter = [(max(0,math.cos(a))**.83,max(0,math.sin(a))**.83) for a in quarter]
        # Leave two armholes in the torso and use their vertices for the sleeves.
        root = heights.index(.436+shoulders)
        rings = [[builder.bm.verts.new(point) for point in
                  shaped_ring(z, 0, cy, w, d, self.sides, power=.83)]
                 for z, w, d, cy in self.rows]
        for i, (lower, upper) in enumerate(zip(rings, rings[1:])):
            for k in range(self.sides):
                if root <= i < root+2 and (k+2) % (self.sides//2) < 4:
                    continue
                j = (k+1) % self.sides
                self.cloth_face((lower[k], lower[j], upper[j], upper[k]))
        self.cloth_face(list(reversed(rings[0])), smooth=False)
        self.cloth_face(rings[-1], smooth=False)
        for vert in rings[root+1]:
            if not vert.link_edges:
                builder.bm.verts.remove(vert)

        # Walk from the top over the front, underarm and back of each opening.
        outline = ((2,0), (2,1), (2,2), (1,2), (0,2), (0,1),
                   (0,0), (0,-1), (0,-2), (1,-2), (2,-2), (2,-1))
        self.armholes = {
            side: [rings[root+i][(centre+side*k) % self.sides] for i, k in outline]
            for side, centre in ((1, 0), (-1, self.sides//2))
        }

    def cloth_face(self, verts, smooth=True):
        face = self.builder.bm.faces.new(verts)
        face.material_index = self.fabric
        face.smooth = smooth
        self.faces.append(face)
        return face

    def attach_sleeve(self, side, rings):
        lower = self.armholes[side]
        for i, ring in enumerate(rings):
            upper = [self.builder.bm.verts.new(point) for point in ring]
            for k in range(len(lower)):
                j = (k+1) % len(lower)
                face = self.cloth_face((lower[k], lower[j], upper[j], upper[k]))
                if i < 2:
                    self.shoulder_edges.update(face.edges)
            lower = upper
        self.cloth_face(lower, smooth=False)

    def smooth_shoulders(self, mesh):
        # fp.node marks steep angles sharp, even across the continuous cloth.
        sharp = mesh.attributes.get('sharp_edge')
        if sharp is not None:
            self.builder.bm.edges.index_update()
            for edge in self.shoulder_edges:
                sharp.data[edge.index].value = False
            mesh.update()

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


MECHANIC = Face(
    (.035,.054,.072,.091,.105,.112,.111,.109,.107,.102,.094,.079,.058,.036,.004),
    -.003, (.014,.035,.022), .044, .012, (.026,.011,.002), (.009,.002,.0045,.001))
RADIO = Face(
    (.022,.039,.055,.073,.086,.096,.100,.099,.098,.097,.091,.078,.058,.038,.004),
    -.007, (.018,.027,.016), .034, .008, (.026,.012,.004), (.011,.004,.0035,.001))
WINGMAN = Face(
    (.029,.049,.069,.092,.098,.098,.100,.099,.098,.097,.091,.078,.060,.037,.004),
    .009, (.017,.034,.017), .037, .008, (.025,.011,.003), (.005,.007,.004,.003))


def crown(builder, face, cut, height, padding, mat, lined=False, steps=9, sides=24):
    """Fit a shell over the scalp with a shaped hairline or helmet opening."""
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
    if lined:
        lining = [[(x*.88, -.018+(y+.018)*.88, z+.009-.018*j/steps)
                   for x,y,z in ring] for j,ring in enumerate(rings)]
        inner_tip = [(0, -.018, .854+height-.014)] * sides
        builder.skin([inner_tip]+list(reversed(lining[::2]))+rings+[tip], mat, caps=False)
    else:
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


def shaped_ring(z, x, y, width, depth, sides, phase=0, fold=0, power=1):
    ring = []
    for i in range(sides):
        a = TAU * i / sides
        c, s = math.cos(a), math.sin(a)
        drape = 1 + fold * (.67*math.cos(5*a+phase) + .33*math.sin(3*a-phase))
        ring.append((x + width*drape*math.copysign(abs(c)**power, c),
                     y + depth*drape*math.copysign(abs(s)**power, s), z))
    return ring


def transform(builder, offset, scale):
    for vert in builder.bm.verts:
        for axis in range(3):
            vert.co[axis] = offset[axis] + scale[axis]*vert.co[axis]


def shoe(builder, x, y, toe_out, upper, sole, welt):
    # The bottom and upper share edges with the welt, including at the toe.
    outline = ((.000,.144), (.035,.136), (.059,.110), (.066,.072),
               (.059,.026), (.048,-.036), (.047,-.085), (.034,-.118),
               (.000,-.126), (-.033,-.116), (-.047,-.087), (-.049,-.041),
               (-.055,.009), (-.060,.063), (-.053,.111), (-.032,.138))
    profile = ((0,.93,0,0), (.006,1,0,0), (.023,1,0,0), (.029,.98,0,0),
               (.038,.97,0,.011),
               (.066,.76,-.026,.032), (.087,.74,-.044,.022),
               (.124,.72,-.049,0), (.134,.68,-.049,0))
    rings = []
    c, s = math.cos(toe_out), math.sin(toe_out)
    for z, width, shift, arch in profile:
        ring = []
        for u, v in outline:
            at_ankle = z >= .087
            py = shift + v*(.43 if at_ankle else (1 if z < .039 else .93))
            px = width*u
            dz = arch*gaussian(v, -.016, .073)
            ring.append((x+c*px-s*py, y+s*px+c*py, z+dz))
        rings.append(ring)
    bm = bmesh.new()
    slots = [builder._mi(m) for m in (sole, welt, upper)]
    loops = [[bm.verts.new(p) for p in ring] for ring in rings]
    bm.faces.new(loops[0]).material_index = slots[0]
    bm.faces.new(list(reversed(loops[-1]))).material_index = slots[2]
    for i, (low, high) in enumerate(zip(loops, loops[1:])):
        for j in range(len(low)):
            k = (j+1) % len(low)
            face = bm.faces.new((low[j], high[j], high[k], low[k]))
            face.material_index = slots[0 if i < 2 else 1 if i == 2 else 2]
            face.smooth = i >= 3
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    builder._merge(bm, None)
    return x + .049*s, y - .049*c


def skirt(builder, cloth, trim, waist, ankles, sway):
    # A continuous A-line skirt, with shallow folds opening toward the hem.
    rows = ((.117,.247,.157,.002,1), (.122,.247,.158,.002,1),
            (.146,.245,.157,.003,.94), (.217,.239,.152,.006,.83),
            (.315,.229,.144,.004,.66), (.424,.217,.137,.001,.51),
            (.535,.215,.134,-.004,.37), (.661,.211,.130,-.007,.24),
            (.771,.204,.129,-.011,.14), (.862,.194,.128,-.013,.07),
            (.946,.178,.121,-.011,.03), (1,.159,.110,-.009,0))
    rings = []
    for t, width, depth, y, amplitude in rows:
        ring = shaped_ring(waist*t, sway*amplitude, y, width, depth, 28,
                           phase=.53+2*t, fold=.10*amplitude, power=.88)
        rings.append([(x, y, z+.007*amplitude*math.sin(11*x+8*y)) for x,y,z in ring])
    inner = [(sway+(x-sway)*.98, .002+(y-.002)*.98, z+.007) for x,y,z in rings[0]]
    builder.skin([inner]+rings, cloth, caps=False)
    for x,y in ankles:
        calf_y = y+.02
        tube(builder, [(x,y,.098), (x,y,.132), (x,calf_y,.167),
                       (x,calf_y,.219)], [.037,.038,.042,.051], trim, sides=12)


def trousers(builder, cloth, waist, ankles, shift):
    # Two legs share a saddle-shaped crotch seam with one continuous seat.
    bm = bmesh.new()
    slot = builder._mi(cloth)
    sides = 20
    outer = 14
    crotch = waist-.145
    def verts(points):
        return [bm.verts.new(p) for p in points]

    def join(low, high):
        for i in range(len(low)):
            j = (i+1) % len(low)
            f = bm.faces.new((low[i], low[j], high[j], high[i]))
            f.smooth = True
            f.material_index = slot

    def hip_point(side, i, z, rx, ry, cy):
        a = math.pi*i/outer
        x = 0 if i in (0, outer) else side*rx*math.sin(a)**.91
        return x, cy+ry*math.cos(a), z

    front = bm.verts.new((0,.147,crotch))
    rear = bm.verts.new((0,-.143,crotch))
    bridge = [bm.verts.new((0,-.143+.290*i/(sides-outer),
                           crotch-.118*math.sin(math.pi*i/(sides-outer))**.75))
              for i in range(1, sides-outer)]
    hip_edges = []
    for index, (x,y) in enumerate(ankles):
        side = 2*index-1
        edge = [front]+verts([hip_point(side,i,crotch,.197,.145,.002)
                             for i in range(1,outer)])+[rear]
        hip_edges.append(edge)
        leg = []
        for z, cx, cy, rx, ry, fold in (
            (.106,x,y,.052,.052,.043), (.133,x,y,.059,.054,.092),
            (.164,x*.99,y+.009,.062,.058,.082), (.205,x*.98,y+.014,.057,.053,.057),
            (.287,x*.96,y+.014,.063,.060,.081), (.374,x*.95,y+.014,.071,.065,.041),
            (.457,x*.94,y+.017,.068,.071,.067), (.512,x*.93,y+.022,.073,.074,.056),
            (.581,x*.94,y+.016,.077,.078,.051),
            (crotch-.196,side*.101+shift,y*.39,.090,.094,.038),
            (crotch-.139,side*.103+shift,y*.21,.093,.108,.037)):
            ring = []
            for i in range(sides):
                # Match the calf samples to the corresponding outer and inner thigh edges.
                a = (math.pi*i/outer if i <= outer else
                     math.pi+math.pi*(i-outer)/(sides-outer))
                r = 1 + fold*math.cos(4*a+index*.8+30*z)
                ring.append((cx+side*rx*r*math.sin(a), cy+ry*r*math.cos(a), z))
            leg.append(verts(ring))
        bm.faces.new(leg[0]).material_index = slot
        for low, high in zip(leg, leg[1:]):
            join(low, high)
        join(leg[-1], edge+bridge)

    low = hip_edges[1]+list(reversed(hip_edges[0][1:-1]))
    for z, rx, ry, cy in ((crotch+.044,.201,.145,-.001), (waist-.039,.196,.139,-.006),
                         (waist,.181,.130,-.009), (waist+.025,.178,.124,-.009)):
        high = verts([hip_point(1,i,z,rx,ry,cy) for i in range(outer+1)]
                     +[hip_point(-1,i,z,rx,ry,cy) for i in range(outer-1,0,-1)])
        join(low, high)
        low = high
    bm.faces.new(low).material_index = slot
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    builder._merge(bm, None)


def sleeve(jacket, cuff, height, shoulder_half_width, elbow, wrist, side, fit):
    ex, ey, ez = elbow
    wx, wy, wz = wrist
    radius = .034*fit
    sx = side*(shoulder_half_width-radius)
    # Lift the outside of the first ring so the cloth rolls off the shoulder.
    shoulder = [(x, y, z+.025*side*(x-sx)/radius)
                for x, y, z in shaped_ring(height-.397, sx, -.008, radius, .064*fit, 12)]
    rows = [(ez+.029,ex-side*.005,ey-.005,.061,.066,.063),
            (ez,ex,ey,.056,.059,.069),
            (ez-.027,.84*ex+.16*wx,.84*ey+.16*wy,.060,.064,.082),
            (.46*ez+.54*wz,.46*ex+.54*wx,.46*ey+.54*wy,.053,.056,.04),
            (wz+.036,.18*ex+.82*wx,.18*ey+.82*wy,.043,.045,.065),
            (wz+.012,wx,wy,.039,.039,.012)]
    rings = [shoulder] + [shaped_ring(z,x,y,a*fit,b*fit,12, side*.7+20*z, fold)
                          for z,x,y,a,b,fold in rows]
    if side == -1:
        rings = [[ring[(6-k) % 12] for k in range(12)] for ring in rings]
    jacket.attach_sleeve(side, rings)
    jacket.builder.skin([shaped_ring(wz+z,wx,wy,a*fit,b*fit,12)
                  for z,a,b in ((-.002,.034,.035), (.003,.038,.040),
                                (.031,.041,.042), (.036,.039,.040))], cuff)


def hand(builder, skin, wrist, angle, size, side, grip):
    # A tapered palm with grouped fingers and a separately posed thumb.
    c, s = math.cos(angle), math.sin(angle)
    def at(x, y, z):
        x *= side
        return (wrist[0]+size*(c*x-s*y), wrist[1]+size*(s*x+c*y), wrist[2]+size*z)

    rows = ((.017,0,.023,.025), (.003,0,.026,.023), (-.026,0,.035,.020),
            (-.057,.001,.034,.019), (-.081,.002,.031,.017))
    rings = [[at(x,y,z) for x,y,_ in shaped_ring(z,0,cy,a,b,10)]
             for z,cy,a,b in rows]
    builder.skin(rings, skin)
    for i, x in enumerate((-.022,-.007,.008,.022)):
        length = (.031,.041,.043,.035)[i] if not grip else (.024,.028,.030,.027)[i]
        points = [at(x,0,-.068), at(x*.99,.005,-.082),
                  at(x*.94,.015 if grip else .006,-.080-length*.57),
                  at(x*.91,.030 if grip else .009,-.080-length)]
        tube(builder, points, [.010,.009,.008,.005], skin, sides=6)
    tube(builder, [at(.028,.006,-.031), at(.039,.014,-.051),
                   at(.039,.024,-.064), at(.030 if grip else .035,.033,-.079)],
         [.014,.012,.010,.006], skin, sides=8)


def standing(body, height, ankle_gap, stagger, cloth, trim, sole, skirted, shift):
    ankles = [shoe(body, side*ankle_gap, side*stagger, -side*.12,
                   sole, trim, sole) for side in (-1,1)]
    if skirted:
        skirt(body, cloth, trim, height-.680, ankles, shift)
    else:
        trousers(body, cloth, height-.660, ankles, shift)


def dressed_arms(jacket, height, shoulder_x, trim, skin, raised, rest, fit):
    active_side, active_elbow, active_wrist, active_angle = raised
    shoulder_half_width = .24 if fit > 1 else .22
    for side in (-1, 1):
        if side == active_side:
            elbow, wrist, angle = active_elbow, active_wrist, active_angle
        else:
            elbow = (side*(shoulder_x+.060), -.025, height-.600)
            wrist, angle = rest, side*1.43
        sleeve(jacket, trim, height, shoulder_half_width, elbow, wrist, side, fit)
        hand(jacket.builder, skin, wrist, angle, 1.02 if fit > 1 else .92,
             side, side == active_side)
    bmesh.ops.recalc_face_normals(jacket.builder.bm, faces=jacket.faces)


def place_character(body, head, visor, height, portrait_height, scale):
    base = height-scale*portrait_height
    if visor is not None:
        head.add(visor)
        visor.bm.free()
    transform(head, (0,0,base), (scale,scale,scale))
    transform(body, (0,0,base), (scale,scale,scale))
    return base


def finish_crew(jacket, head, base, scale, name):
    torso = fp.node('Body', jacket.builder)
    jacket.smooth_shoulders(torso.data)
    pivot = (NECK[0]*scale, NECK[1]*scale, base+NECK[2]*scale)
    fp.node('Head', head, pivot=pivot, parent=torso)
    fp.finish(name)


def tablet(body, shell, bezel, screen):
    # Held upright, with the gripping fingers at the inboard edge.
    loc = (.266,.179,.945)
    body.box((.114,.018,.173), loc, shell, rot=(0,0,-.16), bevel=.008)
    body.box((.095,.005,.146), (.268,.188,.945), bezel, rot=(0,0,-.16), bevel=.0024)
    body.box((.085,.003,.130), (.269,.191,.947), screen, rot=(0,0,-.16), bevel=.0014)


def tool_belt(body, leather, canvas, metal):
    body.skin([shaped_ring(z,0,-.010,a,b,24, power=.86)
               for z,a,b in ((1.072,.180,.132), (1.080,.188,.138),
                             (1.112,.187,.138), (1.119,.180,.133))], leather)
    body.box((.059,.016,.032), (0,.129,1.095), metal, bevel=.004)
    body.box((.033,.005,.014), (0,.139,1.095), leather, bevel=.002)
    for x,y,z,a,w,h in ((-.147,.082,1.054,.64,.072,.118),
                        (.134,-.089,1.045,-.53,.085,.127)):
        body.box((w,.046,h), (x,y,z), canvas, rot=(0,0,-a), bevel=.010)
        body.box((w*.94,.050,.028), (x,y,z+h*.34), leather, rot=(0,0,-a), bevel=.005)


def spanner(body, metal):
    # The open end is cut into the silhouette of the forged tool.
    outline = ((-.010,.124), (-.019,.110), (-.017,.095), (-.009,.084),
               (-.008,-.046), (-.021,-.060), (-.027,-.075), (-.023,-.093),
               (-.012,-.099), (-.013,-.081), (-.006,-.073), (.006,-.073),
               (.016,-.082), (.016,-.098), (.027,-.089), (.029,-.073),
               (.022,-.058), (.009,-.046), (.009,.083), (.017,.095),
               (.018,.112), (.009,.124))
    body.prism(outline,.010,metal,loc=(.282,.058,.702),
               rot=(math.pi/2,0,-.12),bevel=.002)


def handset(body, case, keys, metal):
    body.box((.062,.044,.133), (-.239,.187,1.082), case, bevel=.007)
    body.box((.053,.008,.067), (-.239,.210,1.104), keys, bevel=.004)
    for z in (1.09,1.102,1.114,1.126):
        body.box((.037,.007,.003), (-.239,.215,z), case, bevel=.001)
    body.cylinder(.013,.009,(-.239,.214,1.052),metal, rot=(math.pi/2,0,0),segments=10)
    body.beam((-.256,.189,1.139),(-.264,.187,1.224),.0055,case,segments=8,radius2=.0033)


def flight_vest(jacket, trim, webbing, metal):
    heights = (.104,.112,.156,.207,.260,.309,.354,.371,.377)
    rows = []
    for i, z in enumerate(heights):
        w, d, cy = jacket.dimensions(z)
        pad = -.004 if i in (0,len(heights)-1) else .011
        rows.append((z,w+pad,d+pad,cy))
    ellipse(jacket.builder, rows, trim, shape=.83)
    for side in (-1,1):
        jacket.panel([(.359,side*.129-.031,side*.129+.031),
                      (.423,side*.121-.027,side*.121+.027),
                      (.457,side*.100-.025,side*.100+.025)], webbing, lift=.016)
    jacket.pocket(-.126,.298,.112,.109,webbing,trim,lift=.024)
    jacket.pocket(.128,.275,.105,.094,webbing,trim,lift=.023)
    jacket.panel([(.119,-.012,.012),(.240,-.015,.015),(.369,-.012,.012)],
                 webbing, lift=.018)
    jacket.seam([(0,.129),(0,.250),(0,.371),(-.003,.475)], metal, .0018)
    jacket.builder.box((.014,.010,.026),
                       (-.003,jacket.front(-.003,.445)+.006,.445), metal, bevel=.003)


def crew_commander():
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
    jacket = Jacket(body, uniform, .90, .99, -.006, long_hem=True)
    collar(body, trim, .487, .063, .066, .048)
    jacket.panel([(-.113,-.016,.016), (.230,-.017,.016),
                  (.397,-.018,.015), (.498,-.017,.013)], trim)
    jacket.seam([(.005,-.100),(.005,.184),(.005,.308),(.004,.418),(.003,.487)],
                cloth, .0020)
    for x in (-.104, .104):
        jacket.pocket(x, .345, .089, .078, uniform, cloth)
    body.box((.025,.009,.016), (.025,.059,.516), amber, rot=(0,0,-.32), bevel=.002)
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
    height, scale = 1.72, .80
    base = place_character(body, head, visor, height, .9015, scale)
    standing(body, height, .113, .061, uniform, trim, dark, True, -.016)
    dressed_arms(jacket, height, .177, trim, skin,
                 (1,(.249,.035,1.168),(.255,.155,1.038),-.12),
                 (-.267,.022,.829), .94)
    tablet(body, dark, cloth, iris)
    finish_crew(jacket, head, base, scale, 'crew_commander')


def crew_mechanic():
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
    height, scale = 1.78, .81
    base = place_character(body, head, visor, height, .8848, scale)
    standing(body, height, .128, .061, denim, cap, dark, False, -.011)
    dressed_arms(jacket, height, .193, cap, skin,
                 (1,(.257,-.022,1.171),(.275,.031,.842),.04),
                 (-.284,.049,.852), 1.03)
    tool_belt(body, dark, cap, metal)
    spanner(body, metal)
    finish_crew(jacket, head, base, scale, 'crew_mechanic')


def crew_radio():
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
    jacket = Jacket(body, cardigan, .91, .97, -.007, long_hem=True)
    collar(body, ribbing, .474, .081,.079, .068)
    jacket.panel([(-.111,-.024,.024),(.155,-.024,.024),(.305,-.022,.022),
                  (.452,-.022,.022),(.501,-.021,.021)], ribbing)
    for z in (-.047,.055,.152,.235,.316,.397,.457):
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
    height, scale = 1.70, .79
    base = place_character(body, head, visor, height, .918, scale)
    standing(body, height, .108, -.061, ribbing, ribbing, shell, True, .019)
    dressed_arms(jacket, height, .178, ribbing, skin,
                 (-1,(-.258,.002,1.234),(-.245,.146,1.131),.16),
                 (.253,.019,.833), .92)
    handset(body, shell, ribbing, alloy)
    finish_crew(jacket, head, base, scale, 'crew_radio')


def crew_wingman():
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
    body, head, gear, visor = fp.Builder(), fp.Builder(), fp.Builder(), fp.Builder()
    jacket = Jacket(body, suit, .99, 1.05, .001)
    collar(body, trim, .473, .087,.079, .057)
    ellipse(body, [(.506,.082,.077,-.009),(.515,.087,.081,-.006),
                   (.528,.083,.078,-.008),(.538,.080,.076,-.009),
                   (.546,.075,.070,-.012),(.543,.068,.062,-.012),
                   (.515,.068,.065,-.011)], scarf, sides=26)
    flight_vest(jacket, trim, suit, metal)
    WINGMAN.details(head, skin, lip, dark, helmet, iris, (dark, lip))
    hair = crown(head, WINGMAN,
                 lambda c: .716+.071*max(0,c)-.040*max(0,-c), .012, .012, dark, steps=6, sides=20)
    edge_binding(head, hair[0], dark, .0026)
    for side in (-1,1):
        ball(head, (side*.096,-.009,.681), (.017,.025,.036), skin, sides=10, rings=6)
        ball(head, (side*.105,.001,.681), (.009,.015,.022), lip, sides=8, rings=5)

    def helmet_cut(c):
        return .670+.110*max(0,c)**3-.037*max(0,-c)

    helmet_rings = crown(gear, WINGMAN, helmet_cut, .063, .036, helmet, lined=True)
    edge_binding(gear, helmet_rings[0], dark, .006)
    for side in (-1,1):
        rot = (0,side*math.pi/2,0)
        where = (side*.123,-.004,.735)
        gear.lathe([(.043,-.014),(.048,-.006),(.041,.008),
                    (.025,.018)], dark, loc=where, rot=rot, segments=12)
        gear.cylinder(.024,.008,(side*.142,-.004,.735), metal, rot=rot, segments=12)
        gear.cylinder(.010,.004,(side*.147,-.004,.735), dark, rot=rot, segments=12)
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
    gear.add(visor)
    visor.bm.free()
    transform(gear, (0,.004,-.742), (1,1,1))
    height, scale = 1.74, .80
    base = place_character(body, head, None, height, .8668, scale)
    standing(body, height, .119, -.061, suit, trim, dark, False, .012)
    dressed_arms(jacket, height, .193, trim, skin,
                 (1,(.290,-.054,1.170),(.298,.150,.978),.30),
                 (-.267,.029,.854), 1.02)
    body.add(gear, offset=(.230,.092,1.014), rot=(-.10,.24,-.26), scale=(.80,.80,.80))
    gear.bm.free()
    finish_crew(jacket, head, base, scale, 'crew_wingman')


if __name__ == '__main__':
    crew_commander()
    crew_mechanic()
    crew_radio()
    crew_wingman()
