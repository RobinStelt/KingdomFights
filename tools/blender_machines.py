# ---------------------------------------------------------------------------
# blender_machines.py - siege engines and ships.
#
#   blender --background --factory-startup --python tools/blender_machines.py
#
# These are the only things in the game bigger than the tile they stand on, and
# nothing has to be done about that: the sheet measures its own cell from the
# geometry and records where the origin sits inside it, so a trebuchet that is
# three tiles tall and a frigate that is two tiles long are anchored on their
# own footprint like everything else. What does change is that the frames of
# one machine differ wildly in extent -- a trebuchet's beam sweeps through a
# quarter circle -- so the cell is measured across every frame of every facing
# at once, or the arm would be clipped halfway through the throw.
#
# Scale follows the rest of the game rather than the real world. A real
# trebuchet is twelve metres and a frigate forty; at the scale that puts a man
# at 24 px those would be a screen wide. The numbers here are game-metres,
# chosen so each machine reads at the one or two tiles it occupies.
# ---------------------------------------------------------------------------
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_villager as v
from blender_villager import tube, ball, patch, _key, render_sheet

OUT_DIR = os.path.join(os.path.dirname(HERE), 'assets', 'units')
UP = Vector((0.0, 0.0, 1.0))


def _mats():
    m = {}
    m['oak'] = v.bb.tex_mat('mc_oak', 'timber', (0.44, 0.31, 0.18))
    m['deck'] = v.bb.tex_mat('mc_deck', 'timber', (0.58, 0.45, 0.28))
    m['hull'] = v.bb.tex_mat('mc_hull', 'darkwood', (0.34, 0.24, 0.15))
    m['pitch'] = v.bb.mat('mc_pitch', (0.16, 0.13, 0.11), 0.9)
    m['iron'] = v.bb.mat('mc_iron', (0.36, 0.36, 0.38), 0.5)
    m['brass'] = v.bb.mat('mc_brass', (0.62, 0.48, 0.20), 0.35)
    m['rope'] = v.bb.tex_mat('mc_rope', 'thatch', (0.62, 0.54, 0.36))
    m['canvas'] = v.bb.tex_mat('mc_canvas', 'plaster', (0.86, 0.83, 0.74))
    m['hide'] = v.bb.tex_mat('mc_hide', 'sooty', (0.40, 0.31, 0.22))
    m['stone'] = v.bb.mat('mc_stone', (0.52, 0.50, 0.46), 0.85)
    m['water'] = v.bb.mat('mc_foam', (0.86, 0.90, 0.94), 0.4)
    return m


def _wheel(centre, axis, r, M, spin, spokes=8):
    """A spoked wheel. The spokes are what make it read as turning."""
    tube('tyre', [centre - axis * 0.035, centre + axis * 0.035],
         [(r, r), (r, r)], M['oak'], axis, seg=18, round0=False, round1=False)
    tube('felloe', [centre - axis * 0.045, centre + axis * 0.045],
         [(r * 0.86, r * 0.86), (r * 0.86, r * 0.86)], M['pitch'], axis, seg=18,
         round0=False, round1=False)
    u, w = v._frame(axis, UP)
    for k in range(spokes):
        a = spin + k * 2 * math.pi / spokes
        d = u * math.cos(a) + w * math.sin(a)
        tube('spoke', [centre, centre + d * r * 0.88], [0.020, 0.016], M['oak'],
             axis, seg=6)
    ball('hub', centre, 0.055, 0.055, 0.055, M['oak'], u, w)


