import math
from mathutils import Vector
from .primitives import FWD, SIDE, UPV, _doorway, box, cyl, dome, gable, obox, seg
from .materials import mat, tex_mat
from .figures import _grip, _walkpose, place_figure
from .farmcraft import _trestle_table


def _potvessel(c, m, r=0.075, h=0.16, neck=0.55):
    """A wheel-thrown pot: foot, belly, shoulder, rim."""
    cyl('potfoot', c.x, c.y, c.z, c.z + h * 0.16, r * 0.62, m, seg=10,
        r_top=r * 0.95)
    cyl('potbelly', c.x, c.y, c.z + h * 0.16, c.z + h * 0.58, r, m, seg=10,
        r_top=r * 0.96)
    cyl('potshoulder', c.x, c.y, c.z + h * 0.58, c.z + h * 0.88, r * 0.96, m,
        seg=10, r_top=r * neck)
    cyl('potrim', c.x, c.y, c.z + h * 0.86, c.z + h, r * neck, m, seg=10,
        r_top=r * (neck + 0.10))


# ---------------------------------------------------------------------------
# the pottery
# ---------------------------------------------------------------------------
def build_pottery(spec):
    """An updraught kiln and the wheel the pots come off.

    The kiln is two chambers stacked: fire below, pots above, and between
    them a floor pierced with holes so the heat comes up through the load.
    It is sunk into the ground and stoked down a trench to a mouth at the
    foot, which is why the excavated ones are keyhole-shaped -- a round bowl
    with a channel running off it. That trench is modelled as a trench: it is
    the half of the building you would otherwise never see.
    """
    brick = tex_mat('po_brick', 'brick', (0.56, 0.32, 0.23))
    brick2 = tex_mat('po_brick2', 'brick', (0.44, 0.25, 0.18))
    sooted = tex_mat('po_sooted', 'brick', (0.28, 0.19, 0.15))
    tiles = tex_mat('po_tile', 'tile', (0.58, 0.24, 0.15))
    oak = tex_mat('po_oak', 'darkwood', (0.34, 0.25, 0.16))
    pole = tex_mat('po_pole', 'timber', (0.48, 0.37, 0.22))
    clay = tex_mat('po_clay', 'brick', (0.50, 0.34, 0.25))
    green = tex_mat('po_green', 'plaster', (0.62, 0.55, 0.44))   # unfired
    fired = tex_mat('po_fired', 'brick', (0.60, 0.34, 0.24))
    glow = mat('po_glow', (1.00, 0.44, 0.10), 0.4, emit=2.4)
    dark = mat('po_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])

    # --- the workshop, back left -------------------------------------------
    sx_, sy_ = -0.42, 0.40
    hs = 0.80
    box('shopsill', sx_, sy_, -0.02, 0.10, hs * 1.10, hs * 1.10, brick2)
    box('shopwall', sx_, sy_, 0.06, 0.86, hs, hs, brick)
    gable('shoproof', sx_, sy_, 0.86, 0.86, hs * 1.24, hs * 1.16, 0.34, tiles)
    _doorway(Vector((sx_, sy_ - hs * 0.5, 0.26)), Vector((0.0, -1.0, 0.0)),
             Vector((1.0, 0.0, 0.0)), 0.13, 0.26, oak, dark)

    # --- the kiln: bowl, pierced floor, chamber, crown ---------------------
    K = FWD * 0.10 + SIDE * 0.34
    R_K = 0.34
    cyl('kilnbowl', K.x, K.y, -0.26, 0.16, R_K * 1.06, brick2, seg=14)
    cyl('kilnvoid', K.x, K.y, -0.24, 0.16, R_K * 0.86, dark, seg=14)
    cyl('escharam', K.x, K.y, 0.16, 0.21, R_K * 0.98, brick, seg=14)
    for k in range(7):                       # the pierced floor -- the eschara
        a = 2 * math.pi * k / 7
        q = K + Vector((math.cos(a) * R_K * 0.54, math.sin(a) * R_K * 0.54, 0.0))
        cyl('flue', q.x, q.y, 0.15, 0.22, 0.042, glow, seg=6)
    cyl('kilnwall', K.x, K.y, 0.21, 0.60, R_K * 1.02, brick, seg=14,
        r_top=R_K * 0.90)
    # a beehive, not a lampshade: flattened to 0.52 the crown came out as a
    # truncated cone with a lid on it
    o = dome('kilncrown', 0, 0, 0, R_K * 0.86, brick2, seg=14, rings=5)
    o.scale = (1.0, 1.0, 0.80)
    o.location = (K.x, K.y, 0.58)
    for k in range(4):                       # the holes the gases leave by
        a = 2 * math.pi * k / 4 + 0.6
        q = K + Vector((math.cos(a) * R_K * 0.44, math.sin(a) * R_K * 0.44,
                        0.70))
        cyl('crownhole', q.x, q.y, -0.03, 0.03, 0.045, dark, seg=6)
    for k in range(3):                       # the load, seen through the top
        a = 2 * math.pi * k / 3 + 0.3
        _potvessel(K + Vector((math.cos(a) * 0.13, math.sin(a) * 0.13, 0.30)),
                   fired, r=0.062, h=0.13)

    # the stoking trench, sunk, running out toward the camera
    T0 = K + FWD * (R_K * 0.90)
    T1 = K + FWD * 0.62                      # kept on the apron: run out
    #                                          full length the trench ended
    #                                          past the trodden ground and
    #                                          read as a black crate parked
    #                                          on nothing
    # Shallow and narrow. Cut deep it read as a black rectangle laid on the
    # ground rather than a channel sunk into it -- at this elevation a hole
    # only reads if you can see its far cheek and its floor at the same time.
    obox('trenchfloor', (T0 + T1) * 0.5 - UPV * 0.10, FWD * 0.20, SIDE * 0.11,
         UPV * 0.030, sooted)
    obox('trenchshade', (T0 + T1) * 0.5 - UPV * 0.045, FWD * 0.20,
         SIDE * 0.105, UPV * 0.040, dark)
    for s_ in (-1, 1):
        obox('trenchwall', (T0 + T1) * 0.5 + SIDE * (0.16 * s_) - UPV * 0.03,
             FWD * 0.22, SIDE * 0.055, UPV * 0.110, brick2)
    obox('firemouth', T0 + FWD * 0.03 - UPV * 0.035, FWD * 0.05, SIDE * 0.095,
         UPV * 0.075, glow)
    for k in range(5):                       # the arch over the mouth
        a = math.pi * (k + 0.5) / 5.0
        obox('mouthvoussoir', T0 + SIDE * (math.cos(a) * 0.14)
             + UPV * (0.05 + math.sin(a) * 0.055), SIDE * 0.034, FWD * 0.055,
             UPV * 0.038, sooted)
    for k in range(6):                       # the firewood, stacked to hand
        off = SIDE * (-0.30 - (k % 2) * 0.055)
        z = UPV * (0.035 + (k // 2) * 0.062)
        seg('billet', T1 + off - FWD * 0.06 + z, T1 + off + FWD * 0.22 + z,
            0.030, 0.030, pole)

    # --- the wheel, out in the open where it can be watched ----------------
    WH = -FWD * 0.16 - SIDE * 0.74
    # A kick wheel is a heavy flywheel low down and a small throwing head on
    # the same spindle at the potter's waist -- nothing above it. Framed with
    # two tall posts and a beam across them it read as a well-head with a
    # canopy, which is the one thing it must not look like.
    cyl('flywheel', WH.x, WH.y, 0.06, 0.15, 0.21, oak, seg=14)
    cyl('flyrim', WH.x, WH.y, 0.05, 0.16, 0.22, brick2, seg=14)
    cyl('spindle', WH.x, WH.y, 0.15, 0.42, 0.035, oak, seg=8)
    cyl('wheelhead', WH.x, WH.y, 0.40, 0.45, 0.100, oak, seg=12)
    for s_ in (-1, 1):                       # the pivot block it runs against
        obox('wheelbrace', WH + SIDE * (0.20 * s_) + UPV * 0.14,
             SIDE * 0.055, FWD * 0.075, UPV * 0.140, oak)
    obox('stool', WH - FWD * 0.42 + UPV * 0.26, FWD * 0.13, SIDE * 0.17,
         UPV * 0.025, oak)
    for ox, oy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        seg('stoolleg', WH - FWD * 0.42 + FWD * (0.10 * oy) + SIDE * (0.13 * ox),
            WH - FWD * 0.42 + FWD * (0.10 * oy) + SIDE * (0.13 * ox)
            + UPV * 0.26, 0.018, 0.018, oak)
    # the clay he is working from, and a boarded rack of pots left to dry
    cyl('claylump', WH.x - 0.34, WH.y - 0.10, 0.0, 0.16, 0.13, clay, seg=10,
        r_top=0.10)
    rack = Vector((0.34, 0.74, 0.0))         # clear of the shed's roof
    top = _trestle_table(rack, 0.34, 0.40, pole, cross=0.14)
    for row in range(2):
        for k in range(4):
            _potvessel(top + SIDE * (-0.24 + k * 0.16)
                       + FWD * (-0.05 + row * 0.11), green, r=0.048, h=0.10)
    for k in range(3):                       # seconds and wasters by the kiln
        p = K - FWD * 0.30 - SIDE * (0.46 + k * 0.15) + FWD * (0.10 * (k % 2))
        _potvessel(p, fired, r=0.058, h=0.12)
    for k in range(2):                       # two waiting on the kiln's rim
        a = 0.9 + k * 1.9
        _potvessel(K + Vector((math.cos(a) * R_K * 0.86,
                               math.sin(a) * R_K * 0.86, 0.58)),
                   green, r=0.050, h=0.11)

    return {'apex': 0.86, 'wallTop': 0.86, 'bw': hs, 'bd': hs,
            'wheel': WH, 'wheelz': 0.42}


# At the wheel: the body barely moves, the hands do. He leans over the head,
# both hands on the clay, and rises as the wall comes up under them.
def po_potter(spec, geo, t):
    """Throwing a pot, lifting it off, and setting it down to dry.

    The head turns all the way through: a wheel that stops while its potter
    walks two paces is a wheel nobody is kicking.
    """
    oak = tex_mat('po_oak', 'darkwood', (0.34, 0.25, 0.16))
    clay = tex_mat('po_clay', 'brick', (0.50, 0.34, 0.25))
    green = tex_mat('po_green', 'plaster', (0.62, 0.55, 0.44))

    wh = Vector(geo['wheel'])
    hz = geo['wheelz']
    # He stands across the wheel, a little toward the camera, and works in
    # profile. Placed behind it -- which is where a potter facing the camera
    # would be -- he was simply not in the sprite: the layers composite with
    # no depth buffer, so anyone the building would hide has to be moved in
    # front of it instead.
    ST = wh - SIDE * 0.30 + FWD * 0.10
    DROP = wh + FWD * 0.76 - SIDE * 0.30

    # the flywheel down at his feet and the head on top of the spindle
    a = t * 2 * math.pi * 3.0
    for disc, z, r in (('fly', 0.16, 0.195), ('head', hz, 0.092)):
        o = cyl(disc, 0, 0, -0.022, 0.022, r, oak, seg=12)
        o.location = (wh.x, wh.y, z)
        for k in range(4):                   # a mark, so the turn is visible
            b = a + 2 * math.pi * k / 4
            obox('spokemark', wh + Vector((math.cos(b) * r * 0.62,
                                           math.sin(b) * r * 0.62, z + 0.023)),
                 Vector((0.020, 0.0, 0.0)), Vector((0.0, 0.020, 0.0)),
                 UPV * 0.006, clay)
    seg('spindle', wh + UPV * 0.14, wh + UPV * hz, 0.026, 0.026, oak)

    if t < 0.62:                             # throwing: the wall comes up
        u = t / 0.62
        h = 0.05 + 0.13 * u
        r = 0.072 - 0.030 * u
        _potvessel(wh + UPV * (hz + 0.024), clay, r=r, h=h,
                   neck=0.80 - 0.25 * u)
        pose = _walkpose(0.0, fa=-0.18, fb=0.16, gf=0.30,
                         gz=0.54 + 0.06 * u, lean=28.0 - 8 * u, knee=0.16)
        p, fw = ST, SIDE
    elif t < 0.74:                           # lift it off the head
        u = (t - 0.62) / 0.12
        _potvessel(wh + UPV * (hz + 0.024 + 0.14 * u), clay, r=0.060, h=0.18,
                   neck=0.55)
        pose = _walkpose(0.0, fa=-0.18, fb=0.16, gf=0.30,
                         gz=0.60 + 0.10 * u, lean=20.0 - 10 * u, knee=0.10)
        p, fw = ST, SIDE
    elif t < 0.90:                           # two paces, and set it down
        u = (t - 0.74) / 0.16
        pose = _walkpose(u * 1.2, gf=0.32, gz=0.72 - 0.06 * u, lean=14.0)
        p = ST.lerp(DROP, u)
        fw = (DROP - ST).normalized()
        _potvessel(_grip(pose, p, fw) - UPV * 0.09, clay, r=0.060, h=0.18,
                   neck=0.55)
    else:                                    # back, and a new lump on
        u = (t - 0.90) / 0.10
        pose = _walkpose(u * 1.2, gf=0.28, gz=0.62, lean=16.0 + 12 * u)
        p = DROP.lerp(ST, u)
        fw = SIDE if u < 0.5 else FWD
        if u > 0.4:
            cyl('lump', wh.x, wh.y, hz + 0.02, hz + 0.09, 0.085, clay, seg=8,
                r_top=0.070)
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=2)
    if t < 0.74:                             # the pot he set down last time
        _potvessel(wh - FWD * 0.40 - SIDE * 0.52 + FWD * 0.28, green,
                   r=0.058, h=0.17)


