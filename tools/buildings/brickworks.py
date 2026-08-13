import random
from mathutils import Vector
from .primitives import UPV, box, cyl, dome, obox, seg
from .materials import mat, tex_mat
from .figures import _haul
from .farmcraft import _trestle_table


# ---------------------------------------------------------------------------
# the brickworks
# ---------------------------------------------------------------------------
def build_brickworks(spec):
    """A clamp, the drying hacks, and the bench the bricks are struck on.

    The thing that surprised me: there is no kiln here. A clamp *is* the
    bricks -- the green bricks are themselves stacked into a battered
    rectangular pile with the fuel laid in flues along the bottom course, the
    whole covered over with turf and old over-burnt brick, and lit. It smokes
    white for a week or more and is then taken down again, and the bricks
    that were the walls are the product. So this is a stack that is plainly
    made of bricks, not a brick building with a fire in it.

    Before that the green bricks go into "hacks": long low rows set on edge
    with a straw cap over them, out of the sun and the rain, turned after a
    couple of days so the underside dries too. That is the other half of a
    brickyard and it takes up more of it than the clamp does.
    """
    green = tex_mat('bw_green', 'brick', (0.66, 0.52, 0.36))   # unfired, pale
    fired = tex_mat('bw_fired', 'brick', (0.60, 0.30, 0.20))
    burnt = tex_mat('bw_burnt', 'brick', (0.32, 0.21, 0.17))   # over-burnt
    turf = tex_mat('bw_turf', 'sooty', (0.30, 0.28, 0.18))
    soil = tex_mat('bw_soil', 'sooty', (0.36, 0.29, 0.20))
    clay = tex_mat('bw_clay', 'brick', (0.48, 0.33, 0.24))
    pole = tex_mat('bw_pole', 'timber', (0.48, 0.37, 0.22))
    post = tex_mat('bw_post', 'darkwood', (0.30, 0.23, 0.15))
    straw = tex_mat('bw_straw', 'thatch', (0.60, 0.50, 0.27))
    sand = tex_mat('bw_sand', 'thatch', (0.74, 0.66, 0.44))
    glow = mat('bw_glow', (1.00, 0.42, 0.10), 0.4, emit=2.2)
    dark = mat('bw_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])

    # --- the clamp ---------------------------------------------------------
    # Near the footprint centre, because the canvas draws the smoke off the
    # apex and smoke has to come off the thing that is burning. The batter is
    # slight and the courses are thin: stepped back a tenth a course it came
    # out as a ziggurat, and a clamp is a brick wall that leans in a little,
    # not a staircase.
    # Kept close to the footprint centre: the canvas draws the smoke plume
    # off the sprite's anchor, and a clamp half a tile off to one side smokes
    # out of the empty yard beside it.
    CX, CY, CW, CD = -0.06, 0.34, 0.80, 0.48      # centre and half sizes
    box('clampbed', CX, CY, -0.03, 0.03, CW * 2.4, CD * 2.5, soil)
    for k in range(9):
        f = 1.0 - k * 0.030                       # the batter
        box('clampcourse', CX, CY, 0.02 + k * 0.093, 0.02 + (k + 1) * 0.093,
            CW * 2 * f, CD * 2 * f, green if k > 1 else fired)
    # The flue mouths go on the -Y face. The camera sees the +X and -Y sides
    # of anything, and a fire nobody can see is not worth lighting.
    for k in range(4):
        x = CX - CW * 0.66 + k * (CW * 1.32 / 3.0)
        box('flue', x, CY - CD, 0.02, 0.16, 0.16, 0.24, dark)
        # right at the outer face: set inside the mouth the dark box in
        # front of it swallowed the fire completely
        box('flueglow', x, CY - CD - 0.125, 0.025, 0.14, 0.14, 0.03, glow)
        seg('fluewood', Vector((x, CY - CD - 0.16, 0.07)),
            Vector((x, CY - CD - 0.44, 0.05)), 0.028, 0.028, pole)
    # turf and old over-burnt brick over the top, the only cover it gets
    box('clampcap', CX, CY, 0.855, 0.905, CW * 2 * 0.76, CD * 2 * 0.76, turf)
    rnd = random.Random(9)
    for k in range(16):
        obox('capbrick', Vector((CX + rnd.uniform(-CW * 0.62, CW * 0.62),
                                 CY + rnd.uniform(-CD * 0.62, CD * 0.62),
                                 0.912)),
             Vector((0.068, 0.0, 0.0)), Vector((0.0, 0.033, 0.0)),
             UPV * 0.020, burnt)

    # --- the hacks: green bricks on edge, one of them capped ---------------
    # Set a brick apart from its neighbour they read as a colonnade, so they
    # go close and in pairs, which is also how a hack is actually built: two
    # bricks on edge leaning against each other, air between the pairs.
    for r in range(2):
        hy = -0.44 - r * 0.46
        for k in range(16):
            x = -1.08 + k * 0.088
            for s_ in (-1, 1):
                obox('hackbrick',
                     Vector((x + 0.020 * s_, hy + 0.050 * s_, 0.050)),
                     Vector((0.020, 0.0, 0.0)), Vector((0.0, 0.092, 0.0)),
                     UPV * 0.050, green)
        if r == 0:                                # only the older hack is capped
            continue
        for s_ in (-1, 1):
            seg('hackpost', Vector((-1.10 + 2.24 * (s_ > 0), hy, 0.0)),
                Vector((-1.10 + 2.24 * (s_ > 0), hy, 0.13)), 0.020, 0.020, post)
        seg('hackpole', Vector((-1.10, hy, 0.115)), Vector((1.14, hy, 0.115)),
            0.018, 0.016, pole)
        box('hackcap', 0.02, hy, 0.100, 0.140, 2.28, 0.26, straw)

    # --- the moulding bench, the sand and the tempered clay ---------------
    bench = Vector((1.12, 0.42, 0.0))
    top = _trestle_table(bench, 0.30, 0.34, pole, cross=0.16)
    obox('sandbox', top + Vector((0.0, 0.18, 0.0)), Vector((0.10, 0.0, 0.0)),
         Vector((0.0, 0.09, 0.0)), UPV * 0.026, sand)
    obox('mould', top - Vector((0.0, 0.06, 0.0)), Vector((0.095, 0.0, 0.0)),
         Vector((0.0, 0.058, 0.0)), UPV * 0.028, post)
    obox('strike', top - Vector((0.0, 0.20, 0.0)), Vector((0.095, 0.0, 0.0)),
         Vector((0.0, 0.017, 0.0)), UPV * 0.010, pole)
    # the pug: clay trodden with sand and water the night before
    dome('pug', 1.12, 0.96, 0.0, 0.28, clay, seg=10, rings=4)
    cyl('waterbutt', 0.66, 1.14, 0.0, 0.30, 0.15, post, seg=12, r_top=0.16)
    cyl('buttwater', 0.66, 1.14, 0.28, 0.295, 0.14,
        mat('bw_water', (0.24, 0.28, 0.28), 0.2), seg=12)

    # --- what came out of the last burn, sorted -------------------------
    for r in range(2):
        for row in range(5):
            for k in range(5):
                obox('stackbrick',
                     Vector((-1.14 + r * 0.28, -1.20 + k * 0.082,
                             0.024 + row * 0.050)),
                     Vector((0.098, 0.0, 0.0)), Vector((0.0, 0.034, 0.0)),
                     UPV * 0.024, fired if r == 0 else burnt)

    stand = Vector((1.06, -0.10, 0.0))
    work = Vector((0.62, -0.02, 0.0))
    hook = Vector((0.50, -0.44, 0.16))
    return {'apex': 0.91, 'wallTop': 0.86, 'bw': w * 0.5, 'bd': d * 0.5,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def bw_moulder(spec, geo, t):
    """Strike a brick out of the mould at the bench, carry it to the hack."""
    green = tex_mat('bw_green', 'brick', (0.66, 0.52, 0.36))

    def draw(p, laid):
        obox('newbrick', p, Vector((0.040, 0.0, 0.0)),
             Vector((0.0, 0.100, 0.0)), UPV * 0.050, green)

    # A brick is laid on a hack at knee height, not hung on a drying bar at
    # chest height, so the reach has to be given explicitly or the moulder
    # sets it down over his own head.
    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          Vector((0.0, 1.0, 0.0)), draw, age=2,
          reach={'gf': 0.34, 'gz': 0.44, 'lean': 46.0})


