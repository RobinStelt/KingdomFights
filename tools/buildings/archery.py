import math
from mathutils import Euler, Vector
from .primitives import DOOR_ACROSS, DOOR_OUT, FWD, SIDE, UPV, _doorway, box, cyl, dome, obox, seg, wedge
from .materials import EXTRA, mat, tex_mat
from .figures import place_figure


def build_archery(spec):
    """A shooting yard, not a shed: the game calls it "archery" but what an
    English town actually built was the Butts -- turfed mounds set a furlong
    apart on common land, with a straw target on the near face of each and a
    paling fence to keep the mound from sagging (Wikipedia, "Archery butt";
    lordsandladies.org, "The Butts"). So there is almost no roof here: one
    open-fronted rack shed for the bows and spare arrows, a fenced lane, and
    the butts themselves -- everything else in the tile is trampled ground.
    """
    post = mat('ar_post', (0.36, 0.26, 0.17), 0.88)
    thatch = tex_mat('ar_thatch', 'thatch', (0.52, 0.42, 0.20))
    turf = mat('ar_turf', (0.34, 0.42, 0.20), 0.95)
    turf2 = mat('ar_turf2', (0.30, 0.37, 0.18), 0.95)
    straw = mat('ar_straw', (0.74, 0.62, 0.32), 0.9)
    ring = mat('ar_ring', (0.62, 0.20, 0.16), 0.7)
    bull = mat('ar_bull', (0.86, 0.78, 0.30), 0.6)
    wood = tex_mat('ar_wood', 'timber', (0.44, 0.30, 0.16))
    dark = mat('ar_dark', (0.08, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    box('ground', 0, 0, 0, 0.03, w, d, mat('ar_earth', EXTRA['earth'], 0.95))

    # --- the rack shed: open-fronted, tucked into the back-left corner -------
    sx, sy = w * 0.30, d * 0.30
    shed = -FWD * (w * 0.28) - SIDE * (d * 0.06)
    shz0, shz1 = 0.40, 0.74                        # low at the back, taller at
    box('shedback', shed.x - sx * 0.5, shed.y, 0.0, shz0, 0.05, sy, wood)
    for oy in (-1, 1):                             # the open front, so the sun
        box('shedside', shed.x, shed.y + oy * sy * 0.5, 0.0, shz1, sx, 0.05, wood)
    for ox in (-1, 1):
        box('shedpost', shed.x + ox * sx * 0.48, shed.y, 0.0, shz1, 0.05, 0.05, post)
    # wedge() slopes along its local Y; rotated a quarter turn that slope runs
    # along world X instead, which is the way this shed's roof actually falls
    # -- high over the back wall, low over the open front the camera looks into
    o = wedge('shedroof', 0, 0, shz0 + 0.02, shz1 + 0.10, sy * 1.10, sx * 1.20, thatch)
    o.rotation_euler = Euler((0, 0, math.radians(-90)))
    o.location = (shed.x, shed.y, 0.0)

    # bows racked upright inside, arrows bundled beside them -- weaponRack
    for k in range(5):
        p = shed + SIDE * (-0.5 + k * 0.25) * sy - FWD * (sx * 0.30)
        o = cyl('bowstave', p.x, p.y, 0.10, 0.66, 0.014, wood, seg=6)
        o.rotation_euler = Euler((math.radians(4 * (k - 2)), 0, 0))
    quiver = shed + SIDE * (sy * 0.36) + FWD * (sx * 0.10)
    cyl('quiver', quiver.x, quiver.y, 0.02, 0.34, 0.06, wood, seg=8)
    for k in range(6):
        a = k * 1.05
        seg('arrow', quiver + UPV * 0.30,
            quiver + UPV * 0.62 + Vector((math.cos(a) * 0.05, math.sin(a) * 0.05, 0)),
            0.006, 0.006, wood)

    # --- the lane and the butts -----------------------------------------------
    # two mounds, not one: the real Butts were paired so a company shot one way
    # and then the other rather than walking back every end
    for i, bx in enumerate((0.16, 0.46)):
        m = FWD * (w * bx) + SIDE * (d * 0.10)
        r = 0.30
        dome('mound', m.x, m.y, 0.0, r, turf if i == 0 else turf2, seg=14, rings=4)
        face = m + FWD * (r * 0.60)
        for k, (rr, col) in enumerate(((0.62, straw), (0.44, ring),
                                        (0.28, mat('ar_white', (0.86, 0.82, 0.72), 0.7)),
                                        (0.14, bull))):
            o = cyl('band', 0, 0, -0.006, 0.006, r * rr, col, seg=16)
            o.rotation_euler = Euler((0, math.radians(90), 0))
            o.location = (face.x + FWD.x * 0.010 * k, face.y + FWD.y * 0.010 * k,
                          r * 0.55)
        for s_ in (-1, 1):                       # paling to shore the turf
            p = m + SIDE * (r * 1.05 * s_)
            box('paling', p.x, p.y, 0.0, 0.30, 0.04, 0.14, wood)

    # a firing line: two marker posts the archer shoots from
    line = -FWD * (w * 0.30) + SIDE * (d * 0.10)
    for s_ in (-1, 1):
        p = line + SIDE * (0.20 * s_)
        box('marker', p.x, p.y, 0.0, 0.10, 0.05, 0.05, wood)

    return {'apex': shz1 + 0.10, 'wallTop': shz1, 'bw': sx, 'bd': sy,
            'shoot': (line.x, line.y, 0.0)}


def ar_archer(s, geo, t):
    """Nock, draw, loose -- the SHOOT table already used for the game's own
    archer unit, so the yard animates the same motion the soldier fights
    with rather than inventing a second one."""
    import blender_soldiers as bsold
    swing = bsold.SHOOT
    import blender_villager as bv
    pose = {k: bv._key(t, v) for k, v in swing.items()}
    place_figure(pose, geo['shoot'], FWD, age=3, tool='bow', hands=2)
