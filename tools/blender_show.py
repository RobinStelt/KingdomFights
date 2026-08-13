# ---------------------------------------------------------------------------
# blender_show.py - open any one thing from the game in Blender and look at it.
#
#   npm run show -- knight            a rider, horse and all
#   npm run show -- villager chop 4   a villager, movement, epoch
#   npm run show -- militia attack    a soldier
#   npm run show -- deer / deer dead  an animal
#   npm run show -- trebuchet attack  a siege engine
#   npm run show -- galley walk       a ship
#   npm run show -- mill / bakery     a building, with its moving layers
#   npm run show -- tree 2            a prop, by variant
#
# Nothing is rendered. The scene is built at the origin with the game's own
# lighting and a camera on the game's own isometric axis, so what you orbit
# around is exactly what the sprite is made of -- including the pieces that
# end up hidden behind something else in the finished picture.
#
# A second argument is the movement or variant, a third the epoch where that
# applies. `--blend <file>` writes the scene out instead of leaving it open.
# ---------------------------------------------------------------------------
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import blender_buildings as bb
import blender_villager as bv
import blender_soldiers as bs
import blender_beasts as bt
import blender_machines as mc
import blender_props as pr


def _args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    flags = {}
    rest = []
    i = 0
    while i < len(a):
        if a[i] == '--blend' and i + 1 < len(a):
            flags['blend'] = a[i + 1]
            i += 2
        elif a[i].startswith('--'):
            flags[a[i][2:]] = True
            i += 1
        else:
            rest.append(a[i])
            i += 1
    return rest, flags


def _frame(size, height):
    """A camera on the game's own axis, backed off far enough to see it all."""
    cam_data = bpy.data.cameras.new('Cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = size * 1.6
    cam = bpy.data.objects.new('Cam', cam_data)
    cam.rotation_euler = Euler((math.radians(60), 0, math.radians(45)))
    right = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0))
    upv = Vector((-0.35355339, 0.35355339, 0.8660254))
    view = right.cross(upv).normalized()
    cam.location = upv * (height * 0.5) + view * (size * 6.0)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam


def _building(key, t):
    """The still body plus one frame of every moving layer, as one scene."""
    import json
    with open(os.path.join(os.path.dirname(HERE), 'tools', 'looks.json'),
              encoding='utf-8') as fh:
        spec = next((s for s in json.load(fh) if s['key'] == key), None)
    if not spec:
        return None
    pal = bb.MAT_COLOR.get(spec['mat'], bb.MAT_COLOR['timber'])
    wall = bb.tex_mat('wall_' + spec['mat'], spec['mat'], pal[0])
    wall2 = bb.tex_mat('wall2_' + spec['mat'], spec['mat'], pal[1])
    roof = bb.ROOF_COLOR.get(spec['roof'])
    bb.add_ground(spec)
    if key in bb.HAND_BUILT:
        geo = bb.HAND_BUILT[key](spec)
    else:
        geo = bb.build_shape(spec, wall, wall2, roof)
        for name in spec['props']:
            fn = bb.PROP_FN.get(name)
            if fn:
                fn(spec, geo)
    bb.add_clutter(spec)
    for name, frames, period, fn in bb.ANIM.get(key, []):
        fn(spec, geo, t)
    return max(float(spec['w']), float(spec['h'])), geo.get('apex', 2.0)


def build(name, move, age):
    """Whatever `name` refers to, built at the origin. Returns (size, height)."""
    bv.TOOLS.update(bs.WEAPONS)
    bv.SOLDIER_HOOKS = (bs._armour, bs._helmet, bs._shield)
    t = 0.35                                   # a pose mid-movement reads best
    fw = bv.FACING['e']
    team = bb.mat('show_team', (0.23, 0.49, 0.85), 0.8)

    if name in bt.RIDERS:                                    # cavalry
        build_fn, kit = bt.make_cavalry(
            name, bt.rider_attack(bt.RIDERS[name]['weapon']) if move == 'attack'
            else (bt.RIDE_MARCH if move == 'walk' else bt.RIDE_GUARD),
            bt.REAR if move == 'attack' else (bt.TROT if move == 'walk' else bt.GRAZE))
        build_fn(t, fw, bv._mats(kit), team)
        return 3.2, 2.2

    if name in bs.SOLDIERS:                                  # foot troops
        spec = bs.SOLDIERS[name]
        kit = bs.kit_for(name)
        table = {'attack': bs.ATTACK[spec['weapon']], 'walk': bs.MARCH}.get(move, bs.GUARD)
        pose = bv.poser_from(table, spec['weapon'], bs.HANDS[spec['weapon']])(t)
        bv.build_villager(pose, fw, bv._mats(kit), team, kit)
        return 2.4, 1.9

    if name == 'villager':                                   # the man himself
        act = move or 'chop'
        kit = bv.KITS[age if age is not None else 0]
        bv.build_villager(bv.poser(act)(t), fw, bv._mats(kit), team, kit)
        return 2.4, 1.9

    if name in bt.SPECIES:                                   # sheep, boar, deer, horse
        table = bt.DEAD if move == 'dead' else (bt.TROT if move == 'walk' else bt.GRAZE)
        bt.build_beast(name, bt.beast_pose(table)(t), fw, saddle=(name == 'horse'))
        return 2.6, 1.6

    if name in mc.SIEGE:                                     # ram, mangonel, trebuchet
        tbl = {'ram': (mc.RAM_IDLE, mc.RAM_ROLL, mc.RAM_HIT),
               'mangonel': (mc.MANG_IDLE, mc.MANG_ROLL, mc.MANG_FIRE),
               'trebuchet': (mc.TREB_IDLE, mc.TREB_IDLE, mc.TREB_FIRE)}[name]
        pick = tbl[2] if move == 'attack' else (tbl[1] if move == 'walk' else tbl[0])
        mc.SIEGE[name](mc.machine_pose(pick)(t), fw, mc._mats())
        return 6.0, 5.0

    if name in mc.SHIPS:                                     # the fleet
        pick = {'attack': mc.SEA_FIRE, 'walk': mc.SEA_RUN}.get(move, mc.SEA_IDLE)
        mc.build_ship(mc.SHIPS[name], mc.machine_pose(pick)(t), fw, mc._mats(), team)
        return mc.SHIPS[name]['len'] * 1.4, 4.0

    if name in pr.PROPS:                                     # trees, ore, bushes
        fn, variants = pr.PROPS[name]
        fn(int(move) if (move or '').isdigit() else 0, fw, pr._mats())
        return 6.0, 5.0

    got = _building(name, t)                                 # else: a building
    if got:
        return got[0] * 1.6, got[1]
    return None


def main():
    rest, flags = _args()
    if not rest:
        print('Aufruf: npm run show -- <name> [bewegung|variante] [epoche]')
        return
    name = rest[0]
    move = rest[1] if len(rest) > 1 else None
    age = int(rest[2]) if len(rest) > 2 and rest[2].isdigit() else None

    bb.clear_scene()
    bb.setup_world()
    got = build(name, move, age)
    if not got:
        print('SHOW unbekannt: %s' % name)
        return
    size, height = got
    _frame(size, height)
    n = len([o for o in bpy.context.collection.objects if o.type == 'MESH'])
    print('SHOW %s%s%s -- %d Teile' % (
        name, ' / ' + move if move else '', ' / Epoche %d' % age if age is not None else '', n))

    if flags.get('blend'):
        dest = os.path.abspath(flags['blend'])
        bpy.ops.wm.save_as_mainfile(filepath=dest)
        print('BLEND %s' % dest)


main()
