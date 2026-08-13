# ---------------------------------------------------------------------------
# blender_props.py - trees, bushes and the ore deposits.
#
#   blender --background --factory-startup --python tools/blender_props.py
#
# These never move, so the sheet does not hold an animation: the columns are
# variants. A forest of one identical tree stamped a hundred times is the
# single most obvious tell that a map was generated, so each kind gets four or
# five builds that differ in height, lean and crown, and the two rows give the
# mirrored versions for free -- eight looks from one render.
#
# The variant is picked from the node's id, not from the clock, so a tree keeps
# the shape it had last frame.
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
from blender_villager import tube, ball, render_sheet

OUT_DIR = os.path.join(os.path.dirname(HERE), 'assets', 'units')
UP = Vector((0.0, 0.0, 1.0))


def rng(seed):
    """A tiny deterministic generator, so a variant is the same every render."""
    s = [seed * 1664525 + 1013904223]

    def nxt(lo=0.0, hi=1.0):
        s[0] = (s[0] * 1664525 + 1013904223) & 0xFFFFFFFF
        return lo + (hi - lo) * (s[0] / 0xFFFFFFFF)
    return nxt


def _mats():
    m = {}
    m['bark'] = v.bb.tex_mat('pr_bark', 'darkwood', (0.34, 0.25, 0.17))
    m['needle'] = v.bb.tex_mat('pr_needle', 'thatch', (0.20, 0.36, 0.18))
    m['needle2'] = v.bb.tex_mat('pr_needle2', 'thatch', (0.26, 0.44, 0.22))
    m['leaf'] = v.bb.tex_mat('pr_leaf', 'thatch', (0.30, 0.48, 0.20))
    m['leaf2'] = v.bb.tex_mat('pr_leaf2', 'thatch', (0.38, 0.54, 0.24))
    m['bush'] = v.bb.tex_mat('pr_bush', 'thatch', (0.12, 0.25, 0.10))
    m['berry'] = v.bb.mat('pr_berry', (0.90, 0.07, 0.12), 0.3, 0.12)
    m['soil'] = v.bb.tex_mat('pr_soil', 'sooty', (0.30, 0.24, 0.17))
    return m


# ---------------------------------------------------------------------------
# trees
# ---------------------------------------------------------------------------
def build_conifer(idx, fw, M):
    r = rng(idx * 7 + 3)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 3.4 + r(0.0, 1.5)
    lean = fw * r(-0.12, 0.12) + lat * r(-0.12, 0.12)
    trunk_r = 0.085 + h * 0.012
    tube('trunk', [UP * -0.05, UP * (h * 0.35) + lean * 0.3, UP * h + lean],
         [(trunk_r * 1.5, trunk_r * 1.5), (trunk_r, trunk_r), (trunk_r * 0.45, trunk_r * 0.45)],
         M['bark'], lat, seg=8)
    tiers = 5 + int(r(0, 2.4))
    needle = M['needle'] if idx % 2 else M['needle2']
    for k in range(tiers):
        t = 0.20 + 0.76 * k / (tiers - 1.0)
        c = UP * (h * t) + lean * t
        rad = (0.98 - 0.86 * t) * (0.62 + h * 0.10) * (0.92 + r(0.0, 0.18))
        drop = 0.16 + 0.10 * (1 - t)
        tube('tier', [c - UP * drop, c + UP * (h * 0.10)],
             [(rad, rad * 0.55), (rad * 0.28, rad * 0.16)], needle, lat, seg=11,
             round0=False)
    # roots flaring into the ground, and a little litter round the base
    for k in range(5):
        a = k * 2 * math.pi / 5 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.10, d * (trunk_r * 3.4) - UP * 0.04],
             [(trunk_r * 0.7, trunk_r * 0.7), (0.02, 0.02)], M['bark'], UP, seg=6)


