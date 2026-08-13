import math
from mathutils import Vector, Euler
from .primitives import FWD, SIDE, UPV, _doorway, ball, box, cyl, dome, gable, obox, seg
from .materials import mat, tex_mat
from .farmcraft import _hurdle


# ---------------------------------------------------------------------------
# the house
# ---------------------------------------------------------------------------
def build_house(spec):
    """A dwelling-byre longhouse: the family at one end, the stock at the
    other, under one roof and behind one wall.

    That is what the excavated plans of these houses are -- a long rectangle
    with a partition and two doors, not a cottage. The trench cut round the
    wall foot is the other thing every plan shows: an earth-walled house is
    destroyed by the water coming off its own thatch long before it is
    destroyed by anything else, so the water is led away from the sill.
    """
    daub = tex_mat('ho_daub', 'plaster', (0.80, 0.74, 0.60))
    post = tex_mat('ho_post', 'darkwood', (0.36, 0.27, 0.17))
    pole = tex_mat('ho_pole', 'timber', (0.48, 0.37, 0.22))
    thatch = tex_mat('ho_thatch', 'thatch', (0.54, 0.44, 0.22))
    soot = mat('ho_soot', (0.24, 0.21, 0.17), 0.96)
    dark = mat('ho_dark', (0.08, 0.07, 0.06), 0.96)
    earth = tex_mat('ho_earth', 'sooty', (0.24, 0.19, 0.13))
    stone = tex_mat('ho_stone', 'stone', (0.56, 0.54, 0.49))
    dung = tex_mat('ho_dung', 'sooty', (0.33, 0.27, 0.17))
    straw = tex_mat('ho_straw', 'thatch', (0.70, 0.60, 0.34))

    w, d = float(spec['w']), float(spec['h'])
    cx, cy = -w * 0.02, d * 0.02
    lng, acr = w * 0.82, d * 0.44         # long axis along X, ridge along X
    # The eaves barely oversail on the two walls the camera looks at. A thatch
    # that carries its water clear of an earth wall has to project much
    # further than this, and it did -- but the sun is at sixty degrees here,
    # and the first pass put the whole of both doorways under the overhang.
    wall, ridge = 0.66, 0.52

    # the trench, which is cut before anything stands on the sill
    for s_ in (-1, 1):
        box('trench', cx, cy + (acr * 0.5 + 0.12) * s_, -0.07, 0.012,
            lng + 0.34, 0.16, earth)
        box('trench2', cx + (lng * 0.5 + 0.12) * s_, cy, -0.07, 0.012,
            0.16, acr + 0.34, earth)
    box('sill', cx, cy, -0.01, 0.07, lng * 1.04, acr * 1.06, stone)
    box('walls', cx, cy, 0.05, wall, lng, acr, daub)
    # the wall is split timbers set on end and pegged to a plate; the daub is
    # the skin over them, and the timbers still show through it
    for k in range(9):
        x = cx - lng * 0.5 + lng * (k + 0.5) / 9.0
        for s_ in (-1, 1):
            cyl('wallpost', x, cy + acr * 0.5 * s_, 0.04, wall + 0.02, 0.028,
                post, seg=6)
    for s_ in (-1, 1):
        box('plate', cx, cy + acr * 0.5 * s_, wall - 0.02, wall + 0.04,
            lng * 1.02, 0.06, post)

    o = gable('roof', 0, 0, wall, wall, acr * 1.18, lng * 1.10, ridge, thatch)
    o.rotation_euler = Euler((0, 0, math.radians(90)))
    o.location = (cx, cy, 0)
    # No chimney. The smoke finds its way out through the thatch, which is
    # why these roofs are black over the hearth end and clean over the byre --
    # so the ridge is laid in two pieces, one of them sooted.
    seg('ridgepole', Vector((cx - lng * 0.56, cy, wall + ridge + 0.01)),
        Vector((cx + lng * 0.04, cy, wall + ridge + 0.01)), 0.030, 0.026, pole)
    seg('ridgesoot', Vector((cx + lng * 0.02, cy, wall + ridge + 0.01)),
        Vector((cx + lng * 0.56, cy, wall + ridge + 0.01)), 0.032, 0.028, soot)
    for k in range(5):                    # spars weighting the thatch down
        x = cx - lng * 0.44 + k * lng * 0.22
        seg('spar', Vector((x, cy - acr * 0.74, wall - 0.03)),
            Vector((x, cy, wall + ridge)), 0.014, 0.014, pole)

    # --- the two doors, both on the wall the camera looks at ---------------
    yw = cy - acr * 0.5
    door = Vector((cx + lng * 0.26, yw, 0.0))
    _doorway(door + UPV * 0.26, Vector((0.0, -1.0, 0.0)),
             Vector((1.0, 0.0, 0.0)), 0.13, 0.26, post, dark)
    obox('threshold', door + Vector((0.0, -0.05, 0.024)),
         Vector((0.16, 0.0, 0.0)), Vector((0.0, 0.06, 0.0)), UPV * 0.024, post)
    obox('bench', door + Vector((0.40, -0.14, 0.20)), Vector((0.22, 0.0, 0.0)),
         Vector((0.0, 0.08, 0.0)), UPV * 0.022, pole)
    for s_ in (-1, 1):
        seg('benchleg', door + Vector((0.40 + 0.17 * s_, -0.14, 0.0)),
            door + Vector((0.40 + 0.17 * s_, -0.14, 0.20)), 0.020, 0.020, pole)

    byre = Vector((cx - lng * 0.28, yw, 0.0))
    obox('byrehole', byre - Vector((0.0, 0.04, 0.0)) + UPV * 0.24,
         Vector((0.21, 0.0, 0.0)), Vector((0.0, 0.06, 0.0)), UPV * 0.24, dark)
    for s_ in (-1, 1):
        seg('byrejamb', byre + Vector((0.24 * s_, 0.0, 0.0)),
            byre + Vector((0.24 * s_, 0.0, 0.52)), 0.030, 0.030, post)
    obox('byrelintel', byre + UPV * 0.53, Vector((0.28, 0.0, 0.0)),
         Vector((0.0, 0.05, 0.0)), UPV * 0.035, post)
    for k in range(3):                    # a hurdle set across the opening
        obox('byrebar', byre - Vector((0.0, 0.07, 0.0))
             + UPV * (0.09 + k * 0.13), Vector((0.21, 0.0, 0.0)),
             Vector((0.0, 0.014, 0.0)), UPV * 0.020, pole)
    obox('bedding', byre + Vector((0.0, -0.20, 0.03)),
         Vector((0.24, 0.0, 0.0)), Vector((0.0, 0.16, 0.0)), UPV * 0.030, straw)

    # the yard in front of the byre: a fold of hurdles and the midden
    p0 = Vector((cx - lng * 0.62, yw - 0.18, 0.0))
    p1 = Vector((cx - lng * 0.62, yw - 0.84, 0.0))
    p2 = Vector((cx + lng * 0.02, yw - 0.84, 0.0))
    _hurdle(p0, p1, 0.34, post, pole, posts=2, rows=3)
    _hurdle(p1, p2, 0.34, post, pole, posts=3, rows=3)
    md = Vector((cx - lng * 0.36, yw - 0.54, 0.0))
    dome('midden', md.x, md.y, 0.0, 0.19, dung, seg=10, rings=3)
    for k in range(4):
        a = k * 1.6
        seg('mucked',
            md + Vector((math.cos(a) * 0.14, math.sin(a) * 0.14, 0.03)),
            md + Vector((math.cos(a) * 0.24, math.sin(a) * 0.24, 0.02)),
            0.020, 0.014, straw)

    # the household end: the quern by the door, and the water jar beside it
    q = door + Vector((0.34, -0.30, 0.0))
    obox('quern', q + UPV * 0.07, FWD * 0.15, SIDE * 0.12, UPV * 0.05, stone)
    ball('muller', q + UPV * 0.13, 0.065, 0.052, 0.040, stone, FWD, SIDE)
    j = door + Vector((-0.30, -0.34, 0.0))
    cyl('jar', j.x, j.y, 0.0, 0.20, 0.09, dung, seg=10, r_top=0.06)

    return {'apex': wall + ridge + 0.03, 'wallTop': wall,
            'bw': lng, 'bd': acr}


