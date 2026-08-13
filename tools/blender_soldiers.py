# ---------------------------------------------------------------------------
# blender_soldiers.py - the armies, on the same body as the villager.
#
#   blender --background --factory-startup --python tools/blender_soldiers.py
#
# Nothing here rebuilds the human. The skeleton, the lofted limbs, the shoes,
# the head and the inverse kinematics all come from blender_villager; a soldier
# is that man in the armour of his age with a weapon in his hands, and the
# weapon decides how he moves. That is also why every unit is dressed for the
# age it unlocks in rather than for all eight: a militiaman exists from the
# Iron Age and a crossbowman from the Age of Chivalry, so each one wears its
# own period and there is nothing to interpolate.
#
# Armour is layered over the garment, not swapped for it: a gambeson is a
# quilted coat, a hauberk is mail worn over one, and a brigandine is plates
# riveted inside a cloth jacket. Rendering them as three flat colours would
# lose exactly the thing that tells them apart at 24 px.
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
from blender_villager import tube, ball, patch, KITS, MOVES, DEFAULTS

OUT_DIR = os.path.join(os.path.dirname(HERE), 'assets', 'units')


# ---------------------------------------------------------------------------
# how each weapon is swung
# ---------------------------------------------------------------------------
# A cut with a sword: up past the shoulder, then down and across. Unlike the
# stone axe this one really does go overhead -- steel takes it.
SWING = {
    'gf':   [(0.00, 0.30), (0.16, 0.10), (0.44, -0.10), (0.60, 0.10), (0.86, 0.34)],
    'gz':   [(0.00, 1.02), (0.16, 1.24), (0.44, 1.46), (0.60, 1.38), (0.86, 1.00)],
    'haft': [(0.00, -22.0), (0.16, 48.0), (0.44, 122.0), (0.60, 86.0), (0.86, -26.0)],
    'lean': [(0.00, 16.0), (0.16, 2.0), (0.44, -10.0), (0.60, 4.0), (0.86, 18.0)],
    'knee': [(0.00, 0.10), (0.16, 0.03), (0.44, 0.00), (0.60, 0.04), (0.86, 0.12)],
    'ofx': [(0.0, 0.30)], 'ofz': [(0.0, 1.02)],
    'fa': [(0.0, -0.24)], 'fb': [(0.0, 0.22)],
}

# A spear or a pike is not swung, it is driven: both hands, short and level,
# the whole body behind it and straight back to guard.
THRUST = {
    'gf':   [(0.00, -0.02), (0.34, -0.12), (0.56, 0.34), (0.66, 0.38), (0.88, 0.02)],
    'gz':   [(0.00, 1.04), (0.34, 1.10), (0.56, 1.00), (0.66, 0.98), (0.88, 1.04)],
    'haft': [(0.00, 10.0), (0.34, 18.0), (0.56, -4.0), (0.66, -6.0), (0.88, 8.0)],
    'lean': [(0.00, 6.0), (0.34, -8.0), (0.56, 22.0), (0.66, 24.0), (0.88, 8.0)],
    'knee': [(0.00, 0.12), (0.34, 0.06), (0.56, 0.24), (0.66, 0.26), (0.88, 0.14)],
    'fa': [(0.0, -0.28)], 'fb': [(0.0, 0.26)],
}

# Draw, hold, loose. The bow hand stays put and the string hand travels: that
# is what the `draw` value does to the bow's geometry.
SHOOT = {
    'gf':   [(0.0, 0.30)], 'gz':   [(0.0, 1.22)], 'haft': [(0.0, 4.0)],
    'draw': [(0.00, 0.02), (0.42, 0.30), (0.62, 0.32), (0.70, 0.02), (0.90, 0.01)],
    'lean': [(0.00, 4.0), (0.42, -2.0), (0.70, 6.0), (0.90, 4.0)],
    'knee': [(0.0, 0.04)],
    'fa': [(0.0, -0.22)], 'fb': [(0.0, 0.20)],
}