# ---------------------------------------------------------------------------
# siege engines
# ---------------------------------------------------------------------------
def build_ram(pose, fw, M):
    """A covered ram: a hide-roofed shed on four wheels with the beam slung
    from ropes inside it. The crew swing the beam, not the shed."""
    lat = Vector((-fw.y, fw.x, 0.0))
    L, W, H = 3.10, 1.30, 1.55
    jolt = pose.get('jolt', 0.0) * 0.05
    for sx in (-1, 1):                              # frame sills
        tube('sill', [fw * -L * 0.5 + lat * (W * 0.42 * sx) + UP * (0.42 + jolt),
                      fw * L * 0.5 + lat * (W * 0.42 * sx) + UP * (0.42 + jolt)],
             [(0.070, 0.070), (0.070, 0.070)], M['oak'], UP, seg=8)
        for fo in (-0.34, 0.34):                    # posts up to the eaves
            tube('post', [fw * (L * fo) + lat * (W * 0.42 * sx) + UP * (0.42 + jolt),
                          fw * (L * fo) + lat * (W * 0.34 * sx) + UP * (H + jolt)],
                 [(0.055, 0.055), (0.045, 0.045)], M['oak'], lat, seg=7)
    # the hide roof, a ridge tent to shed stones
    for sx in (-1, 1):
        patch('roof', [fw * -L * 0.52 + UP * (H + jolt), fw * L * 0.52 + UP * (H + jolt)],
              [(W * 0.60, 0.30), (W * 0.60, 0.30)], M['hide'], lat,
              -0.15 + (0 if sx > 0 else math.pi * 0.85),
              1.55 + (0 if sx > 0 else math.pi * 0.85), lift=0.0, seg=6)
    tube('ridge', [fw * -L * 0.54 + UP * (H + 0.30 + jolt),
                   fw * L * 0.54 + UP * (H + 0.30 + jolt)],
         [(0.055, 0.055), (0.050, 0.050)], M['oak'], lat, seg=8)
    for sx in (-1, 1):                              # four wheels
        for fo in (-0.32, 0.32):
            _wheel(fw * (L * fo) + lat * (W * 0.48 * sx) + UP * 0.30,
                   lat, 0.30, M, pose.get('spin', 0.0))
    # the beam, hung on two ropes and driven back and forth
    swing = pose.get('swing', 0.0)
    b0 = fw * (-L * 0.42 + swing) + UP * (0.86 + jolt)
    b1 = fw * (L * 0.62 + swing) + UP * (0.86 + jolt)
    tube('beam', [b0, b0.lerp(b1, 0.5), b1],
         [(0.105, 0.105), (0.115, 0.115), (0.095, 0.095)], M['oak'], lat, seg=10)
    tube('head', [b1 - fw * 0.10, b1 + fw * 0.16],
         [(0.125, 0.125), (0.100, 0.100)], M['iron'], lat, seg=10)
    for fo in (-0.28, 0.24):
        p = fw * (L * fo + swing) + UP * 0.86
        tube('sling', [p + UP * 0.62, p], [0.014, 0.014], M['rope'], lat, seg=6)
    return {'apex': H + 0.30}


