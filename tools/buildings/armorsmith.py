import math
from mathutils import Euler, Vector
from .primitives import DOOR_ACROSS, DOOR_OUT, FWD, SIDE, UPV, _doorway, box, cyl, gable, obox, pyramid, seg
from .materials import EXTRA, ROOF_COLOR, mat, tex_mat
from .figures import place_figure


def build_armorsmith(spec):
    """Different work from the blacksmith next door: less hammer, more file.

    Armour left the forge as rough plate and was made wearable by hours of
    grinding and polishing on a water- or foot-powered wheel -- a separate
    trade from the smith who shaped the steel (medievalists.net, "Armourers
    and their workshops"; battlemerchant.com, "Armorsmiths"). So the yard
    piece here is a treadle grindstone throwing sparks, not an anvil under a
    hammer, and what hangs by the door is a half-finished breastplate and a
    mail shirt on its frame rather than bar stock.
    """
    stone = tex_mat('as_stone', 'stone', (0.44, 0.42, 0.40))
    soot = tex_mat('as_soot', 'sooty', (0.28, 0.27, 0.25))
    oak = tex_mat('as_oak', 'darkwood', (0.32, 0.24, 0.15))
    slate = tex_mat('as_slate', 'slate', ROOF_COLOR['slate'])
    iron = mat('as_iron', (0.62, 0.64, 0.68), 0.30)
    darkiron = mat('as_dark_iron', (0.30, 0.31, 0.34), 0.45)
    mail = mat('as_mail', (0.50, 0.52, 0.55), 0.35)
    leather = mat('as_leather', (0.36, 0.24, 0.15), 0.8)
    glow = mat('as_glow', EXTRA['glow'], 0.4, emit=3.0)
    spark = mat('as_spark', (1.0, 0.86, 0.40), 0.2, emit=3.5)

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.58, d * 0.62
    hz = 0.76
    box('walls', -w * 0.14, 0, 0, hz, sx, sy, soot)
    gable('roof', -w * 0.14, 0, hz, hz, sx * 1.12, sy * 1.12, 0.22 * min(w, d), slate)
    apex = hz + 0.22 * min(w, d)
    box('chimney', -w * 0.14 - sx * 0.30, -sy * 0.24, hz * 0.5, apex + 0.30,
        0.16, 0.16, stone)
    box('chimcap', -w * 0.14 - sx * 0.30, -sy * 0.24, apex + 0.30, apex + 0.36,
        0.21, 0.21, soot)
    door = FWD * (sy * 0.52) - FWD * (w * 0.14)
    _doorway(Vector((sx * 0.5 - w * 0.14, 0, 0)) + UPV * 0.30, DOOR_OUT,
             DOOR_ACROSS, 0.15, 0.30, oak, mat('as_dark', (0.08, 0.07, 0.06), 0.95))

    # --- the mail frame and a shield, right by the door ----------------------
    frame = FWD * (w * 0.10) - SIDE * (d * 0.42)
    for ox in (-1, 1):
        seg('framepost', frame + SIDE * (0.18 * ox), frame + SIDE * (0.18 * ox) + UPV * 0.62,
            0.020, 0.020, oak)
    seg('framebar', frame + UPV * 0.60 + SIDE * 0.18, frame + UPV * 0.60 - SIDE * 0.18,
        0.018, 0.018, oak)
    for rrow in range(6):                     # the mail itself, rings of rings
        for ccol in range(5):
            rx = frame.x + (-0.14 + ccol * 0.07)
            rz = 0.58 - rrow * 0.075
            o = cyl('ring', rx, frame.y, rz - 0.018, rz + 0.018, 0.030, mail, seg=8)
            o.rotation_euler = Euler((math.radians(90), 0, 0))
    shield = frame - SIDE * 0.30
    o = cyl('shield', 0, 0, -0.01, 0.01, 0.20, mat('as_shieldface', (0.52, 0.14, 0.12), 0.6), seg=10)
    o.rotation_euler = Euler((0, math.radians(90), 0))
    o.location = (shield.x, shield.y, 0.36)
    box('boss', shield.x + 0.01, shield.y, 0.34, 0.38, 0.07, 0.07, iron)

    # --- the armour stand: a breastplate half-polished ------------------------
    # A cylinder on a post read as a snowman at sprite size, so the breast is
    # built as a curved plate -- flat-backed, domed to the front -- the way a
    # cuirass actually stands proud of its wearer, with the gorget and the
    # helm set above it rather than floating spheres.
    stand = FWD * (w * 0.20) + SIDE * (d * 0.30)
    box('standpost', stand.x, stand.y, 0.0, 0.56, 0.05, 0.05, oak)
    box('standT', stand.x, stand.y, 0.54, 0.59, 0.22, 0.08, oak)
    obox('breastback', stand + UPV * 0.40, FWD * 0.018, SIDE * 0.15, UPV * 0.19, darkiron)
    o = cyl('breast', 0, 0, -0.018, 0.018, 0.15, iron, seg=12, r_top=0.11)
    o.scale = (1.6, 1.0, 1.25)
    o.rotation_euler = Euler((0, math.radians(90), 0))
    o.location = (stand.x + FWD.x * 0.03, stand.y + FWD.y * 0.03, 0.40)
    box('gorget', stand.x, stand.y, 0.58, 0.63, 0.14, 0.10, iron)
    helm = stand + UPV * 0.78
    o = cyl('helm', 0, 0, -0.011, 0.011, 0.10, iron, seg=10, r_top=0.075)
    o.rotation_euler = Euler((math.radians(8), 0, 0))
    o.location = (stand.x, stand.y, 0.70)
    box('visor', stand.x + FWD.x * 0.09, stand.y + FWD.y * 0.09, 0.66, 0.74, 0.05, 0.10, darkiron)

    # --- the treadle grindstone: the fixture that says "armourer" -----------
    wheel = FWD * (w * 0.34)
    r = 0.24
    o = cyl('wheel', 0, 0, -0.025, 0.025, r, stone, seg=18)
    o.rotation_euler = Euler((0, math.radians(90), 0))
    o.location = (wheel.x, wheel.y, r + 0.06)
    for ox in (-1, 1):
        box('wheelleg', wheel.x + ox * 0.16, wheel.y, 0.0, r + 0.06, 0.05, 0.30, oak)
    box('axlebox', wheel.x, wheel.y, r + 0.02, r + 0.10, 0.10, 0.34, oak)
    box('treadlepost', wheel.x, wheel.y - 0.22, 0.0, 0.12, 0.05, 0.05, oak)
    seg('treadle', Vector((wheel.x - 0.16, wheel.y - 0.22, 0.10)),
        Vector((wheel.x + 0.16, wheel.y - 0.30, 0.02)), 0.020, 0.16, oak)
    trough = wheel - FWD * 0.05
    box('trough', trough.x, trough.y, 0.0, 0.06, 0.10, 0.30,
        mat('as_water', (0.20, 0.34, 0.44), 0.3))

    # a small hearth, kept modest: the smith here tempers, he does not forge
    hearth = FWD * (w * 0.30) - SIDE * (d * 0.30)
    box('hearth', hearth.x, hearth.y, 0.0, 0.28, 0.36, 0.30, stone)
    box('coals', hearth.x, hearth.y, 0.28, 0.32, 0.24, 0.20, glow)
    box('flue', hearth.x, hearth.y, 0.32, 0.90, 0.10, 0.10, soot)

    grind = wheel + FWD * 0.30
    return {'apex': apex + 0.36, 'wallTop': hz, 'bw': sx, 'bd': sy,
            'wheel': (wheel.x, wheel.y, r + 0.06), 'wheelr': r,
            'grind': (grind.x, grind.y, 0.0)}


