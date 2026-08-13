import math
from mathutils import Vector, Euler
from .primitives import APO, FWD, OCT, SIDE, UPV, _doorway, _oct_pts, _yaw, cyl, dome, obox, seg
from .materials import MAT_COLOR, mat, tex_mat


# ---------------------------------------------------------------------------
# the mill -- hand-modelled, and the one building that moves
#
# Reference is the Dutch stage mill (a "Galerie-Hollaender"): an octagonal
# smock that tapers toward the top, standing on a stone base, ringed by a
# wooden gallery, under a reed-thatched cap shaped like an upturned boat. The
# sails are not solid panels but lattice frames -- stock, hemlath and sail bars
# -- with the cloth spread over the inner two thirds, canted about 12 degrees.
#
# It gets its own builder instead of a LOOK shape for two reasons: it is the
# one silhouette every player already knows, so a generic cone-on-cylinder
# reads as wrong; and the sails and the miller need anchor points -- windshaft
# axis, door, cart -- that the generic shapes cannot hand out.
# ---------------------------------------------------------------------------
def build_mill(spec):
    stone = tex_mat('mill_stone', 'stone', MAT_COLOR['stone'][0])
    stone2 = tex_mat('mill_stone2', 'stone', MAT_COLOR['stone'][1])
    boards = tex_mat('mill_boards', 'darkwood', (0.25, 0.21, 0.18))   # tarred, as they are
    timber = tex_mat('mill_timber', 'timber', (0.38, 0.26, 0.15))
    reed = tex_mat('mill_reed', 'thatch', (0.47, 0.36, 0.16))
    dark = mat('mill_dark', (0.08, 0.065, 0.05), 0.96)
    trim = tex_mat('mill_trim', 'plaster', (0.92, 0.90, 0.84))
    deckwood = tex_mat('mill_deck', 'darkwood', (0.45, 0.34, 0.22))
    iron = mat('mill_iron', (0.34, 0.33, 0.32), 0.55)

    # A mill is a tower, not a barn: the smock alone is twice as tall as the
    # base is wide, which is what makes the silhouette read from across the map.
    z_base, z_deck, z_smock = 0.94, 1.03, 2.62
    r_base, r_deck, r_s0, r_s1 = 0.84, 1.10, 0.78, 0.44

    # --- stone base ---------------------------------------------------------
    o = cyl('base', 0, 0, 0, z_base, r_base, stone, seg=8, r_top=r_base * 0.96)
    o.rotation_euler = Euler((0, 0, OCT))
    o = cyl('plinth', 0, 0, -0.01, 0.10, r_base * 1.06, stone2, seg=8)
    o.rotation_euler = Euler((0, 0, OCT))
    # the ground door, dead centre of the face that looks at the camera
    _doorway(FWD * (r_base * APO * 0.97) + UPV * 0.36, FWD, SIDE,
             0.20, 0.36, trim, dark, step=stone2)
    for k in range(5):                                     # a shallow arch over it
        a = math.pi * (k + 0.5) / 5.0
        obox('arch', FWD * (r_base * APO * 0.98) + SIDE * (math.cos(a) * 0.235)
             + UPV * (0.72 + math.sin(a) * 0.075),
             SIDE * 0.042, FWD * 0.035, UPV * 0.045, stone2)
    for yaw in (0, -90):                                   # the other two visible faces
        d = _yaw(yaw, 1.0)
        a = Vector((-d.y, d.x, 0.0))
        obox('win', d * (r_base * APO * 0.98) + UPV * 0.55, a * 0.12, d * 0.05, UPV * 0.12, dark)
        obox('winframe', d * (r_base * APO * 0.94) + UPV * 0.55, a * 0.15, d * 0.05, UPV * 0.15, trim)

    # --- gallery ------------------------------------------------------------
    o = cyl('deck', 0, 0, z_base, z_deck, r_deck, deckwood, seg=8)
    o.rotation_euler = Euler((0, 0, OCT))
    o = cyl('fascia', 0, 0, z_base - 0.05, z_deck, r_deck * 1.02, timber, seg=8)
    o.rotation_euler = Euler((0, 0, OCT))
    posts = _oct_pts(r_deck * 0.94, z_deck)
    for p in posts:                                        # brackets under the deck
        seg('bracket', Vector((p.x * 0.72, p.y * 0.72, z_base - 0.26)),
            Vector((p.x, p.y, z_base)), 0.030, 0.030, timber)
    for i, p in enumerate(posts):
        obox('post', p + UPV * 0.14, SIDE * 0.028, FWD * 0.028, UPV * 0.14, trim)
    for h in (0.10, 0.26):                                 # two rails all the way round
        pts = _oct_pts(r_deck * 0.94, z_deck + h)
        for i in range(8):
            seg('rail', pts[i], pts[(i + 1) % 8], 0.022, 0.016, trim)

    # --- outside stair up to the gallery, on the +X face --------------------
    foot, head = _yaw(0, 2.25, 0.0), _yaw(0, r_deck * 0.98, z_deck)
    for sy in (-1, 1):
        seg('stringer', foot + SIDE * 0 + Vector((0, sy * 0.22, 0.02)),
            head + Vector((0, sy * 0.22, -0.02)), 0.05, 0.035, timber)
    for k in range(7):
        u = (k + 0.5) / 7.0
        p = foot.lerp(head, u)
        obox('tread', p + UPV * 0.02, Vector((0.055, 0, 0)), Vector((0, 0.22, 0)), UPV * 0.018, deckwood)
    obox('handrail', (foot + head) * 0.5 + Vector((0, -0.24, 0.30)),
         (head - foot) * 0.5, Vector((0, 0.022, 0)), UPV * 0.018, timber)

    # --- the smock: eight tapering clapboard panels -------------------------
    o = cyl('smock', 0, 0, z_deck, z_smock, r_s0, boards, seg=8, r_top=r_s1)
    o.rotation_euler = Euler((0, 0, OCT))
    for i in range(8):                                     # corner posts catch the light
        a0 = OCT + i * math.pi / 4
        seg('corner', Vector((math.cos(a0) * r_s0, math.sin(a0) * r_s0, z_deck)),
            Vector((math.cos(a0) * r_s1, math.sin(a0) * r_s1, z_smock)), 0.030, 0.030, timber)
    for k in range(4):                                     # weatherboard courses
        u = (k + 1) / 5.0
        rr = r_s0 + (r_s1 - r_s0) * u
        o = cyl('course', 0, 0, 0, 0.016, rr * 1.015, timber, seg=8)
        o.rotation_euler = Euler((0, 0, OCT))
        o.location = (0, 0, z_deck + (z_smock - z_deck) * u)
    # the stage door, so the gallery reads as somewhere a miller walks
    rd = r_s0 + (r_s1 - r_s0) * 0.13
    _doorway(FWD * (rd * APO) + UPV * (z_deck + 0.30), FWD, SIDE, 0.17, 0.28, trim, dark)
    for yaw in (0, -90):
        d = _yaw(yaw, 1.0)
        a = Vector((-d.y, d.x, 0.0))
        obox('smockwin', d * (r_s0 * APO * 0.96) + UPV * (z_deck + 0.52),
             a * 0.13, d * 0.05, UPV * 0.13, trim)
        obox('smockglass', d * (r_s0 * APO * 1.00) + UPV * (z_deck + 0.52),
             a * 0.09, d * 0.04, UPV * 0.09, dark)

    # --- cap: an upturned boat in reed thatch -------------------------------
    cap = dome('cap', 0, 0, 0, 1.0, reed, seg=16, rings=6)
    cap.scale = (0.37, 0.56, 0.40)
    cap.rotation_euler = Euler((0, 0, math.radians(135)))   # long axis toward the camera
    cap.location = (0, 0, z_smock - 0.04)
    stern = dome('stern', 0, 0, 0, 1.0, reed, seg=14, rings=5)
    stern.scale = (0.33, 0.33, 0.34)                        # the boat's rounded tail
    stern.location = (-FWD.x * 0.22, -FWD.y * 0.22, z_smock - 0.05)
    o = cyl('curb', 0, 0, z_smock - 0.12, z_smock + 0.01, r_s1 * 1.16, timber, seg=8)
    o.rotation_euler = Euler((0, 0, OCT))
    z_cap = z_smock + 0.40
    obox('beak', FWD * 0.40 + UPV * (z_smock + 0.20), FWD * 0.14, SIDE * 0.13, UPV * 0.10, reed)
    seg('ridge', UPV * z_cap + FWD * 0.20, UPV * (z_cap - 0.03) - FWD * 0.28, 0.028, 0.026, timber)

    # --- tailpole and winch, the tackle that turns the cap into the wind ----
    tail_top = -FWD * 0.36 + UPV * (z_smock + 0.08)
    tail_foot = -FWD * 1.62 + UPV * (z_deck + 0.34)
    seg('tailpole', tail_top, tail_foot, 0.038, 0.038, timber)
    for sx in (-1, 1):
        seg('brace', tail_top + SIDE * 0.14 * sx, tail_foot + SIDE * 0.26 * sx, 0.020, 0.020, timber)
    o = cyl('winch', 0, 0, -0.09, 0.09, 0.11, timber, seg=10)
    o.rotation_euler = UPV.rotation_difference(SIDE).to_euler()
    o.location = (tail_foot.x, tail_foot.y, tail_foot.z)
    for k in range(6):                                      # the capstan's handspikes
        a = k * math.pi / 3
        seg('spike', tail_foot, tail_foot + (UPV * math.sin(a) + FWD * math.cos(a)) * 0.20,
            0.014, 0.014, timber)

    # --- the windshaft the sails hang on ------------------------------------
    tilt = math.radians(8)                                  # outer end raised, as built
    axis = (FWD * math.cos(tilt) + UPV * math.sin(tilt)).normalized()
    hub = axis * 0.60 + UPV * (z_smock + 0.14)
    seg('windshaft', hub - axis * 0.85, hub + axis * 0.06, 0.055, 0.055, iron)
    o = cyl('poll', 0, 0, -0.09, 0.09, 0.13, iron, seg=10)
    o.rotation_euler = UPV.rotation_difference(axis).to_euler()
    o.location = hub

    # --- what stands about a working mill -----------------------------------
    load = FWD * 1.10 + SIDE * -0.84                        # sacks and cart, left of the door
    mill_cart(load + SIDE * -0.52 + FWD * -0.10, timber)
    sackcloth = tex_mat('mill_sack', 'thatch', (0.78, 0.68, 0.47))
    twine = mat('mill_twine', (0.42, 0.34, 0.20), 0.9)
    for dx, dy, dz in ((0, 0, 0), (0.26, 0.12, 0), (0.13, -0.18, 0), (0.13, -0.02, 0.24)):
        x, y = load.x + dx, load.y + dy
        cyl('sackbelly', x, y, dz, dz + 0.19, 0.135, sackcloth, seg=10, r_top=0.120)
        cyl('sackneck', x, y, dz + 0.19, dz + 0.24, 0.115, sackcloth, seg=10, r_top=0.055)
        cyl('sacktie', x, y, dz + 0.215, dz + 0.235, 0.070, twine, seg=8)
    ms = FWD * 1.22 + SIDE * 0.62                           # a spare millstone on edge
    o = cyl('millstone', 0, 0, -0.05, 0.05, 0.28, stone2, seg=14)
    o.rotation_euler = Euler((math.radians(78), 0, math.radians(-45)))
    o.location = (ms.x, ms.y, 0.27)
    obox('eye', ms + UPV * 0.27, FWD * 0.06, SIDE * 0.07, UPV * 0.07, dark)

    return {
        'apex': hub.z + 1.22,          # the pennant belongs above the sails
        'wallTop': z_smock, 'bw': r_base * 2, 'bd': r_base * 2,
        'hub': hub, 'axis': axis, 'sailR': 1.18,
        'door': FWD * 1.26, 'load': load + SIDE * 0.10,
    }


