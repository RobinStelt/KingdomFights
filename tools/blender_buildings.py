# ---------------------------------------------------------------------------
# blender_buildings.py - renders every building to an isometric sprite.
#
#   blender --background --factory-startup --python tools/blender_buildings.py
#
# The camera is set up to reproduce the game's own projection exactly rather
# than "something isometric-ish", because the sprites have to sit on a tile
# grid the canvas renderer already draws:
#
#   game:  screen_x = (wx - wy) * 32 ,  screen_y = (wx + wy) * 16
#
# With an orthographic camera at euler (60 deg, 0, 45 deg) and geometry placed
# at (X = wx, Y = -wy, Z = up), a world unit maps to 45.2548 px along both
# screen axes and 39.1918 px of screen height per unit of Z. Those two numbers
# are what tie the render to the grid; everything else follows from them.
#
# The actual geometry and material helpers live in tools/buildings/, one
# module per building plus a handful of shared modules (primitives, materials,
# generic shapes, clutter, figures, and cross-building farm/craft helpers);
# this file is just the entry point that wires them together and drives the
# render loop.
# ---------------------------------------------------------------------------
import bpy
import bmesh
import json
import math
import os
import random
import sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)          # so the figure modules can be imported
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, 'assets', 'buildings')
LOOKS = os.path.join(ROOT, 'tools', 'looks.json')

from buildings.primitives import PX_PER_UNIT, PX_PER_Z, SS, MARGIN, box, obox
from buildings.materials import (MAT_COLOR, ROOF_COLOR, EXTRA, mat, tex_mat,
                                  _mixrgb, _addbump)
from buildings.generic import build_shape, PROP_FN
from buildings.clutter import add_clutter, add_ground

from buildings.mill import build_mill, mill_sails, mill_miller
from buildings.towncenter import build_towncenter, tc_bell, tc_clerk
from buildings.blacksmith import build_blacksmith, bs_bellows, bs_smith
from buildings.church import build_church, ch_bell
from buildings.hut import build_hut
from buildings.storehouse import build_storehouse
from buildings.hunter import build_hunter, hu_butcher
from buildings.gatherer import build_gatherer, ga_herbal
from buildings.fisher import build_fisher, fi_mender
from buildings.lumberjack import build_lumberjack, lu_sawyer
from buildings.quarry import build_quarry, qu_cutter
from buildings.grainfarm import build_grainfarm, gf_reaper
from buildings.sheepfarm import build_sheepfarm, sf_flock, sf_shepherd, sf_sleeper
from buildings.bakery import build_bakery, ba_baker
from buildings.house import build_house
from buildings.market import build_market, mk_trader
from buildings.sawmill import build_sawmill, sm_gear, sm_sawyer
from buildings.charcoal import build_charcoal, co_collier
from buildings.claypit import build_claypit, cp_digger
from buildings.pottery import build_pottery, po_potter
from buildings.brickworks import build_brickworks, bw_moulder
from buildings.ironsmelter import build_ironsmelter, is_bellows, is_smelter
from buildings.tannery import build_tannery, ta_tanner
from buildings.peatbog import build_peatbog, pb_cutter
from buildings.shrine import build_shrine, sh_ember, sh_visitor
from buildings.apothecary import build_apothecary, ap_grinder
from buildings.archery import build_archery, ar_archer
from buildings.armorsmith import build_armorsmith, as_grinder
from buildings.barbican import build_barbican, bb_portcullis
from buildings.barracks import build_barracks, br_drill
from buildings.site import (build_lumberjack_site, ls_frame, ls_roof,
                            ls_rammer, ls_hauler)

