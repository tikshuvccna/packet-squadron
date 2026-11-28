"""fpkit: Blender 5.x helpers for the Packet Squadron flight game. Every model script imports this.

CONVENTIONS (do not change them)
  * 1 unit = 1 metre. Blender Z is up. The NOSE / FRONT of every model points to +Y. Right wing = +X.
  * glTF export converts to Y-up with front = -Z (what the Three.js engine expects).
  * Aircraft, drones, weapons, pickups: origin at the centre of the object.
    Ground objects, buildings, ships, characters: origin at the centre of the base, lowest point at z = 0.
  * No downloaded files, no add-ons. Only bpy, bmesh, mathutils, math, random (seeded) and numpy.

SCRIPT SHAPE
    import os, sys, math
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fpkit as fp

    fp.reset()
    paint = fp.mat('Paint', '#8a97a5', rough=0.45, metal=0.35)
    b = fp.Builder()
    b.loft([...], paint)
    body = fp.node('Body', b)
    wing_flap = fp.Builder(); wing_flap.wing(...)
    fp.node('AileronR', wing_flap, pivot=(4.0, -1.2, 0.0), axis=(1, -0.2, 0), parent=body)
    fp.empty('Gun_R', (0.6, 3.0, -0.1), parent=body)
    fp.finish('my_asset_id')          # exports GLB + preview sheet + report. Call fp.reset() before the next asset.

Run:  blender --background --factory-startup --python my_script.py
Output folder: environment variable FP_OUT, otherwise ./out next to this file.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = 2 * math.pi
_HIDDEN = ('Wreck', 'LOD1', 'Col_', 'Afterburner', 'Flash')   # engine hides these by name prefix


def out_dir():
    d = os.environ.get('FP_OUT') or os.path.join(HERE, 'out')
    os.makedirs(d, exist_ok=True)
    return d


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _srgb_to_linear(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def mat(name, color='#888888', rough=0.6, metal=0.0, emit=0.0, alpha=1.0):
    """Flat PBR material. Names matter: 'Paint' and 'Paint2' are recoloured by the game,
    'Glass' is treated as glass, 'Glow*' materials are emissive. First definition of a name wins."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    c = (*_srgb_to_linear(color), 1.0)
    bsdf.inputs['Base Color'].default_value = c
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emit:
        bsdf.inputs['Emission Color'].default_value = c
        bsdf.inputs['Emission Strength'].default_value = emit
    if alpha < 1.0:
        bsdf.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    m.diffuse_color = (*c[:3], alpha)
    return m


