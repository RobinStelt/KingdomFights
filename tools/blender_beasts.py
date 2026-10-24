# ---------------------------------------------------------------------------
# blender_beasts.py - the animals, and the horses the cavalry sits on.
#
#   blender --background --factory-startup --python tools/blender_beasts.py
#
# Same toolkit as the people: rings of ellipses lofted along a curve and shaded
# smooth. A quadruped is that primitive four more times -- a barrel for the
# body, a neck that swells where it leaves the chest, and legs that taper from
# a heavy upper to a thin cannon bone above the hoof.
#
# The four species are not one shape in four colours. A sheep is a fleece with
# a small dark head poking out and no wool below the knees; a boar carries its
# mass over the shoulders and slopes away to the rump, with a bristle ridge and
# tusks; a red deer is long-legged and light-bodied with a pale rump patch; a
# horse is longer again, deeper through the chest, with a mane and a tail of
# hair rather than a stub.
#
# The gait is a diagonal walk -- near fore with off hind -- because that is
# what all four of them actually do, and at 24 px a wrong gait reads as a limp.
# ---------------------------------------------------------------------------
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_villager as v
from blender_villager import tube, ball, patch, _key, render_sheet, KITS

# Die Reittiere gehoeren zu ihren Reitern und bleiben bei den Einheiten; das
# Wild und das Vieh sind keine Einheiten und haben ihren eigenen Ordner samt
# eigenem Manifest -- so wie die Baeume in assets/trees/.
OUT_DIR = os.path.join(os.path.dirname(HERE), 'assets', 'units')
BEAST_DIR = os.path.join(os.path.dirname(HERE), 'assets', 'beasts')

UP = Vector((0.0, 0.0, 1.0))


# ---------------------------------------------------------------------------
# species
# ---------------------------------------------------------------------------
# len   nose to rump, m          wither  height at the shoulder, m
# barrel (depth, width) at chest / belly / rump, as fractions of the height
# Was ein Fell auf dem Sprite fuer eine Farbe hat, ist nicht die Farbe, die man
# dem Material gibt. Die Szene steht unter einer Sonne (3.4) und einem blaugrauen
# Himmel (0.55), und dieser Himmel hebt den Blaukanal deutlich staerker als den
# roten -- am fertigen Sprite gemessen bleiben von der Albedo im Mittel nur noch
# (0.60, 0.66, 0.74). Jede Fellfarbe kommt also blasser und entsaettigter heraus,
# als sie eingetragen wurde: das Reh war deshalb sandfarben statt rotbraun.
#
# Darum stehen unten die *gewuenschten* Sprite-Toene, und look() rechnet sie in
# die Albedo zurueck, die sie erzeugt. Wer hier eine Farbe aendert, sieht genau
# diese Farbe im Spiel.
LIT = (0.60, 0.66, 0.74)


def look(rgb):
    return tuple(min(1.0, (c ** 2.2) / g) for c, g in zip(rgb, LIT))


SPECIES = {
    # leg   Oberschenkel, sock Roehrbein: die Beine muessen sich vom Rumpf
    #       absetzen, sonst verschwinden sie bei 24 px in der Flanke.
    # belly helle oder verschattete Unterseite, als Patch auf den Rumpf gelegt
    # hump  wieviel hoeher der Widerrist steht als die Kruppe
    # stance wie hoch der Rumpf ueber dem Boden haengt (1.0 = Normalmass)
    'sheep': dict(length=1.06, wither=0.80, barrel=(0.32, 0.27), neck=0.16,
                  coat=(0.76, 0.73, 0.65), skin=(0.24, 0.21, 0.19),
                  leg=(0.24, 0.21, 0.19), sock=(0.19, 0.17, 0.16),
                  belly=(0.58, 0.55, 0.48), hump=0.02, stance=0.90,
                  fleece=True, horn=None, tail='stub', ear='lop'),
    # Das Wildschwein traegt seine Masse vorn: hoher Widerrist, abfallende
    # Kruppe, kurze dicke Laeufe und ein tief haengender Rumpf. Dunkel, mit dem
    # grauen Schild ueber dem Blatt -- gegen das Reh muss es sich allein ueber
    # den Wert unterscheiden.
    'boar':  dict(length=1.32, wither=0.86, barrel=(0.32, 0.23), neck=0.08,
                  coat=(0.31, 0.27, 0.23), skin=(0.20, 0.17, 0.15),
                  leg=(0.26, 0.23, 0.20), sock=(0.15, 0.13, 0.12),
                  belly=(0.25, 0.22, 0.20), hump=0.15, stance=0.90,
                  grizzle=(0.46, 0.42, 0.37), dorsal=(0.22, 0.19, 0.17),
                  fleece=False, horn='tusk', tail='stub', ear='prick'),
    # Rothirsch: langbeinig, leicht im Rumpf, warm rotbraun mit hellem Spiegel,
    # heller Unterseite, dunkler Halsmahne und dunklen Laeufen.
    'deer':  dict(length=1.66, wither=1.16, barrel=(0.20, 0.14), neck=0.34,
                  coat=(0.52, 0.33, 0.19), skin=(0.24, 0.19, 0.14),
                  leg=(0.46, 0.29, 0.17), sock=(0.23, 0.19, 0.15),
                  belly=(0.66, 0.60, 0.49), hump=0.05, stance=1.0,
                  ruff=(0.35, 0.25, 0.16), spiegel=(0.70, 0.65, 0.54),
                  dorsal=(0.30, 0.24, 0.19),
                  fleece=False, horn='antler', tail='stub', ear='prick'),
    # Ein Hase ist kein verkleinertes Reh: der Hals verschwindet fast im Rumpf,
    # der Koerper ist im Verhaeltnis zur Widerristhoehe doppelt so tief, und die
    # Ohren sind das einzige, was bei 20 px ueberhaupt lesbar bleibt.
    'hare':  dict(length=0.55, wither=0.32, barrel=(0.43, 0.33), neck=0.06,
                  coat=(0.49, 0.36, 0.22), skin=(0.24, 0.19, 0.14),
                  leg=(0.38, 0.31, 0.22), sock=(0.28, 0.23, 0.17),
                  belly=(0.76, 0.72, 0.63), hump=-0.12, stance=0.92,
                  dorsal=(0.26, 0.21, 0.16), flash=(0.64, 0.61, 0.55),
                  fleece=False, horn=None, tail='scut', ear='hare', paw=True),
    # Ein Brauner: warmes Fell, aber schwarzes Abzeichen an Beinen, Maehne und
    # Schweif. Das gibt dem Pferd unter dem Reiter ueberhaupt erst eine Kontur.
    'horse': dict(length=2.08, wither=1.52, barrel=(0.24, 0.16), neck=0.30,
                  coat=(0.36, 0.26, 0.18), skin=(0.20, 0.15, 0.11),
                  leg=(0.30, 0.21, 0.14), sock=(0.14, 0.12, 0.11),
                  belly=(0.46, 0.34, 0.23), hump=0.04, stance=1.0,
                  fleece=False, horn=None, tail='hair', ear='prick'),
}


# Head down in the grass, up to look round, and the tail never quite still.
#
# `sway` walks the muzzle sideways across the sward and `ear2` is the off ear.
# Both exist because a grazing animal that holds its head on one spot and waggles
# both ears in step reads as a wind-up toy. The two ear curves deliberately have
# different periods, so they drift in and out of phase and never repeat together
# inside one turn of the loop -- that irregularity is the whole effect.
GRAZE = {
    'head': [(0.00, 0.92), (0.34, 0.96), (0.52, 0.20), (0.72, 0.10), (0.92, 0.70)],
    'ear':  [(0.00, 0.0), (0.28, 0.35), (0.55, -0.10), (0.80, 0.25)],
    'ear2': [(0.00, 0.22), (0.19, -0.16), (0.41, 0.30), (0.63, 0.02),
             (0.86, -0.14)],
    'sway': [(0.00, -0.34), (0.21, 0.30), (0.46, -0.22), (0.68, 0.34),
             (0.88, -0.10)],
    'tail': [(0.00, -0.30), (0.25, 0.30), (0.50, -0.25), (0.75, 0.28)],
    'gait': [(0.0, 0.0)], 'body': [(0.00, 0.0), (0.5, 0.012), (0.99, 0.0)],
}

