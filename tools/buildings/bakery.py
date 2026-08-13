import math
from mathutils import Vector
from .primitives import FWD, SIDE, UPV, _doorway, ball, box, cyl, dome, gable, obox, seg
from .materials import mat, tex_mat
from .figures import _grip, _walkpose, place_figure
from .farmcraft import _trestle_table


def _faggot(c, along, m_bark, m_tie, L=0.20, n=9):
    """A bundle of thin branches tied twice -- one charge of oven fuel.

    The rods run ragged and slightly splayed. Cut to one length and spaced
    evenly they came out as a pallet of slats.
    """
    u = Vector((-along.y, along.x, 0.0)).normalized()
    for k in range(n):
        a = 2 * math.pi * k / n + c.x * 5.0
        r = 0.028 + 0.016 * ((k * 5) % 3)
        off = u * (math.cos(a) * r) + UPV * (math.sin(a) * r)
        ragged = L * (0.72 + 0.28 * ((k * 3) % 4) / 3.0)
        seg('faggot', c + off - along * ragged,
            c + off * 1.5 + along * (L * (0.7 + 0.3 * ((k * 7) % 3))),
            0.010, 0.010, m_bark)
    for s_ in (-1, 1):
        o = cyl('faggottie', 0, 0, -0.012, 0.012, 0.052, m_tie, seg=8)
        o.rotation_euler = UPV.rotation_difference(along).to_euler()
        p = c + along * (L * 0.45 * s_)
        o.location = (p.x, p.y, p.z)


def _loaf(c, m, r=0.055):
    ball('loaf', c, r, r * 0.88, r * 0.62, m, FWD, SIDE, seg=8, rings=5)