def mill_cart(pos, m):
    LEN, CROSS = SIDE, FWD          # broadside to the camera
    iron = mat('cart_iron', (0.30, 0.29, 0.28), 0.6)
    obox('cartbed', pos + UPV * 0.27, LEN * 0.34, CROSS * 0.19, UPV * 0.030, m)
    for sx in (-1, 1):                                      # side boards and tailgate
        obox('cartside', pos + UPV * 0.36 + CROSS * 0.18 * sx, LEN * 0.34, CROSS * 0.020, UPV * 0.085, m)
    obox('cartgate', pos + UPV * 0.36 - LEN * 0.33, LEN * 0.020, CROSS * 0.18, UPV * 0.085, m)
    for sx in (-1, 1):
        c = pos + LEN * 0.23 * sx + UPV * 0.17
        o = cyl('cartwheel', 0, 0, -0.022, 0.022, 0.17, m, seg=14)
        o.rotation_euler = UPV.rotation_difference(LEN).to_euler()
        o.location = (c.x, c.y, c.z)
        o = cyl('cartrim', 0, 0, -0.024, 0.024, 0.175, iron, seg=14, r_top=0.175)
        o.rotation_euler = UPV.rotation_difference(LEN).to_euler()
        o.location = (c.x, c.y, c.z)
        for k in range(6):                                  # spokes, so it turns in the eye
            a = k * math.pi / 3
            seg('spoke', c, c + (UPV * math.sin(a) + CROSS * math.cos(a)) * 0.16, 0.016, 0.016, m)
    seg('cartshaft', pos + LEN * 0.32 + UPV * 0.25, pos + LEN * 0.82 + UPV * 0.13, 0.024, 0.024, m)
    seg('cartprop', pos + LEN * 0.76 + UPV * 0.15, pos + LEN * 0.72, 0.020, 0.020, m)


