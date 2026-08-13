import math
from mathutils import Vector
from .primitives import DOOR_OUT, FWD, SIDE, UPV, cyl, obox, seg, tube
from .materials import mat, tex_mat
from .figures import _worker
from .farmcraft import _workhut


def build_lumberjack(spec):
    """A woodcutter's hut, a log pile, a chopping block and a sawing trestle.

    The saw is the point of the yard. A stone-age saw is not a metal plate but
    a row of small flint teeth bedded in resin along the underside of a wooden
    back -- the same composite construction as the hafted microlith sickles --
    and it is drawn, not pushed. Felling stays the axe's work; the saw is for
    cutting a trunk to length, which is why it lives at the trestle while the
    axe stands in the block.
    """
    post = mat('lu_post', (0.36, 0.27, 0.18), 0.88)
    pole = mat('lu_pole', (0.48, 0.36, 0.22), 0.88)
    daub = tex_mat('lu_daub', 'plaster', (0.70, 0.63, 0.49))
    wattle = tex_mat('lu_wattle', 'timber', (0.44, 0.34, 0.20))
    thatch = tex_mat('lu_thatch', 'thatch', (0.50, 0.40, 0.20))
    bark = mat('lu_bark', (0.44, 0.34, 0.22), 0.9)
    cut = tex_mat('lu_cut', 'timber', (0.76, 0.64, 0.42))
    flint = mat('lu_flint', (0.54, 0.54, 0.52), 0.55)
    resin = mat('lu_resin', (0.30, 0.24, 0.18), 0.8)
    dark = mat('lu_dark', (0.08, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    door = _workhut(spec, post, daub, wattle, thatch, dark)

    # Which way the trunk lies decides whether the saw is visible at all, and
    # it took three renders to get right. Along SIDE the sawyer at its end
    # faces straight across the view and renders edge on. Turned thirty
    # degrees the other way -- LOG_AX runs from the far side of the yard down
    # toward the camera -- he stands at the near end, nearest the camera of
    # anything in the scene, and the saw lies along the trunk between him and
    # it. That last part matters more than it sounds: the animated layers have
    # no depth against the body, so a sawyer standing behind the trunk gets
    # painted over it and the trunk appears to pass through his chest.
    LOG_AX = (FWD * 0.866 - SIDE * 0.5).normalized()
    LOG_CR = (SIDE * 0.866 + FWD * 0.5).normalized()
    tr = FWD * (w * 0.30) + SIDE * (d * 0.14)
    top, rad = 0.24, 0.090
    for s_ in (-1, 1):                                # two crossed-leg frames
        c = tr + LOG_AX * (d * 0.15 * s_)
        for k_ in (-1, 1):
            seg('leg', c + LOG_CR * (0.20 * k_),
                c - LOG_CR * (0.20 * k_) + UPV * top, 0.030, 0.030, pole)
        seg('cradle', c + LOG_CR * 0.10 + UPV * top,
            c - LOG_CR * 0.10 + UPV * top, 0.020, 0.020, pole)
    lift = UPV * (top + rad)
    tube('trunk', [tr - LOG_AX * 0.46 + lift, tr + LOG_AX * 0.46 + lift],
         [(rad, rad), (rad, rad)], bark, UPV, seg=10,
         round0=False, round1=False)
    obox('cutend', tr - LOG_AX * 0.46 + lift, LOG_AX * 0.012, LOG_CR * rad,
         UPV * rad, cut)
    kerf = tr + LOG_AX * 0.30
    obox('kerf', kerf + lift + LOG_CR * (rad * 0.72) - UPV * 0.02,
         LOG_AX * 0.010, LOG_CR * (rad * 0.5), UPV * 0.070, cut)
    for k in range(7):                                # sawdust under the kerf
        a = k * 1.1
        p = kerf + Vector((math.cos(a) * 0.10, math.sin(a) * 0.10, 0.008))
        obox('dust', p, FWD * 0.045, SIDE * 0.038, UPV * 0.008, cut)

    # Three abreast, two high and end-on to the camera, this read as a rack
    # of barrels. Laid along the trestle's own axis the logs read as timber.
    pile = -FWD * (w * 0.02) - SIDE * (d * 0.36)
    for col, row in ((-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1)):
        c = (pile + LOG_AX * (col * 0.170) + LOG_AX * (row * 0.085)
             + UPV * (0.085 + row * 0.160))
        end = 0.30 + (0.045 if (col + row) % 2 else -0.03)
        tube('log', [c - LOG_CR * 0.30, c + LOG_CR * end],
             [(0.080, 0.080), (0.080, 0.080)], bark, UPV, seg=10,
             round0=False, round1=False)
        obox('logend', c + LOG_CR * end, LOG_CR * 0.012, LOG_AX * 0.078,
             UPV * 0.078, cut)

    blk = FWD * (w * 0.06) + SIDE * (d * 0.42)        # block with the axe in it
    cyl('block', blk.x, blk.y, 0, 0.24, 0.155, bark, seg=12)
    cyl('blocktop', blk.x, blk.y, 0.235, 0.25, 0.155, cut, seg=12)
    # the axe left standing in the block: short haft, broad polished head,
    # because a stone blade is wide and blunt-shouldered, not a steel wedge
    seg('axehaft', blk + UPV * 0.26,
        blk - FWD * 0.02 + SIDE * 0.13 + UPV * 0.50, 0.017, 0.017, pole)
    obox('axehead', blk + UPV * 0.295, FWD * 0.030, SIDE * 0.090,
         UPV * 0.058, flint)
    obox('axelash', blk + UPV * 0.265, FWD * 0.022, SIDE * 0.030, UPV * 0.022,
         resin)
    for k in range(5):                                # split billets
        a = k * 1.3
        p = blk + Vector((math.cos(a) * 0.34, math.sin(a) * 0.34, 0.05))
        obox('billet', p, FWD * 0.15, SIDE * 0.05, UPV * 0.05, cut)

    # a spare saw hung on the side wall, so the tool reads in the still body
    sx_, sy_ = -w * 0.13, d * 0.10 - d * 0.45 * 0.5 - 0.04
    obox('sawback', Vector((sx_ + 0.03, sy_, 0.52)), Vector((0.18, 0, 0)),
         Vector((0, 0.012, 0)), UPV * 0.021, pole)
    obox('sawtar', Vector((sx_ + 0.03, sy_ - 0.003, 0.494)),
         Vector((0.17, 0, 0)), Vector((0, 0.010, 0)), UPV * 0.008, resin)
    for k in range(9):
        obox('sawtooth', Vector((sx_ - 0.13 + k * 0.038, sy_ - 0.006, 0.481)),
             Vector((0.010, 0, 0)), Vector((0, 0.008, 0)), UPV * 0.011, flint)
    obox('sawgrip', Vector((sx_ - 0.20, sy_, 0.52)), Vector((0.035, 0, 0)),
         Vector((0, 0.017, 0)), UPV * 0.027, pole)

    stand = door + DOOR_OUT * 0.20
    work = tr + LOG_AX * 0.66 + LOG_CR * 0.17   # beside the near end, and a
    #                                          hand's width out from the axis
    log = tr + lift
    return {'apex': 1.22, 'wallTop': 0.80, 'bw': w * 0.42, 'bd': d * 0.45,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'axis': (-LOG_AX.x, -LOG_AX.y, 0.0), 'log': (log.x, log.y, log.z)}


# The stroke of a flint-toothed saw: long, level, and worked on the draw. The
# teeth are bedded in resin along the underside of a wooden back, so a hard
# push would peel them out -- it cuts coming back, which is why the body sinks
# into the pull and the return is loose.
SAW_T = {
    'gf':   [(0.00, 0.14), (0.42, 0.50), (0.52, 0.52), (0.92, 0.16)],
    'gz':   [(0.00, 1.10), (0.42, 1.05), (0.52, 1.05), (0.92, 1.10)],
    'lean': [(0.00, 24.0), (0.42, 12.0), (0.52, 11.0), (0.92, 23.0)],
    'knee': [(0.00, 0.20), (0.42, 0.08), (0.52, 0.07), (0.92, 0.19)],
    'haft': [(0.00, -7.0), (0.42, -2.0), (0.92, -7.0)],
    'fa': [(0.0, -0.26)], 'fb': [(0.0, 0.22)],
}


def lu_sawyer(s, geo, t):
    """Crosscutting the trunk to length at the trestle, saw in one hand and
    the other flat on the log to hold it."""
    p = geo['work']
    _worker(SAW_T, t, (p[0], p[1], 0.0), Vector(geo['axis']), 'saw', hands=1)


