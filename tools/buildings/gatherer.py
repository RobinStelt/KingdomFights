import math
from mathutils import Vector
from .primitives import DOOR_OUT, FWD, SIDE, UPV, ball, cyl, dome, obox, seg
from .materials import mat, tex_mat
from .figures import _haul
from .farmcraft import _dryrack, _workhut


def _herbbunch(p, m_leaf, m_tie, scale=1.0):
    """A bundle of herbs hung head down: a tie, then sprigs fanning out below.

    Drying is the storage method the archaeobotany and the ethnography both
    point to for leaf and root alike, and a bundle hung from a bar is what
    that looks like. Drawn as fanned sprigs rather than one block because at
    forty pixels a green block is a green block and a fan reads as foliage.
    """
    obox('tie', p - UPV * 0.02, FWD * 0.016, SIDE * 0.016, UPV * 0.020, m_tie)
    for k in range(7):
        a = -0.9 + k * 0.30
        tip = p + Vector((math.sin(a) * 0.075 * scale, math.cos(a) * 0.030,
                          -0.17 * scale))
        seg('sprig', p - UPV * 0.025, tip, 0.013 * scale, 0.011 * scale, m_leaf)
    for k in range(5):                        # leaves, to give the bunch mass
        a = -0.8 + k * 0.4
        c = p + Vector((math.sin(a) * 0.055 * scale, math.cos(a) * 0.022,
                        -0.105 * scale))
        obox('leaf', c, FWD * 0.032 * scale, SIDE * 0.030 * scale,
             UPV * 0.030 * scale, m_leaf)


def build_gatherer(spec):
    """A gatherer's hut, hung about with everything that is drying.

    What this building has to say is "herbs", so they are on the drying frame
    in the yard, on a line under the eaves of the side wall, and heaped in the
    baskets by the door -- three places, because one rack of green reads as
    one green smudge and three read as a habit.
    """
    post = mat('ga_post', (0.38, 0.28, 0.18), 0.88)
    pole = mat('ga_pole', (0.48, 0.36, 0.22), 0.88)
    daub = tex_mat('ga_daub', 'plaster', (0.74, 0.67, 0.52))
    wattle = tex_mat('ga_wattle', 'timber', (0.46, 0.36, 0.22))
    thatch = tex_mat('ga_thatch', 'thatch', (0.54, 0.45, 0.24))
    bast = tex_mat('ga_bast', 'thatch', (0.74, 0.66, 0.40))
    herb = mat('ga_herb', (0.28, 0.44, 0.17), 0.85)
    herb2 = mat('ga_herb2', (0.42, 0.56, 0.24), 0.85)
    tie = mat('ga_tie', (0.74, 0.68, 0.46), 0.9)
    stone = tex_mat('ga_stone', 'stone', (0.54, 0.52, 0.48))
    dark = mat('ga_dark', (0.08, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    door = _workhut(spec, post, daub, wattle, thatch, dark, wall=0.76,
                    ridge=0.38)

    frame = FWD * (w * 0.42) + SIDE * (d * 0.12)
    bar = _dryrack(frame, d * 0.22, 0.42, pole)
    for k in range(6):                                 # the main drying frame
        p = bar + SIDE * ((0.02 + k * 0.072) * d)
        _herbbunch(p, herb if k % 2 else herb2, tie)

    # a second line under the eaves of the side wall, out of the sun that
    # bleaches the leaf -- and it fills a wall the camera looks straight at
    ex, ey = -w * 0.13, d * 0.10 - d * 0.45 * 0.5 - 0.05
    seg('eaveline', Vector((ex - 0.34, ey, 0.60)), Vector((ex + 0.34, ey, 0.60)),
        0.013, 0.013, pole)
    for k in range(5):
        _herbbunch(Vector((ex - 0.28 + k * 0.14, ey, 0.60)),
                   herb2 if k % 2 else herb, tie, scale=0.8)

    # baskets by the door, heaped with what came in this morning
    for ox, oy, s_ in ((0.30, -0.30, 0.15), (0.16, -0.46, 0.13),
                       (0.44, -0.14, 0.12)):
        p = FWD * (w * ox) + SIDE * (d * oy)
        cyl('basket', p.x, p.y, 0.0, s_ * 1.5, s_, bast, seg=10, r_top=s_ * 1.15)
        dome('heap', p.x, p.y, s_ * 1.38, s_ * 0.98, herb2, seg=10, rings=3)
        for j in range(3):                     # sprigs sticking out of it
            a = j * 2.1
            seg('sprig', Vector((p.x, p.y, s_ * 1.5)),
                Vector((p.x + math.cos(a) * s_ * 1.2,
                        p.y + math.sin(a) * s_ * 1.2, s_ * 2.0)),
                0.012, 0.010, herb)

    q = FWD * (w * 0.10) - SIDE * (d * 0.30)           # the saddle quern
    obox('quern', q + UPV * 0.07, FWD * 0.16, SIDE * 0.12, UPV * 0.045, stone)
    ball('muller', q + UPV * 0.13, 0.070, 0.056, 0.042, stone, FWD, SIDE)

    stand = door + DOOR_OUT * 0.20
    hook = bar - SIDE * (d * 0.22)
    work = hook - DOOR_OUT * 0.15
    return {'apex': 1.16, 'wallTop': 0.76, 'bw': w * 0.42, 'bd': d * 0.45,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def ga_herbal(s, geo, t):
    """A bunch of herbs carried out and hung with the rest to dry."""
    herb = mat('ga_herb', (0.28, 0.44, 0.17), 0.85)
    tie = mat('ga_tie', (0.74, 0.68, 0.46), 0.9)

    def draw(p, hung):
        _herbbunch(p if hung else p + UPV * 0.10, herb, tie,
                   scale=1.0 if hung else 0.9)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          DOOR_OUT, draw)