def as_grinder(s, geo, t):
    """The wheel spins under the treadle, sparks off the plate held to it."""
    wx, wy, wz = geo['wheel']
    r = geo['wheelr']
    stone = tex_mat('as_stone', 'stone', (0.44, 0.42, 0.40))
    spark = mat('as_spark', (1.0, 0.86, 0.40), 0.2, emit=3.5)
    spin = (t * 6) % 1.0
    a = spin * 2 * math.pi
    o = cyl('wheelspin', 0, 0, -0.025, 0.025, r, stone, seg=18)
    o.rotation_euler = Euler((a, math.radians(90), 0))
    o.location = (wx, wy, wz)
    for k in range(4):                                 # a burst thrown off the rim
        u = ((t * 3 + k * 0.25) % 1.0)
        p = Vector((wx, wy - r * 0.9, wz + r * 0.5)) + Vector((0.0, -u * 0.22, u * 0.10 - u * u * 0.20))
        cyl('spark', p.x, p.y, p.z - 0.006, p.z + 0.006, 0.010, spark, seg=5)

    pose = {'gf': 0.24, 'gz': 0.86, 'haft': -60.0, 'lean': 22.0,
            'knee': 0.10 + 0.03 * math.sin(t * 2 * math.pi * 6), 'fa': -0.14, 'fb': 0.14}
    place_figure(pose, geo['grind'], -FWD, age=4, tool=None, hands=2)