HAND_BUILT = {'mill': build_mill, 'towncenter': build_towncenter,
              'blacksmith': build_blacksmith, 'church': build_church,
              'hut': build_hut, 'storehouse': build_storehouse,
              'hunter': build_hunter, 'gatherer': build_gatherer,
              'fisher': build_fisher, 'lumberjack': build_lumberjack,
              'quarry': build_quarry, 'grainfarm': build_grainfarm,
              'bakery': build_bakery, 'house': build_house,
              'market': build_market, 'sawmill': build_sawmill,
              'charcoal': build_charcoal, 'claypit': build_claypit,
              'pottery': build_pottery, 'brickworks': build_brickworks,
              'ironsmelter': build_ironsmelter, 'tannery': build_tannery,
              'peatbog': build_peatbog, 'sheepfarm': build_sheepfarm,
              'shrine': build_shrine,
              'apothecary': build_apothecary, 'archery': build_archery,
              'armorsmith': build_armorsmith, 'barbican': build_barbican,
              'barracks': build_barracks,
              'lumberjack_site': build_lumberjack_site}

# A building under construction is its own sprite, not the finished one with
# the top cut off. SITES names the buildings that have one; the site is
# rendered from a spec cloned off the building's own, so it gets the same
# footprint and lands on the same tiles.
SITES = ['lumberjack']

# Stage layers are rendered exactly like the animated ones -- alone, over the
# still body, through the same camera -- but the client picks them by build
# progress instead of by the clock, and draws every stage whose threshold has
# been passed. Three renders therefore cover the whole build.
STAGES = {
    'lumberjack_site': [('frame', 0.34, ls_frame), ('roof', 0.70, ls_roof)],
}

ANIM = {
    'mill': [('sails', 16, 1.20, mill_sails),
             ('miller', 20, 7.00, mill_miller)],
    'towncenter': [('bell', 12, 3.20, tc_bell),
                   ('clerk', 20, 5.50, tc_clerk)],
    'blacksmith': [('bellows', 14, 2.20, bs_bellows),
                   ('smith', 14, 1.05, bs_smith)],
    'church': [('bell', 14, 3.60, ch_bell)],
    'lumberjack': [('sawyer', 16, 1.90, lu_sawyer)],
    'quarry': [('cutter', 14, 1.15, qu_cutter)],
    'gatherer': [('herbal', 24, 7.00, ga_herbal)],
    'hunter': [('butcher', 24, 6.50, hu_butcher)],
    'fisher': [('mender', 16, 3.00, fi_mender)],
    'grainfarm': [('reaper', 16, 2.40, gf_reaper)],
    'bakery': [('baker', 22, 7.50, ba_baker)],
    'market': [('trader', 22, 8.00, mk_trader)],
    'sawmill': [('gear', 16, 1.70, sm_gear),
                ('sawyer', 20, 7.50, sm_sawyer)],
    'charcoal': [('collier', 18, 3.20, co_collier)],
    'claypit': [('digger', 16, 2.30, cp_digger)],
    'pottery': [('potter', 20, 6.00, po_potter)],
    'brickworks': [('moulder', 22, 8.00, bw_moulder)],
    'ironsmelter': [('bellows', 14, 1.60, is_bellows),
                    ('smelter', 16, 2.10, is_smelter)],
    'tannery': [('tanner', 22, 9.00, ta_tanner)],
    'peatbog': [('cutter', 16, 2.60, pb_cutter)],
    'sheepfarm': [('flock', 16, 5.00, sf_flock),
                  ('shepherd', 18, 6.00, sf_shepherd),
                  ('sleeper', 12, 4.00, sf_sleeper)],
    'shrine': [('ember', 12, 2.40, sh_ember),
               ('visitor', 20, 8.00, sh_visitor)],
    'apothecary': [('grinder', 20, 4.50, ap_grinder)],
    'archery': [('archer', 20, 4.00, ar_archer)],
    'armorsmith': [('grinder', 16, 1.40, as_grinder)],
    'barbican': [('portcullis', 18, 6.00, bb_portcullis)],
    'barracks': [('drill', 14, 1.60, br_drill)],
    'lumberjack_site': [('rammer', 14, 1.45, ls_rammer),
                        ('hauler', 20, 8.00, ls_hauler)],
}


# ---------------------------------------------------------------------------
# scene, camera and the render loop
# ---------------------------------------------------------------------------
def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