# A crossbow is shot in an instant and then spanned, which is most of the
# cycle: shoulder it, loose, drop it, haul the string back, shoulder again.
SPAN = {
    'gf':   [(0.00, 0.26), (0.14, 0.30), (0.26, 0.24), (0.52, 0.16), (0.78, 0.24)],
    'gz':   [(0.00, 1.24), (0.14, 1.26), (0.26, 1.02), (0.52, 0.80), (0.78, 1.14)],
    'haft': [(0.00, 2.0), (0.14, 3.0), (0.26, -14.0), (0.52, -46.0), (0.78, -8.0)],
    'lean': [(0.00, 4.0), (0.26, 14.0), (0.52, 34.0), (0.78, 10.0)],
    'knee': [(0.00, 0.04), (0.52, 0.22), (0.78, 0.08)],
    'fa': [(0.0, -0.24)], 'fb': [(0.0, 0.22)],
}

# A javelin is thrown from the shoulder with the whole body uncoiling.
HURL = {
    'gf':   [(0.00, -0.16), (0.30, -0.26), (0.54, 0.30), (0.64, 0.40), (0.86, -0.10)],
    'gz':   [(0.00, 1.32), (0.30, 1.38), (0.54, 1.30), (0.64, 1.24), (0.86, 1.30)],
    'haft': [(0.00, 16.0), (0.30, 24.0), (0.54, 4.0), (0.64, -2.0), (0.86, 14.0)],
    'lean': [(0.00, 2.0), (0.30, -14.0), (0.54, 24.0), (0.64, 28.0), (0.86, 4.0)],
    'knee': [(0.00, 0.10), (0.30, 0.04), (0.54, 0.24), (0.64, 0.26), (0.86, 0.12)],
    'ofx': [(0.00, 0.34), (0.40, 0.42), (0.64, 0.10), (0.86, 0.30)],
    'ofz': [(0.00, 1.14), (0.40, 1.22), (0.64, 1.02), (0.86, 1.12)],
    'fa': [(0.0, -0.28)], 'fb': [(0.0, 0.26)],
}

# On guard between blows, and marching.
GUARD = {
    'gf':   [(0.00, 0.24), (0.50, 0.26), (0.99, 0.24)],
    'gz':   [(0.00, 1.02), (0.50, 1.05), (0.99, 1.02)],
    'haft': [(0.0, 34.0)],
    'lean': [(0.00, 5.0), (0.50, 7.0), (0.99, 5.0)],
    'knee': [(0.00, 0.03), (0.50, 0.06), (0.99, 0.03)],
    'ofx': [(0.0, 0.26)], 'ofz': [(0.0, 1.00)],
    'fa': [(0.0, -0.13)], 'fb': [(0.0, 0.12)],
}

MARCH = {
    'gf':   [(0.0, 0.20)], 'gz': [(0.0, 1.00)], 'haft': [(0.0, 62.0)],
    'ofx': [(0.0, 0.22)], 'ofz': [(0.0, 0.98)],
    'fa':   [(0.00, 0.26), (0.25, 0.02), (0.50, -0.26), (0.75, 0.00)],
    'fb':   [(0.00, -0.26), (0.25, 0.00), (0.50, 0.26), (0.75, 0.02)],
    'la':   [(0.00, 0.00), (0.12, 0.00), (0.36, 0.10), (0.50, 0.02), (0.75, 0.00)],
    'lb':   [(0.00, 0.02), (0.25, 0.00), (0.62, 0.00), (0.86, 0.10), (0.99, 0.02)],
    'lean': [(0.0, 8.0)],
    'knee': [(0.00, 0.06), (0.25, 0.14), (0.50, 0.06), (0.75, 0.14)],
}

ATTACK = {'sword': SWING, 'sword2': SWING, 'spear': THRUST, 'pike': THRUST,
          'bow': SHOOT, 'crossbow': SPAN, 'javelin': HURL}
HANDS = {'sword': 1, 'sword2': 2, 'spear': 2, 'pike': 2,
         'bow': 2, 'crossbow': 2, 'javelin': 1}

# unit -> the age it belongs to, its weapon, shield, armour and helmet
SOLDIERS = {
    'militia':    dict(age=2, weapon='sword', shield='round', armour='gambeson',
                       helm='spangen'),
    'spearman':   dict(age=2, weapon='spear', shield='round', armour='gambeson',
                       helm='spangen'),
    'archer':     dict(age=3, weapon='bow', shield=None, armour='none',
                       helm='hood'),
    'skirmisher': dict(age=3, weapon='javelin', shield='buckler', armour='none',
                       helm='bare'),
    'longsword':  dict(age=4, weapon='sword2', shield=None, armour='mail',
                       helm='kettle'),
    'pikeman':    dict(age=4, weapon='pike', shield=None, armour='brig',
                       helm='kettle'),
    'crossbow':   dict(age=5, weapon='crossbow', shield=None, armour='brig',
                       helm='kettle'),
}