TROT = {
    'head': [(0.0, 0.14)],
    'ear':  [(0.00, 0.10), (0.50, -0.08), (0.99, 0.10)],
    'ear2': [(0.00, -0.06), (0.34, 0.14), (0.71, -0.11), (0.99, -0.06)],
    'arc':  [(0.00, 0.05), (0.25, -0.04), (0.50, 0.05), (0.75, -0.04)],
    'tail': [(0.00, -0.22), (0.50, 0.22), (0.99, -0.20)],
    'gait': [(0.00, 0.0), (0.99, 0.99)],
    'move': [(0.0, 1.0)],
    'body': [(0.00, 0.0), (0.25, 0.022), (0.50, 0.0), (0.75, 0.022)],
}

# Ein Pferd unter dem Reiter grast nicht. Die Kavallerie hat sich die Ruhepose
# bisher bei den Wildtieren geliehen, was niemandem auffiel, solange der Kopf
# beim "Grasen" ohnehin auf Brusthoehe stehen blieb. Seit die Nase den Boden
# wirklich erreicht, sitzt der Ritter auf einem fressenden Pferd. Also steht das
# Pferd hier: Kopf oben, Gewicht leicht verlagert, Ohren und Schweif in
# Bewegung -- die Unruhe eines wartenden Tieres, nicht die eines weidenden.
STAND = {
    'head': [(0.00, 0.10), (0.27, 0.01), (0.54, 0.17), (0.81, 0.04)],
    'ear':  [(0.00, 0.05), (0.22, 0.38), (0.48, -0.12), (0.74, 0.22)],
    'ear2': [(0.00, 0.26), (0.31, -0.18), (0.58, 0.30), (0.83, -0.06)],
    'sway': [(0.00, -0.13), (0.33, 0.15), (0.64, -0.11), (0.87, 0.12)],
    'arc':  [(0.00, 0.02), (0.50, -0.03), (0.99, 0.02)],
    'tail': [(0.00, -0.28), (0.26, 0.30), (0.52, -0.24), (0.78, 0.26)],
    'gait': [(0.0, 0.0)],
    'body': [(0.00, 0.0), (0.50, 0.010), (0.99, 0.0)],
}

REAR = {                       # the moment a warhorse is checked and strikes
    'head': [(0.00, 0.12), (0.40, -0.22), (0.60, -0.26), (0.86, 0.10)],
    'ear':  [(0.0, -0.12)],
    'ear2': [(0.00, -0.05), (0.44, -0.22), (0.86, -0.05)],
    'arc':  [(0.00, 0.0), (0.40, 0.22), (0.60, 0.24), (0.86, 0.0)],
    'tail': [(0.00, 0.10), (0.50, -0.20), (0.99, 0.08)],
    'gait': [(0.00, 0.0), (0.99, 0.60)],
    'move': [(0.0, 1.0)],
    'body': [(0.00, 0.0), (0.40, 0.10), (0.60, 0.12), (0.86, 0.0)],
    'rear': [(0.00, 0.0), (0.40, 0.34), (0.60, 0.38), (0.86, 0.0)],
}

# Shot and down. Legs out stiff, neck slack, and the whole animal rolled onto
# its flank -- a hunted deer should not go on cropping grass.
DEAD = {'head': [(0.0, 0.55)], 'ear': [(0.0, -0.6)], 'tail': [(0.0, 0.1)],
        'gait': [(0.0, 0.12)], 'body': [(0.0, 0.0)], 'dead': [(0.0, 1.0)]}

# Der Sprunggalopp des Hasen. Kein Gang, sondern ein Satz: die Vorderlaeufe
# fassen zusammen auf, die Hinterlaeufe schwingen als Paar weit an ihnen vorbei
# und stossen ab, dazwischen ist das Tier in der Luft. `hop` hebt das ganze
# Tier, `bound` schaltet die Beinpaarung von diagonal auf vorn/hinten.
HOP = {
    'head': [(0.00, 0.30), (0.22, 0.06), (0.55, 0.08), (0.80, 0.22), (0.99, 0.32)],
    'ear':  [(0.00, 0.12), (0.30, -0.30), (0.62, -0.10), (0.99, 0.12)],
    'tail': [(0.00, -0.10), (0.40, 0.26), (0.70, 0.10), (0.99, -0.10)],
    'gait': [(0.00, 0.0), (0.99, 0.99)],
    'move': [(0.0, 1.0)],
    'body': [(0.00, -0.07), (0.18, -0.12), (0.42, 0.07), (0.62, 0.05),
             (0.82, -0.10), (0.99, -0.07)],
    'hop':  [(0.00, 0.0), (0.16, 0.02), (0.38, 0.42), (0.56, 0.46),
             (0.78, 0.07), (0.99, 0.0)],
    'bound': [(0.0, 1.0)],
}

# Der Schritt von Schaf und Hirsch. Kein Trab -- ein weidendes Tier, das ein
# Stueck weitergeht, setzt Bein vor Bein: der diagonale Vierschlag aus `gait`,
# ein flacher Koerperhub darueber und der Kopf halb erhoben, weil das Tier im
# Gehen aeugt und nicht frisst. Der Kopf bleibt unter der Grasepose, sonst
# marschiert das Schaf wie ein Streitross.
WALK = {
    'head': [(0.00, 0.36), (0.28, 0.30), (0.56, 0.40), (0.84, 0.31)],
    'ear':  [(0.00, 0.10), (0.50, -0.09), (0.99, 0.10)],
    'ear2': [(0.00, -0.06), (0.37, 0.13), (0.71, -0.10), (0.99, -0.06)],
    'arc':  [(0.00, 0.04), (0.25, -0.03), (0.50, 0.04), (0.75, -0.03)],
    'tail': [(0.00, -0.20), (0.50, 0.20), (0.99, -0.18)],
    'gait': [(0.00, 0.0), (0.99, 0.99)],
    'move': [(0.0, 1.0)],
    'body': [(0.00, 0.0), (0.25, 0.016), (0.50, 0.0), (0.75, 0.016)],
}

BEAST_DEFAULTS = {'head': 0.2, 'ear': 0.0, 'ear2': None, 'tail': 0.0,
                  'gait': 0.0, 'body': 0.0, 'rear': 0.0, 'dead': 0.0,
                  'hop': 0.0, 'bound': 0.0, 'sway': 0.0, 'arc': 0.0,
                  'move': 0.0}


def beast_pose(table):
    def pose(t):
        p = dict(BEAST_DEFAULTS)
        for k, val in table.items():
            p[k] = _key(t, val)
        # A table that never mentions the off ear gets a pair that move
        # together, which is what a dead animal and a bounding hare want.
        if p['ear2'] is None:
            p['ear2'] = p['ear']
        return p
    return pose


_DETAIL_MATS = {}


def _coat_detail(material, name, fleece=False):
    """Animal-scale bump. The shared 7 cm bump looked like crumpled foil."""
    key = (material.name, name, fleece)
    if key not in _DETAIL_MATS:
        mat = material.copy()
        mat.name = 'animal_detail_' + name
        for node in mat.node_tree.nodes:
            if node.type == 'BUMP':
                node.inputs['Distance'].default_value = .012 if fleece else .008
                node.inputs['Strength'].default_value = .5 if fleece else .26
            elif fleece and node.type == 'TEX_VORONOI':
                node.inputs['Scale'].default_value = 52
        _DETAIL_MATS[key] = mat
    return _DETAIL_MATS[key]