def build_broadleaf(idx, fw, M):
    r = rng(idx * 13 + 11)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 3.0 + r(0.0, 1.2)
    lean = fw * r(-0.16, 0.16) + lat * r(-0.16, 0.16)
    trunk_r = 0.10 + h * 0.014
    fork = h * 0.44
    tube('trunk', [UP * -0.05, UP * (fork * 0.6) + lean * 0.25, UP * fork + lean * 0.45],
         [(trunk_r * 1.6, trunk_r * 1.6), (trunk_r, trunk_r), (trunk_r * 0.8, trunk_r * 0.8)],
         M['bark'], lat, seg=8)
    leaf = M['leaf'] if idx % 2 else M['leaf2']
    crown = UP * (h * 0.80) + lean
    limbs = 3 + int(r(0, 2.4))
    for k in range(limbs):
        a = k * 2 * math.pi / limbs + r(0.0, 0.8)
        d = Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 1.0)).normalized()
        tip = UP * fork + lean * 0.45 + d * (h * 0.34)
        tube('limb', [UP * fork + lean * 0.45, tip],
             [(trunk_r * 0.7, trunk_r * 0.7), (trunk_r * 0.3, trunk_r * 0.3)],
             M['bark'], lat, seg=6)
        ball('leafmass', tip + d * 0.10, h * 0.20 * (0.8 + r(0, 0.5)),
             h * 0.19 * (0.8 + r(0, 0.5)), h * 0.16 * (0.8 + r(0, 0.5)), leaf, fw, lat)
    ball('crown', crown, h * 0.30, h * 0.28, h * 0.22, leaf, fw, lat)
    for k in range(4):
        a = k * math.pi / 2 + r(0.0, 0.7)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.10, d * (trunk_r * 3.2) - UP * 0.04],
             [(trunk_r * 0.7, trunk_r * 0.7), (0.02, 0.02)], M['bark'], UP, seg=6)


def build_berry(idx, fw, M):
    r = rng(idx * 17 + 5)
    lat = Vector((-fw.y, fw.x, 0.0))
    n = 4 + int(r(0, 2.4))
    for k in range(n):
        a = k * 2 * math.pi / n + r(0.0, 0.5)
        c = Vector((math.cos(a) * r(0.10, 0.30), math.sin(a) * r(0.10, 0.30),
                    r(0.24, 0.42)))
        rad = r(0.20, 0.30)
        ball('bush', c, rad, rad * 0.94, rad * 0.82, M['bush'], fw, lat)
    for k in range(18):                              # the berries themselves
        a = r(0.0, 6.283)
        rr = r(0.26, 0.46)                           # weiter aussen: liegen auf
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, r(0.24, 0.64)))
        ball('berry', c, 0.058, 0.058, 0.058, M['berry'], fw, lat)


# ---------------------------------------------------------------------------
# deposits
# ---------------------------------------------------------------------------
DEPOSITS = {
    'stone':     dict(rock=(0.62, 0.62, 0.66), vein=(0.80, 0.80, 0.86), form='boulder'),
    'clay':      dict(rock=(0.56, 0.33, 0.22), vein=(0.68, 0.43, 0.29), form='mound'),
    'sand':      dict(rock=(0.80, 0.70, 0.46), vein=(0.90, 0.83, 0.62), form='mound'),
    'coal':      dict(rock=(0.17, 0.16, 0.15), vein=(0.34, 0.33, 0.31), form='boulder'),
    'ironore':   dict(rock=(0.44, 0.34, 0.28), vein=(0.62, 0.33, 0.20), form='boulder'),
    'copperore': dict(rock=(0.42, 0.32, 0.24), vein=(0.24, 0.60, 0.48), form='boulder'),
    'goldore':   dict(rock=(0.44, 0.39, 0.24), vein=(0.86, 0.72, 0.24), form='boulder'),
}


