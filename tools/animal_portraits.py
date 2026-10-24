"""Render reproducible high-resolution animal studies using the game lighting.

node tools/blender.js tools/animal_portraits.py -- before|after [species ...]
The before module is the exact working-copy snapshot, not Git HEAD.
"""
import importlib.util
import math
import sys
from pathlib import Path
import bpy
from mathutils import Euler

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import blender_villager as v
import blender_beasts as beasts

args = sys.argv[sys.argv.index('--') + 1:]
stage = args[0]
if stage == 'before':
    spec = importlib.util.spec_from_file_location('before_beasts', ROOT / 'artifacts/animal-pass/before/blender_beasts.py')
    beasts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(beasts)
out = ROOT / 'artifacts/animal-pass' / stage
out.mkdir(parents=True, exist_ok=True)
for name in (args[1:] or ['sheep', 'boar', 'deer', 'hare']):
    v.bb.clear_scene()
    v.bb.setup_world()
    beasts.build_beast(name, beasts.beast_pose(beasts.GRAZE)(0.6), v.FACING['e'])
    bpy.context.view_layer.update()
    cam_data = bpy.data.cameras.new('StudyCamera')
    cam_data.type = 'ORTHO'
    # Fixed across before/after; no automatic normalization concealing changes.
    scale = {'sheep': 1.65, 'boar': 2.0, 'deer': 2.6, 'hare': 0.88}[name]
    height = {'sheep': .54, 'boar': .55, 'deer': 1.02, 'hare': .29}[name]
    cam_data.ortho_scale = scale
    cam = bpy.data.objects.new('StudyCamera', cam_data)
    cam.rotation_euler = Euler((math.radians(60), 0, math.radians(45)))
    cam.location = v.UPV * height + v.VIEW * 30
    bpy.context.collection.objects.link(cam)
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(out / (name + '-study.png'))
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / (name + '.blend')))
