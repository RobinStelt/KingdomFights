import math
import random
from mathutils import Vector
from .primitives import FWD, SIDE, UPV, _doorway, ball, box, cyl, dome, gable, obox, seg
from .materials import mat, tex_mat
from .figures import _grip, place_figure


# ---------------------------------------------------------------------------
# the iron smelter
# ---------------------------------------------------------------------------
def build_ironsmelter(spec):
    """A bloomery shaft, the bellows that blow it, and the slag it makes.

    A bloomery is a clay chimney about half a metre in the bore and a bit
    over a metre tall, with a tuyere through the wall for the bellows and a
    tap hole at the foot to run the slag off. The bloom cannot come out of
    the top, so at the end of every smelt the front of the shaft is broken
    open and daubed up again: a working shaft is a patchwork of old and new
    clay, never a smooth tower. And what is actually found on a bloomery site
    is the slag -- there is more of it by weight than there is iron, and the
    heap outlasts the furnace. Both are modelled, the heap deliberately big.

    The furnace stands in the yard, not in the shed. Under a roof at this
    elevation it would be invisible; the same reason moved the bakery's oven
    outdoors.
    """
    daub = tex_mat('is_daub', 'plaster', (0.50, 0.36, 0.27))
    daub2 = tex_mat('is_daub2', 'plaster', (0.38, 0.29, 0.23))  # the new patch
    scorch = tex_mat('is_scorch', 'brick', (0.30, 0.20, 0.16))
    stone = tex_mat('is_stone', 'stone', (0.50, 0.48, 0.44))
    slate = tex_mat('is_slate', 'slate', (0.26, 0.27, 0.30))
    plank = tex_mat('is_plank', 'timber', (0.50, 0.39, 0.24))
    post = tex_mat('is_post', 'darkwood', (0.26, 0.20, 0.13))
    soot = tex_mat('is_soot', 'sooty', (0.22, 0.20, 0.18))
    bast = tex_mat('is_bast', 'thatch', (0.62, 0.54, 0.32))
    char = mat('is_char', (0.09, 0.085, 0.08), 0.98)
    slag = mat('is_slag', (0.13, 0.12, 0.14), 0.30)             # glassy, dark
    ore = tex_mat('is_ore', 'brick', (0.44, 0.24, 0.17))        # roasted, red
    iron = mat('is_iron', (0.36, 0.35, 0.34), 0.45)
    hide = tex_mat('is_hide', 'plaster', (0.34, 0.25, 0.17))
    # A hot bore blown out to white read as a lamp bulb screwed into the
    # chimney; kept low it reads as fire seen a long way down a shaft.
    glow = mat('is_glow', (1.00, 0.40, 0.08), 0.4, emit=1.1)
    dark = mat('is_dark', (0.06, 0.055, 0.05), 0.97)

    w, d = float(spec['w']), float(spec['h'])

    # --- the shed at the back: the ore store, and shelter for the bellows --
    hx, hy, hs = -0.86, 0.88, 0.90
    box('shedsill', hx, hy, -0.02, 0.10, hs * 1.10, hs * 1.10, stone)
    box('shedwall', hx, hy, 0.06, 0.82, hs, hs, soot)
    gable('shedroof', hx, hy, 0.82, 0.82, hs * 1.22, hs * 1.14, 0.30, slate)
    _doorway(Vector((hx + hs * 0.5, hy - 0.16, 0.26)), Vector((1.0, 0.0, 0.0)),
             Vector((0.0, 1.0, 0.0)), 0.13, 0.26, plank, dark)

    # --- the bloomery, near the footprint centre so the smoke fits it ------
    FX, FY = 0.34, 0.16
    R_F = 0.28
    cyl('furnbase', FX, FY, -0.02, 0.09, R_F * 1.34, stone, seg=14)
    cyl('shaft', FX, FY, 0.05, 0.96, R_F, daub, seg=14, r_top=R_F * 0.76)
    # the breach: broken open for every bloom and daubed shut again, so it is
    # always the newest clay on the furnace and a different colour
    obox('breach', Vector((FX + R_F * 0.92, FY, 0.34)),
         Vector((0.05, 0.0, 0.0)), Vector((0.0, 0.14, 0.0)), UPV * 0.30, daub2)
    obox('breachscorch', Vector((FX + R_F * 0.96, FY, 0.10)),
         Vector((0.045, 0.0, 0.0)), Vector((0.0, 0.12, 0.0)), UPV * 0.075,
         scorch)
    cyl('shafttop', FX, FY, 0.94, 1.00, R_F * 0.80, scorch, seg=14,
        r_top=R_F * 0.74)
    # A mouth as wide as the bore came out as a lamp shade sitting on the
    # chimney. The fire is recessed inside a dark bore and only a small disc
    # of it shows.
    # It has to sit near the rim. Dropped deep into the shaft where a real
    # fire is, it came back painted straight across the front of the furnace:
    # the animation layers render with the body hidden and composite with no
    # depth buffer, so anything the building would cover is not covered.
    cyl('shaftbore', FX, FY, 0.78, 0.99, R_F * 0.62, dark, seg=12)
    cyl('shaftmouth', FX, FY, 0.88, 0.92, R_F * 0.34, glow, seg=12)
    # the tuyere, through the wall on the +Y side where the bellows stand
    tux, tuy, tuz = FX, FY + R_F * 0.92, 0.22
    seg('tuyere', Vector((tux, tuy, tuz)), Vector((tux, tuy + 0.18, tuz)),
        0.036, 0.032, scorch)
    # the tap hole and the runner the slag spills down
    tap = Vector((FX + R_F * 0.96, FY, 0.07))
    obox('taphole', tap, Vector((0.04, 0.0, 0.0)), Vector((0.0, 0.05, 0.0)),
         UPV * 0.042, glow)
    T1 = Vector((FX + 0.86, FY - 0.14, 0.02))
    obox('runner', (tap + T1) * 0.5 - UPV * 0.03, Vector((0.30, 0.0, 0.0)),
         Vector((0.0, 0.085, 0.0)), UPV * 0.018, scorch)
    for k in range(3):
        ball('slagrun', tap.lerp(T1, 0.34 + k * 0.24), 0.095, 0.070, 0.028,
             slag, FWD, SIDE, seg=6, rings=3)

    # --- the slag heap, the biggest thing on a bloomery site --------------
    # Tipped out barrow by barrow, so it spreads rather than piles: a smooth
    # dome of it read as a stone igloo standing in the yard.
    hpx, hpy = -0.10, -1.02
    o = dome('slagheap', 0, 0, 0, 0.56, slag, seg=12, rings=4)
    o.scale = (1.0, 0.62, 0.42)
    o.location = (hpx, hpy, 0.0)
    rnd = random.Random(23)
    for k in range(22):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.30, 0.80)
        ball('slaglump', Vector((hpx + math.cos(a) * rr,
                                 hpy + math.sin(a) * rr * 0.55, 0.03)),
             0.075, 0.055, 0.030, slag if k % 2 else char, FWD, SIDE,
             seg=5, rings=2)

    # --- the bellows on their frame, blowing into the tuyere --------------
    BX, BY = FX, FY + 0.78
    for s_ in (-1, 1):
        seg('bellowspost', Vector((BX + 0.20 * s_, BY, 0.0)),
            Vector((BX + 0.20 * s_, BY, 0.58)), 0.032, 0.032, post)
    # two boards with a leather bag pleated between them. One board over a
    # slab of hide read as a trestle table with a cloth on it.
    obox('bellowsfloor', Vector((BX, BY, 0.16)), Vector((0.15, 0.0, 0.0)),
         Vector((0.0, 0.21, 0.0)), UPV * 0.018, post)
    obox('bellowsboard', Vector((BX, BY, 0.34)), Vector((0.15, 0.0, 0.0)),
         Vector((0.0, 0.21, 0.0)), UPV * 0.018, plank)
    for k in range(3):
        obox('bellowspleat', Vector((BX, BY, 0.21 + k * 0.045)),
             Vector((0.135 - k * 0.006, 0.0, 0.0)),
             Vector((0.0, 0.19 - k * 0.008, 0.0)), UPV * 0.018, hide)
    seg('bellowsnozzle', Vector((BX, BY - 0.22, 0.26)),
        Vector((tux, tuy + 0.18, tuz)), 0.026, 0.022, plank)

    # --- charcoal and roasted ore, weighed out into baskets --------------
    for k in range(2):
        bx, by = -0.30 + k * 0.42, 0.52
        cyl('fuelbasket', bx, by, 0.0, 0.22, 0.16, bast, seg=10, r_top=0.18)
        dome('fuelheap', bx, by, 0.20, 0.155, char if k == 0 else ore,
             seg=10, rings=3)
    box('orehearth', -0.94, -0.24, -0.02, 0.09, 0.60, 0.48, scorch)
    for k in range(5):
        r2 = random.Random(70 + k)
        ball('roastore', Vector((-0.94 + r2.uniform(-0.20, 0.20),
                                 -0.24 + r2.uniform(-0.15, 0.15), 0.11)),
             0.065, 0.055, 0.034, ore, FWD, SIDE, seg=5, rings=3)

    # --- the block the bloom is beaten out on, and the sledge ------------
    # a squared block, not a drum: a cylinder that height and width read as
    # the head of a well
    ax, ay = 1.04, -0.52
    box('blockstone', ax, ay, 0.0, 0.30, 0.42, 0.36, stone)
    box('blockcap', ax, ay, 0.29, 0.34, 0.46, 0.40, scorch)
    ball('bloom', Vector((ax, ay, 0.38)), 0.14, 0.11, 0.070, scorch, FWD, SIDE,
         seg=8, rings=4)

    work = Vector((ax, ay - 0.46, 0.0))
    return {'apex': 1.00, 'wallTop': 0.96, 'bw': w * 0.5, 'bd': d * 0.5,
            'bellows': (BX, BY), 'furnace': (FX, FY), 'anvil': (ax, ay),
            'work': (work.x, work.y, 0.0)}


