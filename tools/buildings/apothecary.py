import math
from mathutils import Vector
from .primitives import DOOR_ACROSS, DOOR_OUT, FWD, SIDE, UPV, _doorway, ball, box, cyl, obox, pyramid, seg
from .materials import EXTRA, mat, tex_mat
from .figures import place_figure, _grip
from .farmcraft import _dryrack
from .gatherer import _herbbunch


def build_apothecary(spec):
    """A druggist's shop: closed to the weather, open for trade.

    Medieval apothecary rooms held mortars and pestles, pharmaceutical jars,
    glass vessels and drying herbs all in the same small room (Hektoen Int'l,
    "The Florentine Renaissance apothecary"; National Museum of American
    History, "Mortars and Pestles"). A house with a sign would say nothing of
    that, so the shop gets a real shopfront -- a shuttered window with the
    jars set out on its sill -- and the working counter stands just outside
    the door, in the one place the camera can actually see it.
    """
    post = mat('ap_post', (0.34, 0.24, 0.16), 0.85)
    plaster = tex_mat('ap_plaster', 'plaster', (0.80, 0.75, 0.64))
    tile = tex_mat('ap_tile', 'tile', (0.58, 0.24, 0.16))
    dark = mat('ap_dark', (0.08, 0.07, 0.06), 0.95)
    wood = tex_mat('ap_wood', 'timber', (0.46, 0.33, 0.19))
    stone = tex_mat('ap_stone', 'stone', (0.58, 0.55, 0.50))
    glassA = mat('ap_glassA', (0.30, 0.46, 0.30), 0.25)
    glassB = mat('ap_glassB', (0.34, 0.30, 0.55), 0.25)
    glassC = mat('ap_glassC', (0.62, 0.42, 0.16), 0.25)
    herb = mat('ap_herb', (0.30, 0.46, 0.19), 0.85)
    herb2 = mat('ap_herb2', (0.44, 0.58, 0.26), 0.85)
    tie = mat('ap_tie', (0.74, 0.68, 0.46), 0.9)
    pole = mat('ap_pole', (0.48, 0.36, 0.22), 0.88)

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.62, d * 0.62
    hz = 0.82
    box('walls', 0, 0, 0, hz, sx, sy, plaster)
    for ox in (-1, 1):                             # exposed corner posts --
        for oy in (-1, 1):                         # a timber-framed townhouse
            box('cpost', ox * sx * 0.49, oy * sy * 0.49, 0, hz, 0.045, 0.045, post)
    box('midrail', 0, 0, hz * 0.52, hz * 0.58, sx * 1.01, sy * 1.01, post)
    r = 0.20 * min(w, d)
    pyramid('roof', 0, 0, hz, hz + r, sx * 1.14, sy * 1.14, tile)
    apex = hz + r

    door = Vector((sx * 0.5, 0.0, 0.0))
    _doorway(door + UPV * 0.28, DOOR_OUT, DOOR_ACROSS, 0.13, 0.28, wood, dark)

    # --- the shopfront: shutter propped open, jars set out on the sill ------
    # the -Y wall is the other face the camera sees, so the window (and the
    # trade it advertises) goes there rather than round the back
    wx, wy = 0.0, -sy * 0.5
    box('winhole', wx, wy - 0.03, 0.26, 0.60, 0.42, 0.06, dark)
    box('sill', wx, wy - 0.12, 0.22, 0.26, 0.50, 0.16, stone)
    box('shutter', wx, wy - 0.34, 0.62, 0.98, 0.42, 0.03, wood)
    for k, gm in enumerate((glassA, glassB, glassC, glassA, glassC)):
        jx = wx - 0.18 + k * 0.09
        cyl('jar', jx, wy - 0.16, 0.26, 0.42, 0.045, gm, seg=8)
        cyl('jarneck', jx, wy - 0.16, 0.42, 0.47, 0.022, gm, seg=8)

    # --- the working counter outside the door: mortar, pestle, scale --------
    counter = FWD * (sx * 0.60) + SIDE * (sy * 0.34)
    ctop = 0.44
    for ox in (-0.20, 0.20):
        box('leg', counter.x + ox, counter.y, 0.0, ctop, 0.05, 0.30, wood)
    obox('countertop', counter + UPV * (ctop + 0.02), FWD * 0.24, SIDE * 0.18,
         UPV * 0.02, wood)
    mortar = counter + UPV * (ctop + 0.06)
    cyl('mortar', mortar.x, mortar.y, mortar.z, mortar.z + 0.09, 0.075, stone, seg=10)
    ball('herbheap', mortar + UPV * 0.03, 0.055, 0.055, 0.030, herb2, FWD, SIDE)
    beam = counter + SIDE * 0.22
    box('beam', beam.x, beam.y, ctop + 0.24, ctop + 0.27, 0.03, 0.34,
        mat('ap_brass', (0.66, 0.54, 0.22), 0.35))
    for sgn in (-1, 1):
        pan = beam + SIDE * (0.15 * sgn)
        cyl('pan', pan.x, pan.y, ctop + 0.16, ctop + 0.18, 0.06,
            mat('ap_brass2', (0.66, 0.54, 0.22), 0.35), seg=10)

    # a small drying rack beside the counter -- roots and leaves that will
    # end up in the mortar once they have lost their water
    rack = counter - SIDE * (sy * 0.30)
    bar = _dryrack(rack, 0.20, 0.60, pole)
    for k in range(3):
        p = bar + SIDE * (-0.16 + k * 0.16)
        _herbbunch(p, herb if k % 2 else herb2, tie, scale=0.85)

    stand = counter - FWD * 0.26
    return {'apex': apex, 'wallTop': hz, 'bw': sx, 'bd': sy,
            'mortar': (mortar.x, mortar.y, mortar.z),
            'stand': (stand.x, stand.y, 0.0)}


def ap_grinder(s, geo, t):
    """Working the pestle round the bowl.

    A mortar grinds a dry herb to powder by continuous circular pressure
    against the wall of the bowl, not by pounding straight down the way a
    pestle for wet paste is used -- so the hand traces a small circle instead
    of rising and falling, and the pestle itself never quite leaves the
    mortar.
    """
    mx, my, mz = geo['mortar']
    a = t * 2 * math.pi
    pose = {'gf': 0.30 + 0.035 * math.cos(a), 'gz': 0.98 + 0.035 * math.sin(a),
            'haft': -18.0 + 8.0 * math.sin(a), 'lean': 26.0, 'knee': 0.05,
            'fa': -0.16, 'fb': 0.15}
    stand = Vector(geo['stand'])
    face = FWD
    place_figure(pose, (stand.x, stand.y, 0.0), face, age=3, tool=None, hands=2)
    grip = _grip(pose, stand, face)
    stonem = tex_mat('ap_stone', 'stone', (0.58, 0.55, 0.50))
    tip = Vector((mx, my, mz + 0.02)) + Vector((math.cos(a) * 0.018,
                                                math.sin(a) * 0.018, 0.0))
    seg('pestle', grip, tip, 0.016, 0.022, stonem)
