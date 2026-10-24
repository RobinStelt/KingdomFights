"""Construction sites -- what stands on the tiles while a building goes up.

Clipping the finished sprite to its bottom third was never a building under
construction; it was a building with the top cut off, and it read as one. A
site is a different object with different things on it, so it gets modelled as
one.

research: the sequence is fixed by how the house is actually put together, and
every stage below is one step of it.

  * The plan is pegged out first and the post holes dug on the line -- at
    Butser Ancient Farm's Horton Neolithic building the excavated post holes
    are the only hard evidence there was, and everything above ground is
    inference from them. So the empty holes and the pegged line are the one
    part of this site that is not speculation, which makes them the right
    thing to show first.
  * The uprights go in the holes, the wall plate is lashed on, and only then
    is the wattle woven -- hazel rods in and out between the staves, from the
    bottom up. Butser's build used 5000 m of rope and not one nail, so every
    joint here is a lashing, never a peg through a mortise.
  * Thatch is laid in courses from the eaves upward, each course overlapping
    the one below. That is why a half-thatched roof is thatched at the bottom
    and bare rafters at the top, never the other way round -- and it is what
    makes the roof stage readable at a glance.

The layers are additive on purpose: the body holds the ground, the holes and
the materials, `ls_frame` adds the standing frame, `ls_roof` adds the rafters
and the first courses of thatch. The client draws the body plus whichever
stages the build progress has passed, so the same three renders cover the
whole build without a sprite per percent.
"""
import math
from mathutils import Vector
from .primitives import FWD, SIDE, UPV, ball, box, cyl, obox, seg, tube
from .materials import mat, tex_mat
from .figures import _haul, _worker


# ---------------------------------------------------------------------------
# shared pieces of a site
# ---------------------------------------------------------------------------
def _mats():
    return {
        # Tone is what carries this at 45 px, and the first render came back
        # as one beige object. Posts, poles and rods now sit three steps
        # apart, so a frame reads as frame and the hazel on it as hazel.
        'pole': mat('st_pole', (0.40, 0.30, 0.18), 0.90),
        'post': mat('st_post', (0.22, 0.16, 0.10), 0.90),
        'rod': mat('st_rod', (0.66, 0.54, 0.32), 0.88),
        'band': mat('st_band', (0.20, 0.16, 0.10), 0.92),
        'reed': tex_mat('st_reed', 'thatch', (0.48, 0.41, 0.20)),
        'clay': tex_mat('st_clay', 'sooty', (0.46, 0.26, 0.16)),
        'wet': mat('st_wet', (0.30, 0.17, 0.11), 0.34),
        'soil': tex_mat('st_soil', 'sooty', (0.30, 0.24, 0.15)),
        'dark': mat('st_dark', (0.06, 0.05, 0.04), 0.95),
        'stone': tex_mat('st_stone', 'stone', (0.56, 0.55, 0.52)),
        'bark': mat('st_bark', (0.42, 0.33, 0.21), 0.90),
        'cut': tex_mat('st_cut', 'timber', (0.76, 0.64, 0.42)),
    }


def _posthole(p, M, seed=0.0):
    """A dug hole with its spoil beside it.

    From thirty degrees up you cannot see into a hole, so the hole is a dark
    disc set just below the ground and the spoil ring around it is what
    actually says something was dug.
    """
    # cyl is solid, so a "rim" disc over the hole is a lid: the first version
    # capped every hole in soil and the plan grew six pale rivets.
    cyl('hole', p.x, p.y, -0.14, 0.030, 0.140, M['dark'], seg=9)
    # The spoil goes on one side, the way a spade throws it, not in a ring:
    # a ring around every hole read as six identical rivets on the plan.
    for k in range(4):
        a = seed + (k - 1.5) * 0.42
        q = p + Vector((math.cos(a) * 0.235, math.sin(a) * 0.235, 0.040))
        ball('spoil', q, 0.105, 0.082, 0.052, M['soil'], FWD, SIDE,
             seg=6, rings=3)


def _bundle(p0, p1, r, n, M, bands=(0.26, 0.74)):
    """Rods tied into a bundle -- how hazel and reed arrive on a site."""
    ax = (p1 - p0).normalized()
    u = Vector((-ax.y, ax.x, 0.0))
    u = u.normalized() if u.length > 1e-6 else Vector(SIDE)
    v = ax.cross(u).normalized()
    for k in range(n):
        a = 2 * math.pi * k / n + 0.4
        o = u * (math.cos(a) * r * 0.60) + v * (math.sin(a) * r * 0.60)
        seg('rod', p0 + o, p1 + o, r * 0.19, r * 0.19, M['rod'])
    for f in bands:
        c = p0.lerp(p1, f)
        obox('band', c, ax * 0.016, u * (r * 0.90), v * (r * 0.90), M['band'])