def build_mangonel(pose, fw, M):
    """A torsion engine: the arm is wound into a rope bundle between two
    uprights and whips up against a padded crossbeam."""
    lat = Vector((-fw.y, fw.x, 0.0))
    L, W = 2.50, 1.40
    for sx in (-1, 1):
        tube('sill', [fw * -L * 0.5 + lat * (W * 0.42 * sx) + UP * 0.34,
                      fw * L * 0.5 + lat * (W * 0.42 * sx) + UP * 0.34],
             [(0.070, 0.070), (0.070, 0.070)], M['oak'], UP, seg=8)
        tube('upright', [fw * -L * 0.10 + lat * (W * 0.42 * sx) + UP * 0.34,
                         fw * -L * 0.02 + lat * (W * 0.40 * sx) + UP * 1.45],
             [(0.070, 0.070), (0.055, 0.055)], M['oak'], lat, seg=8)
        tube('brace', [fw * L * 0.44 + lat * (W * 0.42 * sx) + UP * 0.36,
                       fw * -L * 0.04 + lat * (W * 0.40 * sx) + UP * 1.40],
             [(0.045, 0.045), (0.040, 0.040)], M['oak'], lat, seg=7)
        for fo in (-0.38, 0.36):
            _wheel(fw * (L * fo) + lat * (W * 0.50 * sx) + UP * 0.26,
                   lat, 0.26, M, pose.get('spin', 0.0), spokes=6)
    tube('crossbeam', [fw * -L * 0.02 - lat * W * 0.44 + UP * 1.44,
                       fw * -L * 0.02 + lat * W * 0.44 + UP * 1.44],
         [(0.075, 0.075), (0.075, 0.075)], M['oak'], fw, seg=9)
    pad = fw * -L * 0.02 + UP * 1.40
    tube('pad', [pad - lat * 0.22, pad + lat * 0.22],
         [(0.090, 0.090), (0.090, 0.090)], M['hide'], fw, seg=9)
    # the torsion bundle and the arm rising out of it
    axle = fw * -L * 0.22 + UP * 0.58
    tube('bundle', [axle - lat * 0.20, axle + lat * 0.20],
         [(0.140, 0.140), (0.140, 0.140)], M['rope'], fw, seg=12)
    a = math.radians(pose.get('arm', -60.0))
    d = (fw * math.cos(a) + UP * math.sin(a)).normalized()
    tip = axle + d * 1.55
    tube('arm', [axle, axle.lerp(tip, 0.55), tip],
         [(0.075, 0.075), (0.058, 0.058), (0.042, 0.042)], M['oak'], lat, seg=9)
    cup = tip + d * 0.10
    tube('bowl', [tip, cup], [(0.075, 0.075), (0.115, 0.115)], M['iron'], lat, seg=10)
    if pose.get('loaded', 1.0) > 0.5:
        ball('shot', cup + d * 0.06, 0.095, 0.095, 0.095, M['stone'], fw, lat)
    return {'apex': 1.75}


def build_trebuchet(pose, fw, M):
    """A counterweight engine: the box falls, the long arm whips over and the
    sling lets go at the top. Everything else is the frame that survives it."""
    lat = Vector((-fw.y, fw.x, 0.0))
    W, Hh = 1.60, 2.90
    pivot = UP * Hh
    for sx in (-1, 1):                              # two A-frames
        foot0 = fw * -1.15 + lat * (W * 0.46 * sx) + UP * 0.05
        foot1 = fw * 1.15 + lat * (W * 0.46 * sx) + UP * 0.05
        top = pivot + lat * (W * 0.30 * sx)
        tube('leg', [foot0, top], [(0.085, 0.085), (0.055, 0.055)], M['oak'], lat, seg=8)
        tube('leg2', [foot1, top], [(0.085, 0.085), (0.055, 0.055)], M['oak'], lat, seg=8)
        tube('sill', [foot0, foot1], [(0.080, 0.080), (0.080, 0.080)], M['oak'], UP,
             seg=8)
    tube('axle', [pivot - lat * W * 0.36, pivot + lat * W * 0.36],
         [(0.055, 0.055), (0.055, 0.055)], M['iron'], fw, seg=9)
    a = math.radians(pose.get('arm', 34.0))
    d = (fw * math.cos(a) + UP * math.sin(a)).normalized()
    short, long_ = pivot - d * 0.95, pivot + d * 2.45
    tube('beam', [short, pivot, long_],
         [(0.080, 0.080), (0.095, 0.095), (0.045, 0.045)], M['oak'], lat, seg=9)
    # counterweight box hanging plumb from the short arm
    box_c = short - UP * 0.62
    tube('cwbox', [box_c + UP * 0.34, box_c - UP * 0.34],
         [(0.36, 0.30), (0.34, 0.28)], M['oak'], lat, seg=10)
    for sx in (-1, 1):
        tube('cwhang', [short + lat * (0.22 * sx), box_c + UP * 0.34 + lat * (0.22 * sx)],
             [0.018, 0.018], M['iron'], fw, seg=6)
    # the sling, and the stone in it while it is still loaded
    sl = pose.get('sling', 0.0)
    end = long_ + (fw * -0.30 - UP * 1.10).normalized() * (1.35 - sl * 0.60)
    tube('sling', [long_, long_.lerp(end, 0.5) - UP * 0.10, end],
         [0.013, 0.013, 0.013], M['rope'], lat, seg=6)
    if pose.get('loaded', 1.0) > 0.5:
        ball('shot', end, 0.135, 0.135, 0.135, M['stone'], fw, lat)
    tube('trough', [fw * 0.35 + UP * 0.10, fw * 1.35 + UP * 0.10],
         [(0.16, 0.09), (0.16, 0.09)], M['deck'], lat, seg=8, round0=False, round1=False)
    return {'apex': Hh + 1.5}