def _matrix(loc=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.LocRotScale(Vector(loc), _euler(rot), None)


def _euler(rot):
    from mathutils import Euler
    return Euler(rot, 'XYZ')


def airfoil(chord, thickness, n=8):
    """Closed airfoil outline as [(y, z)], leading edge at y=0, trailing edge at y=-chord."""
    top, bot = [], []
    for i in range(n + 1):
        x = 0.5 * (1 - math.cos(math.pi * i / n))
        t = 5 * thickness * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
        top.append((-x * chord, t * chord))
        bot.append((-x * chord, -t * chord))
    return top + bot[-2:0:-1]


class Builder:
    """Accumulates primitives into one mesh. All coordinates are world coordinates. Methods return self."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, m):
        if isinstance(m, str):
            m = bpy.data.materials[m]
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _merge(self, t, material, matrix=None, smooth=False):
        if material is not None:
            i = self._mi(material)
            for f in t.faces:
                f.material_index = i
                f.smooth = smooth
        if matrix is not None:
            bmesh.ops.transform(t, matrix=matrix, verts=t.verts)
            if matrix.determinant() < 0:
                bmesh.ops.reverse_faces(t, faces=list(t.faces))
        me = bpy.data.meshes.new('_tmp')
        t.to_mesh(me)
        t.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        return self

    def box(self, size, loc=(0, 0, 0), material='Paint', rot=(0, 0, 0), bevel=0.0, segments=1, taper=(1, 1)):
        """size=(x,y,z). taper scales the top face in x and y."""
        t = bmesh.new()
        bmesh.ops.create_cube(t, size=1.0)
        bmesh.ops.scale(t, vec=Vector(size), verts=t.verts)
        for v in t.verts:
            if v.co.z > 0:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
        if bevel:
            bmesh.ops.bevel(t, geom=list(t.edges), offset=bevel, segments=segments, affect='EDGES',
                            profile=0.5, clamp_overlap=True)
        return self._merge(t, material, _matrix(loc, rot))

    def cylinder(self, radius, depth, loc=(0, 0, 0), material='Paint', rot=(0, 0, 0), radius2=None, segments=16,
                 caps=True, smooth=True):
        """Axis along Z before rotation. rot=(math.pi/2,0,0) lays it along Y."""
        t = bmesh.new()
        bmesh.ops.create_cone(t, cap_ends=caps, cap_tris=False, segments=segments, radius1=radius,
                              radius2=radius if radius2 is None else radius2, depth=depth)
        t.normal_update()
        i = self._mi(material)
        for f in t.faces:
            f.material_index = i
            f.smooth = smooth and abs(f.normal.z) < 0.9
        return self._merge(t, None, _matrix(loc, rot))

    def sphere(self, radius, loc=(0, 0, 0), material='Paint', scale=(1, 1, 1), rot=(0, 0, 0), segments=16, rings=10):
        t = bmesh.new()
        bmesh.ops.create_uvsphere(t, u_segments=segments, v_segments=rings, radius=radius)
        bmesh.ops.scale(t, vec=Vector(scale), verts=t.verts)
        return self._merge(t, material, _matrix(loc, rot), smooth=True)

    def beam(self, p1, p2, radius, material='Paint', segments=6, radius2=None):
        """Strut / pipe / lattice member between two points."""
        a, b = Vector(p1), Vector(p2)
        d = b - a
        if d.length < 1e-6:
            return self
        t = bmesh.new()
        bmesh.ops.create_cone(t, cap_ends=True, cap_tris=False, segments=segments, radius1=radius,
                              radius2=radius if radius2 is None else radius2, depth=d.length)
        m = Matrix.LocRotScale((a + b) / 2, Vector((0, 0, 1)).rotation_difference(d.normalized()), None)
        return self._merge(t, material, m, smooth=segments >= 8)

    def skin(self, rings, material='Paint', smooth=True, caps=True, closed=True):
        """Connect rings of 3D points (all rings the same length) into a surface. Core of loft and wing."""
        t = bmesh.new()
        vr = [[t.verts.new(Vector(p)) for p in r] for r in rings]
        n = len(vr[0])
        for i in range(len(vr) - 1):
            for k in range(n if closed else n - 1):
                quad = [vr[i][k], vr[i][(k + 1) % n], vr[i + 1][(k + 1) % n], vr[i + 1][k]]
                try:
                    f = t.faces.new(quad)
                    f.smooth = smooth
                except ValueError:
                    pass
        if caps and closed:
            for r in (list(reversed(vr[0])), vr[-1]):
                try:
                    t.faces.new(r)
                except ValueError:
                    pass
        bmesh.ops.remove_doubles(t, verts=t.verts, dist=1e-4)
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        i = self._mi(material)
        for f in t.faces:
            f.material_index = i
        return self._merge(t, None)

    def loft(self, sections, material='Paint', segments=20, smooth=True, caps=True):
        """Smooth fuselage/hull along Y. sections: list of (y, half_width, half_height, z_centre[, squareness]).
        squareness 2.0 = ellipse (default), 4.0 = rounded box. Use 8-20 sections for a realistic fuselage.
        A section with half_width 0 and half_height 0 makes a sharp tip."""
        rings = []
        for s in sections:
            y, hw, hh, zc = s[:4]
            e = 2.0 / (s[4] if len(s) > 4 else 2.0)
            ring = []
            for k in range(segments):
                a = TAU * k / segments
                ca, sa = math.cos(a), math.sin(a)
                ring.append((hw * math.copysign(abs(ca) ** e, ca), y, zc + hh * math.copysign(abs(sa) ** e, sa)))
            rings.append(ring)
        return self.skin(rings, material, smooth, caps)

    def lathe(self, profile, material='Paint', loc=(0, 0, 0), rot=(0, 0, 0), segments=20, smooth=True):
        """Revolve [(radius, z), ...] around the Z axis, then rotate and move."""
        m = _matrix(loc, rot)
        rings = [[m @ Vector((r * math.cos(TAU * k / segments), r * math.sin(TAU * k / segments), z))
                  for k in range(segments)] for r, z in profile]
        return self.skin(rings, material, smooth, caps=True)

    def wing(self, stations, material='Paint', n=8, mirror=False):
        """Lifting surface with an airfoil section. stations (root to tip): (x, y_leading_edge, z, chord, thickness)
        thickness is a fraction of chord (0.04-0.14). mirror=True also builds the left side."""
        for sign in ((1, -1) if mirror else (1,)):
            rings = [[(sign * x, yle + ay, z + az) for ay, az in airfoil(chord, th, n)]
                     for x, yle, z, chord, th in stations]
            self.skin(rings, material, smooth=True, caps=True)
        return self

    def fin(self, stations, material='Paint', x=0.0, cant=0.0, n=8):
        """Vertical tail. stations (bottom to top): (z, y_leading_edge, chord, thickness). cant = outward tilt (rad)."""
        z0 = stations[0][0]
        rings = [[(x + math.sin(cant) * (z - z0) + at, yle + ay, z0 + math.cos(cant) * (z - z0))
                  for ay, at in airfoil(chord, th, n)] for z, yle, chord, th in stations]
        return self.skin(rings, material, smooth=True, caps=True)

    def prism(self, points, depth, material='Paint', loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0):
        """Extrude a 2D outline [(x, y), ...] along Z by depth (centred)."""
        t = bmesh.new()
        low = [t.verts.new((x, y, -depth / 2)) for x, y in points]
        high = [t.verts.new((x, y, depth / 2)) for x, y in points]
        t.faces.new(list(reversed(low)))
        t.faces.new(high)
        n = len(points)
        for k in range(n):
            t.faces.new((low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]))
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        if bevel:
            bmesh.ops.bevel(t, geom=list(t.edges), offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
        return self._merge(t, material, _matrix(loc, rot))

    def screen(self, width, height, loc, material, rot=(0, 0, 0)):
        """Flat rectangle with 0..1 UVs, facing -Y (toward the pilot) before rotation.
        For cockpit displays and anything the game draws onto."""
        uv = self.bm.loops.layers.uv.get('UVMap') or self.bm.loops.layers.uv.new('UVMap')
        m = _matrix(loc, rot)
        corners = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
        face = self.bm.faces.new([self.bm.verts.new(m @ Vector((x * width, 0, z * height))) for x, z in corners])
        face.material_index = self._mi(material)
        for loop, (x, z) in zip(face.loops, corners):
            loop[uv].uv = (x + 0.5, z + 0.5)
        return self

    def add(self, other, offset=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        """Copy another builder into this one (instancing windows, wheels, lattice bays...).
        A negative scale component mirrors the copy."""
        t = other.bm.copy()
        t.faces.ensure_lookup_table()
        idx = [self._mi(m) for m in other.mats]
        for f in t.faces:
            f.material_index = idx[f.material_index]
        m = Matrix.LocRotScale(Vector(offset), _euler(rot), Vector(scale))
        return self._merge(t, None, m)


_objects = {}   # name -> object, for the current asset


def _place(obj, pivot, axis, parent):
    world = Matrix.Translation(Vector(pivot))
    if axis is not None:
        x = Vector(axis).normalized()
        q = Vector((1, 0, 0)).rotation_difference(x)
        world = Matrix.LocRotScale(Vector(pivot), q, None)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        bpy.context.view_layer.update()
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = parent.matrix_world.inverted() @ world
    else:
        obj.matrix_basis = world
    bpy.context.view_layer.update()
    return world


def node(name, builder, pivot=(0, 0, 0), axis=None, parent=None):
    """Turn a Builder into a named object. pivot = the point it rotates around (world coords).
    axis = world direction that becomes the node's local X (hinge line of a control surface)."""
    if name in bpy.data.objects:
        raise ValueError('duplicate node name: ' + name)
    me = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, me)
    world = _place(obj, pivot, axis, parent)
    builder.bm.to_mesh(me)
    me.transform(world.inverted())
    for m in builder.mats:
        me.materials.append(m)
    try:
        me.set_sharp_from_angle(angle=math.radians(38))
    except Exception:
        pass
    me.update()
    _objects[name] = obj
    return obj


