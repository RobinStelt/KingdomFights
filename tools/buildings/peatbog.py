import bpy
import math
import random
from mathutils import Vector, Euler
from .primitives import UPV, box, cyl, obox, seg
from .materials import mat, tex_mat
from .figures import _grip, place_figure


# ---------------------------------------------------------------------------
# the peat bog
# ---------------------------------------------------------------------------
def build_peatbog(spec):
    """A cut bank, sods spread flat to dry, and the footings they go up into.

    Peat is not dug out of a hole, it is cut back off a face. The bank stands
    at full height with one clean wall where the slane has been working, the
    cut floor beside it is a step down and holds black water, and the sods
    are thrown up onto the bank top to lie flat for a week. Only then are
    they set on end in "footings" -- a handful leaned together so the wind
    goes through them -- and only after that ricked. Those three stages side
    by side are what a turbary looks like; a heap of black bricks is not it.

    The slane has a wing set at a right angle to the blade, which is what
    cuts the sod free on two sides in a single push, and is the only thing
    that distinguishes it from a spade at this size.
    """
    # Peat is black. The first pass used values that read as peat on paper
    # and came back the colour of dry sand, because these textures lift a
    # base tone a long way: everything here is set far lower than it looks.
    peat = tex_mat('pb_peat', 'sooty', (0.15, 0.12, 0.09))
    peat2 = tex_mat('pb_peat2', 'sooty', (0.10, 0.08, 0.06))   # wet, just cut
    dry = tex_mat('pb_dry', 'sooty', (0.24, 0.19, 0.13))       # a week in wind
    heath = tex_mat('pb_heath', 'thatch', (0.27, 0.28, 0.16))  # the living top
    pole = tex_mat('pb_pole', 'timber', (0.50, 0.39, 0.24))
    water = mat('pb_water', (0.055, 0.055, 0.050), 0.10)       # bog water
    iron = mat('pb_iron', (0.42, 0.41, 0.40), 0.4)

    w, d = float(spec['w']), float(spec['h'])

    for o in list(bpy.data.objects):         # this bog lays its own ground
        if o.name.startswith('apron'):
            bpy.data.objects.remove(o, do_unlink=True)

    # --- the bank and the cut beside it -----------------------------------
    # The face runs across the view, not into it, so all of it is at one
    # distance from the camera and the cutter works in profile against it.
    G = w * 0.50
    FACE = 0.02                              # where the cut wall stands, in x
    box('bank', (FACE - G) * 0.5, 0.0, -0.36, 0.18, G - FACE, 2 * G, peat)
    box('bankcap', (FACE - G) * 0.5, 0.0, 0.16, 0.22, G - FACE, 2 * G, heath)
    box('cutfloor', (G + FACE) * 0.5, 0.0, -0.36, -0.12, G - FACE, 2 * G, dry)
    # The water is a pool at the foot of the face, not a coat of paint over
    # the whole cut: flooded corner to corner it read as a rectangle of void
    # cut out of the sprite.
    box('cutwater', FACE + (G - FACE) * 0.34, -0.10, -0.13, -0.105,
        (G - FACE) * 0.56, 2 * G * 0.62, water)
    box('cutwater', FACE + (G - FACE) * 0.62, 0.46, -0.13, -0.105,
        (G - FACE) * 0.34, 2 * G * 0.26, water)
    rc = random.Random(31)
    for k in range(7):                       # sods dropped on the cut floor
        obox('spoilsod', Vector((FACE + rc.uniform(0.12, G - FACE - 0.10),
                                 rc.uniform(-G * 0.9, G * 0.9), -0.10)),
             Vector((0.090, 0.0, 0.0)), Vector((0.0, 0.045, 0.0)),
             UPV * 0.024, peat)
    # the working face itself, wet and darker than the weathered bank top
    box('facewall', FACE - 0.03, 0.0, -0.12, 0.16, 0.06, 2 * G, peat2)
    for k in range(3):                       # the last three sods off it
        box('facestep', FACE - 0.12, -0.52 + k * 0.52, -0.02, 0.16,
            0.14, 0.34, peat2)

    # --- sods lying flat on the bank top ----------------------------------
    rnd = random.Random(55)
    for k in range(12):
        q = Vector((-G * 0.86 + (k % 3) * 0.28 + rnd.uniform(-0.04, 0.04),
                    -G * 0.62 + (k // 3) * 0.40 + rnd.uniform(-0.05, 0.05),
                    0.0))
        o = obox('sod', Vector((0.0, 0.0, 0.235)), Vector((0.110, 0.0, 0.0)),
                 Vector((0.0, 0.052, 0.0)), UPV * 0.028,
                 dry if k % 3 else peat)
        # rotation_euler turns an object about the world origin, so the sod is
        # built at (0,0), yawed there, and only then put where it belongs.
        o.rotation_euler = Euler((0, 0, rnd.uniform(-0.5, 0.5)))
        o.location = (q.x, q.y, 0.0)

    # --- the footings: sods set on end and leaned together ---------------
    # Thin and steep, or they are not footings: short and fat they came back
    # as four more sods lying flat, and the whole point of a footing is that
    # it stands up and the wind goes through it.
    for k in range(3):
        c = Vector((-G * 0.72 + k * 0.34, G * 0.60, 0.22))
        for j in range(4):
            a = 2 * math.pi * j / 4 + 0.5
            lean = Vector((math.cos(a), math.sin(a), 0.0))
            seg('footsod', c + lean * 0.075, c - lean * 0.020 + UPV * 0.34,
                0.036, 0.024, dry)

    # --- the rick: last year's turf, capped so the rain runs off ---------
    rkx, rky = -G * 0.56, -G * 0.66
    # Built in seven thin courses that barely draw in, so it reads as a
    # stack of sods with a cap on it. In four fat steps it was a ziggurat.
    for k in range(7):
        f = 1.0 - k * 0.035
        box('rick', rkx, rky, 0.20 + k * 0.062, 0.20 + (k + 1) * 0.062,
            0.50 * f, 0.34 * f, dry if k % 2 else peat)
    box('rickcap', rkx, rky, 0.62, 0.665, 0.44, 0.30, heath)

    # --- the creel of dried turf waiting to be carried off ---------------
    cr = Vector((-G * 0.20, -G * 0.66, 0.20))   # on the bank, not in the water
    cyl('creel', cr.x, cr.y, cr.z - 0.02, cr.z + 0.24, 0.17,
        tex_mat('pb_bast', 'thatch', (0.54, 0.46, 0.27)), seg=10, r_top=0.19)
    for k in range(4):
        obox('creelsod', Vector((cr.x + (k % 2) * 0.11 - 0.055,
                                 cr.y + (k // 2) * 0.09 - 0.045, cr.z + 0.25)),
             Vector((0.054, 0.0, 0.0)), Vector((0.0, 0.043, 0.0)),
             UPV * 0.024, dry)

    work = Vector((FACE + 0.40, -0.14, -0.12))
    return {'apex': 0.72, 'wallTop': 0.22, 'bw': w * 0.5, 'bd': d * 0.5,
            'work': (work.x, work.y, work.z), 'face': FACE}


# The slane goes into the face level, not down like a spade: the cutter
# pushes it in at knee height and swings the sod off sideways onto the bank.
SLANE_T = {
    'gf':   [(0.00, 0.30), (0.20, 0.54), (0.44, 0.50), (0.66, 0.30), (0.86, 0.26)],
    'gz':   [(0.00, 0.66), (0.20, 0.36), (0.44, 0.42), (0.66, 0.90), (0.86, 0.78)],
    'lean': [(0.00, 26.0), (0.20, 54.0), (0.44, 48.0), (0.66, 18.0), (0.86, 22.0)],
    'knee': [(0.00, 0.16), (0.20, 0.40), (0.44, 0.36), (0.66, 0.12), (0.86, 0.14)],
    'fa': [(0.0, -0.20)], 'fb': [(0.0, 0.18)],
}


def pb_cutter(spec, geo, t):
    """A sod off the face with the slane, and up onto the bank."""
    import blender_villager as bv
    pole = tex_mat('pb_pole', 'timber', (0.50, 0.39, 0.24))
    iron = mat('pb_iron', (0.42, 0.41, 0.40), 0.4)
    peat = tex_mat('pb_peat', 'sooty', (0.26, 0.20, 0.14))

    p = Vector(geo['work'])
    fw = Vector((-1.0, 0.0, 0.0))            # facing the bank, in profile
    side = Vector((0.0, 1.0, 0.0))
    pose = {k: bv._key(t, v) for k, v in SLANE_T.items()}
    place_figure(pose, (p.x, p.y, p.z), fw, age=2, tool=None, hands=2)
    g = _grip(pose, Vector((p.x, p.y, 0.0)), fw) + UPV * p.z
    tip = g + fw * 0.40 - UPV * 0.34
    seg('slanehaft', g, tip, 0.016, 0.014, pole)
    obox('slaneblade', tip, fw * 0.070, side * 0.042, UPV * 0.010, iron)
    # the wing at right angles to the blade: it is what makes a slane a slane
    obox('slanewing', tip + side * 0.042 + UPV * 0.032,
         fw * 0.065, side * 0.008, UPV * 0.038, iron)
    if 0.30 < t < 0.80:
        obox('cutsod', tip + UPV * 0.05, fw * 0.100, side * 0.052,
             UPV * 0.028, peat)