def _wattle(p0, p1, z0, z1, woven, M, staves=6, rows=5):
    """Staves between two points with the hazel woven in from the bottom up.

    `woven` is how far up the weave has got. Above it the staves stand bare,
    which is the whole point: an unfinished wall has to look unfinished, and a
    fully woven panel would just be a wall.
    """
    d = p1 - p0
    n = Vector((-d.y, d.x, 0.0)).normalized() * 0.026
    for i in range(staves + 1):
        p = p0 + d * (i / float(staves))
        seg('stave', p + UPV * z0, p + UPV * z1, 0.020, 0.020, M['pole'])
    top = z0 + (z1 - z0) * woven
    for k in range(rows):
        z = z0 + (top - z0) * (k + 0.5) / rows
        o = 1 if k % 2 else -1
        seg('weave', p0 + UPV * z + n * o, p1 + UPV * z + n * o,
            0.017, 0.014, M['rod'])
    return top


def _ladder(foot, head, M, rungs=4):
    """A notched pole. Nothing on this site is sawn, so nor is the ladder."""
    ax = (head - foot).normalized()
    lat = Vector((-ax.y, ax.x, 0.0)).normalized() * 0.055
    for s_ in (-1, 1):
        seg('rail', foot + lat * s_, head + lat * s_, 0.024, 0.024, M['pole'])
    for k in range(rungs):
        c = foot.lerp(head, (k + 0.6) / (rungs + 0.6))
        seg('rung', c + lat, c - lat, 0.015, 0.015, M['pole'])


# ---------------------------------------------------------------------------
# the woodcutter's site
# ---------------------------------------------------------------------------
def build_lumberjack_site(spec):
    """The hut's plan pegged out, the holes dug and the materials brought in.

    The plan is the hut's own: the wall line and the post positions are copied
    off `_workhut`, so the frame that goes up in `ls_frame` stands exactly
    where the finished walls will stand and the site does not appear to jump
    when the building completes.
    """
    M = _mats()
    w, d = float(spec['w']), float(spec['h'])
    cx, cy = -w * 0.13, d * 0.10                 # _workhut's own centre
    sx, sy = w * 0.42, d * 0.45
    wall, ridge = 0.80, 0.40

    corners = [Vector((cx + ox * sx, cy + oy * sy, 0.0))
               for ox in (-1, 1) for oy in (-1, 1)]
    gables = [Vector((cx, cy + oy * sy, 0.0)) for oy in (-1, 1)]

    # the pegged line: stakes on the wall line with a bast cord between them,
    # which is the one thing on a bare site that says a building is coming
    ring = [corners[0], corners[1], corners[3], corners[2]]
    for c in ring:
        seg('peg', c + UPV * -0.02, c + UPV * 0.30, 0.020, 0.020, M['post'])
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        seg('cord', a + UPV * 0.265, b + UPV * 0.265, 0.009, 0.009, M['band'])

    for i, p in enumerate(corners + gables):
        _posthole(p, M, seed=i * 0.7)

    # padstones: a post set straight on the ground rots, so it stands on
    # stone. Two of them are still waiting beside their holes.
    for k, p in enumerate(corners[1:3]):
        q = p + FWD * 0.24 + SIDE * (0.10 if k else -0.12)
        ball('padstone', q + UPV * 0.045, 0.10, 0.085, 0.055, M['stone'],
             FWD, SIDE, seg=7, rings=4)

    # --- the material yard, on the camera side of the plan ------------------
    yard = FWD * (w * 0.46) - SIDE * (d * 0.06)

    rods = yard + SIDE * (d * 0.30) - FWD * (w * 0.10)
    for k in range(3):                            # hazel, lying, tied in twos
        c = rods + SIDE * (k * 0.115) + UPV * (0.075 + (k % 2) * 0.010)
        _bundle(c - FWD * 0.42, c + FWD * 0.42, 0.075, 7, M)

    # Reed is stood on end and leaned into a stook so the rain runs off it.
    # Upright bundles in a row read as a stack of boards from up here; leaned
    # into a cone they are unmistakably sheaves.
    reeds = yard - SIDE * (d * 0.34) + FWD * (w * 0.06)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        base = reeds + Vector((math.cos(a) * 0.20, math.sin(a) * 0.20, 0.0))
        head = reeds + Vector((math.cos(a) * 0.045, math.sin(a) * 0.045, 0.70))
        _bundle(base, head, 0.075, 6, M, bands=(0.30, 0.78))

    # the daub pit: clay, water and chopped straw trodden together by foot.
    pit = yard + FWD * (w * 0.16) + SIDE * (d * 0.02)
    # Near-black wet clay read as a drum standing in the yard; mud is only
    # a couple of shades darker than the soil around it, and at this size
    # that difference is the whole of what makes it a puddle and not an
    # object.
    cyl('daubpit', pit.x, pit.y, -0.045, 0.010, 0.32, M['soil'], seg=14)
    cyl('daubwet', pit.x, pit.y, 0.008, 0.020, 0.265, M['wet'], seg=14)
    for k in range(5):                            # dug clay waiting to go in
        a = k * 1.25
        q = pit + Vector((math.cos(a) * 0.40, math.sin(a) * 0.40, 0.05))
        ball('clay', q, 0.105, 0.085, 0.058, M['clay'], FWD, SIDE,
             seg=7, rings=4)

    # the maul, put down where the last post was driven. A site with no tool
    # on it is a pile of materials; one tool lying about says work stopped
    # here and will start again.
    ml = corners[0] + FWD * 0.26 - SIDE * 0.18
    seg('maulhaft', ml + UPV * 0.05, ml + FWD * 0.34 + SIDE * 0.10 + UPV * 0.10,
        0.020, 0.020, M['pole'])
    obox('maulhead', ml + UPV * 0.075, FWD * 0.075, SIDE * 0.062, UPV * 0.062,
         M['bark'])

    for k in range(4):                            # rods dropped on the plan,
        a = 0.7 + k * 1.9                         # so the plot is not bare
        q = Vector((cx, cy, 0.0)) + Vector((math.cos(a) * sx * 0.55,
                                            math.sin(a) * sy * 0.55, 0.022))
        ax = Vector((math.cos(a * 2.1), math.sin(a * 2.1), 0.0)).normalized()
        seg('looserod', q - ax * 0.30, q + ax * 0.30, 0.022, 0.020, M['rod'])

    # the woodcutter's own timber, which is what this hut is framed out of
    logs = -FWD * (w * 0.16) - SIDE * (d * 0.52)
    for col in (-1, 0, 1):
        c = logs + FWD * (col * 0.185) + UPV * 0.085
        tube('log', [c - SIDE * 0.34, c + SIDE * 0.34],
             [(0.080, 0.080), (0.080, 0.080)], M['bark'], UPV, seg=10,
             round0=False, round1=False)
        obox('logend', c + SIDE * 0.34, SIDE * 0.012, FWD * 0.078,
             UPV * 0.078, M['cut'])

    stake = corners[2]                            # the post the rammer drives
    return {'apex': wall + ridge + 0.02, 'wallTop': wall,
            'bw': w * 0.42, 'bd': d * 0.45,
            'cx': cx, 'cy': cy, 'sx': sx, 'sy': sy,
            'wall': wall, 'ridge': ridge,
            'corners': [(c.x, c.y) for c in corners],
            'gables': [(g.x, g.y) for g in gables],
            'stake': (stake.x, stake.y, 0.0),
            'rods': (rods.x, rods.y, 0.0),
            'wallface': (cx, cy - sy, 0.0)}