# ---------------------------------------------------------------------------
# the bakery
# ---------------------------------------------------------------------------
def build_bakery(spec):
    """A bakehouse with the oven standing free in its yard.

    The oven is the building. It is a squat masonry dome -- wider across the
    base than it is high, which is the shape that holds the heat once the fire
    has been raked out -- and it stands outside under its own pentice, which
    is where a village oven usually was: it is a fire risk, and it is used by
    more households than the one that owns the roof behind it.
    """
    brick = tex_mat('bk_brick', 'brick', (0.56, 0.30, 0.22))
    brick2 = tex_mat('bk_brick2', 'brick', (0.44, 0.24, 0.18))
    sooted = tex_mat('bk_sooted', 'brick', (0.28, 0.19, 0.15))   # round the mouth
    tiles = tex_mat('bk_tile', 'tile', (0.58, 0.24, 0.15))
    oak = tex_mat('bk_oak', 'darkwood', (0.34, 0.25, 0.16))
    pole = tex_mat('bk_pole', 'timber', (0.46, 0.35, 0.21))
    bark = tex_mat('bk_bark', 'timber', (0.38, 0.30, 0.19))
    crust = tex_mat('bk_crust', 'thatch', (0.72, 0.52, 0.26))
    doughm = mat('bk_dough', (0.86, 0.80, 0.64), 0.9)
    twine = mat('bk_twine', (0.44, 0.36, 0.22), 0.9)
    glow = mat('bk_glow', (1.00, 0.46, 0.10), 0.4, emit=2.6)
    dark = mat('bk_dark', (0.07, 0.06, 0.05), 0.96)
    flour = tex_mat('bk_flour', 'plaster', (0.86, 0.81, 0.68))

    w, d = float(spec['w']), float(spec['h'])
    cx, cy = -w * 0.17, d * 0.15
    sx, sy = w * 0.44, d * 0.50
    wall, ridge = 1.02, 0.50

    box('plinth', cx, cy, -0.02, 0.12, sx * 1.06, sy * 1.06, brick2)
    box('walls', cx, cy, 0.05, wall, sx, sy, brick)
    gable('roof', cx, cy, wall, wall, sx * 1.22, sy * 1.16, ridge, tiles)
    seg('ridgetile', Vector((cx, cy - sy * 0.60, wall + ridge + 0.01)),
        Vector((cx, cy + sy * 0.60, wall + ridge + 0.01)), 0.036, 0.030, brick2)

    # The door goes on the long wall the camera looks straight at. The gable
    # end is not free: the oven and its flue have to stand off that end.
    door = Vector((cx + sx * 0.20, cy - sy * 0.5, 0.0))
    _doorway(door + UPV * 0.30, Vector((0.0, -1.0, 0.0)),
             Vector((1.0, 0.0, 0.0)), 0.15, 0.30, oak, dark)
    obox('doorstep', door - Vector((0.0, 0.06, 0.0)) + UPV * 0.02,
         Vector((0.20, 0.0, 0.0)), Vector((0.0, 0.07, 0.0)), UPV * 0.022, brick2)

    # the shop window: a shutter let down on chains to make a counter, which
    # is how bread left a bakehouse before bread was sold out of shops
    shw = Vector((cx - sx * 0.28, cy - sy * 0.5, 0.0))
    obox('winhole', shw - Vector((0.0, 0.03, 0.0)) + UPV * 0.66,
         Vector((0.19, 0.0, 0.0)), Vector((0.0, 0.05, 0.0)), UPV * 0.14, dark)
    obox('counter', shw - Vector((0.0, 0.19, 0.0)) + UPV * 0.50,
         Vector((0.21, 0.0, 0.0)), Vector((0.0, 0.17, 0.0)), UPV * 0.014, oak)
    for s_ in (-1, 1):
        seg('chain', shw + Vector((0.19 * s_, -0.02, 0.79)),
            shw + Vector((0.19 * s_, -0.35, 0.51)), 0.007, 0.007, oak)
    for k in range(3):
        _loaf(shw + Vector((-0.13 + k * 0.13, -0.20, 0.53)), crust, 0.050)

    # --- the oven ----------------------------------------------------------
    # Set out in the yard beside the house rather than in front of it: at this
    # elevation anything standing between the camera and the wall takes the
    # door with it, and the door is what says the bakehouse is a building.
    oven = Vector((0.72, -0.72, 0.0))
    r_ov = 0.44
    cyl('ovenbase', oven.x, oven.y, 0.0, 0.17, r_ov * 1.08, brick2, seg=12)
    o = dome('ovendome', 0, 0, 0, r_ov, brick, seg=16, rings=6)
    o.scale = (1.0, 1.0, 0.62)            # wider across the base than it is tall
    o.location = (oven.x, oven.y, 0.15)
    cyl('ovenband', oven.x, oven.y, 0.16, 0.22, r_ov * 1.02, brick2, seg=12)

    mouth = oven + FWD * (r_ov * 0.92) + UPV * 0.30
    obox('mouthhole', mouth - FWD * 0.06, SIDE * 0.115, FWD * 0.10,
         UPV * 0.115, dark)
    obox('ovenfloor', mouth - FWD * 0.02 - UPV * 0.10, SIDE * 0.105,
         FWD * 0.11, UPV * 0.022, glow)
    for s_ in (-1, 1):                    # jambs, burnt black by use
        obox('mouthjamb', mouth + SIDE * (0.145 * s_) + FWD * 0.02,
             SIDE * 0.033, FWD * 0.055, UPV * 0.150, sooted)
    for k in range(5):                    # a flat arch of voussoirs over it
        a = math.pi * (k + 0.5) / 5.0
        obox('voussoir', mouth + SIDE * (math.cos(a) * 0.145)
             + UPV * (0.125 + math.sin(a) * 0.050) + FWD * 0.02,
             SIDE * 0.036, FWD * 0.055, UPV * 0.040, sooted)

    # The leaf seats on a slant -- bottom edge inside the mouth, top edge
    # standing out of it -- so the draught is drawn in over the oven floor and
    # the smoke leaves along the crown. It is stood aside while the oven is
    # being loaded, still leaning at the angle it works at.
    leaf_up = (UPV * math.cos(math.radians(24))
               + FWD * math.sin(math.radians(24))).normalized()
    lp = oven + FWD * (r_ov * 0.50) + SIDE * (r_ov * 0.94) + UPV * 0.20
    obox('ovenleaf', lp, SIDE * 0.020, FWD * 0.125, leaf_up * 0.155, oak)
    seg('leafhandle', lp + FWD * 0.10 + leaf_up * 0.02,
        lp + FWD * 0.25 + leaf_up * 0.02, 0.014, 0.014, oak)

    # the hood and short flue over the mouth: with a faggot oven the smoke
    # comes back out of the doorway, so that is where the chimney belongs
    hood = mouth + UPV * 0.26
    obox('hood', hood, SIDE * 0.20, FWD * 0.15, UPV * 0.075, sooted)
    box('flue', hood.x, hood.y, hood.z + 0.06, hood.z + 0.60, 0.20, 0.20, brick2)
    box('fluecap', hood.x, hood.y, hood.z + 0.58, hood.z + 0.64, 0.27, 0.27,
        sooted)
    # No pentice over it. A roof on posts above the oven is what a village
    # oven usually had and it is the one thing this camera cannot be given:
    # a flat panel at head height buried the dome, the mouth and the fire
    # under a plain red slab.

    for k in range(3):                    # the fuel: faggots, stacked to hand
        _faggot(Vector((0.16 + (k % 2) * 0.06, -1.20 + (k % 2) * 0.14,
                        0.07 + (k // 2) * 0.13), ), SIDE, bark, twine)

    # the trough the dough is worked in, and the loaves proving beside it
    tr = Vector((-1.22, -0.50, 0.0))
    for s_ in (-1, 1):
        seg('troughleg', tr + SIDE * (0.24 * s_),
            tr + SIDE * (0.24 * s_) + UPV * 0.36, 0.026, 0.026, oak)
    obox('trough', tr + UPV * 0.42, SIDE * 0.30, FWD * 0.17, UPV * 0.075, oak)
    obox('troughflour', tr + UPV * 0.49, SIDE * 0.26, FWD * 0.13,
         UPV * 0.012, flour)
    for k in range(3):
        _loaf(tr + SIDE * (-0.16 + k * 0.16) + UPV * 0.52, doughm, 0.048)

    rack = Vector((-0.42, -1.24, 0.0))
    top = _trestle_table(rack, 0.34, 0.42, pole, cross=0.15)
    for row in range(2):
        for k in range(4):
            _loaf(top + SIDE * (-0.24 + k * 0.16)
                  + FWD * (-0.06 + row * 0.12) + UPV * 0.03, crust, 0.053)

    for k in range(4):                    # the flour, in from the mill
        p = Vector((-1.02, -0.96, 0.0)) + SIDE * (k % 2) * 0.24
        cyl('flourbelly', p.x, p.y, (k // 2) * 0.26, (k // 2) * 0.26 + 0.20,
            0.115, flour, seg=10, r_top=0.10)
        cyl('flourneck', p.x, p.y, (k // 2) * 0.26 + 0.20,
            (k // 2) * 0.26 + 0.25, 0.098, flour, seg=10, r_top=0.048)

    # The baker works from the side of the mouth, not in front of it. Facing
    # a mouth that faces the camera puts his back to us and his body over the
    # one thing worth seeing -- the fire. From here he is in profile and the
    # peel goes across the frame into the glow.
    stand = door - Vector((0.0, 0.28, 0.0))
    work = mouth + SIDE * 0.62 + FWD * 0.05
    # The apex is the ridge, not the oven flue: the pennant reads this, and
    # measured off the flue it flew halfway down the roof.
    return {'apex': wall + ridge + 0.04, 'wallTop': wall, 'bw': sx, 'bd': sy,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'mouth': mouth}


def _peel(grip, dirv, reach, m):
    """A baker's peel. It is long precisely so the hands never come near the
    mouth, so its length is what puts the loaves where they belong."""
    dirv = Vector((dirv.x, dirv.y, 0.0)).normalized()
    tip = grip + dirv * reach
    seg('peelshaft', grip - dirv * 0.16, tip - dirv * 0.20, 0.016, 0.014, m)
    obox('peelblade', tip - dirv * 0.09, dirv * 0.13,
         Vector((-dirv.y, dirv.x, 0.0)) * 0.10, UPV * 0.008, m)
    return tip - dirv * 0.09


def ba_baker(spec, geo, t):
    """Out of the bakehouse with a batch of risen loaves, into the oven on the
    peel, and back for the next."""
    crust = tex_mat('bk_crust', 'thatch', (0.72, 0.52, 0.26))
    doughm = mat('bk_dough', (0.86, 0.80, 0.64), 0.9)
    peelwood = tex_mat('bk_peel', 'timber', (0.62, 0.50, 0.32))

    a, b = Vector(geo['stand']), Vector(geo['work'])
    mouth = geo['mouth']
    out = (b - a).normalized()

    if t < 0.10:                          # straightening up outside the door
        u = t / 0.10
        pose = _walkpose(0.0, gf=0.34, gz=0.92, lean=14.0 + 22 * (1 - u),
                         knee=0.20 * (1 - u))
        p, fw, phase, reach = a, out, 'load', 0.34
    elif t < 0.38:                        # across the yard
        u = (t - 0.10) / 0.28
        pose = _walkpose(u * 2.0, gf=0.34, gz=0.92, lean=14.0)
        p, fw, phase, reach = a.lerp(b, u), out, 'load', 0.34
    elif t < 0.56:                        # the thrust into the mouth
        u = min(1.0, (t - 0.38) / 0.13)
        sn = math.sin(u * math.pi * 0.5)
        pose = _walkpose(0.0, fa=-0.24, fb=0.22, gf=0.34 + 0.24 * sn,
                         gz=0.92 - 0.10 * sn, lean=10.0 + 12 * sn,
                         knee=0.10 * sn)
        p, fw = b, -SIDE
        phase, reach = ('load' if u < 0.74 else 'empty'), 0.30 + 0.22 * sn
    elif t < 0.68:                        # draw the peel out again, bare
        u = (t - 0.56) / 0.12
        pose = _walkpose(0.0, fa=-0.24, fb=0.22, gf=0.58 - 0.24 * u,
                         gz=0.82 + 0.10 * u, lean=22.0 - 12 * u,
                         knee=0.10 * (1 - u))
        p, fw, phase, reach = b, -SIDE, 'empty', 0.52 - 0.22 * u
    elif t < 0.94:                        # back for the next batch
        u = (t - 0.68) / 0.26
        pose = _walkpose(u * 2.0, gf=0.28, gz=0.84, lean=8.0)
        p, fw, phase, reach = b.lerp(a, u), -out, 'empty', 0.30
    else:
        pose = _walkpose(0.0, gf=0.28, gz=0.84, lean=8.0)
        p, fw, phase, reach = a, -out, 'empty', 0.30

    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=2)
    blade = _peel(_grip(pose, p, fw), fw, reach, peelwood)
    if phase == 'load':
        for k in range(3):
            _loaf(blade + SIDE * (-0.07 + k * 0.07) + UPV * 0.035,
                  doughm, 0.042)
    # what has already gone in stays where it was put
    for k in range(3):
        _loaf(mouth + FWD * 0.02 + SIDE * (-0.07 + k * 0.07) - UPV * 0.072,
              crust, 0.042)