def setup_world():
    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError:
        scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'   # keep the palette honest

    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.55, 0.62, 0.72, 1)
    bg.inputs['Strength'].default_value = 0.55
    scene.world = world

    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy = 3.4
    sun.data.angle = math.radians(12)
    sun.rotation_euler = Euler((math.radians(52), 0, math.radians(-40)))
    bpy.context.collection.objects.link(sun)

    fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'SUN'))
    fill.data.energy = 1.0
    fill.rotation_euler = Euler((math.radians(64), 0, math.radians(160)))
    bpy.context.collection.objects.link(fill)


def _built_by(fn):
    """Run a builder and hand back exactly the objects it created."""
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _drop(objs):
    for o in objs:
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except ReferenceError:
            pass


def render_one(spec, out_dir):
    clear_scene()
    setup_world()

    pal = MAT_COLOR.get(spec['mat'], MAT_COLOR['timber'])
    wall = tex_mat('wall_' + spec['mat'], spec['mat'], pal[0])
    wall2 = tex_mat('wall2_' + spec['mat'], spec['mat'], pal[1])
    roof_rgb = ROOF_COLOR.get(spec['roof'])

    add_ground(spec)
    if spec['key'] in HAND_BUILT:
        geo = HAND_BUILT[spec['key']](spec)
    else:
        geo = build_shape(spec, wall, wall2, roof_rgb)
        for name in spec['props']:
            fn = PROP_FN.get(name)
            if fn:
                fn(spec, geo)
    if not spec.get('site'):
        add_clutter(spec)

    # Animated layers are rendered as separate transparent images over the
    # still body, all through one camera, so the client can composite them with
    # a plain drawImage at the same anchor. Every frame of every layer is built
    # here first and thrown away again: the sprite has to be framed around the
    # whole swept area, or a sail would be clipped halfway through its turn.
    layers = ANIM.get(spec['key']) or []
    stages = STAGES.get(spec['key']) or []
    probe = []
    for name, frames, period, fn in layers:
        for k in range(frames):
            probe += _built_by(lambda: fn(spec, geo, k / float(frames)))
    # A stage has to be inside the frame for the same reason a sail does: the
    # roof of the last stage is the tallest thing the sprite ever shows, and
    # framing on the body alone would cut it off.
    for name, at, fn in stages:
        probe += _built_by(lambda: fn(spec, geo))

    # --- frame from the geometry that is actually there ---------------------
    # Guessing how far a steeple or a windmill sail sticks out was wrong for
    # exactly the cases that matter, so measure it: project every object's
    # bounding box into camera space and let that decide the sprite.
    right = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0))
    upv = Vector((-0.35355339, 0.35355339, 0.8660254))
    view = right.cross(upv).normalized()          # points from scene to camera

    min_x = min_y = 1e9
    max_x = max_y = -1e9
    for obj in bpy.context.collection.objects:
        if obj.type != 'MESH':
            continue
        mw = obj.matrix_world
        for corner in obj.bound_box:
            p = mw @ Vector(corner)
            sx_px = p.dot(right) * PX_PER_UNIT
            sy_px = -p.dot(upv) * PX_PER_UNIT      # screen y grows downward
            min_x = min(min_x, sx_px); max_x = max(max_x, sx_px)
            min_y = min(min_y, sy_px); max_y = max(max_y, sy_px)

    if min_x > max_x:                              # nothing built: keep it sane
        min_x, max_x, min_y, max_y = -32, 32, -32, 0

    sprite_w = int(math.ceil(max_x - min_x)) + 2 * MARGIN
    sprite_h = int(math.ceil(max_y - min_y)) + 2 * MARGIN
    anchor_x = -min_x + MARGIN                     # where the footprint centre
    anchor_y = -min_y + MARGIN                     # lands inside the sprite

    scene = bpy.context.scene
    scene.render.resolution_x = sprite_w * SS
    scene.render.resolution_y = sprite_h * SS
    scene.render.resolution_percentage = 100

    cam_data = bpy.data.cameras.new('Cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = max(sprite_w, sprite_h) / PX_PER_UNIT
    cam = bpy.data.objects.new('Cam', cam_data)
    cam.rotation_euler = Euler((math.radians(60), 0, math.radians(45)))
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    # solve for the camera position that puts the origin on (anchor_x, anchor_y)
    cam_u = (sprite_w / 2.0 - anchor_x) / PX_PER_UNIT
    cam_v = (anchor_y - sprite_h / 2.0) / PX_PER_UNIT
    cam.location = right * cam_u + upv * cam_v + view * 60.0

    _drop(probe)                                   # the still body on its own
    # One directory per building. Flat, the animation frames of a handful of
    # buildings already outnumbered the buildings themselves; at ninety-five
    # of them the folder becomes unreadable and every listing a scroll.
    home = os.path.join(out_dir, spec['key'])
    os.makedirs(home, exist_ok=True)
    scene.render.filepath = os.path.join(home, 'body.png')
    bpy.ops.render.render(write_still=True)

    info = {
        'key': spec['key'], 'w': spec['w'], 'h': spec['h'],
        'sw': sprite_w, 'sh': sprite_h,
        'ax': round(anchor_x, 2), 'ay': round(anchor_y, 2),
        # px above the footprint centre, which is how the client reads it.
        # (It used to record the distance from the top of the sprite, which
        # happens to be about the same number for a compact house and is
        # wildly wrong for anything tall.)
        'apex': round(geo['apex'] * PX_PER_Z, 2),
    }
    if layers or stages:
        # Each layer image holds nothing but that layer. Leaving the body in
        # would work for a single layer and then quietly break the second one:
        # its copy of the body would paint over whatever was drawn before it.
        body = [o for o in bpy.context.collection.objects if o.type == 'MESH']
        for o in body:
            o.hide_render = True
        if stages:
            info['stages'] = []
            for name, at, fn in stages:
                objs = _built_by(lambda: fn(spec, geo))
                scene.render.filepath = os.path.join(home, '%s.png' % name)
                bpy.ops.render.render(write_still=True)
                _drop(objs)
                info['stages'].append({'name': name, 'at': at})
                print('  Stage %s ab %.2f' % (name, at))
        if layers:
            info['anim'] = []
        for name, frames, period, fn in layers:
            for k in range(frames):
                objs = _built_by(lambda: fn(spec, geo, k / float(frames)))
                scene.render.filepath = os.path.join(home, '%s_%02d.png' % (name, k))
                bpy.ops.render.render(write_still=True)
                _drop(objs)
            info['anim'].append({'name': name, 'frames': frames, 'period': period})
            print('  Layer %s: %d Frames' % (name, frames))
        for o in body:
            o.hide_render = False
    return info


def main():
    argv = sys.argv
    only = None
    if '--' in argv:
        rest = argv[argv.index('--') + 1:]
        if rest:
            only = set(rest)

    with open(LOOKS, 'r', encoding='utf-8') as fh:
        specs = json.load(fh)
    sites = []
    for spec in specs:
        if spec['key'] in SITES:
            site = dict(spec)
            site.update(key=spec['key'] + '_site', cat='site', props=[],
                        site=True)
            sites.append(site)
    specs = specs + sites
    if only:
        # asking for `lumberjack` renders its site too -- they are one asset
        specs = [s for s in specs
                 if s['key'] in only or s.get('site') and s['key'][:-5] in only]

    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = {}
    for i, spec in enumerate(specs):
        info = render_one(spec, OUT_DIR)
        manifest[spec['key']] = info
        print('RENDERED %d/%d %s (%dx%d)' % (i + 1, len(specs), spec['key'],
                                             info['sw'], info['sh']))

    mpath = os.path.join(OUT_DIR, 'manifest.json')
    if only and os.path.exists(mpath):
        with open(mpath, 'r', encoding='utf-8') as fh:
            old = json.load(fh)
        old.update(manifest)
        manifest = old
    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(manifest, fh, indent=1)
    print('MANIFEST %d Eintraege' % len(manifest))


if __name__ == '__main__':      # importable, so the figure renderer can
    main()                      # reuse the geometry and material helpers