# ---------------------------------------------------------------------------
# ships
# ---------------------------------------------------------------------------
def build_ship(spec, pose, fw, M, team):
    """A hull lofted along the keel, with whatever this one carries on deck.

    The sheer -- the rise of the gunwale toward bow and stern -- is what makes
    a boat look like a boat rather than a floating log, so it is in the ring
    heights, not painted on.
    """
    lat = Vector((-fw.y, fw.x, 0.0))
    L, B, D = spec['len'], spec['beam'], spec['depth']
    heel = pose.get('heel', 0.0)
    bob = pose.get('bob', 0.0)
    lean = lat * heel * 0.10

    def P(f, z, s=0.0):
        return fw * f + UP * (z + bob) + lat * s + lean * (z / max(0.2, D))

    stern, bow = -L * 0.5, L * 0.5
    keel = [P(stern, D * 0.55), P(stern * 0.80, D * 0.16), P(stern * 0.35, 0.0),
            P(L * 0.10, 0.0), P(bow * 0.72, D * 0.14), P(bow, D * 0.62)]
    rad = [(B * 0.12, D * 0.30), (B * 0.34, D * 0.52), (B * 0.48, D * 0.60),
           (B * 0.50, D * 0.60), (B * 0.34, D * 0.52), (B * 0.10, D * 0.32)]
    tube('hull', keel, rad, M['hull'], lat, seg=14)
    # gunwale and deck
    sheer = [P(stern * 0.94, D * 0.66), P(stern * 0.4, D * 0.50), P(L * 0.10, D * 0.48),
             P(bow * 0.84, D * 0.62)]
    srad = [(B * 0.22, 0.05), (B * 0.46, 0.05), (B * 0.48, 0.05), (B * 0.22, 0.05)]
    tube('deck', sheer, srad, M['deck'], lat, seg=12, round0=False, round1=False)
    tube('gunwale', sheer, [(r[0] * 1.06, 0.075) for r in srad], M['oak'], lat,
         seg=12, round0=False, round1=False)
    tube('wale', [P(stern * 0.9, D * 0.36), P(0, D * 0.30), P(bow * 0.9, D * 0.34)],
         [(B * 0.30, 0.045), (B * 0.53, 0.050), (B * 0.28, 0.045)], M['pitch'], lat,
         seg=12, round0=False, round1=False)
    # stem and stern posts
    tube('stempost', [P(bow * 0.86, D * 0.30), P(bow * 1.02, D * (0.62 + spec['stem']))],
         [(0.055, 0.055), (0.040, 0.040)], M['oak'], lat, seg=8)
    tube('sternpost', [P(stern * 0.86, D * 0.30),
                       P(stern * 1.02, D * (0.62 + spec['stem'] * 0.7))],
         [(0.055, 0.055), (0.040, 0.040)], M['oak'], lat, seg=8)
    tube('rudder', [P(stern * 0.96, D * 0.35), P(stern * 1.04, -D * 0.30)],
         [(0.030, 0.090), (0.026, 0.080)], M['oak'], lat, seg=7)

    if spec.get('castle'):                          # fore and after castles
        for fo, hgt in ((bow * 0.66, D * 0.55), (stern * 0.66, D * 0.75)):
            c = P(fo, D * 0.52 + hgt * 0.5)
            tube('castle', [c - fw * L * 0.09, c + fw * L * 0.09],
                 [(B * 0.34, hgt * 0.5), (B * 0.34, hgt * 0.5)], M['deck'], lat,
                 seg=10, round0=False, round1=False)

    if spec.get('oars'):                            # a bank each side, stroking
        st = math.sin(pose.get('stroke', 0.0) * 2 * math.pi)
        for sx in (-1, 1):
            for k in range(spec['oars']):
                t = -0.30 + k * 0.60 / max(1, spec['oars'] - 1)
                a = P(L * t, D * 0.44, B * 0.50 * sx)
                b = a + lat * (B * 0.62 * sx) + fw * (st * L * 0.10) - UP * (D * 0.55)
                tube('oar', [a - lat * (B * 0.10 * sx) + UP * 0.05, b],
                     [0.024, 0.030], M['oak'], UP, seg=6)

    if spec.get('mast'):
        mast_f = spec.get('mastf', 0.05) * L
        top = P(mast_f, D * 0.48 + spec['mast'])
        foot = P(mast_f, D * 0.30)
        tube('mast', [foot, top], [(0.060, 0.060), (0.040, 0.040)], M['oak'], lat, seg=8)
        yard_z = D * 0.48 + spec['mast'] * 0.80
        y0 = P(mast_f, yard_z, -spec['yard'] * 0.5)
        y1 = P(mast_f, yard_z, spec['yard'] * 0.5)
        tube('yard', [y0, y1], [(0.030, 0.030), (0.030, 0.030)], M['oak'], fw, seg=7)
        # the sail: a shallow curve, bellied away from the wind
        belly = fw * spec['yard'] * 0.14
        sail = [P(mast_f, yard_z - 0.02), P(mast_f, yard_z - spec['sail'] * 0.55),
                P(mast_f, yard_z - spec['sail'])]
        srad2 = [(spec['yard'] * 0.50, 0.02), (spec['yard'] * 0.53, 0.02),
                 (spec['yard'] * 0.46, 0.02)]
        sail = [p + belly * (0.0 if i == 0 else (0.9 if i == 1 else 0.6))
                for i, p in enumerate(sail)]
        patch('sail', sail, srad2, M['canvas'], fw, -math.pi * 0.5 - 1.25,
              -math.pi * 0.5 + 1.25, lift=0.0, seg=10)
        patch('sailband', sail, srad2, team, fw, -math.pi * 0.5 - 0.26,
              -math.pi * 0.5 + 0.26, lift=0.02, seg=6)
        for s in (-1, 1):                           # shrouds and forestay
            tube('shroud', [P(mast_f, D * 0.46, B * 0.44 * s), top],
                 [0.008, 0.008], M['rope'], fw, seg=6)
        tube('forestay', [top, P(bow * 0.98, D * 0.62)], [0.008, 0.008], M['rope'],
             lat, seg=6)
    else:
        tube('flagpole', [P(stern * 0.72, D * 0.50), P(stern * 0.72, D * 0.50 + 0.75)],
             [(0.024, 0.024), (0.018, 0.018)], M['oak'], lat, seg=6)

    if spec.get('guns'):                            # a broadside, run out
        recoil = pose.get('recoil', 0.0)
        for sx in (-1, 1):
            for k in range(spec['guns']):
                t = -0.26 + k * 0.52 / max(1, spec['guns'] - 1)
                c = P(L * t, D * 0.44, B * 0.46 * sx)
                tube('gun', [c - lat * (B * 0.10 * sx) + lat * (recoil * 0.20 * sx),
                             c + lat * (B * 0.16 * sx) + lat * (recoil * 0.20 * sx)],
                     [(0.045, 0.045), (0.032, 0.032)], M['brass'], fw, seg=8)

    if spec.get('nets'):                            # a fisherman's gear
        c = P(stern * 0.40, D * 0.52)
        tube('net', [c - fw * 0.20, c + fw * 0.20],
             [(0.16, 0.14), (0.16, 0.14)], M['rope'], lat, seg=10)
        tube('crate', [c + fw * 0.42 - UP * 0.02, c + fw * 0.60 - UP * 0.02],
             [(0.13, 0.10), (0.13, 0.10)], M['deck'], lat, seg=8)

    # a wake, so it sits in the water rather than on it
    tube('wake', [P(stern * 1.10, -D * 0.28), P(0, -D * 0.30), P(bow * 1.12, -D * 0.28)],
         [(B * 0.30, 0.03), (B * 0.62, 0.03), (B * 0.26, 0.03)], M['water'], lat,
         seg=12, round0=False, round1=False)
    return {'apex': D + spec.get('mast', 0.4)}


