# ---------------------------------------------------------------------------
# villager_preview.py - the two things you need while building the figure.
#
#   blender --background --factory-startup --python tools/villager_preview.py \
#           -- chop                     # a big sheet you can actually look at
#   blender --background --factory-startup --python tools/villager_preview.py \
#           -- chop --measure           # every part's world bounds, sorted
#   blender --background --factory-startup --python tools/villager_preview.py \
#           -- chop --blend             # write tools/villager.blend to open
#
# At sprite scale a villager is 24 px, and 24 px will hide anything: a torso
# built twice as wide as it should be, a head fused to the collar, a coat
# reading as a crate. Every one of those got past a look at the real sheet and
# only showed up at 130 px per metre, which is what this renders. Keep it.
# ---------------------------------------------------------------------------
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_villager as v

PREVIEW_PX_PER_M = 130.0        # ~8x sprite scale
PREVIEW_FRAMES = 4              # a quarter of the loop is enough to judge a pose


def measure(action, kit=None):
    """Print the world extent of every part, tallest first.

    Guessing at proportions from a render is how the figure ended up with a
    metre-wide chest: the box helpers take *half* extents, so a number that
    looks like a width is a width times two. This prints the truth."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = v._mats(v.KITS[0])
    team = v.bb.mat('preview_team', (0.85, 0.25, 0.25), 0.8)
    v.build_villager(v.poser(action)(0.42), v.FACING['r'], M, team, v.KITS[0])
    rows = []
    for o in bpy.context.collection.objects:
        if o.type != 'MESH':
            continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        rows.append((max(p.z for p in pts), min(p.z for p in pts),
                     max(p.x for p in pts) - min(p.x for p in pts), o.name))
    rows.sort(reverse=True)
    for top, bot, dx, name in rows:
        print('top=%6.3f bot=%6.3f dx=%5.3f  %s' % (top, bot, dx, name))
    print('FIGUR  %.3f m hoch' % (max(r[0] for r in rows) - min(r[1] for r in rows)))


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    flags = [a for a in args if a.startswith('--')]
    names = [a for a in args if not a.startswith('--')]
    action = ([a for a in names if not a.isdigit()] or ['chop'])[0]
    age = int(([a for a in names if a.isdigit()] or ['0'])[0])
    kit = v.KITS[age]

    if '--measure' in flags:
        measure(action, kit)
        return

    if '--blend' in flags:
        # a single posed figure, lit and framed, to open in Blender and poke at
        v.bb.clear_scene()
        v.bb.setup_world()
        M = v._mats(kit)
        team = v.bb.mat('preview_team', (0.23, 0.49, 0.85), 0.8)
        v.build_villager(v.poser(action)(0.42), v.FACING['r'], M, team, kit)
        dest = os.path.join(HERE, 'villager_a%d_%s.blend' % (age, action))
        bpy.ops.wm.save_as_mainfile(filepath=dest)
        print('BLEND %s' % dest)
        return

    v.PX_PER_M = PREVIEW_PX_PER_M
    v.SS = 2
    v.CELL_PAD = 8
    out = os.path.join(os.path.dirname(HERE), 'assets', 'units')
    info = v.render_sheet('preview_' + action, v.poser(action), PREVIEW_FRAMES, out, kit)
    print('PREVIEW %s -> assets/units/preview_%s.png %s' % (action, action, info))



if __name__ == '__main__':
    main()