def _beast_mats(sp, name):
    """Every colour here is the tone the sprite should show -- see look()."""
    def C(key):
        return look(sp.get(key) or sp['skin'])

    m = {}
    m['coat'] = v.bb.tex_mat('bs_coat_%s' % name, 'fur', C('coat'))
    m['fleece'] = v.bb.tex_mat('bs_fleece_%s' % name, 'fleece', C('coat'))
    m['skin'] = v.bb.mat('bs_skin_%s' % name, C('skin'), 0.9)
    m['leg'] = v.bb.tex_mat('bs_leg_%s' % name, 'fur', C('leg'))
    m['sock'] = v.bb.mat('bs_sock_%s' % name, C('sock'), 0.9)
    m['belly'] = v.bb.tex_mat('bs_belly_%s' % name, 'fleece' if sp['fleece'] else 'fur',
                              C('belly'))
    m['dark'] = v.bb.mat('bs_dark_%s' % name, look((0.09, 0.08, 0.07)), 0.9)
    m['inner'] = v.bb.mat('bs_inner_%s' % name, look((0.43, 0.31, 0.26)), 1.0)
    m['eye'] = v.bb.mat('bs_eye_%s' % name, look((0.075, 0.058, 0.037)), .22)
    m['highlight'] = v.bb.mat('bs_highlight_%s' % name, look((.86, .81, .66)), .3)
    # Geweih und Hauer waren fast weiss und stachen als hellster Punkt des
    # Sprites hervor. Knochen im Freien ist matt und erdig; nur die polierte
    # Spitze darf blitzen -- beim Hauer ist genau das der Sinn der Sache.
    m['horn'] = v.bb.mat('bs_horn_%s' % name, look((0.46, 0.40, 0.30)), 0.75)
    m['horntip'] = v.bb.mat('bs_horntip_%s' % name, look((0.72, 0.68, 0.58)), 0.5)
    m['ivory'] = v.bb.mat('bs_ivory_%s' % name, look((0.88, 0.86, 0.78)), 0.45)
    m['hoof'] = v.bb.mat('bs_hoof_%s' % name, look((0.15, 0.13, 0.12)), 0.5)
    m['hair'] = v.bb.tex_mat('bs_hair_%s' % name, 'thatch', C('sock'))
    m['leather'] = v.bb.mat('bs_leather_%s' % name, look((0.34, 0.23, 0.15)), 0.85)
    # Die Schabracke unter dem Sattel und das Eisen an Steigbuegel und Gebiss.
    # Beide muessen sich vom Leder absetzen, sonst ist das ganze Geschirr eine
    # einzige braune Flaeche auf einem braunen Pferd.
    m['blanket'] = v.bb.tex_mat('bs_blanket_%s' % name, 'thatch',
                                look((0.36, 0.20, 0.18)))
    m['iron'] = v.bb.mat('bs_iron_%s' % name, look((0.52, 0.53, 0.56)), 0.35)
    m['tack'] = v.bb.mat('bs_tack_%s' % name, look((0.24, 0.16, 0.11)), 0.8)
    m['scut'] = v.bb.tex_mat('bs_scut_%s' % name, 'fleece',
                             look(sp.get('flash') or (0.82, 0.79, 0.72)))
    for extra in ('grizzle', 'ruff', 'spiegel', 'dorsal'):
        if sp.get(extra):
            m[extra] = v.bb.tex_mat('bs_%s_%s' % (extra, name), 'fur', C(extra))
    if name != 'horse':
        for key in ('coat', 'fleece', 'leg', 'belly', 'grizzle', 'ruff', 'spiegel', 'dorsal'):
            if key in m:
                m[key] = _coat_detail(m[key], name+'_'+key,
                                      key == 'fleece' or (key == 'belly' and sp['fleece']))
    return m


def _soft_tube(name, points, radii, material, hint, steps=4, seg=20):
    """Catmull-Rom sections: curved anatomy without the old angular loft joins.

    Explicit small end rings avoid tube's overlapping start-cap rings. Geometry
    is baked, so the sprite bounds include precisely what Blender renders.
    """
    p = [Vector(x) for x in points]
    r = [Vector((x, x)) if isinstance(x, (int, float)) else Vector(x) for x in radii]
    def at(values, i, t):
        a, b, c, d = [values[max(0, min(len(values)-1, k))]
                      for k in (i-1, i, i+1, i+2)]
        return .5 * ((2*b) + (-a+c)*t + (2*a-5*b+4*c-d)*t*t
                     + (-a+3*b-3*c+d)*t*t*t)
    pts, rs = [], []
    for i in range(len(p)-1):
        for j in range(steps):
            t = j / steps
            pts.append(at(p, i, t))
            rr = at(r, i, t)
            rs.append((max(.001, rr.x), max(.001, rr.y)))
    pts.append(p[-1]); rs.append(tuple(r[-1]))
    return tube(name, pts, rs, material, hint, seg=seg, round0=False, round1=False)


def _fleece_locks(obj, fw, lat):
    # Hampshire/Down-type sheep: dense rounded fleece, clean dark face and
    # lower legs (National Sheep Association breed photographs). These shallow
    # overlapping locks break the silhouette without becoming floating balls.
    # Displace one continuous mesh: separate balls looked like beads glued
    # onto a fleece and multiplied the sprite-sheet object count by 100.
    obj.data.update()
    offsets = []
    for vert in obj.data.vertices:
        p = vert.co
        f, s, z = p.dot(fw), p.dot(lat), p.z
        wave = (math.sin(f*86 + math.sin(z*61)) * math.sin(s*79-z*31)
                + .40*math.sin(f*143+s*97+z*81))
        offsets.append(vert.normal.copy() * (.008*wave))
    for vert, offset in zip(obj.data.vertices, offsets):
        vert.co += offset
    obj.data.update()


def build_beast(name, pose, fw, saddle=False):
    """One animal, standing at the origin, nose pointing along `fw`."""
    before = set(bpy.data.objects)
    seat = _build_beast(name, pose, fw, saddle)
    if pose.get('dead', 0.0) > 0.5:
        # Everything is built in world coordinates with an identity object
        # transform, so rolling the carcass is one matrix on each part: turn it
        # about its own line of travel, then drop it until it rests on the
        # ground rather than hanging in the air where its legs used to be.
        made = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        rot = Matrix.Rotation(math.radians(84), 4, fw)
        low = 1e9
        for o in made:
            o.matrix_world = rot @ o.matrix_world
            for c in o.bound_box:
                low = min(low, (o.matrix_world @ Vector(c)).z)
        for o in made:
            o.location = (o.location.x, o.location.y, o.location.z - low)
        # location assignments invalidate matrix_world until the depsgraph is
        # evaluated. render_sheet immediately measures matrix_world; without
        # this update its dead-pose cells clip the antlers in some directions.
        bpy.context.view_layer.update()
    return seat