def ls_frame(spec, geo):
    """Stage two: the uprights are up, the plate is lashed on, weaving begun."""
    M = _mats()
    wall, ridge = geo['wall'], geo['ridge']
    cx, cy, sx, sy = geo['cx'], geo['cy'], geo['sx'], geo['sy']
    corners = [Vector((x, y, 0.0)) for x, y in geo['corners']]
    gables = [Vector((x, y, 0.0)) for x, y in geo['gables']]

    for p in corners:                             # the uprights, set in stone
        seg('upright', p - UPV * 0.06, p + UPV * wall, 0.048, 0.048, M['post'])
    for p in gables:                              # gable posts carry the ridge
        seg('gablepost', p - UPV * 0.06, p + UPV * (wall + ridge),
            0.046, 0.046, M['post'])

    ring = [corners[0], corners[1], corners[3], corners[2]]
    for i in range(4):                            # wall plate, lashed at the
        a = ring[i] + UPV * wall                  # corners, not jointed
        b = ring[(i + 1) % 4] + UPV * wall
        seg('plate', a, b, 0.040, 0.034, M['pole'])
    for p in corners:
        obox('lashing', p + UPV * (wall - 0.01), FWD * 0.058, SIDE * 0.058,
             UPV * 0.020, M['band'])

    # The camera sees the -Y and +X faces. The weave goes on the -Y wall, half
    # up, so the staves above it read as the work still to do.
    _wattle(Vector((cx - sx, cy - sy, 0.0)), Vector((cx + sx, cy - sy, 0.0)),
            0.02, wall, 0.55, M, staves=6, rows=6)
    # and one bay of the +X wall beside where the doorway will be
    _wattle(Vector((cx + sx, cy + sy * 0.15, 0.0)),
            Vector((cx + sx, cy + sy, 0.0)), 0.02, wall, 0.34, M,
            staves=3, rows=4)


