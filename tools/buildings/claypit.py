import bpy
import random
from mathutils import Vector
from .primitives import FWD, SIDE, UPV, ball, box, cyl, dome, obox, seg
from .materials import mat, tex_mat
from .figures import _grip, place_figure
from .farmcraft import _shovel


# ---------------------------------------------------------------------------
# the clay pit
# ---------------------------------------------------------------------------
def build_claypit(spec):
    """A stepped pit, the bank the clay weathers on, and the puddling hole.

    Three things, not one heap. Clay is not carried off as it is dug: it is
    spread out in low banks beside the pit and left to the frost to break it
    open over a winter, and only then trodden with water in a lined hole to
    work the stones out of it. A pit with a pile next to it is a hole in the
    ground; pit, bank and hole together are a trade.
    """
    clay = tex_mat('cp_clay', 'brick', (0.52, 0.36, 0.26))
    clay2 = tex_mat('cp_clay2', 'brick', (0.42, 0.29, 0.21))
    wet = tex_mat('cp_wet', 'brick', (0.34, 0.24, 0.19))
    # not turf: a working pit is trodden bare, and the spoil that comes out of
    # it is the same clay that goes into the pots, so the ground round the lip
    # is warm brown and not green
    turf = tex_mat('cp_turf', 'sooty', (0.40, 0.32, 0.21))
    shade = mat('cp_shade', (0.14, 0.10, 0.08), 0.95)
    soil = tex_mat('cp_soil', 'sooty', (0.30, 0.24, 0.16))
    pole = tex_mat('cp_pole', 'timber', (0.48, 0.37, 0.22))
    post = tex_mat('cp_post', 'darkwood', (0.34, 0.25, 0.16))
    board = tex_mat('cp_board', 'timber', (0.58, 0.46, 0.28))
    water = mat('cp_water', (0.30, 0.28, 0.24), 0.20)
    iron = mat('cp_iron', (0.36, 0.35, 0.34), 0.45)
    dark = mat('cp_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])

    # `add_ground` runs before the builder and lays a trodden apron straight
    # across the whole footprint. You cannot cut a hole through a lid that is
    # already down: with it in place the pit rendered as flat ground with a
    # barrow floating over it. This building lays its own ground, so the lid
    # goes.
    for o in list(bpy.data.objects):
        if o.name.startswith('apron'):
            bpy.data.objects.remove(o, do_unlink=True)

    # --- the pit ------------------------------------------------------------
    # A hole has to be built out of the ground around it. The first pass laid
    # a dark box over the pit's whole footprint to stand for the void, and it
    # swallowed the benches it was supposed to sit between: what came out was
    # a flat black rectangle. So the ground is four boxes with a gap in the
    # middle, the bench is a frame of four more, and the hole is the space
    # they leave -- closed on all four sides and the bottom, so nothing shows
    # through it.
    PX0, PX1, PY0, PY1 = -1.16, 0.12, -0.06, 1.02
    BEN = 0.21                               # how far the bench steps in
    G = w * 0.49
    for cx_, cy_, sx_, sy_ in (
            (0.0, (-G + PY0) * 0.5, 2 * G, PY0 + G),
            (0.0, (PY1 + G) * 0.5, 2 * G, G - PY1),
            ((-G + PX0) * 0.5, (PY0 + PY1) * 0.5, PX0 + G, PY1 - PY0),
            ((PX1 + G) * 0.5, (PY0 + PY1) * 0.5, G - PX1, PY1 - PY0)):
        box('ground', cx_, cy_, -0.18, 0.02, sx_, sy_, turf)
    for cx_, cy_, sx_, sy_ in (              # the bench, a frame of clay
            ((PX0 + PX1) * 0.5, PY0 + BEN * 0.5, PX1 - PX0, BEN),
            ((PX0 + PX1) * 0.5, PY1 - BEN * 0.5, PX1 - PX0, BEN),
            (PX0 + BEN * 0.5, (PY0 + PY1) * 0.5, BEN, PY1 - PY0 - 2 * BEN),
            (PX1 - BEN * 0.5, (PY0 + PY1) * 0.5, BEN, PY1 - PY0 - 2 * BEN)):
        box('bench', cx_, cy_, -0.30, -0.16, sx_, sy_, clay)
    box('pitfloor', (PX0 + PX1) * 0.5, (PY0 + PY1) * 0.5, -0.30, -0.24,
        PX1 - PX0 - 2 * BEN, PY1 - PY0 - 2 * BEN, wet)
    # The camera looks down the +X and -Y faces, so the inner walls it can see
    # into are the ones at PX0 and PY1. A band of shadow under those two lips
    # is what tells the eye this is a hole and not a paved square: at this
    # elevation depth reads as tone, not as outline.
    box('pitshade', PX0 + BEN + 0.03, (PY0 + PY1) * 0.5, -0.24, 0.02,
        0.06, PY1 - PY0 - 2 * BEN, shade)
    box('pitshade', (PX0 + PX1) * 0.5, PY1 - BEN - 0.03, -0.24, 0.02,
        PX1 - PX0 - 2 * BEN, 0.06, shade)
    for s_ in (-1, 1):                       # the freshly cut face, darker
        box('cutface', PX0 + BEN * 0.5, (PY0 + PY1) * 0.5 + 0.30 * s_,
            -0.29, -0.17, BEN * 0.9, 0.34, clay2)
    px, py = (PX0 + PX1) * 0.5, (PY0 + PY1) * 0.5
    lad0 = Vector((PX1 - 0.10, PY0 + 0.34, 0.0))
    lad1 = Vector((PX1 - BEN - 0.16, PY0 + 0.34, -0.16))
    for s_ in (-1, 1):
        seg('ladrail', lad0 + Vector((0.0, 0.10 * s_, 0.0)),
            lad1 + Vector((0.0, 0.10 * s_, 0.0)), 0.018, 0.018, pole)
    for k in range(3):
        q = lad0.lerp(lad1, (k + 0.5) / 3.0)
        obox('rung', q, Vector((0.018, 0.0, 0.0)), Vector((0.0, 0.11, 0.0)),
             UPV * 0.012, pole)

    # --- the weathering bank: low ridges spread out to take the frost ------
    # Clay thrown out of a pit lands where it lands. Laid out on a grid the
    # clods came back as three tidy rows of croissants, so the run is jittered
    # and the ridge under them is a low continuous bank the lumps sit in,
    # rather than a rod drawn beside them.
    rnd = random.Random(41)
    for k in range(3):
        c = FWD * (0.42 + k * 0.32) - SIDE * (0.30 - k * 0.10)
        seg('ridgeline', c - SIDE * 0.46, c + SIDE * 0.46, 0.085, 0.045, clay2)
        for j in range(6):
            q = (c + SIDE * (-0.40 + j * 0.16 + rnd.uniform(-0.05, 0.05))
                 + FWD * rnd.uniform(-0.05, 0.05))
            r = rnd.uniform(0.070, 0.115)
            ball('clod', q + UPV * (0.035 + r * 0.2), r, r * 0.82,
                 r * rnd.uniform(0.38, 0.58),
                 clay if (j + k) % 2 else clay2, FWD, SIDE, seg=6, rings=3)

    # --- the puddling hole: lined, filled, with a plank to stand on --------
    pud = FWD * 0.58 + SIDE * 0.58   # kept inside the trodden ground
    cyl('pudline', pud.x, pud.y, -0.20, 0.09, 0.40, clay2, seg=14)
    cyl('pudvoid', pud.x, pud.y, -0.16, -0.01, 0.335, dark, seg=14)
    cyl('pudwater', pud.x, pud.y, -0.02, 0.045, 0.330, water, seg=14)
    obox('pudplank', pud + FWD * 0.34 + UPV * 0.12, FWD * 0.10, SIDE * 0.30,
         UPV * 0.016, board)
    for k in range(2):                       # blocks of soured clay, stacked
        for j in range(3):
            obox('block', pud - FWD * 0.56 + SIDE * (-0.16 + j * 0.17)
                 + UPV * (0.075 + k * 0.14), FWD * 0.11, SIDE * 0.075,
                 UPV * 0.070, clay if (j + k) % 2 else clay2)

    # --- tools, and the barrow they go in ----------------------------------
    sp = FWD * 0.14 - SIDE * 1.00             # leaning against the barrow
    seg('spadehaft', sp + UPV * 0.02, sp + FWD * 0.24 + UPV * 0.52,
        0.015, 0.013, pole)
    obox('spadeblade', sp + FWD * 0.02 + UPV * 0.06, FWD * 0.065, SIDE * 0.070,
         UPV * 0.010, board)
    # Handles toward the camera, wheel away from it. Turned the other way the
    # shafts ran back into the screen and read as two poles standing upright
    # behind the tray.
    bar = -FWD * 1.02 - SIDE * 0.84
    # Stood end-on the barrow hid its own wheel behind the tray and read as a
    # table. Turned across the view the wheel, the tray and the shafts are all
    # in the silhouette at once.
    obox('barrowtray', bar + UPV * 0.26, SIDE * 0.28, FWD * 0.20, UPV * 0.055,
         board)
    for s_ in (-1, 1):
        seg('barrowhandle', bar - SIDE * 0.24 + FWD * (0.17 * s_) + UPV * 0.30,
            bar - SIDE * 0.58 + FWD * (0.17 * s_) + UPV * 0.34,
            0.020, 0.020, pole)
        seg('barrowleg', bar - SIDE * 0.20 + FWD * (0.17 * s_) + UPV * 0.22,
            bar - SIDE * 0.24 + FWD * (0.17 * s_), 0.020, 0.020, pole)
    o = cyl('barrowwheel', 0, 0, -0.020, 0.020, 0.105, post, seg=12)
    o.rotation_euler = UPV.rotation_difference(FWD).to_euler()
    o.location = (bar.x + SIDE.x * 0.32, bar.y + SIDE.y * 0.32, 0.13)
    dome('barrowload', bar.x, bar.y, 0.30, 0.145, clay, seg=10, rings=3)

    # He works from the lip, not the floor. Standing in the pit, the near wall
    # ought to hide his legs -- and the layers are composited straight over
    # the body with no depth buffer, so instead they would be painted on top
    # of it and he would look like a cutout stuck to the hole.
    work = Vector((PX1 + 0.20, PY0 - 0.16, 0.0))
    return {'apex': 0.42, 'wallTop': 0.20, 'bw': w * 0.5, 'bd': d * 0.5,
            'work': (work.x, work.y, 0.0), 'pit': (px, py)}


# Cutting clay off the face below him and swinging it out onto the bank:
# down and forward on the cut, up and round on the throw.
DIG_T = {
    'gf':   [(0.00, 0.34), (0.24, 0.44), (0.50, 0.36), (0.72, 0.18), (0.90, 0.28)],
    'gz':   [(0.00, 0.60), (0.24, 0.24), (0.50, 0.30), (0.72, 0.92), (0.90, 0.74)],
    'lean': [(0.00, 40.0), (0.24, 62.0), (0.50, 56.0), (0.72, 16.0), (0.90, 32.0)],
    'knee': [(0.00, 0.26), (0.24, 0.46), (0.50, 0.42), (0.72, 0.10), (0.90, 0.22)],
    'fa': [(0.0, -0.24)], 'fb': [(0.0, 0.20)],
}


def cp_digger(spec, geo, t):
    """A spit of clay off the face and out onto the weathering bank."""
    import blender_villager as bv
    pole = tex_mat('cp_pole', 'timber', (0.48, 0.37, 0.22))
    board = tex_mat('cp_board', 'timber', (0.58, 0.46, 0.28))
    clay = tex_mat('cp_clay', 'brick', (0.52, 0.36, 0.26))

    p = Vector(geo['work'])
    fw = Vector((-0.30, 0.95, 0.0)).normalized()     # facing into the pit
    pose = {k: bv._key(t, v) for k, v in DIG_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=2, tool=None, hands=2)
    tip = _shovel(_grip(pose, p, fw), fw, pole, board, L=0.52)
    if 0.34 < t < 0.86:
        ball('spit', tip + UPV * 0.04, 0.080, 0.070, 0.038, clay,
             FWD, SIDE, seg=6, rings=3)