# --- the two animated layers ------------------------------------------------
def mill_sails(spec, geo, t):
    """One turn of the sail cross. The cross is 4-fold symmetric, so the frames
    only have to cover 90 degrees for the loop to be seamless."""
    hub, axis, R = geo['hub'], geo['axis'], geo['sailR']
    sx = SIDE                                   # in-plane, across the view
    sy = axis.cross(sx).normalized()            # in-plane, up
    stock = tex_mat('sail_stock', 'timber', (0.36, 0.25, 0.14))
    lath = tex_mat('sail_lath', 'timber', (0.48, 0.36, 0.21))
    cloth = tex_mat('sail_cloth', 'plaster', (0.86, 0.83, 0.74))
    cant = math.radians(12)                     # the weather, the twist that catches wind

    a0 = t * math.pi / 2
    for i in range(4):
        a = a0 + i * math.pi / 2
        d = sx * math.sin(a) + sy * math.cos(a)          # along the blade
        p = sx * math.cos(a) - sy * math.sin(a)          # across it, trailing side
        n = (axis * math.cos(cant) + p * math.sin(cant)).normalized()
        pc = p * math.cos(cant) - axis * math.sin(cant)
        seg('stock', hub + d * 0.10, hub + d * R, 0.030, 0.038, stock)
        seg('hemlath', hub + d * (R * 0.24) + p * 0.21, hub + d * R + p * 0.15, 0.016, 0.020, lath)
        for k in range(8):                               # the sail bars
            u = 0.20 + k * 0.105
            w = 0.21 * (1.0 - 0.28 * k / 7.0)
            seg('bar', hub + d * (R * u) - p * 0.05, hub + d * (R * u) + p * w, 0.014, 0.012, lath)
        # cloth over the inner two thirds, leaving the lattice bare at the tip
        c0, c1 = 0.22, 0.74
        obox('cloth', hub + d * (R * (c0 + c1) * 0.5) + pc * 0.085,
             d * (R * (c1 - c0) * 0.5), pc * 0.082, n * 0.010, cloth)


