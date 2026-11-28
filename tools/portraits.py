"""Render head-and-shoulders portraits of the characters for the lesson screen.
blender --background --factory-startup --python tools/portraits.py
Reads art/out/char_*.glb, writes public/assets/portraits/char_*.png (transparent background).
"""
import glob
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public', 'assets', 'portraits')
os.makedirs(OUT, exist_ok=True)

for path in sorted(glob.glob(os.path.join(ROOT, 'art', 'out', 'char_*.glb'))):
    name = os.path.basename(path)[:-4]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    scene = bpy.context.scene
    points = []
    for o in scene.objects:
        if o.name.startswith(('Wreck', 'LOD1', 'Col_', 'Afterburner', 'Flash')):
            o.hide_render = True
        elif o.type == 'MESH':
            points += [o.matrix_world @ Vector(c) for c in o.bound_box]
    low = Vector([min(p[i] for p in points) for i in range(3)])
    high = Vector([max(p[i] for p in points) for i in range(3)])
    centre, height = (low + high) / 2, high.z - low.z

    world = bpy.data.worlds.new('w')
    scene.world = world
    world.use_nodes = True
    back = world.node_tree.nodes['Background']
    back.inputs[0].default_value = (0.55, 0.65, 0.8, 1)
    back.inputs[1].default_value = 0.55
    # a warm key light from the front left, a cool one from behind
    for i, (rx, rz, energy, colour) in enumerate(((55, -30, 3.2, (1, 0.93, 0.82)), (70, 55, 1.1, (0.85, 0.9, 1)),
                                                  (55, 165, 2.4, (0.55, 0.75, 1)))):
        light = bpy.data.lights.new('l%d' % i, 'SUN')
        light.energy, light.color = energy, colour
        o = bpy.data.objects.new('l%d' % i, light)
        # the face looks along +Y, so the front lights come from the +Y side
        o.rotation_euler = (math.radians(rx), 0, math.radians(180 + rz))
        scene.collection.objects.link(o)

    camera = bpy.data.cameras.new('cam')
    camera.type = 'ORTHO'
    camera.ortho_scale = max(height * 1.04, (high.x - low.x) * 1.04)
    eye = bpy.data.objects.new('cam', camera)
    scene.collection.objects.link(eye)
    scene.camera = eye
    direction = Vector((0.35, 1, 0.12)).normalized()
    eye.location = centre + direction * 5
    eye.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()

    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 384
    scene.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('portrait', name)