SHIPS = {
    'fishingboat': dict(len=3.40, beam=1.05, depth=0.62, stem=0.30, mast=1.5,
                        yard=1.6, sail=1.05, nets=True, mastf=0.02),
    'transport':   dict(len=4.70, beam=1.55, depth=0.80, stem=0.35, mast=2.0,
                        yard=2.3, sail=1.45),
    'tradeship':   dict(len=5.10, beam=1.70, depth=0.86, stem=0.40, mast=2.3,
                        yard=2.6, sail=1.70, castle=True),
    'cog':         dict(len=5.40, beam=1.80, depth=1.00, stem=0.55, mast=2.5,
                        yard=2.8, sail=1.85, castle=True),
    'galley':      dict(len=6.20, beam=1.35, depth=0.72, stem=0.45, mast=2.1,
                        yard=2.4, sail=1.45, oars=5),
    'warGalley':   dict(len=6.80, beam=1.45, depth=0.78, stem=0.50, mast=2.3,
                        yard=2.6, sail=1.60, oars=6, castle=True),
    'frigate':     dict(len=7.40, beam=1.95, depth=1.10, stem=0.55, mast=3.0,
                        yard=3.2, sail=2.20, castle=True, guns=4),
}

SIEGE = {'ram': build_ram, 'mangonel': build_mangonel, 'trebuchet': build_trebuchet}