def _figure(pos, face, lean, swing, carry, mats):
    """A miller: hips, torso, head and four limbs, posed from two numbers.

    Everything is scaled off K so the figure can be sized against the mill in
    one place -- at 30 px on screen the difference between "person" and "smudge"
    is a few percent of height.
    """
    K = 1.18
    skin, shirt, trous, hat, sack = mats
    wd = Vector((face.x, face.y, 0.0)).normalized()
    sd = Vector((-wd.y, wd.x, 0.0))
    hip = pos + UPV * (0.20 * K)
    ax = (UPV * math.cos(lean) + wd * math.sin(lean)).normalized()
    sho = hip + ax * (0.17 * K)
    for sgn in (1, -1):
        foot = pos + wd * (swing * sgn) + UPV * 0.015
        knee = (hip + foot) * 0.5 + wd * (swing * sgn * 0.35) + UPV * 0.01
        seg('thigh', hip + sd * (0.045 * K) * sgn, knee, 0.034 * K, 0.034 * K, trous)
        seg('shin', knee, foot, 0.029 * K, 0.029 * K, trous)
        obox('shoe', foot + wd * 0.03, wd * (0.058 * K), sd * (0.033 * K), UPV * (0.019 * K), hat)
    seg('torso', hip, sho, 0.078 * K, 0.058 * K, shirt)
    obox('apron', hip + wd * (0.048 * K) + ax * (0.05 * K),
         wd * 0.02, sd * (0.072 * K), ax * (0.078 * K), sack)
    head = sho + ax * (0.058 * K)
    o = cyl('head', 0, 0, -0.036 * K, 0.036 * K, 0.054 * K, skin, seg=8)
    o.location = (head.x, head.y, head.z + 0.02)
    obox('brim', head + UPV * (0.058 * K), wd * (0.090 * K), sd * (0.090 * K), UPV * (0.011 * K), hat)
    o = cyl('crown', 0, 0, 0, 0.052 * K, 0.050 * K, hat, seg=8)
    o.location = (head.x, head.y, head.z + 0.062 * K)
    if carry:
        hand = sho + sd * (0.10 * K) + ax * (0.04 * K)
        seg('arm', sho + sd * (0.075 * K), hand, 0.027 * K, 0.027 * K, shirt)
        seg('arm2', sho - sd * (0.075 * K),
            sho - sd * (0.05 * K) - UPV * (0.16 * K) + wd * 0.03, 0.027 * K, 0.027 * K, shirt)
        o = cyl('load', 0, 0, -0.095 * K, 0.095 * K, 0.082 * K, sack, seg=8, r_top=0.058 * K)
        o.rotation_euler = UPV.rotation_difference((sd * 1.6 + UPV * 0.5).normalized()).to_euler()
        o.location = (sho.x + sd.x * 0.155 * K - wd.x * 0.02,
                      sho.y + sd.y * 0.155 * K - wd.y * 0.02, sho.z + 0.030 * K)
    else:
        for sgn in (1, -1):
            hand = sho + sd * (0.085 * K) * sgn - UPV * (0.17 * K) - wd * (swing * 0.6 * sgn)
            seg('arm', sho + sd * (0.075 * K) * sgn, hand, 0.027 * K, 0.027 * K, shirt)