def _build_beast(name, pose, fw, saddle=False):
    sp = SPECIES[name]
    M = _beast_mats(sp, name)
    lat = Vector((-fw.y, fw.x, 0.0))
    L, H = sp['length'], sp['wither']
    rise = H * pose['hop']                          # Flugphase: alles hebt ab
    body_z = H * (0.72 * sp.get('stance', 1.0) + pose['body']) + H * pose['rear'] * 0.30 + rise
    lift = fw * (-H * pose['rear'] * 0.42)          # the body swings back as it rears

    def P(f, z, s=0.0):
        return fw * (f + lift.dot(fw)) + UP * z + lat * s

    d, w = sp['barrel'][0] * H, sp['barrel'][1] * H
    hu = H * sp.get('hump', 0.0)
    rump = P(-L * 0.34, body_z - hu * 0.45 + H * pose['rear'] * 0.10)
    chest = P(L * 0.24, body_z + hu * 0.55 + H * pose['rear'] * 0.30)
    mid0 = P(-L * 0.10, body_z - H * 0.02 - hu * 0.20)
    mid1 = P(L * 0.06, body_z + hu * 0.22)
    barrel = [rump - fw * L * 0.05, rump, mid0, mid1, chest, chest + fw * L * 0.04]
    # Wo die groesste Tiefe sitzt, entscheidet der Buckel: beim Wildschwein am
    # Widerrist, bei allen anderen in der Mitte des Rumpfes.
    g = sp.get('hump', 0.0) * 2.2
    rad = [(w * 0.60, d * 0.64),
           (w * 0.94, d * (0.96 - g * 0.24)),
           (w * 1.00, d * (1.02 - g * 0.12)),
           (w * (0.98 + g * 0.05), d * (1.00 + g * 0.16)),
           (w * (0.92 + g * 0.12), d * (0.94 + g * 0.34)),
           (w * (0.64 + g * 0.08), d * (0.66 + g * 0.12))]
    if name == 'horse':
        tube('barrel', barrel, rad, M['coat'], lat)
    elif name != 'boar':
        body = _soft_tube('barrel', [barrel[0]-fw*w*.58] + barrel + [barrel[-1]+fw*w*.55],
                   [(w*.06, d*.08)] + rad + [(w*.08, d*.10)],
                   M['fleece'] if sp['fleece'] else M['coat'], lat,
                   steps=10 if sp['fleece'] else 4, seg=72 if sp['fleece'] else 20)
        if sp['fleece']:
            _fleece_locks(body, fw, lat)
    if sp.get('belly') and name != 'boar':
        # Die Unterseite ist bei jedem dieser Tiere anders getoent als die
        # Flanke -- hell beim Reh und beim Hasen, schmutzig beim Schaf. Ohne
        # diesen Wechsel steht der Rumpf als eine einzige Flaeche ueber den
        # Beinen und das Tier liest sich als Brett.
        patch('belly', barrel[1:5], [(r[0] * 0.98, r[1] * 0.98) for r in rad[1:5]],
              M['belly'], lat, -math.pi / 2 - 0.60, -math.pi / 2 + 0.60,
              lift=min(0.008, w * 0.05))
    if 'dorsal' in M and name == 'horse':
        patch('dorsal', barrel[1:5], [(r[0] * 0.99, r[1] * 0.99) for r in rad[1:5]],
              M['dorsal'], lat, math.pi / 2 - 0.78, math.pi / 2 + 0.78,
              lift=min(0.007, w * 0.05))
    if name == 'boar':                              # a bristle ridge along the spine
        # Wild boar have a nape-to-midback mane, not a clean dark stripe
        # (Mammal Society, Wild boar). Rearward tufts catch the rim light.
        for k in range(24):
            t = k/23
            base = mid0.lerp(chest, t) + UP*d*(.99 + .10*t)
            for side in (-1, 1):
                off = lat*(side*(.019 + .007*math.sin(k*2.1)))
                tube('bristle', [base+off, base+off-fw*.021+UP*(.024+.021*t),
                                 base+off-fw*.045+UP*(.032+.034*t)],
                     [.009, .005, .0006], M['grizzle'] if k % 5 == 0 else M['dorsal'], lat,
                     seg=5, round0=False, round1=False)
    if name == 'deer':                              # the pale rump patch
        tube('rumppatch', [rump - fw * L * 0.050, rump - fw * L * 0.022],
             [(w * 0.62, d * 0.66), (w * 0.84, d * 0.88)], M['spiegel'], lat,
             round0=False, round1=False)

    # --- neck and head ------------------------------------------------------
    hd = pose['head']                               # 0 = up, 1 = nose in the grass
    reach = sp['neck']
    snout = L * (0.26 if name == 'boar' else 0.20)
    # Das Genick bekommt zwei Ziele statt einer Abwaertsrechnung. Die alte
    # Formel zog es um einen festen Bruchteil der Widerristhoehe nach unten;
    # bei einem kurzen Hals stimmte das, aber ein Pferd mit reach 0.30 blieb mit
    # dem Maul auf Brusthoehe stehen und graste in der Luft. Das untere Ziel
    # liegt jetzt so tief und so weit vorn, dass der Kopf, der von dort
    # senkrecht herunterhaengt, den Boden auch wirklich erreicht -- und zwar
    # bei jeder Art, weil die Kopflaenge in der Zielhoehe steckt.
    poll_up = P(L * (0.24 + reach * 0.60),
                body_z + hu * 0.55 + H * (0.30 + reach * 0.90)
                + H * pose['rear'] * 0.34)
    poll_dn = P(L * (0.24 + reach * 1.05), H * 0.055 + snout * 0.94)
    if name == 'boar':
        # A boar's skull projects forwards BELOW the withers. The generic
        # quadruped poll made a narrow, upright deer-like neck on the boar.
        # Keep a short muscular nape and a long, low wedge-shaped face.
        poll_up = P(L*.47, body_z + hu*.32 + H*.065)
        poll_dn = P(L*.48, H*.055 + snout*.98)
    # Ein Hals ist keine Stange. Beim Grasen woelbt er sich ueber den Kamm nach
    # unten und der Kopf wandert seitlich ueber die Flaeche -- sonst frisst das
    # Tier fuenf Sekunden lang denselben Halm. Beides skaliert mit sp['neck'],
    # also biegt sich das Pferd stark und das Wildschwein praktisch gar nicht.
    # Nach oben wird nicht beliebig extrapoliert. REAR faehrt hd auf -0.26,
    # und ungebremst schoss das Genick dabei einen halben Meter ueber die
    # normale Kopfhaltung hinaus -- das Pferd bekam einen Giraffenhals.
    poll = (poll_up.lerp(poll_dn, max(hd, -0.10))
            + lat * (H * reach * pose['sway'] * 0.9))
    ndir = (fw * (1.00 - 0.80 * hd) - UP * (0.26 + 1.60 * hd)).normalized()
    nose = poll + ndir * snout
    crest = (chest.lerp(poll, 0.45)
             + UP * (H * reach * (0.20 + 0.30 * hd + pose['arc']))
             + lat * (H * reach * pose['sway'] * 0.30))
    neck = [chest, crest, poll]
    nr = (w * 0.46, d * 0.56)
    neck_r = [(nr[0] * 1.15, nr[1] * 1.25), (nr[0] * 0.90, nr[1] * 0.98),
              (nr[0] * 0.66, nr[1] * 0.70)]
    if name == 'horse':
        tube('neck', neck, neck_r, M['coat'], lat, round0=False)
    elif name != 'boar':
        _soft_tube('neck', neck, neck_r,
                   M['fleece'] if sp['fleece'] else M.get('ruff', M['coat']), lat)
    if 'ruff' in M and name == 'horse':
        # Der Hirsch traegt im Herbst eine dunkle Mahne am Hals. Sie trennt den
        # hellen Rumpf vom Kopf, der sonst als Fortsatz der Flanke liest.
        tube('ruff', [chest + fw * L * 0.02, chest.lerp(poll, 0.42)],
             [(nr[0] * 1.20, nr[1] * 1.32), (nr[0] * 1.00, nr[1] * 1.08)],
             M['ruff'], lat, round0=False, round1=False)
    # Head attachments share the skull frame, including while grazing.
    # World-up ears and antlers previously slid across the lowered skull.
    head_fw = ndir if name != 'horse' else fw
    head_up = head_fw.cross(lat).normalized() if name != 'horse' else UP
    head_m = M['skin'] if sp['fleece'] else M['coat']
    if name == 'boar':                              # ein langer, flacher Keil
        hr = [(w * 0.48, d * 0.54), (w * 0.30, d * 0.34), (w * 0.15, d * 0.17)]
    elif name == 'hare':                            # kurz und rund, Wangen breit
        hr = [(w * 0.44, d * 0.50), (w * 0.40, d * 0.44), (w * 0.26, d * 0.28)]
    else:
        hr = [(w * 0.40, d * 0.46), (w * 0.34, d * 0.40), (w * 0.24, d * 0.26)]
    if name == 'boar':
        # Continuous high-density loft: no intersecting neck tube, flat endcap,
        # or separate cheek ball. Broad shoulder -> muscular nape -> skull ->
        # nose are one surface with smoothly changing sections (over 8k verts).
        nape = chest.lerp(poll, .42) + UP*(H*.025*(1-hd))
        path = [barrel[0]-fw*w*.62] + barrel[:5] + [nape, poll,
                poll.lerp(nose,.30), poll.lerp(nose,.68), nose,
                nose+head_fw*.008]
        sizes = [(w*.04,d*.055)] + rad[:5] + [
            (w*.78,d*.78), (w*.48,d*.54), (w*.41,d*.43),
            (w*.27,d*.28), (w*.17,d*.19), (w*.14,d*.16)]
        _soft_tube('boar_body_neck_skull', path, sizes, M['coat'], lat,
                   steps=14, seg=64)
        # Short guard-hair clusters follow the curved nape into the skull;
        # unlike a dorsal stripe these also break the lit silhouette.
        for k in range(20):
            t=k/19
            center=chest.lerp(poll,t)
            top=d*(.94*(1-t)+.53*t)
            for side in (-1,1):
                base=center+UP*top+lat*(side*.023)
                tip=base-fw*(.024+.012*math.sin(k*2.4))+UP*(.025+.012*(1-t))
                _soft_tube('nape_guard_hair',[base,base.lerp(tip,.60),tip],
                           [.005,.003,.0005],M['dorsal'],lat,steps=3,seg=8)
    elif name == 'horse':
        tube('head', [poll, poll.lerp(nose, 0.45), nose], hr, head_m, lat, round0=False)
    else:
        _soft_tube('head', [poll-head_fw*snout*.12, poll, poll.lerp(nose, .45), nose],
                   [(hr[0][0]*.72, hr[0][1]*.72)] + hr, head_m, lat)
        # The jaw widens behind the muzzle; it is not a straight cone.
        ball('jaw', poll.lerp(nose, .34)-head_up*d*.12,
             snout*.29, hr[0][0]*.90, hr[0][1]*.64, head_m, head_fw, lat)
    if name == 'boar':
        # Der Ruessel ist eine helle, flache Scheibe, kein Knopf -- daran
        # erkennt man das Tier von der Seite.
        ball('rhinarium', nose + head_fw * 0.010, .016, w*.19, d*.18,
             M['grizzle'], head_fw, lat, seg=40, rings=24)
        for side in (-1,1):
            ball('nostril',nose+head_fw*.026+lat*(side*w*.072)+head_up*.009,
                 .004,.008,.006,M['dark'],head_fw,lat,seg=24,rings=14)
            lip=nose-head_fw*snout*.11+lat*(side*w*.20)-head_up*d*.11
            _soft_tube('mouth_crease',[lip-head_fw*snout*.28,
                                      lip-head_fw*snout*.12-head_up*.008,lip],
                       [.002,.0035,.0015],M['skin'],head_up,steps=8,seg=12)
    else:
        if name == 'hare':
            for side in (-1, 1):
                ball('muzzle_pad', nose-head_fw*.012+lat*(side*.012)-head_up*.005,
                     .022, .017, .017, M['belly'], head_fw, lat)
            ball('nose', nose+head_fw*.006, .010, .012, .008, M['dark'], head_fw, lat)
        else:
            ball('muzzle', nose, w * 0.22, d * 0.24, d * 0.22, M['dark'], head_fw, lat)
    eye_r = .019 if name == 'horse' else (.012 if name == 'hare' else .013)
    for s_ in (1, -1):
        # Die beiden Ohren haengen an getrennten Kanaelen. Ein Tier, dessen
        # Loeffel im Gleichschritt wackeln, sieht aufgezogen aus; ein Pferd
        # dreht das eine nach vorn und das andere nach hinten, staendig.
        flick = pose['ear'] if s_ > 0 else pose['ear2']
        eye = poll + head_fw*snout*.21 + lat*(hr[0][0]*.92*s_) + head_up*d*.17
        if name == 'horse':
            ball('eye', poll+fw*L*.055+lat*(w*.36*s_)+UP*d*.12,
                 eye_r, eye_r, eye_r, M['dark'], fw, lat)
        else:
            ball('eye_socket', eye-lat*(eye_r*.24*s_), eye_r*1.5, eye_r*.65,
                 eye_r*1.25, head_m, head_fw, lat)
            ball('eye', eye, eye_r, eye_r*.58, eye_r*.85, M['eye'], head_fw, lat)
        if name == 'hare':
            # Brown hares: long black-tipped ears and amber-rimmed eyes
            # (Mammal Society). Small inset eyes replace the old black beads.
            ball('eye_glint', eye+lat*(eye_r*.55*s_)+head_up*eye_r*.30,
                 .003, .002, .003, M['highlight'], head_fw, lat)
        e0 = poll + lat * (w * 0.36 * s_) + head_up * d * 0.30
        if sp['ear'] == 'hare':
            # Lang, aufrecht, leicht nach aussen gestellt und mit schwarzer
            # Spitze -- die Silhouette, an der man das Tier erkennt.
            ear_up = (head_up*.30 + UP*.70).normalized()
            tip = (e0 + lat * (w * 0.26 * s_)
                   + ear_up * (H * 0.72 + flick * 0.06)
                   - head_fw * (H * 0.04 + flick * 0.04))
            _soft_tube('ear', [e0, e0.lerp(tip, .22), e0.lerp(tip, .67), tip],
                       [(.008, .018), (.010, .025), (.008, .024), (.002, .004)],
                       head_m, head_fw, seg=12)
            _soft_tube('ear_inner', [e0.lerp(tip, .18)+head_fw*.009,
                                    e0.lerp(tip, .64)+head_fw*.009,
                                    e0.lerp(tip, .89)+head_fw*.005],
                       [(.003, .011), (.004, .016), (.001, .003)],
                       M['inner'], head_fw, seg=8)
            _soft_tube('eartip', [e0.lerp(tip, .82), e0.lerp(tip, .93), tip],
                       [(.007, .018), (.005, .011), (.002, .004)],
                       M['dark'], head_fw, seg=10)
        elif sp['ear'] == 'lop':
            tube('ear', [e0, e0 + lat * (w * 0.26 * s_ + flick * 0.05 * s_)
                         - head_up * (d * 0.26 - flick * 0.03)],
                 [(0.018, 0.032), (0.009, 0.018)], head_m, head_fw, seg=7)
        elif name == 'deer':
            tip = e0 + lat*(s_*H*.16) + head_up*(H*.10+flick*.07) - head_fw*.035
            _soft_tube('ear', [e0, e0.lerp(tip, .48), tip],
                       [(.018, .025), (.030, .047), (.002, .004)], head_m, head_fw, seg=12)
            _soft_tube('ear_inner', [e0.lerp(tip, .20)+head_fw*.014,
                                    e0.lerp(tip, .51)+head_fw*.023, tip],
                       [(.005, .015), (.008, .030), (.001, .002)], M['belly'], head_fw, seg=10)
        elif name == 'boar':
            tip=e0-head_fw*(.063+flick*.04)+lat*(s_*.068)+head_up*.115
            _soft_tube('boar_ear',[e0,e0.lerp(tip,.38),e0.lerp(tip,.74),tip],
                       [(.012,.024),(.018,.044),(.010,.025),(.001,.002)],
                       M['coat'],head_fw,steps=10,seg=32)
            _soft_tube('boar_inner_ear',[e0.lerp(tip,.16)+head_fw*.010,
                                        e0.lerp(tip,.43)+head_fw*.019,
                                        e0.lerp(tip,.86)+head_fw*.005],
                       [(.003,.014),(.006,.029),(.001,.003)],M['inner'],head_fw,steps=8,seg=24)
        else:
            tilt = flick * 0.30
            big = {'boar': 1.35, 'horse': 1.20}.get(name, 1.0)
            tube('ear', [e0, e0 + lat * (w * 0.14 * s_ + tilt * 0.10 * s_)
                         + head_up * (d * 0.42 * big + tilt) - head_fw * tilt * 0.5],
                 [(0.020 * big, 0.028 * big), (0.006, 0.010)], head_m, head_fw, seg=7)

    if sp['horn'] == 'tusk':
        # Die Hauer sassen als drei Pixel unter der Schnauze und verschwanden.
        # Sie kommen aus dem Unterkiefer, biegen nach aussen und oben und sind
        # das hellste am ganzen Tier -- so liest ein Keiler auch bei 26 px.
        for s_ in (1, -1):
            t0 = nose - head_fw * snout * 0.22 + lat * (w * 0.26 * s_) - head_up * d * 0.14
            _soft_tube('tusk', [t0, t0 + head_fw * 0.055 + head_up * 0.055 + lat * (0.028 * s_),
                          t0 + head_fw * 0.030 + head_up * 0.125 + lat * (0.030 * s_)],
                 [0.016, 0.012, 0.005], M['ivory'], lat, seg=7)
    elif sp['horn'] == 'antler':
        for s_ in (1, -1):
            base = poll + lat * (w * 0.26 * s_) + head_up * d * 0.34
            # BDS red-deer photographs: swept-back beams, forward brow tines,
            # branching crown. Curves and tapered tips replace ladder-like rods.
            beam = [base, base+head_up*.15-head_fw*.08+lat*(.08*s_),
                    base+head_up*.31-head_fw*.21+lat*(.16*s_),
                    base+head_up*.46-head_fw*.30+lat*(.20*s_),
                    base+head_up*.54-head_fw*.26+lat*(.24*s_)]
            _soft_tube('beam', beam, [.026, .022, .017, .012, .002], M['horn'], lat, seg=10)
            # Augspross, Eissprosse, Mittelspross: nach vorn, nicht zur Seite,
            # sonst steht das Geweih in der Seitenansicht als Gabel quer.
            for segment, fraction, ln in ((0, .42, .17), (1, .35, .19), (2, .24, .17)):
                b = beam[segment].lerp(beam[segment+1], fraction)
                t = b + head_fw * ln + head_up * (ln * 0.72) + lat * (0.03 * s_)
                _soft_tube('tine', [b, b.lerp(t, .5)-head_up*.012, t],
                           [.016, .011, .0015], M['horn'], lat, seg=8)
            for spread in (-1, 1):
                tip = beam[3] + head_up*(.11+.03*spread) + lat*(.09*s_*spread) + head_fw*.08
                _soft_tube('crown_tine', [beam[3], beam[3].lerp(tip,.55), tip],
                           [.013, .008, .001], M['horn'], lat, seg=8)

    # --- legs: the diagonal walk --------------------------------------------
    leg_top = body_z - d * 0.55
    stride = L * 0.20
    for i, (fo, s) in enumerate(((L * 0.20, 1), (L * 0.20, -1),
                                 (-L * 0.26, 1), (-L * 0.26, -1))):
        front = i < 2
        if pose['bound'] > 0.5:
            # Im Satz laufen die Paare zusammen, nicht ueber Kreuz, und die
            # Hinterlaeufe holen deutlich weiter aus als die Vorderlaeufe.
            ph = pose['gait'] + (0.0 if front else 0.30)
            # Der Bias schiebt den Ausschlag nach vorn: die Hinterlaeufe holen
            # unter dem Koerper aus und stossen nach hinten ab, statt bloss zu
            # pendeln.
            sw = (math.sin(ph * 2 * math.pi) + (0.0 if front else 0.45))                 * stride * (1.0 if front else 1.35)
        else:
            # near fore travels with off hind: phases 0, .5, .5, 0
            ph = pose['gait'] + (0.0 if i in (0, 3) else 0.5)
            sw = math.sin(ph * 2 * math.pi) * stride
        # Wie hoch der Huf in der Haengephase steht. `move` ist null, solange
        # das Tier steht -- ohne das hing ein grasendes Pferd dauerhaft auf zwei
        # Beinen, weil die Hubkurve bei gait 0 gerade ihr Maximum hat.
        swing = max(0.0, math.sin(ph * 2 * math.pi + math.pi * 0.5)) * pose['move']
        up_ = swing * H * (0.105 if front else 0.090)
        fold = swing * swing
        if pose['rear'] > 0.01 and front:           # forelegs tucked up
            sw += H * pose['rear'] * 0.30
            up_ += H * pose['rear'] * 0.70
            fold = min(1.0, fold + pose['rear'] * 1.6)
        hip = P(fo, leg_top, s * w * 0.72)
        hoofp = P(fo + sw, up_ + H * 0.03 + rise * (0.95 if front else 1.20),
                  s * w * 0.80)
        # Das Gelenk sitzt auf der Linie Huefte-Huf und wird von dort nach
        # hinten geschoben -- vorn die Vorderfusswurzel, hinten das
        # Sprunggelenk. Nach hinten ist nicht verhandelbar: ein Gelenk, das mit
        # dem Schritt nach vorn wandert, laesst das Bein gebrochen aussehen.
        # In der Haengephase beugt es sich zusaetzlich, und *das* ist es, was
        # den Gang sichtbar macht -- ohne die Beugung schiebt das Tier vier
        # Stelzen vor und zurueck.
        drop = 0.46 if front else 0.54
        bend = L * ((0.032 + 0.165 * fold) if front else (0.100 + 0.075 * fold))
        knee = hip.lerp(hoofp, drop) - fw * bend
        r0 = H * 0.075 if front else H * 0.085
        if name == 'boar':
            r0 *= 1.08                              # kurz und saeulenhaft
        # Oberschenkel im Fell des Rumpfes, Roehrbein deutlich dunkler: Reh und
        # Pferd tragen dort schwarze Abzeichen, das Schaf nackte Haut unter der
        # Wolle. Der Wertsprung ist es, der die Beine ueberhaupt sichtbar macht.
        upper_r = [(r0,r0),(r0*.80,r0*.80),(r0*.48,r0*.48)]
        lower_r = [(r0*.44,r0*.44),(r0*.34,r0*.34),(r0*.30,r0*.30)]
        if name == 'boar':
            _soft_tube('upperleg',[hip,hip.lerp(knee,.5),knee],upper_r,M['leg'],lat,steps=10,seg=32)
            _soft_tube('cannon',[knee,knee.lerp(hoofp,.6),hoofp],lower_r,M['sock'],lat,steps=10,seg=28)
        else:
            tube('upperleg',[hip,hip.lerp(knee,.5),knee],upper_r,M['leg'],lat,round0=False)
            tube('cannon',[knee,knee.lerp(hoofp,.6),hoofp],lower_r,M['sock'],lat,round0=False)
        if sp.get('paw'):
            # Vorn eine kurze, geschlossene Pfote, die nach vorn zeigt und
            # sichtbar auf dem Boden aufsteht -- die Kugel davor las sich als
            # Stummel. Hinten der lange, flache Hinterfuss: nach den Ohren das
            # zweite Merkmal, an dem man einen Hasen erkennt.
            toe = L * (0.09 if front else 0.24)
            heel = hoofp - fw * (toe * (0.30 if front else 0.75))
            tip = hoofp + fw * (toe * (0.70 if front else 0.25))
            tube('paw', [heel, heel.lerp(tip, 0.55), tip],
                 [(r0 * 0.40, r0 * 0.38), (r0 * 0.52, r0 * 0.42),
                  (r0 * 0.38, r0 * 0.30)], M['coat'], lat, seg=8)
            ball('toes', tip, r0 * 0.36, r0 * 0.30, r0 * 0.28, M['sock'], fw, lat)
            if not front:
                ball('thigh', hip - fw * L * 0.05 + UP * H * 0.02 + lat * (s * w * 0.30),
                     L * 0.16, w * 0.52, H * 0.20, M['coat'], fw, lat)
        elif name == 'boar':
            # Two weight-bearing claws, divided by an actual cleft. A rolled
            # cylinder at each ankle read as a boot in the detailed render.
            for toe_side in (-1,1):
                center=hoofp+lat*(toe_side*r0*.19)
                _soft_tube('cloven_hoof',
                           [center-fw*r0*.24,center+fw*r0*.05,center+fw*r0*.42],
                           [(r0*.14,r0*.24),(r0*.17,r0*.25),(r0*.13,r0*.15)],
                           M['hoof'],lat,steps=8,seg=24)
                ball('dewclaw',hoofp-fw*r0*.30+UP*r0*.66+lat*(toe_side*r0*.31),
                     r0*.12,r0*.10,r0*.16,M['hoof'],fw,lat,seg=16,rings=10)
        else:
            tube('hoof', [hoofp + UP * H * 0.030, hoofp - UP * H * 0.012],
                 [(r0 * 0.36, r0 * 0.36), (r0 * 0.34, r0 * 0.34)], M['hoof'], lat, seg=8)

    # --- tail ---------------------------------------------------------------
    t0 = rump - fw * L * 0.04 + UP * d * 0.75
    fl = pose['tail']
    if sp['tail'] == 'hair':
        tube('dock', [t0, t0 - fw * 0.10 - UP * 0.10 + lat * fl * 0.06],
             [(0.030, 0.030), (0.022, 0.022)], M['coat'], lat, seg=8)
        # Ein Pferdeschweif reicht bis unters Sprunggelenk, nicht bis zur
        # Kruppe. Kurz gehalten sah er aus wie ein abgeschnittener Stummel.
        tube('tailhair', [t0 - fw * 0.08 - UP * 0.05,
                          t0 - fw * 0.15 - UP * 0.34 + lat * fl * 0.10,
                          t0 - fw * 0.19 - UP * 0.68 + lat * fl * 0.17,
                          t0 - fw * 0.20 - UP * 1.02 + lat * fl * 0.23],
             [(0.042, 0.042), (0.054, 0.054), (0.046, 0.046), (0.020, 0.020)],
             M['hair'], lat, seg=9)
        # --- mane -----------------------------------------------------------
        # Eine einzelne Wurst auf dem Kamm las sich als Kiel. Eine Maehne ist
        # Haar, das ueber eine Seite des Halses faellt: drei Straehnen leicht
        # versetzt, unterschiedlich lang, und sie schwingen dorthin, wohin der
        # Hals sich biegt. Dazu der Schopf zwischen den Ohren, der ein Pferd
        # von einem Esel und von einem Rind unterscheidet.
        # Bei 22 px auf den Meter ist eine massstaeblich duenne Straehne
        # nicht vorhanden. Die Maehne ist deshalb bewusst zu dick: drei
        # Straehnen, die ueber *eine* Seite des Halses fallen, wie es echtes
        # Maehnenhaar tut, statt als Kiel auf dem Kamm zu stehen.
        for off, drop, thick in ((-0.30, 0.44, 0.070),
                                 (0.35, 0.60, 0.082),
                                 (0.95, 0.46, 0.064)):
            fall = lat * (nr[0] * off + H * pose['sway'] * 0.06)
            tube('mane', [chest + UP * d * 0.92 + fall * 0.5,
                          crest + UP * nr[1] * 1.00 + fall,
                          poll + UP * d * 0.42 + fall * 0.8],
                 [(0.026, thick * 0.62), (0.030, thick), (0.022, thick * drop)],
                 M['hair'], lat, seg=7)
        fore = poll + fw * L * 0.025 + UP * d * 0.44
        tube('forelock', [fore, fore + fw * L * 0.050 - UP * d * 0.22],
             [(0.042, 0.034), (0.030, 0.020)], M['hair'], lat, seg=7)
    elif sp['tail'] == 'scut':
        ball('scut', t0 - fw * 0.025 - UP * 0.025 + lat * fl * 0.02,
             0.024, 0.024, 0.021, M['scut'], fw, lat)
    else:
        tube('tail', [t0, t0 - fw * 0.08 - UP * 0.10 + lat * fl * 0.07],
             [(0.026, 0.026), (0.012, 0.012)], M['coat'], lat, seg=7)

    if saddle:
        seat = _tack(M, pose, fw, lat, P, L, H, w, d, body_z, chest, poll, nose,
                     crest, hu)
        return seat
    return None


