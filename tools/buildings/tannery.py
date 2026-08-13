import bpy
import math
import random
from mathutils import Vector, Euler
from .primitives import UPV, box, cyl, dome, obox, seg
from .materials import mat, tex_mat
from .figures import _haul


# ---------------------------------------------------------------------------
# the tannery
# ---------------------------------------------------------------------------
def build_tannery(spec):
    """A graded row of pits, the beam the hides are scraped on, and the bark.

    The one detail that decided the whole layout: tanning is not a bath, it
    is a ladder of them. A hide goes first into lime to loosen the hair, then
    through pit after pit of oak-bark liquor, each stronger than the last,
    over a year or more. So the yard is a block of small pits running from
    milky white at the lime end to almost black at the strong end -- not one
    big vat, which is what every picture of a tannery seems to show.

    They are sunk together in a single cut with oak partitions between them.
    Eight separate holes would each need their own hole in the ground, and
    the ground here has to be cut open once and once only: the renderer lays
    a trodden apron over the whole footprint before this function runs, and
    nothing can be dug through a lid that is already down.
    """
    lime = mat('ta_lime', (0.78, 0.78, 0.72), 0.35)
    # The last pit is nearly black. Graded gently the row read as four
    # shades of the same brown and the ladder -- which is the whole idea --
    # did not come across at all.
    liquor = [mat('ta_liq%d' % k, (0.34 - k * 0.125, 0.25 - k * 0.095,
                                   0.16 - k * 0.062), 0.25) for k in range(3)]
    oak = tex_mat('ta_oak', 'darkwood', (0.24, 0.18, 0.12))
    plank = tex_mat('ta_plank', 'timber', (0.50, 0.39, 0.24))
    pole = tex_mat('ta_pole', 'timber', (0.56, 0.45, 0.28))
    bark = tex_mat('ta_bark', 'darkwood', (0.40, 0.30, 0.18))
    grind = tex_mat('ta_grind', 'thatch', (0.54, 0.40, 0.23))   # ground bark
    hide = tex_mat('ta_hide', 'plaster', (0.74, 0.66, 0.50))
    hide2 = tex_mat('ta_hide2', 'plaster', (0.58, 0.46, 0.32))
    turf = tex_mat('ta_turf', 'sooty', (0.36, 0.31, 0.20))
    stone = tex_mat('ta_stone', 'stone', (0.54, 0.52, 0.46))
    steel = mat('ta_steel', (0.60, 0.62, 0.64), 0.30)
    bone = mat('ta_bone', (0.76, 0.72, 0.60), 0.7)
    dark = mat('ta_dark', (0.06, 0.055, 0.05), 0.97)

    w, d = float(spec['w']), float(spec['h'])

    for o in list(bpy.data.objects):         # see the docstring
        if o.name.startswith('apron'):
            bpy.data.objects.remove(o, do_unlink=True)

    # --- the ground, with one rectangular cut for the whole pit block ------
    PX0, PX1, PY0, PY1 = -0.34, 0.94, -1.06, 0.18
    G = w * 0.49
    for cx_, cy_, sx_, sy_ in (
            (0.0, (-G + PY0) * 0.5, 2 * G, PY0 + G),
            (0.0, (PY1 + G) * 0.5, 2 * G, G - PY1),
            ((-G + PX0) * 0.5, (PY0 + PY1) * 0.5, PX0 + G, PY1 - PY0),
            ((PX1 + G) * 0.5, (PY0 + PY1) * 0.5, G - PX1, PY1 - PY0)):
        box('ground', cx_, cy_, -0.20, 0.02, sx_, sy_, turf)
    box('pitfloor', (PX0 + PX1) * 0.5, (PY0 + PY1) * 0.5, -0.20, -0.16,
        PX1 - PX0, PY1 - PY0, oak)
    # The two inner faces the camera can look down get a band of shadow: at
    # sixty degrees of elevation depth reads as tone, not as outline.
    box('pitshade', PX0 + 0.03, (PY0 + PY1) * 0.5, -0.16, 0.02,
        0.06, PY1 - PY0, dark)
    box('pitshade', (PX0 + PX1) * 0.5, PY1 - 0.03, -0.16, 0.02,
        PX1 - PX0, 0.06, dark)

    # --- the pits: two rows of four, lime first and the liquor darkening --
    NX, NY = 4, 2
    cw, cd = (PX1 - PX0) / NX, (PY1 - PY0) / NY
    for j in range(NY):
        for i in range(NX):
            cx_, cy_ = PX0 + (i + 0.5) * cw, PY0 + (j + 0.5) * cd
            n = i + j * NX
            m = lime if n < 2 else liquor[min(2, (n - 2) // 2)]
            # The liquor sits just under the rim. Sunk a fifth of a tile
            # down, the near lip ate it: at sixty degrees you lose about
            # 1.2 times the drop off the front of anything sunken, and the
            # graded colours are the whole point of the row.
            box('liquor', cx_, cy_, -0.16, -0.015, cw * 0.86, cd * 0.86, m)
    for i in range(1, NX):                   # the oak partitions
        box('partition', PX0 + i * cw, (PY0 + PY1) * 0.5, -0.18, 0.005,
            0.035, PY1 - PY0, oak)
    box('partition', (PX0 + PX1) * 0.5, PY0 + cd, -0.18, 0.005,
        PX1 - PX0, 0.035, oak)
    # One plank to kneel on, not five: a plank over every partition roofed
    # the pits and the whole block came back as a slatted grating.
    obox('walkplank', Vector((PX0 + 2 * cw, (PY0 + PY1) * 0.5, 0.012)),
         Vector((0.055, 0.0, 0.0)), Vector((0.0, (PY1 - PY0) * 0.5, 0.0)),
         UPV * 0.014, plank)

    # --- the beam: a curved log on a slope, with a hide thrown over it ----
    bmx, bmy = -1.02, -0.52
    o = cyl('beam', 0, 0, -0.36, 0.36, 0.14, oak, seg=12, r_top=0.10)
    o.rotation_euler = Euler((math.radians(90), 0, 0))
    o.location = (bmx, bmy, 0.60)
    for s_ in (-1, 1):
        seg('beamleg', Vector((bmx + 0.10 * s_, bmy + 0.30 * s_, 0.0)),
            Vector((bmx, bmy + 0.16 * s_, 0.60 + 0.06 * s_)),
            0.030, 0.030, oak)
    obox('beamhide', Vector((bmx + 0.13, bmy, 0.57)), Vector((0.13, 0.0, 0.0)),
         Vector((0.0, 0.30, 0.0)), UPV * 0.012, hide)
    # it hangs down the front of the beam; squared off it was a pale board
    # standing on edge beside the frame
    for k in range(3):
        obox('beamskirt', Vector((bmx + 0.19 + k * 0.012, bmy, 0.46 - k * 0.13)),
             Vector((0.022, 0.0, 0.0)), Vector((0.0, 0.26 - k * 0.04, 0.0)),
             UPV * 0.068, hide2)
    # the two-handed knife lying across the beam, which is how it is worked
    seg('knifeblade', Vector((bmx + 0.16, bmy - 0.26, 0.72)),
        Vector((bmx + 0.16, bmy + 0.26, 0.72)), 0.014, 0.010, steel)
    for s_ in (-1, 1):
        seg('knifegrip', Vector((bmx + 0.16, bmy + 0.28 * s_, 0.72)),
            Vector((bmx + 0.16, bmy + 0.38 * s_, 0.74)), 0.020, 0.020, pole)

    # --- the bark, stacked and ground ------------------------------------
    bkx, bky = -1.06, 0.72
    # Bark comes off a felled oak in curled strips and is thrown down in a
    # heap. Stacked square and level it read as a pile of sawn boards, which
    # is the one thing in a tanyard it must not be.
    rb = random.Random(88)
    for k in range(18):
        z = 0.05 + (k // 6) * 0.09
        q = Vector((bkx + rb.uniform(-0.26, 0.26),
                    bky + rb.uniform(-0.24, 0.24), z))
        a_ = rb.uniform(0, math.pi)
        along = Vector((math.cos(a_), math.sin(a_), 0.0)) * rb.uniform(0.13, 0.21)
        seg('barkstrip', q - along, q + along + UPV * rb.uniform(-0.03, 0.03),
            0.040, 0.018, bark)
    cyl('barkbin', bkx + 0.60, bky - 0.06, 0.0, 0.26, 0.19, plank, seg=12,
        r_top=0.20)
    dome('groundbark', bkx + 0.60, bky - 0.06, 0.24, 0.18, grind, seg=10,
         rings=3)
    obox('choppingblock', Vector((bkx + 0.16, bky + 0.42, 0.13)),
         Vector((0.15, 0.0, 0.0)), Vector((0.0, 0.15, 0.0)), UPV * 0.13, oak)

    # --- the drying frames along the back --------------------------------
    for k in range(3):
        fx, fy = -0.20 + k * 0.56, 0.94
        for s_ in (-1, 1):
            seg('framepost', Vector((fx + 0.20 * s_, fy, 0.0)),
                Vector((fx + 0.20 * s_, fy, 0.90)), 0.026, 0.026, pole)
        seg('framehead', Vector((fx - 0.20, fy, 0.88)),
            Vector((fx + 0.20, fy, 0.88)), 0.022, 0.020, pole)
        obox('dryhide', Vector((fx, fy, 0.52)), Vector((0.19, 0.0, 0.0)),
             Vector((0.0, 0.012, 0.0)), UPV * 0.30, hide if k % 2 else hide2)

    # --- the waste: horn cores and hooves, which is how a tannery is dug up
    dome('wastepile', 1.16, 0.78, 0.0, 0.24, oak, seg=10, rings=3)
    for k in range(4):
        r2 = random.Random(140 + k)
        q = Vector((1.16 + r2.uniform(-0.16, 0.16),
                    0.78 + r2.uniform(-0.16, 0.16), 0.07))
        seg('horncore', q, q + Vector((0.07, 0.04, 0.11)), 0.024, 0.010, bone)

    stand = Vector((1.16, -0.30, 0.0))       # by the strongest pit
    work = Vector((0.36, 0.60, 0.0))         # in front of the middle frame
    hook = Vector((0.36, 0.94, 0.86))
    return {'apex': 0.94, 'wallTop': 0.90, 'bw': w * 0.5, 'bd': d * 0.5,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def ta_tanner(spec, geo, t):
    """A hide out of the strongest pit and up onto a drying frame."""
    hide = tex_mat('ta_hide', 'plaster', (0.74, 0.66, 0.50))

    def draw(p, laid):
        if laid:                             # stretched flat on the frame
            obox('wethide', p - UPV * 0.34, Vector((0.19, 0.0, 0.0)),
                 Vector((0.0, 0.012, 0.0)), UPV * 0.30, hide)
        else:                                # slung over the shoulder, wet
            # A wet hide is a limp fold, not a parcel: as a single cube it
            # read as a white crate carried at arm's length.
            for k in range(3):
                obox('wethide', p + UPV * (0.02 - k * 0.058),
                     Vector((0.062 - k * 0.008, 0.0, 0.0)),
                     Vector((0.0, 0.040, 0.0)), UPV * 0.030, hide)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          Vector((0.0, 1.0, 0.0)), draw, age=3)