def mill_miller(spec, geo, t):
    """A miller hauling sacks from the cart to the door and walking back."""
    mats = (mat('mi_skin', (0.78, 0.58, 0.42), 0.85),
            tex_mat('mi_shirt', 'plaster', (0.30, 0.36, 0.46)),   # dark blue smock
            tex_mat('mi_trous', 'timber', (0.30, 0.24, 0.17)),
            mat('mi_hat', (0.72, 0.60, 0.30), 0.9),               # straw hat
            tex_mat('mi_apron', 'thatch', (0.80, 0.72, 0.54)))    # flour-dusted
    a, b = geo['load'], geo['door']
    steps = 3.0

    if t < 0.10:                                   # stoop over the cart, shoulder a sack
        u = t / 0.10
        _figure(a, (b - a), math.radians(58 - 40 * u), 0.02, u > 0.55, mats)
    elif t < 0.44:                                 # carry it across
        u = (t - 0.10) / 0.34
        p = a.lerp(b, u)
        _figure(p, (b - a), math.radians(14), math.sin(u * steps * 2 * math.pi) * 0.09, True, mats)
    elif t < 0.58:                                 # set it down at the door
        u = (t - 0.44) / 0.14
        _figure(b, (b - a), math.radians(10 + 52 * math.sin(u * math.pi)), 0.02,
                u < 0.5, mats)
    elif t < 0.92:                                 # and go back for the next one
        u = (t - 0.58) / 0.34
        p = b.lerp(a, u)
        _figure(p, (a - b), math.radians(6), math.sin(u * steps * 2 * math.pi) * 0.09, False, mats)
    else:
        u = (t - 0.92) / 0.08
        _figure(a, (b - a), math.radians(6 + 40 * u), 0.02, False, mats)


