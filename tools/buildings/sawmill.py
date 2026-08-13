import math
from mathutils import Vector, Euler
from .primitives import FWD, SIDE, UPV, _doorway, box, cyl, dome, gable, obox, seg
from .materials import mat, tex_mat
from .figures import _haul


# ---------------------------------------------------------------------------
# hand-built batch 4 -- the works: sawmill, charcoal hearth, clay pit, pottery
#
# Four yards rather than four houses, and in each case what was looked up
# turned out to be the thing worth modelling:
#
#   sawmill    the whole point is the linkage. A waterwheel turns, a crank on
#              its shaft drives a connecting rod, and the rod pushes a saw in
#              a rectangular frame up and down while the log creeps into it.
#              That conversion of turning into stroking is the invention, and
#              it is drawn as a mechanism you can follow with your eye.
#   charcoal   not a kiln. Billets stood on end around a chimney of three
#              stakes, heaped into a dome, covered with leaves and then sealed
#              airtight under damp earth. It smoulders for ten to fourteen
#              days and must never catch light; the collier reads the smoke
#              and sleeps beside it, which is why there is a hut.
#   claypit    the clay is not carried off as it is dug. It is spread out
#              beside the pit in low banks and left to the frost to break up,
#              then trodden in a water-filled puddling hole. Pit, bank and
#              hole are three separate things and the yard needs all three.
#   pottery    an updraught kiln is two chambers, one over the other, split by
#              a perforated floor. The fire is below, the pots above, and it
#              is stoked down a sunken trench into a mouth at the foot -- in
#              plan a keyhole, which is exactly how they come out of the
#              ground.
# ---------------------------------------------------------------------------
# the sawmill
# ---------------------------------------------------------------------------
def build_sawmill(spec):
    """An overshot wheel, a crank, a connecting rod and a frame saw.

    The works stand in the open. Inside the mill house, which is where they
    belong, they would be invisible: at sixty degrees of elevation you see
    about a tenth of a tile in under an eave, so anything worth watching has
    to be outside the roof or it is not there at all. The same reason put the
    bakery's oven in its yard.
    """
    # frame, poles and sawn boards were all one tan in the first pass and the
    # whole works read as a single brown mass at sprite size; the load-bearing
    # oak is pushed dark so the frame carries the silhouette against the pale
    # fresh-sawn timber
    oak = tex_mat('sm_oak', 'darkwood', (0.23, 0.17, 0.11))
    pole = tex_mat('sm_pole', 'timber', (0.44, 0.34, 0.20))
    board = tex_mat('sm_board', 'timber', (0.66, 0.54, 0.34))
    shingle = tex_mat('sm_shingle', 'shingle', (0.31, 0.21, 0.13))
    bark = tex_mat('sm_bark', 'darkwood', (0.30, 0.24, 0.16))
    stone = tex_mat('sm_stone', 'stone', (0.56, 0.54, 0.48))
    sawdust = tex_mat('sm_dust', 'thatch', (0.78, 0.70, 0.46))
    water = mat('sm_water', (0.24, 0.38, 0.46), 0.18)
    iron = mat('sm_iron', (0.36, 0.35, 0.34), 0.45)
    dark = mat('sm_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])

    # --- the mill house, back left: the store and the sawyer's shelter -----
    hx, hy, hs = -0.92, 0.78, 0.90
    box('housewall', hx, hy, 0.0, 0.88, hs, hs, board)
    box('housesill', hx, hy, -0.02, 0.10, hs * 1.10, hs * 1.10, stone)
    gable('houseroof', hx, hy, 0.88, 0.88, hs * 1.22, hs * 1.16, 0.34, shingle)
    _doorway(Vector((hx + hs * 0.5, hy - 0.14, 0.26)), Vector((1.0, 0.0, 0.0)),
             Vector((0.0, 1.0, 0.0)), 0.13, 0.26, oak, dark)

    # --- the race, the wheel, and the launder that feeds it ----------------
    # pushed clear of the saw frame: at -0.72 the wheel and the sash landed on
    # the same screen column and the linkage between them stopped reading
    WX, WY = 0.30, -0.92                       # the wheel's plane and centre
    # A wheel of R 0.52 tile is 1.5 m across on screen and it crowded straight
    # over the saw sash. Overshot wheels of the period were narrow and no
    # taller than the fall of water feeding them, so it comes down to the
    # height of the launder and stays out of the frame's middle.
    R_W, Z_W = 0.40, 0.50
    box('race', WX, WY, -0.26, 0.04, 1.90, 0.44, water)
    for s_ in (-1, 1):                         # the race is stone-lined
        box('racewall', WX, WY + 0.30 * s_, -0.26, 0.10, 1.94, 0.16, stone)
    o = cyl('wheelhub', 0, 0, -0.44, 0.42, 0.070, oak, seg=10)
    o.rotation_euler = Euler((math.radians(90), 0, 0))
    o.location = (WX, WY, Z_W)
    for s_ in (-1, 1):                         # bearing blocks either side
        obox('bearing', Vector((WX, WY + 0.30 * s_, Z_W)),
             Vector((0.09, 0.0, 0.0)), Vector((0.0, 0.06, 0.0)),
             UPV * 0.09, oak)
    seg('shaft', Vector((WX, WY + 0.30, Z_W)), Vector((WX, WY + 0.96, Z_W)),
        0.045, 0.045, oak)

    # the launder: a wooden trough on trestles, pouring on the wheel's crown
    LZ = Z_W + R_W + 0.10
    for s_ in (-1, 1):
        obox('launderside', Vector((-0.62, WY + 0.10 * s_, LZ)),
             Vector((0.92, 0.0, 0.0)), Vector((0.0, 0.018, 0.0)),
             UPV * 0.070, board)
    obox('launderfloor', Vector((-0.62, WY, LZ - 0.06)), Vector((0.92, 0.0, 0.0)),
         Vector((0.0, 0.10, 0.0)), UPV * 0.014, board)
    obox('launderwater', Vector((-0.62, WY, LZ - 0.03)), Vector((0.90, 0.0, 0.0)),
         Vector((0.0, 0.085, 0.0)), UPV * 0.012, water)
    for x in (-1.34, -0.30):                   # trestles under it
        for s_ in (-1, 1):
            seg('laundertrestle', Vector((x, WY + 0.13 * s_, 0.0)),
                Vector((x, WY + 0.05 * s_, LZ - 0.07)), 0.026, 0.026, pole)
    obox('chute', Vector((0.10, WY, LZ - 0.10)), Vector((0.16, 0.0, 0.0)),
         Vector((0.0, 0.085, 0.0)), UPV * 0.012, water)

    # --- the saw housing: two pairs of guide posts and a head beam ---------
    SX, SY = 0.30, 0.16                        # blade plane x, log centre y
    for ox in (-0.24, 0.24):
        for oy in (-0.26, 0.26):
            seg('guidepost', Vector((SX + ox, SY + oy, 0.0)),
                Vector((SX + ox, SY + oy, 1.34)), 0.045, 0.045, oak)
    for oy in (-0.26, 0.26):
        obox('headbeam', Vector((SX, SY + oy, 1.36)), Vector((0.32, 0.0, 0.0)),
             Vector((0.0, 0.05, 0.0)), UPV * 0.045, oak)
    obox('crossbeam', Vector((SX, SY, 1.40)), Vector((0.05, 0.0, 0.0)),
         Vector((0.0, 0.34, 0.0)), UPV * 0.040, oak)

    # --- the log on its carriage, half sawn through ------------------------
    L0, L1 = -1.24, 0.62
    o = cyl('log', 0, 0, L0, L1, 0.165, bark, seg=12)
    o.rotation_euler = Euler((0, math.radians(90), 0))
    o.location = (0, SY, 0.50)
    obox('kerf', Vector((SX - 0.34, SY, 0.58)), Vector((0.34, 0.0, 0.0)),
         Vector((0.0, 0.012, 0.0)), UPV * 0.14, sawdust)
    for k in range(4):                         # the carriage: rollers on rails
        x = L0 + 0.22 + k * 0.44
        o = cyl('roller', 0, 0, -0.15, 0.15, 0.055, oak, seg=8)
        o.rotation_euler = Euler((math.radians(90), 0, 0))
        o.location = (x, SY, 0.30)
    for s_ in (-1, 1):
        obox('rail', Vector((-0.30, SY + 0.20 * s_, 0.24)),
             Vector((1.10, 0.0, 0.0)), Vector((0.0, 0.035, 0.0)),
             UPV * 0.035, oak)
        for k in range(3):
            seg('railpost', Vector((-1.20 + k * 0.90, SY + 0.20 * s_, 0.0)),
                Vector((-1.20 + k * 0.90, SY + 0.20 * s_, 0.24)),
                0.035, 0.035, pole)
    # the ratchet lever that walks the carriage forward a notch each stroke
    seg('feedlever', Vector((SX - 0.62, SY - 0.34, 0.26)),
        Vector((SX - 0.30, SY - 0.30, 0.62)), 0.026, 0.022, oak)
    for k in range(7):
        obox('ratchet', Vector((-0.90 + k * 0.16, SY - 0.22, 0.28)),
             Vector((0.030, 0.0, 0.0)), Vector((0.0, 0.022, 0.0)),
             UPV * 0.030, iron)

    # --- the yard ----------------------------------------------------------
    for k in range(3):                         # logs waiting, on skids
        p = Vector((-1.05 + (k % 2) * 0.30, 1.12 - (k // 2) * 0.0,
                    0.16 + (k // 2) * 0.28))
        o = cyl('waitlog', 0, 0, -0.52, 0.52, 0.155, bark, seg=10)
        o.rotation_euler = Euler((math.radians(90), 0, math.radians(90)))
        o.location = (p.x + 0.35, p.y, p.z)
    stack = Vector((1.02, 0.62, 0.0))
    for k in range(6):                         # the sawn boards, stickered
        obox('plank', stack + UPV * (0.04 + k * 0.048) + FWD * (0.02 * (k % 2)),
             FWD * 0.30, SIDE * 0.17, UPV * 0.019,
             board if k % 2 else pole)
    for k in range(3):
        obox('sticker', stack + SIDE * (-0.13 + k * 0.13) + UPV * 0.15,
             FWD * 0.32, SIDE * 0.018, UPV * 0.016, pole)
    heap = Vector((SX + 0.02, SY - 0.52, 0.0))
    dome('sawdust', heap.x, heap.y, 0.0, 0.26, sawdust, seg=10, rings=3)

    stand = Vector((SX - 0.10, SY - 0.86, 0.0))
    work = stack + FWD * 0.44 - SIDE * 0.16
    hook = stack + UPV * 0.36
    return {'apex': 1.44, 'wallTop': 1.34, 'bw': w * 0.42, 'bd': d * 0.42,
            'wheel': (WX, WY, Z_W), 'wheelR': R_W, 'saw': (SX, SY),
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def sm_gear(spec, geo, t):
    """One turn of the wheel, and the one stroke of the saw it makes.

    The crank cannot exploit the wheel's symmetry the way the mill's sails
    can: eight buckets look the same every eighth of a turn, but the saw is
    only back where it started after a whole one.
    """
    oak = tex_mat('sm_oak', 'darkwood', (0.34, 0.25, 0.16))
    board = tex_mat('sm_board', 'timber', (0.56, 0.44, 0.27))
    iron = mat('sm_iron', (0.36, 0.35, 0.34), 0.45)
    steel = mat('sm_steel', (0.62, 0.64, 0.66), 0.30)
    water = mat('sm_water', (0.24, 0.38, 0.46), 0.18)

    wx, wy, wz = geo['wheel']
    R = geo['wheelR']
    sx, sy = geo['saw']
    a0 = t * 2 * math.pi
    hub = Vector((wx, wy, wz))

    # the wheel: two rims, spokes, and buckets between them
    for s_ in (-1, 1):
        for k in range(16):
            b0 = a0 + 2 * math.pi * k / 16
            b1 = a0 + 2 * math.pi * (k + 1) / 16
            seg('rim', hub + Vector((math.cos(b0) * R, 0.19 * s_,
                                     math.sin(b0) * R)),
                hub + Vector((math.cos(b1) * R, 0.19 * s_, math.sin(b1) * R)),
                0.030, 0.028, oak)
    for k in range(8):
        b = a0 + 2 * math.pi * k / 8
        rad = Vector((math.cos(b), 0.0, math.sin(b)))
        seg('spoke', hub, hub + rad * R, 0.026, 0.026, oak)
        # the bucket: a floor and a back board, so it holds water on one side
        obox('bucketfloor', hub + rad * (R * 0.88),
             rad * 0.12, Vector((0.0, 0.19, 0.0)),
             Vector((-rad.z, 0.0, rad.x)) * 0.012, board)
        obox('bucketback', hub + rad * (R * 0.80)
             + Vector((-rad.z, 0.0, rad.x)) * 0.09,
             rad * 0.012, Vector((0.0, 0.19, 0.0)),
             Vector((-rad.z, 0.0, rad.x)) * 0.09, board)
        if math.sin(b) < -0.2 and math.cos(b) > -0.4:       # shedding water
            obox('spill', hub + rad * (R * 0.94) + UPV * 0.02,
                 rad * 0.05, Vector((0.0, 0.22, 0.0)), UPV * 0.05, water)

    # the crank on the inboard end of the shaft, and the connecting rod
    pin = Vector((wx + math.cos(a0) * 0.13, wy + 0.92,
                  wz + math.sin(a0) * 0.13))
    obox('crankweb', Vector((wx, wy + 0.92, wz)) + (pin - Vector((wx, wy + 0.92, wz))) * 0.5,
         Vector((0.0, 0.030, 0.0)), (pin - Vector((wx, wy + 0.92, wz))).normalized() * 0.11,
         Vector((-math.sin(a0), 0.0, math.cos(a0))) * 0.045, iron)
    o = cyl('crankpin', 0, 0, -0.05, 0.05, 0.030, iron, seg=8)
    o.rotation_euler = Euler((math.radians(90), 0, 0))
    o.location = (pin.x, pin.y - 0.05, pin.z)

    # the sash: it rides the pin, so its height is the crank's height
    z_bot = 0.19 + math.sin(a0) * 0.13
    seg('pitman', pin, Vector((sx, sy, z_bot)), 0.026, 0.024, oak)
    for oy in (-0.26, 0.26):
        seg('stile', Vector((sx, sy + oy, z_bot)),
            Vector((sx, sy + oy, z_bot + 0.94)), 0.038, 0.034, oak)
    for dz in (0.0, 0.94):
        obox('sashrail', Vector((sx, sy, z_bot + dz)), Vector((0.05, 0.0, 0.0)),
             Vector((0.0, 0.19, 0.0)), UPV * 0.038, oak)
    obox('blade', Vector((sx, sy, z_bot + 0.47)), Vector((0.055, 0.0, 0.0)),
         Vector((0.0, 0.004, 0.0)), UPV * 0.44, steel)
    for k in range(9):                                     # the teeth
        obox('tooth', Vector((sx - 0.055, sy, z_bot + 0.08 + k * 0.10)),
             Vector((0.020, 0.0, 0.0)), Vector((0.0, 0.006, 0.0)),
             UPV * 0.018, steel)


def sm_sawyer(spec, geo, t):
    """A fresh board off the saw and onto the stack."""
    board = tex_mat('sm_board', 'timber', (0.56, 0.44, 0.27))

    def draw(p, laid):
        c = p if not laid else p + UPV * 0.05
        # a sawn board, not a door: half-extents, so 0.40 was 0.80 tile of
        # plank across a figure 0.5 tile wide
        obox('newplank', c, FWD * 0.24, SIDE * 0.055, UPV * 0.014, board)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          -SIDE, draw, age=3, reach={'gf': 0.40, 'gz': 0.78, 'lean': 30.0})