def is_bellows(spec, geo, t):
    """The bellows board rocking, and the fire answering it."""
    plank = tex_mat('is_plank', 'timber', (0.50, 0.39, 0.24))
    hide = tex_mat('is_hide', 'plaster', (0.34, 0.25, 0.17))
    glow = mat('is_glow', (1.00, 0.40, 0.08), 0.4, emit=1.1)

    BX, BY = geo['bellows']
    FX, FY = geo['furnace']
    u = 0.5 - 0.5 * math.cos(t * 2 * math.pi)      # down on the blow, up after
    z = 0.34 - 0.13 * u
    obox('bellowsboard', Vector((BX, BY, z)), Vector((0.15, 0.0, 0.0)),
         Vector((0.0, 0.21, 0.0)), UPV * 0.018, plank)
    for k in range(3):                             # the pleats close up
        obox('bellowspleat',
             Vector((BX, BY, 0.19 + (z - 0.19) * (k + 1) / 4.0)),
             Vector((0.135 - k * 0.006, 0.0, 0.0)),
             Vector((0.0, 0.19 - k * 0.008, 0.0)), UPV * 0.016, hide)
    seg('bellowsarm', Vector((BX, BY + 0.24, z)),
        Vector((BX, BY + 0.44, z + 0.22)), 0.024, 0.022, plank)
    # The blast tells on the fire, which is the only way to see it working:
    # a beam that moves over a furnace that does not is a seesaw.
    cyl('shaftmouth', FX, FY, 0.88, 0.92 + 0.05 * u, 0.095, glow, seg=12)