def build_deposit(kind, idx, fw, M):
    """Boulders are angular and stacked; clay and sand are heaps that slump."""
    spec = DEPOSITS[kind]
    rock = v.bb.tex_mat('dp_rock_%s' % kind, 'stone', spec['rock'])
    vein = v.bb.mat('dp_vein_%s' % kind, spec['vein'], 0.35)
    grit = v.bb.tex_mat('dp_grit_%s' % kind, 'sooty', spec['rock'])
    r = rng(idx * 23 + hash(kind) % 97)
    lat = Vector((-fw.y, fw.x, 0.0))

    if spec['form'] == 'mound':
        h = r(0.62, 0.92)
        w = r(1.05, 1.35)
        tube('heap', [UP * 0.0, UP * (h * 0.45), UP * h],
             [(w, w * 0.94), (w * 0.72, w * 0.68), (w * 0.16, w * 0.15)],
             grit, lat, seg=14, round0=False)
        for k in range(7):                           # lumps down the slope
            a = r(0.0, 6.283)
            rr = r(0.40, 0.92)
            c = Vector((math.cos(a) * rr, math.sin(a) * rr, r(0.04, 0.30)))
            s = r(0.10, 0.20)
            ball('lump', c, s, s * 0.9, s * 0.7, rock, fw, lat)
        tube('cut', [Vector((-w * 0.5, 0, h * 0.30)), Vector((w * 0.5, 0, h * 0.30))],
             [(0.10, 0.05), (0.10, 0.05)], vein, UP, seg=8,
             round0=False, round1=False)
        return

    n = 3 + int(r(0, 2.4))
    for k in range(n):                               # a cluster of angular blocks
        a = k * 2 * math.pi / n + r(0.0, 0.7)
        rr = r(0.0, 0.52)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.0))
        s = r(0.34, 0.62) * (1.25 if k == 0 else 1.0)
        b = ball('block', c + UP * (s * 0.62), s, s * r(0.72, 1.0), s * r(0.60, 0.92),
                 rock, fw, lat, seg=7, rings=4)
        b.rotation_euler = (r(-0.2, 0.2), r(-0.2, 0.2), r(0.0, 3.14))
        for j in range(2):                           # the ore showing in the face
            aa = r(0.0, 6.283)
            p = c + UP * (s * 0.62) + Vector((math.cos(aa) * s * 0.55,
                                              math.sin(aa) * s * 0.55, r(0.0, s * 0.4)))
            ball('vein', p, s * 0.20, s * 0.16, s * 0.10, vein, fw, lat, seg=6, rings=3)
    for k in range(6):                               # chippings at the foot
        a = r(0.0, 6.283)
        rr = r(0.55, 0.95)
        ball('chip', Vector((math.cos(a) * rr, math.sin(a) * rr, 0.045)),
             0.075, 0.065, 0.045, rock, fw, lat, seg=6, rings=3)


PROPS = {
    'tree':      (build_conifer, 5),
    'treeleaf':  (build_broadleaf, 4),
    'berry':     (build_berry, 4),
}
for _k in DEPOSITS:
    PROPS[_k] = ((lambda kk: (lambda i, fw, M: build_deposit(kk, i, fw, M)))(_k), 4)


def main():
    args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
            if not a.startswith('-')]
    dry = '--manifest-only' in sys.argv
    want = set(args)
    os.makedirs(OUT_DIR, exist_ok=True)
    info = {}

    for name, (fn, variants) in PROPS.items():
        if want and name not in want:
            continue
        sheet = 'prop_' + name
        entry = render_sheet(
            sheet, lambda t, n=variants: min(n - 1, int(t * n)), variants, OUT_DIR,
            None, dry,
            builder=lambda idx, fw, M, team, kit, f=fn: f(idx, fw, _mats()))
        entry.update(sheet=sheet, variants=variants)
        info[name] = entry
        print('PROP %s fertig (%d Varianten)' % (name, variants))

    mpath = os.path.join(OUT_DIR, 'manifest.json')
    prev = {}
    if os.path.exists(mpath):
        with open(mpath, 'r', encoding='utf-8') as fh:
            prev = json.load(fh)
    prev.setdefault('prop', {}).update(info)
    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(prev, fh, indent=1)
    print('MANIFEST %d Requisiten' % len(prev['prop']))


if __name__ == '__main__':
    main()