def ls_roof(spec, geo):
    """Stage three: rafters, laths, and the eaves courses of thatch."""
    M = _mats()
    wall, ridge = geo['wall'], geo['ridge']
    cx, cy, sx, sy = geo['cx'], geo['cy'], geo['sx'], geo['sy']
    apex = wall + ridge

    seg('ridgepole', Vector((cx, cy - sy, apex)), Vector((cx, cy + sy, apex)),
        0.034, 0.034, M['post'])
    for k in range(4):                            # rafter pairs along the roof
        y = cy + (-0.78 + k * 0.52) * sy
        for s_ in (-1, 1):
            seg('rafter', Vector((cx + sx * s_, y, wall)),
                Vector((cx, y, apex)), 0.026, 0.026, M['pole'])
    for s_ in (-1, 1):                            # laths across the rafters
        for k in range(2):
            f = 0.34 + k * 0.34
            a = Vector((cx + sx * s_ * (1 - f), cy - sy, wall + ridge * f))
            b = Vector((cx + sx * s_ * (1 - f), cy + sy, wall + ridge * f))
            seg('lath', a, b, 0.016, 0.016, M['pole'])

    # Thatch is laid from the eaves up, so the finished part is the bottom
    # band and the rafters above it are still bare. One full course on the
    # camera-facing slope, half a course started on the far one.
    for s_, reach in ((1, 0.46), (-1, 0.26)):
        f = reach
        y0, y1 = cy - sy * 1.05, cy + sy * (1.05 if s_ > 0 else 0.20)
        a = Vector((cx + sx * s_, (y0 + y1) * 0.5, wall - 0.03))
        b = Vector((cx + sx * s_ * (1 - f), (y0 + y1) * 0.5, wall + ridge * f))
        mid = (a + b) * 0.5
        along = (b - a)
        obox('thatch', mid + UPV * 0.02, along * 0.5,
             Vector((0.0, (y1 - y0) * 0.5, 0.0)), UPV * 0.045, M['reed'])

    _ladder(Vector((cx + sx + 0.34, cy + sy * 0.55, 0.0)),
            Vector((cx + sx - 0.06, cy + sy * 0.55, wall + 0.16)), M)


# ---------------------------------------------------------------------------
# the people on it
# ---------------------------------------------------------------------------
# A maul on a post: short arc, both hands, and the weight stopped dead at the
# bottom. Unlike the quarry's pick this one is driving something in rather
# than breaking something up, so the recovery is slower than the strike.
MAUL_T = {
    'gf':   [(0.00, 0.30), (0.16, 0.20), (0.40, 0.17), (0.70, 0.29), (0.90, 0.31)],
    'gz':   [(0.00, 0.78), (0.16, 1.06), (0.40, 1.14), (0.70, 0.86), (0.90, 0.76)],
    'haft': [(0.00, -40.0), (0.16, 16.0), (0.40, 44.0), (0.70, -18.0), (0.90, -42.0)],
    'lean': [(0.00, 34.0), (0.16, 22.0), (0.40, 16.0), (0.70, 30.0), (0.90, 35.0)],
    'knee': [(0.00, 0.36), (0.16, 0.22), (0.40, 0.18), (0.70, 0.32), (0.90, 0.37)],
}


def ls_rammer(s, geo, t):
    """Driving an upright home with a maul, on the near corner of the plan."""
    p = Vector(geo['stake']) + FWD * 0.42 + SIDE * 0.06
    _worker(MAUL_T, t, (p.x, p.y, 0.0), -FWD, 'maul')


def ls_hauler(s, geo, t):
    """A bundle of hazel off the pile and over to the wall being woven.

    The load has to arrive somewhere or the walk is a treadmill, so the bundle
    is drawn in the hands on the way over and leaning on the wall afterwards.
    """
    M = _mats()
    a = Vector(geo['rods']) + FWD * 0.20
    face = Vector(geo['wallface'])
    b = face - FWD * 0.34
    hook = face - FWD * 0.12 + UPV * 0.30

    def draw(p, placed):
        if placed:
            _bundle(Vector((p.x, p.y, 0.02)),
                    Vector((p.x - 0.10, p.y + 0.06, 0.62)), 0.070, 6, M)
        else:
            _bundle(Vector((p.x, p.y - 0.30, p.z)),
                    Vector((p.x, p.y + 0.30, p.z)), 0.062, 6, M)

    _haul(t, a, b, hook, -FWD, draw, reach={'gf': 0.30, 'gz': 1.02, 'lean': 6.0})
