import math
from mathutils import Euler, Vector
from .primitives import DOOR_ACROSS, DOOR_OUT, FWD, SIDE, UPV, _doorway, box, cyl, gable, obox, seg
from .materials import EXTRA, ROOF_COLOR, mat, tex_mat
from .figures import place_figure


def build_barracks(spec):
    """A hall to sleep in, a yard to drill in.

    Medieval garrisons trained alone against a fixture, not in ranks: a pell,
    a post driven into the ground, took the repeated blows that built a
    swordsman's strength and timing (medievalchronicles.com, "Medieval Pell:
    Knightly Combat Training Device"). The hall itself was communal -- straw
    or hay bedding down each side of one shared room (Wikipedia, "Barracks")
    -- which a closed timber box cannot show, so that gets said instead by
    what stands in the yard: racked weapons, a shield row, and the pell
    itself, scarred from use.
    """
    post = mat('br_post', (0.34, 0.24, 0.16), 0.85)
    timber = tex_mat('br_timber', 'timber', (0.50, 0.38, 0.22))
    plaster = tex_mat('br_plaster', 'plaster', (0.78, 0.72, 0.60))
    tile = tex_mat('br_tile', 'tile', ROOF_COLOR['tile'])
    dark = mat('br_dark', (0.08, 0.07, 0.06), 0.95)
    iron = mat('br_iron', (0.42, 0.43, 0.46), 0.5)
    wood = tex_mat('br_wood', 'timber', (0.44, 0.31, 0.17))
    cloth = mat('br_cloth', (0.20, 0.28, 0.52), 0.85)
    scar = mat('br_scar', (0.34, 0.24, 0.14), 0.92)

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.58, d * 0.62
    hz = 0.86
    box('walls', -w * 0.10, 0, 0, hz, sx, sy, plaster)
    for k in range(4):                             # a timber-framed hall, not
        z = hz * (0.20 + k * 0.24)                 # a stone one -- this is a
        box('rail', -w * 0.10, 0, z - 0.012, z + 0.012, sx * 1.005, sy * 1.005, timber)
    ridge = 0.26 * min(w, d)
    gable('roof', -w * 0.10, 0, hz, hz, sx * 1.12, sy * 1.12, ridge, tile)
    apex = hz + ridge
    door_c = Vector((sx * 0.5 - w * 0.10, 0, 0))
    _doorway(door_c + UPV * 0.30, DOOR_OUT, DOOR_ACROSS, 0.15, 0.30, wood, dark)
    for oy in (-1, 1):                              # small shuttered bunkroom
        wx, wy = -w * 0.10 + sx * 0.30 * oy, -sy * 0.5
        box('winhole', wx, wy - 0.02, 0.32, 0.56, 0.22, 0.05, dark)
        box('shutter', wx, wy - 0.20, 0.32, 0.56, 0.22, 0.03, wood)

    # --- the banner, over the door -------------------------------------------
    bpole = door_c + UPV * hz
    seg('bannerpole', bpole, bpole + UPV * 0.44, 0.020, 0.020, wood)
    obox('banner', bpole + UPV * 0.34 + DOOR_OUT * 0.11, DOOR_OUT * 0.13,
         Vector((0, 0.006, 0)), UPV * 0.10, cloth)

    # --- the rack: spears, swords, round shields, all in a row ---------------
    rack = FWD * (w * 0.30) + SIDE * (d * 0.30)
    box('rackpost', rack.x - 0.30, rack.y, 0.0, 0.62, 0.05, 0.05, wood)
    box('rackpost', rack.x + 0.30, rack.y, 0.0, 0.62, 0.05, 0.05, wood)
    box('rackbar', rack.x, rack.y, 0.58, 0.63, 0.66, 0.05, wood)
    for k in range(5):                              # spears leaning in a row
        x = rack.x - 0.26 + k * 0.13
        seg('spear', Vector((x, rack.y + 0.06, 0.0)), Vector((x, rack.y - 0.02, 0.66)),
            0.014, 0.014, wood)
        seg('spearhead', Vector((x, rack.y - 0.02, 0.66)), Vector((x, rack.y - 0.05, 0.78)),
            0.014, 0.004, iron)
    for k in range(3):                              # shields hung under the bar
        x = rack.x - 0.20 + k * 0.20
        o = cyl('shield', 0, 0, -0.008, 0.008, 0.11,
                mat('br_shield%d' % k, ((0.55, 0.14, 0.12), (0.16, 0.24, 0.46),
                                        (0.62, 0.52, 0.16))[k], 0.65), seg=10)
        o.rotation_euler = Euler((0, math.radians(90), 0))
        o.location = (x, rack.y, 0.42)

    # --- the pell: a scarred post the recruits actually beat on -------------
    pell = FWD * (w * 0.14) - SIDE * (d * 0.44)
    seg('pellpost', pell, pell + UPV * 0.78, 0.055, 0.055, scar)
    for k in range(6):                              # the scoring, ring on ring
        z = 0.30 + k * 0.07
        cyl('scar', pell.x, pell.y, z - 0.006, z + 0.006, 0.058,
            mat('br_scarring', (0.20, 0.15, 0.10), 0.95), seg=10)
    box('pellbase', pell.x, pell.y, 0.0, 0.10, 0.16, 0.16, mat('br_base', (0.30, 0.28, 0.24), 0.9))

    stand = pell + FWD * 0.36
    return {'apex': apex + 0.44, 'wallTop': hz, 'bw': sx, 'bd': sy,
            'pell': (pell.x, pell.y, 0.55), 'stand': (stand.x, stand.y, 0.0)}


def br_drill(s, geo, t):
    """A recruit working the pell -- the sword table the soldiers already
    fight with, aimed at a post instead of an enemy, because that repetition
    against a fixture is what medieval drill actually was."""
    import blender_soldiers as bsold
    import blender_villager as bv
    pose = {k: bv._key(t, v) for k, v in bsold.SWING.items()}
    place_figure(pose, geo['stand'], -FWD, age=2, tool='sword', hands=1)