# The bloom is not forged here, it is consolidated: a two-handed sledge
# brought down on a hot lump to squeeze the slag out of it. Short stroke,
# long recovery, nothing like a smith's tapping.
SLEDGE_T = {
    'gf':   [(0.00, 0.30), (0.16, 0.26), (0.34, 0.46), (0.60, 0.40), (0.82, 0.34)],
    'gz':   [(0.00, 1.32), (0.16, 0.56), (0.34, 0.74), (0.60, 1.18), (0.82, 1.38)],
    'lean': [(0.00, 10.0), (0.16, 50.0), (0.34, 38.0), (0.60, 20.0), (0.82, 12.0)],
    'knee': [(0.00, 0.08), (0.16, 0.30), (0.34, 0.24), (0.60, 0.12), (0.82, 0.08)],
    'fa': [(0.0, -0.22)], 'fb': [(0.0, 0.20)],
}


def is_smelter(spec, geo, t):
    """Beating the slag out of a bloom on the block."""
    import blender_villager as bv
    plank = tex_mat('is_plank', 'timber', (0.50, 0.39, 0.24))
    iron = mat('is_iron', (0.36, 0.35, 0.34), 0.45)

    p = Vector(geo['work'])
    fw = Vector((0.0, 1.0, 0.0))             # facing the block, across the view
    side = Vector((1.0, 0.0, 0.0))
    pose = {k: bv._key(t, v) for k, v in SLEDGE_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=2)
    g = _grip(pose, p, fw)
    head = g + fw * 0.38 - UPV * 0.24
    seg('sledgehaft', g, head, 0.015, 0.013, plank)
    obox('sledgehead', head, fw * 0.038, side * 0.050, UPV * 0.038, iron)


