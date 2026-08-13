import math
from mathutils import Vector
from .primitives import DOOR_OUT, FWD, SIDE, UPV, cyl, obox, seg
from .materials import EXTRA, mat, tex_mat
from .figures import _haul
from .farmcraft import _dryrack, _workhut


def build_hunter(spec):
    """A hunter's hut with the drying rack in the yard.

    Meat that is not dried or smoked within a day of the kill is lost, and
    dried strips leave nothing an excavation can find -- the storage is
    inferred from elevated caches and hearths, never dug up whole. So the rack
    stands where the hunter can watch it from his own doorway, and that short
    walk from door to rack is what the building animates.
    """
    post = mat('hu_post', (0.36, 0.26, 0.17), 0.88)
    pole = mat('hu_pole', (0.48, 0.36, 0.22), 0.88)
    daub = tex_mat('hu_daub', 'plaster', (0.70, 0.62, 0.48))
    wattle = tex_mat('hu_wattle', 'timber', (0.44, 0.34, 0.20))
    thatch = tex_mat('hu_thatch', 'thatch', (0.50, 0.40, 0.20))
    hide = tex_mat('hu_hide', 'sooty', (0.52, 0.40, 0.26))
    meat = mat('hu_meat', (0.58, 0.23, 0.19), 0.72)
    bone = mat('hu_bone', (0.80, 0.76, 0.62), 0.7)
    ash = mat('hu_ash', (0.26, 0.24, 0.22), 0.95)
    glow = mat('hu_glow', EXTRA['glow'], 0.4, emit=0.9)
    dark = mat('hu_dark', (0.08, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    door = _workhut(spec, post, daub, wattle, thatch, dark)

    rack = FWD * (w * 0.44) + SIDE * (d * 0.14)
    bar = _dryrack(rack, d * 0.20, 0.42, pole)
    for k in range(5):                                 # strips already drying
        p = bar + SIDE * (k * 0.085 * d)
        obox('strip', p - UPV * 0.13, FWD * 0.014, SIDE * 0.032, UPV * 0.12, meat)

    fire = FWD * (w * 0.16) - SIDE * (d * 0.30)
    cyl('firering', fire.x, fire.y, 0.0, 0.07, 0.19, ash, seg=10)
    cyl('embers', fire.x, fire.y, 0.05, 0.08, 0.095, glow, seg=10)
    for k in range(3):
        a = k * 2.1
        seg('log', fire + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, 0.06)),
            fire + Vector((-math.cos(a) * 0.15, -math.sin(a) * 0.15, 0.06)),
            0.020, 0.020, pole)

    # a hide pegged out on a frame against the side wall -- the other half of
    # what a hunter brings home, and that wall is one the camera can see
    hx, hy = -w * 0.16, d * 0.10 - d * 0.45 * 0.5 - 0.06
    for s_ in (-1, 1):
        seg('hidepost', Vector((hx + 0.21 * s_, hy, 0.0)),
            Vector((hx + 0.21 * s_, hy, 0.60)), 0.020, 0.020, pole)
    seg('hidebar', Vector((hx - 0.21, hy, 0.58)), Vector((hx + 0.21, hy, 0.58)),
        0.015, 0.015, pole)
    obox('pelt', Vector((hx, hy - 0.015, 0.40)), Vector((0.175, 0, 0)),
         Vector((0, 0.010, 0)), UPV * 0.155, hide)
    for k in range(4):                                 # pegged out at the edge
        obox('peg', Vector((hx - 0.15 + k * 0.10, hy - 0.022, 0.245)),
             Vector((0.012, 0, 0)), Vector((0, 0.012, 0)), UPV * 0.012, bone)

    ant = -FWD * (w * 0.34) - SIDE * (d * 0.10)
    seg('antlerpost', ant, ant + UPV * 0.72, 0.030, 0.030, pole)
    for s_ in (-1, 1):
        seg('antler', ant + UPV * 0.70, ant + UPV * 0.94 + SIDE * (0.16 * s_)
            + FWD * 0.06, 0.016, 0.014, bone)

    # He walks out of the door and comes at the rack from the side, so the
    # camera gets him three-quarter on and the empty end of the bar is free.
    stand = door + DOOR_OUT * 0.20
    hook = bar - SIDE * (d * 0.20)
    work = hook - DOOR_OUT * 0.15
    return {'apex': 1.22, 'wallTop': 0.80, 'bw': w * 0.42, 'bd': d * 0.45,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def hu_butcher(s, geo, t):
    """Venison out of the hut and onto the rack. Meat not dried within a day
    of the kill is lost, so this is the errand the hut exists for."""
    meat = mat('hu_meat', (0.58, 0.23, 0.19), 0.72)
    fat = mat('hu_fat', (0.80, 0.72, 0.58), 0.7)

    def draw(p, hung):
        if hung:
            obox('strip', p - UPV * 0.14, FWD * 0.014, SIDE * 0.034,
                 UPV * 0.13, meat)
        else:
            obox('slab', p, FWD * 0.030, SIDE * 0.085, UPV * 0.055, meat)
            obox('slabedge', p + UPV * 0.056, FWD * 0.028, SIDE * 0.082,
                 UPV * 0.010, fat)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          DOOR_OUT, draw)