def empty(name, loc, parent=None, axis=None):
    """Attachment point (gun muzzle, hardpoint, exhaust, camera...)."""
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.2
    _place(obj, loc, axis, parent)
    _objects[name] = obj
    return obj


def collision_box(index, size, loc, parent=None):
    """Simple invisible box the game uses for collisions: Col_1, Col_2 ..."""
    m = mat('Collision', '#ff00ff')
    b = Builder().box(size, loc, m)
    return node('Col_%d' % index, b, pivot=loc, parent=parent)


# ------------------------------------------------------------------ report, export, preview
def _tris(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def _bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return lo, hi


def _spec(name):
    p = os.path.join(HERE, 'specs.json')
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f:
            return json.load(f).get(name)
    return None


def _check(name, report, spec):
    problems = []
    if spec is None:
        return ['no spec found for "%s" (specs.json missing or wrong asset id)' % name]
    missing = [n for n in spec.get('nodes', []) if n not in report['nodes']]
    if missing:
        problems.append('missing nodes: ' + ', '.join(missing))
    if report['triangles'] > spec['tris']:
        problems.append('too many triangles: %d > %d' % (report['triangles'], spec['tris']))
    if report['triangles'] < spec['tris'] * 0.12:
        problems.append('very low detail: %d triangles, budget %d' % (report['triangles'], spec['tris']))
    for axis, label, want, got in zip('xyz', ('width', 'length', 'height'), spec['size'], report['size']):
        if want and not 0.75 * want <= got <= 1.25 * want:
            problems.append('%s (%s) is %.2f m, expected about %.2f m' % (label, axis, got, want))
    if spec.get('ground') is True and abs(report['min'][2]) > max(0.05, spec['size'][2] * 0.02):
        problems.append('lowest point is z=%.2f, must be 0' % report['min'][2])
    if len(report['materials']) > 14:
        problems.append('too many materials: %d (max 14)' % len(report['materials']))
    return problems


def _preview(name, visible, lo, hi):
    import numpy as np
    sc = bpy.context.scene
    centre = (lo + hi) / 2
    radius = max((hi - lo).length / 2, 0.1)
    world = bpy.data.worlds.new('w')
    sc.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    bg = world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.35, 0.48, 0.65, 1)
    bg.inputs[1].default_value = 0.8
    for i, (rx, ry, rz, e) in enumerate(((50, 0, 35, 3.0), (60, 0, -140, 1.2))):
        sun = bpy.data.lights.new('sun%d' % i, 'SUN')
        sun.energy = e
        o = bpy.data.objects.new('sun%d' % i, sun)
        o.rotation_euler = [math.radians(v) for v in (rx, ry, rz)]
        sc.collection.objects.link(o)
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    cam.ortho_scale = radius * 2.75              # the 4:3 tile must also fit the length in the top view
    cam.clip_end = radius * 20 + 100
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    w, h = 800, 600
    sc.render.resolution_x, sc.render.resolution_y = w, h
    for engine in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'BLENDER_WORKBENCH'):
        try:
            sc.render.engine = engine
            break
        except TypeError:
            pass
    sc.render.image_settings.file_format = 'PNG'
    # front 3/4, top, right side, rear 3/4, straight front, straight rear
    views = [(1, 1, 0.6), (0, 0, 1), (1, 0, 0), (-0.8, -1, 0.45), (0, 1, 0), (0, -1, 0)]
    tiles = []
    for i, v in enumerate(views):
        d = Vector(v).normalized()
        co.location = centre + d * (radius * 6 + 5)
        co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        path = os.path.join(out_dir(), '_%s_%d.png' % (name, i))
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        a = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        tiles.append(a.reshape(h, w, 4))
        bpy.data.images.remove(img)
        os.remove(path)
    # image rows are stored bottom-up: the first list is the bottom row of the sheet
    rows = [[tiles[2], tiles[3], tiles[5]], [tiles[0], tiles[1], tiles[4]]]
    sheet = np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)
    out = bpy.data.images.new('sheet', w * 3, h * 2, alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = os.path.join(out_dir(), name + '.png')
    out.file_format = 'PNG'
    out.save()


def finish(name, preview=True):
    """Validate, export <name>.glb, render <name>.png (six views) and write <name>.json."""
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    visible = [o for o in meshes if not o.name.startswith(_HIDDEN)]
    lo, hi = _bounds(visible)
    report = {
        'asset': name,
        'triangles': sum(_tris(o) for o in visible),
        'hidden_triangles': {o.name: _tris(o) for o in meshes if o not in visible},
        'size': [round(v, 3) for v in (hi - lo)],
        'min': [round(v, 3) for v in lo],
        'max': [round(v, 3) for v in hi],
        'nodes': sorted(o.name for o in bpy.context.scene.objects),
        'materials': sorted({m.name for o in visible for m in o.data.materials if m}),
    }
    report['problems'] = _check(name, report, _spec(name))
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir(), name + '.glb'), export_format='GLB',
                              export_yup=True, export_apply=True, export_cameras=False, export_lights=False)
    if preview:
        for o in meshes:
            o.hide_render = o not in visible
        try:
            _preview(name, visible, lo, hi)
        except Exception as ex:                      # preview is helpful, not required
            report['preview_error'] = str(ex)
    with open(os.path.join(out_dir(), name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1)
    print('FPKIT %s: %d tris, size %s' % (name, report['triangles'], report['size']))
    for p in report['problems']:
        print('FPKIT PROBLEM %s: %s' % (name, p))
    if not report['problems']:
        print('FPKIT OK %s' % name)
    _objects.clear()
    return report