def _loop(name, centre, u, v, ru, rv, thick, material, hint, n=16):
    """A closed strap lying in the plane of `u` and `v` -- girth, bit, stirrup.

    A band round a barrel cannot be a straight tube, and a torus primitive is
    not in the toolkit, so it is the same lofted tube as everything else, walked
    once round the circle and a little past itself so the seam closes.
    """
    pts = []
    for i in range(n + 2):
        a = 2 * math.pi * i / n
        pts.append(centre + u * (math.cos(a) * ru) + v * (math.sin(a) * rv))
    tube(name, pts, [thick] * len(pts), material, hint, seg=6,
         round0=False, round1=False)


def _tack(M, pose, fw, lat, P, L, H, w, d, body_z, chest, poll, nose, crest, hu):
    """Saddle, girth, breast collar, stirrups and bridle.

    The old rig was a leather loaf, two flaps and one strap round the nose, and
    at 44 px it read as a blanket. Real tack is a small number of straight lines
    in very specific places, and it is those lines -- the girth behind the
    elbow, the breast collar across the point of the shoulder, the stirrup
    hanging plumb -- that say "harnessed" rather than "draped".
    """
    rear = pose['rear']
    # Ein Sattel liegt auf der Ruecklinie. Die alte Sitzhoehe lag bei 0.62 der
    # Rumpftiefe -- also *im* Pferd, weshalb Sattel, Schabracke und der Ansatz
    # des Brustblatts allesamt unsichtbar im Fleisch steckten und der Reiter
    # bis zu den Knien darin versank. `axis` ist die Rumpfachse unter dem
    # Sattel, `back` die Haut darueber, und darauf wird gebaut.
    axis = P(-L * 0.02, body_z + H * rear * 0.28)
    top = d * 1.00
    back = axis + UP * top
    seat = back + UP * 0.055
    pad = M['leather']

    # --- saddle: pad, pommel and cantle -------------------------------------
    # Die Schabracke liegt auf dem Ruecken, sie steckt nicht darin: ein
    # Patch auf der Rundung, nicht ein zweiter Rumpf.
    pts = [axis - fw * L * 0.125, axis, axis + fw * L * 0.130]
    prad = [(w * 1.00, top * 1.00), (w * 1.03, top * 1.02), (w * 0.97, top * 0.98)]
    for sgn in (1, -1):
        patch('saddlepad', pts, prad, M['blanket'], lat,
              sgn * 0.10, sgn * 1.50, lift=0.013, seg=6)
    tube('saddle', [back - fw * 0.19 + UP * 0.010, back + UP * 0.026,
                    back + fw * 0.20 + UP * 0.010],
         [(w * 0.64, 0.046), (w * 0.74, 0.054), (w * 0.60, 0.050)],
         pad, lat, round0=False, round1=False)
    for at, rise in ((0.20, 0.080), (-0.19, 0.095)):   # Vorder- und Hinterzwiesel
        arch = back + fw * at + UP * 0.030
        tube('arch', [arch - lat * w * 0.48, arch + UP * rise, arch + lat * w * 0.48],
             [0.018, 0.024, 0.018], pad, fw, seg=6)
    srad = [(w * 1.01, top * 1.01), (w * 1.04, top * 1.03), (w * 0.98, top * 0.99)]
    for sgn in (1, -1):
        patch('skirt', [axis - fw * L * 0.075, axis + fw * L * 0.010,
                        axis + fw * L * 0.090],
              srad, M['tack'], lat, sgn * 0.16, sgn * 1.16, lift=0.020, seg=6)

    # --- girth: the one strap that actually holds the saddle on --------------
    gc = P(L * 0.06, body_z + hu * 0.10 + H * rear * 0.24)
    _loop('girth', gc, lat, UP, w * 1.05, d * 1.06, 0.030, pad, fw)

    # --- breast collar: over the point of the shoulder, round the chest ------
    br = P(L * 0.26, body_z - d * 0.30 + H * rear * 0.30)
    for s in (1, -1):
        tube('breaststrap', [back + fw * 0.16 + lat * (w * 0.52 * s),
                             P(L * 0.20, body_z + d * 0.30 + H * rear * 0.28)
                             + lat * (w * 0.86 * s),
                             br + lat * (w * 0.70 * s)],
             [0.026, 0.028, 0.028], pad, fw, seg=6)
    tube('breastplate', [br + lat * w * 0.72, br + fw * L * 0.05, br - lat * w * 0.72],
         [0.028, 0.034, 0.028], pad, UP, seg=8)

    # --- stirrups: leather and iron, hanging plumb ---------------------------
    for s in (1, -1):
        hang = back + lat * (w * 0.78 * s) - UP * 0.05
        foot = hang - UP * (H * 0.34) + fw * L * 0.010
        tube('leather', [hang, foot], [0.022, 0.020], pad, fw, seg=5)
        _loop('iron', foot - UP * 0.055, fw, UP, 0.058, 0.052, 0.017,
              M['iron'], lat, n=12)

    # --- bridle: browband, cheekpiece, noseband, throatlatch, bit ------------
    brow = poll + fw * L * 0.030 + UP * d * 0.16
    band = nose - fw * L * 0.055                     # where the noseband sits
    bit = nose - fw * L * 0.030 - UP * d * 0.14
    tube('browband', [brow + lat * w * 0.34, brow + fw * L * 0.010,
                      brow - lat * w * 0.34], [0.019, 0.021, 0.019], pad, UP, seg=7)
    # The noseband rides square on the muzzle, so its plane follows the head
    # rather than the world -- a vertical ring on a grazing horse cuts into it.
    hax = (nose - poll).normalized()
    _loop('noseband', band, lat, lat.cross(hax).normalized(),
          w * 0.32, d * 0.34, 0.021, pad, hax, n=12)
    for s in (1, -1):
        tube('cheekpiece', [brow + lat * (w * 0.32 * s),
                            band + lat * (w * 0.30 * s) + UP * d * 0.08,
                            bit + lat * (w * 0.26 * s)],
             [0.019, 0.019, 0.019], pad, fw, seg=6)
        tube('throatlatch', [brow + lat * (w * 0.30 * s),
                             poll - fw * L * 0.045 - UP * d * 0.22
                             + lat * (w * 0.16 * s)],
             [0.017, 0.017], pad, fw, seg=5)
        ball('bitring', bit + lat * (w * 0.30 * s), 0.034, 0.014, 0.034,
             M['iron'], fw, lat)
        # Rein from the bit, along the neck, to where the hand is: it is the
        # line that ties rider and horse together and the first thing missing
        # when cavalry looks like a man balanced on a pony.
        tube('rein', [bit + lat * (w * 0.30 * s),
                      crest + UP * d * 0.24 + lat * (w * 0.42 * s),
                      seat + fw * 0.17 + UP * 0.09 + lat * (w * 0.22 * s)],
             [0.018, 0.018, 0.018], pad, lat, seg=6)
    return seat