# ---------------------------------------------------------------------------
# movements
# ---------------------------------------------------------------------------
SEA_IDLE = {'bob': [(0.00, 0.0), (0.30, 0.045), (0.65, -0.030), (0.99, 0.0)],
            'heel': [(0.00, -0.5), (0.45, 0.6), (0.99, -0.5)],
            'stroke': [(0.0, 0.0)], 'recoil': [(0.0, 0.0)]}
SEA_RUN = {'bob': [(0.00, 0.0), (0.25, 0.055), (0.55, -0.040), (0.99, 0.0)],
           'heel': [(0.00, 0.4), (0.50, 1.1), (0.99, 0.4)],
           'stroke': [(0.00, 0.0), (0.99, 0.99)], 'recoil': [(0.0, 0.0)]}
SEA_FIRE = {'bob': [(0.00, 0.0), (0.30, 0.05), (0.70, -0.03), (0.99, 0.0)],
            'heel': [(0.00, 0.0), (0.22, -1.6), (0.55, 0.9), (0.99, 0.0)],
            'stroke': [(0.00, 0.0), (0.99, 0.99)],
            'recoil': [(0.00, 0.0), (0.18, 0.0), (0.26, 1.0), (0.55, 0.15), (0.90, 0.0)]}

RAM_IDLE = {'swing': [(0.00, -0.02), (0.5, 0.02), (0.99, -0.02)], 'spin': [(0.0, 0.0)],
            'jolt': [(0.0, 0.0)]}
RAM_ROLL = {'swing': [(0.00, 0.0), (0.5, 0.04), (0.99, 0.0)],
            'spin': [(0.00, 0.0), (0.99, 6.28)],
            'jolt': [(0.00, 0.0), (0.25, 0.6), (0.50, 0.0), (0.75, 0.6)]}
RAM_HIT = {'swing': [(0.00, -0.55), (0.42, -0.62), (0.62, 0.34), (0.72, 0.30),
                     (0.90, -0.40)],
           'spin': [(0.0, 0.0)],
           'jolt': [(0.00, 0.0), (0.60, 0.0), (0.66, 1.0), (0.80, 0.2), (0.95, 0.0)]}

