from mathutils import Vector, Euler
from .primitives import FWD, OCT, SIDE, UPV, box, cyl, dome, obox, pyramid, seg
from .materials import mat, tex_mat
from .figures import _haul
from .farmcraft import _trestle_table


# ---------------------------------------------------------------------------
# the market
# ---------------------------------------------------------------------------
def build_market(spec):
    """A square with a cross in it and trestles round the cross.

    A market was a right, not a building. What stood there permanently was the
    cross that announced it and the beam the tolls were weighed on; the stalls
    were boards on hired trestles under a cloth, put up on market morning and
    taken down again at dusk. So they are modelled as boards on trestles, with
    the goods on top and the crates they came in underneath -- not as a row of
    little wooden shops, which is what a market never looked like.

    The cloth is stretched behind the board and falls away from the camera.
    Slung over the stall the way an awning really hangs, it became a flat lid
    that hid every single thing on sale: at sixty degrees of elevation any
    horizontal surface above waist height is an opaque roof.
    """
    stone = tex_mat('mk_stone', 'stone', (0.66, 0.63, 0.55))
    stone2 = tex_mat('mk_stone2', 'stone', (0.52, 0.50, 0.44))
    oak = tex_mat('mk_oak', 'darkwood', (0.36, 0.27, 0.17))
    pole = tex_mat('mk_pole', 'timber', (0.50, 0.39, 0.23))
    linen = tex_mat('mk_linen', 'plaster', (0.88, 0.84, 0.72))
    madder = tex_mat('mk_madder', 'plaster', (0.68, 0.28, 0.22))
    woad = tex_mat('mk_woad', 'plaster', (0.26, 0.35, 0.52))
    sackcl = tex_mat('mk_sack', 'plaster', (0.80, 0.72, 0.52))
    bast = tex_mat('mk_bast', 'thatch', (0.74, 0.66, 0.40))
    grain = tex_mat('mk_grain', 'thatch', (0.80, 0.66, 0.24))
    meat = mat('mk_meat', (0.58, 0.23, 0.19), 0.7)
    green = mat('mk_green', (0.32, 0.46, 0.20), 0.85)
    iron = mat('mk_iron', (0.36, 0.35, 0.34), 0.5)
    dark = mat('mk_dark', (0.08, 0.07, 0.06), 0.96)

    w, d = float(spec['w']), float(spec['h'])
    box('cobbles', 0, 0, -0.015, 0.01, w * 0.94, d * 0.94, stone2)

    # --- the market cross ---------------------------------------------------
    cr = -FWD * (w * 0.20) + SIDE * (d * 0.03)
    # Built at the origin and moved into place: an object rotated with
    # rotation_euler turns about the world origin, so a cylinder written out
    # at cr and then yawed walks off its own steps.
    for k in range(3):                    # three steps, the usual number
        o = cyl('crossstep', 0, 0, k * 0.10, 0.10 + k * 0.10,
                0.66 - k * 0.15, stone, seg=8)
        o.rotation_euler = Euler((0, 0, OCT))
        o.location = (cr.x, cr.y, 0.0)
    o = cyl('crossshaft', 0, 0, 0.30, 1.16, 0.105, stone, seg=8, r_top=0.085)
    o.rotation_euler = Euler((0, 0, OCT))
    o.location = (cr.x, cr.y, 0.0)
    obox('crosshead', cr + UPV * 1.28, SIDE * 0.115, FWD * 0.115, UPV * 0.13,
         stone)
    pyramid('crosscap', cr.x, cr.y, 1.40, 1.50, 0.30, 0.30, stone)
    obox('crossupright', cr + UPV * 1.66, SIDE * 0.035, FWD * 0.030,
         UPV * 0.17, stone)
    obox('crossarm', cr + UPV * 1.70, SIDE * 0.135, FWD * 0.030, UPV * 0.035,
         stone)
    # the town's banner on the shaft: whose market this is, said out loud
    seg('bannerarm', cr + UPV * 1.02, cr + FWD * 0.30 + UPV * 1.06,
        0.018, 0.016, oak)
    obox('banner', cr + FWD * 0.24 + UPV * 0.82, FWD * 0.010, SIDE * 0.115,
         UPV * 0.22, madder)

    def stall(c, half, cross, cloth, back=0.44):
        """Trestles, board, and a cloth stretched behind them."""
        top = _trestle_table(c, half, 0.30, oak, cross=cross)
        for s_ in (-1, 1):                # tall poles at the board's back edge
            p = c + SIDE * ((half + 0.06) * s_) - FWD * cross
            seg('stallpole', p, p + UPV * 1.06, 0.022, 0.022, pole)
            q = p - FWD * back
            seg('stallpole2', q, q + UPV * 0.74, 0.022, 0.022, pole)
        a = c - FWD * cross + UPV * 1.04
        b = c - FWD * (cross + back) + UPV * 0.72
        n = (b - a).normalized()
        obox('cloth', (a + b) * 0.5, SIDE * (half + 0.08),
             n * ((b - a).length * 0.5), UPV * 0.010, cloth)
        obox('valance', a - UPV * 0.09, SIDE * (half + 0.08), FWD * 0.008,
             UPV * 0.09, cloth)
        return top

    # --- the corn stall, front left ----------------------------------------
    s1 = FWD * (w * 0.20) - SIDE * (d * 0.26)
    top1 = stall(s1, 0.50, 0.22, linen)
    for k in range(3):
        c = top1 + SIDE * (-0.28 + k * 0.23)
        cyl('cornsack', c.x, c.y, c.z, c.z + 0.18, 0.10, sackcl, seg=8,
            r_top=0.085)
        dome('cornheap', c.x, c.y, c.z + 0.17, 0.085, grain, seg=8, rings=3)
    for k in range(2):                    # the measures, which is what is sold
        b = top1 + SIDE * (-0.46 + k * 0.12) + FWD * 0.04
        cyl('measure', b.x, b.y, b.z, b.z + 0.12, 0.070, oak, seg=8)
    for k in range(3):                    # the sacks they came in, beneath
        p = s1 - FWD * 0.10 + SIDE * (-0.28 + k * 0.25)
        cyl('undersack', p.x, p.y, 0.0, 0.23, 0.12, sackcl, seg=8, r_top=0.085)

    # --- the shambles, front right: a board with a rail of hooks over it ----
    s2 = FWD * (w * 0.13) + SIDE * (d * 0.29)
    top2 = stall(s2, 0.42, 0.20, woad)
    for s_ in (-1, 1):
        p = s2 + SIDE * (0.30 * s_) + FWD * 0.16
        seg('hookpost', p, p + UPV * 0.92, 0.022, 0.022, pole)
    seg('hookrail', s2 + SIDE * 0.30 + FWD * 0.16 + UPV * 0.90,
        s2 - SIDE * 0.30 + FWD * 0.16 + UPV * 0.90, 0.018, 0.016, pole)
    for k in range(3):                    # carcasses on the hooks
        p = s2 + SIDE * (-0.20 + k * 0.20) + FWD * 0.16 + UPV * 0.90
        seg('hook', p, p - UPV * 0.08, 0.006, 0.006, iron)
        obox('carcass', p - UPV * 0.24, FWD * 0.030, SIDE * 0.055,
             UPV * 0.16, meat)
    obox('choppingblock', top2 - FWD * 0.02 + UPV * 0.03, SIDE * 0.15,
         FWD * 0.10, UPV * 0.030, oak)
    for k in range(3):
        obox('cut', top2 - SIDE * (0.15 + k * 0.11) + UPV * 0.03,
             SIDE * 0.042, FWD * 0.065, UPV * 0.025, meat)
    for k in range(3):                    # greens in baskets under the board
        p = s2 - FWD * 0.08 + SIDE * (-0.22 + k * 0.22)
        cyl('greenbasket', p.x, p.y, 0.0, 0.19, 0.13, bast, seg=10, r_top=0.15)
        dome('greens', p.x, p.y, 0.17, 0.13, green, seg=10, rings=3)

    # --- the toll table, out in the open between cross and stalls ----------
    # A beam balance is the market's other permanent fixture: the whole right
    # to hold one rests on the measures being the lord's measures.
    tb = FWD * 0.12 + SIDE * 0.02
    _trestle_table(tb, 0.28, 0.28, oak, cross=0.15)
    bp = tb - FWD * 0.10 + UPV * 0.28
    seg('balancepost', bp, bp + UPV * 0.42, 0.020, 0.020, oak)
    beam = bp + UPV * 0.42
    seg('balancebeam', beam - SIDE * 0.19, beam + SIDE * 0.19, 0.010, 0.009,
        iron)
    for s_ in (-1, 1):
        q = beam + SIDE * (0.18 * s_)
        seg('balancecord', q, q - UPV * 0.12, 0.004, 0.004, iron)
        o = cyl('balancepan', 0, 0, 0, 0.02, 0.070, iron, seg=10)
        o.location = (q.x, q.y, q.z - 0.12)
    ch = tb + FWD * 0.30 + SIDE * 0.46
    box('tollchest', ch.x, ch.y, 0.0, 0.26, 0.32, 0.26, oak)
    box('tollchestlid', ch.x, ch.y, 0.25, 0.29, 0.35, 0.29, dark)

    # Where the trader works: behind his own board, facing the square. In
    # front of it he had his back to the camera; among the sacks on it he was
    # invisible. Behind the right-hand end, with the crates straight back
    # between the two poles, he walks toward the camera and reaches over.
    work = s1 - FWD * 0.30 + SIDE * 0.30
    stand = s1 - FWD * 0.86 + SIDE * 0.30
    for k in range(2):                    # beside him, not straight behind:
        p = stand - FWD * 0.10 + SIDE * (0.34 + k * 0.30)   # from up here
        box('crate', p.x, p.y, 0.0, 0.24, 0.28, 0.25, oak)  # "behind" means
        box('cratelid', p.x, p.y, 0.23, 0.26, 0.31, 0.28, pole)  # "on top of"
    hook = top1 + SIDE * 0.30 - FWD * 0.12
    return {'apex': 1.87, 'wallTop': 1.06, 'bw': w * 0.5, 'bd': d * 0.5,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


# A stall board stands at a bit over three quarters of a metre, so the reach
# that puts a basket on it is nothing like the reach that hangs meat on a bar.
MK_REACH = {'gf': 0.44, 'gz': 0.86, 'lean': 26.0}


def mk_trader(spec, geo, t):
    """Setting out the wares: a basket off the crates, onto the board, back."""
    withy = tex_mat('mk_bast', 'thatch', (0.74, 0.66, 0.40))
    grain = tex_mat('mk_grain', 'thatch', (0.80, 0.66, 0.24))

    def draw(p, laid):
        # Small. At a basket a third of a tile across, the first pass had the
        # trader carrying something that hid him from the knees up.
        c = p if not laid else p + UPV * 0.07
        cyl('tradebasket', c.x, c.y, c.z - 0.065, c.z + 0.045, 0.070, withy,
            seg=10, r_top=0.082)
        dome('tradegrain', c.x, c.y, c.z + 0.035, 0.072, grain, seg=10, rings=3)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          FWD, draw, age=4, reach=MK_REACH)


