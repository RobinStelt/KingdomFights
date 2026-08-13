import math
import random
from mathutils import Vector
from .primitives import FWD, SIDE, UPV, ball, cyl, dome, obox, seg
from .materials import mat, tex_mat
from .figures import _grip, place_figure
from .farmcraft import _shovel


def _billets(c, r, h, m, rings=(0.34, 0.68, 1.0), n0=6):
    """Cordwood stood on end in rings -- how a charcoal stack is built."""
    for ring in rings:
        rr = r * ring
        n = max(3, int(n0 * ring * 2))
        for k in range(n):
            a = 2 * math.pi * k / n + ring * 2.0
            p = c + Vector((math.cos(a) * rr, math.sin(a) * rr, 0.0))
            lean = (c - p) * 0.10
            seg('billet', p, p + lean + UPV * (h * (1.0 - 0.42 * ring)),
                0.028, 0.028, m)


# ---------------------------------------------------------------------------
# the charcoal hearth
# ---------------------------------------------------------------------------
def build_charcoal(spec):
    """An earth-covered clamp, smouldering, and the collier camped beside it.

    There is deliberately no fire to see. The whole craft is keeping the wood
    below the point where it catches: the burner works blind for ten to
    fourteen days and judges it by the colour of the smoke coming off the
    chimney, which is why the only opening in the whole mound is the one at
    the top. A glowing mouth would say kiln, and it is not a kiln.
    """
    # A clamp in blast is not a grassy hill. The cover is the same earth over
    # and over, patted back on wherever it cracks, and after a season on the
    # hearth it is through and through with charcoal dust and soot -- a burner
    # working a pitstead is described as black to the eyes. The first pass
    # used a green turf for the seal and the sprite read as a meadow mound.
    turf = tex_mat('co_turf', 'sooty', (0.24, 0.21, 0.17))
    earth = tex_mat('co_earth', 'sooty', (0.21, 0.18, 0.15))
    sod = tex_mat('co_sod', 'thatch', (0.25, 0.26, 0.17))   # the hut roof only
    browns = tex_mat('co_browns', 'thatch', (0.29, 0.24, 0.16))
    bark = tex_mat('co_bark', 'darkwood', (0.25, 0.19, 0.12))
    pole = tex_mat('co_pole', 'timber', (0.46, 0.35, 0.21))
    char = mat('co_char', (0.09, 0.085, 0.08), 0.98)
    ash = mat('co_ash', (0.30, 0.28, 0.25), 0.96)
    bast = tex_mat('co_bast', 'thatch', (0.66, 0.58, 0.34))
    thatch = tex_mat('co_thatch', 'thatch', (0.46, 0.38, 0.20))
    dark = mat('co_dark', (0.06, 0.055, 0.05), 0.97)

    w, d = float(spec['w']), float(spec['h'])
    ctr = Vector((-0.06, 0.14, 0.0))
    R = 0.62

    # the hearth floor is beaten flat and reused for years
    # years of burning on the same spot: ash where the mound stands, scorched
    # black earth in a ring round it
    cyl('scorch', ctr.x, ctr.y, -0.02, 0.02, R * 1.42, char, seg=18)
    cyl('hearth', ctr.x, ctr.y, -0.01, 0.015, R * 1.18, ash, seg=16)
    # The finished clamp shows no wood at all -- that is the point of it. The
    # first pass stood the billets inside and let them spike straight through
    # the cover, which is the one thing that must never happen to a clamp.
    # Only the bottom course shows, under the skirt where the earth stops.
    for k in range(14):
        a = 2 * math.pi * k / 14 + 0.3
        p = ctr + Vector((math.cos(a) * R * 0.94, math.sin(a) * R * 0.94, 0.0))
        seg('buttend', p, p + UPV * 0.11, 0.030, 0.030, bark)
    o = dome('browns', 0, 0, 0, R * 1.04, browns, seg=18, rings=5)
    o.scale = (1.0, 1.0, 0.66)
    o.location = (ctr.x, ctr.y, 0.05)
    o = dome('seal', 0, 0, 0, R, turf, seg=18, rings=6)
    o.scale = (1.0, 1.0, 0.74)
    o.location = (ctr.x, ctr.y, 0.08)
    cyl('skirt', ctr.x, ctr.y, 0.02, 0.13, R * 1.06, earth, seg=18,
        r_top=R * 0.99)
    for k in range(9):                       # damp earth patted on in courses
        a = 2 * math.pi * k / 9 + 0.4
        p = ctr + Vector((math.cos(a) * R * 0.80, math.sin(a) * R * 0.80, 0.0))
        ball('patch', p + UPV * 0.16, 0.13, 0.12, 0.055, earth, FWD, SIDE,
             seg=8, rings=4)
    # the chimney: three stakes at the crown, and the vent between them
    top = ctr + UPV * (R * 0.74 + 0.07)
    cyl('vent', top.x, top.y, -0.06, 0.05, 0.075, dark, seg=10)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.7
        seg('fagan', top + Vector((math.cos(a) * 0.09, math.sin(a) * 0.09, -0.04)),
            top + Vector((math.cos(a) * 0.16, math.sin(a) * 0.16, 0.30)),
            0.022, 0.022, pole)

    # a second stack, part built, so the making of it is on show
    nxt = FWD * 0.56 + SIDE * 0.40
    cyl('hearth2', nxt.x, nxt.y, -0.02, 0.03, 0.34, ash, seg=12)
    for k in range(3):
        a = 2 * math.pi * k / 3
        seg('fagan2', nxt + Vector((math.cos(a) * 0.055, math.sin(a) * 0.055, 0.0)),
            nxt + Vector((math.cos(a) * 0.055, math.sin(a) * 0.055, 0.52)),
            0.022, 0.022, pole)
    _billets(nxt, 0.24, 0.46, bark, rings=(0.55, 1.0), n0=6)

    # the collier's hut: turf over a lean-to, because he cannot go home
    # A round sod hut, not a lean-to. Built as a wedge and yawed to face the
    # camera it presented one flat sloping face and read as a green sail
    # pegged out beside the mound -- a shape with no volume at all. A dome
    # with a mouth cut in it cannot be mistaken for anything else.
    hut = -FWD * 0.24 - SIDE * 0.80
    for k in range(7):                       # the poles it is thatched over
        a = 2 * math.pi * k / 7 + 0.4
        q = hut + Vector((math.cos(a) * 0.30, math.sin(a) * 0.30, 0.0))
        seg('hutpole', q, hut + UPV * 0.46, 0.022, 0.022, pole)
    o = dome('hutsod', 0, 0, 0, 0.34, sod, seg=12, rings=4)
    o.scale = (1.0, 1.0, 1.30)
    o.location = (hut.x, hut.y, 0.02)
    obox('hutmouth', hut + FWD * 0.31 + UPV * 0.12,
         FWD * 0.05, SIDE * 0.095, UPV * 0.125, dark)
    obox('hutlintel', hut + FWD * 0.32 + UPV * 0.26,
         FWD * 0.045, SIDE * 0.115, UPV * 0.022, pole)
    cyl('hutkerb', hut.x, hut.y, 0.0, 0.06, 0.36, thatch, seg=12)

    # what comes out, and the tools it takes
    for k in range(2):
        b = FWD * 0.66 - SIDE * (0.36 + k * 0.30)
        cyl('charbasket', b.x, b.y, 0.0, 0.22, 0.16, bast, seg=10, r_top=0.18)
        dome('charheap', b.x, b.y, 0.20, 0.155, char, seg=10, rings=3)
        for j in range(4):                   # lumps, so it is not a black disc
            a = j * 1.7
            ball('lump', b + Vector((math.cos(a) * 0.09, math.sin(a) * 0.09,
                                     0.28)), 0.055, 0.045, 0.038, char,
                 FWD, SIDE, seg=6, rings=3)
    # fragments raked off the last burn, trodden into the pitstead
    rnd = random.Random(17)
    for k in range(22):
        a_ = rnd.uniform(0, 2 * math.pi)
        rr = R * rnd.uniform(1.05, 1.60)
        q = ctr + Vector((math.cos(a_) * rr, math.sin(a_) * rr, 0.03))
        ball('frag', q, 0.045, 0.038, 0.022, char, FWD, SIDE, seg=5, rings=2)

    rake = -FWD * 0.72 + SIDE * 0.46           # leaning, not standing to
    seg('rakehaft', rake, rake + FWD * 0.26 + UPV * 0.50, 0.014, 0.012, pole)
    obox('rakehead', rake + FWD * 0.27 + UPV * 0.52, FWD * 0.025, SIDE * 0.09,
         UPV * 0.016, pole)
    tub = -FWD * 0.80 - SIDE * 0.22
    cyl('watertub', tub.x, tub.y, 0.0, 0.24, 0.19, pole, seg=12, r_top=0.20)
    cyl('tubwater', tub.x, tub.y, 0.22, 0.235, 0.175,
        mat('co_water', (0.22, 0.32, 0.38), 0.2), seg=12)
    # the ladder he goes up to reach the crown
    lad0 = ctr + FWD * (R * 1.28)
    lad1 = ctr + FWD * (R * 0.40) + UPV * (R * 0.70)
    for s_ in (-1, 1):
        seg('ladrail', lad0 + SIDE * 0.09 * s_, lad1 + SIDE * 0.09 * s_,
            0.020, 0.020, pole)
    for k in range(4):
        p = lad0.lerp(lad1, (k + 0.5) / 4.0)
        obox('rung', p, FWD * 0.02, SIDE * 0.10, UPV * 0.013, pole)

    stand = -FWD * 0.10 - SIDE * 1.00
    work = ctr + FWD * (R * 0.60) - SIDE * (R * 0.86)
    return {'apex': R * 0.74 + 0.42, 'wallTop': R * 0.74, 'bw': R * 1.6,
            'bd': R * 1.6, 'centre': ctr, 'radius': R,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0)}