def kit_for(unit):
    """The wardrobe of the unit's own age, with its armour written over it."""
    spec = SOLDIERS[unit]
    kit = dict(KITS[spec['age']])
    kit.update(armour=spec['armour'], helm=spec['helm'], shield=spec['shield'],
               soldier=True)
    if spec['armour'] == 'gambeson':
        kit.update(cloth=(0.72, 0.66, 0.50), cloth2=(0.46, 0.40, 0.30),
                   garment='tunic', hem=-0.06, head='none')
    elif spec['armour'] == 'mail':
        kit.update(cloth=(0.52, 0.53, 0.56), cloth2=(0.38, 0.39, 0.42),
                   garment='cotte', hem=-0.14, head='none')
    elif spec['armour'] == 'brig':
        kit.update(cloth=(0.34, 0.28, 0.30), cloth2=(0.22, 0.19, 0.20),
                   garment='doublet', hem=-0.02, head='none')
    else:
        kit.update(head='none')
    return kit


# ---------------------------------------------------------------------------
# armour, helmets and shields
# ---------------------------------------------------------------------------
def _armour(hip, sho, spine, fw, lat, body, rad, M, kit):
    """What goes over the garment, and what makes each layer legible."""
    a = kit.get('armour')
    steel = M['blade']
    if a == 'gambeson':
        # quilted: horizontal channels stitched down the front and back
        for k in range(5):
            t = 0.18 + k * 0.16
            c = hip.lerp(sho, t)
            i = min(len(body) - 1, 2 + k)
            tube('quilt', [c - spine * 0.006, c + spine * 0.006],
                 [(rad[i][0] * 1.02, rad[i][1] * 1.02), (rad[i][0] * 1.02, rad[i][1] * 1.02)],
                 M['hide_d'], lat, round0=False, round1=False)
    elif a == 'mail':
        # a hauberk to mid-thigh, with the ring texture standing proud of the
        # cotte, and a coif round the neck
        mail = v.bb.tex_mat('sd_mail', 'sooty', (0.56, 0.57, 0.60))
        rings = [(r[0] * 1.03, r[1] * 1.03) for r in rad]
        tube('hauberk', body[:6], rings[:6], mail, lat, round0=False, round1=False)
        for sgn in (1, -1):                       # short mail sleeves
            s0 = sho + lat * (sgn * 0.120) + spine * 0.005
            tube('mailsleeve', [s0, s0 + lat * (sgn * 0.090) - spine * 0.075],
                 [(0.078, 0.073), (0.062, 0.058)], mail, spine)
    elif a == 'brig':
        # plates riveted inside the jacket: rows of rivet heads give it away
        for k in range(4):
            t = 0.22 + k * 0.20
            c = hip.lerp(sho, t)
            for s in (-0.42, -0.14, 0.14, 0.42):
                p = (c + lat * (s * rad[3][0] * 1.7) + fw * (rad[3][1] * 0.95))
                ball('rivet', p, 0.010, 0.010, 0.010, steel, fw, lat)