# ---------------------------------------------------------------------------
# cavalry: the soldier of blender_villager, seated on the horse above
# ---------------------------------------------------------------------------
import blender_soldiers as sd                        # noqa: E402  (needs v first)

RIDERS = {
    'scout':    dict(age=3, weapon='spear', shield=None, armour='none', helm='bare'),
    'knight':   dict(age=5, weapon='sword', shield='round', armour='mail',
                     helm='kettle'),
    'cavalier': dict(age=7, weapon='sword2', shield=None, armour='brig',
                     helm='kettle'),
}

RIDE_GUARD = dict(sd.GUARD)
RIDE_GUARD.update(ride=[(0.0, 1.0)], fa=[(0.0, 0.30)], fb=[(0.0, 0.28)],
                  lean=[(0.00, 6.0), (0.50, 8.0), (0.99, 6.0)], knee=[(0.0, 0.0)])
RIDE_MARCH = dict(sd.MARCH)
RIDE_MARCH.update(ride=[(0.0, 1.0)], fa=[(0.0, 0.30)], fb=[(0.0, 0.28)],
                  la=[(0.0, 0.0)], lb=[(0.0, 0.0)],
                  lean=[(0.00, 5.0), (0.50, 10.0), (0.99, 5.0)], knee=[(0.0, 0.0)])