# Patting earth onto a leak: the shovel goes down to the bank at his feet,
# comes up loaded and is pushed against the side of the mound, never thrown.
# A thrown spadeful would open the very hole he is closing.
PAT_T = {
    'gf':   [(0.00, 0.30), (0.22, 0.36), (0.48, 0.30), (0.70, 0.20), (0.90, 0.26)],
    'gz':   [(0.00, 0.52), (0.22, 0.40), (0.48, 0.86), (0.70, 1.00), (0.90, 0.64)],
    'lean': [(0.00, 42.0), (0.22, 54.0), (0.48, 24.0), (0.70, 12.0), (0.90, 36.0)],
    'knee': [(0.00, 0.28), (0.22, 0.40), (0.48, 0.14), (0.70, 0.06), (0.90, 0.24)],
    'fa': [(0.0, -0.20)], 'fb': [(0.0, 0.18)],
}


def co_collier(spec, geo, t):
    """Sealing a leak in the cover with a spadeful of damp earth."""
    import blender_villager as bv
    pole = tex_mat('co_pole', 'timber', (0.46, 0.35, 0.21))
    earth = tex_mat('co_earth', 'sooty', (0.28, 0.23, 0.16))
    iron = mat('co_iron', (0.34, 0.33, 0.32), 0.5)

    p = Vector(geo['work'])
    fw = (Vector(geo['centre']) - p).normalized()
    pose = {k: bv._key(t, v) for k, v in PAT_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=2)
    tip = _shovel(_grip(pose, p, fw), fw, pole, iron)
    if 0.30 < t < 0.72:                      # the load, on its way up
        ball('spadeful', tip + UPV * 0.035, 0.070, 0.062, 0.032, earth,
             FWD, SIDE, seg=6, rings=3)