def _helmet(head, spine, fw, lat, M, team, kit):
    steel = M['blade']
    style = kit.get('helm')
    up = spine
    if style == 'spangen':
        # a conical helm banded together, with a nasal down the front
        tube('helm', [head + up * 0.030, head + up * 0.086, head + up * 0.130],
             [(0.089, 0.086), (0.072, 0.070), (0.024, 0.023)], steel, fw)
        tube('helmband', [head + up * 0.026, head + up * 0.044],
             [(0.091, 0.088), (0.090, 0.087)], team, fw, round0=False, round1=False)
        tube('nasal', [head + fw * 0.080 + up * 0.030, head + fw * 0.086 - up * 0.028],
             [(0.014, 0.010), (0.012, 0.009)], steel, lat, seg=8)
    elif style == 'kettle':
        # the wide brim that keeps arrows and rain off a man on foot
        tube('helm', [head + up * 0.034, head + up * 0.092, head + up * 0.116],
             [(0.086, 0.083), (0.076, 0.074), (0.046, 0.044)], steel, fw)
        tube('brim', [head + up * 0.024, head + up * 0.040],
             [(0.150, 0.144), (0.140, 0.135)], steel, fw, round0=False, round1=False)
        tube('helmband', [head + up * 0.044, head + up * 0.060],
             [(0.088, 0.085), (0.087, 0.084)], team, fw, round0=False, round1=False)
    elif style == 'hood':
        back = -fw * 0.032
        tube('hood', [head + up * 0.086 + back, head + up * 0.020 + back,
                      head - up * 0.070 + back, head - up * 0.150 + back],
             [(0.058, 0.056), (0.090, 0.088), (0.106, 0.102), (0.132, 0.120)],
             M['hide_d'], fw, round1=False)
        tube('hoodedge', [head + fw * 0.026 + up * 0.030 + lat * 0.072,
                          head + fw * 0.068 + up * 0.030,
                          head + fw * 0.026 + up * 0.030 - lat * 0.072],
             [0.013, 0.015, 0.013], team, up, seg=9)
    else:
        tube('headband', [head + up * 0.028, head + up * 0.048],
             [(0.080, 0.077), (0.079, 0.076)], team, fw, round0=False, round1=False)


def _shield(hand, fw, lat, up, M, team, kind):
    """A shield on the off arm, face out."""
    r = 0.325 if kind == 'round' else 0.165
    n = (fw * 0.86 - lat * 0.30 + up * 0.12).normalized()   # roughly face-on
    c = hand + n * 0.055
    tube('shield', [c - n * 0.030, c, c + n * 0.022],
         [(r * 0.86, r * 0.86), (r, r), (r * 0.80, r * 0.80)],
         M['hide_d'], up, seg=16, round0=False, round1=False)
    tube('shieldface', [c + n * 0.020, c + n * 0.030],
         [(r * 0.82, r * 0.82), (r * 0.70, r * 0.70)], team, up, seg=16,
         round0=False, round1=False)
    ball('boss', c + n * 0.038, r * 0.20, r * 0.20, 0.030, M['blade'], up, lat)


# ---------------------------------------------------------------------------
# weapons
# ---------------------------------------------------------------------------
def _sword(grip, hd, lat, M, long=False):
    steel, wood = M['blade'], M['haft']
    blade = 0.95 if long else 0.74
    tube('grip', [grip - hd * (0.20 if long else 0.11), grip + hd * 0.02],
         [(0.017, 0.015), (0.016, 0.014)], wood, lat, seg=9)
    ball('pommel', grip - hd * (0.22 if long else 0.13), 0.026, 0.026, 0.024,
         steel, hd, lat)
    tube('guard', [grip + hd * 0.035 - lat * 0.105, grip + hd * 0.035 + lat * 0.105],
         [(0.013, 0.013), (0.013, 0.013)], steel, hd, seg=8)
    tube('blade', [grip + hd * 0.045, grip + hd * (blade * 0.55),
                   grip + hd * (blade * 0.92), grip + hd * blade],
         [(0.010, 0.030), (0.009, 0.028), (0.007, 0.020), (0.002, 0.004)],
         steel, lat, seg=8)


def _sword2(grip, hd, lat, M):
    _sword(grip, hd, lat, M, long=True)


def _pike(grip, hd, lat, M):
    butt, tip = grip - hd * 1.10, grip + hd * 2.10
    tube('shaft', [butt, butt.lerp(tip, 0.5), tip],
         [(0.016, 0.016), (0.018, 0.018), (0.013, 0.013)], M['haft'], lat, seg=9)
    tube('head', [tip, tip + hd * 0.070, tip + hd * 0.150],
         [(0.008, 0.020), (0.006, 0.017), (0.002, 0.003)], M['blade'], lat, seg=8)
    tube('langets', [tip - hd * 0.140, tip + hd * 0.010],
         [(0.019, 0.019), (0.017, 0.017)], M['blade'], lat, seg=8,
         round0=False, round1=False)


def _javelin(grip, hd, lat, M):
    butt, tip = grip - hd * 0.40, grip + hd * 1.00
    tube('shaft', [butt, butt.lerp(tip, 0.5), tip],
         [(0.011, 0.011), (0.012, 0.012), (0.009, 0.009)], M['haft'], lat, seg=8)
    tube('head', [tip, tip + hd * 0.048, tip + hd * 0.092],
         [(0.006, 0.014), (0.005, 0.012), (0.002, 0.003)], M['blade'], lat, seg=8)