def rider_attack(weapon):
    t = dict(sd.ATTACK[weapon])
    t.update(ride=[(0.0, 1.0)], fa=[(0.0, 0.30)], fb=[(0.0, 0.28)],
             la=[(0.0, 0.0)], lb=[(0.0, 0.0)], knee=[(0.0, 0.0)])
    return t


def make_cavalry(unit, table, beast_table):
    """A pose function that draws the horse and then the man on top of it."""
    spec = RIDERS[unit]
    kit = dict(KITS[spec['age']])
    kit.update(armour=spec['armour'], helm=spec['helm'], shield=spec['shield'])
    if spec['armour'] == 'mail':
        kit.update(cloth=(0.52, 0.53, 0.56), cloth2=(0.38, 0.39, 0.42),
                   garment='cotte', hem=-0.14, head='none')
    elif spec['armour'] == 'brig':
        kit.update(cloth=(0.34, 0.28, 0.30), cloth2=(0.22, 0.19, 0.20),
                   garment='doublet', hem=-0.02, head='none')
    else:
        kit.update(head='none')
    horse = beast_pose(beast_table)
    rider = v.poser_from(table, spec['weapon'], sd.HANDS[spec['weapon']])

    def build(pose_t, fw, M, team, _kit=None):
        seat = build_beast('horse', horse(pose_t), fw, saddle=True)
        p = rider(pose_t)
        p['hipz'] = seat.z + 0.10
        v.build_villager(p, fw, M, team, kit)
    return build, kit


