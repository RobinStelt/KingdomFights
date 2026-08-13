import math
from mathutils import Vector
from .primitives import FWD, SIDE, UPV, ball, box, cyl, dome, gable, obox, seg
from .materials import mat, tex_mat
from .figures import _grip, place_figure
from .farmcraft import _hurdle


# ---------------------------------------------------------------------------
# hand-built batch 3 -- the village that grows out of the first age
#
# Four buildings that stand next to each other on nearly every map: the field
# the grain comes from, the oven it ends up in, the house the people live in
# and the square it is sold on. Each was looked up before it was modelled, and
# in each case the reading changed the shape:
#
#   grainfarm  the ears were cut off the stalk, not the crop mown, so a reaped
#              strip is full-height headless straw and not stubble. The
#              surplus went into a timber-lined pit sunk in the ground, and
#              was kept as whole ears, threshed a day at a time.
#   bakery     the oven is a squat dome, wider across the base than it is
#              tall, and its door seats on a slant -- bottom edge inside the
#              mouth, top edge standing out of it -- so the draught enters
#              over the floor and the smoke leaves along the crown. It burns
#              faggots: tight bundles of thin branches, one to each side and
#              one or two at the back.
#   house      a dwelling-byre longhouse, family at one end and stock at the
#              other under one roof, with a drainage trench cut round the wall
#              foot, because water off its own thatch is what destroys an
#              earth-walled building first.
#   market     stalls were boards on hired trestles that came down again at
#              dusk, not shops. What stood there permanently was the cross.
# ---------------------------------------------------------------------------
# the grain farm
# ---------------------------------------------------------------------------
def build_grainfarm(spec):
    """Strips of emmer, one of them being cut, and the pit the surplus goes in.

    Two readings decided the shape. The ears were cut off the stalk rather
    than the crop mown, so the reaped part of the field is full-height
    headless straw and not stubble -- a grey band inside a field of gold, not
    a shaved one. And the surplus was kept in a timber-lined pit sunk in the
    ground, sealed and opened only when it was wanted; the raised granary is
    the exception, the pit is the rule.

    The crop is built as drill rows of standing mass with ears scattered over
    the top, not as individual plants. Modelled plant by plant at a spacing
    you can afford, four tiles of corn came out as a few dozen lonely weeds:
    at sixty pixels to the tile a field has to be a surface before it can be
    stalks.
    """
    ear = tex_mat('gf_ear', 'thatch', (0.82, 0.68, 0.22))
    ear2 = tex_mat('gf_ear2', 'thatch', (0.72, 0.58, 0.18))
    cut = tex_mat('gf_cut', 'thatch', (0.60, 0.55, 0.36))
    soil = tex_mat('gf_soil', 'sooty', (0.31, 0.24, 0.15))
    soil2 = tex_mat('gf_soil2', 'sooty', (0.26, 0.20, 0.13))
    pole = tex_mat('gf_pole', 'timber', (0.46, 0.35, 0.21))
    post = tex_mat('gf_post', 'darkwood', (0.34, 0.25, 0.16))
    thatch = tex_mat('gf_thatch', 'thatch', (0.52, 0.42, 0.22))
    bast = tex_mat('gf_bast', 'thatch', (0.74, 0.66, 0.40))
    stone = tex_mat('gf_stone', 'stone', (0.58, 0.56, 0.50))
    dark = mat('gf_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])
    box('field', 0, 0, -0.02, 0.01, w * 0.98, d * 0.98, soil)

    # Where the pit, the hut and the reaper stand, and where the cut line
    # runs. The line is drawn across the view rather than into it, so the
    # reaper works in profile and neither half of the field is in front of
    # him: everything along it sits at the same distance from the camera.
    pit = FWD * 0.52 + SIDE * 1.16
    hut = -FWD * 1.24 + SIDE * 0.62
    work = FWD * 0.88 - SIDE * 0.06
    CUTLINE = -0.20

    # the drill rows: cells along the world axes, because a row laid on the
    # diagonal has axis-aligned bounds half as wide again as the row itself,
    # and the sprite is framed from those bounds
    nx, ny = 15, 13
    for i in range(nx):
        x = -w * 0.45 + i * (w * 0.90 / (nx - 1.0))
        for j in range(ny):
            y = -d * 0.43 + j * (d * 0.86 / (ny - 1.0))
            p = Vector((x, y, 0.0))
            if (p - pit).length < 0.62 or (p - hut).length < 0.98:
                continue
            if (p - work).length < 0.46:
                continue
            # The cut line wanders a little. Dead straight, the standing
            # crop ended in a flat vertical face that read as a hedge.
            standing = p.dot(SIDE) < CUTLINE + 0.09 * (((i * 3 + j) % 4) - 1.5)
            # The height varies by row, never within one. Jittered cell by
            # cell, every seam between two cells caught a shadow and the
            # field came out as a tray of golden cubes.
            jit = 0.05 * ((i % 3) / 2.0 - 0.5)
            h = (0.40 if standing else 0.22) + jit
            box('row', x, y, 0.0, h, 0.235, d * 0.082,
                ear if standing else cut)
            if not standing:                  # stubble ends, so the cut strip
                for k in range(2):            # is not a moulded grey tube
                    seg('stub', Vector((x - 0.06 + k * 0.12, y, h - 0.02)),
                        Vector((x - 0.05 + k * 0.12, y + 0.03, h + 0.07)),
                        0.008, 0.007, cut)
                continue
            # Ears over the top of the mass. Small and many: at four fat
            # ones a cell the field came out as a grid of golden cubes.
            for k in range(6):
                ex = x + (-0.085 + k * 0.034 + 0.012 * ((i + k) % 3))
                ey = y + (-0.10 + ((i * 2 + j + k * 5) % 7) * 0.033)
                obox('ear', Vector((ex, ey, h + 0.030 + 0.014 * (k % 3))),
                     Vector((0.012, 0.0, 0.0)), Vector((0.0, 0.013, 0.0)),
                     UPV * 0.034, ear2 if (i + j + k) % 2 else ear)
            for k in range(2):
                seg('awn', Vector((x - 0.05 + k * 0.10, y, h + 0.06)),
                    Vector((x - 0.03 + k * 0.10, y - 0.05, h + 0.17)),
                    0.005, 0.004, ear)

    # a handful of cut straw lying where it fell, along the line
    for k in range(6):
        c = (SIDE * (CUTLINE + 0.10) + FWD * (-0.9 + k * 0.36)
             + UPV * 0.03)
        seg('cutstraw', c - SIDE * 0.10, c + SIDE * 0.10 + FWD * 0.04,
            0.020, 0.012, cut)

    # --- the storage pit, timber-lined, its lid drawn half aside -----------
    cyl('pithole', pit.x, pit.y, -0.30, 0.03, 0.28, dark, seg=12)
    for k in range(12):                   # the lining: staves set on end
        a = 2 * math.pi * k / 12
        q = pit + Vector((math.cos(a) * 0.29, math.sin(a) * 0.29, 0.0))
        seg('stave', q - UPV * 0.28, q + UPV * 0.09, 0.032, 0.024, post)
    cyl('pitcollar', pit.x, pit.y, 0.01, 0.08, 0.40, soil2, seg=12)
    for k in range(4):                    # the lid: planks, pushed to one side
        obox('lid', pit + SIDE * 0.40 + FWD * (-0.19 + k * 0.13) + UPV * 0.12,
             SIDE * 0.26, FWD * 0.060, UPV * 0.018, pole)
    ball('lidweight', pit + SIDE * 0.40 + UPV * 0.17, 0.09, 0.075, 0.055,
         stone, FWD, SIDE)
    for k in range(2):                    # baskets of ears, waiting to go in
        b = pit - FWD * 0.46 + SIDE * (0.02 + k * 0.34)
        cyl('basket', b.x, b.y, 0.0, 0.24, 0.16, bast, seg=10, r_top=0.18)
        dome('earheap', b.x, b.y, 0.22, 0.16, ear, seg=10, rings=3)

    # --- the field hut: open to the camera, thatched, with a bench in it ---
    hx, hy = hut.x, hut.y
    hsx, hsy, hw_ = 0.86, 0.72, 0.62
    for ox in (-1, 1):
        for oy in (-1, 1):
            seg('hutpost', Vector((hx + ox * hsx * 0.5, hy + oy * hsy * 0.5, 0.0)),
                Vector((hx + ox * hsx * 0.5, hy + oy * hsy * 0.5, hw_)),
                0.030, 0.030, post)
    box('hutback', hx, hy + hsy * 0.5, 0.0, hw_, hsx * 1.02, 0.05, pole)
    box('hutside', hx - hsx * 0.5, hy, 0.0, hw_, 0.05, hsy * 1.02, pole)
    gable('hutroof', hx, hy, hw_, hw_, hsx * 1.28, hsy * 1.34, 0.26, thatch)
    obox('hutbench', Vector((hx, hy + 0.10, 0.20)), Vector((0.30, 0.0, 0.0)),
         Vector((0.0, 0.13, 0.0)), UPV * 0.022, pole)
    for k in range(2):
        b = Vector((hx + 0.22, hy - 0.16, 0.0))
        cyl('hutcrock', b.x + k * 0.16, b.y, 0.0, 0.16, 0.08, bast, seg=8,
            r_top=0.06)

    # a hurdle along the headland, keeping stock off the standing corn
    _hurdle(FWD * 1.44 + SIDE * 1.20, FWD * 1.44 - SIDE * 1.20, 0.36,
            post, pole, posts=7, rows=3)

    basket = work + SIDE * 0.34 + FWD * 0.10
    cyl('reapbasket', basket.x, basket.y, 0.0, 0.26, 0.17, bast, seg=10,
        r_top=0.19)
    dome('reapheap', basket.x, basket.y, 0.24, 0.17, ear, seg=10, rings=3)
    return {'apex': 0.92, 'wallTop': 0.46, 'bw': w * 0.5, 'bd': d * 0.5,
            'work': (work.x, work.y, 0.0), 'basket': basket}


# The reaping stroke. A sickle is not swung: the standing corn is gathered in
# the free hand, the blade drawn back through it just under the ear, and the
# handful dropped in the basket. One handful per loop, so it is a job with a
# beginning and an end rather than a twitch on the spot.
REAP_T = {
    'gf':   [(0.00, 0.46), (0.20, 0.50), (0.46, 0.24), (0.66, 0.12), (0.86, 0.40)],
    'gz':   [(0.00, 0.66), (0.20, 0.56), (0.46, 0.54), (0.66, 0.80), (0.86, 0.70)],
    'lean': [(0.00, 44.0), (0.20, 52.0), (0.46, 50.0), (0.66, 30.0), (0.86, 42.0)],
    'knee': [(0.00, 0.30), (0.20, 0.36), (0.46, 0.34), (0.66, 0.18), (0.86, 0.28)],
    'freehand': [(0.00, 0.18), (0.24, 0.22), (0.56, 0.04), (0.86, 0.16)],
    'fa': [(0.0, -0.22)], 'fb': [(0.0, 0.20)],
}


def gf_reaper(spec, geo, t):
    """One handful: reach into the corn, draw the sickle, drop the ears in."""
    import blender_villager as bv
    blade = mat('gf_blade', (0.64, 0.49, 0.22), 0.32)       # bronze
    haft = tex_mat('gf_haft', 'darkwood', (0.32, 0.24, 0.15))
    ear = tex_mat('gf_ear', 'thatch', (0.82, 0.68, 0.22))

    p = Vector(geo['work'])
    fw = SIDE                             # profile to the camera, cutting
    pose = {k: bv._key(t, v) for k, v in REAP_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=2, tool=None, hands=1)
    g = _grip(pose, p, fw)

    # the sickle: a short haft, and a blade curving back toward the hand
    seg('haft', g - fw * 0.05, g + fw * 0.09, 0.017, 0.017, haft)
    for k in range(5):
        a0, a1 = -0.35 + k * 0.42, -0.35 + (k + 1) * 0.42
        c0 = (g + fw * (0.09 + math.sin(a0) * 0.17)
              - FWD * (0.17 - math.cos(a0) * 0.17))
        c1 = (g + fw * (0.09 + math.sin(a1) * 0.17)
              - FWD * (0.17 - math.cos(a1) * 0.17))
        seg('sickle', c0, c1, 0.015, 0.005, blade)
    if 0.42 < t < 0.80:                   # the cut handful, on its way in
        base = g - fw * 0.06 + UPV * 0.02
        for k in range(4):
            a = -0.3 + k * 0.2
            seg('handful', base, base + fw * (math.cos(a) * 0.16)
                + UPV * (0.13 + 0.02 * k) - FWD * (math.sin(a) * 0.05),
                0.010, 0.009, ear)