def _bow(grip, hd, lat, M):
    """A stave bow, drawn by however much the pose says."""
    pose = v.CUR_POSE
    draw = pose.get('draw', 0.0)
    up = Vector((0.0, 0.0, 1.0))
    perp = hd.cross(lat).normalized()
    if perp.dot(up) < 0:
        perp = -perp
    lower = grip - perp * 0.78
    upper = grip + perp * 0.78
    tube('bowlimb', [lower, lower.lerp(grip, 0.5) + hd * 0.030, grip + hd * 0.038,
                     upper.lerp(grip, 0.5) + hd * 0.030, upper],
         [(0.007, 0.007), (0.011, 0.013), (0.013, 0.015), (0.011, 0.013),
          (0.007, 0.007)], M['haft'], lat, seg=8)
    nock = grip - hd * draw
    tube('string', [lower, nock, upper], [0.0035, 0.0035, 0.0035], M['sinew'], lat, seg=6)
    if draw > 0.10:                                # an arrow only while drawn
        tube('arrow', [nock, nock + hd * 0.72],
             [(0.006, 0.006), (0.005, 0.005)], M['haft'], lat, seg=6)
        tube('arrowhead', [nock + hd * 0.72, nock + hd * 0.79],
             [(0.004, 0.011), (0.001, 0.002)], M['blade'], lat, seg=6)


def _crossbow(grip, hd, lat, M):
    perp = hd.cross(lat).normalized()
    stock0, stock1 = grip - hd * 0.20, grip + hd * 0.52
    tube('stock', [stock0, grip, stock1],
         [(0.026, 0.030), (0.024, 0.028), (0.016, 0.020)], M['haft'], lat, seg=9)
    prod = stock1 - hd * 0.02
    tube('prod', [prod - lat * 0.36 - hd * 0.05, prod, prod + lat * 0.36 - hd * 0.05],
         [(0.008, 0.008), (0.014, 0.014), (0.008, 0.008)], M['blade'], hd, seg=8)
    tube('string', [prod - lat * 0.34 - hd * 0.05, grip + hd * 0.10,
                    prod + lat * 0.34 - hd * 0.05],
         [0.004, 0.004, 0.004], M['sinew'], hd, seg=6)
    tube('nut', [grip + hd * 0.06, grip + hd * 0.14],
         [(0.020, 0.024), (0.018, 0.022)], M['blade'], lat, seg=8)


WEAPONS = {'sword': _sword, 'sword2': _sword2, 'pike': _pike, 'javelin': _javelin,
           'bow': _bow, 'crossbow': _crossbow}


def main():
    args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
            if not a.startswith('-')]
    dry = '--manifest-only' in sys.argv
    units = [a for a in args if a in SOLDIERS] or list(SOLDIERS)

    v.TOOLS.update(WEAPONS)
    v.SOLDIER_HOOKS = (_armour, _helmet, _shield)

    os.makedirs(OUT_DIR, exist_ok=True)
    info = {}
    for unit in units:
        spec = SOLDIERS[unit]
        kit = kit_for(unit)
        weapon = spec['weapon']
        per = {}
        for move, table, frames, period in (
                ('attack', ATTACK[weapon], 14, 1.00),
                ('walk', MARCH, 16, 0.90),
                ('stand', GUARD, 6, 3.20)):
            MOVES[move + '_' + unit] = (table, weapon, HANDS[weapon], frames, period)
            sheet = '%s_%s' % (unit, move)
            entry = v.render_sheet(sheet, v.poser(move + '_' + unit), frames,
                                   OUT_DIR, kit, dry)
            entry['sheet'] = sheet
            entry['period'] = period
            entry['clock'] = 'time' if move == 'stand' else 'anim'
            per[move] = entry
        info[unit] = per
        print('UNIT %s fertig' % unit)

    mpath = os.path.join(OUT_DIR, 'manifest.json')
    prev = {}
    if os.path.exists(mpath):
        with open(mpath, 'r', encoding='utf-8') as fh:
            prev = json.load(fh)
    prev.setdefault('soldier', {}).update(info)
    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(prev, fh, indent=1)
    print('MANIFEST %d Einheiten' % len(prev['soldier']))


if __name__ == '__main__':
    main()