def main():
    args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
            if not a.startswith('-')]
    dry = '--manifest-only' in sys.argv
    # Ein Argument ist entweder eine Art/Einheit oder eine Bewegung. Ohne die
    # Trennung kostet eine Korrektur an der Ruhepose einen vollen Render aller
    # drei Bewegungen -- bei acht Richtungen ist das eine Stunde fuer nichts.
    MOVES = ('graze', 'dead', 'hop', 'attack', 'walk', 'stand')
    moves = set(a for a in args if a in MOVES)
    want = set(args) - moves

    v.TOOLS.update(sd.WEAPONS)
    v.SOLDIER_HOOKS = (sd._armour, sd._helmet, sd._shield)
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(BEAST_DIR, exist_ok=True)
    info = {'beast': {}, 'cavalry': {}}

    for name in ('sheep', 'boar', 'deer', 'hare'):
        if want and name not in want:
            continue
        per = {}
        per_move = [('graze', GRAZE, 10, 5.0), ('dead', DEAD, 1, 1.0)]
        # Der Hase springt, alle anderen gehen. Das Wildschwein bekommt den
        # Schritt mit, obwohl es nicht zieht -- es soll fliehen koennen, ohne
        # dass dafuer erst gerendert werden muss.
        if name == 'hare':
            per_move.insert(1, ('hop', HOP, 12, 0.55))
        else:
            per_move.insert(1, ('walk', WALK, 12, 0.90))
        per_move = [m for m in per_move if not moves or m[0] in moves]
        if not per_move:
            continue
        for move, table, frames, period in per_move:
            sheet = 'beast_%s_%s' % (name, move) if move != 'graze' else 'beast_' + name
            # Acht Richtungen wie bei der Kavallerie: seit die Tiere sichtbar
            # zum Nachbarfeld laufen, war die gespiegelte Seitenansicht zu
            # wenig -- ein Schaf, das nach hinten oben zieht, lief quer zum
            # eigenen Koerper. Acht Reihen halbieren den Fehler auf 22,5 Grad.
            # Wildlife is a small atlas set. Three samples per game pixel keep
            # antlers and ears readable at the client's 3.2x maximum zoom.
            # Preserve the shared renderer setting for cavalry and other units.
            previous_ss = v.SS
            try:
                v.SS = 3
                entry = render_sheet(sheet, beast_pose(table), frames, BEAST_DIR,
                                     None, dry,
                                     builder=lambda p, fw, M, team, kit, n=name:
                                     build_beast(n, p, fw),
                                     facings=v.FACINGS_8, team=False)
            finally:
                v.SS = previous_ss
            entry.update(sheet=sheet, period=period, clock='time')
            per[move] = entry
        info['beast'][name] = per
        print('BEAST %s fertig' % name)

    for unit in RIDERS:
        if want and unit not in want:
            continue
        per = {}
        for move, table, beast, frames, period in [
                m for m in (
                    ('attack', rider_attack(RIDERS[unit]['weapon']), REAR, 14, 1.10),
                    ('walk', RIDE_MARCH, TROT, 16, 0.80),
                    ('stand', RIDE_GUARD, STAND, 8, 4.00))
                if not moves or m[0] in moves]:
            build, kit = make_cavalry(unit, table, beast)
            sheet = '%s_%s' % (unit, move)
            # A horse seen from the front is nothing like a mirrored side view,
            # so the cavalry never had the two-row sheet. Four rows were still
            # too few: a rider whose path lay between two cardinals was drawn
            # facing up to 45 degrees away from where he was going, and a horse
            # travelling sideways to its own body reads as a skid. Eight rows
            # halve that error to 22.5 degrees, which the eye lets pass.
            entry = render_sheet(sheet, lambda t: t, frames, OUT_DIR, kit, dry,
                                 builder=build, facings=v.FACINGS_8)
            entry.update(sheet=sheet, period=period,
                         clock='time' if move == 'stand' else 'anim')
            per[move] = entry
        info['cavalry'][unit] = per
        print('CAVALRY %s fertig' % unit)

    # Zwei Ordner, zwei Manifeste: was neben den Sheets liegt, beschreibt auch
    # nur die Sheets, die dort liegen.
    counts = {}
    for key, out in (('beast', BEAST_DIR), ('cavalry', OUT_DIR)):
        mpath = os.path.join(out, 'manifest.json')
        prev = {}
        if os.path.exists(mpath):
            with open(mpath, 'r', encoding='utf-8') as fh:
                prev = json.load(fh)
        dst = prev.setdefault(key, {})
        for name, per in info[key].items():
            dst.setdefault(name, {}).update(per)
        with open(mpath, 'w', encoding='utf-8') as fh:
            json.dump(prev, fh, indent=1)
        counts[key] = len(dst)
    print('MANIFEST beasts=%d cavalry=%d' % (counts['beast'], counts['cavalry']))


if __name__ == '__main__':
    main()
