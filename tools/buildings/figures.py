import bpy
import math
from mathutils import Vector
from .primitives import UPV, box, PX_PER_UNIT
from .materials import mat


# key -> [(layer name, frames, seconds per loop, builder)]
TILE_M = PX_PER_UNIT / 15.9        # a tile is this many of the figures' metres


def place_figure(pose, pos, fw, age=3, tool=None, hands=2):
    """Drop one of the villagers into a building scene, at the right size.

    The figures are modelled at human scale (1.74 m) and the buildings in tile
    units, so a person only belongs in here through this conversion. Imported
    lazily: blender_villager imports this module, and at module level that
    would be a cycle.
    """
    import blender_villager as bv
    import blender_soldiers as bs
    bv.TOOLS.update(bs.WEAPONS)
    kit = bv.KITS[age]
    M = bv._mats(kit)
    before = set(bpy.data.objects)
    p = dict(bv.DEFAULTS)
    p.update(pose)
    p['tool'] = tool
    p['hands'] = hands
    p['basket'] = False
    bv.build_villager(p, fw, M, mat('fig_team', (0.30, 0.45, 0.78), 0.8), kit)
    k = 1.0 / TILE_M
    for o in bpy.data.objects:
        if o in before or o.type != 'MESH':
            continue
        o.scale = (k, k, k)
        o.location = (pos[0], pos[1], pos[2])


def _frame_posts(x0, x1, y0, y1, z0, z1, r, m, step=None):
    """A row of uprights along a rectangle -- an arcade, a palisade, a frame."""
    xs = [x0, x1] if step is None else [x0 + i * (x1 - x0) / step for i in range(step + 1)]
    ys = [y0, y1] if step is None else [y0 + i * (y1 - y0) / step for i in range(step + 1)]
    for x in xs:
        for y in (y0, y1):
            box('post', x, y, z0, z1, r, r, m)
    for y in ys:
        for x in (x0, x1):
            box('post', x, y, z0, z1, r, r, m)


# --- the people who work these places --------------------------------------
def _worker(table, t, pos, fw, tool, hands=2, age=0):
    import blender_villager as bv
    pose = {k: bv._key(t, v) for k, v in table.items()}
    place_figure(pose, pos, fw, age=age, tool=tool, hands=hands)


# --- the errand ------------------------------------------------------------
# All three huts animate a job rather than a gesture. A figure swinging on the
# spot says "somebody is here"; a figure that carries something out of the
# door, puts it somewhere and comes back says what the building is for, and
# that is the only thing a 2x2 sprite has room to say.
CARRY = {'gf': 0.32, 'gz': 0.98, 'lean': 13.0}
REACH = {'gf': 0.36, 'gz': 1.24, 'lean': 2.0}


def _walkpose(t, **over):
    import blender_villager as bv
    p = {k: bv._key(t, v) for k, v in bv.WALK.items()}
    p.update(over)
    return p


def _grip(pose, p, fw):
    """Where a placed figure's hands come out, in tile units."""
    return Vector((p.x, p.y, 0.0)) + (fw * pose['gf'] + UPV * pose['gz']) / TILE_M


def _haul(t, a, b, hook, face, draw, age=0, reach=None):
    """Out of the doorway with a load, across the yard, hang it up, and back.

    The load is drawn wherever the hands are until it is hung and on the hook
    afterwards, so something actually arrives somewhere over the loop.

    `reach` is where the hands end up when the load is put down. It defaults
    to hanging something on a drying bar, which is chest high; a board waist
    high needs a different one, or the figure reaches over its own head.
    """
    reach = reach or REACH
    out = (b - a).normalized()
    if t < 0.08:                                   # straightening up outside
        u = t / 0.08
        pose = _walkpose(0.0, gf=CARRY['gf'], gz=CARRY['gz'],
                         lean=CARRY['lean'] + 24 * (1 - u), knee=0.22 * (1 - u))
        p, fw, hands = a, out, 2
    elif t < 0.40:                                 # across the yard
        u = (t - 0.08) / 0.32
        pose = _walkpose(u * 2.0, **CARRY)
        p, fw, hands = a.lerp(b, u), out, 2
    elif t < 0.62:                                 # lift it onto the bar
        u = min(1.0, (t - 0.40) / 0.17)
        s = math.sin(u * math.pi * 0.5)
        pose = _walkpose(0.0, fa=-0.20, fb=0.18,
                         gf=CARRY['gf'] + (reach['gf'] - CARRY['gf']) * s,
                         gz=CARRY['gz'] + (reach['gz'] - CARRY['gz']) * s,
                         lean=CARRY['lean'] + (reach['lean'] - CARRY['lean']) * s)
        p, fw, hands = b, face, 2
    elif t < 0.70:                                 # hands down again, empty
        u = (t - 0.62) / 0.08
        pose = _walkpose(0.0, fa=-0.20, fb=0.18, gf=reach['gf'],
                         gz=reach['gz'] - 0.26 * u, lean=reach['lean'] + 10 * u)
        p, fw, hands = b, face, 2
    elif t < 0.94:                                 # and back for the next one
        u = (t - 0.70) / 0.24
        pose = _walkpose(u * 2.0, lean=8.0)
        p, fw, hands = b.lerp(a, u), -out, 0
    else:
        pose = _walkpose(0.0, lean=8.0)
        p, fw, hands = a, -out, 0
    place_figure(pose, (p.x, p.y, 0.0), fw, age=age, tool=None, hands=hands)
    if t < 0.62:
        draw(_grip(pose, p, fw), False)
    else:
        draw(hook, True)