MANG_IDLE = {'arm': [(0.00, -58.0), (0.5, -61.0), (0.99, -58.0)], 'spin': [(0.0, 0.0)],
             'loaded': [(0.0, 1.0)]}
MANG_ROLL = dict(MANG_IDLE); MANG_ROLL['spin'] = [(0.00, 0.0), (0.99, 6.28)]
MANG_FIRE = {'arm': [(0.00, -62.0), (0.46, -66.0), (0.60, 62.0), (0.68, 58.0),
                     (0.92, -50.0)],
             'spin': [(0.0, 0.0)],
             'loaded': [(0.00, 1.0), (0.58, 1.0), (0.62, 0.0), (0.86, 0.0),
                        (0.92, 1.0)]}

TREB_IDLE = {'arm': [(0.00, 34.0), (0.5, 35.0), (0.99, 34.0)], 'sling': [(0.0, 0.0)],
             'loaded': [(0.0, 1.0)]}
TREB_FIRE = {'arm': [(0.00, 34.0), (0.40, 30.0), (0.58, 152.0), (0.68, 158.0),
                     (0.92, 40.0)],
             'sling': [(0.00, 0.0), (0.40, 0.0), (0.58, 0.9), (0.99, 0.0)],
             'loaded': [(0.00, 1.0), (0.56, 1.0), (0.60, 0.0), (0.88, 0.0),
                        (0.94, 1.0)]}

DEFAULTS = {'bob': 0.0, 'heel': 0.0, 'stroke': 0.0, 'recoil': 0.0, 'swing': 0.0,
            'spin': 0.0, 'jolt': 0.0, 'arm': 0.0, 'sling': 0.0, 'loaded': 1.0}


def machine_pose(table):
    def pose(t):
        p = dict(DEFAULTS)
        for k, val in table.items():
            p[k] = _key(t, val)
        return p
    return pose


def main():
    args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
            if not a.startswith('-')]
    dry = '--manifest-only' in sys.argv
    want = set(args)
    os.makedirs(OUT_DIR, exist_ok=True)
    info = {}

    plans = []
    for name, fn in SIEGE.items():
        idle, roll, fire = {
            'ram': (RAM_IDLE, RAM_ROLL, RAM_HIT),
            'mangonel': (MANG_IDLE, MANG_ROLL, MANG_FIRE),
            'trebuchet': (TREB_IDLE, TREB_IDLE, TREB_FIRE),
        }[name]
        plans.append((name, [('stand', idle, 8, 4.0), ('walk', roll, 12, 1.0),
                             ('attack', fire, 16, 2.2)],
                      lambda p, fw, M, team, kit, f=fn: f(p, fw, _mats())))
    for name, spec in SHIPS.items():
        moves = [('stand', SEA_IDLE, 10, 4.5), ('walk', SEA_RUN, 12, 2.2)]
        if spec.get('guns') or spec.get('oars') or name == 'cog':
            moves.append(('attack', SEA_FIRE, 14, 1.8))
        plans.append((name, moves,
                      lambda p, fw, M, team, kit, sp=spec: build_ship(sp, p, fw, _mats(), team)))

    for name, moves, builder in plans:
        if want and name not in want:
            continue
        per = {}
        for move, table, frames, period in moves:
            sheet = '%s_%s' % (name, move)
            entry = render_sheet(sheet, machine_pose(table), frames, OUT_DIR,
                                 None, dry, builder=builder)
            entry.update(sheet=sheet, period=period,
                         clock='time' if move == 'stand' else 'anim')
            per[move] = entry
        info[name] = per
        print('MACHINE %s fertig' % name)

    mpath = os.path.join(OUT_DIR, 'manifest.json')
    prev = {}
    if os.path.exists(mpath):
        with open(mpath, 'r', encoding='utf-8') as fh:
            prev = json.load(fh)
    prev.setdefault('machine', {}).update(info)
    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(prev, fh, indent=1)
    print('MANIFEST %d Maschinen' % len(prev['machine']))


if __name__ == '__main__':
    main()
