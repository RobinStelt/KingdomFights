import math
from mathutils import Vector
from .primitives import FWD, SIDE, _doorway, box, cyl, gable, pyramid
from .materials import EXTRA, ROOF_COLOR, mat, tex_mat
from .clutter import C_anvilset
from .figures import place_figure


def build_blacksmith(spec):
    """A forge, not a shed: the hearth is open to the yard.

    Everything that says smithy is outside the walls -- the stone hearth with
    its hood, the bellows on their frame, the anvil on its stump, the slack tub
    and the bar stock leaning by the door. Put them inside and the building is
    a house with a chimney.
    """
    stone = tex_mat('bs_stone', 'stone', (0.46, 0.43, 0.40))
    soot = tex_mat('bs_soot', 'sooty', (0.30, 0.28, 0.26))
    oak = tex_mat('bs_oak', 'darkwood', (0.34, 0.25, 0.16))
    tiles = tex_mat('bs_tile', 'tile', ROOF_COLOR['tile'])
    iron = mat('bs_iron', (0.34, 0.34, 0.36), 0.5)
    glow = mat('bs_glow', EXTRA['glow'], 0.4, emit=4.0)

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.60, d * 0.66
    hz = 0.72
    box('walls', -w * 0.14, 0, 0, hz, sx, sy, stone)
    gable('roof', -w * 0.14, 0, hz, hz, sx * 1.12, sy * 1.12, 0.22 * min(w, d), tiles)
    apex = hz + 0.22 * min(w, d)
    box('chimney', -w * 0.14 - sx * 0.30, -sy * 0.24, hz * 0.5, apex + 0.34,
        0.17, 0.17, stone)
    box('chimcap', -w * 0.14 - sx * 0.30, -sy * 0.24, apex + 0.34, apex + 0.40,
        0.22, 0.22, soot)
    _doorway(FWD * (sy * 0.52) - FWD * w * 0.14 * 0, FWD, SIDE, 0.16, 0.26, oak,
             mat('bs_dark', (0.08, 0.07, 0.06), 0.95))

    # --- the yard: hearth, bellows, anvil, tub -------------------------------
    hearth = FWD * (w * 0.30) + SIDE * (-d * 0.22)
    box('hearth', hearth.x, hearth.y, 0.0, 0.34, 0.46, 0.40, stone)
    box('coals', hearth.x, hearth.y, 0.34, 0.38, 0.30, 0.26, glow)
    for sgn in (1, -1):                            # the hood on two posts
        box('hoodpost', hearth.x + SIDE.x * 0.20 * sgn, hearth.y + SIDE.y * 0.20 * sgn,
            0.34, 0.86, 0.05, 0.05, oak)
    pyramid('hood', hearth.x, hearth.y, 0.80, 1.06, 0.52, 0.46, soot)
    box('flue', hearth.x, hearth.y, 1.06, 1.30, 0.12, 0.12, soot)

    anvil_at = FWD * (w * 0.20) + SIDE * (d * 0.20)
    box('stump', anvil_at.x, anvil_at.y, 0.0, 0.26, 0.20, 0.20, oak)
    box('anvilbody', anvil_at.x, anvil_at.y, 0.26, 0.38, 0.26, 0.13, iron)
    box('anvilhorn', anvil_at.x + FWD.x * 0.17, anvil_at.y + FWD.y * 0.17, 0.31, 0.37,
        0.14, 0.07, iron)

    tub = FWD * (w * 0.34) + SIDE * (d * 0.02)
    cyl('slacktub', tub.x, tub.y, 0.0, 0.22, 0.15, oak, seg=10)
    cyl('water', tub.x, tub.y, 0.21, 0.23, 0.13, mat('bs_water', EXTRA['water'], 0.25), seg=10)
    for k in range(5):                             # bar stock against the wall
        p = FWD * (w * 0.05) + SIDE * (-d * 0.40) + SIDE * (0.03 * k)
        box('bar', p.x, p.y, 0.0, 0.62, 0.025, 0.025, iron)
    C_anvilset(spec)
    return {'apex': apex + 0.40, 'wallTop': hz, 'bw': sx, 'bd': sy,
            'anvil': (anvil_at.x, anvil_at.y, 0.38), 'hearth': hearth}


def bs_bellows(s, geo, t):
    """The great bellows breathing into the hearth."""
    h = geo['hearth']
    oak = tex_mat('bs_oak', 'darkwood', (0.34, 0.25, 0.16))
    hide = tex_mat('bs_hide', 'sooty', (0.42, 0.31, 0.20))
    open_ = 0.5 + 0.5 * math.sin(t * 2 * math.pi)
    back = h - FWD * 0.42
    box('bellowtop', back.x, back.y, 0.52 + open_ * 0.14, 0.58 + open_ * 0.14,
        0.30, 0.24, oak)
    box('bellowbag', back.x, back.y, 0.40, 0.53 + open_ * 0.13, 0.26, 0.21, hide)
    box('bellowbase', back.x, back.y, 0.34, 0.40, 0.30, 0.24, oak)
    box('nozzle', back.x + FWD.x * 0.26, back.y + FWD.y * 0.26, 0.40, 0.45,
        0.20, 0.06, oak)
    lev = back - FWD * 0.30
    box('lever', lev.x, lev.y, 0.58 + open_ * 0.20, 0.62 + open_ * 0.20,
        0.34, 0.05, oak)


def bs_smith(s, geo, t):
    """The smith striking. The hammer falls on the anvil, not near it."""
    ax, ay, az = geo['anvil']
    swing = {'gf': [(0.00, 0.30), (0.16, 0.16), (0.44, 0.02), (0.60, 0.14), (0.86, 0.30)],
             'gz': [(0.00, 0.74), (0.16, 0.96), (0.44, 1.26), (0.60, 1.18), (0.86, 0.72)],
             'haft': [(0.00, -46.0), (0.16, 6.0), (0.44, 104.0), (0.60, 78.0), (0.86, -44.0)],
             'lean': [(0.00, 30.0), (0.16, 22.0), (0.44, 6.0), (0.60, 12.0), (0.86, 30.0)],
             'knee': [(0.00, 0.20), (0.16, 0.12), (0.44, 0.02), (0.60, 0.08), (0.86, 0.20)]}
    import blender_villager as bv
    pose = {k: bv._key(t, v) for k, v in swing.items()}
    stand = Vector((ax, ay, 0.0)) - FWD * 0.30
    place_figure(pose, (stand.x, stand.y, 0.0), FWD, age=4, tool='maul', hands=2)


