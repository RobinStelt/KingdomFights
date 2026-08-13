# ---------------------------------------------------------------------------
# blender_buildings.py - renders every building to an isometric sprite.
#
#   blender --background --factory-startup --python tools/blender_buildings.py
#
# The camera is set up to reproduce the game's own projection exactly rather
# than "something isometric-ish", because the sprites have to sit on a tile
# grid the canvas renderer already draws:
#
#   game:  screen_x = (wx - wy) * 32 ,  screen_y = (wx + wy) * 16
#
# With an orthographic camera at euler (60 deg, 0, 45 deg) and geometry placed
# at (X = wx, Y = -wy, Z = up), a world unit maps to 45.2548 px along both
# screen axes and 39.1918 px of screen height per unit of Z. Those two numbers
# are what tie the render to the grid; everything else follows from them.
# ---------------------------------------------------------------------------
import bpy
import bmesh
import json
import math
import os
import random
import sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)          # so the figure modules can be imported
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, 'assets', 'buildings')
LOOKS = os.path.join(ROOT, 'tools', 'looks.json')

# --- projection constants (see header) --------------------------------------
PX_PER_UNIT = 32.0 / (math.cos(math.radians(45)))      # 45.2548
PX_PER_Z = PX_PER_UNIT * math.sin(math.radians(60))    # 39.1918
SS = 2                                                  # supersampling factor
MARGIN = 10                                             # px of padding, pre-SS

# Screen pixels per unit of the game's own height scale. The catalogue stores
# heights in canvas pixels, so a building of `height` px becomes this tall.
Z_PER_PX = 1.0 / PX_PER_Z

# --- palettes ---------------------------------------------------------------
MAT_COLOR = {
    'timber':    ((0.62, 0.48, 0.29), (0.44, 0.33, 0.19)),
    'darkwood':  ((0.42, 0.33, 0.21), (0.28, 0.21, 0.13)),
    'brick':     ((0.58, 0.29, 0.20), (0.40, 0.19, 0.13)),
    'stone':     ((0.66, 0.62, 0.53), (0.46, 0.43, 0.36)),
    'paleStone': ((0.78, 0.74, 0.64), (0.56, 0.53, 0.45)),
    'sooty':     ((0.39, 0.37, 0.35), (0.24, 0.23, 0.22)),
    'plaster':   ((0.82, 0.76, 0.65), (0.60, 0.55, 0.46)),
    'marble':    ((0.86, 0.84, 0.78), (0.66, 0.64, 0.58)),
}
ROOF_COLOR = {
    'thatch':  (0.52, 0.40, 0.16),
    'tile':    (0.60, 0.24, 0.15),
    'slate':   (0.24, 0.27, 0.33),
    'shingle': (0.42, 0.28, 0.15),
    'lead':    (0.38, 0.42, 0.47),
    'copper':  (0.20, 0.46, 0.38),
    'none':    None,
}
EXTRA = {
    'wood':   (0.42, 0.28, 0.14),
    'metal':  (0.60, 0.63, 0.68),
    'dark':   (0.14, 0.12, 0.10),
    'glow':   (1.00, 0.52, 0.14),
    'white':  (0.88, 0.86, 0.80),
    'gold':   (0.85, 0.68, 0.20),
    'green':  (0.30, 0.48, 0.20),
    'crop':   (0.78, 0.66, 0.24),
    'earth':  (0.34, 0.26, 0.16),
    'cloth':  (0.80, 0.74, 0.62),
    'water':  (0.20, 0.36, 0.50),
}

_materials = {}


def mat(name, rgb, rough=0.85, emit=0.0):
    key = (name, rgb, emit)
    if key in _materials:
        return _materials[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.15
    if emit > 0:
        bsdf.inputs['Emission Color'].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit
    _materials[key] = m
    return m


# ---------------------------------------------------------------------------
# geometry helpers -- meshes are built from vertex/face lists directly, which
# is far quicker in a background render than going through bpy.ops
# ---------------------------------------------------------------------------
def mesh_from(name, verts, faces, material):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.polygons.foreach_set('use_smooth', [False] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(material)
    bpy.context.collection.objects.link(obj)
    return obj


def box(name, cx, cy, z0, z1, sx, sy, material):
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx - hx, cy - hy, z1), (cx + hx, cy - hy, z1), (cx + hx, cy + hy, z1), (cx - hx, cy + hy, z1)]
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_from(name, v, f, material)


def gable(name, cx, cy, z0, z1, sx, sy, ridge, material):
    """Ridge roof running along the Y axis."""
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx, cy - hy, z1 + ridge), (cx, cy + hy, z1 + ridge)]
    f = [(0, 1, 2, 3), (0, 1, 4), (2, 3, 5), (0, 4, 5, 3), (1, 2, 5, 4)]
    return mesh_from(name, v, f, material)


def pyramid(name, cx, cy, z0, z1, sx, sy, material):
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx, cy, z1)]
    f = [(0, 1, 2, 3), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    return mesh_from(name, v, f, material)


def cyl(name, cx, cy, z0, z1, r, material, seg=16, r_top=None):
    rt = r if r_top is None else r_top
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v.append((cx + math.cos(a) * r, cy + math.sin(a) * r, z0))
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v.append((cx + math.cos(a) * rt, cy + math.sin(a) * rt, z1))
    for i in range(seg):
        j = (i + 1) % seg
        f.append((i, j, seg + j, seg + i))
    f.append(tuple(range(seg)))
    f.append(tuple(range(2 * seg - 1, seg - 1, -1)))
    return mesh_from(name, v, f, material)


def cone(name, cx, cy, z0, z1, r, material, seg=16):
    return cyl(name, cx, cy, z0, z1, r, material, seg, r_top=0.001)


def dome(name, cx, cy, z0, r, material, seg=16, rings=5):
    v, f = [], []
    for ring in range(rings + 1):
        t = ring / float(rings)
        rr = r * math.cos(t * math.pi / 2)
        zz = z0 + r * math.sin(t * math.pi / 2)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr, zz))
    for ring in range(rings):
        for i in range(seg):
            j = (i + 1) % seg
            a0 = ring * seg + i
            b0 = ring * seg + j
            a1 = (ring + 1) * seg + i
            b1 = (ring + 1) * seg + j
            f.append((a0, b0, b1, a1))
    return mesh_from(name, v, f, material)


def wedge(name, cx, cy, z0, z1, sx, sy, material):
    """A lean-to / hill shape: high on -Y, sloping to 0 on +Y."""
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx - hx, cy - hy, z1), (cx + hx, cy - hy, z1)]
    f = [(0, 1, 2, 3), (0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5)]
    return mesh_from(name, v, f, material)


# ---------------------------------------------------------------------------
# base shapes -- one per LOOK.shape, working in tile units (1 unit = 1 tile)
# ---------------------------------------------------------------------------
def build_shape(spec, wall, wall2, roof_rgb):
    """Build the structure centred on the origin.

    Returns a description the props need: the apex, the height of the wall
    top (where battlements and chimneys belong -- not the same thing once a
    roof or a turret is involved) and the body footprint.
    """
    w, d = float(spec['w']), float(spec['h'])
    hz = max(0.16, spec['height'] * Z_PER_PX * 1.40)   # tall enough to read, not so tall
                                                       # that neighbours vanish behind it
    shape = spec['shape']
    sx, sy = w * 0.78, d * 0.78              # inset so the building sits on its tile
    apex = hz
    geo = {'wallTop': hz, 'bw': sx, 'bd': sy}

    if shape == 'field':
        box('field', 0, 0, 0, 0.02, w, d, mat('soil', EXTRA['earth'], 0.95))
        geo['apex'] = 0.05
        geo['wallTop'] = 0.02
        return geo

    if shape in ('gable', 'long', 'hall'):
        ridge = (0.16 if shape == 'long' else 0.26 if shape == 'hall' else 0.20) * min(w, d)
        box('walls', 0, 0, 0, hz, sx, sy, wall)
        gable('roof', 0, 0, hz, hz, sx * 1.10, sy * 1.10, ridge, tex_mat('roof_' + spec['roof'], spec['roof'], roof_rgb))
        apex = hz + ridge

    elif shape == 'box':
        box('walls', 0, 0, 0, hz, sx, sy, wall)
        if roof_rgb:
            r = 0.20 * min(w, d)
            pyramid('roof', 0, 0, hz, hz + r, sx * 1.12, sy * 1.12, tex_mat('roof_' + spec['roof'], spec['roof'], roof_rgb))
            apex = hz + r

    elif shape == 'tent':
        top = hz + 0.45 * min(w, d)
        cone('tent', 0, 0, 0, top, min(sx, sy) * 0.62,
             tex_mat('roof_' + spec['roof'], spec['roof'], roof_rgb or (0.5, 0.4, 0.18)), seg=12)
        apex = top

    elif shape == 'round':
        r = min(sx, sy) * 0.44
        cyl('tower', 0, 0, 0, hz, r, wall, seg=20, r_top=r * 0.88)
        if roof_rgb:
            cone('roof', 0, 0, hz, hz + r * 1.15, r * 1.05, tex_mat('roof_' + spec['roof'], spec['roof'], roof_rgb), seg=20)
            apex = hz + r * 1.15

    elif shape == 'tower':
        r = min(sx, sy) * 0.34
        box('tower', 0, 0, 0, hz, r * 2, r * 2, wall)
        geo['bw'] = geo['bd'] = r * 2
        if roof_rgb:
            pyramid('roof', 0, 0, hz, hz + r * 1.5, r * 2.3, r * 2.3, tex_mat('roof_' + spec['roof'], spec['roof'], roof_rgb))
            apex = hz + r * 1.5

    elif shape == 'keep':
        box('keep', 0, 0, 0, hz, sx * 0.80, sy * 0.80, wall)
        for ox, oy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            box('turret', ox * sx * 0.40, oy * sy * 0.40, 0, hz * 1.18,
                sx * 0.22, sy * 0.22, wall2)
        apex = hz * 1.18
        geo['bw'], geo['bd'] = sx * 0.80, sy * 0.80

    elif shape == 'wall':
        box('wall', 0, 0, 0, hz, sx, sy, wall)

    elif shape == 'gate':
        box('l', -sx * 0.32, 0, 0, hz, sx * 0.34, sy, wall)
        box('r', sx * 0.32, 0, 0, hz, sx * 0.34, sy, wall)
        box('top', 0, 0, hz * 0.72, hz, sx, sy * 0.9, wall2)

    elif shape == 'yard':
        box('ground', 0, 0, 0, 0.03, w, d, mat('yard', EXTRA['earth'], 0.95))
        box('back', 0, -sy * 0.46, 0, hz, sx, sy * 0.10, wall)
        box('side', -sx * 0.46, 0, 0, hz, sx * 0.10, sy, wall2)

    elif shape == 'mine':
        wedge('hill', 0, 0, 0, hz, sx, sy, wall)
        box('adit', 0, sy * 0.34, 0, hz * 0.40, sx * 0.26, sy * 0.4,
            mat('adit', EXTRA['dark'], 0.95))

    elif shape == 'dock':
        box('deck', 0, 0, 0, 0.10, w, d, mat('deck', EXTRA['wood'], 0.9))
        for ox in (-0.36, 0.36):
            for oy in (-0.36, 0.36):
                box('pile', ox * w, oy * d, -0.25, 0.10, 0.10, 0.10,
                    mat('pile', EXTRA['wood'], 0.9))
        if hz > 0.2:
            box('hut', 0, -d * 0.16, 0.10, hz, sx * 0.58, sy * 0.58, wall)
            if roof_rgb:
                gable('hutroof', 0, -d * 0.16, hz, hz, sx * 0.66, sy * 0.66,
                      0.18 * min(w, d), tex_mat('roof_' + spec['roof'], spec['roof'], roof_rgb))
                apex = hz + 0.18 * min(w, d)

    elif shape == 'obelisk':
        cyl('base', 0, 0, 0, 0.12, min(sx, sy) * 0.34, wall2, seg=4)
        cyl('shaft', 0, 0, 0.12, hz, min(sx, sy) * 0.15, wall, seg=4,
            r_top=min(sx, sy) * 0.06)
        cone('tip', 0, 0, hz, hz + 0.22, min(sx, sy) * 0.07,
             mat('gold', EXTRA['gold'], 0.35), seg=4)
        apex = hz + 0.22

    else:
        box('walls', 0, 0, 0, hz, sx, sy, wall)

    geo['apex'] = apex
    return geo


# ---------------------------------------------------------------------------
# props -- the pieces that say what the building is for
# ---------------------------------------------------------------------------
def P_chimney(s, geo, big=False):
    apex = geo['wallTop']
    w, d = float(s['w']), float(s['h'])
    r = 0.15 if big else 0.11
    h = apex + (0.72 if big else 0.48)
    box('chimney', w * 0.24, -d * 0.18, apex * 0.55, h, r * 2, r * 2,
        mat('brick', MAT_COLOR['brick'][0]))
    box('cap', w * 0.24, -d * 0.18, h, h + 0.05, r * 2.6, r * 2.6,
        mat('cap', MAT_COLOR['sooty'][1]))


def P_kiln(s, geo, big=False):
    r = (0.42 if big else 0.26) * min(float(s['w']), float(s['h']))
    dome('kiln', 0, 0, 0.02, r, mat('kiln', MAT_COLOR['brick'][0]))
    box('mouth', 0, r * 0.86, 0.04, r * 0.5, r * 0.5, r * 0.3,
        mat('glow', EXTRA['glow'], 0.4, emit=2.5))


def P_windmill(s, geo):
    """A sail cross on the front of the cap.

    Four solid white panels centred on the apex read as a giant plus sign
    hovering over the tower, not as a mill. Real sails are latticed frames on
    a horizontal axle set into the front of the cap, so build them that way.
    """
    apex = geo['apex']
    w, d = float(s['w']), float(s['h'])
    r = 0.36 * min(w, d)
    hub_y = -d * 0.42
    hub_z = apex - r * 0.25
    frame = tex_mat('sailframe', 'timber', (0.42, 0.30, 0.17))
    canvas = tex_mat('sailcanvas', 'plaster', (0.80, 0.77, 0.70))

    box('axle', 0, hub_y + 0.10, hub_z - 0.045, hub_z + 0.045, 0.09, 0.28, frame)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        L = r * 1.5
        # the spar
        o = box('spar', 0, 0, -0.03, L, 0.055, 0.05, frame)
        o.location = (0, hub_y, hub_z)
        o.rotation_euler = Euler((0, a, 0))
        # three slats of canvas along it, leaving the frame visible
        for k in range(3):
            t = 0.30 + k * 0.24
            sl = box('slat', 0, 0, 0, L * 0.20, r * 0.30, 0.025, canvas)
            sl.location = (math.sin(a) * L * t, hub_y - 0.03, hub_z + math.cos(a) * L * t)
            sl.rotation_euler = Euler((0, a, 0))


def P_waterwheel(s, geo):
    r = 0.34 * min(float(s['w']), float(s['h']))
    o = cyl('wheel', 0, 0, -r * 0.12, r * 0.12, r, mat('wood', EXTRA['wood']), seg=14)
    o.rotation_euler = Euler((0, math.pi / 2, 0))
    o.location = (-float(s['w']) * 0.44, -float(s['h']) * 0.10, r * 0.9)


def P_headframe(s, geo):
    apex = geo['apex']
    h = apex + 0.55
    for ox in (-0.20, 0.20):
        box('leg', ox, 0, 0, h, 0.06, 0.06, mat('wood', EXTRA['wood']))
    box('top', 0, 0, h, h + 0.07, 0.5, 0.12, mat('wood', EXTRA['wood']))
    o = cyl('wheel', 0, 0, -0.02, 0.02, 0.14, mat('metal', EXTRA['metal'], 0.5), seg=12)
    o.rotation_euler = Euler((math.pi / 2, 0, 0))
    o.location = (0, 0, h + 0.12)


def P_steeple(s, geo, twin=False):
    apex = geo['wallTop']
    d = float(s['h'])
    xs = (-0.30 * float(s['w']), 0.30 * float(s['w'])) if twin else (0.0,)
    for x in xs:
        top = apex + 0.70
        box('spirebase', x, -d * 0.34, 0, top, 0.28, 0.28,
            mat('pale', MAT_COLOR['paleStone'][0]))
        cone('spire', x, -d * 0.34, top, top + 0.55, 0.19,
             mat('slate', ROOF_COLOR['slate']), seg=8)
        box('cross_v', x, -d * 0.34, top + 0.55, top + 0.82, 0.04, 0.04,
            mat('gold', EXTRA['gold'], 0.35))
        box('cross_h', x, -d * 0.34, top + 0.70, top + 0.74, 0.17, 0.04,
            mat('gold', EXTRA['gold'], 0.35))


def P_dome(s, geo):
    apex = geo['apex']
    dome('dome', 0, 0, apex, 0.40 * min(float(s['w']), float(s['h'])),
         mat('copper', ROOF_COLOR['copper'], 0.5))


def P_columns(s, geo):
    apex = geo['wallTop']
    w, d = float(s['w']), float(s['h'])
    for i in range(4):
        x = -w * 0.34 + i * (w * 0.68 / 3)
        cyl('col', x, -d * 0.42, 0, apex * 0.92, 0.07,
            mat('marble', MAT_COLOR['marble'][0]), seg=10)


def P_battlement(s, geo):
    # on the wall top, not the apex: a keep's turrets stand higher than its
    # walls, and crenels placed at the apex simply float in mid-air
    w, d = geo['bw'], geo['bd']
    z = geo['wallTop']
    n = max(3, int(round(w * 1.6)))
    m = mat('crenel', MAT_COLOR['stone'][0])
    for i in range(n):
        t = -0.5 + (i + 0.5) / n
        box('c', t * w, -d / 2, z, z + 0.16, w / n * 0.55, 0.10, m)
        box('c', t * w, d / 2, z, z + 0.16, w / n * 0.55, 0.10, m)
        box('c', -w / 2, t * d, z, z + 0.16, 0.10, d / n * 0.55, m)
        box('c', w / 2, t * d, z, z + 0.16, 0.10, d / n * 0.55, m)


def P_crane(s, geo):
    apex = geo['wallTop']
    w = float(s['w'])
    box('mast', -w * 0.34, 0, 0, apex + 0.7, 0.08, 0.08, mat('wood', EXTRA['wood']))
    box('jib', -w * 0.34 + 0.30, 0, apex + 0.58, apex + 0.66, 0.70, 0.07,
        mat('wood', EXTRA['wood']))


def P_mast(s, geo):
    apex = geo['wallTop']
    box('mast', 0, 0, 0.10, apex + 0.90, 0.07, 0.07, mat('wood', EXTRA['wood']))
    box('yard', 0, 0, apex + 0.62, apex + 0.68, 0.06, 0.70, mat('wood', EXTRA['wood']))


def P_logs(s, geo):
    w, d = float(s['w']), float(s['h'])
    m = mat('log', EXTRA['wood'])
    for r in range(2):
        for c in range(3 - r):
            o = cyl('log', 0, 0, -0.22, 0.22, 0.085, m, seg=8)
            o.rotation_euler = Euler((math.pi / 2, 0, 0))
            o.location = (-w * 0.26 + c * 0.20 + r * 0.10, -d * 0.32, 0.10 + r * 0.17)


def P_barrels(s, geo):
    m = mat('barrel', EXTRA['wood'])
    for i in range(3):
        cyl('barrel', -0.28 + i * 0.28, -float(s['h']) * 0.32, 0.02, 0.26, 0.11, m, seg=10)


def P_crates(s, geo):
    m = mat('crate', (0.50, 0.38, 0.22))
    for i in range(2):
        box('crate', -0.22 + i * 0.34, -float(s['h']) * 0.32, 0.02, 0.24, 0.22, 0.22, m)


def P_anvil(s, geo):
    x, y = float(s['w']) * 0.30, -float(s['h']) * 0.30
    box('block', x, y, 0.0, 0.14, 0.16, 0.16, mat('wood', EXTRA['wood']))
    box('anvil', x, y, 0.14, 0.22, 0.20, 0.10, mat('metal', EXTRA['metal'], 0.5))


def P_field(s, geo, kind):
    w, d = float(s['w']), float(s['h'])
    col = {'wheat': EXTRA['crop'], 'vines': (0.36, 0.22, 0.42),
           'poles': (0.45, 0.55, 0.22), 'herbs': EXTRA['green'],
           'flax': (0.62, 0.70, 0.35), 'trees': EXTRA['green']}.get(kind, EXTRA['crop'])
    m = mat('crop_' + kind, col, 0.95)
    n = 5
    for i in range(n):
        for j in range(n):
            x = -w * 0.38 + i * (w * 0.76 / (n - 1))
            y = -d * 0.38 + j * (d * 0.76 / (n - 1))
            if kind == 'trees':
                cyl('trunk', x, y, 0, 0.16, 0.03, mat('wood', EXTRA['wood']), seg=6)
                dome('crown', x, y, 0.16, 0.16, m, seg=8, rings=3)
            elif kind == 'poles':
                box('pole', x, y, 0, 0.34, 0.03, 0.03, mat('wood', EXTRA['wood']))
                box('vine', x, y, 0.06, 0.32, 0.07, 0.07, m)
            else:
                box('crop', x, y, 0.02, 0.20, 0.07, 0.07, m)


def P_pen(s, geo):
    w, d = float(s['w']), float(s['h'])
    m = mat('fence', EXTRA['wood'])
    for i in range(5):
        t = -0.42 + i * 0.21
        box('post', t * w, -d * 0.42, 0, 0.18, 0.04, 0.04, m)
        box('post', t * w, d * 0.42, 0, 0.18, 0.04, 0.04, m)
        box('post', -w * 0.42, t * d, 0, 0.18, 0.04, 0.04, m)
        box('post', w * 0.42, t * d, 0, 0.18, 0.04, 0.04, m)


def P_targets(s, geo):
    for i in range(3):
        o = cyl('target', 0, 0, -0.06, 0.06, 0.13,
                mat('straw', (0.72, 0.62, 0.34), 0.95), seg=10)
        o.rotation_euler = Euler((math.pi / 2, 0, 0))
        o.location = (-0.34 + i * 0.34, -float(s['h']) * 0.34, 0.24)


def P_well(s, geo):
    cyl('rim', 0, 0, 0, 0.16, 0.22, mat('stone', MAT_COLOR['stone'][0]), seg=12)
    for ox in (-0.18, 0.18):
        box('post', ox, 0, 0.16, 0.55, 0.05, 0.05, mat('wood', EXTRA['wood']))
    gable('roof', 0, 0, 0.55, 0.55, 0.55, 0.35, 0.16, mat('roof', ROOF_COLOR['shingle']))


def P_lantern(s, geo):
    apex = geo['apex']
    box('lamp', 0, 0, apex, apex + 0.30, 0.28, 0.28,
        mat('lampglass', (1.0, 0.88, 0.55), 0.3, emit=3.0))
    cone('cap', 0, 0, apex + 0.30, apex + 0.48, 0.20,
         mat('slate', ROOF_COLOR['slate']), seg=8)


def P_statue(s, geo):
    apex = geo['apex']
    cyl('plinth', 0, 0, apex, apex + 0.16, 0.16,
        mat('marble', MAT_COLOR['marble'][0]), seg=8)
    box('figure', 0, 0, apex + 0.16, apex + 0.50, 0.10, 0.10,
        mat('marble', MAT_COLOR['marble'][0]))


def P_orecart(s, geo):
    box('cart', float(s['w']) * 0.30, -float(s['h']) * 0.30, 0.04, 0.20, 0.24, 0.16,
        mat('cart', (0.30, 0.25, 0.18)))


def P_oven(s, geo):
    # against the outside of the visible wall, not buried inside the building
    y = -float(s['h']) * 0.50
    dome('oven', 0, y, 0.02, 0.30, tex_mat('ovenbrick', 'brick', (0.56, 0.30, 0.20)))
    box('mouth', 0, y - 0.24, 0.04, 0.20, 0.20, 0.12,
        mat('glow', EXTRA['glow'], 0.4, emit=3.0))
    box('hood', 0, y, 0.30, 0.46, 0.22, 0.22,
        tex_mat('ovenbrick2', 'brick', (0.48, 0.26, 0.17)))


def P_furnace(s, geo):
    box('furnace', 0, -float(s['h']) * 0.50, 0.02, 0.34, 0.26, 0.18,
        mat('glow', EXTRA['glow'], 0.4, emit=2.2))


def P_slipway(s, geo):
    w, d = float(s['w']), float(s['h'])
    wedge('slip', 0, d * 0.20, 0, 0.22, w * 0.70, d * 0.50, mat('wood', EXTRA['wood']))


def P_rubble(s, geo):
    m = mat('rubble', MAT_COLOR['stone'][1])
    for i in range(5):
        a = i * 1.3
        box('rock', math.cos(a) * 0.34, math.sin(a) * 0.30 + float(s['h']) * 0.18,
            0.0, 0.13, 0.16, 0.16, m)


def P_saltpans(s, geo):
    w, d = float(s['w']), float(s['h'])
    m = mat('brine', EXTRA['water'], 0.25)
    for i in range(2):
        for j in range(2):
            box('pan', (-0.22 + i * 0.44) * w, (-0.22 + j * 0.44) * d, 0.02, 0.08,
                w * 0.34, d * 0.34, m)


def P_charmound(s, geo):
    dome('mound', 0, 0, 0.02, 0.42 * min(float(s['w']), float(s['h'])),
         mat('char', (0.16, 0.15, 0.14), 0.95))


def P_hiderack(s, geo):
    d = -float(s['h'])
    for ox in (-0.26, 0.26):
        box('post', ox, d * 0.30, 0, 0.42, 0.04, 0.04, mat('wood', EXTRA['wood']))
    box('bar', 0, d * 0.30, 0.40, 0.44, 0.56, 0.04, mat('wood', EXTRA['wood']))
    for i in range(2):
        box('hide', -0.13 + i * 0.26, d * 0.30, 0.14, 0.40, 0.18, 0.02,
            mat('hide', (0.55, 0.42, 0.26), 0.95))


def P_clothline(s, geo):
    d = -float(s['h'])
    for i in range(3):
        box('cloth', -0.24 + i * 0.24, d * 0.34, 0.18, 0.42, 0.16, 0.02,
            mat('linen', EXTRA['cloth'], 0.95))


def P_stalls(s, geo):
    w, d = float(s['w']), float(s['h'])
    cols = [(0.52, 0.28, 0.24), (0.28, 0.34, 0.48), (0.54, 0.46, 0.26)]
    for i in range(3):
        x = (-0.28 + i * 0.28) * w
        box('table', x, -d * 0.12, 0, 0.20, w * 0.22, d * 0.28, mat('wood', EXTRA['wood']))
        pyramid('awning', x, -d * 0.12, 0.28, 0.46, w * 0.28, d * 0.34,
                mat('awning%d' % i, cols[i], 0.9))


PROP_FN = {
    'chimney': lambda s, g: P_chimney(s, g, False),
    'chimneyBig': lambda s, g: P_chimney(s, g, True),
    'kilnSmall': lambda s, g: P_kiln(s, g, False),
    'kilnBig': lambda s, g: P_kiln(s, g, True),
    'windmill': P_windmill,
    'waterWheel': P_waterwheel,
    'headFrame': P_headframe,
    'steeple': lambda s, g: P_steeple(s, g, False),
    'twinSteeples': lambda s, g: P_steeple(s, g, True),
    'dome': P_dome,
    'columns': P_columns,
    'battlement': P_battlement,
    'crane': P_crane,
    'mast': P_mast,
    'slipway': P_slipway,
    'logs': P_logs,
    'plankStack': P_logs,
    'barrels': P_barrels,
    'crates': P_crates,
    'sacks': P_crates,
    'anvil': P_anvil,
    'pen': P_pen,
    'paddock': P_pen,
    'targets': P_targets,
    'wellHead': P_well,
    'lantern': P_lantern,
    'statue': P_statue,
    'oreCart': P_orecart,
    'ovenMouth': P_oven,
    'furnaceGlow': P_furnace,
    'rubble': P_rubble,
    'saltPans': P_saltpans,
    'charMound': P_charmound,
    'hideRack': P_hiderack,
    'fishRack': P_hiderack,
    'clothLine': P_clothline,
    'bigSail': P_clothline,
    'stalls': P_stalls,
    'cropWheat': lambda s, g: P_field(s, g, 'wheat'),
    'cropVines': lambda s, g: P_field(s, g, 'vines'),
    'cropPoles': lambda s, g: P_field(s, g, 'poles'),
    'cropHerbs': lambda s, g: P_field(s, g, 'herbs'),
    'cropFlax': lambda s, g: P_field(s, g, 'flax'),
    'cropTrees': lambda s, g: P_field(s, g, 'trees'),
}


# ---------------------------------------------------------------------------
# Procedural surfaces.
#
# Flat colour reads as a toy at this size. Each material gets a node graph that
# breaks the surface up -- courses of stone, rows of roof tiles, the strands of
# a thatch, the grain of sawn timber -- plus a bump so the sun catches it. All
# of it is driven from object coordinates, so the pattern scale stays the same
# whether it is a hut or a cathedral.
# ---------------------------------------------------------------------------
def _objcoord(nt):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    return tc.outputs['Object']


def _mixrgb(nt, fac, c1, c2):
    mx = nt.nodes.new('ShaderNodeMixRGB')
    mx.inputs['Color1'].default_value = (c1[0], c1[1], c1[2], 1)
    mx.inputs['Color2'].default_value = (c2[0], c2[1], c2[2], 1)
    nt.links.new(fac, mx.inputs['Fac'])
    return mx


def _wallcoord(nt, co):
    """Horizontal distance and height -- the two axes a course actually runs
    along on a wall."""
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(co, sep.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath')
    mx.operation = 'MULTIPLY'
    mx.inputs[1].default_value = 0.6
    my = nt.nodes.new('ShaderNodeMath')
    my.operation = 'MULTIPLY'
    my.inputs[1].default_value = 0.8
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'ADD'
    nt.links.new(sep.outputs['X'], mx.inputs[0])
    nt.links.new(sep.outputs['Y'], my.inputs[0])
    nt.links.new(mx.outputs[0], add.inputs[0])
    nt.links.new(my.outputs[0], add.inputs[1])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(add.outputs[0], comb.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb.inputs['Y'])
    return comb.outputs['Vector']


def _flatness(nt):
    """1 on a floor, 0 on a wall -- how upward-facing the surface is."""
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sep.inputs['Vector'])
    ab = nt.nodes.new('ShaderNodeMath')
    ab.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs['Z'], ab.inputs[0])
    sharp = nt.nodes.new('ShaderNodeMapRange')  # snap the blend to the faces
    sharp.interpolation_type = 'SMOOTHSTEP'     # instead of smearing it
    sharp.inputs['From Min'].default_value = 0.45
    sharp.inputs['From Max'].default_value = 0.75
    nt.links.new(ab.outputs[0], sharp.inputs['Value'])
    return sharp.outputs['Result']


def _masonry(nt, co, setup):
    """A course pattern that is right on a wall and right on a pavement.

    The brick node reads the x and y of the vector it is handed, so on a flat
    wall -- where one of the two never changes -- every course collapses into
    a vertical stripe, and a stone church came out looking like a palisade.
    Feeding it horizontal-distance and height fixes the walls and breaks the
    pavements instead, which is the same bug the other way up. So both are
    built and blended by how far the surface faces the sky.
    """
    outs = []
    for vec in (_wallcoord(nt, co), co):
        b = nt.nodes.new('ShaderNodeTexBrick')
        setup(b)
        nt.links.new(vec, b.inputs['Vector'])
        outs.append(b)
    fac = _flatness(nt)
    col = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(fac, col.inputs['Fac'])
    nt.links.new(outs[0].outputs['Color'], col.inputs['Color1'])
    nt.links.new(outs[1].outputs['Color'], col.inputs['Color2'])
    hgt = nt.nodes.new('ShaderNodeMix')
    hgt.data_type = 'FLOAT'
    nt.links.new(fac, hgt.inputs['Factor'])
    nt.links.new(outs[0].outputs['Fac'], hgt.inputs[2])
    nt.links.new(outs[1].outputs['Fac'], hgt.inputs[3])
    return col.outputs['Color'], hgt.outputs['Result']


def _addbump(nt, bsdf, height_out, strength):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = 0.07
    nt.links.new(height_out, b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])


def _sh(rgb, f):
    return (max(0.0, min(1.0, rgb[0] * f)),
            max(0.0, min(1.0, rgb[1] * f)),
            max(0.0, min(1.0, rgb[2] * f)))


_tex_cache = {}


def tex_mat(name, kind, rgb):
    if rgb is None:
        return mat(name, (0.5, 0.5, 0.5))
    key = (kind, tuple(rgb))
    if key in _tex_cache:
        return _tex_cache[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.88
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.12
    co = _objcoord(nt)

    if kind in ('brick', 'stone', 'paleStone', 'marble'):
        def _course(brick, kind=kind, rgb=rgb):
            brick.offset = 0.5
            if kind == 'brick':
                brick.inputs['Scale'].default_value = 14.0
                brick.inputs['Mortar Size'].default_value = 0.020
                brick.inputs['Brick Width'].default_value = 0.55
                brick.inputs['Row Height'].default_value = 0.26
            else:
                brick.inputs['Scale'].default_value = 5.5
                brick.inputs['Mortar Size'].default_value = 0.016
                brick.inputs['Brick Width'].default_value = 0.85
                brick.inputs['Row Height'].default_value = 0.42
            brick.inputs['Color1'].default_value = _sh(rgb, 1.16) + (1,)
            brick.inputs['Color2'].default_value = _sh(rgb, 0.78) + (1,)
            brick.inputs['Mortar'].default_value = _sh(rgb, 0.62) + (1,)
            brick.inputs['Bias'].default_value = -0.15
        colour, height = _masonry(nt, co, _course)
        nt.links.new(colour, bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, height, 1.0)

    elif kind in ('tile', 'slate', 'lead', 'copper', 'shingle'):
        brick = nt.nodes.new('ShaderNodeTexBrick')
        brick.inputs['Scale'].default_value = 22.0
        brick.inputs['Mortar Size'].default_value = 0.028
        brick.inputs['Brick Width'].default_value = 0.34
        brick.inputs['Row Height'].default_value = 0.22
        brick.offset = 0.5
        brick.inputs['Color1'].default_value = _sh(rgb, 1.22) + (1,)
        brick.inputs['Color2'].default_value = _sh(rgb, 0.74) + (1,)
        brick.inputs['Mortar'].default_value = _sh(rgb, 0.70) + (1,)
        nt.links.new(co, brick.inputs['Vector'])
        nt.links.new(brick.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, brick.outputs['Fac'], 0.85)

    elif kind == 'thatch':
        wave = nt.nodes.new('ShaderNodeTexWave')
        wave.wave_type = 'BANDS'
        wave.bands_direction = 'Z'
        wave.inputs['Scale'].default_value = 26.0
        wave.inputs['Distortion'].default_value = 9.0
        wave.inputs['Detail'].default_value = 4.0
        nt.links.new(co, wave.inputs['Vector'])
        mx = _mixrgb(nt, wave.outputs['Fac'], _sh(rgb, 1.18), _sh(rgb, 0.72))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, wave.outputs['Fac'], 1.0)
        bsdf.inputs['Roughness'].default_value = 0.98

    elif kind in ('timber', 'darkwood', 'wood'):
        wave = nt.nodes.new('ShaderNodeTexWave')
        wave.wave_type = 'BANDS'
        wave.bands_direction = 'Z'
        wave.inputs['Scale'].default_value = 9.0
        wave.inputs['Distortion'].default_value = 2.0
        wave.inputs['Detail'].default_value = 3.0
        nt.links.new(co, wave.inputs['Vector'])
        mx = _mixrgb(nt, wave.outputs['Fac'], _sh(rgb, 1.10), _sh(rgb, 0.82))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, wave.outputs['Fac'], 0.7)

    elif kind == 'sooty':
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 12.0
        noise.inputs['Detail'].default_value = 6.0
        nt.links.new(co, noise.inputs['Vector'])
        mx = _mixrgb(nt, noise.outputs['Fac'], _sh(rgb, 1.15), _sh(rgb, 0.70))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, noise.outputs['Fac'], 0.35)

    elif kind == 'fleece':
        # Wolle ist nicht gestreift, sondern geklumpt: eine feine, kontrastreiche
        # Voronoi-Kraeuselung mit kraeftigem Bump, damit die Sonne die einzelnen
        # Locken fasst und ein Schaf bei 24 px nicht als weisser Kiesel liest.
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.feature = 'F1'
        vor.inputs['Scale'].default_value = 34.0
        vor.inputs['Randomness'].default_value = 1.0
        nt.links.new(co, vor.inputs['Vector'])
        mx = _mixrgb(nt, vor.outputs['Distance'], _sh(rgb, 0.66), _sh(rgb, 1.20))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, vor.outputs['Distance'], 1.30)
        bsdf.inputs['Roughness'].default_value = 1.0

    elif kind == 'fur':
        # Kurzes Fell: viel feiner als 'sooty', damit die Flanke eines Rehs
        # lebendig wirkt, ohne dass die Flecken beim Herunterskalieren zu
        # Schmutz werden.
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 38.0
        noise.inputs['Detail'].default_value = 8.0
        noise.inputs['Roughness'].default_value = 0.75
        nt.links.new(co, noise.inputs['Vector'])
        mx = _mixrgb(nt, noise.outputs['Fac'], _sh(rgb, 1.12), _sh(rgb, 0.84))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, noise.outputs['Fac'], 0.55)
        bsdf.inputs['Roughness'].default_value = 0.95

    else:                                    # plaster and anything unlisted
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 18.0
        noise.inputs['Detail'].default_value = 5.0
        nt.links.new(co, noise.inputs['Vector'])
        mx = _mixrgb(nt, noise.outputs['Fac'], _sh(rgb, 1.06), _sh(rgb, 0.90))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, noise.outputs['Fac'], 0.22)

    _tex_cache[key] = m
    return m


# ---------------------------------------------------------------------------
# Clutter -- the everyday objects that say what happens here. A bakery with
# flour sacks stacked by the door reads as a bakery even at sprite size.
# ---------------------------------------------------------------------------
def _front(spec):
    """Two spots beside the entrance, on the two faces the camera can see."""
    w, d = float(spec['w']), float(spec['h'])
    return (w * 0.54, -d * 0.08), (w * 0.10, -d * 0.54)


def C_sacks(spec, n=3, rgb=(0.80, 0.74, 0.58)):
    (x, y), _ = _front(spec)
    m = tex_mat('sackcloth', 'plaster', rgb)
    for i in range(n):
        cyl('sack', x, y + 0.24 - i * 0.22, 0.0, 0.20, 0.11, m, seg=8, r_top=0.07)
    if n > 2:
        cyl('sack', x - 0.20, y + 0.02, 0.20, 0.38, 0.10, m, seg=8, r_top=0.06)


def C_barrels(spec, n=3):
    (x, y), _ = _front(spec)
    m = tex_mat('barrelwood', 'timber', (0.44, 0.30, 0.16))
    for i in range(n):
        yy = y + 0.26 - i * 0.24
        cyl('barrel', x, yy, 0.0, 0.28, 0.12, m, seg=10)
        box('hoop', x, yy, 0.13, 0.16, 0.26, 0.26, mat('hoop', EXTRA['metal'], 0.45))


def C_crates(spec, n=3):
    _, (x, y) = _front(spec)
    m = tex_mat('cratewood', 'timber', (0.50, 0.38, 0.22))
    for i in range(n):
        box('crate', x + 0.26 * (i % 2), y - 0.22 * (i // 2), 0.0, 0.24, 0.22, 0.22, m)


def C_logpile(spec):
    (x, y), _ = _front(spec)
    m = tex_mat('logwood', 'timber', EXTRA['wood'])
    for r in range(3):
        for c in range(3 - r):
            o = cyl('log', 0, 0, -0.24, 0.24, 0.085, m, seg=8)
            o.rotation_euler = Euler((math.pi / 2, 0, 0))
            o.location = (x, y - 0.18 * c - 0.09 * r, 0.085 + r * 0.15)


def C_planks(spec):
    _, (x, y) = _front(spec)
    m = tex_mat('plankwood', 'timber', (0.66, 0.52, 0.30))
    for i in range(4):
        box('plank', x, y, 0.03 + i * 0.055, 0.075 + i * 0.055, 0.62, 0.26, m)


def C_bricks(spec):
    _, (x, y) = _front(spec)
    m = tex_mat('brickpile', 'brick', (0.62, 0.31, 0.21))
    for r in range(3):
        for c in range(3):
            box('brick', x - 0.16 + c * 0.16, y, 0.02 + r * 0.09, 0.09 + r * 0.09,
                0.14, 0.24, m)


def C_heap(spec, rgb):
    (x, y), _ = _front(spec)
    dome('heap', x, y, 0.0, 0.26, tex_mat('heap', 'sooty', rgb))


def C_hay(spec):
    _, (x, y) = _front(spec)
    m = tex_mat('haybale', 'thatch', (0.72, 0.60, 0.26))
    for i in range(2):
        o = cyl('bale', 0, 0, -0.16, 0.16, 0.19, m, seg=10)
        o.rotation_euler = Euler((0, math.pi / 2, 0))
        o.location = (x + i * 0.34, y, 0.19)


def C_cart(spec):
    (x, y), _ = _front(spec)
    m = tex_mat('cartwood', 'timber', (0.40, 0.29, 0.17))
    box('bed', x, y, 0.14, 0.30, 0.52, 0.30, m)
    for ox in (-0.18, 0.18):
        o = cyl('wheel', 0, 0, -0.03, 0.03, 0.14, m, seg=12)
        o.rotation_euler = Euler((math.pi / 2, 0, 0))
        o.location = (x + ox, y - 0.16, 0.14)
    box('shaft', x + 0.36, y, 0.20, 0.25, 0.30, 0.06, m)


def C_bench(spec):
    _, (x, y) = _front(spec)
    m = tex_mat('benchwood', 'timber', (0.46, 0.33, 0.19))
    box('seat', x, y, 0.16, 0.21, 0.50, 0.16, m)
    for ox in (-0.20, 0.20):
        box('leg', x + ox, y, 0.0, 0.16, 0.05, 0.14, m)


def C_firewood(spec):
    _, (x, y) = _front(spec)
    m = tex_mat('firewood', 'timber', EXTRA['wood'])
    for i in range(5):
        o = cyl('stick', 0, 0, -0.14, 0.14, 0.045, m, seg=6)
        o.rotation_euler = Euler((math.pi / 2, 0, 0.3 * i))
        o.location = (x - 0.10 + 0.05 * i, y, 0.05 + 0.05 * i)


def C_pots(spec):
    (x, y), _ = _front(spec)
    m = tex_mat('pottery', 'brick', (0.58, 0.32, 0.22))
    for i in range(3):
        cyl('pot', x - 0.12 + i * 0.16, y, 0.0, 0.16, 0.075, m, seg=10, r_top=0.05)


def C_bucket(spec):
    _, (x, y) = _front(spec)
    cyl('bucket', x, y, 0.0, 0.15, 0.09,
        tex_mat('bucketwood', 'timber', (0.44, 0.32, 0.18)), seg=10, r_top=0.10)


def C_toolrack(spec):
    (x, y), _ = _front(spec)
    m = tex_mat('rackwood', 'timber', (0.44, 0.32, 0.18))
    box('rack', x, y, 0.0, 0.46, 0.06, 0.44, m)
    for i in range(3):
        box('tool', x - 0.04, y - 0.16 + i * 0.16, 0.30, 0.52, 0.03, 0.05,
            mat('tooliron', EXTRA['metal'], 0.45))


def C_fishrack(spec):
    (x, y), _ = _front(spec)
    m = tex_mat('rackwood2', 'timber', (0.44, 0.32, 0.18))
    for ox in (-0.22, 0.22):
        box('post', x, y + ox, 0.0, 0.46, 0.05, 0.05, m)
    box('bar', x, y, 0.42, 0.46, 0.05, 0.50, m)
    for i in range(4):
        box('fish', x, y - 0.18 + i * 0.12, 0.24, 0.42, 0.03, 0.07,
            mat('fishskin', (0.58, 0.66, 0.72), 0.6))


def C_ropecoil(spec):
    _, (x, y) = _front(spec)
    o = cyl('coil', 0, 0, -0.05, 0.05, 0.18,
            tex_mat('ropefibre', 'thatch', (0.70, 0.62, 0.40)), seg=12, r_top=0.18)
    o.location = (x, y, 0.05)


def C_anvilset(spec):
    (x, y), _ = _front(spec)
    box('block', x, y, 0.0, 0.16, 0.18, 0.18,
        tex_mat('blockwood', 'timber', EXTRA['wood']))
    box('anvil', x, y, 0.16, 0.25, 0.22, 0.11, mat('anviliron', EXTRA['metal'], 0.42))
    C_heap(spec, (0.16, 0.15, 0.14))


CLUTTER = {
    'bakery':        [lambda s: C_sacks(s, 4), C_firewood],
    'mill':          [],          # build_mill sets out its own yard
    'hunter':        [],          # and so do the three epoch-0
    'gatherer':      [],          # working huts -- category clutter
    'lumberjack':    [],          # would land in the middle of the yard
    'brewery':       [C_barrels, lambda s: C_sacks(s, 2)],
    'winery':        [C_barrels, C_crates],
    'tavern':        [C_barrels, C_bench],
    'granary':       [lambda s: C_sacks(s, 4), C_cart],
    '_storehouse':    [C_crates, lambda s: C_sacks(s, 3)],
    'market':        [C_crates, C_barrels],
    'tradingpost':   [C_crates, lambda s: C_sacks(s, 3, (0.70, 0.46, 0.22))],
    '_lumberjack':    [C_logpile, C_toolrack],
    'sawmill':       [C_logpile, C_planks],
    'brickworks':    [],  # these four lay out their own yards, and the yard
    'ironsmelter':   [],  # is the whole of what each of them is
    'tannery':       [],
    'peatbog':       [],
    '_quarry':        [lambda s: C_heap(s, (0.62, 0.60, 0.56)), C_cart],
    'claypit':       [lambda s: C_heap(s, (0.58, 0.34, 0.22)), C_cart],
    'sandpit':       [lambda s: C_heap(s, (0.78, 0.68, 0.44)), C_cart],
    'coalmine':      [lambda s: C_heap(s, (0.14, 0.13, 0.12)), C_cart],
    'ironmine':      [lambda s: C_heap(s, (0.45, 0.32, 0.24)), C_cart],
    'coppermine':    [lambda s: C_heap(s, (0.42, 0.30, 0.20)), C_cart],
    'goldmine':      [lambda s: C_heap(s, (0.50, 0.42, 0.20)), C_cart],
    'charcoal':      [lambda s: C_heap(s, (0.16, 0.15, 0.14)), C_firewood],
    'pottery':       [C_pots, C_firewood],
    'coppersmelter': [lambda s: C_heap(s, (0.42, 0.30, 0.20)), C_crates],
    'goldsmelter':   [lambda s: C_heap(s, (0.50, 0.42, 0.20)), C_crates],
    'glassworks':    [lambda s: C_heap(s, (0.78, 0.68, 0.44)), C_crates],
    'toolmaker':     [C_anvilset, C_toolrack],
    'weaponsmith':   [C_anvilset, C_toolrack],
    'armorsmith':    [C_anvilset, C_crates],
    'blacksmith':    [],  # build_blacksmith lays out its own yard
    '_blacksmith':   [C_anvilset, C_toolrack],
    'weaver':        [C_crates, C_bench],
    'tailor':        [C_crates, C_bench],
    'ropery':        [C_ropecoil, C_crates],
    'sailmaker':     [C_ropecoil, C_crates],
    'papermill':     [C_crates, C_bucket],
    'bookbinder':    [C_crates, C_bench],
    'apothecary':    [C_pots, C_bench],
    'mint':          [C_crates, C_bench],
    'goldsmith':     [C_crates, C_bench],
    'butcher':       [C_barrels, C_bucket],
    'smokehouse':    [C_firewood, C_fishrack],
    'saltworks':     [lambda s: C_heap(s, (0.86, 0.86, 0.90)), C_bucket],
    '_fisher':        [C_fishrack, C_ropecoil],
    'fishingharbor': [C_fishrack, C_crates],
    'harbor':        [C_crates, C_ropecoil],
    'pier':          [C_ropecoil, C_crates],
    'shipyard':      [C_planks, C_ropecoil],
    'navalyard':     [C_planks, C_crates],
    '_hunter':        [C_firewood, C_bench],
    '_gatherer':      [C_crates, C_bucket],
    'cattlefarm':    [C_hay, C_cart],
    'sheepfarm':     [C_hay, C_bucket],
    'grainfarm':     [C_hay, C_cart],
    'stable':        [C_hay, C_bucket],
    'barracks':      [C_toolrack, C_bench],
    'archery':       [C_toolrack, C_bench],
    'siegeworkshop': [C_logpile, C_toolrack],
    'castle':        [C_crates, C_toolrack],
    'fortress':      [C_crates, C_toolrack],
    'house':         [C_firewood, C_bucket],
    'halftimber':    [C_firewood, C_bench],
    'townhouse':     [C_bench, C_pots],
    'villa':         [C_bench, C_pots],
    '_hut':           [C_firewood],
    'school':        [C_bench],
    'library':       [C_bench],
    'university':    [C_bench],
    'church':        [C_bench],
    'chapel':        [C_bench],
    'monastery':     [C_bench, C_bucket],
    'cathedral':     [C_bench],
    'hospital':      [C_bucket, C_crates],
    'bathhouse':     [C_bucket, C_bench],
    'firestation':   [C_bucket, C_cart],
    'courthouse':    [C_bench],
    'guildhall':     [C_crates, C_bench],
    'well':          [C_bucket],
    'sawmill':       [],  # these four lay out their own yards, which is
    'charcoal':      [],  # the whole of what they are
    'claypit':       [],
    'pottery':       [],
    'bakery':        [],  # build_bakery sets out its own flour and fuel
    'market':        [],  # build_market lays out its own square
    'towncenter':    [],  # build_towncenter likewise
    '_towncenter':   [C_crates, C_cart],
    'shrine':        [C_pots],
    'theater':       [C_bench],
}

CLUTTER_BY_CAT = {
    'raw':      [lambda s: C_heap(s, (0.40, 0.34, 0.26)), C_cart],
    'craft':    [C_crates, C_bucket],
    'food':     [lambda s: C_sacks(s, 2), C_bucket],
    'water':    [C_crates, C_ropecoil],
    'housing':  [C_firewood],
    'military': [C_toolrack],
    'culture':  [C_bench],
    'infra':    [C_crates],
}


def add_clutter(spec):
    if spec['shape'] in ('field', 'wall', 'gate'):
        return                                   # nothing to stand beside
    items = (CLUTTER[spec['key']] if spec['key'] in CLUTTER
             else CLUTTER_BY_CAT.get(spec['cat']) or [])
    for fn in items:
        try:
            fn(spec)
        except Exception as exc:                 # one bad prop must not lose the sprite
            print('CLUTTER-FEHLER %s: %s' % (spec['key'], exc))


def add_ground(spec):
    """A trodden apron so the building sits on the land instead of floating."""
    if spec['shape'] == 'field':
        return
    w, d = float(spec['w']), float(spec['h'])
    box('apron', 0, 0, -0.012, 0.006, w * 1.04, d * 1.04,
        tex_mat('trodden', 'sooty', (0.32, 0.27, 0.18)))


# ---------------------------------------------------------------------------
# the mill -- hand-modelled, and the one building that moves
#
# Reference is the Dutch stage mill (a "Galerie-Hollaender"): an octagonal
# smock that tapers toward the top, standing on a stone base, ringed by a
# wooden gallery, under a reed-thatched cap shaped like an upturned boat. The
# sails are not solid panels but lattice frames -- stock, hemlath and sail bars
# -- with the cloth spread over the inner two thirds, canted about 12 degrees.
#
# It gets its own builder instead of a LOOK shape for two reasons: it is the
# one silhouette every player already knows, so a generic cone-on-cylinder
# reads as wrong; and the sails and the miller need anchor points -- windshaft
# axis, door, cart -- that the generic shapes cannot hand out.
# ---------------------------------------------------------------------------
C45 = math.sqrt(0.5)
FWD = Vector((C45, -C45, 0.0))        # horizontal, straight toward the camera
SIDE = Vector((C45, C45, 0.0))        # horizontal, across the view
UPV = Vector((0.0, 0.0, 1.0))
OCT = math.radians(-22.5)             # yaw that turns a flat face to the camera
APO = math.cos(math.radians(22.5))    # apothem of an octagon of radius 1


def obox(name, c, ex, ey, ez, material):
    """A box from a centre and three half-extent vectors."""
    v = []
    for a in (-1, 1):
        for b in (-1, 1):
            for k in (-1, 1):
                p = c + ex * a + ey * b + ez * k
                v.append((p.x, p.y, p.z))
    f = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4),
         (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    return mesh_from(name, v, f, material)


def seg(name, p0, p1, hu, hv, material):
    """A beam between two points -- rails, spars, limbs."""
    d = p1 - p0
    L = d.length
    if L < 1e-6:
        return None
    dz = d / L
    ref = UPV if abs(dz.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    du = dz.cross(ref).normalized()
    dv = dz.cross(du).normalized()
    return obox(name, (p0 + p1) * 0.5, dz * (L * 0.5), du * hu, dv * hv, material)


def _oct_pts(r, z, phase=OCT):
    return [Vector((math.cos(phase + i * math.pi / 4) * r,
                    math.sin(phase + i * math.pi / 4) * r, z)) for i in range(8)]


def _yaw(deg, r, z=0.0):
    a = math.radians(deg)
    return Vector((math.cos(a) * r, math.sin(a) * r, z))


def _doorway(centre, out, across, hw, hh, jamb, dark, step=None):
    """A recessed opening with jambs and a lintel, on a flat wall face.

    Doors are what tell a player the thing is enterable, so they are cut as an
    actual recess rather than painted on: a dark box pushed into the wall, a
    timber frame standing proud of it, and a stone sill in front.
    """
    obox('doorhole', centre - out * 0.05, across * hw, out * 0.06, UPV * hh, dark)
    for sx in (-1, 1):
        obox('jamb', centre + across * (hw + 0.035) * sx + out * 0.015,
             across * 0.035, out * 0.03, UPV * (hh + 0.03), jamb)
    obox('lintel', centre + UPV * (hh + 0.025) + out * 0.015,
         across * (hw + 0.09), out * 0.035, UPV * 0.035, jamb)
    if step is not None:
        obox('sill', centre + out * 0.14 - UPV * (hh - 0.025),
             across * (hw + 0.10), out * 0.13, UPV * 0.025, step)


def build_mill(spec):
    stone = tex_mat('mill_stone', 'stone', MAT_COLOR['stone'][0])
    stone2 = tex_mat('mill_stone2', 'stone', MAT_COLOR['stone'][1])
    boards = tex_mat('mill_boards', 'darkwood', (0.25, 0.21, 0.18))   # tarred, as they are
    timber = tex_mat('mill_timber', 'timber', (0.38, 0.26, 0.15))
    reed = tex_mat('mill_reed', 'thatch', (0.47, 0.36, 0.16))
    dark = mat('mill_dark', (0.08, 0.065, 0.05), 0.96)
    trim = tex_mat('mill_trim', 'plaster', (0.92, 0.90, 0.84))
    deckwood = tex_mat('mill_deck', 'darkwood', (0.45, 0.34, 0.22))
    iron = mat('mill_iron', (0.34, 0.33, 0.32), 0.55)

    # A mill is a tower, not a barn: the smock alone is twice as tall as the
    # base is wide, which is what makes the silhouette read from across the map.
    z_base, z_deck, z_smock = 0.94, 1.03, 2.62
    r_base, r_deck, r_s0, r_s1 = 0.84, 1.10, 0.78, 0.44

    # --- stone base ---------------------------------------------------------
    o = cyl('base', 0, 0, 0, z_base, r_base, stone, seg=8, r_top=r_base * 0.96)
    o.rotation_euler = Euler((0, 0, OCT))
    o = cyl('plinth', 0, 0, -0.01, 0.10, r_base * 1.06, stone2, seg=8)
    o.rotation_euler = Euler((0, 0, OCT))
    # the ground door, dead centre of the face that looks at the camera
    _doorway(FWD * (r_base * APO * 0.97) + UPV * 0.36, FWD, SIDE,
             0.20, 0.36, trim, dark, step=stone2)
    for k in range(5):                                     # a shallow arch over it
        a = math.pi * (k + 0.5) / 5.0
        obox('arch', FWD * (r_base * APO * 0.98) + SIDE * (math.cos(a) * 0.235)
             + UPV * (0.72 + math.sin(a) * 0.075),
             SIDE * 0.042, FWD * 0.035, UPV * 0.045, stone2)
    for yaw in (0, -90):                                   # the other two visible faces
        d = _yaw(yaw, 1.0)
        a = Vector((-d.y, d.x, 0.0))
        obox('win', d * (r_base * APO * 0.98) + UPV * 0.55, a * 0.12, d * 0.05, UPV * 0.12, dark)
        obox('winframe', d * (r_base * APO * 0.94) + UPV * 0.55, a * 0.15, d * 0.05, UPV * 0.15, trim)

    # --- gallery ------------------------------------------------------------
    o = cyl('deck', 0, 0, z_base, z_deck, r_deck, deckwood, seg=8)
    o.rotation_euler = Euler((0, 0, OCT))
    o = cyl('fascia', 0, 0, z_base - 0.05, z_deck, r_deck * 1.02, timber, seg=8)
    o.rotation_euler = Euler((0, 0, OCT))
    posts = _oct_pts(r_deck * 0.94, z_deck)
    for p in posts:                                        # brackets under the deck
        seg('bracket', Vector((p.x * 0.72, p.y * 0.72, z_base - 0.26)),
            Vector((p.x, p.y, z_base)), 0.030, 0.030, timber)
    for i, p in enumerate(posts):
        obox('post', p + UPV * 0.14, SIDE * 0.028, FWD * 0.028, UPV * 0.14, trim)
    for h in (0.10, 0.26):                                 # two rails all the way round
        pts = _oct_pts(r_deck * 0.94, z_deck + h)
        for i in range(8):
            seg('rail', pts[i], pts[(i + 1) % 8], 0.022, 0.016, trim)

    # --- outside stair up to the gallery, on the +X face --------------------
    foot, head = _yaw(0, 2.25, 0.0), _yaw(0, r_deck * 0.98, z_deck)
    for sy in (-1, 1):
        seg('stringer', foot + SIDE * 0 + Vector((0, sy * 0.22, 0.02)),
            head + Vector((0, sy * 0.22, -0.02)), 0.05, 0.035, timber)
    for k in range(7):
        u = (k + 0.5) / 7.0
        p = foot.lerp(head, u)
        obox('tread', p + UPV * 0.02, Vector((0.055, 0, 0)), Vector((0, 0.22, 0)), UPV * 0.018, deckwood)
    obox('handrail', (foot + head) * 0.5 + Vector((0, -0.24, 0.30)),
         (head - foot) * 0.5, Vector((0, 0.022, 0)), UPV * 0.018, timber)

    # --- the smock: eight tapering clapboard panels -------------------------
    o = cyl('smock', 0, 0, z_deck, z_smock, r_s0, boards, seg=8, r_top=r_s1)
    o.rotation_euler = Euler((0, 0, OCT))
    for i in range(8):                                     # corner posts catch the light
        a0 = OCT + i * math.pi / 4
        seg('corner', Vector((math.cos(a0) * r_s0, math.sin(a0) * r_s0, z_deck)),
            Vector((math.cos(a0) * r_s1, math.sin(a0) * r_s1, z_smock)), 0.030, 0.030, timber)
    for k in range(4):                                     # weatherboard courses
        u = (k + 1) / 5.0
        rr = r_s0 + (r_s1 - r_s0) * u
        o = cyl('course', 0, 0, 0, 0.016, rr * 1.015, timber, seg=8)
        o.rotation_euler = Euler((0, 0, OCT))
        o.location = (0, 0, z_deck + (z_smock - z_deck) * u)
    # the stage door, so the gallery reads as somewhere a miller walks
    rd = r_s0 + (r_s1 - r_s0) * 0.13
    _doorway(FWD * (rd * APO) + UPV * (z_deck + 0.30), FWD, SIDE, 0.17, 0.28, trim, dark)
    for yaw in (0, -90):
        d = _yaw(yaw, 1.0)
        a = Vector((-d.y, d.x, 0.0))
        obox('smockwin', d * (r_s0 * APO * 0.96) + UPV * (z_deck + 0.52),
             a * 0.13, d * 0.05, UPV * 0.13, trim)
        obox('smockglass', d * (r_s0 * APO * 1.00) + UPV * (z_deck + 0.52),
             a * 0.09, d * 0.04, UPV * 0.09, dark)

    # --- cap: an upturned boat in reed thatch -------------------------------
    cap = dome('cap', 0, 0, 0, 1.0, reed, seg=16, rings=6)
    cap.scale = (0.37, 0.56, 0.40)
    cap.rotation_euler = Euler((0, 0, math.radians(135)))   # long axis toward the camera
    cap.location = (0, 0, z_smock - 0.04)
    stern = dome('stern', 0, 0, 0, 1.0, reed, seg=14, rings=5)
    stern.scale = (0.33, 0.33, 0.34)                        # the boat's rounded tail
    stern.location = (-FWD.x * 0.22, -FWD.y * 0.22, z_smock - 0.05)
    o = cyl('curb', 0, 0, z_smock - 0.12, z_smock + 0.01, r_s1 * 1.16, timber, seg=8)
    o.rotation_euler = Euler((0, 0, OCT))
    z_cap = z_smock + 0.40
    obox('beak', FWD * 0.40 + UPV * (z_smock + 0.20), FWD * 0.14, SIDE * 0.13, UPV * 0.10, reed)
    seg('ridge', UPV * z_cap + FWD * 0.20, UPV * (z_cap - 0.03) - FWD * 0.28, 0.028, 0.026, timber)

    # --- tailpole and winch, the tackle that turns the cap into the wind ----
    tail_top = -FWD * 0.36 + UPV * (z_smock + 0.08)
    tail_foot = -FWD * 1.62 + UPV * (z_deck + 0.34)
    seg('tailpole', tail_top, tail_foot, 0.038, 0.038, timber)
    for sx in (-1, 1):
        seg('brace', tail_top + SIDE * 0.14 * sx, tail_foot + SIDE * 0.26 * sx, 0.020, 0.020, timber)
    o = cyl('winch', 0, 0, -0.09, 0.09, 0.11, timber, seg=10)
    o.rotation_euler = UPV.rotation_difference(SIDE).to_euler()
    o.location = (tail_foot.x, tail_foot.y, tail_foot.z)
    for k in range(6):                                      # the capstan's handspikes
        a = k * math.pi / 3
        seg('spike', tail_foot, tail_foot + (UPV * math.sin(a) + FWD * math.cos(a)) * 0.20,
            0.014, 0.014, timber)

    # --- the windshaft the sails hang on ------------------------------------
    tilt = math.radians(8)                                  # outer end raised, as built
    axis = (FWD * math.cos(tilt) + UPV * math.sin(tilt)).normalized()
    hub = axis * 0.60 + UPV * (z_smock + 0.14)
    seg('windshaft', hub - axis * 0.85, hub + axis * 0.06, 0.055, 0.055, iron)
    o = cyl('poll', 0, 0, -0.09, 0.09, 0.13, iron, seg=10)
    o.rotation_euler = UPV.rotation_difference(axis).to_euler()
    o.location = hub

    # --- what stands about a working mill -----------------------------------
    load = FWD * 1.10 + SIDE * -0.84                        # sacks and cart, left of the door
    mill_cart(load + SIDE * -0.52 + FWD * -0.10, timber)
    sackcloth = tex_mat('mill_sack', 'thatch', (0.78, 0.68, 0.47))
    twine = mat('mill_twine', (0.42, 0.34, 0.20), 0.9)
    for dx, dy, dz in ((0, 0, 0), (0.26, 0.12, 0), (0.13, -0.18, 0), (0.13, -0.02, 0.24)):
        x, y = load.x + dx, load.y + dy
        cyl('sackbelly', x, y, dz, dz + 0.19, 0.135, sackcloth, seg=10, r_top=0.120)
        cyl('sackneck', x, y, dz + 0.19, dz + 0.24, 0.115, sackcloth, seg=10, r_top=0.055)
        cyl('sacktie', x, y, dz + 0.215, dz + 0.235, 0.070, twine, seg=8)
    ms = FWD * 1.22 + SIDE * 0.62                           # a spare millstone on edge
    o = cyl('millstone', 0, 0, -0.05, 0.05, 0.28, stone2, seg=14)
    o.rotation_euler = Euler((math.radians(78), 0, math.radians(-45)))
    o.location = (ms.x, ms.y, 0.27)
    obox('eye', ms + UPV * 0.27, FWD * 0.06, SIDE * 0.07, UPV * 0.07, dark)

    return {
        'apex': hub.z + 1.22,          # the pennant belongs above the sails
        'wallTop': z_smock, 'bw': r_base * 2, 'bd': r_base * 2,
        'hub': hub, 'axis': axis, 'sailR': 1.18,
        'door': FWD * 1.26, 'load': load + SIDE * 0.10,
    }


def mill_cart(pos, m):
    LEN, CROSS = SIDE, FWD          # broadside to the camera
    iron = mat('cart_iron', (0.30, 0.29, 0.28), 0.6)
    obox('cartbed', pos + UPV * 0.27, LEN * 0.34, CROSS * 0.19, UPV * 0.030, m)
    for sx in (-1, 1):                                      # side boards and tailgate
        obox('cartside', pos + UPV * 0.36 + CROSS * 0.18 * sx, LEN * 0.34, CROSS * 0.020, UPV * 0.085, m)
    obox('cartgate', pos + UPV * 0.36 - LEN * 0.33, LEN * 0.020, CROSS * 0.18, UPV * 0.085, m)
    for sx in (-1, 1):
        c = pos + LEN * 0.23 * sx + UPV * 0.17
        o = cyl('cartwheel', 0, 0, -0.022, 0.022, 0.17, m, seg=14)
        o.rotation_euler = UPV.rotation_difference(LEN).to_euler()
        o.location = (c.x, c.y, c.z)
        o = cyl('cartrim', 0, 0, -0.024, 0.024, 0.175, iron, seg=14, r_top=0.175)
        o.rotation_euler = UPV.rotation_difference(LEN).to_euler()
        o.location = (c.x, c.y, c.z)
        for k in range(6):                                  # spokes, so it turns in the eye
            a = k * math.pi / 3
            seg('spoke', c, c + (UPV * math.sin(a) + CROSS * math.cos(a)) * 0.16, 0.016, 0.016, m)
    seg('cartshaft', pos + LEN * 0.32 + UPV * 0.25, pos + LEN * 0.82 + UPV * 0.13, 0.024, 0.024, m)
    seg('cartprop', pos + LEN * 0.76 + UPV * 0.15, pos + LEN * 0.72, 0.020, 0.020, m)


# --- the two animated layers ------------------------------------------------
def mill_sails(spec, geo, t):
    """One turn of the sail cross. The cross is 4-fold symmetric, so the frames
    only have to cover 90 degrees for the loop to be seamless."""
    hub, axis, R = geo['hub'], geo['axis'], geo['sailR']
    sx = SIDE                                   # in-plane, across the view
    sy = axis.cross(sx).normalized()            # in-plane, up
    stock = tex_mat('sail_stock', 'timber', (0.36, 0.25, 0.14))
    lath = tex_mat('sail_lath', 'timber', (0.48, 0.36, 0.21))
    cloth = tex_mat('sail_cloth', 'plaster', (0.86, 0.83, 0.74))
    cant = math.radians(12)                     # the weather, the twist that catches wind

    a0 = t * math.pi / 2
    for i in range(4):
        a = a0 + i * math.pi / 2
        d = sx * math.sin(a) + sy * math.cos(a)          # along the blade
        p = sx * math.cos(a) - sy * math.sin(a)          # across it, trailing side
        n = (axis * math.cos(cant) + p * math.sin(cant)).normalized()
        pc = p * math.cos(cant) - axis * math.sin(cant)
        seg('stock', hub + d * 0.10, hub + d * R, 0.030, 0.038, stock)
        seg('hemlath', hub + d * (R * 0.24) + p * 0.21, hub + d * R + p * 0.15, 0.016, 0.020, lath)
        for k in range(8):                               # the sail bars
            u = 0.20 + k * 0.105
            w = 0.21 * (1.0 - 0.28 * k / 7.0)
            seg('bar', hub + d * (R * u) - p * 0.05, hub + d * (R * u) + p * w, 0.014, 0.012, lath)
        # cloth over the inner two thirds, leaving the lattice bare at the tip
        c0, c1 = 0.22, 0.74
        obox('cloth', hub + d * (R * (c0 + c1) * 0.5) + pc * 0.085,
             d * (R * (c1 - c0) * 0.5), pc * 0.082, n * 0.010, cloth)


def _figure(pos, face, lean, swing, carry, mats):
    """A miller: hips, torso, head and four limbs, posed from two numbers.

    Everything is scaled off K so the figure can be sized against the mill in
    one place -- at 30 px on screen the difference between "person" and "smudge"
    is a few percent of height.
    """
    K = 1.18
    skin, shirt, trous, hat, sack = mats
    wd = Vector((face.x, face.y, 0.0)).normalized()
    sd = Vector((-wd.y, wd.x, 0.0))
    hip = pos + UPV * (0.20 * K)
    ax = (UPV * math.cos(lean) + wd * math.sin(lean)).normalized()
    sho = hip + ax * (0.17 * K)
    for sgn in (1, -1):
        foot = pos + wd * (swing * sgn) + UPV * 0.015
        knee = (hip + foot) * 0.5 + wd * (swing * sgn * 0.35) + UPV * 0.01
        seg('thigh', hip + sd * (0.045 * K) * sgn, knee, 0.034 * K, 0.034 * K, trous)
        seg('shin', knee, foot, 0.029 * K, 0.029 * K, trous)
        obox('shoe', foot + wd * 0.03, wd * (0.058 * K), sd * (0.033 * K), UPV * (0.019 * K), hat)
    seg('torso', hip, sho, 0.078 * K, 0.058 * K, shirt)
    obox('apron', hip + wd * (0.048 * K) + ax * (0.05 * K),
         wd * 0.02, sd * (0.072 * K), ax * (0.078 * K), sack)
    head = sho + ax * (0.058 * K)
    o = cyl('head', 0, 0, -0.036 * K, 0.036 * K, 0.054 * K, skin, seg=8)
    o.location = (head.x, head.y, head.z + 0.02)
    obox('brim', head + UPV * (0.058 * K), wd * (0.090 * K), sd * (0.090 * K), UPV * (0.011 * K), hat)
    o = cyl('crown', 0, 0, 0, 0.052 * K, 0.050 * K, hat, seg=8)
    o.location = (head.x, head.y, head.z + 0.062 * K)
    if carry:
        hand = sho + sd * (0.10 * K) + ax * (0.04 * K)
        seg('arm', sho + sd * (0.075 * K), hand, 0.027 * K, 0.027 * K, shirt)
        seg('arm2', sho - sd * (0.075 * K),
            sho - sd * (0.05 * K) - UPV * (0.16 * K) + wd * 0.03, 0.027 * K, 0.027 * K, shirt)
        o = cyl('load', 0, 0, -0.095 * K, 0.095 * K, 0.082 * K, sack, seg=8, r_top=0.058 * K)
        o.rotation_euler = UPV.rotation_difference((sd * 1.6 + UPV * 0.5).normalized()).to_euler()
        o.location = (sho.x + sd.x * 0.155 * K - wd.x * 0.02,
                      sho.y + sd.y * 0.155 * K - wd.y * 0.02, sho.z + 0.030 * K)
    else:
        for sgn in (1, -1):
            hand = sho + sd * (0.085 * K) * sgn - UPV * (0.17 * K) - wd * (swing * 0.6 * sgn)
            seg('arm', sho + sd * (0.075 * K) * sgn, hand, 0.027 * K, 0.027 * K, shirt)


def mill_miller(spec, geo, t):
    """A miller hauling sacks from the cart to the door and walking back."""
    mats = (mat('mi_skin', (0.78, 0.58, 0.42), 0.85),
            tex_mat('mi_shirt', 'plaster', (0.30, 0.36, 0.46)),   # dark blue smock
            tex_mat('mi_trous', 'timber', (0.30, 0.24, 0.17)),
            mat('mi_hat', (0.72, 0.60, 0.30), 0.9),               # straw hat
            tex_mat('mi_apron', 'thatch', (0.80, 0.72, 0.54)))    # flour-dusted
    a, b = geo['load'], geo['door']
    steps = 3.0

    if t < 0.10:                                   # stoop over the cart, shoulder a sack
        u = t / 0.10
        _figure(a, (b - a), math.radians(58 - 40 * u), 0.02, u > 0.55, mats)
    elif t < 0.44:                                 # carry it across
        u = (t - 0.10) / 0.34
        p = a.lerp(b, u)
        _figure(p, (b - a), math.radians(14), math.sin(u * steps * 2 * math.pi) * 0.09, True, mats)
    elif t < 0.58:                                 # set it down at the door
        u = (t - 0.44) / 0.14
        _figure(b, (b - a), math.radians(10 + 52 * math.sin(u * math.pi)), 0.02,
                u < 0.5, mats)
    elif t < 0.92:                                 # and go back for the next one
        u = (t - 0.58) / 0.34
        p = b.lerp(a, u)
        _figure(p, (a - b), math.radians(6), math.sin(u * steps * 2 * math.pi) * 0.09, False, mats)
    else:
        u = (t - 0.92) / 0.08
        _figure(a, (b - a), math.radians(6 + 40 * u), 0.02, False, mats)


# key -> [(layer name, frames, seconds per loop, builder)]
# ---------------------------------------------------------------------------
# hand-built batch 1 -- town centre, smithy, church
#
# See .claude/skills/building-pass/SKILL.md for the procedure. Each of these
# earns a builder of its own because the generic LOOK shapes cannot give their
# moving parts anchor points, and because each has one feature that decides
# whether a player recognises it at a glance.
# ---------------------------------------------------------------------------
TILE_M = PX_PER_UNIT / 15.9        # a tile is this many of the figures' metres


def place_figure(pose, pos, fw, age=3, tool=None, hands=2):
    """Drop one of the villagers into a building scene, at the right size.

    The figures are modelled at human scale (1.74 m) and the buildings in tile
    units, so a person only belongs in here through this conversion. Imported
    lazily: blender_villager imports this module, and at module level that
    would be a cycle.
    """
    import blender_villager as bv
    import blender_soldiers as bs
    bv.TOOLS.update(bs.WEAPONS)
    kit = bv.KITS[age]
    M = bv._mats(kit)
    before = set(bpy.data.objects)
    p = dict(bv.DEFAULTS)
    p.update(pose)
    p['tool'] = tool
    p['hands'] = hands
    p['basket'] = False
    bv.build_villager(p, fw, M, mat('fig_team', (0.30, 0.45, 0.78), 0.8), kit)
    k = 1.0 / TILE_M
    for o in bpy.data.objects:
        if o in before or o.type != 'MESH':
            continue
        o.scale = (k, k, k)
        o.location = (pos[0], pos[1], pos[2])


def _frame_posts(x0, x1, y0, y1, z0, z1, r, m, step=None):
    """A row of uprights along a rectangle -- an arcade, a palisade, a frame."""
    xs = [x0, x1] if step is None else [x0 + i * (x1 - x0) / step for i in range(step + 1)]
    ys = [y0, y1] if step is None else [y0 + i * (y1 - y0) / step for i in range(step + 1)]
    for x in xs:
        for y in (y0, y1):
            box('post', x, y, z0, z1, r, r, m)
    for y in ys:
        for x in (x0, x1):
            box('post', x, y, z0, z1, r, r, m)


def build_towncenter(spec):
    """A market house: open arcade below, jettied hall above.

    This is what the civic centre of a market town actually looked like -- the
    ground floor left open on massive timber posts so trading could happen
    under cover, and the meeting room above oversailing it on three sides. A
    stone box with a banner says nothing; an arcade you can see daylight
    through says market, court and town hall at once.
    """
    stone = tex_mat('tc_stone', 'stone', (0.62, 0.59, 0.52))
    oak = tex_mat('tc_oak', 'darkwood', (0.30, 0.22, 0.15))
    plaster = tex_mat('tc_plaster', 'plaster', (0.86, 0.83, 0.74))
    tiles = tex_mat('tc_tile', 'tile', ROOF_COLOR['tile'])
    dark = mat('tc_dark', (0.09, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.62, d * 0.62
    z_arc, z_up = 0.60, 1.55
    jut = 0.10                                     # the jetty, oversailing

    box('plinth', 0, 0, -0.02, 0.10, sx * 1.14, sy * 1.14, stone)
    for k in range(3):                             # steps up to the arcade
        box('step', sx * 0.60, -sy * 0.30, 0.02 + k * 0.035, 0.06 + k * 0.035,
            0.22 - k * 0.05, sy * 0.44, stone)
    # sixteen posts, and the daylight between them is the whole point
    for i in range(4):
        for j in range(4):
            if 0 < i < 3 and 0 < j < 3:
                continue                           # the middle is open floor
            box('post', -sx / 2 + i * sx / 3, -sy / 2 + j * sy / 3, 0.10, z_arc,
                0.07, 0.07, oak)
    box('bressumer', 0, 0, z_arc, z_arc + 0.09, sx * 1.02, sy * 1.02, oak)

    # the jettied upper storey: frame, then panels, then braces over them
    box('hall', 0, 0, z_arc + 0.06, z_up, sx + jut, sy + jut, plaster)
    for f in (-1, 1):
        for k in range(5):
            t = -0.4 + k * 0.2
            box('stud', (sx + jut) * 0.5 * f, t * sy, z_arc + 0.08, z_up,
                0.035, 0.035, oak)
            box('stud2', t * sx, (sy + jut) * 0.5 * f, z_arc + 0.08, z_up,
                0.035, 0.035, oak)
        box('rail', 0, (sy + jut) * 0.5 * f, z_up - 0.10, z_up - 0.05,
            sx + jut, 0.04, oak)
        box('rail2', (sx + jut) * 0.5 * f, 0, z_up - 0.10, z_up - 0.05,
            0.04, sy + jut, oak)
        for k in range(4):                         # mullioned windows
            t = -0.33 + k * 0.22
            box('win', t * sx, (sy + jut) * 0.5 * f + 0.01 * f, z_arc + 0.35, z_up - 0.20,
                0.13, 0.03, dark)
            box('win2', (sx + jut) * 0.5 * f + 0.01 * f, t * sy, z_arc + 0.35, z_up - 0.20,
                0.03, 0.13, dark)

    gable('roof', 0, 0, z_up, z_up, (sx + jut) * 1.14, (sy + jut) * 1.14,
          0.26 * min(w, d), tiles)
    apex = z_up + 0.26 * min(w, d)
    # the bell turret on the ridge -- and the bell is the moving part
    box('turret', 0, 0, apex - 0.04, apex + 0.30, 0.26, 0.26, oak)
    pyramid('turretcap', 0, 0, apex + 0.30, apex + 0.56, 0.34, 0.34, tiles)

    # --- the clerk's table, at the foot of the steps ------------------------
    # The public business of a market town was judicial: tolls taken, fines
    # entered, pleas heard. Its record was a court roll -- parchment membranes
    # stitched head to head and wound up -- and not a book, which only takes
    # over in the sixteenth century. So what lies on this table is a roll with
    # one end still coiled, a couple of loose membranes and an inkhorn, and
    # the table stands outside on the ground rather than under the arcade,
    # where the half-tile of headroom would have buried it in shadow.
    parch = mat('tc_parch', (0.90, 0.86, 0.74), 0.8)
    parch2 = mat('tc_parch2', (0.80, 0.75, 0.62), 0.8)
    horn = mat('tc_horn', (0.20, 0.16, 0.12), 0.6)
    wax = mat('tc_wax', (0.55, 0.17, 0.14), 0.5)
    tbl = FWD * (w * 0.56) + SIDE * (d * 0.05)
    ttop = 0.27
    for s_ in (-1, 1):                             # a board on two trestles
        c = tbl + SIDE * (0.34 * s_)
        for k in (-1, 1):
            seg('trestle', c + FWD * (0.14 * k),
                c - FWD * (0.14 * k) + UPV * ttop, 0.022, 0.022, oak)
        seg('trestletop', c + FWD * 0.09 + UPV * ttop,
            c - FWD * 0.09 + UPV * ttop, 0.020, 0.020, oak)
    obox('tabletop', tbl + UPV * (ttop + 0.016), SIDE * 0.46, FWD * 0.19,
         UPV * 0.016, oak)

    # He stands square to nothing in particular: turned a third off the line
    # of sight, so that from behind him the writing arm swings clear of his
    # own back instead of disappearing into it. Everything he touches is set
    # out along that line, because the rig can drive a hand forward and up and
    # not one millimetre sideways.
    look = -(FWD * 0.87 + SIDE * 0.50).normalized()
    page = tbl - SIDE * 0.06
    clerk = page - look * 0.21
    obox('roll', page + UPV * (ttop + 0.036), SIDE * 0.155, FWD * 0.125,
         UPV * 0.004, parch)
    o = cyl('rolled', 0, 0, -0.145, 0.145, 0.034, parch2, seg=9)
    o.rotation_euler = UPV.rotation_difference(SIDE).to_euler()
    o.location = (page.x - FWD.x * 0.16, page.y - FWD.y * 0.16, ttop + 0.066)
    ink = tbl - SIDE * 0.10 + FWD * 0.115           # where the dip lands
    cyl('inkstand', ink.x, ink.y, ttop + 0.03, ttop + 0.050, 0.050, oak, seg=8)
    cyl('inkhorn', ink.x, ink.y, ttop + 0.040, ttop + 0.110, 0.029, horn,
        seg=8, r_top=0.021)
    for k in range(3):                             # engrossed membranes, and a
        obox('membrane', tbl + SIDE * (0.31 + k * 0.010) - FWD * 0.02
             + UPV * (ttop + 0.036 + k * 0.006), SIDE * 0.10, FWD * 0.12,
             UPV * 0.003, parch2)                  # stone to hold them flat
    ball('weight', tbl + SIDE * 0.30 - FWD * 0.09 + UPV * (ttop + 0.072),
         0.042, 0.042, 0.028, stone, FWD, SIDE)
    obox('seal', tbl - SIDE * 0.30 + FWD * 0.08 + UPV * (ttop + 0.043),
         SIDE * 0.028, FWD * 0.028, UPV * 0.013, wax)
    for k in range(4):                             # tally sticks in a bundle
        obox('tally', tbl - SIDE * (0.42 - k * 0.017) - FWD * 0.06
             + UPV * (ttop + 0.036), SIDE * 0.011, FWD * 0.105, UPV * 0.009,
             oak)
    chest = tbl + SIDE * 0.74 - FWD * 0.05
    box('chest', chest.x, chest.y, 0.0, 0.28, 0.40, 0.28, oak)
    box('chestlid', chest.x, chest.y, 0.27, 0.31, 0.43, 0.31, dark)

    C_crates(spec)
    return {'apex': apex + 0.56, 'wallTop': z_up, 'bw': sx, 'bd': sy,
            'bell': (0.0, 0.0, apex + 0.16), 'arcade': z_arc,
            'clerk': (clerk.x, clerk.y, 0.0),
            'look': (look.x, look.y, 0.0), 'deskz': ttop}


def tc_bell(s, geo, t):
    """The bell swinging in the turret."""
    bx, by, bz = geo['bell']
    a = math.sin(t * 2 * math.pi) * 0.55
    brass = mat('tc_brass', (0.66, 0.52, 0.20), 0.35)
    piv = Vector((bx, by, bz + 0.10))
    d = Vector((math.sin(a) * 0.5, 0.0, -math.cos(a))).normalized()
    c = piv + d * 0.11
    o = dome('bell', 0, 0, 0, 1.0, brass, seg=10, rings=4)
    o.scale = (0.085, 0.085, 0.10)
    o.rotation_euler = Euler((0, -a, 0))
    o.location = (c.x, c.y, c.z)
    box('yoke', bx, by, bz + 0.10, bz + 0.13, 0.20, 0.05, mat('tc_yoke', (0.28, 0.20, 0.13), 0.9))


def tc_clerk(s, geo, t):
    """The clerk of the market, entering the day's tolls on the roll.

    He writes in three short lines and dips the quill once a loop. The hand
    can only be driven forward and back -- the rig gives a grip a reach and a
    height and no sideways at all -- but in this projection a stroke away from
    the body runs diagonally across the page, which is all the eye needs.
    """
    pos = geo['clerk']
    face = Vector(geo['look'])
    if t < 0.13:                                   # charging the quill
        u = t / 0.13
        d = math.sin(u * math.pi)
        pose = {'gf': 0.36 - 0.10 * d, 'gz': 0.92 - 0.15 * d,
                'haft': -20.0 - 30.0 * d, 'lean': 40.0 + 10.0 * d,
                'knee': 0.06, 'fa': -0.16, 'fb': 0.15,
                'ofx': 0.42, 'ofz': 0.82}
    elif t < 0.86:                                 # three lines down the page
        u = (t - 0.13) / 0.73
        k = (u * 3.0) % 1.0
        run = k / 0.80 if k < 0.80 else 1.0 - (k - 0.80) / 0.20
        pose = {'gf': 0.30 + 0.36 * run, 'gz': 0.87 - 0.04 * run,
                'haft': -22.0 - 8.0 * run, 'lean': 43.0 - 21.0 * run,
                'knee': 0.09 - 0.06 * run,
                'fa': -0.16, 'fb': 0.15, 'ofx': 0.42, 'ofz': 0.82}
    else:                                          # straighten up and read it
        u = (t - 0.86) / 0.14
        d = math.sin(u * math.pi)
        pose = {'gf': 0.34 + 0.10 * d, 'gz': 0.86 + 0.30 * d,
                'haft': -22.0 + 46.0 * d, 'lean': 43.0 - 38.0 * d,
                'knee': 0.04, 'fa': -0.16, 'fb': 0.15,
                'ofx': 0.42, 'ofz': 0.82}
    place_figure(pose, pos, face, age=4, tool='quill', hands=1)


def build_blacksmith(spec):
    """A forge, not a shed: the hearth is open to the yard.

    Everything that says smithy is outside the walls -- the stone hearth with
    its hood, the bellows on their frame, the anvil on its stump, the slack tub
    and the bar stock leaning by the door. Put them inside and the building is
    a house with a chimney.
    """
    stone = tex_mat('bs_stone', 'stone', (0.46, 0.43, 0.40))
    soot = tex_mat('bs_soot', 'sooty', (0.30, 0.28, 0.26))
    oak = tex_mat('bs_oak', 'darkwood', (0.34, 0.25, 0.16))
    tiles = tex_mat('bs_tile', 'tile', ROOF_COLOR['tile'])
    iron = mat('bs_iron', (0.34, 0.34, 0.36), 0.5)
    glow = mat('bs_glow', EXTRA['glow'], 0.4, emit=4.0)

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.60, d * 0.66
    hz = 0.72
    box('walls', -w * 0.14, 0, 0, hz, sx, sy, stone)
    gable('roof', -w * 0.14, 0, hz, hz, sx * 1.12, sy * 1.12, 0.22 * min(w, d), tiles)
    apex = hz + 0.22 * min(w, d)
    box('chimney', -w * 0.14 - sx * 0.30, -sy * 0.24, hz * 0.5, apex + 0.34,
        0.17, 0.17, stone)
    box('chimcap', -w * 0.14 - sx * 0.30, -sy * 0.24, apex + 0.34, apex + 0.40,
        0.22, 0.22, soot)
    _doorway(FWD * (sy * 0.52) - FWD * w * 0.14 * 0, FWD, SIDE, 0.16, 0.26, oak,
             mat('bs_dark', (0.08, 0.07, 0.06), 0.95))

    # --- the yard: hearth, bellows, anvil, tub -------------------------------
    hearth = FWD * (w * 0.30) + SIDE * (-d * 0.22)
    box('hearth', hearth.x, hearth.y, 0.0, 0.34, 0.46, 0.40, stone)
    box('coals', hearth.x, hearth.y, 0.34, 0.38, 0.30, 0.26, glow)
    for sgn in (1, -1):                            # the hood on two posts
        box('hoodpost', hearth.x + SIDE.x * 0.20 * sgn, hearth.y + SIDE.y * 0.20 * sgn,
            0.34, 0.86, 0.05, 0.05, oak)
    pyramid('hood', hearth.x, hearth.y, 0.80, 1.06, 0.52, 0.46, soot)
    box('flue', hearth.x, hearth.y, 1.06, 1.30, 0.12, 0.12, soot)

    anvil_at = FWD * (w * 0.20) + SIDE * (d * 0.20)
    box('stump', anvil_at.x, anvil_at.y, 0.0, 0.26, 0.20, 0.20, oak)
    box('anvilbody', anvil_at.x, anvil_at.y, 0.26, 0.38, 0.26, 0.13, iron)
    box('anvilhorn', anvil_at.x + FWD.x * 0.17, anvil_at.y + FWD.y * 0.17, 0.31, 0.37,
        0.14, 0.07, iron)

    tub = FWD * (w * 0.34) + SIDE * (d * 0.02)
    cyl('slacktub', tub.x, tub.y, 0.0, 0.22, 0.15, oak, seg=10)
    cyl('water', tub.x, tub.y, 0.21, 0.23, 0.13, mat('bs_water', EXTRA['water'], 0.25), seg=10)
    for k in range(5):                             # bar stock against the wall
        p = FWD * (w * 0.05) + SIDE * (-d * 0.40) + SIDE * (0.03 * k)
        box('bar', p.x, p.y, 0.0, 0.62, 0.025, 0.025, iron)
    C_anvilset(spec)
    return {'apex': apex + 0.40, 'wallTop': hz, 'bw': sx, 'bd': sy,
            'anvil': (anvil_at.x, anvil_at.y, 0.38), 'hearth': hearth}


def bs_bellows(s, geo, t):
    """The great bellows breathing into the hearth."""
    h = geo['hearth']
    oak = tex_mat('bs_oak', 'darkwood', (0.34, 0.25, 0.16))
    hide = tex_mat('bs_hide', 'sooty', (0.42, 0.31, 0.20))
    open_ = 0.5 + 0.5 * math.sin(t * 2 * math.pi)
    back = h - FWD * 0.42
    box('bellowtop', back.x, back.y, 0.52 + open_ * 0.14, 0.58 + open_ * 0.14,
        0.30, 0.24, oak)
    box('bellowbag', back.x, back.y, 0.40, 0.53 + open_ * 0.13, 0.26, 0.21, hide)
    box('bellowbase', back.x, back.y, 0.34, 0.40, 0.30, 0.24, oak)
    box('nozzle', back.x + FWD.x * 0.26, back.y + FWD.y * 0.26, 0.40, 0.45,
        0.20, 0.06, oak)
    lev = back - FWD * 0.30
    box('lever', lev.x, lev.y, 0.58 + open_ * 0.20, 0.62 + open_ * 0.20,
        0.34, 0.05, oak)


def bs_smith(s, geo, t):
    """The smith striking. The hammer falls on the anvil, not near it."""
    ax, ay, az = geo['anvil']
    swing = {'gf': [(0.00, 0.30), (0.16, 0.16), (0.44, 0.02), (0.60, 0.14), (0.86, 0.30)],
             'gz': [(0.00, 0.74), (0.16, 0.96), (0.44, 1.26), (0.60, 1.18), (0.86, 0.72)],
             'haft': [(0.00, -46.0), (0.16, 6.0), (0.44, 104.0), (0.60, 78.0), (0.86, -44.0)],
             'lean': [(0.00, 30.0), (0.16, 22.0), (0.44, 6.0), (0.60, 12.0), (0.86, 30.0)],
             'knee': [(0.00, 0.20), (0.16, 0.12), (0.44, 0.02), (0.60, 0.08), (0.86, 0.20)]}
    import blender_villager as bv
    pose = {k: bv._key(t, v) for k, v in swing.items()}
    stand = Vector((ax, ay, 0.0)) - FWD * 0.30
    place_figure(pose, (stand.x, stand.y, 0.0), FWD, age=4, tool='maul', hands=2)


def build_church(spec):
    """Nave, buttresses, west tower, spire. The bell is what moves."""
    pale = tex_mat('ch_stone', 'paleStone', MAT_COLOR['paleStone'][0])
    trim = tex_mat('ch_trim', 'stone', (0.56, 0.53, 0.47))
    slate = tex_mat('ch_slate', 'slate', ROOF_COLOR['slate'])
    dark = mat('ch_dark', (0.10, 0.10, 0.13), 0.9)
    gold = mat('ch_gold', EXTRA['gold'], 0.3)

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.52, d * 0.72
    hz = 0.92
    nave = FWD * (-w * 0.10)
    box('nave', nave.x, nave.y, 0, hz, sx, sy, pale)
    gable('naveroof', nave.x, nave.y, hz, hz, sx * 1.10, sy * 1.10, 0.30 * min(w, d), slate)
    apex = hz + 0.30 * min(w, d)
    for k in (-1, 0, 1):                           # buttresses down the flank
        for f in (1, -1):
            p = nave + SIDE * (k * sy * 0.30) + FWD * (sx * 0.52 * f)
            box('buttress', p.x, p.y, 0, hz * 0.86, 0.10, 0.16, trim)
    for k in (-1, 0, 1):                           # lancet windows
        for f in (1, -1):
            p = nave + SIDE * (k * sy * 0.30) + FWD * (sx * 0.50 * f)
            box('lancet', p.x, p.y, 0.30, 0.74, 0.04, 0.09, dark)

    tower = FWD * (w * 0.02) + SIDE * (-d * 0.44)
    th = 1.75
    box('tower', tower.x, tower.y, 0, th, 0.44, 0.44, pale)
    for f in (1, -1):
        box('twbuttress', tower.x + FWD.x * 0.23 * f, tower.y + FWD.y * 0.23 * f,
            0, th * 0.72, 0.07, 0.30, trim)
    for f in (1, -1):                              # belfry openings
        box('belfry', tower.x + FWD.x * 0.23 * f, tower.y + FWD.y * 0.23 * f,
            th - 0.42, th - 0.12, 0.03, 0.16, dark)
        box('belfry2', tower.x + SIDE.x * 0.23 * f, tower.y + SIDE.y * 0.23 * f,
            th - 0.42, th - 0.12, 0.16, 0.03, dark)
    pyramid('spire', tower.x, tower.y, th, th + 0.95, 0.52, 0.52, slate)
    box('crossv', tower.x, tower.y, th + 0.95, th + 1.20, 0.035, 0.035, gold)
    box('crossh', tower.x, tower.y, th + 1.09, th + 1.13, 0.17, 0.035, gold)
    _doorway(tower + FWD * 0.23, FWD, SIDE, 0.13, 0.24, trim, dark)
    return {'apex': th + 1.20, 'wallTop': hz, 'bw': sx, 'bd': sy,
            'bell': (tower.x, tower.y, th - 0.24)}


def ch_bell(s, geo, t):
    bx, by, bz = geo['bell']
    a = math.sin(t * 2 * math.pi) * 0.70
    brass = mat('ch_brass', (0.62, 0.50, 0.22), 0.35)
    piv = Vector((bx, by, bz + 0.12))
    d = Vector((math.sin(a), 0.0, -math.cos(a))).normalized()
    c = piv + d * 0.13
    o = dome('bell', 0, 0, 0, 1.0, brass, seg=10, rings=4)
    o.scale = (0.10, 0.10, 0.12)
    o.rotation_euler = Euler((0, -a, 0))
    o.location = (c.x, c.y, c.z)
    box('headstock', bx, by, bz + 0.12, bz + 0.16, 0.24, 0.06,
        mat('ch_stock', (0.26, 0.19, 0.12), 0.9))


# The organic primitives live in blender_villager, which imports this module,
# so they are reached through a lazy delegate rather than a circular import.
def _bv():
    import blender_villager as bv
    return bv


def tube(*a, **kw):
    return _bv().tube(*a, **kw)


def ball(*a, **kw):
    return _bv().ball(*a, **kw)


def patch(*a, **kw):
    return _bv().patch(*a, **kw)


# ---------------------------------------------------------------------------
# Epoch 0 -- the Stone Age settlement
#
# Roundhouses were a ring of timber posts with hazel wattle woven between them,
# sealed with daub, under a broad conical thatch that oversails the wall so the
# rain never reaches it. There is no chimney: the smoke finds its way out
# through the thatch, which is why these roofs are always sooty at the apex.
#
# The granary is a house on stilts. The taller it stands the harder it is for
# animals to reach the grain, and the four floor beams are notched onto four
# uprights with a disc under each to stop rats climbing.
# ---------------------------------------------------------------------------
def _wattle_ring(cx, cy, r, z0, z1, m_post, m_wattle, posts=10, rows=6):
    """A ring of uprights with rods woven between them."""
    for i in range(posts):
        a = 2 * math.pi * i / posts
        cyl('post', cx + math.cos(a) * r, cy + math.sin(a) * r, z0, z1, 0.035,
            m_post, seg=6)
    for k in range(rows):
        z = z0 + (z1 - z0) * (k + 0.5) / rows
        o = cyl('wattle', cx, cy, z - 0.022, z + 0.022,
                r + (0.014 if k % 2 else -0.014), m_wattle, seg=posts * 2)
        o.name = 'wattle'


def build_hut(spec):
    """A roundhouse. Wattle and daub under a conical thatch that oversails."""
    daub = tex_mat('h0_daub', 'plaster', (0.70, 0.62, 0.48))
    wattle = tex_mat('h0_wattle', 'timber', (0.44, 0.34, 0.20))
    post = tex_mat('h0_post', 'darkwood', (0.34, 0.25, 0.16))
    thatch = tex_mat('h0_thatch', 'thatch', (0.50, 0.40, 0.20))
    soot = mat('h0_soot', (0.22, 0.19, 0.16), 0.95)
    dark = mat('h0_dark', (0.08, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    r = min(w, d) * 0.38
    wall = 0.52
    cyl('daub', 0, 0, 0, wall, r, daub, seg=18)
    _wattle_ring(0, 0, r, 0.02, wall, post, wattle, posts=10, rows=5)
    cone('thatch', 0, 0, wall - 0.04, wall + r * 1.25, r * 1.30, thatch, seg=18)
    cyl('apex', 0, 0, wall + r * 1.18, wall + r * 1.30, 0.06, soot, seg=8)
    # a low doorway with a hide over it, facing the camera
    door = FWD * (r * 0.98)
    box('doorhole', door.x, door.y, 0.02, 0.40, 0.26, 0.26, dark)
    for sx in (-1, 1):
        p = door + SIDE * (0.15 * sx)
        cyl('jamb', p.x, p.y, 0.0, 0.46, 0.035, post, seg=6)
    obox('lintel', door + UPV * 0.46, SIDE * 0.19, FWD * 0.05, UPV * 0.035, post)
    obox('hide', door + FWD * 0.03 + UPV * 0.22, SIDE * 0.13, FWD * 0.012, UPV * 0.19,
         tex_mat('h0_hideflap', 'sooty', (0.44, 0.33, 0.22)))
    return {'apex': wall + r * 1.30, 'wallTop': wall, 'bw': r * 2, 'bd': r * 2}


def build_storehouse(spec):
    """A granary on stilts, with rat discs under the floor beams."""
    post = tex_mat('s0_post', 'darkwood', (0.36, 0.26, 0.17))
    daub = tex_mat('s0_daub', 'plaster', (0.72, 0.65, 0.50))
    wattle = tex_mat('s0_wattle', 'timber', (0.46, 0.35, 0.21))
    thatch = tex_mat('s0_thatch', 'thatch', (0.52, 0.42, 0.21))
    stone = tex_mat('s0_stone', 'stone', (0.58, 0.56, 0.50))

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.44, d * 0.44
    floor, top = 0.62, 1.30
    for ox in (-1, 1):
        for oy in (-1, 1):
            px, py = ox * sx * 0.5, oy * sy * 0.5
            cyl('stilt', px, py, 0, floor - 0.10, 0.055, post, seg=8)
            cyl('ratdisc', px, py, floor - 0.11, floor - 0.05, 0.15, stone, seg=12)
    for o_ in (-1, 1):                                  # the notched floor beams
        box('beam', 0, o_ * sy * 0.5, floor - 0.05, floor, sx * 1.12, 0.07, post)
        box('beam2', o_ * sx * 0.5, 0, floor - 0.05, floor, 0.07, sy * 1.12, post)
    box('floor', 0, 0, floor, floor + 0.05, sx * 1.06, sy * 1.06, post)
    box('walls', 0, 0, floor + 0.04, top, sx, sy, daub)
    for k in range(4):                                  # woven hazel, coursed
        z = floor + 0.10 + k * (top - floor - 0.16) / 3.0
        box('weave', 0, 0, z - 0.016, z + 0.016, sx * 1.03, sy * 1.03, wattle)
    gable('roof', 0, 0, top, top, sx * 1.24, sy * 1.24, 0.22 * min(w, d), thatch)
    # the ladder, because a granary you cannot reach is a puzzle not a store
    lad0 = FWD * (sy * 0.62) - UPV * 0.0
    lad1 = FWD * (sy * 0.30) + UPV * floor
    for s_ in (-1, 1):
        seg('rail', lad0 + SIDE * 0.09 * s_, lad1 + SIDE * 0.09 * s_, 0.022, 0.022, post)
    for k in range(4):
        u = (k + 0.5) / 4.0
        p = lad0.lerp(lad1, u)
        obox('rung', p, FWD * 0.02, SIDE * 0.10, UPV * 0.014, post)
    C_sacks(spec, 3)
    return {'apex': top + 0.22 * min(w, d), 'wallTop': top, 'bw': sx, 'bd': sy,
            'floor': floor}


# ---------------------------------------------------------------------------
# epoch 0 -- the three working huts
#
# These were open lean-tos, and an open lean-to has no door: what this camera
# looks at is its closed back, so beside the town centre and the storehouse
# they read as a heap of poles rather than as a building. They are now one-room
# huts of the same family as the roundhouse -- hazel wattle, daub, thatch --
# with the doorway cut into the +X gable end, which is one of the two walls
# the camera sees, and the work that names each of them laid out in the yard
# in front of it.
#
# The yard always lies toward FWD, i.e. toward the camera. That is not a taste
# decision: the animated layers are composited over the finished body with no
# depth buffer, so a worker who strayed behind the hut would still be painted
# over its roof. Keeping every moving figure in front of the building is what
# makes that overdraw come out right.
# ---------------------------------------------------------------------------
DOOR_OUT = Vector((1.0, 0.0, 0.0))            # the +X gable end, facing camera
DOOR_ACROSS = Vector((0.0, 1.0, 0.0))


def _workhut(spec, post, daub, wattle, thatch, dark, wall=0.80, ridge=0.40,
             hw=0.115, hh=0.22):
    """One room under a thatched gable, with a doorway the camera sees into.

    Returns the point on the ground in the middle of the threshold.
    """
    w, d = float(spec['w']), float(spec['h'])
    cx, cy = -w * 0.13, d * 0.10
    sx, sy = w * 0.42, d * 0.45
    box('walls', cx, cy, 0.0, wall, sx, sy, daub)
    for k in range(3):                        # coursed hazel showing through
        z = 0.16 + k * (wall - 0.32) / 2.0
        box('weave', cx, cy, z - 0.011, z + 0.011, sx * 1.008, sy * 1.008, wattle)
    for ox in (-1, 1):                        # corner posts, only just proud:
        for oy in (-1, 1):                    # standing far off the wall they
            cyl('cornerpost', cx + ox * sx * 0.5, cy + oy * sy * 0.5,
                0.0, wall + 0.04, 0.036, post, seg=6)   # read as ladders
    # The eaves oversail, but far less over the gable ends than along the
    # sides: at thirty degrees of elevation a deep overhang on this wall hides
    # the top of the very doorway it is there to shelter.
    gable('roof', cx, cy, wall, wall, sx * 1.16, sy * 1.32, ridge, thatch)
    seg('ridgepole', Vector((cx, cy - sy * 0.68, wall + ridge + 0.01)),
        Vector((cx, cy + sy * 0.68, wall + ridge + 0.01)), 0.028, 0.028, post)
    for s_ in (-1, 1):                        # spars holding the thatch down
        for k in range(3):
            y = cy + (-0.28 + k * 0.28) * sy
            seg('spar', Vector((cx + sx * 0.56 * s_, y, wall - 0.02)),
                Vector((cx, y, wall + ridge)), 0.015, 0.015, post)
    door = Vector((cx + sx * 0.5, cy, 0.0))
    # No stone step: _doorway's sill is a slab a third of a tile deep, which
    # from up here reads as a loading ramp. A doorway this low gets a threshold
    # beam instead, which is what you actually step over.
    _doorway(door + UPV * hh, DOOR_OUT, DOOR_ACROSS, hw, hh, post, dark)
    obox('threshold', door + DOOR_OUT * 0.02 + UPV * 0.022,
         DOOR_ACROSS * (hw + 0.03), DOOR_OUT * 0.045, UPV * 0.022, post)
    return door


def _forkpost(p, h, m):
    """A post with a fork at the top -- what a bar is laid into."""
    seg('post', p, p + UPV * h, 0.030, 0.030, m)
    for s_ in (-1, 1):
        seg('fork', p + UPV * (h - 0.10),
            p + UPV * (h + 0.06) + SIDE * (0.05 * s_), 0.015, 0.015, m)


def _dryrack(centre, half, h, m):
    """Two forked posts and a bar between them, laid across the view.

    Kept deliberately low. A rack tall enough to walk under stands, on screen,
    straight across the doorway behind it, and that doorway is the one thing
    these three buildings were rebuilt to show.
    """
    for s_ in (-1, 1):
        _forkpost(centre + SIDE * (half * s_), h, m)
    seg('bar', centre + SIDE * half + UPV * h, centre - SIDE * half + UPV * h,
        0.020, 0.020, m)
    return centre + UPV * h


def _herbbunch(p, m_leaf, m_tie, scale=1.0):
    """A bundle of herbs hung head down: a tie, then sprigs fanning out below.

    Drying is the storage method the archaeobotany and the ethnography both
    point to for leaf and root alike, and a bundle hung from a bar is what
    that looks like. Drawn as fanned sprigs rather than one block because at
    forty pixels a green block is a green block and a fan reads as foliage.
    """
    obox('tie', p - UPV * 0.02, FWD * 0.016, SIDE * 0.016, UPV * 0.020, m_tie)
    for k in range(7):
        a = -0.9 + k * 0.30
        tip = p + Vector((math.sin(a) * 0.075 * scale, math.cos(a) * 0.030,
                          -0.17 * scale))
        seg('sprig', p - UPV * 0.025, tip, 0.013 * scale, 0.011 * scale, m_leaf)
    for k in range(5):                        # leaves, to give the bunch mass
        a = -0.8 + k * 0.4
        c = p + Vector((math.sin(a) * 0.055 * scale, math.cos(a) * 0.022,
                        -0.105 * scale))
        obox('leaf', c, FWD * 0.032 * scale, SIDE * 0.030 * scale,
             UPV * 0.030 * scale, m_leaf)


def build_hunter(spec):
    """A hunter's hut with the drying rack in the yard.

    Meat that is not dried or smoked within a day of the kill is lost, and
    dried strips leave nothing an excavation can find -- the storage is
    inferred from elevated caches and hearths, never dug up whole. So the rack
    stands where the hunter can watch it from his own doorway, and that short
    walk from door to rack is what the building animates.
    """
    post = mat('hu_post', (0.36, 0.26, 0.17), 0.88)
    pole = mat('hu_pole', (0.48, 0.36, 0.22), 0.88)
    daub = tex_mat('hu_daub', 'plaster', (0.70, 0.62, 0.48))
    wattle = tex_mat('hu_wattle', 'timber', (0.44, 0.34, 0.20))
    thatch = tex_mat('hu_thatch', 'thatch', (0.50, 0.40, 0.20))
    hide = tex_mat('hu_hide', 'sooty', (0.52, 0.40, 0.26))
    meat = mat('hu_meat', (0.58, 0.23, 0.19), 0.72)
    bone = mat('hu_bone', (0.80, 0.76, 0.62), 0.7)
    ash = mat('hu_ash', (0.26, 0.24, 0.22), 0.95)
    glow = mat('hu_glow', EXTRA['glow'], 0.4, emit=0.9)
    dark = mat('hu_dark', (0.08, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    door = _workhut(spec, post, daub, wattle, thatch, dark)

    rack = FWD * (w * 0.44) + SIDE * (d * 0.14)
    bar = _dryrack(rack, d * 0.20, 0.42, pole)
    for k in range(5):                                 # strips already drying
        p = bar + SIDE * (k * 0.085 * d)
        obox('strip', p - UPV * 0.13, FWD * 0.014, SIDE * 0.032, UPV * 0.12, meat)

    fire = FWD * (w * 0.16) - SIDE * (d * 0.30)
    cyl('firering', fire.x, fire.y, 0.0, 0.07, 0.19, ash, seg=10)
    cyl('embers', fire.x, fire.y, 0.05, 0.08, 0.095, glow, seg=10)
    for k in range(3):
        a = k * 2.1
        seg('log', fire + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, 0.06)),
            fire + Vector((-math.cos(a) * 0.15, -math.sin(a) * 0.15, 0.06)),
            0.020, 0.020, pole)

    # a hide pegged out on a frame against the side wall -- the other half of
    # what a hunter brings home, and that wall is one the camera can see
    hx, hy = -w * 0.16, d * 0.10 - d * 0.45 * 0.5 - 0.06
    for s_ in (-1, 1):
        seg('hidepost', Vector((hx + 0.21 * s_, hy, 0.0)),
            Vector((hx + 0.21 * s_, hy, 0.60)), 0.020, 0.020, pole)
    seg('hidebar', Vector((hx - 0.21, hy, 0.58)), Vector((hx + 0.21, hy, 0.58)),
        0.015, 0.015, pole)
    obox('pelt', Vector((hx, hy - 0.015, 0.40)), Vector((0.175, 0, 0)),
         Vector((0, 0.010, 0)), UPV * 0.155, hide)
    for k in range(4):                                 # pegged out at the edge
        obox('peg', Vector((hx - 0.15 + k * 0.10, hy - 0.022, 0.245)),
             Vector((0.012, 0, 0)), Vector((0, 0.012, 0)), UPV * 0.012, bone)

    ant = -FWD * (w * 0.34) - SIDE * (d * 0.10)
    seg('antlerpost', ant, ant + UPV * 0.72, 0.030, 0.030, pole)
    for s_ in (-1, 1):
        seg('antler', ant + UPV * 0.70, ant + UPV * 0.94 + SIDE * (0.16 * s_)
            + FWD * 0.06, 0.016, 0.014, bone)

    # He walks out of the door and comes at the rack from the side, so the
    # camera gets him three-quarter on and the empty end of the bar is free.
    stand = door + DOOR_OUT * 0.20
    hook = bar - SIDE * (d * 0.20)
    work = hook - DOOR_OUT * 0.15
    return {'apex': 1.22, 'wallTop': 0.80, 'bw': w * 0.42, 'bd': d * 0.45,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def build_gatherer(spec):
    """A gatherer's hut, hung about with everything that is drying.

    What this building has to say is "herbs", so they are on the drying frame
    in the yard, on a line under the eaves of the side wall, and heaped in the
    baskets by the door -- three places, because one rack of green reads as
    one green smudge and three read as a habit.
    """
    post = mat('ga_post', (0.38, 0.28, 0.18), 0.88)
    pole = mat('ga_pole', (0.48, 0.36, 0.22), 0.88)
    daub = tex_mat('ga_daub', 'plaster', (0.74, 0.67, 0.52))
    wattle = tex_mat('ga_wattle', 'timber', (0.46, 0.36, 0.22))
    thatch = tex_mat('ga_thatch', 'thatch', (0.54, 0.45, 0.24))
    bast = tex_mat('ga_bast', 'thatch', (0.74, 0.66, 0.40))
    herb = mat('ga_herb', (0.28, 0.44, 0.17), 0.85)
    herb2 = mat('ga_herb2', (0.42, 0.56, 0.24), 0.85)
    tie = mat('ga_tie', (0.74, 0.68, 0.46), 0.9)
    stone = tex_mat('ga_stone', 'stone', (0.54, 0.52, 0.48))
    dark = mat('ga_dark', (0.08, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    door = _workhut(spec, post, daub, wattle, thatch, dark, wall=0.76,
                    ridge=0.38)

    frame = FWD * (w * 0.42) + SIDE * (d * 0.12)
    bar = _dryrack(frame, d * 0.22, 0.42, pole)
    for k in range(6):                                 # the main drying frame
        p = bar + SIDE * ((0.02 + k * 0.072) * d)
        _herbbunch(p, herb if k % 2 else herb2, tie)

    # a second line under the eaves of the side wall, out of the sun that
    # bleaches the leaf -- and it fills a wall the camera looks straight at
    ex, ey = -w * 0.13, d * 0.10 - d * 0.45 * 0.5 - 0.05
    seg('eaveline', Vector((ex - 0.34, ey, 0.60)), Vector((ex + 0.34, ey, 0.60)),
        0.013, 0.013, pole)
    for k in range(5):
        _herbbunch(Vector((ex - 0.28 + k * 0.14, ey, 0.60)),
                   herb2 if k % 2 else herb, tie, scale=0.8)

    # baskets by the door, heaped with what came in this morning
    for ox, oy, s_ in ((0.30, -0.30, 0.15), (0.16, -0.46, 0.13),
                       (0.44, -0.14, 0.12)):
        p = FWD * (w * ox) + SIDE * (d * oy)
        cyl('basket', p.x, p.y, 0.0, s_ * 1.5, s_, bast, seg=10, r_top=s_ * 1.15)
        dome('heap', p.x, p.y, s_ * 1.38, s_ * 0.98, herb2, seg=10, rings=3)
        for j in range(3):                     # sprigs sticking out of it
            a = j * 2.1
            seg('sprig', Vector((p.x, p.y, s_ * 1.5)),
                Vector((p.x + math.cos(a) * s_ * 1.2,
                        p.y + math.sin(a) * s_ * 1.2, s_ * 2.0)),
                0.012, 0.010, herb)

    q = FWD * (w * 0.10) - SIDE * (d * 0.30)           # the saddle quern
    obox('quern', q + UPV * 0.07, FWD * 0.16, SIDE * 0.12, UPV * 0.045, stone)
    ball('muller', q + UPV * 0.13, 0.070, 0.056, 0.042, stone, FWD, SIDE)

    stand = door + DOOR_OUT * 0.20
    hook = bar - SIDE * (d * 0.22)
    work = hook - DOOR_OUT * 0.15
    return {'apex': 1.16, 'wallTop': 0.76, 'bw': w * 0.42, 'bd': d * 0.45,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def build_fisher(spec):
    """A fishing camp: a hut on short piles, net poles, a dugout hauled up."""
    pole = tex_mat('fi_pole', 'timber', (0.44, 0.33, 0.20))
    daub = tex_mat('fi_daub', 'plaster', (0.68, 0.62, 0.50))
    thatch = tex_mat('fi_thatch', 'thatch', (0.50, 0.42, 0.22))
    netm = tex_mat('fi_net', 'thatch', (0.66, 0.60, 0.42))
    fish = mat('fi_fish', (0.62, 0.64, 0.60), 0.5)
    hull = tex_mat('fi_hull', 'darkwood', (0.34, 0.25, 0.16))
    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.40, d * 0.42
    lift = 0.20
    for ox in (-1, 1):
        for oy in (-1, 1):
            cyl('pile', ox * sx * 0.5, oy * sy * 0.5, 0, lift, 0.045, pole, seg=6)
    box('deck', -w * 0.10, 0, lift, lift + 0.06, sx * 1.15, sy * 1.15, pole)
    box('walls', -w * 0.10, 0, lift + 0.05, lift + 0.58, sx, sy, daub)
    gable('roof', -w * 0.10, 0, lift + 0.58, lift + 0.58, sx * 1.24, sy * 1.24,
          0.20 * min(w, d), thatch)
    # net poles with a net slung between them
    for s_ in (-1, 1):
        p = FWD * (w * 0.30) + SIDE * (d * 0.28 * s_)
        seg('netpole', p, p + UPV * 0.84, 0.028, 0.028, pole)
    a = FWD * (w * 0.30) + SIDE * (d * 0.28) + UPV * 0.80
    b = FWD * (w * 0.30) - SIDE * (d * 0.28) + UPV * 0.80
    for k in range(5):
        z = 0.06 + k * 0.13
        seg('netrow', a - UPV * z, b - UPV * z, 0.010, 0.006, netm)
    for k in range(4):                                   # fish on the line
        t = -0.22 + k * 0.15
        p = a.lerp(b, 0.5 + t)
        obox('fish', p - UPV * 0.30, FWD * 0.02, SIDE * 0.055, UPV * 0.11, fish)
    boat = -FWD * (w * 0.20) + SIDE * (d * 0.34)
    tube('dugout', [boat - FWD * 0.52, boat, boat + FWD * 0.52],
         [(0.10, 0.07), (0.15, 0.10), (0.09, 0.06)], hull, SIDE, seg=10)
    return {'apex': lift + 0.58 + 0.20 * min(w, d), 'wallTop': lift + 0.58,
            'bw': sx, 'bd': sy, 'net': (a + b) * 0.5}


def build_lumberjack(spec):
    """A woodcutter's hut, a log pile, a chopping block and a sawing trestle.

    The saw is the point of the yard. A stone-age saw is not a metal plate but
    a row of small flint teeth bedded in resin along the underside of a wooden
    back -- the same composite construction as the hafted microlith sickles --
    and it is drawn, not pushed. Felling stays the axe's work; the saw is for
    cutting a trunk to length, which is why it lives at the trestle while the
    axe stands in the block.
    """
    post = mat('lu_post', (0.36, 0.27, 0.18), 0.88)
    pole = mat('lu_pole', (0.48, 0.36, 0.22), 0.88)
    daub = tex_mat('lu_daub', 'plaster', (0.70, 0.63, 0.49))
    wattle = tex_mat('lu_wattle', 'timber', (0.44, 0.34, 0.20))
    thatch = tex_mat('lu_thatch', 'thatch', (0.50, 0.40, 0.20))
    bark = mat('lu_bark', (0.44, 0.34, 0.22), 0.9)
    cut = tex_mat('lu_cut', 'timber', (0.76, 0.64, 0.42))
    flint = mat('lu_flint', (0.54, 0.54, 0.52), 0.55)
    resin = mat('lu_resin', (0.30, 0.24, 0.18), 0.8)
    dark = mat('lu_dark', (0.08, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    door = _workhut(spec, post, daub, wattle, thatch, dark)

    # Which way the trunk lies decides whether the saw is visible at all, and
    # it took three renders to get right. Along SIDE the sawyer at its end
    # faces straight across the view and renders edge on. Turned thirty
    # degrees the other way -- LOG_AX runs from the far side of the yard down
    # toward the camera -- he stands at the near end, nearest the camera of
    # anything in the scene, and the saw lies along the trunk between him and
    # it. That last part matters more than it sounds: the animated layers have
    # no depth against the body, so a sawyer standing behind the trunk gets
    # painted over it and the trunk appears to pass through his chest.
    LOG_AX = (FWD * 0.866 - SIDE * 0.5).normalized()
    LOG_CR = (SIDE * 0.866 + FWD * 0.5).normalized()
    tr = FWD * (w * 0.30) + SIDE * (d * 0.14)
    top, rad = 0.24, 0.090
    for s_ in (-1, 1):                                # two crossed-leg frames
        c = tr + LOG_AX * (d * 0.15 * s_)
        for k_ in (-1, 1):
            seg('leg', c + LOG_CR * (0.20 * k_),
                c - LOG_CR * (0.20 * k_) + UPV * top, 0.030, 0.030, pole)
        seg('cradle', c + LOG_CR * 0.10 + UPV * top,
            c - LOG_CR * 0.10 + UPV * top, 0.020, 0.020, pole)
    lift = UPV * (top + rad)
    tube('trunk', [tr - LOG_AX * 0.46 + lift, tr + LOG_AX * 0.46 + lift],
         [(rad, rad), (rad, rad)], bark, UPV, seg=10,
         round0=False, round1=False)
    obox('cutend', tr - LOG_AX * 0.46 + lift, LOG_AX * 0.012, LOG_CR * rad,
         UPV * rad, cut)
    kerf = tr + LOG_AX * 0.30
    obox('kerf', kerf + lift + LOG_CR * (rad * 0.72) - UPV * 0.02,
         LOG_AX * 0.010, LOG_CR * (rad * 0.5), UPV * 0.070, cut)
    for k in range(7):                                # sawdust under the kerf
        a = k * 1.1
        p = kerf + Vector((math.cos(a) * 0.10, math.sin(a) * 0.10, 0.008))
        obox('dust', p, FWD * 0.045, SIDE * 0.038, UPV * 0.008, cut)

    # Three abreast, two high and end-on to the camera, this read as a rack
    # of barrels. Laid along the trestle's own axis the logs read as timber.
    pile = -FWD * (w * 0.02) - SIDE * (d * 0.36)
    for col, row in ((-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1)):
        c = (pile + LOG_AX * (col * 0.170) + LOG_AX * (row * 0.085)
             + UPV * (0.085 + row * 0.160))
        end = 0.30 + (0.045 if (col + row) % 2 else -0.03)
        tube('log', [c - LOG_CR * 0.30, c + LOG_CR * end],
             [(0.080, 0.080), (0.080, 0.080)], bark, UPV, seg=10,
             round0=False, round1=False)
        obox('logend', c + LOG_CR * end, LOG_CR * 0.012, LOG_AX * 0.078,
             UPV * 0.078, cut)

    blk = FWD * (w * 0.06) + SIDE * (d * 0.42)        # block with the axe in it
    cyl('block', blk.x, blk.y, 0, 0.24, 0.155, bark, seg=12)
    cyl('blocktop', blk.x, blk.y, 0.235, 0.25, 0.155, cut, seg=12)
    # the axe left standing in the block: short haft, broad polished head,
    # because a stone blade is wide and blunt-shouldered, not a steel wedge
    seg('axehaft', blk + UPV * 0.26,
        blk - FWD * 0.02 + SIDE * 0.13 + UPV * 0.50, 0.017, 0.017, pole)
    obox('axehead', blk + UPV * 0.295, FWD * 0.030, SIDE * 0.090,
         UPV * 0.058, flint)
    obox('axelash', blk + UPV * 0.265, FWD * 0.022, SIDE * 0.030, UPV * 0.022,
         resin)
    for k in range(5):                                # split billets
        a = k * 1.3
        p = blk + Vector((math.cos(a) * 0.34, math.sin(a) * 0.34, 0.05))
        obox('billet', p, FWD * 0.15, SIDE * 0.05, UPV * 0.05, cut)

    # a spare saw hung on the side wall, so the tool reads in the still body
    sx_, sy_ = -w * 0.13, d * 0.10 - d * 0.45 * 0.5 - 0.04
    obox('sawback', Vector((sx_ + 0.03, sy_, 0.52)), Vector((0.18, 0, 0)),
         Vector((0, 0.012, 0)), UPV * 0.021, pole)
    obox('sawtar', Vector((sx_ + 0.03, sy_ - 0.003, 0.494)),
         Vector((0.17, 0, 0)), Vector((0, 0.010, 0)), UPV * 0.008, resin)
    for k in range(9):
        obox('sawtooth', Vector((sx_ - 0.13 + k * 0.038, sy_ - 0.006, 0.481)),
             Vector((0.010, 0, 0)), Vector((0, 0.008, 0)), UPV * 0.011, flint)
    obox('sawgrip', Vector((sx_ - 0.20, sy_, 0.52)), Vector((0.035, 0, 0)),
         Vector((0, 0.017, 0)), UPV * 0.027, pole)

    stand = door + DOOR_OUT * 0.20
    work = tr + LOG_AX * 0.66 + LOG_CR * 0.17   # beside the near end, and a
    #                                          hand's width out from the axis
    log = tr + lift
    return {'apex': 1.22, 'wallTop': 0.80, 'bw': w * 0.42, 'bd': d * 0.45,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'axis': (-LOG_AX.x, -LOG_AX.y, 0.0), 'log': (log.x, log.y, log.z)}


def build_quarry(spec):
    """A worked face: wedges driven along a line, spoil, and a drag sledge."""
    rock = tex_mat('qu_rock', 'stone', (0.60, 0.58, 0.53))
    rock2 = tex_mat('qu_rock2', 'stone', (0.48, 0.46, 0.42))
    grit = tex_mat('qu_grit', 'sooty', (0.44, 0.42, 0.38))
    pole = tex_mat('qu_pole', 'timber', (0.46, 0.35, 0.21))
    w, d = float(spec['w']), float(spec['h'])
    wedge('face', -w * 0.16, 0, 0, 0.95, w * 0.62, d * 0.68, rock)
    for k in range(4):                                   # blocks cut and stacked
        p = FWD * (w * 0.24) + SIDE * (d * (-0.26 + k * 0.18))
        obox('block', p + UPV * 0.14, FWD * 0.16, SIDE * 0.13, UPV * 0.14,
             rock if k % 2 else rock2)
    for k in range(5):                                   # the line of wedges
        p = -FWD * (w * 0.02) + SIDE * (d * (-0.22 + k * 0.11)) + UPV * 0.52
        obox('wedge', p, FWD * 0.035, SIDE * 0.022, UPV * 0.05, rock2)
    for k in range(7):                                   # spoil at the foot
        a = k * 0.9
        p = FWD * (w * 0.34) + SIDE * (d * 0.28) + Vector(
            (math.cos(a) * 0.22, math.sin(a) * 0.22, 0.04))
        ball('spoil', p, 0.075, 0.062, 0.042, grit, FWD, SIDE, seg=6, rings=3)
    sl = FWD * (w * 0.30) + SIDE * (-d * 0.34)
    for s_ in (-1, 1):
        seg('runner', sl - FWD * 0.30 + SIDE * (0.13 * s_),
            sl + FWD * 0.30 + SIDE * (0.13 * s_), 0.035, 0.030, pole)
    for k in range(3):
        p = sl + FWD * (-0.20 + k * 0.20) + UPV * 0.055
        obox('slat', p, FWD * 0.045, SIDE * 0.15, UPV * 0.018, pole)
    return {'apex': 1.05, 'wallTop': 0.80, 'bw': w * 0.6, 'bd': d * 0.6,
            'face': (-w * 0.02, 0.0, 0.0)}


# --- the people who work these places --------------------------------------
def _worker(table, t, pos, fw, tool, hands=2, age=0):
    import blender_villager as bv
    pose = {k: bv._key(t, v) for k, v in table.items()}
    place_figure(pose, pos, fw, age=age, tool=tool, hands=hands)


PICK_T = {'gf': [(0.00, 0.30), (0.18, 0.20), (0.45, 0.16), (0.72, 0.28), (0.88, 0.32)],
          'gz': [(0.00, 0.74), (0.18, 0.96), (0.45, 1.04), (0.72, 0.84), (0.88, 0.72)],
          'haft': [(0.00, -46.0), (0.18, 10.0), (0.45, 38.0), (0.72, -22.0), (0.88, -48.0)],
          'lean': [(0.00, 40.0), (0.18, 30.0), (0.45, 24.0), (0.72, 36.0), (0.88, 41.0)],
          'knee': [(0.00, 0.42), (0.18, 0.30), (0.45, 0.24), (0.72, 0.38), (0.88, 0.44)]}
STOOP_T = {'gf': [(0.00, 0.34), (0.30, 0.40), (0.60, 0.30), (0.85, 0.36)],
           'gz': [(0.00, 0.42), (0.30, 0.30), (0.60, 0.46), (0.85, 0.38)],
           'lean': [(0.00, 52.0), (0.30, 60.0), (0.60, 46.0), (0.85, 54.0)],
           'knee': [(0.00, 0.44), (0.30, 0.52), (0.60, 0.38), (0.85, 0.46)]}


def qu_cutter(s, geo, t):
    fx, fy, _ = geo['face']
    p = Vector((fx, fy, 0.0)) + FWD * 0.46
    _worker(PICK_T, t, (p.x, p.y, 0.0), -FWD, 'pick')


def fi_mender(s, geo, t):
    n = geo['net']
    p = Vector((n.x, n.y, 0.0)) - FWD * 0.38
    _worker(STOOP_T, t, (p.x, p.y, 0.0), FWD, None, hands=1)


# --- the errand ------------------------------------------------------------
# All three huts animate a job rather than a gesture. A figure swinging on the
# spot says "somebody is here"; a figure that carries something out of the
# door, puts it somewhere and comes back says what the building is for, and
# that is the only thing a 2x2 sprite has room to say.
CARRY = {'gf': 0.32, 'gz': 0.98, 'lean': 13.0}
REACH = {'gf': 0.36, 'gz': 1.24, 'lean': 2.0}


def _walkpose(t, **over):
    import blender_villager as bv
    p = {k: bv._key(t, v) for k, v in bv.WALK.items()}
    p.update(over)
    return p


def _grip(pose, p, fw):
    """Where a placed figure's hands come out, in tile units."""
    return Vector((p.x, p.y, 0.0)) + (fw * pose['gf'] + UPV * pose['gz']) / TILE_M


def _haul(t, a, b, hook, face, draw, age=0, reach=None):
    """Out of the doorway with a load, across the yard, hang it up, and back.

    The load is drawn wherever the hands are until it is hung and on the hook
    afterwards, so something actually arrives somewhere over the loop.

    `reach` is where the hands end up when the load is put down. It defaults
    to hanging something on a drying bar, which is chest high; a board waist
    high needs a different one, or the figure reaches over its own head.
    """
    reach = reach or REACH
    out = (b - a).normalized()
    if t < 0.08:                                   # straightening up outside
        u = t / 0.08
        pose = _walkpose(0.0, gf=CARRY['gf'], gz=CARRY['gz'],
                         lean=CARRY['lean'] + 24 * (1 - u), knee=0.22 * (1 - u))
        p, fw, hands = a, out, 2
    elif t < 0.40:                                 # across the yard
        u = (t - 0.08) / 0.32
        pose = _walkpose(u * 2.0, **CARRY)
        p, fw, hands = a.lerp(b, u), out, 2
    elif t < 0.62:                                 # lift it onto the bar
        u = min(1.0, (t - 0.40) / 0.17)
        s = math.sin(u * math.pi * 0.5)
        pose = _walkpose(0.0, fa=-0.20, fb=0.18,
                         gf=CARRY['gf'] + (reach['gf'] - CARRY['gf']) * s,
                         gz=CARRY['gz'] + (reach['gz'] - CARRY['gz']) * s,
                         lean=CARRY['lean'] + (reach['lean'] - CARRY['lean']) * s)
        p, fw, hands = b, face, 2
    elif t < 0.70:                                 # hands down again, empty
        u = (t - 0.62) / 0.08
        pose = _walkpose(0.0, fa=-0.20, fb=0.18, gf=reach['gf'],
                         gz=reach['gz'] - 0.26 * u, lean=reach['lean'] + 10 * u)
        p, fw, hands = b, face, 2
    elif t < 0.94:                                 # and back for the next one
        u = (t - 0.70) / 0.24
        pose = _walkpose(u * 2.0, lean=8.0)
        p, fw, hands = b.lerp(a, u), -out, 0
    else:
        pose = _walkpose(0.0, lean=8.0)
        p, fw, hands = a, -out, 0
    place_figure(pose, (p.x, p.y, 0.0), fw, age=age, tool=None, hands=hands)
    if t < 0.62:
        draw(_grip(pose, p, fw), False)
    else:
        draw(hook, True)


def hu_butcher(s, geo, t):
    """Venison out of the hut and onto the rack. Meat not dried within a day
    of the kill is lost, so this is the errand the hut exists for."""
    meat = mat('hu_meat', (0.58, 0.23, 0.19), 0.72)
    fat = mat('hu_fat', (0.80, 0.72, 0.58), 0.7)

    def draw(p, hung):
        if hung:
            obox('strip', p - UPV * 0.14, FWD * 0.014, SIDE * 0.034,
                 UPV * 0.13, meat)
        else:
            obox('slab', p, FWD * 0.030, SIDE * 0.085, UPV * 0.055, meat)
            obox('slabedge', p + UPV * 0.056, FWD * 0.028, SIDE * 0.082,
                 UPV * 0.010, fat)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          DOOR_OUT, draw)


def ga_herbal(s, geo, t):
    """A bunch of herbs carried out and hung with the rest to dry."""
    herb = mat('ga_herb', (0.28, 0.44, 0.17), 0.85)
    tie = mat('ga_tie', (0.74, 0.68, 0.46), 0.9)

    def draw(p, hung):
        _herbbunch(p if hung else p + UPV * 0.10, herb, tie,
                   scale=1.0 if hung else 0.9)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          DOOR_OUT, draw)


# The stroke of a flint-toothed saw: long, level, and worked on the draw. The
# teeth are bedded in resin along the underside of a wooden back, so a hard
# push would peel them out -- it cuts coming back, which is why the body sinks
# into the pull and the return is loose.
SAW_T = {
    'gf':   [(0.00, 0.14), (0.42, 0.50), (0.52, 0.52), (0.92, 0.16)],
    'gz':   [(0.00, 1.10), (0.42, 1.05), (0.52, 1.05), (0.92, 1.10)],
    'lean': [(0.00, 24.0), (0.42, 12.0), (0.52, 11.0), (0.92, 23.0)],
    'knee': [(0.00, 0.20), (0.42, 0.08), (0.52, 0.07), (0.92, 0.19)],
    'haft': [(0.00, -7.0), (0.42, -2.0), (0.92, -7.0)],
    'fa': [(0.0, -0.26)], 'fb': [(0.0, 0.22)],
}


def lu_sawyer(s, geo, t):
    """Crosscutting the trunk to length at the trestle, saw in one hand and
    the other flat on the log to hold it."""
    p = geo['work']
    _worker(SAW_T, t, (p[0], p[1], 0.0), Vector(geo['axis']), 'saw', hands=1)


# ---------------------------------------------------------------------------
# hand-built batch 3 -- the village that grows out of the first age
#
# Four buildings that stand next to each other on nearly every map: the field
# the grain comes from, the oven it ends up in, the house the people live in
# and the square it is sold on. Each was looked up before it was modelled, and
# in each case the reading changed the shape:
#
#   grainfarm  the ears were cut off the stalk, not the crop mown, so a reaped
#              strip is full-height headless straw and not stubble. The
#              surplus went into a timber-lined pit sunk in the ground, and
#              was kept as whole ears, threshed a day at a time.
#   bakery     the oven is a squat dome, wider across the base than it is
#              tall, and its door seats on a slant -- bottom edge inside the
#              mouth, top edge standing out of it -- so the draught enters
#              over the floor and the smoke leaves along the crown. It burns
#              faggots: tight bundles of thin branches, one to each side and
#              one or two at the back.
#   house      a dwelling-byre longhouse, family at one end and stock at the
#              other under one roof, with a drainage trench cut round the wall
#              foot, because water off its own thatch is what destroys an
#              earth-walled building first.
#   market     stalls were boards on hired trestles that came down again at
#              dusk, not shops. What stood there permanently was the cross.
# ---------------------------------------------------------------------------
def _hurdle(p0, p1, h, m_post, m_rod, posts=4, rows=4):
    """A woven hazel hurdle between two points -- pen, fold, field edge."""
    d = p1 - p0
    for i in range(posts + 1):
        p = p0 + d * (i / float(posts))
        seg('hurdlepost', p, p + UPV * h, 0.022, 0.022, m_post)
    n = Vector((-d.y, d.x, 0.0))
    n = n.normalized() * 0.020 if n.length > 1e-6 else Vector((0.02, 0.0, 0.0))
    for k in range(rows):
        z = h * (k + 0.5) / rows
        o = 1 if k % 2 else -1
        seg('hurdlerod', p0 + UPV * z + n * o, p1 + UPV * z + n * o,
            0.016, 0.013, m_rod)


def _faggot(c, along, m_bark, m_tie, L=0.20, n=9):
    """A bundle of thin branches tied twice -- one charge of oven fuel.

    The rods run ragged and slightly splayed. Cut to one length and spaced
    evenly they came out as a pallet of slats.
    """
    u = Vector((-along.y, along.x, 0.0)).normalized()
    for k in range(n):
        a = 2 * math.pi * k / n + c.x * 5.0
        r = 0.028 + 0.016 * ((k * 5) % 3)
        off = u * (math.cos(a) * r) + UPV * (math.sin(a) * r)
        ragged = L * (0.72 + 0.28 * ((k * 3) % 4) / 3.0)
        seg('faggot', c + off - along * ragged,
            c + off * 1.5 + along * (L * (0.7 + 0.3 * ((k * 7) % 3))),
            0.010, 0.010, m_bark)
    for s_ in (-1, 1):
        o = cyl('faggottie', 0, 0, -0.012, 0.012, 0.052, m_tie, seg=8)
        o.rotation_euler = UPV.rotation_difference(along).to_euler()
        p = c + along * (L * 0.45 * s_)
        o.location = (p.x, p.y, p.z)


def _loaf(c, m, r=0.055):
    ball('loaf', c, r, r * 0.88, r * 0.62, m, FWD, SIDE, seg=8, rings=5)


def _trestle_table(c, half, top, m, cross=0.20):
    """A board on two trestles: the only furniture a market square owned."""
    for s_ in (-1, 1):
        t = c + SIDE * (half * 0.72 * s_)
        for k in (-1, 1):
            seg('trestleleg', t + FWD * (cross * k) + SIDE * (0.05 * k),
                t - FWD * (cross * k * 0.15) + UPV * top, 0.020, 0.020, m)
        seg('trestlebar', t + FWD * (cross * 0.5) + UPV * (top - 0.02),
            t - FWD * (cross * 0.5) + UPV * (top - 0.02), 0.018, 0.018, m)
    obox('board', c + UPV * (top + 0.016), SIDE * half, FWD * cross,
         UPV * 0.016, m)
    return c + UPV * (top + 0.032)


def _awning(c, half, cross, z0, m_pole, m_cloth):
    """Four poles and a cloth sloped toward the front, over a stall."""
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            p = c + SIDE * (half * sx_) + FWD * (cross * sy_)
            seg('awnpole', p, p + UPV * (z0 + (0.12 if sy_ < 0 else 0.0)),
                0.020, 0.020, m_pole)
    back = c - FWD * cross + UPV * (z0 + 0.12)
    front = c + FWD * cross + UPV * z0
    n = (front - back).normalized()
    obox('awning', (back + front) * 0.5 + UPV * 0.012, SIDE * (half + 0.06),
         n * ((front - back).length * 0.5 + 0.06), UPV * 0.010, m_cloth)
    obox('valance', front - UPV * 0.055, SIDE * (half + 0.06), FWD * 0.008,
         UPV * 0.055, m_cloth)
    return front


# ---------------------------------------------------------------------------
# the grain farm
# ---------------------------------------------------------------------------
def _wheat(p, standing, ear_m, straw_m, h=0.52):
    """One tuft of emmer. Standing: three stalks, each carrying an ear, with
    awns over them. Reaped: the same straw with the head taken off it, because
    the ears were cut and the straw left where it stood."""
    tops = []
    for k in range(3):
        a = 2.1 * k + (p.x + p.y) * 3.0
        lean = Vector((math.cos(a) * 0.035, math.sin(a) * 0.035, 0.0))
        top = p + lean + UPV * (h * (0.84 + 0.10 * (k % 2)))
        seg('stalk', p, top, 0.008, 0.007, straw_m)
        tops.append((top, lean))
    if not standing:
        return
    for top, lean in tops:
        obox('ear', top + UPV * 0.055, Vector((0.018, 0.0, 0.0)),
             Vector((0.0, 0.018, 0.0)), UPV * 0.055, ear_m)
    top, lean = tops[0]
    for j in range(3):                    # the awns, which catch the light
        seg('awn', top + UPV * 0.10,
            top + UPV * 0.21 + lean * (2.2 * (j - 1)), 0.005, 0.004, ear_m)


def build_grainfarm(spec):
    """Strips of emmer, one of them being cut, and the pit the surplus goes in.

    Two readings decided the shape. The ears were cut off the stalk rather
    than the crop mown, so the reaped part of the field is full-height
    headless straw and not stubble -- a grey band inside a field of gold, not
    a shaved one. And the surplus was kept in a timber-lined pit sunk in the
    ground, sealed and opened only when it was wanted; the raised granary is
    the exception, the pit is the rule.

    The crop is built as drill rows of standing mass with ears scattered over
    the top, not as individual plants. Modelled plant by plant at a spacing
    you can afford, four tiles of corn came out as a few dozen lonely weeds:
    at sixty pixels to the tile a field has to be a surface before it can be
    stalks.
    """
    ear = tex_mat('gf_ear', 'thatch', (0.82, 0.68, 0.22))
    ear2 = tex_mat('gf_ear2', 'thatch', (0.72, 0.58, 0.18))
    cut = tex_mat('gf_cut', 'thatch', (0.60, 0.55, 0.36))
    soil = tex_mat('gf_soil', 'sooty', (0.31, 0.24, 0.15))
    soil2 = tex_mat('gf_soil2', 'sooty', (0.26, 0.20, 0.13))
    pole = tex_mat('gf_pole', 'timber', (0.46, 0.35, 0.21))
    post = tex_mat('gf_post', 'darkwood', (0.34, 0.25, 0.16))
    thatch = tex_mat('gf_thatch', 'thatch', (0.52, 0.42, 0.22))
    bast = tex_mat('gf_bast', 'thatch', (0.74, 0.66, 0.40))
    stone = tex_mat('gf_stone', 'stone', (0.58, 0.56, 0.50))
    dark = mat('gf_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])
    box('field', 0, 0, -0.02, 0.01, w * 0.98, d * 0.98, soil)

    # Where the pit, the hut and the reaper stand, and where the cut line
    # runs. The line is drawn across the view rather than into it, so the
    # reaper works in profile and neither half of the field is in front of
    # him: everything along it sits at the same distance from the camera.
    pit = FWD * 0.52 + SIDE * 1.16
    hut = -FWD * 1.24 + SIDE * 0.62
    work = FWD * 0.88 - SIDE * 0.06
    CUTLINE = -0.20

    # the drill rows: cells along the world axes, because a row laid on the
    # diagonal has axis-aligned bounds half as wide again as the row itself,
    # and the sprite is framed from those bounds
    nx, ny = 15, 13
    for i in range(nx):
        x = -w * 0.45 + i * (w * 0.90 / (nx - 1.0))
        for j in range(ny):
            y = -d * 0.43 + j * (d * 0.86 / (ny - 1.0))
            p = Vector((x, y, 0.0))
            if (p - pit).length < 0.62 or (p - hut).length < 0.98:
                continue
            if (p - work).length < 0.46:
                continue
            # The cut line wanders a little. Dead straight, the standing
            # crop ended in a flat vertical face that read as a hedge.
            standing = p.dot(SIDE) < CUTLINE + 0.09 * (((i * 3 + j) % 4) - 1.5)
            # The height varies by row, never within one. Jittered cell by
            # cell, every seam between two cells caught a shadow and the
            # field came out as a tray of golden cubes.
            jit = 0.05 * ((i % 3) / 2.0 - 0.5)
            h = (0.40 if standing else 0.22) + jit
            box('row', x, y, 0.0, h, 0.235, d * 0.082,
                ear if standing else cut)
            if not standing:                  # stubble ends, so the cut strip
                for k in range(2):            # is not a moulded grey tube
                    seg('stub', Vector((x - 0.06 + k * 0.12, y, h - 0.02)),
                        Vector((x - 0.05 + k * 0.12, y + 0.03, h + 0.07)),
                        0.008, 0.007, cut)
                continue
            # Ears over the top of the mass. Small and many: at four fat
            # ones a cell the field came out as a grid of golden cubes.
            for k in range(6):
                ex = x + (-0.085 + k * 0.034 + 0.012 * ((i + k) % 3))
                ey = y + (-0.10 + ((i * 2 + j + k * 5) % 7) * 0.033)
                obox('ear', Vector((ex, ey, h + 0.030 + 0.014 * (k % 3))),
                     Vector((0.012, 0.0, 0.0)), Vector((0.0, 0.013, 0.0)),
                     UPV * 0.034, ear2 if (i + j + k) % 2 else ear)
            for k in range(2):
                seg('awn', Vector((x - 0.05 + k * 0.10, y, h + 0.06)),
                    Vector((x - 0.03 + k * 0.10, y - 0.05, h + 0.17)),
                    0.005, 0.004, ear)

    # a handful of cut straw lying where it fell, along the line
    for k in range(6):
        c = (SIDE * (CUTLINE + 0.10) + FWD * (-0.9 + k * 0.36)
             + UPV * 0.03)
        seg('cutstraw', c - SIDE * 0.10, c + SIDE * 0.10 + FWD * 0.04,
            0.020, 0.012, cut)

    # --- the storage pit, timber-lined, its lid drawn half aside -----------
    cyl('pithole', pit.x, pit.y, -0.30, 0.03, 0.28, dark, seg=12)
    for k in range(12):                   # the lining: staves set on end
        a = 2 * math.pi * k / 12
        q = pit + Vector((math.cos(a) * 0.29, math.sin(a) * 0.29, 0.0))
        seg('stave', q - UPV * 0.28, q + UPV * 0.09, 0.032, 0.024, post)
    cyl('pitcollar', pit.x, pit.y, 0.01, 0.08, 0.40, soil2, seg=12)
    for k in range(4):                    # the lid: planks, pushed to one side
        obox('lid', pit + SIDE * 0.40 + FWD * (-0.19 + k * 0.13) + UPV * 0.12,
             SIDE * 0.26, FWD * 0.060, UPV * 0.018, pole)
    ball('lidweight', pit + SIDE * 0.40 + UPV * 0.17, 0.09, 0.075, 0.055,
         stone, FWD, SIDE)
    for k in range(2):                    # baskets of ears, waiting to go in
        b = pit - FWD * 0.46 + SIDE * (0.02 + k * 0.34)
        cyl('basket', b.x, b.y, 0.0, 0.24, 0.16, bast, seg=10, r_top=0.18)
        dome('earheap', b.x, b.y, 0.22, 0.16, ear, seg=10, rings=3)

    # --- the field hut: open to the camera, thatched, with a bench in it ---
    hx, hy = hut.x, hut.y
    hsx, hsy, hw_ = 0.86, 0.72, 0.62
    for ox in (-1, 1):
        for oy in (-1, 1):
            seg('hutpost', Vector((hx + ox * hsx * 0.5, hy + oy * hsy * 0.5, 0.0)),
                Vector((hx + ox * hsx * 0.5, hy + oy * hsy * 0.5, hw_)),
                0.030, 0.030, post)
    box('hutback', hx, hy + hsy * 0.5, 0.0, hw_, hsx * 1.02, 0.05, pole)
    box('hutside', hx - hsx * 0.5, hy, 0.0, hw_, 0.05, hsy * 1.02, pole)
    gable('hutroof', hx, hy, hw_, hw_, hsx * 1.28, hsy * 1.34, 0.26, thatch)
    obox('hutbench', Vector((hx, hy + 0.10, 0.20)), Vector((0.30, 0.0, 0.0)),
         Vector((0.0, 0.13, 0.0)), UPV * 0.022, pole)
    for k in range(2):
        b = Vector((hx + 0.22, hy - 0.16, 0.0))
        cyl('hutcrock', b.x + k * 0.16, b.y, 0.0, 0.16, 0.08, bast, seg=8,
            r_top=0.06)

    # a hurdle along the headland, keeping stock off the standing corn
    _hurdle(FWD * 1.44 + SIDE * 1.20, FWD * 1.44 - SIDE * 1.20, 0.36,
            post, pole, posts=7, rows=3)

    basket = work + SIDE * 0.34 + FWD * 0.10
    cyl('reapbasket', basket.x, basket.y, 0.0, 0.26, 0.17, bast, seg=10,
        r_top=0.19)
    dome('reapheap', basket.x, basket.y, 0.24, 0.17, ear, seg=10, rings=3)
    return {'apex': 0.92, 'wallTop': 0.46, 'bw': w * 0.5, 'bd': d * 0.5,
            'work': (work.x, work.y, 0.0), 'basket': basket}


# The reaping stroke. A sickle is not swung: the standing corn is gathered in
# the free hand, the blade drawn back through it just under the ear, and the
# handful dropped in the basket. One handful per loop, so it is a job with a
# beginning and an end rather than a twitch on the spot.
REAP_T = {
    'gf':   [(0.00, 0.46), (0.20, 0.50), (0.46, 0.24), (0.66, 0.12), (0.86, 0.40)],
    'gz':   [(0.00, 0.66), (0.20, 0.56), (0.46, 0.54), (0.66, 0.80), (0.86, 0.70)],
    'lean': [(0.00, 44.0), (0.20, 52.0), (0.46, 50.0), (0.66, 30.0), (0.86, 42.0)],
    'knee': [(0.00, 0.30), (0.20, 0.36), (0.46, 0.34), (0.66, 0.18), (0.86, 0.28)],
    'freehand': [(0.00, 0.18), (0.24, 0.22), (0.56, 0.04), (0.86, 0.16)],
    'fa': [(0.0, -0.22)], 'fb': [(0.0, 0.20)],
}


def gf_reaper(spec, geo, t):
    """One handful: reach into the corn, draw the sickle, drop the ears in."""
    import blender_villager as bv
    blade = mat('gf_blade', (0.64, 0.49, 0.22), 0.32)       # bronze
    haft = tex_mat('gf_haft', 'darkwood', (0.32, 0.24, 0.15))
    ear = tex_mat('gf_ear', 'thatch', (0.82, 0.68, 0.22))

    p = Vector(geo['work'])
    fw = SIDE                             # profile to the camera, cutting
    pose = {k: bv._key(t, v) for k, v in REAP_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=2, tool=None, hands=1)
    g = _grip(pose, p, fw)

    # the sickle: a short haft, and a blade curving back toward the hand
    seg('haft', g - fw * 0.05, g + fw * 0.09, 0.017, 0.017, haft)
    for k in range(5):
        a0, a1 = -0.35 + k * 0.42, -0.35 + (k + 1) * 0.42
        c0 = (g + fw * (0.09 + math.sin(a0) * 0.17)
              - FWD * (0.17 - math.cos(a0) * 0.17))
        c1 = (g + fw * (0.09 + math.sin(a1) * 0.17)
              - FWD * (0.17 - math.cos(a1) * 0.17))
        seg('sickle', c0, c1, 0.015, 0.005, blade)
    if 0.42 < t < 0.80:                   # the cut handful, on its way in
        base = g - fw * 0.06 + UPV * 0.02
        for k in range(4):
            a = -0.3 + k * 0.2
            seg('handful', base, base + fw * (math.cos(a) * 0.16)
                + UPV * (0.13 + 0.02 * k) - FWD * (math.sin(a) * 0.05),
                0.010, 0.009, ear)


# ---------------------------------------------------------------------------
# the sheepfarm
# ---------------------------------------------------------------------------
def _place_beast(name, pose, fw, pos):
    """Drop one animal into a building scene, at the right size.

    Mirrors place_figure(): blender_beasts builds at human/animal scale in
    metres, buildings are in tile units, and blender_beasts imports this
    module too -- so the import stays lazy, inside the function.
    """
    import blender_beasts as bb2
    before = set(bpy.data.objects)
    bb2.build_beast(name, pose, fw)
    k = 1.0 / TILE_M
    for o in bpy.data.objects:
        if o in before or o.type != 'MESH':
            continue
        o.scale = (k, k, k)
        o.location = (pos[0], pos[1], pos[2])


def build_sheepfarm(spec):
    """A hurdled fold with a shepherd's hut watching over it.

    Two things from actually reading about sheepfolds changed the model.
    First, a medieval fold was not a fixed pen but portable wattle hurdles --
    hazel or willow rods woven on driven stakes, carried in a bundle and set
    up wherever the flock was to manure that day's strip of ground before it
    went under the plough -- which is why the fence here is `_hurdle()`
    panels rather than a built wall, the same helper the grain field already
    uses to keep stock off the standing corn. Second, surviving shepherd's
    huts describe a stove in one corner and a window in each side wall so
    the shepherd could watch the flock without stepping out -- so the hut
    gets a real window on the face that looks over the pen, not a blank
    timber box with a door stamped on it.

    The flock itself is not modelled here at all: it belongs entirely to the
    animated `flock` layer, per the layer-separation rule (a still sheep
    baked into the body would double up under the animated ones or drift out
    of register with them).
    """
    grass = tex_mat('sf_grass', 'sooty', (0.32, 0.40, 0.20))
    post = tex_mat('sf_post', 'darkwood', (0.30, 0.24, 0.15))
    rod = tex_mat('sf_rod', 'timber', (0.52, 0.42, 0.24))
    thatch = tex_mat('sf_thatch', 'thatch', (0.50, 0.40, 0.19))
    plank = tex_mat('sf_plank', 'timber', (0.42, 0.31, 0.18))
    trim = tex_mat('sf_trim', 'darkwood', (0.30, 0.22, 0.14))
    dark = mat('sf_dark', (0.08, 0.07, 0.06), 0.95)
    # 'thatch' gives a fibrous banded bump instead of 'plaster's smooth
    # masonry-like one -- raw fleece has to read as wool, not as a stone by
    # the door, and the first pass came out as exactly that.
    wool = tex_mat('sf_wool', 'thatch', (0.74, 0.66, 0.46))
    bast = tex_mat('sf_bast', 'thatch', (0.70, 0.62, 0.40))

    w, d = float(spec['w']), float(spec['h'])
    box('field', 0, 0, -0.01, 0.01, w * 0.98, d * 0.98, grass)

    # --- the fold: hurdles around the pen, a gap left at the front for the
    # shepherd to work through, the way a hurdle line is actually opened -----
    sx, sy = w * 0.84, d * 0.84
    nw = Vector((-sx * 0.5, sy * 0.5, 0.0))
    ne = Vector((sx * 0.5, sy * 0.5, 0.0))
    se = Vector((sx * 0.5, -sy * 0.5, 0.0))
    sw = Vector((-sx * 0.5, -sy * 0.5, 0.0))
    H = 0.34
    gate_x = sx * 0.08
    gateL = Vector((gate_x - sx * 0.20, -sy * 0.5, 0.0))
    gateR = Vector((gate_x + sx * 0.20, -sy * 0.5, 0.0))
    _hurdle(nw, ne, H, post, rod, posts=5, rows=3)          # back
    _hurdle(ne, se, H, post, rod, posts=4, rows=3)          # +X side, camera-visible
    _hurdle(sw, nw, H, post, rod, posts=4, rows=3)          # -X side
    _hurdle(sw, gateL, H, post, rod, posts=2, rows=3)       # front, left of the gate
    _hurdle(gateR, se, H, post, rod, posts=2, rows=3)       # front, right of the gate

    # --- the shepherd's hut, tucked in the back corner, clear of the pen ----
    hx, hy = -sx * 0.28, sy * 0.24
    hsx, hsy, hw_ = 0.58, 0.50, 0.46
    # Walled on all four sides, unlike the grain field's open-post shelter --
    # a shepherd's hut had to be closed up, with a stove inside and a window
    # in each side wall to watch the flock without stepping out into the cold.
    for ox in (-1, 1):
        for oy in (-1, 1):
            seg('hutpost', Vector((hx + ox * hsx * 0.5, hy + oy * hsy * 0.5, 0.0)),
                Vector((hx + ox * hsx * 0.5, hy + oy * hsy * 0.5, hw_)), 0.028, 0.028, post)
    box('hutback', hx, hy + hsy * 0.5, 0.0, hw_, hsx * 1.02, 0.05, plank)
    box('hutside', hx - hsx * 0.5, hy, 0.0, hw_, 0.05, hsy * 1.02, plank)
    box('hutfront', hx, hy - hsy * 0.5, 0.0, hw_, hsx * 1.02, 0.05, plank)
    box('hutside2', hx + hsx * 0.5, hy, 0.0, hw_, 0.05, hsy * 1.02, plank)
    gable('hutroof', hx, hy, hw_, hw_, hsx * 1.26, hsy * 1.30, 0.20, thatch)
    # the window that lets the shepherd watch the flock without stepping out,
    # on the wall facing the pen (the +X face, which the camera also sees)
    _doorway(Vector((hx + hsx * 0.5, hy, hw_ * 0.56)), Vector((1, 0, 0)),
             Vector((0, 1, 0)), 0.14, 0.14, trim, dark)
    # the doorway, on the -Y face toward the gate
    _doorway(Vector((hx, hy - hsy * 0.5, hw_ * 0.42)), Vector((0, -1, 0)),
             Vector((1, 0, 0)), 0.16, 0.30, trim, dark, step=post)

    # --- clutter: a woolsack and a basket of fleeces against the hut's +X
    # wall -- the camera-visible face, not the -X one hidden behind the hut
    # -- a trough along the fence clear of the gate where the shepherd works
    sackx, sacky = hx + hsx * 0.5 + 0.15, hy - hsy * 0.32
    cyl('woolsack', sackx, sacky, 0.0, 0.24, 0.13, wool, seg=10, r_top=0.08)
    box('sacktie', sackx, sacky, 0.22, 0.26, 0.09, 0.09, trim)
    b = Vector((hx + hsx * 0.5 + 0.13, hy - hsy * 0.60, 0.0))
    cyl('woolbasket', b.x, b.y, 0.0, 0.15, 0.11, bast, seg=8, r_top=0.09)
    dome('fleece', b.x, b.y, 0.13, 0.10, wool, seg=8, rings=3)
    # the trough: a hollow basin, not a flat board -- raised side and end
    # walls around a sunken, darker floor so it actually reads as holding
    # something rather than as a stack of planks
    tx, ty = sx * 0.5 - 0.32, -sy * 0.08
    tw, td, th = 0.44, 0.18, 0.15
    box('troughbase', tx, ty, 0.0, 0.03, tw, td, plank)
    for side in (-1, 1):
        box('troughwall', tx, ty + side * (td * 0.5 - 0.015), 0.0, th, tw, 0.03, plank)
    for end in (-1, 1):
        box('troughend', tx + end * (tw * 0.5 - 0.02), ty, 0.0, th, 0.04, td, plank)
    box('troughinner', tx, ty, 0.03, 0.11, tw * 0.84, td * 0.62, dark)

    apex = hw_ + 0.20
    return {'apex': apex, 'wallTop': hw_, 'bw': sx, 'bd': sy,
            'work': (gate_x, -sy * 0.5 + 0.30, 0.0),
            # spread across the whole meadow, one to each open quarter, rather
            # than bunched together by the hut -- a fold this size would never
            # have its flock standing on top of itself
            'flock': [((-sx * 0.30, -sy * 0.28, 0.0), Vector((0.65, 0.30, 0.0)).normalized(), 0.00),
                      ((sx * 0.28, -sy * 0.34, 0.0), Vector((-0.30, -1.0, 0.0)).normalized(), 0.34),
                      ((sx * 0.06, sy * 0.32, 0.0), Vector((0.90, -0.20, 0.0)).normalized(), 0.67)],
            # out in the open pasture, upper-right quadrant -- clear of the
            # hut (the west-fence spot tried before this one still put him
            # against the hut wall), the gate, the trough and every flock
            # position, so he reads as resting in the field, not by a wall
            'sleeper': (sx * 0.22, sy * 0.22, 0.0)}


# Undyed medieval fleece was rarely a uniform white -- it ran from cream
# through grey to a dark moorit brown -- so the flock is tinted that way
# instead of stamped out from one colour. `beast_pose(GRAZE)` (in
# blender_beasts.py) already supplies the full head-down/sway/tail/ear
# grazing cycle; this layer just calls it three times, out of step, with
# three different fleece tints.
SHEEP_TINTS = [(0.80, 0.76, 0.66), (0.56, 0.51, 0.42), (0.34, 0.26, 0.18)]


def sf_flock(spec, geo, t):
    """Two or three sheep grazing in the fold, never quite in step."""
    import blender_beasts as bb2
    sp = bb2.SPECIES['sheep']
    saved_coat = sp['coat']
    try:
        for i, (pos, fw, offset) in enumerate(geo['flock']):
            sp['coat'] = SHEEP_TINTS[i % len(SHEEP_TINTS)]
            pose = bb2.beast_pose(bb2.GRAZE)((t + offset) % 1.0)
            _place_beast('sheep', pose, fw, pos)
    finally:
        sp['coat'] = saved_coat


# The shepherd stoops to the gate hurdle to look a ewe over, then straightens
# -- a real check with a beginning and an end, not an idle sway. Poses
# reuse the same vocabulary gf_reaper's REAP_T does (lean/knee/freehand).
SHEP_T = {
    'lean':     [(0.00, 6.0), (0.18, 8.0), (0.40, 34.0), (0.62, 34.0),
                 (0.82, 14.0), (1.00, 6.0)],
    'knee':     [(0.00, 0.0), (0.18, 0.02), (0.40, 0.34), (0.62, 0.34),
                 (0.82, 0.10), (1.00, 0.0)],
    'freehand': [(0.00, 0.10), (0.40, 0.32), (0.62, 0.32), (1.00, 0.10)],
    # gf/gz are the crook hand's grip point, and have to move on the same
    # phase as lean/knee -- a single fixed keyframe here (the first pass)
    # meant the grip never moved, so the crook stayed nailed in place while
    # the body stooped and rose around it.
    'gf': [(0.00, 0.16), (0.40, 0.24), (0.62, 0.24), (1.00, 0.16)],
    'gz': [(0.00, 1.02), (0.40, 0.60), (0.62, 0.60), (1.00, 1.02)],
}


def sf_shepherd(spec, geo, t):
    """One look at the flock: stoop at the gate, check a ewe, straighten."""
    import blender_villager as bv
    haft = tex_mat('sf_haft', 'darkwood', (0.32, 0.24, 0.15))
    # worn horn, not iron -- a grey hook against a grey figure vanished in
    # the first preview, so the crook's head is pale wood/horn instead
    horn = mat('sf_horn', (0.68, 0.60, 0.44), 0.45)

    p = Vector(geo['work'])
    fw = SIDE                             # profile to the camera, like the reaper
    pose = {k: bv._key(t, v) for k, v in SHEP_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=1)

    # the crook, gripped in the shepherd's tool hand exactly the way
    # gf_reaper's sickle is -- the 'freehand' is busy on the ewe, so the
    # other hand carries the crook. Two more mistakes on top of the fixed
    # grip above: planting the foot on the ground (base.z forced to 0) threw
    # away the grip's own height, so the shaft's length was whatever was
    # left over above a fixed 0.62-unit top -- taller than the whole
    # figure (~0.61 units at this scale) and, at a flat 0.020 radius,
    # thick enough to read as a fence rail. Handheld like the sickle, short
    # on both sides of the grip, is both correctly sized and correctly
    # anchored to the moving hand.
    g = _grip(pose, p, fw)
    base = g - UPV * 0.20
    top = g + UPV * 0.14
    seg('crookshaft', base, top, 0.010, 0.010, haft)
    # the curled hook, swung out along SIDE (across the screen) rather than
    # FWD (nearly into it) -- curled the other way, the whole hook foreshortened
    # to a cap on the shaft's end and never read at all
    for k in range(5):
        a0, a1 = math.pi * k / 5.0, math.pi * (k + 1) / 5.0
        c0 = top + SIDE * (math.sin(a0) * 0.075) + UPV * (math.cos(a0) * 0.075 - 0.075)
        c1 = top + SIDE * (math.sin(a1) * 0.075) + UPV * (math.cos(a1) * 0.075 - 0.075)
        seg('crookhook', c0, c1, 0.009, 0.007, horn)


def sf_sleeper(spec, geo, t):
    """A second shepherd, dozing on the grass -- not every hand on a flock is
    tending it at once. Reuses blender_villager's own 'IDLE' table (seated,
    knees up, breathing) rather than inventing a lying-down pose the rig was
    never built for; that table already carries its own slow breathing sway
    in 'lean', so it is worth the second animated layer rather than a
    one-frame statue in the body.
    """
    import blender_villager as bv
    p = Vector(geo['sleeper'])
    fw = Vector((-1.0, 0.35, 0.0)).normalized()
    pose = {k: bv._key(t, v) for k, v in bv.IDLE.items()}
    # hands=1 sends one arm to the tool-grip point -- fine for gf_reaper's
    # sickle, but with no tool and IDLE's sit=1.0 not lowering that grip (its
    # z stays at the DEFAULTS standing height), it reads as a raised, alert
    # arm instead of a sleeping one. hands=0 leaves both arms free to swing
    # naturally at rest.
    place_figure(pose, (p.x, p.y, 0.0), fw, age=4, tool=None, hands=0)


# ---------------------------------------------------------------------------
# the bakery
# ---------------------------------------------------------------------------
def build_bakery(spec):
    """A bakehouse with the oven standing free in its yard.

    The oven is the building. It is a squat masonry dome -- wider across the
    base than it is high, which is the shape that holds the heat once the fire
    has been raked out -- and it stands outside under its own pentice, which
    is where a village oven usually was: it is a fire risk, and it is used by
    more households than the one that owns the roof behind it.
    """
    brick = tex_mat('bk_brick', 'brick', (0.56, 0.30, 0.22))
    brick2 = tex_mat('bk_brick2', 'brick', (0.44, 0.24, 0.18))
    sooted = tex_mat('bk_sooted', 'brick', (0.28, 0.19, 0.15))   # round the mouth
    tiles = tex_mat('bk_tile', 'tile', (0.58, 0.24, 0.15))
    oak = tex_mat('bk_oak', 'darkwood', (0.34, 0.25, 0.16))
    pole = tex_mat('bk_pole', 'timber', (0.46, 0.35, 0.21))
    bark = tex_mat('bk_bark', 'timber', (0.38, 0.30, 0.19))
    crust = tex_mat('bk_crust', 'thatch', (0.72, 0.52, 0.26))
    doughm = mat('bk_dough', (0.86, 0.80, 0.64), 0.9)
    twine = mat('bk_twine', (0.44, 0.36, 0.22), 0.9)
    glow = mat('bk_glow', (1.00, 0.46, 0.10), 0.4, emit=2.6)
    dark = mat('bk_dark', (0.07, 0.06, 0.05), 0.96)
    flour = tex_mat('bk_flour', 'plaster', (0.86, 0.81, 0.68))

    w, d = float(spec['w']), float(spec['h'])
    cx, cy = -w * 0.17, d * 0.15
    sx, sy = w * 0.44, d * 0.50
    wall, ridge = 1.02, 0.50

    box('plinth', cx, cy, -0.02, 0.12, sx * 1.06, sy * 1.06, brick2)
    box('walls', cx, cy, 0.05, wall, sx, sy, brick)
    gable('roof', cx, cy, wall, wall, sx * 1.22, sy * 1.16, ridge, tiles)
    seg('ridgetile', Vector((cx, cy - sy * 0.60, wall + ridge + 0.01)),
        Vector((cx, cy + sy * 0.60, wall + ridge + 0.01)), 0.036, 0.030, brick2)

    # The door goes on the long wall the camera looks straight at. The gable
    # end is not free: the oven and its flue have to stand off that end.
    door = Vector((cx + sx * 0.20, cy - sy * 0.5, 0.0))
    _doorway(door + UPV * 0.30, Vector((0.0, -1.0, 0.0)),
             Vector((1.0, 0.0, 0.0)), 0.15, 0.30, oak, dark)
    obox('doorstep', door - Vector((0.0, 0.06, 0.0)) + UPV * 0.02,
         Vector((0.20, 0.0, 0.0)), Vector((0.0, 0.07, 0.0)), UPV * 0.022, brick2)

    # the shop window: a shutter let down on chains to make a counter, which
    # is how bread left a bakehouse before bread was sold out of shops
    shw = Vector((cx - sx * 0.28, cy - sy * 0.5, 0.0))
    obox('winhole', shw - Vector((0.0, 0.03, 0.0)) + UPV * 0.66,
         Vector((0.19, 0.0, 0.0)), Vector((0.0, 0.05, 0.0)), UPV * 0.14, dark)
    obox('counter', shw - Vector((0.0, 0.19, 0.0)) + UPV * 0.50,
         Vector((0.21, 0.0, 0.0)), Vector((0.0, 0.17, 0.0)), UPV * 0.014, oak)
    for s_ in (-1, 1):
        seg('chain', shw + Vector((0.19 * s_, -0.02, 0.79)),
            shw + Vector((0.19 * s_, -0.35, 0.51)), 0.007, 0.007, oak)
    for k in range(3):
        _loaf(shw + Vector((-0.13 + k * 0.13, -0.20, 0.53)), crust, 0.050)

    # --- the oven ----------------------------------------------------------
    # Set out in the yard beside the house rather than in front of it: at this
    # elevation anything standing between the camera and the wall takes the
    # door with it, and the door is what says the bakehouse is a building.
    oven = Vector((0.72, -0.72, 0.0))
    r_ov = 0.44
    cyl('ovenbase', oven.x, oven.y, 0.0, 0.17, r_ov * 1.08, brick2, seg=12)
    o = dome('ovendome', 0, 0, 0, r_ov, brick, seg=16, rings=6)
    o.scale = (1.0, 1.0, 0.62)            # wider across the base than it is tall
    o.location = (oven.x, oven.y, 0.15)
    cyl('ovenband', oven.x, oven.y, 0.16, 0.22, r_ov * 1.02, brick2, seg=12)

    mouth = oven + FWD * (r_ov * 0.92) + UPV * 0.30
    obox('mouthhole', mouth - FWD * 0.06, SIDE * 0.115, FWD * 0.10,
         UPV * 0.115, dark)
    obox('ovenfloor', mouth - FWD * 0.02 - UPV * 0.10, SIDE * 0.105,
         FWD * 0.11, UPV * 0.022, glow)
    for s_ in (-1, 1):                    # jambs, burnt black by use
        obox('mouthjamb', mouth + SIDE * (0.145 * s_) + FWD * 0.02,
             SIDE * 0.033, FWD * 0.055, UPV * 0.150, sooted)
    for k in range(5):                    # a flat arch of voussoirs over it
        a = math.pi * (k + 0.5) / 5.0
        obox('voussoir', mouth + SIDE * (math.cos(a) * 0.145)
             + UPV * (0.125 + math.sin(a) * 0.050) + FWD * 0.02,
             SIDE * 0.036, FWD * 0.055, UPV * 0.040, sooted)

    # The leaf seats on a slant -- bottom edge inside the mouth, top edge
    # standing out of it -- so the draught is drawn in over the oven floor and
    # the smoke leaves along the crown. It is stood aside while the oven is
    # being loaded, still leaning at the angle it works at.
    leaf_up = (UPV * math.cos(math.radians(24))
               + FWD * math.sin(math.radians(24))).normalized()
    lp = oven + FWD * (r_ov * 0.50) + SIDE * (r_ov * 0.94) + UPV * 0.20
    obox('ovenleaf', lp, SIDE * 0.020, FWD * 0.125, leaf_up * 0.155, oak)
    seg('leafhandle', lp + FWD * 0.10 + leaf_up * 0.02,
        lp + FWD * 0.25 + leaf_up * 0.02, 0.014, 0.014, oak)

    # the hood and short flue over the mouth: with a faggot oven the smoke
    # comes back out of the doorway, so that is where the chimney belongs
    hood = mouth + UPV * 0.26
    obox('hood', hood, SIDE * 0.20, FWD * 0.15, UPV * 0.075, sooted)
    box('flue', hood.x, hood.y, hood.z + 0.06, hood.z + 0.60, 0.20, 0.20, brick2)
    box('fluecap', hood.x, hood.y, hood.z + 0.58, hood.z + 0.64, 0.27, 0.27,
        sooted)
    # No pentice over it. A roof on posts above the oven is what a village
    # oven usually had and it is the one thing this camera cannot be given:
    # a flat panel at head height buried the dome, the mouth and the fire
    # under a plain red slab.

    for k in range(3):                    # the fuel: faggots, stacked to hand
        _faggot(Vector((0.16 + (k % 2) * 0.06, -1.20 + (k % 2) * 0.14,
                        0.07 + (k // 2) * 0.13), ), SIDE, bark, twine)

    # the trough the dough is worked in, and the loaves proving beside it
    tr = Vector((-1.22, -0.50, 0.0))
    for s_ in (-1, 1):
        seg('troughleg', tr + SIDE * (0.24 * s_),
            tr + SIDE * (0.24 * s_) + UPV * 0.36, 0.026, 0.026, oak)
    obox('trough', tr + UPV * 0.42, SIDE * 0.30, FWD * 0.17, UPV * 0.075, oak)
    obox('troughflour', tr + UPV * 0.49, SIDE * 0.26, FWD * 0.13,
         UPV * 0.012, flour)
    for k in range(3):
        _loaf(tr + SIDE * (-0.16 + k * 0.16) + UPV * 0.52, doughm, 0.048)

    rack = Vector((-0.42, -1.24, 0.0))
    top = _trestle_table(rack, 0.34, 0.42, pole, cross=0.15)
    for row in range(2):
        for k in range(4):
            _loaf(top + SIDE * (-0.24 + k * 0.16)
                  + FWD * (-0.06 + row * 0.12) + UPV * 0.03, crust, 0.053)

    for k in range(4):                    # the flour, in from the mill
        p = Vector((-1.02, -0.96, 0.0)) + SIDE * (k % 2) * 0.24
        cyl('flourbelly', p.x, p.y, (k // 2) * 0.26, (k // 2) * 0.26 + 0.20,
            0.115, flour, seg=10, r_top=0.10)
        cyl('flourneck', p.x, p.y, (k // 2) * 0.26 + 0.20,
            (k // 2) * 0.26 + 0.25, 0.098, flour, seg=10, r_top=0.048)

    # The baker works from the side of the mouth, not in front of it. Facing
    # a mouth that faces the camera puts his back to us and his body over the
    # one thing worth seeing -- the fire. From here he is in profile and the
    # peel goes across the frame into the glow.
    stand = door - Vector((0.0, 0.28, 0.0))
    work = mouth + SIDE * 0.62 + FWD * 0.05
    # The apex is the ridge, not the oven flue: the pennant reads this, and
    # measured off the flue it flew halfway down the roof.
    return {'apex': wall + ridge + 0.04, 'wallTop': wall, 'bw': sx, 'bd': sy,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'mouth': mouth}


def _peel(grip, dirv, reach, m):
    """A baker's peel. It is long precisely so the hands never come near the
    mouth, so its length is what puts the loaves where they belong."""
    dirv = Vector((dirv.x, dirv.y, 0.0)).normalized()
    tip = grip + dirv * reach
    seg('peelshaft', grip - dirv * 0.16, tip - dirv * 0.20, 0.016, 0.014, m)
    obox('peelblade', tip - dirv * 0.09, dirv * 0.13,
         Vector((-dirv.y, dirv.x, 0.0)) * 0.10, UPV * 0.008, m)
    return tip - dirv * 0.09


def ba_baker(spec, geo, t):
    """Out of the bakehouse with a batch of risen loaves, into the oven on the
    peel, and back for the next."""
    crust = tex_mat('bk_crust', 'thatch', (0.72, 0.52, 0.26))
    doughm = mat('bk_dough', (0.86, 0.80, 0.64), 0.9)
    peelwood = tex_mat('bk_peel', 'timber', (0.62, 0.50, 0.32))

    a, b = Vector(geo['stand']), Vector(geo['work'])
    mouth = geo['mouth']
    out = (b - a).normalized()

    if t < 0.10:                          # straightening up outside the door
        u = t / 0.10
        pose = _walkpose(0.0, gf=0.34, gz=0.92, lean=14.0 + 22 * (1 - u),
                         knee=0.20 * (1 - u))
        p, fw, phase, reach = a, out, 'load', 0.34
    elif t < 0.38:                        # across the yard
        u = (t - 0.10) / 0.28
        pose = _walkpose(u * 2.0, gf=0.34, gz=0.92, lean=14.0)
        p, fw, phase, reach = a.lerp(b, u), out, 'load', 0.34
    elif t < 0.56:                        # the thrust into the mouth
        u = min(1.0, (t - 0.38) / 0.13)
        sn = math.sin(u * math.pi * 0.5)
        pose = _walkpose(0.0, fa=-0.24, fb=0.22, gf=0.34 + 0.24 * sn,
                         gz=0.92 - 0.10 * sn, lean=10.0 + 12 * sn,
                         knee=0.10 * sn)
        p, fw = b, -SIDE
        phase, reach = ('load' if u < 0.74 else 'empty'), 0.30 + 0.22 * sn
    elif t < 0.68:                        # draw the peel out again, bare
        u = (t - 0.56) / 0.12
        pose = _walkpose(0.0, fa=-0.24, fb=0.22, gf=0.58 - 0.24 * u,
                         gz=0.82 + 0.10 * u, lean=22.0 - 12 * u,
                         knee=0.10 * (1 - u))
        p, fw, phase, reach = b, -SIDE, 'empty', 0.52 - 0.22 * u
    elif t < 0.94:                        # back for the next batch
        u = (t - 0.68) / 0.26
        pose = _walkpose(u * 2.0, gf=0.28, gz=0.84, lean=8.0)
        p, fw, phase, reach = b.lerp(a, u), -out, 'empty', 0.30
    else:
        pose = _walkpose(0.0, gf=0.28, gz=0.84, lean=8.0)
        p, fw, phase, reach = a, -out, 'empty', 0.30

    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=2)
    blade = _peel(_grip(pose, p, fw), fw, reach, peelwood)
    if phase == 'load':
        for k in range(3):
            _loaf(blade + SIDE * (-0.07 + k * 0.07) + UPV * 0.035,
                  doughm, 0.042)
    # what has already gone in stays where it was put
    for k in range(3):
        _loaf(mouth + FWD * 0.02 + SIDE * (-0.07 + k * 0.07) - UPV * 0.072,
              crust, 0.042)


# ---------------------------------------------------------------------------
# the house
# ---------------------------------------------------------------------------
def build_house(spec):
    """A dwelling-byre longhouse: the family at one end, the stock at the
    other, under one roof and behind one wall.

    That is what the excavated plans of these houses are -- a long rectangle
    with a partition and two doors, not a cottage. The trench cut round the
    wall foot is the other thing every plan shows: an earth-walled house is
    destroyed by the water coming off its own thatch long before it is
    destroyed by anything else, so the water is led away from the sill.
    """
    daub = tex_mat('ho_daub', 'plaster', (0.80, 0.74, 0.60))
    post = tex_mat('ho_post', 'darkwood', (0.36, 0.27, 0.17))
    pole = tex_mat('ho_pole', 'timber', (0.48, 0.37, 0.22))
    thatch = tex_mat('ho_thatch', 'thatch', (0.54, 0.44, 0.22))
    soot = mat('ho_soot', (0.24, 0.21, 0.17), 0.96)
    dark = mat('ho_dark', (0.08, 0.07, 0.06), 0.96)
    earth = tex_mat('ho_earth', 'sooty', (0.24, 0.19, 0.13))
    stone = tex_mat('ho_stone', 'stone', (0.56, 0.54, 0.49))
    dung = tex_mat('ho_dung', 'sooty', (0.33, 0.27, 0.17))
    straw = tex_mat('ho_straw', 'thatch', (0.70, 0.60, 0.34))

    w, d = float(spec['w']), float(spec['h'])
    cx, cy = -w * 0.02, d * 0.02
    lng, acr = w * 0.82, d * 0.44         # long axis along X, ridge along X
    # The eaves barely oversail on the two walls the camera looks at. A thatch
    # that carries its water clear of an earth wall has to project much
    # further than this, and it did -- but the sun is at sixty degrees here,
    # and the first pass put the whole of both doorways under the overhang.
    wall, ridge = 0.66, 0.52

    # the trench, which is cut before anything stands on the sill
    for s_ in (-1, 1):
        box('trench', cx, cy + (acr * 0.5 + 0.12) * s_, -0.07, 0.012,
            lng + 0.34, 0.16, earth)
        box('trench2', cx + (lng * 0.5 + 0.12) * s_, cy, -0.07, 0.012,
            0.16, acr + 0.34, earth)
    box('sill', cx, cy, -0.01, 0.07, lng * 1.04, acr * 1.06, stone)
    box('walls', cx, cy, 0.05, wall, lng, acr, daub)
    # the wall is split timbers set on end and pegged to a plate; the daub is
    # the skin over them, and the timbers still show through it
    for k in range(9):
        x = cx - lng * 0.5 + lng * (k + 0.5) / 9.0
        for s_ in (-1, 1):
            cyl('wallpost', x, cy + acr * 0.5 * s_, 0.04, wall + 0.02, 0.028,
                post, seg=6)
    for s_ in (-1, 1):
        box('plate', cx, cy + acr * 0.5 * s_, wall - 0.02, wall + 0.04,
            lng * 1.02, 0.06, post)

    o = gable('roof', 0, 0, wall, wall, acr * 1.18, lng * 1.10, ridge, thatch)
    o.rotation_euler = Euler((0, 0, math.radians(90)))
    o.location = (cx, cy, 0)
    # No chimney. The smoke finds its way out through the thatch, which is
    # why these roofs are black over the hearth end and clean over the byre --
    # so the ridge is laid in two pieces, one of them sooted.
    seg('ridgepole', Vector((cx - lng * 0.56, cy, wall + ridge + 0.01)),
        Vector((cx + lng * 0.04, cy, wall + ridge + 0.01)), 0.030, 0.026, pole)
    seg('ridgesoot', Vector((cx + lng * 0.02, cy, wall + ridge + 0.01)),
        Vector((cx + lng * 0.56, cy, wall + ridge + 0.01)), 0.032, 0.028, soot)
    for k in range(5):                    # spars weighting the thatch down
        x = cx - lng * 0.44 + k * lng * 0.22
        seg('spar', Vector((x, cy - acr * 0.74, wall - 0.03)),
            Vector((x, cy, wall + ridge)), 0.014, 0.014, pole)

    # --- the two doors, both on the wall the camera looks at ---------------
    yw = cy - acr * 0.5
    door = Vector((cx + lng * 0.26, yw, 0.0))
    _doorway(door + UPV * 0.26, Vector((0.0, -1.0, 0.0)),
             Vector((1.0, 0.0, 0.0)), 0.13, 0.26, post, dark)
    obox('threshold', door + Vector((0.0, -0.05, 0.024)),
         Vector((0.16, 0.0, 0.0)), Vector((0.0, 0.06, 0.0)), UPV * 0.024, post)
    obox('bench', door + Vector((0.40, -0.14, 0.20)), Vector((0.22, 0.0, 0.0)),
         Vector((0.0, 0.08, 0.0)), UPV * 0.022, pole)
    for s_ in (-1, 1):
        seg('benchleg', door + Vector((0.40 + 0.17 * s_, -0.14, 0.0)),
            door + Vector((0.40 + 0.17 * s_, -0.14, 0.20)), 0.020, 0.020, pole)

    byre = Vector((cx - lng * 0.28, yw, 0.0))
    obox('byrehole', byre - Vector((0.0, 0.04, 0.0)) + UPV * 0.24,
         Vector((0.21, 0.0, 0.0)), Vector((0.0, 0.06, 0.0)), UPV * 0.24, dark)
    for s_ in (-1, 1):
        seg('byrejamb', byre + Vector((0.24 * s_, 0.0, 0.0)),
            byre + Vector((0.24 * s_, 0.0, 0.52)), 0.030, 0.030, post)
    obox('byrelintel', byre + UPV * 0.53, Vector((0.28, 0.0, 0.0)),
         Vector((0.0, 0.05, 0.0)), UPV * 0.035, post)
    for k in range(3):                    # a hurdle set across the opening
        obox('byrebar', byre - Vector((0.0, 0.07, 0.0))
             + UPV * (0.09 + k * 0.13), Vector((0.21, 0.0, 0.0)),
             Vector((0.0, 0.014, 0.0)), UPV * 0.020, pole)
    obox('bedding', byre + Vector((0.0, -0.20, 0.03)),
         Vector((0.24, 0.0, 0.0)), Vector((0.0, 0.16, 0.0)), UPV * 0.030, straw)

    # the yard in front of the byre: a fold of hurdles and the midden
    p0 = Vector((cx - lng * 0.62, yw - 0.18, 0.0))
    p1 = Vector((cx - lng * 0.62, yw - 0.84, 0.0))
    p2 = Vector((cx + lng * 0.02, yw - 0.84, 0.0))
    _hurdle(p0, p1, 0.34, post, pole, posts=2, rows=3)
    _hurdle(p1, p2, 0.34, post, pole, posts=3, rows=3)
    md = Vector((cx - lng * 0.36, yw - 0.54, 0.0))
    dome('midden', md.x, md.y, 0.0, 0.19, dung, seg=10, rings=3)
    for k in range(4):
        a = k * 1.6
        seg('mucked',
            md + Vector((math.cos(a) * 0.14, math.sin(a) * 0.14, 0.03)),
            md + Vector((math.cos(a) * 0.24, math.sin(a) * 0.24, 0.02)),
            0.020, 0.014, straw)

    # the household end: the quern by the door, and the water jar beside it
    q = door + Vector((0.34, -0.30, 0.0))
    obox('quern', q + UPV * 0.07, FWD * 0.15, SIDE * 0.12, UPV * 0.05, stone)
    ball('muller', q + UPV * 0.13, 0.065, 0.052, 0.040, stone, FWD, SIDE)
    j = door + Vector((-0.30, -0.34, 0.0))
    cyl('jar', j.x, j.y, 0.0, 0.20, 0.09, dung, seg=10, r_top=0.06)

    return {'apex': wall + ridge + 0.03, 'wallTop': wall,
            'bw': lng, 'bd': acr}


# ---------------------------------------------------------------------------
# the market
# ---------------------------------------------------------------------------
def build_market(spec):
    """A square with a cross in it and trestles round the cross.

    A market was a right, not a building. What stood there permanently was the
    cross that announced it and the beam the tolls were weighed on; the stalls
    were boards on hired trestles under a cloth, put up on market morning and
    taken down again at dusk. So they are modelled as boards on trestles, with
    the goods on top and the crates they came in underneath -- not as a row of
    little wooden shops, which is what a market never looked like.

    The cloth is stretched behind the board and falls away from the camera.
    Slung over the stall the way an awning really hangs, it became a flat lid
    that hid every single thing on sale: at sixty degrees of elevation any
    horizontal surface above waist height is an opaque roof.
    """
    stone = tex_mat('mk_stone', 'stone', (0.66, 0.63, 0.55))
    stone2 = tex_mat('mk_stone2', 'stone', (0.52, 0.50, 0.44))
    oak = tex_mat('mk_oak', 'darkwood', (0.36, 0.27, 0.17))
    pole = tex_mat('mk_pole', 'timber', (0.50, 0.39, 0.23))
    linen = tex_mat('mk_linen', 'plaster', (0.88, 0.84, 0.72))
    madder = tex_mat('mk_madder', 'plaster', (0.68, 0.28, 0.22))
    woad = tex_mat('mk_woad', 'plaster', (0.26, 0.35, 0.52))
    sackcl = tex_mat('mk_sack', 'plaster', (0.80, 0.72, 0.52))
    bast = tex_mat('mk_bast', 'thatch', (0.74, 0.66, 0.40))
    grain = tex_mat('mk_grain', 'thatch', (0.80, 0.66, 0.24))
    meat = mat('mk_meat', (0.58, 0.23, 0.19), 0.7)
    green = mat('mk_green', (0.32, 0.46, 0.20), 0.85)
    iron = mat('mk_iron', (0.36, 0.35, 0.34), 0.5)
    dark = mat('mk_dark', (0.08, 0.07, 0.06), 0.96)

    w, d = float(spec['w']), float(spec['h'])
    box('cobbles', 0, 0, -0.015, 0.01, w * 0.94, d * 0.94, stone2)

    # --- the market cross ---------------------------------------------------
    cr = -FWD * (w * 0.20) + SIDE * (d * 0.03)
    # Built at the origin and moved into place: an object rotated with
    # rotation_euler turns about the world origin, so a cylinder written out
    # at cr and then yawed walks off its own steps.
    for k in range(3):                    # three steps, the usual number
        o = cyl('crossstep', 0, 0, k * 0.10, 0.10 + k * 0.10,
                0.66 - k * 0.15, stone, seg=8)
        o.rotation_euler = Euler((0, 0, OCT))
        o.location = (cr.x, cr.y, 0.0)
    o = cyl('crossshaft', 0, 0, 0.30, 1.16, 0.105, stone, seg=8, r_top=0.085)
    o.rotation_euler = Euler((0, 0, OCT))
    o.location = (cr.x, cr.y, 0.0)
    obox('crosshead', cr + UPV * 1.28, SIDE * 0.115, FWD * 0.115, UPV * 0.13,
         stone)
    pyramid('crosscap', cr.x, cr.y, 1.40, 1.50, 0.30, 0.30, stone)
    obox('crossupright', cr + UPV * 1.66, SIDE * 0.035, FWD * 0.030,
         UPV * 0.17, stone)
    obox('crossarm', cr + UPV * 1.70, SIDE * 0.135, FWD * 0.030, UPV * 0.035,
         stone)
    # the town's banner on the shaft: whose market this is, said out loud
    seg('bannerarm', cr + UPV * 1.02, cr + FWD * 0.30 + UPV * 1.06,
        0.018, 0.016, oak)
    obox('banner', cr + FWD * 0.24 + UPV * 0.82, FWD * 0.010, SIDE * 0.115,
         UPV * 0.22, madder)

    def stall(c, half, cross, cloth, back=0.44):
        """Trestles, board, and a cloth stretched behind them."""
        top = _trestle_table(c, half, 0.30, oak, cross=cross)
        for s_ in (-1, 1):                # tall poles at the board's back edge
            p = c + SIDE * ((half + 0.06) * s_) - FWD * cross
            seg('stallpole', p, p + UPV * 1.06, 0.022, 0.022, pole)
            q = p - FWD * back
            seg('stallpole2', q, q + UPV * 0.74, 0.022, 0.022, pole)
        a = c - FWD * cross + UPV * 1.04
        b = c - FWD * (cross + back) + UPV * 0.72
        n = (b - a).normalized()
        obox('cloth', (a + b) * 0.5, SIDE * (half + 0.08),
             n * ((b - a).length * 0.5), UPV * 0.010, cloth)
        obox('valance', a - UPV * 0.09, SIDE * (half + 0.08), FWD * 0.008,
             UPV * 0.09, cloth)
        return top

    # --- the corn stall, front left ----------------------------------------
    s1 = FWD * (w * 0.20) - SIDE * (d * 0.26)
    top1 = stall(s1, 0.50, 0.22, linen)
    for k in range(3):
        c = top1 + SIDE * (-0.28 + k * 0.23)
        cyl('cornsack', c.x, c.y, c.z, c.z + 0.18, 0.10, sackcl, seg=8,
            r_top=0.085)
        dome('cornheap', c.x, c.y, c.z + 0.17, 0.085, grain, seg=8, rings=3)
    for k in range(2):                    # the measures, which is what is sold
        b = top1 + SIDE * (-0.46 + k * 0.12) + FWD * 0.04
        cyl('measure', b.x, b.y, b.z, b.z + 0.12, 0.070, oak, seg=8)
    for k in range(3):                    # the sacks they came in, beneath
        p = s1 - FWD * 0.10 + SIDE * (-0.28 + k * 0.25)
        cyl('undersack', p.x, p.y, 0.0, 0.23, 0.12, sackcl, seg=8, r_top=0.085)

    # --- the shambles, front right: a board with a rail of hooks over it ----
    s2 = FWD * (w * 0.13) + SIDE * (d * 0.29)
    top2 = stall(s2, 0.42, 0.20, woad)
    for s_ in (-1, 1):
        p = s2 + SIDE * (0.30 * s_) + FWD * 0.16
        seg('hookpost', p, p + UPV * 0.92, 0.022, 0.022, pole)
    seg('hookrail', s2 + SIDE * 0.30 + FWD * 0.16 + UPV * 0.90,
        s2 - SIDE * 0.30 + FWD * 0.16 + UPV * 0.90, 0.018, 0.016, pole)
    for k in range(3):                    # carcasses on the hooks
        p = s2 + SIDE * (-0.20 + k * 0.20) + FWD * 0.16 + UPV * 0.90
        seg('hook', p, p - UPV * 0.08, 0.006, 0.006, iron)
        obox('carcass', p - UPV * 0.24, FWD * 0.030, SIDE * 0.055,
             UPV * 0.16, meat)
    obox('choppingblock', top2 - FWD * 0.02 + UPV * 0.03, SIDE * 0.15,
         FWD * 0.10, UPV * 0.030, oak)
    for k in range(3):
        obox('cut', top2 - SIDE * (0.15 + k * 0.11) + UPV * 0.03,
             SIDE * 0.042, FWD * 0.065, UPV * 0.025, meat)
    for k in range(3):                    # greens in baskets under the board
        p = s2 - FWD * 0.08 + SIDE * (-0.22 + k * 0.22)
        cyl('greenbasket', p.x, p.y, 0.0, 0.19, 0.13, bast, seg=10, r_top=0.15)
        dome('greens', p.x, p.y, 0.17, 0.13, green, seg=10, rings=3)

    # --- the toll table, out in the open between cross and stalls ----------
    # A beam balance is the market's other permanent fixture: the whole right
    # to hold one rests on the measures being the lord's measures.
    tb = FWD * 0.12 + SIDE * 0.02
    _trestle_table(tb, 0.28, 0.28, oak, cross=0.15)
    bp = tb - FWD * 0.10 + UPV * 0.28
    seg('balancepost', bp, bp + UPV * 0.42, 0.020, 0.020, oak)
    beam = bp + UPV * 0.42
    seg('balancebeam', beam - SIDE * 0.19, beam + SIDE * 0.19, 0.010, 0.009,
        iron)
    for s_ in (-1, 1):
        q = beam + SIDE * (0.18 * s_)
        seg('balancecord', q, q - UPV * 0.12, 0.004, 0.004, iron)
        o = cyl('balancepan', 0, 0, 0, 0.02, 0.070, iron, seg=10)
        o.location = (q.x, q.y, q.z - 0.12)
    ch = tb + FWD * 0.30 + SIDE * 0.46
    box('tollchest', ch.x, ch.y, 0.0, 0.26, 0.32, 0.26, oak)
    box('tollchestlid', ch.x, ch.y, 0.25, 0.29, 0.35, 0.29, dark)

    # Where the trader works: behind his own board, facing the square. In
    # front of it he had his back to the camera; among the sacks on it he was
    # invisible. Behind the right-hand end, with the crates straight back
    # between the two poles, he walks toward the camera and reaches over.
    work = s1 - FWD * 0.30 + SIDE * 0.30
    stand = s1 - FWD * 0.86 + SIDE * 0.30
    for k in range(2):                    # beside him, not straight behind:
        p = stand - FWD * 0.10 + SIDE * (0.34 + k * 0.30)   # from up here
        box('crate', p.x, p.y, 0.0, 0.24, 0.28, 0.25, oak)  # "behind" means
        box('cratelid', p.x, p.y, 0.23, 0.26, 0.31, 0.28, pole)  # "on top of"
    hook = top1 + SIDE * 0.30 - FWD * 0.12
    return {'apex': 1.87, 'wallTop': 1.06, 'bw': w * 0.5, 'bd': d * 0.5,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


# A stall board stands at a bit over three quarters of a metre, so the reach
# that puts a basket on it is nothing like the reach that hangs meat on a bar.
MK_REACH = {'gf': 0.44, 'gz': 0.86, 'lean': 26.0}


def mk_trader(spec, geo, t):
    """Setting out the wares: a basket off the crates, onto the board, back."""
    withy = tex_mat('mk_bast', 'thatch', (0.74, 0.66, 0.40))
    grain = tex_mat('mk_grain', 'thatch', (0.80, 0.66, 0.24))

    def draw(p, laid):
        # Small. At a basket a third of a tile across, the first pass had the
        # trader carrying something that hid him from the knees up.
        c = p if not laid else p + UPV * 0.07
        cyl('tradebasket', c.x, c.y, c.z - 0.065, c.z + 0.045, 0.070, withy,
            seg=10, r_top=0.082)
        dome('tradegrain', c.x, c.y, c.z + 0.035, 0.072, grain, seg=10, rings=3)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          FWD, draw, age=4, reach=MK_REACH)


# ---------------------------------------------------------------------------
# hand-built batch 4 -- the works: sawmill, charcoal hearth, clay pit, pottery
#
# Four yards rather than four houses, and in each case what was looked up
# turned out to be the thing worth modelling:
#
#   sawmill    the whole point is the linkage. A waterwheel turns, a crank on
#              its shaft drives a connecting rod, and the rod pushes a saw in
#              a rectangular frame up and down while the log creeps into it.
#              That conversion of turning into stroking is the invention, and
#              it is drawn as a mechanism you can follow with your eye.
#   charcoal   not a kiln. Billets stood on end around a chimney of three
#              stakes, heaped into a dome, covered with leaves and then sealed
#              airtight under damp earth. It smoulders for ten to fourteen
#              days and must never catch light; the collier reads the smoke
#              and sleeps beside it, which is why there is a hut.
#   claypit    the clay is not carried off as it is dug. It is spread out
#              beside the pit in low banks and left to the frost to break up,
#              then trodden in a water-filled puddling hole. Pit, bank and
#              hole are three separate things and the yard needs all three.
#   pottery    an updraught kiln is two chambers, one over the other, split by
#              a perforated floor. The fire is below, the pots above, and it
#              is stoked down a sunken trench into a mouth at the foot -- in
#              plan a keyhole, which is exactly how they come out of the
#              ground.
# ---------------------------------------------------------------------------
def _billets(c, r, h, m, rings=(0.34, 0.68, 1.0), n0=6):
    """Cordwood stood on end in rings -- how a charcoal stack is built."""
    for ring in rings:
        rr = r * ring
        n = max(3, int(n0 * ring * 2))
        for k in range(n):
            a = 2 * math.pi * k / n + ring * 2.0
            p = c + Vector((math.cos(a) * rr, math.sin(a) * rr, 0.0))
            lean = (c - p) * 0.10
            seg('billet', p, p + lean + UPV * (h * (1.0 - 0.42 * ring)),
                0.028, 0.028, m)


def _shovel(grip, fw, m_haft, m_blade, L=0.46):
    """A long-handled spade, held at the top of the haft."""
    d = Vector((fw.x, fw.y, -0.55)).normalized()
    tip = grip + d * L
    seg('haft', grip - d * 0.10, tip - d * 0.09, 0.016, 0.014, m_haft)
    side = Vector((-d.y, d.x, 0.0)).normalized()
    obox('blade', tip, d * 0.085, side * 0.075, UPV * 0.010, m_blade)
    return tip


def _potvessel(c, m, r=0.075, h=0.16, neck=0.55):
    """A wheel-thrown pot: foot, belly, shoulder, rim."""
    cyl('potfoot', c.x, c.y, c.z, c.z + h * 0.16, r * 0.62, m, seg=10,
        r_top=r * 0.95)
    cyl('potbelly', c.x, c.y, c.z + h * 0.16, c.z + h * 0.58, r, m, seg=10,
        r_top=r * 0.96)
    cyl('potshoulder', c.x, c.y, c.z + h * 0.58, c.z + h * 0.88, r * 0.96, m,
        seg=10, r_top=r * neck)
    cyl('potrim', c.x, c.y, c.z + h * 0.86, c.z + h, r * neck, m, seg=10,
        r_top=r * (neck + 0.10))


# ---------------------------------------------------------------------------
# the sawmill
# ---------------------------------------------------------------------------
def build_sawmill(spec):
    """An overshot wheel, a crank, a connecting rod and a frame saw.

    The works stand in the open. Inside the mill house, which is where they
    belong, they would be invisible: at sixty degrees of elevation you see
    about a tenth of a tile in under an eave, so anything worth watching has
    to be outside the roof or it is not there at all. The same reason put the
    bakery's oven in its yard.
    """
    # frame, poles and sawn boards were all one tan in the first pass and the
    # whole works read as a single brown mass at sprite size; the load-bearing
    # oak is pushed dark so the frame carries the silhouette against the pale
    # fresh-sawn timber
    oak = tex_mat('sm_oak', 'darkwood', (0.23, 0.17, 0.11))
    pole = tex_mat('sm_pole', 'timber', (0.44, 0.34, 0.20))
    board = tex_mat('sm_board', 'timber', (0.66, 0.54, 0.34))
    shingle = tex_mat('sm_shingle', 'shingle', (0.31, 0.21, 0.13))
    bark = tex_mat('sm_bark', 'darkwood', (0.30, 0.24, 0.16))
    stone = tex_mat('sm_stone', 'stone', (0.56, 0.54, 0.48))
    sawdust = tex_mat('sm_dust', 'thatch', (0.78, 0.70, 0.46))
    water = mat('sm_water', (0.24, 0.38, 0.46), 0.18)
    iron = mat('sm_iron', (0.36, 0.35, 0.34), 0.45)
    dark = mat('sm_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])

    # --- the mill house, back left: the store and the sawyer's shelter -----
    hx, hy, hs = -0.92, 0.78, 0.90
    box('housewall', hx, hy, 0.0, 0.88, hs, hs, board)
    box('housesill', hx, hy, -0.02, 0.10, hs * 1.10, hs * 1.10, stone)
    gable('houseroof', hx, hy, 0.88, 0.88, hs * 1.22, hs * 1.16, 0.34, shingle)
    _doorway(Vector((hx + hs * 0.5, hy - 0.14, 0.26)), Vector((1.0, 0.0, 0.0)),
             Vector((0.0, 1.0, 0.0)), 0.13, 0.26, oak, dark)

    # --- the race, the wheel, and the launder that feeds it ----------------
    # pushed clear of the saw frame: at -0.72 the wheel and the sash landed on
    # the same screen column and the linkage between them stopped reading
    WX, WY = 0.30, -0.92                       # the wheel's plane and centre
    # A wheel of R 0.52 tile is 1.5 m across on screen and it crowded straight
    # over the saw sash. Overshot wheels of the period were narrow and no
    # taller than the fall of water feeding them, so it comes down to the
    # height of the launder and stays out of the frame's middle.
    R_W, Z_W = 0.40, 0.50
    box('race', WX, WY, -0.26, 0.04, 1.90, 0.44, water)
    for s_ in (-1, 1):                         # the race is stone-lined
        box('racewall', WX, WY + 0.30 * s_, -0.26, 0.10, 1.94, 0.16, stone)
    o = cyl('wheelhub', 0, 0, -0.44, 0.42, 0.070, oak, seg=10)
    o.rotation_euler = Euler((math.radians(90), 0, 0))
    o.location = (WX, WY, Z_W)
    for s_ in (-1, 1):                         # bearing blocks either side
        obox('bearing', Vector((WX, WY + 0.30 * s_, Z_W)),
             Vector((0.09, 0.0, 0.0)), Vector((0.0, 0.06, 0.0)),
             UPV * 0.09, oak)
    seg('shaft', Vector((WX, WY + 0.30, Z_W)), Vector((WX, WY + 0.96, Z_W)),
        0.045, 0.045, oak)

    # the launder: a wooden trough on trestles, pouring on the wheel's crown
    LZ = Z_W + R_W + 0.10
    for s_ in (-1, 1):
        obox('launderside', Vector((-0.62, WY + 0.10 * s_, LZ)),
             Vector((0.92, 0.0, 0.0)), Vector((0.0, 0.018, 0.0)),
             UPV * 0.070, board)
    obox('launderfloor', Vector((-0.62, WY, LZ - 0.06)), Vector((0.92, 0.0, 0.0)),
         Vector((0.0, 0.10, 0.0)), UPV * 0.014, board)
    obox('launderwater', Vector((-0.62, WY, LZ - 0.03)), Vector((0.90, 0.0, 0.0)),
         Vector((0.0, 0.085, 0.0)), UPV * 0.012, water)
    for x in (-1.34, -0.30):                   # trestles under it
        for s_ in (-1, 1):
            seg('laundertrestle', Vector((x, WY + 0.13 * s_, 0.0)),
                Vector((x, WY + 0.05 * s_, LZ - 0.07)), 0.026, 0.026, pole)
    obox('chute', Vector((0.10, WY, LZ - 0.10)), Vector((0.16, 0.0, 0.0)),
         Vector((0.0, 0.085, 0.0)), UPV * 0.012, water)

    # --- the saw housing: two pairs of guide posts and a head beam ---------
    SX, SY = 0.30, 0.16                        # blade plane x, log centre y
    for ox in (-0.24, 0.24):
        for oy in (-0.26, 0.26):
            seg('guidepost', Vector((SX + ox, SY + oy, 0.0)),
                Vector((SX + ox, SY + oy, 1.34)), 0.045, 0.045, oak)
    for oy in (-0.26, 0.26):
        obox('headbeam', Vector((SX, SY + oy, 1.36)), Vector((0.32, 0.0, 0.0)),
             Vector((0.0, 0.05, 0.0)), UPV * 0.045, oak)
    obox('crossbeam', Vector((SX, SY, 1.40)), Vector((0.05, 0.0, 0.0)),
         Vector((0.0, 0.34, 0.0)), UPV * 0.040, oak)

    # --- the log on its carriage, half sawn through ------------------------
    L0, L1 = -1.24, 0.62
    o = cyl('log', 0, 0, L0, L1, 0.165, bark, seg=12)
    o.rotation_euler = Euler((0, math.radians(90), 0))
    o.location = (0, SY, 0.50)
    obox('kerf', Vector((SX - 0.34, SY, 0.58)), Vector((0.34, 0.0, 0.0)),
         Vector((0.0, 0.012, 0.0)), UPV * 0.14, sawdust)
    for k in range(4):                         # the carriage: rollers on rails
        x = L0 + 0.22 + k * 0.44
        o = cyl('roller', 0, 0, -0.15, 0.15, 0.055, oak, seg=8)
        o.rotation_euler = Euler((math.radians(90), 0, 0))
        o.location = (x, SY, 0.30)
    for s_ in (-1, 1):
        obox('rail', Vector((-0.30, SY + 0.20 * s_, 0.24)),
             Vector((1.10, 0.0, 0.0)), Vector((0.0, 0.035, 0.0)),
             UPV * 0.035, oak)
        for k in range(3):
            seg('railpost', Vector((-1.20 + k * 0.90, SY + 0.20 * s_, 0.0)),
                Vector((-1.20 + k * 0.90, SY + 0.20 * s_, 0.24)),
                0.035, 0.035, pole)
    # the ratchet lever that walks the carriage forward a notch each stroke
    seg('feedlever', Vector((SX - 0.62, SY - 0.34, 0.26)),
        Vector((SX - 0.30, SY - 0.30, 0.62)), 0.026, 0.022, oak)
    for k in range(7):
        obox('ratchet', Vector((-0.90 + k * 0.16, SY - 0.22, 0.28)),
             Vector((0.030, 0.0, 0.0)), Vector((0.0, 0.022, 0.0)),
             UPV * 0.030, iron)

    # --- the yard ----------------------------------------------------------
    for k in range(3):                         # logs waiting, on skids
        p = Vector((-1.05 + (k % 2) * 0.30, 1.12 - (k // 2) * 0.0,
                    0.16 + (k // 2) * 0.28))
        o = cyl('waitlog', 0, 0, -0.52, 0.52, 0.155, bark, seg=10)
        o.rotation_euler = Euler((math.radians(90), 0, math.radians(90)))
        o.location = (p.x + 0.35, p.y, p.z)
    stack = Vector((1.02, 0.62, 0.0))
    for k in range(6):                         # the sawn boards, stickered
        obox('plank', stack + UPV * (0.04 + k * 0.048) + FWD * (0.02 * (k % 2)),
             FWD * 0.30, SIDE * 0.17, UPV * 0.019,
             board if k % 2 else pole)
    for k in range(3):
        obox('sticker', stack + SIDE * (-0.13 + k * 0.13) + UPV * 0.15,
             FWD * 0.32, SIDE * 0.018, UPV * 0.016, pole)
    heap = Vector((SX + 0.02, SY - 0.52, 0.0))
    dome('sawdust', heap.x, heap.y, 0.0, 0.26, sawdust, seg=10, rings=3)

    stand = Vector((SX - 0.10, SY - 0.86, 0.0))
    work = stack + FWD * 0.44 - SIDE * 0.16
    hook = stack + UPV * 0.36
    return {'apex': 1.44, 'wallTop': 1.34, 'bw': w * 0.42, 'bd': d * 0.42,
            'wheel': (WX, WY, Z_W), 'wheelR': R_W, 'saw': (SX, SY),
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def sm_gear(spec, geo, t):
    """One turn of the wheel, and the one stroke of the saw it makes.

    The crank cannot exploit the wheel's symmetry the way the mill's sails
    can: eight buckets look the same every eighth of a turn, but the saw is
    only back where it started after a whole one.
    """
    oak = tex_mat('sm_oak', 'darkwood', (0.34, 0.25, 0.16))
    board = tex_mat('sm_board', 'timber', (0.56, 0.44, 0.27))
    iron = mat('sm_iron', (0.36, 0.35, 0.34), 0.45)
    steel = mat('sm_steel', (0.62, 0.64, 0.66), 0.30)
    water = mat('sm_water', (0.24, 0.38, 0.46), 0.18)

    wx, wy, wz = geo['wheel']
    R = geo['wheelR']
    sx, sy = geo['saw']
    a0 = t * 2 * math.pi
    hub = Vector((wx, wy, wz))

    # the wheel: two rims, spokes, and buckets between them
    for s_ in (-1, 1):
        for k in range(16):
            b0 = a0 + 2 * math.pi * k / 16
            b1 = a0 + 2 * math.pi * (k + 1) / 16
            seg('rim', hub + Vector((math.cos(b0) * R, 0.19 * s_,
                                     math.sin(b0) * R)),
                hub + Vector((math.cos(b1) * R, 0.19 * s_, math.sin(b1) * R)),
                0.030, 0.028, oak)
    for k in range(8):
        b = a0 + 2 * math.pi * k / 8
        rad = Vector((math.cos(b), 0.0, math.sin(b)))
        seg('spoke', hub, hub + rad * R, 0.026, 0.026, oak)
        # the bucket: a floor and a back board, so it holds water on one side
        obox('bucketfloor', hub + rad * (R * 0.88),
             rad * 0.12, Vector((0.0, 0.19, 0.0)),
             Vector((-rad.z, 0.0, rad.x)) * 0.012, board)
        obox('bucketback', hub + rad * (R * 0.80)
             + Vector((-rad.z, 0.0, rad.x)) * 0.09,
             rad * 0.012, Vector((0.0, 0.19, 0.0)),
             Vector((-rad.z, 0.0, rad.x)) * 0.09, board)
        if math.sin(b) < -0.2 and math.cos(b) > -0.4:       # shedding water
            obox('spill', hub + rad * (R * 0.94) + UPV * 0.02,
                 rad * 0.05, Vector((0.0, 0.22, 0.0)), UPV * 0.05, water)

    # the crank on the inboard end of the shaft, and the connecting rod
    pin = Vector((wx + math.cos(a0) * 0.13, wy + 0.92,
                  wz + math.sin(a0) * 0.13))
    obox('crankweb', Vector((wx, wy + 0.92, wz)) + (pin - Vector((wx, wy + 0.92, wz))) * 0.5,
         Vector((0.0, 0.030, 0.0)), (pin - Vector((wx, wy + 0.92, wz))).normalized() * 0.11,
         Vector((-math.sin(a0), 0.0, math.cos(a0))) * 0.045, iron)
    o = cyl('crankpin', 0, 0, -0.05, 0.05, 0.030, iron, seg=8)
    o.rotation_euler = Euler((math.radians(90), 0, 0))
    o.location = (pin.x, pin.y - 0.05, pin.z)

    # the sash: it rides the pin, so its height is the crank's height
    z_bot = 0.19 + math.sin(a0) * 0.13
    seg('pitman', pin, Vector((sx, sy, z_bot)), 0.026, 0.024, oak)
    for oy in (-0.26, 0.26):
        seg('stile', Vector((sx, sy + oy, z_bot)),
            Vector((sx, sy + oy, z_bot + 0.94)), 0.038, 0.034, oak)
    for dz in (0.0, 0.94):
        obox('sashrail', Vector((sx, sy, z_bot + dz)), Vector((0.05, 0.0, 0.0)),
             Vector((0.0, 0.19, 0.0)), UPV * 0.038, oak)
    obox('blade', Vector((sx, sy, z_bot + 0.47)), Vector((0.055, 0.0, 0.0)),
         Vector((0.0, 0.004, 0.0)), UPV * 0.44, steel)
    for k in range(9):                                     # the teeth
        obox('tooth', Vector((sx - 0.055, sy, z_bot + 0.08 + k * 0.10)),
             Vector((0.020, 0.0, 0.0)), Vector((0.0, 0.006, 0.0)),
             UPV * 0.018, steel)


def sm_sawyer(spec, geo, t):
    """A fresh board off the saw and onto the stack."""
    board = tex_mat('sm_board', 'timber', (0.56, 0.44, 0.27))

    def draw(p, laid):
        c = p if not laid else p + UPV * 0.05
        # a sawn board, not a door: half-extents, so 0.40 was 0.80 tile of
        # plank across a figure 0.5 tile wide
        obox('newplank', c, FWD * 0.24, SIDE * 0.055, UPV * 0.014, board)

    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          -SIDE, draw, age=3, reach={'gf': 0.40, 'gz': 0.78, 'lean': 30.0})


# ---------------------------------------------------------------------------
# the charcoal hearth
# ---------------------------------------------------------------------------
def build_charcoal(spec):
    """An earth-covered clamp, smouldering, and the collier camped beside it.

    There is deliberately no fire to see. The whole craft is keeping the wood
    below the point where it catches: the burner works blind for ten to
    fourteen days and judges it by the colour of the smoke coming off the
    chimney, which is why the only opening in the whole mound is the one at
    the top. A glowing mouth would say kiln, and it is not a kiln.
    """
    # A clamp in blast is not a grassy hill. The cover is the same earth over
    # and over, patted back on wherever it cracks, and after a season on the
    # hearth it is through and through with charcoal dust and soot -- a burner
    # working a pitstead is described as black to the eyes. The first pass
    # used a green turf for the seal and the sprite read as a meadow mound.
    turf = tex_mat('co_turf', 'sooty', (0.24, 0.21, 0.17))
    earth = tex_mat('co_earth', 'sooty', (0.21, 0.18, 0.15))
    sod = tex_mat('co_sod', 'thatch', (0.25, 0.26, 0.17))   # the hut roof only
    browns = tex_mat('co_browns', 'thatch', (0.29, 0.24, 0.16))
    bark = tex_mat('co_bark', 'darkwood', (0.25, 0.19, 0.12))
    pole = tex_mat('co_pole', 'timber', (0.46, 0.35, 0.21))
    char = mat('co_char', (0.09, 0.085, 0.08), 0.98)
    ash = mat('co_ash', (0.30, 0.28, 0.25), 0.96)
    bast = tex_mat('co_bast', 'thatch', (0.66, 0.58, 0.34))
    thatch = tex_mat('co_thatch', 'thatch', (0.46, 0.38, 0.20))
    dark = mat('co_dark', (0.06, 0.055, 0.05), 0.97)

    w, d = float(spec['w']), float(spec['h'])
    ctr = Vector((-0.06, 0.14, 0.0))
    R = 0.62

    # the hearth floor is beaten flat and reused for years
    # years of burning on the same spot: ash where the mound stands, scorched
    # black earth in a ring round it
    cyl('scorch', ctr.x, ctr.y, -0.02, 0.02, R * 1.42, char, seg=18)
    cyl('hearth', ctr.x, ctr.y, -0.01, 0.015, R * 1.18, ash, seg=16)
    # The finished clamp shows no wood at all -- that is the point of it. The
    # first pass stood the billets inside and let them spike straight through
    # the cover, which is the one thing that must never happen to a clamp.
    # Only the bottom course shows, under the skirt where the earth stops.
    for k in range(14):
        a = 2 * math.pi * k / 14 + 0.3
        p = ctr + Vector((math.cos(a) * R * 0.94, math.sin(a) * R * 0.94, 0.0))
        seg('buttend', p, p + UPV * 0.11, 0.030, 0.030, bark)
    o = dome('browns', 0, 0, 0, R * 1.04, browns, seg=18, rings=5)
    o.scale = (1.0, 1.0, 0.66)
    o.location = (ctr.x, ctr.y, 0.05)
    o = dome('seal', 0, 0, 0, R, turf, seg=18, rings=6)
    o.scale = (1.0, 1.0, 0.74)
    o.location = (ctr.x, ctr.y, 0.08)
    cyl('skirt', ctr.x, ctr.y, 0.02, 0.13, R * 1.06, earth, seg=18,
        r_top=R * 0.99)
    for k in range(9):                       # damp earth patted on in courses
        a = 2 * math.pi * k / 9 + 0.4
        p = ctr + Vector((math.cos(a) * R * 0.80, math.sin(a) * R * 0.80, 0.0))
        ball('patch', p + UPV * 0.16, 0.13, 0.12, 0.055, earth, FWD, SIDE,
             seg=8, rings=4)
    # the chimney: three stakes at the crown, and the vent between them
    top = ctr + UPV * (R * 0.74 + 0.07)
    cyl('vent', top.x, top.y, -0.06, 0.05, 0.075, dark, seg=10)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.7
        seg('fagan', top + Vector((math.cos(a) * 0.09, math.sin(a) * 0.09, -0.04)),
            top + Vector((math.cos(a) * 0.16, math.sin(a) * 0.16, 0.30)),
            0.022, 0.022, pole)

    # a second stack, part built, so the making of it is on show
    nxt = FWD * 0.56 + SIDE * 0.40
    cyl('hearth2', nxt.x, nxt.y, -0.02, 0.03, 0.34, ash, seg=12)
    for k in range(3):
        a = 2 * math.pi * k / 3
        seg('fagan2', nxt + Vector((math.cos(a) * 0.055, math.sin(a) * 0.055, 0.0)),
            nxt + Vector((math.cos(a) * 0.055, math.sin(a) * 0.055, 0.52)),
            0.022, 0.022, pole)
    _billets(nxt, 0.24, 0.46, bark, rings=(0.55, 1.0), n0=6)

    # the collier's hut: turf over a lean-to, because he cannot go home
    # A round sod hut, not a lean-to. Built as a wedge and yawed to face the
    # camera it presented one flat sloping face and read as a green sail
    # pegged out beside the mound -- a shape with no volume at all. A dome
    # with a mouth cut in it cannot be mistaken for anything else.
    hut = -FWD * 0.24 - SIDE * 0.80
    for k in range(7):                       # the poles it is thatched over
        a = 2 * math.pi * k / 7 + 0.4
        q = hut + Vector((math.cos(a) * 0.30, math.sin(a) * 0.30, 0.0))
        seg('hutpole', q, hut + UPV * 0.46, 0.022, 0.022, pole)
    o = dome('hutsod', 0, 0, 0, 0.34, sod, seg=12, rings=4)
    o.scale = (1.0, 1.0, 1.30)
    o.location = (hut.x, hut.y, 0.02)
    obox('hutmouth', hut + FWD * 0.31 + UPV * 0.12,
         FWD * 0.05, SIDE * 0.095, UPV * 0.125, dark)
    obox('hutlintel', hut + FWD * 0.32 + UPV * 0.26,
         FWD * 0.045, SIDE * 0.115, UPV * 0.022, pole)
    cyl('hutkerb', hut.x, hut.y, 0.0, 0.06, 0.36, thatch, seg=12)

    # what comes out, and the tools it takes
    for k in range(2):
        b = FWD * 0.66 - SIDE * (0.36 + k * 0.30)
        cyl('charbasket', b.x, b.y, 0.0, 0.22, 0.16, bast, seg=10, r_top=0.18)
        dome('charheap', b.x, b.y, 0.20, 0.155, char, seg=10, rings=3)
        for j in range(4):                   # lumps, so it is not a black disc
            a = j * 1.7
            ball('lump', b + Vector((math.cos(a) * 0.09, math.sin(a) * 0.09,
                                     0.28)), 0.055, 0.045, 0.038, char,
                 FWD, SIDE, seg=6, rings=3)
    # fragments raked off the last burn, trodden into the pitstead
    rnd = random.Random(17)
    for k in range(22):
        a_ = rnd.uniform(0, 2 * math.pi)
        rr = R * rnd.uniform(1.05, 1.60)
        q = ctr + Vector((math.cos(a_) * rr, math.sin(a_) * rr, 0.03))
        ball('frag', q, 0.045, 0.038, 0.022, char, FWD, SIDE, seg=5, rings=2)

    rake = -FWD * 0.72 + SIDE * 0.46           # leaning, not standing to
    seg('rakehaft', rake, rake + FWD * 0.26 + UPV * 0.50, 0.014, 0.012, pole)
    obox('rakehead', rake + FWD * 0.27 + UPV * 0.52, FWD * 0.025, SIDE * 0.09,
         UPV * 0.016, pole)
    tub = -FWD * 0.80 - SIDE * 0.22
    cyl('watertub', tub.x, tub.y, 0.0, 0.24, 0.19, pole, seg=12, r_top=0.20)
    cyl('tubwater', tub.x, tub.y, 0.22, 0.235, 0.175,
        mat('co_water', (0.22, 0.32, 0.38), 0.2), seg=12)
    # the ladder he goes up to reach the crown
    lad0 = ctr + FWD * (R * 1.28)
    lad1 = ctr + FWD * (R * 0.40) + UPV * (R * 0.70)
    for s_ in (-1, 1):
        seg('ladrail', lad0 + SIDE * 0.09 * s_, lad1 + SIDE * 0.09 * s_,
            0.020, 0.020, pole)
    for k in range(4):
        p = lad0.lerp(lad1, (k + 0.5) / 4.0)
        obox('rung', p, FWD * 0.02, SIDE * 0.10, UPV * 0.013, pole)

    stand = -FWD * 0.10 - SIDE * 1.00
    work = ctr + FWD * (R * 0.60) - SIDE * (R * 0.86)
    return {'apex': R * 0.74 + 0.42, 'wallTop': R * 0.74, 'bw': R * 1.6,
            'bd': R * 1.6, 'centre': ctr, 'radius': R,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0)}


# Patting earth onto a leak: the shovel goes down to the bank at his feet,
# comes up loaded and is pushed against the side of the mound, never thrown.
# A thrown spadeful would open the very hole he is closing.
PAT_T = {
    'gf':   [(0.00, 0.30), (0.22, 0.36), (0.48, 0.30), (0.70, 0.20), (0.90, 0.26)],
    'gz':   [(0.00, 0.52), (0.22, 0.40), (0.48, 0.86), (0.70, 1.00), (0.90, 0.64)],
    'lean': [(0.00, 42.0), (0.22, 54.0), (0.48, 24.0), (0.70, 12.0), (0.90, 36.0)],
    'knee': [(0.00, 0.28), (0.22, 0.40), (0.48, 0.14), (0.70, 0.06), (0.90, 0.24)],
    'fa': [(0.0, -0.20)], 'fb': [(0.0, 0.18)],
}


def co_collier(spec, geo, t):
    """Sealing a leak in the cover with a spadeful of damp earth."""
    import blender_villager as bv
    pole = tex_mat('co_pole', 'timber', (0.46, 0.35, 0.21))
    earth = tex_mat('co_earth', 'sooty', (0.28, 0.23, 0.16))
    iron = mat('co_iron', (0.34, 0.33, 0.32), 0.5)

    p = Vector(geo['work'])
    fw = (Vector(geo['centre']) - p).normalized()
    pose = {k: bv._key(t, v) for k, v in PAT_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=2)
    tip = _shovel(_grip(pose, p, fw), fw, pole, iron)
    if 0.30 < t < 0.72:                      # the load, on its way up
        ball('spadeful', tip + UPV * 0.035, 0.070, 0.062, 0.032, earth,
             FWD, SIDE, seg=6, rings=3)


# ---------------------------------------------------------------------------
# the clay pit
# ---------------------------------------------------------------------------
def build_claypit(spec):
    """A stepped pit, the bank the clay weathers on, and the puddling hole.

    Three things, not one heap. Clay is not carried off as it is dug: it is
    spread out in low banks beside the pit and left to the frost to break it
    open over a winter, and only then trodden with water in a lined hole to
    work the stones out of it. A pit with a pile next to it is a hole in the
    ground; pit, bank and hole together are a trade.
    """
    clay = tex_mat('cp_clay', 'brick', (0.52, 0.36, 0.26))
    clay2 = tex_mat('cp_clay2', 'brick', (0.42, 0.29, 0.21))
    wet = tex_mat('cp_wet', 'brick', (0.34, 0.24, 0.19))
    # not turf: a working pit is trodden bare, and the spoil that comes out of
    # it is the same clay that goes into the pots, so the ground round the lip
    # is warm brown and not green
    turf = tex_mat('cp_turf', 'sooty', (0.40, 0.32, 0.21))
    shade = mat('cp_shade', (0.14, 0.10, 0.08), 0.95)
    soil = tex_mat('cp_soil', 'sooty', (0.30, 0.24, 0.16))
    pole = tex_mat('cp_pole', 'timber', (0.48, 0.37, 0.22))
    post = tex_mat('cp_post', 'darkwood', (0.34, 0.25, 0.16))
    board = tex_mat('cp_board', 'timber', (0.58, 0.46, 0.28))
    water = mat('cp_water', (0.30, 0.28, 0.24), 0.20)
    iron = mat('cp_iron', (0.36, 0.35, 0.34), 0.45)
    dark = mat('cp_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])

    # `add_ground` runs before the builder and lays a trodden apron straight
    # across the whole footprint. You cannot cut a hole through a lid that is
    # already down: with it in place the pit rendered as flat ground with a
    # barrow floating over it. This building lays its own ground, so the lid
    # goes.
    for o in list(bpy.data.objects):
        if o.name.startswith('apron'):
            bpy.data.objects.remove(o, do_unlink=True)

    # --- the pit ------------------------------------------------------------
    # A hole has to be built out of the ground around it. The first pass laid
    # a dark box over the pit's whole footprint to stand for the void, and it
    # swallowed the benches it was supposed to sit between: what came out was
    # a flat black rectangle. So the ground is four boxes with a gap in the
    # middle, the bench is a frame of four more, and the hole is the space
    # they leave -- closed on all four sides and the bottom, so nothing shows
    # through it.
    PX0, PX1, PY0, PY1 = -1.16, 0.12, -0.06, 1.02
    BEN = 0.21                               # how far the bench steps in
    G = w * 0.49
    for cx_, cy_, sx_, sy_ in (
            (0.0, (-G + PY0) * 0.5, 2 * G, PY0 + G),
            (0.0, (PY1 + G) * 0.5, 2 * G, G - PY1),
            ((-G + PX0) * 0.5, (PY0 + PY1) * 0.5, PX0 + G, PY1 - PY0),
            ((PX1 + G) * 0.5, (PY0 + PY1) * 0.5, G - PX1, PY1 - PY0)):
        box('ground', cx_, cy_, -0.18, 0.02, sx_, sy_, turf)
    for cx_, cy_, sx_, sy_ in (              # the bench, a frame of clay
            ((PX0 + PX1) * 0.5, PY0 + BEN * 0.5, PX1 - PX0, BEN),
            ((PX0 + PX1) * 0.5, PY1 - BEN * 0.5, PX1 - PX0, BEN),
            (PX0 + BEN * 0.5, (PY0 + PY1) * 0.5, BEN, PY1 - PY0 - 2 * BEN),
            (PX1 - BEN * 0.5, (PY0 + PY1) * 0.5, BEN, PY1 - PY0 - 2 * BEN)):
        box('bench', cx_, cy_, -0.30, -0.16, sx_, sy_, clay)
    box('pitfloor', (PX0 + PX1) * 0.5, (PY0 + PY1) * 0.5, -0.30, -0.24,
        PX1 - PX0 - 2 * BEN, PY1 - PY0 - 2 * BEN, wet)
    # The camera looks down the +X and -Y faces, so the inner walls it can see
    # into are the ones at PX0 and PY1. A band of shadow under those two lips
    # is what tells the eye this is a hole and not a paved square: at this
    # elevation depth reads as tone, not as outline.
    box('pitshade', PX0 + BEN + 0.03, (PY0 + PY1) * 0.5, -0.24, 0.02,
        0.06, PY1 - PY0 - 2 * BEN, shade)
    box('pitshade', (PX0 + PX1) * 0.5, PY1 - BEN - 0.03, -0.24, 0.02,
        PX1 - PX0 - 2 * BEN, 0.06, shade)
    for s_ in (-1, 1):                       # the freshly cut face, darker
        box('cutface', PX0 + BEN * 0.5, (PY0 + PY1) * 0.5 + 0.30 * s_,
            -0.29, -0.17, BEN * 0.9, 0.34, clay2)
    px, py = (PX0 + PX1) * 0.5, (PY0 + PY1) * 0.5
    lad0 = Vector((PX1 - 0.10, PY0 + 0.34, 0.0))
    lad1 = Vector((PX1 - BEN - 0.16, PY0 + 0.34, -0.16))
    for s_ in (-1, 1):
        seg('ladrail', lad0 + Vector((0.0, 0.10 * s_, 0.0)),
            lad1 + Vector((0.0, 0.10 * s_, 0.0)), 0.018, 0.018, pole)
    for k in range(3):
        q = lad0.lerp(lad1, (k + 0.5) / 3.0)
        obox('rung', q, Vector((0.018, 0.0, 0.0)), Vector((0.0, 0.11, 0.0)),
             UPV * 0.012, pole)

    # --- the weathering bank: low ridges spread out to take the frost ------
    # Clay thrown out of a pit lands where it lands. Laid out on a grid the
    # clods came back as three tidy rows of croissants, so the run is jittered
    # and the ridge under them is a low continuous bank the lumps sit in,
    # rather than a rod drawn beside them.
    rnd = random.Random(41)
    for k in range(3):
        c = FWD * (0.42 + k * 0.32) - SIDE * (0.30 - k * 0.10)
        seg('ridgeline', c - SIDE * 0.46, c + SIDE * 0.46, 0.085, 0.045, clay2)
        for j in range(6):
            q = (c + SIDE * (-0.40 + j * 0.16 + rnd.uniform(-0.05, 0.05))
                 + FWD * rnd.uniform(-0.05, 0.05))
            r = rnd.uniform(0.070, 0.115)
            ball('clod', q + UPV * (0.035 + r * 0.2), r, r * 0.82,
                 r * rnd.uniform(0.38, 0.58),
                 clay if (j + k) % 2 else clay2, FWD, SIDE, seg=6, rings=3)

    # --- the puddling hole: lined, filled, with a plank to stand on --------
    pud = FWD * 0.58 + SIDE * 0.58   # kept inside the trodden ground
    cyl('pudline', pud.x, pud.y, -0.20, 0.09, 0.40, clay2, seg=14)
    cyl('pudvoid', pud.x, pud.y, -0.16, -0.01, 0.335, dark, seg=14)
    cyl('pudwater', pud.x, pud.y, -0.02, 0.045, 0.330, water, seg=14)
    obox('pudplank', pud + FWD * 0.34 + UPV * 0.12, FWD * 0.10, SIDE * 0.30,
         UPV * 0.016, board)
    for k in range(2):                       # blocks of soured clay, stacked
        for j in range(3):
            obox('block', pud - FWD * 0.56 + SIDE * (-0.16 + j * 0.17)
                 + UPV * (0.075 + k * 0.14), FWD * 0.11, SIDE * 0.075,
                 UPV * 0.070, clay if (j + k) % 2 else clay2)

    # --- tools, and the barrow they go in ----------------------------------
    sp = FWD * 0.14 - SIDE * 1.00             # leaning against the barrow
    seg('spadehaft', sp + UPV * 0.02, sp + FWD * 0.24 + UPV * 0.52,
        0.015, 0.013, pole)
    obox('spadeblade', sp + FWD * 0.02 + UPV * 0.06, FWD * 0.065, SIDE * 0.070,
         UPV * 0.010, board)
    # Handles toward the camera, wheel away from it. Turned the other way the
    # shafts ran back into the screen and read as two poles standing upright
    # behind the tray.
    bar = -FWD * 1.02 - SIDE * 0.84
    # Stood end-on the barrow hid its own wheel behind the tray and read as a
    # table. Turned across the view the wheel, the tray and the shafts are all
    # in the silhouette at once.
    obox('barrowtray', bar + UPV * 0.26, SIDE * 0.28, FWD * 0.20, UPV * 0.055,
         board)
    for s_ in (-1, 1):
        seg('barrowhandle', bar - SIDE * 0.24 + FWD * (0.17 * s_) + UPV * 0.30,
            bar - SIDE * 0.58 + FWD * (0.17 * s_) + UPV * 0.34,
            0.020, 0.020, pole)
        seg('barrowleg', bar - SIDE * 0.20 + FWD * (0.17 * s_) + UPV * 0.22,
            bar - SIDE * 0.24 + FWD * (0.17 * s_), 0.020, 0.020, pole)
    o = cyl('barrowwheel', 0, 0, -0.020, 0.020, 0.105, post, seg=12)
    o.rotation_euler = UPV.rotation_difference(FWD).to_euler()
    o.location = (bar.x + SIDE.x * 0.32, bar.y + SIDE.y * 0.32, 0.13)
    dome('barrowload', bar.x, bar.y, 0.30, 0.145, clay, seg=10, rings=3)

    # He works from the lip, not the floor. Standing in the pit, the near wall
    # ought to hide his legs -- and the layers are composited straight over
    # the body with no depth buffer, so instead they would be painted on top
    # of it and he would look like a cutout stuck to the hole.
    work = Vector((PX1 + 0.20, PY0 - 0.16, 0.0))
    return {'apex': 0.42, 'wallTop': 0.20, 'bw': w * 0.5, 'bd': d * 0.5,
            'work': (work.x, work.y, 0.0), 'pit': (px, py)}


# Cutting clay off the face below him and swinging it out onto the bank:
# down and forward on the cut, up and round on the throw.
DIG_T = {
    'gf':   [(0.00, 0.34), (0.24, 0.44), (0.50, 0.36), (0.72, 0.18), (0.90, 0.28)],
    'gz':   [(0.00, 0.60), (0.24, 0.24), (0.50, 0.30), (0.72, 0.92), (0.90, 0.74)],
    'lean': [(0.00, 40.0), (0.24, 62.0), (0.50, 56.0), (0.72, 16.0), (0.90, 32.0)],
    'knee': [(0.00, 0.26), (0.24, 0.46), (0.50, 0.42), (0.72, 0.10), (0.90, 0.22)],
    'fa': [(0.0, -0.24)], 'fb': [(0.0, 0.20)],
}


def cp_digger(spec, geo, t):
    """A spit of clay off the face and out onto the weathering bank."""
    import blender_villager as bv
    pole = tex_mat('cp_pole', 'timber', (0.48, 0.37, 0.22))
    board = tex_mat('cp_board', 'timber', (0.58, 0.46, 0.28))
    clay = tex_mat('cp_clay', 'brick', (0.52, 0.36, 0.26))

    p = Vector(geo['work'])
    fw = Vector((-0.30, 0.95, 0.0)).normalized()     # facing into the pit
    pose = {k: bv._key(t, v) for k, v in DIG_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=2, tool=None, hands=2)
    tip = _shovel(_grip(pose, p, fw), fw, pole, board, L=0.52)
    if 0.34 < t < 0.86:
        ball('spit', tip + UPV * 0.04, 0.080, 0.070, 0.038, clay,
             FWD, SIDE, seg=6, rings=3)


# ---------------------------------------------------------------------------
# the pottery
# ---------------------------------------------------------------------------
def build_pottery(spec):
    """An updraught kiln and the wheel the pots come off.

    The kiln is two chambers stacked: fire below, pots above, and between
    them a floor pierced with holes so the heat comes up through the load.
    It is sunk into the ground and stoked down a trench to a mouth at the
    foot, which is why the excavated ones are keyhole-shaped -- a round bowl
    with a channel running off it. That trench is modelled as a trench: it is
    the half of the building you would otherwise never see.
    """
    brick = tex_mat('po_brick', 'brick', (0.56, 0.32, 0.23))
    brick2 = tex_mat('po_brick2', 'brick', (0.44, 0.25, 0.18))
    sooted = tex_mat('po_sooted', 'brick', (0.28, 0.19, 0.15))
    tiles = tex_mat('po_tile', 'tile', (0.58, 0.24, 0.15))
    oak = tex_mat('po_oak', 'darkwood', (0.34, 0.25, 0.16))
    pole = tex_mat('po_pole', 'timber', (0.48, 0.37, 0.22))
    clay = tex_mat('po_clay', 'brick', (0.50, 0.34, 0.25))
    green = tex_mat('po_green', 'plaster', (0.62, 0.55, 0.44))   # unfired
    fired = tex_mat('po_fired', 'brick', (0.60, 0.34, 0.24))
    glow = mat('po_glow', (1.00, 0.44, 0.10), 0.4, emit=2.4)
    dark = mat('po_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])

    # --- the workshop, back left -------------------------------------------
    sx_, sy_ = -0.42, 0.40
    hs = 0.80
    box('shopsill', sx_, sy_, -0.02, 0.10, hs * 1.10, hs * 1.10, brick2)
    box('shopwall', sx_, sy_, 0.06, 0.86, hs, hs, brick)
    gable('shoproof', sx_, sy_, 0.86, 0.86, hs * 1.24, hs * 1.16, 0.34, tiles)
    _doorway(Vector((sx_, sy_ - hs * 0.5, 0.26)), Vector((0.0, -1.0, 0.0)),
             Vector((1.0, 0.0, 0.0)), 0.13, 0.26, oak, dark)

    # --- the kiln: bowl, pierced floor, chamber, crown ---------------------
    K = FWD * 0.10 + SIDE * 0.34
    R_K = 0.34
    cyl('kilnbowl', K.x, K.y, -0.26, 0.16, R_K * 1.06, brick2, seg=14)
    cyl('kilnvoid', K.x, K.y, -0.24, 0.16, R_K * 0.86, dark, seg=14)
    cyl('escharam', K.x, K.y, 0.16, 0.21, R_K * 0.98, brick, seg=14)
    for k in range(7):                       # the pierced floor -- the eschara
        a = 2 * math.pi * k / 7
        q = K + Vector((math.cos(a) * R_K * 0.54, math.sin(a) * R_K * 0.54, 0.0))
        cyl('flue', q.x, q.y, 0.15, 0.22, 0.042, glow, seg=6)
    cyl('kilnwall', K.x, K.y, 0.21, 0.60, R_K * 1.02, brick, seg=14,
        r_top=R_K * 0.90)
    # a beehive, not a lampshade: flattened to 0.52 the crown came out as a
    # truncated cone with a lid on it
    o = dome('kilncrown', 0, 0, 0, R_K * 0.86, brick2, seg=14, rings=5)
    o.scale = (1.0, 1.0, 0.80)
    o.location = (K.x, K.y, 0.58)
    for k in range(4):                       # the holes the gases leave by
        a = 2 * math.pi * k / 4 + 0.6
        q = K + Vector((math.cos(a) * R_K * 0.44, math.sin(a) * R_K * 0.44,
                        0.70))
        cyl('crownhole', q.x, q.y, -0.03, 0.03, 0.045, dark, seg=6)
    for k in range(3):                       # the load, seen through the top
        a = 2 * math.pi * k / 3 + 0.3
        _potvessel(K + Vector((math.cos(a) * 0.13, math.sin(a) * 0.13, 0.30)),
                   fired, r=0.062, h=0.13)

    # the stoking trench, sunk, running out toward the camera
    T0 = K + FWD * (R_K * 0.90)
    T1 = K + FWD * 0.62                      # kept on the apron: run out
    #                                          full length the trench ended
    #                                          past the trodden ground and
    #                                          read as a black crate parked
    #                                          on nothing
    # Shallow and narrow. Cut deep it read as a black rectangle laid on the
    # ground rather than a channel sunk into it -- at this elevation a hole
    # only reads if you can see its far cheek and its floor at the same time.
    obox('trenchfloor', (T0 + T1) * 0.5 - UPV * 0.10, FWD * 0.20, SIDE * 0.11,
         UPV * 0.030, sooted)
    obox('trenchshade', (T0 + T1) * 0.5 - UPV * 0.045, FWD * 0.20,
         SIDE * 0.105, UPV * 0.040, dark)
    for s_ in (-1, 1):
        obox('trenchwall', (T0 + T1) * 0.5 + SIDE * (0.16 * s_) - UPV * 0.03,
             FWD * 0.22, SIDE * 0.055, UPV * 0.110, brick2)
    obox('firemouth', T0 + FWD * 0.03 - UPV * 0.035, FWD * 0.05, SIDE * 0.095,
         UPV * 0.075, glow)
    for k in range(5):                       # the arch over the mouth
        a = math.pi * (k + 0.5) / 5.0
        obox('mouthvoussoir', T0 + SIDE * (math.cos(a) * 0.14)
             + UPV * (0.05 + math.sin(a) * 0.055), SIDE * 0.034, FWD * 0.055,
             UPV * 0.038, sooted)
    for k in range(6):                       # the firewood, stacked to hand
        off = SIDE * (-0.30 - (k % 2) * 0.055)
        z = UPV * (0.035 + (k // 2) * 0.062)
        seg('billet', T1 + off - FWD * 0.06 + z, T1 + off + FWD * 0.22 + z,
            0.030, 0.030, pole)

    # --- the wheel, out in the open where it can be watched ----------------
    WH = -FWD * 0.16 - SIDE * 0.74
    # A kick wheel is a heavy flywheel low down and a small throwing head on
    # the same spindle at the potter's waist -- nothing above it. Framed with
    # two tall posts and a beam across them it read as a well-head with a
    # canopy, which is the one thing it must not look like.
    cyl('flywheel', WH.x, WH.y, 0.06, 0.15, 0.21, oak, seg=14)
    cyl('flyrim', WH.x, WH.y, 0.05, 0.16, 0.22, brick2, seg=14)
    cyl('spindle', WH.x, WH.y, 0.15, 0.42, 0.035, oak, seg=8)
    cyl('wheelhead', WH.x, WH.y, 0.40, 0.45, 0.100, oak, seg=12)
    for s_ in (-1, 1):                       # the pivot block it runs against
        obox('wheelbrace', WH + SIDE * (0.20 * s_) + UPV * 0.14,
             SIDE * 0.055, FWD * 0.075, UPV * 0.140, oak)
    obox('stool', WH - FWD * 0.42 + UPV * 0.26, FWD * 0.13, SIDE * 0.17,
         UPV * 0.025, oak)
    for ox, oy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        seg('stoolleg', WH - FWD * 0.42 + FWD * (0.10 * oy) + SIDE * (0.13 * ox),
            WH - FWD * 0.42 + FWD * (0.10 * oy) + SIDE * (0.13 * ox)
            + UPV * 0.26, 0.018, 0.018, oak)
    # the clay he is working from, and a boarded rack of pots left to dry
    cyl('claylump', WH.x - 0.34, WH.y - 0.10, 0.0, 0.16, 0.13, clay, seg=10,
        r_top=0.10)
    rack = Vector((0.34, 0.74, 0.0))         # clear of the shed's roof
    top = _trestle_table(rack, 0.34, 0.40, pole, cross=0.14)
    for row in range(2):
        for k in range(4):
            _potvessel(top + SIDE * (-0.24 + k * 0.16)
                       + FWD * (-0.05 + row * 0.11), green, r=0.048, h=0.10)
    for k in range(3):                       # seconds and wasters by the kiln
        p = K - FWD * 0.30 - SIDE * (0.46 + k * 0.15) + FWD * (0.10 * (k % 2))
        _potvessel(p, fired, r=0.058, h=0.12)
    for k in range(2):                       # two waiting on the kiln's rim
        a = 0.9 + k * 1.9
        _potvessel(K + Vector((math.cos(a) * R_K * 0.86,
                               math.sin(a) * R_K * 0.86, 0.58)),
                   green, r=0.050, h=0.11)

    return {'apex': 0.86, 'wallTop': 0.86, 'bw': hs, 'bd': hs,
            'wheel': WH, 'wheelz': 0.42}


# At the wheel: the body barely moves, the hands do. He leans over the head,
# both hands on the clay, and rises as the wall comes up under them.
def po_potter(spec, geo, t):
    """Throwing a pot, lifting it off, and setting it down to dry.

    The head turns all the way through: a wheel that stops while its potter
    walks two paces is a wheel nobody is kicking.
    """
    oak = tex_mat('po_oak', 'darkwood', (0.34, 0.25, 0.16))
    clay = tex_mat('po_clay', 'brick', (0.50, 0.34, 0.25))
    green = tex_mat('po_green', 'plaster', (0.62, 0.55, 0.44))

    wh = Vector(geo['wheel'])
    hz = geo['wheelz']
    # He stands across the wheel, a little toward the camera, and works in
    # profile. Placed behind it -- which is where a potter facing the camera
    # would be -- he was simply not in the sprite: the layers composite with
    # no depth buffer, so anyone the building would hide has to be moved in
    # front of it instead.
    ST = wh - SIDE * 0.30 + FWD * 0.10
    DROP = wh + FWD * 0.76 - SIDE * 0.30

    # the flywheel down at his feet and the head on top of the spindle
    a = t * 2 * math.pi * 3.0
    for disc, z, r in (('fly', 0.16, 0.195), ('head', hz, 0.092)):
        o = cyl(disc, 0, 0, -0.022, 0.022, r, oak, seg=12)
        o.location = (wh.x, wh.y, z)
        for k in range(4):                   # a mark, so the turn is visible
            b = a + 2 * math.pi * k / 4
            obox('spokemark', wh + Vector((math.cos(b) * r * 0.62,
                                           math.sin(b) * r * 0.62, z + 0.023)),
                 Vector((0.020, 0.0, 0.0)), Vector((0.0, 0.020, 0.0)),
                 UPV * 0.006, clay)
    seg('spindle', wh + UPV * 0.14, wh + UPV * hz, 0.026, 0.026, oak)

    if t < 0.62:                             # throwing: the wall comes up
        u = t / 0.62
        h = 0.05 + 0.13 * u
        r = 0.072 - 0.030 * u
        _potvessel(wh + UPV * (hz + 0.024), clay, r=r, h=h,
                   neck=0.80 - 0.25 * u)
        pose = _walkpose(0.0, fa=-0.18, fb=0.16, gf=0.30,
                         gz=0.54 + 0.06 * u, lean=28.0 - 8 * u, knee=0.16)
        p, fw = ST, SIDE
    elif t < 0.74:                           # lift it off the head
        u = (t - 0.62) / 0.12
        _potvessel(wh + UPV * (hz + 0.024 + 0.14 * u), clay, r=0.060, h=0.18,
                   neck=0.55)
        pose = _walkpose(0.0, fa=-0.18, fb=0.16, gf=0.30,
                         gz=0.60 + 0.10 * u, lean=20.0 - 10 * u, knee=0.10)
        p, fw = ST, SIDE
    elif t < 0.90:                           # two paces, and set it down
        u = (t - 0.74) / 0.16
        pose = _walkpose(u * 1.2, gf=0.32, gz=0.72 - 0.06 * u, lean=14.0)
        p = ST.lerp(DROP, u)
        fw = (DROP - ST).normalized()
        _potvessel(_grip(pose, p, fw) - UPV * 0.09, clay, r=0.060, h=0.18,
                   neck=0.55)
    else:                                    # back, and a new lump on
        u = (t - 0.90) / 0.10
        pose = _walkpose(u * 1.2, gf=0.28, gz=0.62, lean=16.0 + 12 * u)
        p = DROP.lerp(ST, u)
        fw = SIDE if u < 0.5 else FWD
        if u > 0.4:
            cyl('lump', wh.x, wh.y, hz + 0.02, hz + 0.09, 0.085, clay, seg=8,
                r_top=0.070)
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=2)
    if t < 0.74:                             # the pot he set down last time
        _potvessel(wh - FWD * 0.40 - SIDE * 0.52 + FWD * 0.28, green,
                   r=0.058, h=0.17)


# ---------------------------------------------------------------------------
# the brickworks
# ---------------------------------------------------------------------------
def build_brickworks(spec):
    """A clamp, the drying hacks, and the bench the bricks are struck on.

    The thing that surprised me: there is no kiln here. A clamp *is* the
    bricks -- the green bricks are themselves stacked into a battered
    rectangular pile with the fuel laid in flues along the bottom course, the
    whole covered over with turf and old over-burnt brick, and lit. It smokes
    white for a week or more and is then taken down again, and the bricks
    that were the walls are the product. So this is a stack that is plainly
    made of bricks, not a brick building with a fire in it.

    Before that the green bricks go into "hacks": long low rows set on edge
    with a straw cap over them, out of the sun and the rain, turned after a
    couple of days so the underside dries too. That is the other half of a
    brickyard and it takes up more of it than the clamp does.
    """
    green = tex_mat('bw_green', 'brick', (0.66, 0.52, 0.36))   # unfired, pale
    fired = tex_mat('bw_fired', 'brick', (0.60, 0.30, 0.20))
    burnt = tex_mat('bw_burnt', 'brick', (0.32, 0.21, 0.17))   # over-burnt
    turf = tex_mat('bw_turf', 'sooty', (0.30, 0.28, 0.18))
    soil = tex_mat('bw_soil', 'sooty', (0.36, 0.29, 0.20))
    clay = tex_mat('bw_clay', 'brick', (0.48, 0.33, 0.24))
    pole = tex_mat('bw_pole', 'timber', (0.48, 0.37, 0.22))
    post = tex_mat('bw_post', 'darkwood', (0.30, 0.23, 0.15))
    straw = tex_mat('bw_straw', 'thatch', (0.60, 0.50, 0.27))
    sand = tex_mat('bw_sand', 'thatch', (0.74, 0.66, 0.44))
    glow = mat('bw_glow', (1.00, 0.42, 0.10), 0.4, emit=2.2)
    dark = mat('bw_dark', (0.07, 0.06, 0.05), 0.96)

    w, d = float(spec['w']), float(spec['h'])

    # --- the clamp ---------------------------------------------------------
    # Near the footprint centre, because the canvas draws the smoke off the
    # apex and smoke has to come off the thing that is burning. The batter is
    # slight and the courses are thin: stepped back a tenth a course it came
    # out as a ziggurat, and a clamp is a brick wall that leans in a little,
    # not a staircase.
    # Kept close to the footprint centre: the canvas draws the smoke plume
    # off the sprite's anchor, and a clamp half a tile off to one side smokes
    # out of the empty yard beside it.
    CX, CY, CW, CD = -0.06, 0.34, 0.80, 0.48      # centre and half sizes
    box('clampbed', CX, CY, -0.03, 0.03, CW * 2.4, CD * 2.5, soil)
    for k in range(9):
        f = 1.0 - k * 0.030                       # the batter
        box('clampcourse', CX, CY, 0.02 + k * 0.093, 0.02 + (k + 1) * 0.093,
            CW * 2 * f, CD * 2 * f, green if k > 1 else fired)
    # The flue mouths go on the -Y face. The camera sees the +X and -Y sides
    # of anything, and a fire nobody can see is not worth lighting.
    for k in range(4):
        x = CX - CW * 0.66 + k * (CW * 1.32 / 3.0)
        box('flue', x, CY - CD, 0.02, 0.16, 0.16, 0.24, dark)
        # right at the outer face: set inside the mouth the dark box in
        # front of it swallowed the fire completely
        box('flueglow', x, CY - CD - 0.125, 0.025, 0.14, 0.14, 0.03, glow)
        seg('fluewood', Vector((x, CY - CD - 0.16, 0.07)),
            Vector((x, CY - CD - 0.44, 0.05)), 0.028, 0.028, pole)
    # turf and old over-burnt brick over the top, the only cover it gets
    box('clampcap', CX, CY, 0.855, 0.905, CW * 2 * 0.76, CD * 2 * 0.76, turf)
    rnd = random.Random(9)
    for k in range(16):
        obox('capbrick', Vector((CX + rnd.uniform(-CW * 0.62, CW * 0.62),
                                 CY + rnd.uniform(-CD * 0.62, CD * 0.62),
                                 0.912)),
             Vector((0.068, 0.0, 0.0)), Vector((0.0, 0.033, 0.0)),
             UPV * 0.020, burnt)

    # --- the hacks: green bricks on edge, one of them capped ---------------
    # Set a brick apart from its neighbour they read as a colonnade, so they
    # go close and in pairs, which is also how a hack is actually built: two
    # bricks on edge leaning against each other, air between the pairs.
    for r in range(2):
        hy = -0.44 - r * 0.46
        for k in range(16):
            x = -1.08 + k * 0.088
            for s_ in (-1, 1):
                obox('hackbrick',
                     Vector((x + 0.020 * s_, hy + 0.050 * s_, 0.050)),
                     Vector((0.020, 0.0, 0.0)), Vector((0.0, 0.092, 0.0)),
                     UPV * 0.050, green)
        if r == 0:                                # only the older hack is capped
            continue
        for s_ in (-1, 1):
            seg('hackpost', Vector((-1.10 + 2.24 * (s_ > 0), hy, 0.0)),
                Vector((-1.10 + 2.24 * (s_ > 0), hy, 0.13)), 0.020, 0.020, post)
        seg('hackpole', Vector((-1.10, hy, 0.115)), Vector((1.14, hy, 0.115)),
            0.018, 0.016, pole)
        box('hackcap', 0.02, hy, 0.100, 0.140, 2.28, 0.26, straw)

    # --- the moulding bench, the sand and the tempered clay ---------------
    bench = Vector((1.12, 0.42, 0.0))
    top = _trestle_table(bench, 0.30, 0.34, pole, cross=0.16)
    obox('sandbox', top + Vector((0.0, 0.18, 0.0)), Vector((0.10, 0.0, 0.0)),
         Vector((0.0, 0.09, 0.0)), UPV * 0.026, sand)
    obox('mould', top - Vector((0.0, 0.06, 0.0)), Vector((0.095, 0.0, 0.0)),
         Vector((0.0, 0.058, 0.0)), UPV * 0.028, post)
    obox('strike', top - Vector((0.0, 0.20, 0.0)), Vector((0.095, 0.0, 0.0)),
         Vector((0.0, 0.017, 0.0)), UPV * 0.010, pole)
    # the pug: clay trodden with sand and water the night before
    dome('pug', 1.12, 0.96, 0.0, 0.28, clay, seg=10, rings=4)
    cyl('waterbutt', 0.66, 1.14, 0.0, 0.30, 0.15, post, seg=12, r_top=0.16)
    cyl('buttwater', 0.66, 1.14, 0.28, 0.295, 0.14,
        mat('bw_water', (0.24, 0.28, 0.28), 0.2), seg=12)

    # --- what came out of the last burn, sorted -------------------------
    for r in range(2):
        for row in range(5):
            for k in range(5):
                obox('stackbrick',
                     Vector((-1.14 + r * 0.28, -1.20 + k * 0.082,
                             0.024 + row * 0.050)),
                     Vector((0.098, 0.0, 0.0)), Vector((0.0, 0.034, 0.0)),
                     UPV * 0.024, fired if r == 0 else burnt)

    stand = Vector((1.06, -0.10, 0.0))
    work = Vector((0.62, -0.02, 0.0))
    hook = Vector((0.50, -0.44, 0.16))
    return {'apex': 0.91, 'wallTop': 0.86, 'bw': w * 0.5, 'bd': d * 0.5,
            'stand': (stand.x, stand.y, 0.0), 'work': (work.x, work.y, 0.0),
            'hook': (hook.x, hook.y, hook.z)}


def bw_moulder(spec, geo, t):
    """Strike a brick out of the mould at the bench, carry it to the hack."""
    green = tex_mat('bw_green', 'brick', (0.66, 0.52, 0.36))

    def draw(p, laid):
        obox('newbrick', p, Vector((0.040, 0.0, 0.0)),
             Vector((0.0, 0.100, 0.0)), UPV * 0.050, green)

    # A brick is laid on a hack at knee height, not hung on a drying bar at
    # chest height, so the reach has to be given explicitly or the moulder
    # sets it down over his own head.
    _haul(t, Vector(geo['stand']), Vector(geo['work']), Vector(geo['hook']),
          Vector((0.0, 1.0, 0.0)), draw, age=2,
          reach={'gf': 0.34, 'gz': 0.44, 'lean': 46.0})


# ---------------------------------------------------------------------------
# the iron smelter
# ---------------------------------------------------------------------------
def build_ironsmelter(spec):
    """A bloomery shaft, the bellows that blow it, and the slag it makes.

    A bloomery is a clay chimney about half a metre in the bore and a bit
    over a metre tall, with a tuyere through the wall for the bellows and a
    tap hole at the foot to run the slag off. The bloom cannot come out of
    the top, so at the end of every smelt the front of the shaft is broken
    open and daubed up again: a working shaft is a patchwork of old and new
    clay, never a smooth tower. And what is actually found on a bloomery site
    is the slag -- there is more of it by weight than there is iron, and the
    heap outlasts the furnace. Both are modelled, the heap deliberately big.

    The furnace stands in the yard, not in the shed. Under a roof at this
    elevation it would be invisible; the same reason moved the bakery's oven
    outdoors.
    """
    daub = tex_mat('is_daub', 'plaster', (0.50, 0.36, 0.27))
    daub2 = tex_mat('is_daub2', 'plaster', (0.38, 0.29, 0.23))  # the new patch
    scorch = tex_mat('is_scorch', 'brick', (0.30, 0.20, 0.16))
    stone = tex_mat('is_stone', 'stone', (0.50, 0.48, 0.44))
    slate = tex_mat('is_slate', 'slate', (0.26, 0.27, 0.30))
    plank = tex_mat('is_plank', 'timber', (0.50, 0.39, 0.24))
    post = tex_mat('is_post', 'darkwood', (0.26, 0.20, 0.13))
    soot = tex_mat('is_soot', 'sooty', (0.22, 0.20, 0.18))
    bast = tex_mat('is_bast', 'thatch', (0.62, 0.54, 0.32))
    char = mat('is_char', (0.09, 0.085, 0.08), 0.98)
    slag = mat('is_slag', (0.13, 0.12, 0.14), 0.30)             # glassy, dark
    ore = tex_mat('is_ore', 'brick', (0.44, 0.24, 0.17))        # roasted, red
    iron = mat('is_iron', (0.36, 0.35, 0.34), 0.45)
    hide = tex_mat('is_hide', 'plaster', (0.34, 0.25, 0.17))
    # A hot bore blown out to white read as a lamp bulb screwed into the
    # chimney; kept low it reads as fire seen a long way down a shaft.
    glow = mat('is_glow', (1.00, 0.40, 0.08), 0.4, emit=1.1)
    dark = mat('is_dark', (0.06, 0.055, 0.05), 0.97)

    w, d = float(spec['w']), float(spec['h'])

    # --- the shed at the back: the ore store, and shelter for the bellows --
    hx, hy, hs = -0.86, 0.88, 0.90
    box('shedsill', hx, hy, -0.02, 0.10, hs * 1.10, hs * 1.10, stone)
    box('shedwall', hx, hy, 0.06, 0.82, hs, hs, soot)
    gable('shedroof', hx, hy, 0.82, 0.82, hs * 1.22, hs * 1.14, 0.30, slate)
    _doorway(Vector((hx + hs * 0.5, hy - 0.16, 0.26)), Vector((1.0, 0.0, 0.0)),
             Vector((0.0, 1.0, 0.0)), 0.13, 0.26, plank, dark)

    # --- the bloomery, near the footprint centre so the smoke fits it ------
    FX, FY = 0.34, 0.16
    R_F = 0.28
    cyl('furnbase', FX, FY, -0.02, 0.09, R_F * 1.34, stone, seg=14)
    cyl('shaft', FX, FY, 0.05, 0.96, R_F, daub, seg=14, r_top=R_F * 0.76)
    # the breach: broken open for every bloom and daubed shut again, so it is
    # always the newest clay on the furnace and a different colour
    obox('breach', Vector((FX + R_F * 0.92, FY, 0.34)),
         Vector((0.05, 0.0, 0.0)), Vector((0.0, 0.14, 0.0)), UPV * 0.30, daub2)
    obox('breachscorch', Vector((FX + R_F * 0.96, FY, 0.10)),
         Vector((0.045, 0.0, 0.0)), Vector((0.0, 0.12, 0.0)), UPV * 0.075,
         scorch)
    cyl('shafttop', FX, FY, 0.94, 1.00, R_F * 0.80, scorch, seg=14,
        r_top=R_F * 0.74)
    # A mouth as wide as the bore came out as a lamp shade sitting on the
    # chimney. The fire is recessed inside a dark bore and only a small disc
    # of it shows.
    # It has to sit near the rim. Dropped deep into the shaft where a real
    # fire is, it came back painted straight across the front of the furnace:
    # the animation layers render with the body hidden and composite with no
    # depth buffer, so anything the building would cover is not covered.
    cyl('shaftbore', FX, FY, 0.78, 0.99, R_F * 0.62, dark, seg=12)
    cyl('shaftmouth', FX, FY, 0.88, 0.92, R_F * 0.34, glow, seg=12)
    # the tuyere, through the wall on the +Y side where the bellows stand
    tux, tuy, tuz = FX, FY + R_F * 0.92, 0.22
    seg('tuyere', Vector((tux, tuy, tuz)), Vector((tux, tuy + 0.18, tuz)),
        0.036, 0.032, scorch)
    # the tap hole and the runner the slag spills down
    tap = Vector((FX + R_F * 0.96, FY, 0.07))
    obox('taphole', tap, Vector((0.04, 0.0, 0.0)), Vector((0.0, 0.05, 0.0)),
         UPV * 0.042, glow)
    T1 = Vector((FX + 0.86, FY - 0.14, 0.02))
    obox('runner', (tap + T1) * 0.5 - UPV * 0.03, Vector((0.30, 0.0, 0.0)),
         Vector((0.0, 0.085, 0.0)), UPV * 0.018, scorch)
    for k in range(3):
        ball('slagrun', tap.lerp(T1, 0.34 + k * 0.24), 0.095, 0.070, 0.028,
             slag, FWD, SIDE, seg=6, rings=3)

    # --- the slag heap, the biggest thing on a bloomery site --------------
    # Tipped out barrow by barrow, so it spreads rather than piles: a smooth
    # dome of it read as a stone igloo standing in the yard.
    hpx, hpy = -0.10, -1.02
    o = dome('slagheap', 0, 0, 0, 0.56, slag, seg=12, rings=4)
    o.scale = (1.0, 0.62, 0.42)
    o.location = (hpx, hpy, 0.0)
    rnd = random.Random(23)
    for k in range(22):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.30, 0.80)
        ball('slaglump', Vector((hpx + math.cos(a) * rr,
                                 hpy + math.sin(a) * rr * 0.55, 0.03)),
             0.075, 0.055, 0.030, slag if k % 2 else char, FWD, SIDE,
             seg=5, rings=2)

    # --- the bellows on their frame, blowing into the tuyere --------------
    BX, BY = FX, FY + 0.78
    for s_ in (-1, 1):
        seg('bellowspost', Vector((BX + 0.20 * s_, BY, 0.0)),
            Vector((BX + 0.20 * s_, BY, 0.58)), 0.032, 0.032, post)
    # two boards with a leather bag pleated between them. One board over a
    # slab of hide read as a trestle table with a cloth on it.
    obox('bellowsfloor', Vector((BX, BY, 0.16)), Vector((0.15, 0.0, 0.0)),
         Vector((0.0, 0.21, 0.0)), UPV * 0.018, post)
    obox('bellowsboard', Vector((BX, BY, 0.34)), Vector((0.15, 0.0, 0.0)),
         Vector((0.0, 0.21, 0.0)), UPV * 0.018, plank)
    for k in range(3):
        obox('bellowspleat', Vector((BX, BY, 0.21 + k * 0.045)),
             Vector((0.135 - k * 0.006, 0.0, 0.0)),
             Vector((0.0, 0.19 - k * 0.008, 0.0)), UPV * 0.018, hide)
    seg('bellowsnozzle', Vector((BX, BY - 0.22, 0.26)),
        Vector((tux, tuy + 0.18, tuz)), 0.026, 0.022, plank)

    # --- charcoal and roasted ore, weighed out into baskets --------------
    for k in range(2):
        bx, by = -0.30 + k * 0.42, 0.52
        cyl('fuelbasket', bx, by, 0.0, 0.22, 0.16, bast, seg=10, r_top=0.18)
        dome('fuelheap', bx, by, 0.20, 0.155, char if k == 0 else ore,
             seg=10, rings=3)
    box('orehearth', -0.94, -0.24, -0.02, 0.09, 0.60, 0.48, scorch)
    for k in range(5):
        r2 = random.Random(70 + k)
        ball('roastore', Vector((-0.94 + r2.uniform(-0.20, 0.20),
                                 -0.24 + r2.uniform(-0.15, 0.15), 0.11)),
             0.065, 0.055, 0.034, ore, FWD, SIDE, seg=5, rings=3)

    # --- the block the bloom is beaten out on, and the sledge ------------
    # a squared block, not a drum: a cylinder that height and width read as
    # the head of a well
    ax, ay = 1.04, -0.52
    box('blockstone', ax, ay, 0.0, 0.30, 0.42, 0.36, stone)
    box('blockcap', ax, ay, 0.29, 0.34, 0.46, 0.40, scorch)
    ball('bloom', Vector((ax, ay, 0.38)), 0.14, 0.11, 0.070, scorch, FWD, SIDE,
         seg=8, rings=4)

    work = Vector((ax, ay - 0.46, 0.0))
    return {'apex': 1.00, 'wallTop': 0.96, 'bw': w * 0.5, 'bd': d * 0.5,
            'bellows': (BX, BY), 'furnace': (FX, FY), 'anvil': (ax, ay),
            'work': (work.x, work.y, 0.0)}


def is_bellows(spec, geo, t):
    """The bellows board rocking, and the fire answering it."""
    plank = tex_mat('is_plank', 'timber', (0.50, 0.39, 0.24))
    hide = tex_mat('is_hide', 'plaster', (0.34, 0.25, 0.17))
    glow = mat('is_glow', (1.00, 0.40, 0.08), 0.4, emit=1.1)

    BX, BY = geo['bellows']
    FX, FY = geo['furnace']
    u = 0.5 - 0.5 * math.cos(t * 2 * math.pi)      # down on the blow, up after
    z = 0.34 - 0.13 * u
    obox('bellowsboard', Vector((BX, BY, z)), Vector((0.15, 0.0, 0.0)),
         Vector((0.0, 0.21, 0.0)), UPV * 0.018, plank)
    for k in range(3):                             # the pleats close up
        obox('bellowspleat',
             Vector((BX, BY, 0.19 + (z - 0.19) * (k + 1) / 4.0)),
             Vector((0.135 - k * 0.006, 0.0, 0.0)),
             Vector((0.0, 0.19 - k * 0.008, 0.0)), UPV * 0.016, hide)
    seg('bellowsarm', Vector((BX, BY + 0.24, z)),
        Vector((BX, BY + 0.44, z + 0.22)), 0.024, 0.022, plank)
    # The blast tells on the fire, which is the only way to see it working:
    # a beam that moves over a furnace that does not is a seesaw.
    cyl('shaftmouth', FX, FY, 0.88, 0.92 + 0.05 * u, 0.095, glow, seg=12)


# The bloom is not forged here, it is consolidated: a two-handed sledge
# brought down on a hot lump to squeeze the slag out of it. Short stroke,
# long recovery, nothing like a smith's tapping.
SLEDGE_T = {
    'gf':   [(0.00, 0.30), (0.16, 0.26), (0.34, 0.46), (0.60, 0.40), (0.82, 0.34)],
    'gz':   [(0.00, 1.32), (0.16, 0.56), (0.34, 0.74), (0.60, 1.18), (0.82, 1.38)],
    'lean': [(0.00, 10.0), (0.16, 50.0), (0.34, 38.0), (0.60, 20.0), (0.82, 12.0)],
    'knee': [(0.00, 0.08), (0.16, 0.30), (0.34, 0.24), (0.60, 0.12), (0.82, 0.08)],
    'fa': [(0.0, -0.22)], 'fb': [(0.0, 0.20)],
}


def is_smelter(spec, geo, t):
    """Beating the slag out of a bloom on the block."""
    import blender_villager as bv
    plank = tex_mat('is_plank', 'timber', (0.50, 0.39, 0.24))
    iron = mat('is_iron', (0.36, 0.35, 0.34), 0.45)

    p = Vector(geo['work'])
    fw = Vector((0.0, 1.0, 0.0))             # facing the block, across the view
    side = Vector((1.0, 0.0, 0.0))
    pose = {k: bv._key(t, v) for k, v in SLEDGE_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=2)
    g = _grip(pose, p, fw)
    head = g + fw * 0.38 - UPV * 0.24
    seg('sledgehaft', g, head, 0.015, 0.013, plank)
    obox('sledgehead', head, fw * 0.038, side * 0.050, UPV * 0.038, iron)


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


# ---------------------------------------------------------------------------
# the shrine
# ---------------------------------------------------------------------------
def build_shrine(spec):
    """A standing stone under a plank canopy, with an offering slab before it.

    Early shrines were not churches in miniature: Bronze Age cult sites (Arad,
    Megiddo, Tadim Hoeyuek) describe a raised platform with a bench or kerb
    around it, a plastered stone altar, offering vessels, and a votive hearth
    -- and, standing in for the god, a plain dressed or rough-hewn stone
    rather than a carved figure. So the idol here is a single tapered menhir,
    not a statue, and the canopy is four open posts over it rather than a
    walled cella: the point is that the stone and the offering are visible
    from the path, not shut away.
    """
    stone = tex_mat('sh_stone', 'stone', MAT_COLOR['stone'][0])
    pale = tex_mat('sh_pale', 'paleStone', MAT_COLOR['paleStone'][0])
    dark = mat('sh_dark', (0.10, 0.09, 0.08), 0.9)
    post = tex_mat('sh_post', 'darkwood', (0.30, 0.23, 0.15))
    roof = tex_mat('sh_roof', 'shingle', ROOF_COLOR['shingle'])
    bowl = tex_mat('sh_bowl', 'brick', (0.56, 0.34, 0.22))
    ochre = mat('sh_ochre', (0.62, 0.24, 0.16), 0.6)   # a red-pigmented offering

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.78, d * 0.78

    # --- the platform: a low stone kerb around a raised, trodden floor ------
    box('platform', 0, 0, 0, 0.10, sx, sy, stone)
    box('kerb', 0, 0, 0.08, 0.16, sx * 1.05, sy * 1.05, pale)
    box('floor', 0, 0, 0.16, 0.17, sx * 0.94, sy * 0.94,
        mat('sh_floor', (0.56, 0.50, 0.40), 0.9))
    for k in range(3):                        # steps up, on the camera side
        box('step', 0, -sy * (0.56 + k * 0.13), 0.02 + k * 0.05,
            0.06 + k * 0.05, sx * 0.44, sy * 0.14, stone)

    # --- the canopy: a small hood over the stone only, not the whole
    # platform. A full-size gable spanning the whole footprint buried the
    # idol and the altar completely under its own roof slope once the
    # 60-degree camera looked down on it -- a shrine you cannot see into is
    # not a shrine, so the canopy shrank to just what the stone needs, and
    # the altar stands out in the open in front of it, in full view.
    # Offset to -X (back-left) rather than centred: dead-centre put it
    # directly behind the altar on the camera's own sightline, so the altar
    # blocked it completely. Diagonal placement keeps both in view.
    idol = Vector((-sx * 0.16, sy * 0.22, 0.17))
    hz = 0.40
    csx, csy = sx * 0.46, sy * 0.42
    for ox in (-1, 1):
        for oy in (-1, 1):
            box('canopost', idol.x + ox * csx * 0.42, idol.y + oy * csy * 0.42,
                0.17, hz, 0.06, 0.06, post)
    gable('canoproof', idol.x, idol.y, hz, hz, csx * 1.22, csy * 1.16,
          0.13 * min(w, d), roof)
    apex = hz + 0.13 * min(w, d)

    # --- the idol: three stacked, tapered, slightly offset drums. A
    # vertical tube() through the same points produced no visible geometry
    # here for reasons that weren't worth chasing further -- cyl(), the
    # helper every other stone course in this file already uses, does the
    # job just as well. Each segment nudges sideways from the one below it,
    # which is what keeps a stack of cylinders from reading as a single
    # lathe-turned post.
    # Toned a shade darker than the platform and kerb around it -- the first
    # pass used the same 'stone' as the floor, and a monolith the same
    # colour as the ground it stands on all but disappeared.
    idolstone = tex_mat('sh_idolstone', 'stone', MAT_COLOR['stone'][1])
    for cx, cy, z0, z1, r0, r1 in (
        (idol.x, idol.y, idol.z, idol.z + 0.13, 0.11, 0.095),
        (idol.x + 0.012, idol.y - 0.010, idol.z + 0.12, idol.z + 0.25, 0.085, 0.065),
        (idol.x - 0.008, idol.y + 0.006, idol.z + 0.24, idol.z + 0.35, 0.058, 0.030)):
        cyl('idolstone', cx, cy, z0, z1, r0, idolstone, seg=8, r_top=r1)
    for k in range(2):                        # shallow tool-dressed grooves
        box('idolgroove', idol.x, idol.y - 0.075, idol.z + 0.08 + k * 0.07,
            idol.z + 0.095 + k * 0.07, 0.09, 0.012, dark)

    # --- the offering altar: a flat slab on two low stone legs, with vessels
    # -- offset to +X, out from under the canopy, so it doesn't stack with
    # the idol on the same sightline
    alt = Vector((sx * 0.20, -sy * 0.08, 0.17))
    for ox in (-1, 1):
        box('altleg', alt.x + ox * 0.14, alt.y, alt.z, alt.z + 0.14, 0.07, 0.18, stone)
    box('altslab', alt.x, alt.y, alt.z + 0.14, alt.z + 0.18, 0.42, 0.24, pale)
    cyl('vessel1', alt.x - 0.12, alt.y, alt.z + 0.18, alt.z + 0.28, 0.05, bowl,
        seg=8, r_top=0.04)
    cyl('vessel2', alt.x + 0.10, alt.y - 0.04, alt.z + 0.18, alt.z + 0.25, 0.045,
        ochre, seg=8, r_top=0.035)              # the red-pigmented one

    # --- the votive hearth: a ring of stones at the foot of the steps where
    # a visitor would kindle it -- the fire itself is the animated 'ember'
    # layer, not built here, or the layer's glow would double up on a second
    # copy baked into the still body ------------------------------------------
    hx, hy = 0.0, -sy * 0.62
    cyl('hearthring', hx, hy, 0.0, 0.06, 0.17, stone, seg=10, r_top=0.15)

    return {'apex': apex, 'wallTop': hz, 'bw': sx, 'bd': sy,
            'hearth': (hx, hy, 0.07), 'visit': (0.0, -sy * 0.70, 0.0)}


def sh_ember(spec, geo, t):
    """The votive fire, breathing -- brighter, dimmer, never quite out."""
    hx, hy, hz = geo['hearth']
    level = 0.55 + 0.45 * abs(math.sin(t * math.pi))
    glow = mat('sh_ember_t', EXTRA['glow'], 0.4, emit=1.2 + 2.2 * level)
    box('embers', hx, hy, hz - 0.05, hz, 0.15 * (0.85 + 0.15 * level),
        0.15 * (0.85 + 0.15 * level), glow)


# A visitor climbs the steps, kneels before the altar with hands raised, holds
# the offering a moment, then rises and withdraws -- a visit with a beginning
# and an end, not a loop of idle prayer.
VISIT_T = {
    'lean':     [(0.00, 4.0), (0.20, 10.0), (0.40, 22.0), (0.62, 22.0),
                 (0.82, 8.0), (1.00, 4.0)],
    'knee':     [(0.00, 0.0), (0.20, 0.06), (0.40, 0.40), (0.62, 0.40),
                 (0.82, 0.05), (1.00, 0.0)],
    'freehand': [(0.00, 0.05), (0.40, 0.36), (0.62, 0.36), (1.00, 0.05)],
    'arm':      [(0.00, 0.0), (0.40, 0.62), (0.62, 0.62), (1.00, 0.0)],
}


def sh_visitor(spec, geo, t):
    """A villager comes to the steps, kneels to the idol, and leaves again."""
    import blender_villager as bv
    p = Vector(geo['visit'])
    fw = Vector((0.0, 1.0, 0.0))              # faces the platform, north
    pose = {k: bv._key(t, v) for k, v in VISIT_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=1)


HAND_BUILT = {'mill': build_mill, 'towncenter': build_towncenter,
              'blacksmith': build_blacksmith, 'church': build_church,
              'hut': build_hut, 'storehouse': build_storehouse,
              'hunter': build_hunter, 'gatherer': build_gatherer,
              'fisher': build_fisher, 'lumberjack': build_lumberjack,
              'quarry': build_quarry, 'grainfarm': build_grainfarm,
              'bakery': build_bakery, 'house': build_house,
              'market': build_market, 'sawmill': build_sawmill,
              'charcoal': build_charcoal, 'claypit': build_claypit,
              'pottery': build_pottery, 'brickworks': build_brickworks,
              'ironsmelter': build_ironsmelter, 'tannery': build_tannery,
              'peatbog': build_peatbog, 'sheepfarm': build_sheepfarm,
              'shrine': build_shrine}

ANIM = {
    'mill': [('sails', 16, 1.20, mill_sails),
             ('miller', 20, 7.00, mill_miller)],
    'towncenter': [('bell', 12, 3.20, tc_bell),
                   ('clerk', 20, 5.50, tc_clerk)],
    'blacksmith': [('bellows', 14, 2.20, bs_bellows),
                   ('smith', 14, 1.05, bs_smith)],
    'church': [('bell', 14, 3.60, ch_bell)],
    'lumberjack': [('sawyer', 16, 1.90, lu_sawyer)],
    'quarry': [('cutter', 14, 1.15, qu_cutter)],
    'gatherer': [('herbal', 24, 7.00, ga_herbal)],
    'hunter': [('butcher', 24, 6.50, hu_butcher)],
    'fisher': [('mender', 16, 3.00, fi_mender)],
    'grainfarm': [('reaper', 16, 2.40, gf_reaper)],
    'bakery': [('baker', 22, 7.50, ba_baker)],
    'market': [('trader', 22, 8.00, mk_trader)],
    'sawmill': [('gear', 16, 1.70, sm_gear),
                ('sawyer', 20, 7.50, sm_sawyer)],
    'charcoal': [('collier', 18, 3.20, co_collier)],
    'claypit': [('digger', 16, 2.30, cp_digger)],
    'pottery': [('potter', 20, 6.00, po_potter)],
    'brickworks': [('moulder', 22, 8.00, bw_moulder)],
    'ironsmelter': [('bellows', 14, 1.60, is_bellows),
                    ('smelter', 16, 2.10, is_smelter)],
    'tannery': [('tanner', 22, 9.00, ta_tanner)],
    'peatbog': [('cutter', 16, 2.60, pb_cutter)],
    'sheepfarm': [('flock', 16, 5.00, sf_flock),
                  ('shepherd', 18, 6.00, sf_shepherd),
                  ('sleeper', 12, 4.00, sf_sleeper)],
    'shrine': [('ember', 12, 2.40, sh_ember),
               ('visitor', 20, 8.00, sh_visitor)],
}


# ---------------------------------------------------------------------------
# scene, camera and the render loop
# ---------------------------------------------------------------------------
def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


def setup_world():
    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError:
        scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'   # keep the palette honest

    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.55, 0.62, 0.72, 1)
    bg.inputs['Strength'].default_value = 0.55
    scene.world = world

    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy = 3.4
    sun.data.angle = math.radians(12)
    sun.rotation_euler = Euler((math.radians(52), 0, math.radians(-40)))
    bpy.context.collection.objects.link(sun)

    fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'SUN'))
    fill.data.energy = 1.0
    fill.rotation_euler = Euler((math.radians(64), 0, math.radians(160)))
    bpy.context.collection.objects.link(fill)


def _built_by(fn):
    """Run a builder and hand back exactly the objects it created."""
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _drop(objs):
    for o in objs:
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except ReferenceError:
            pass


def render_one(spec, out_dir):
    clear_scene()
    setup_world()

    pal = MAT_COLOR.get(spec['mat'], MAT_COLOR['timber'])
    wall = tex_mat('wall_' + spec['mat'], spec['mat'], pal[0])
    wall2 = tex_mat('wall2_' + spec['mat'], spec['mat'], pal[1])
    roof_rgb = ROOF_COLOR.get(spec['roof'])

    add_ground(spec)
    if spec['key'] in HAND_BUILT:
        geo = HAND_BUILT[spec['key']](spec)
    else:
        geo = build_shape(spec, wall, wall2, roof_rgb)
        for name in spec['props']:
            fn = PROP_FN.get(name)
            if fn:
                fn(spec, geo)
    add_clutter(spec)

    # Animated layers are rendered as separate transparent images over the
    # still body, all through one camera, so the client can composite them with
    # a plain drawImage at the same anchor. Every frame of every layer is built
    # here first and thrown away again: the sprite has to be framed around the
    # whole swept area, or a sail would be clipped halfway through its turn.
    layers = ANIM.get(spec['key']) or []
    probe = []
    for name, frames, period, fn in layers:
        for k in range(frames):
            probe += _built_by(lambda: fn(spec, geo, k / float(frames)))

    # --- frame from the geometry that is actually there ---------------------
    # Guessing how far a steeple or a windmill sail sticks out was wrong for
    # exactly the cases that matter, so measure it: project every object's
    # bounding box into camera space and let that decide the sprite.
    right = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0))
    upv = Vector((-0.35355339, 0.35355339, 0.8660254))
    view = right.cross(upv).normalized()          # points from scene to camera

    min_x = min_y = 1e9
    max_x = max_y = -1e9
    for obj in bpy.context.collection.objects:
        if obj.type != 'MESH':
            continue
        mw = obj.matrix_world
        for corner in obj.bound_box:
            p = mw @ Vector(corner)
            sx_px = p.dot(right) * PX_PER_UNIT
            sy_px = -p.dot(upv) * PX_PER_UNIT      # screen y grows downward
            min_x = min(min_x, sx_px); max_x = max(max_x, sx_px)
            min_y = min(min_y, sy_px); max_y = max(max_y, sy_px)

    if min_x > max_x:                              # nothing built: keep it sane
        min_x, max_x, min_y, max_y = -32, 32, -32, 0

    sprite_w = int(math.ceil(max_x - min_x)) + 2 * MARGIN
    sprite_h = int(math.ceil(max_y - min_y)) + 2 * MARGIN
    anchor_x = -min_x + MARGIN                     # where the footprint centre
    anchor_y = -min_y + MARGIN                     # lands inside the sprite

    scene = bpy.context.scene
    scene.render.resolution_x = sprite_w * SS
    scene.render.resolution_y = sprite_h * SS
    scene.render.resolution_percentage = 100

    cam_data = bpy.data.cameras.new('Cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = max(sprite_w, sprite_h) / PX_PER_UNIT
    cam = bpy.data.objects.new('Cam', cam_data)
    cam.rotation_euler = Euler((math.radians(60), 0, math.radians(45)))
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    # solve for the camera position that puts the origin on (anchor_x, anchor_y)
    cam_u = (sprite_w / 2.0 - anchor_x) / PX_PER_UNIT
    cam_v = (anchor_y - sprite_h / 2.0) / PX_PER_UNIT
    cam.location = right * cam_u + upv * cam_v + view * 60.0

    _drop(probe)                                   # the still body on its own
    # One directory per building. Flat, the animation frames of a handful of
    # buildings already outnumbered the buildings themselves; at ninety-five
    # of them the folder becomes unreadable and every listing a scroll.
    home = os.path.join(out_dir, spec['key'])
    os.makedirs(home, exist_ok=True)
    scene.render.filepath = os.path.join(home, 'body.png')
    bpy.ops.render.render(write_still=True)

    info = {
        'key': spec['key'], 'w': spec['w'], 'h': spec['h'],
        'sw': sprite_w, 'sh': sprite_h,
        'ax': round(anchor_x, 2), 'ay': round(anchor_y, 2),
        # px above the footprint centre, which is how the client reads it.
        # (It used to record the distance from the top of the sprite, which
        # happens to be about the same number for a compact house and is
        # wildly wrong for anything tall.)
        'apex': round(geo['apex'] * PX_PER_Z, 2),
    }
    if layers:
        info['anim'] = []
        # Each layer image holds nothing but that layer. Leaving the body in
        # would work for a single layer and then quietly break the second one:
        # its copy of the body would paint over whatever was drawn before it.
        body = [o for o in bpy.context.collection.objects if o.type == 'MESH']
        for o in body:
            o.hide_render = True
        for name, frames, period, fn in layers:
            for k in range(frames):
                objs = _built_by(lambda: fn(spec, geo, k / float(frames)))
                scene.render.filepath = os.path.join(home, '%s_%02d.png' % (name, k))
                bpy.ops.render.render(write_still=True)
                _drop(objs)
            info['anim'].append({'name': name, 'frames': frames, 'period': period})
            print('  Layer %s: %d Frames' % (name, frames))
        for o in body:
            o.hide_render = False
    return info


def main():
    argv = sys.argv
    only = None
    if '--' in argv:
        rest = argv[argv.index('--') + 1:]
        if rest:
            only = set(rest)

    with open(LOOKS, 'r', encoding='utf-8') as fh:
        specs = json.load(fh)
    if only:
        specs = [s for s in specs if s['key'] in only]

    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = {}
    for i, spec in enumerate(specs):
        info = render_one(spec, OUT_DIR)
        manifest[spec['key']] = info
        print('RENDERED %d/%d %s (%dx%d)' % (i + 1, len(specs), spec['key'],
                                             info['sw'], info['sh']))

    mpath = os.path.join(OUT_DIR, 'manifest.json')
    if only and os.path.exists(mpath):
        with open(mpath, 'r', encoding='utf-8') as fh:
            old = json.load(fh)
        old.update(manifest)
        manifest = old
    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(manifest, fh, indent=1)
    print('MANIFEST %d Eintraege' % len(manifest))


if __name__ == '__main__':      # importable, so the figure renderer can
    main()                      # reuse the geometry and material helpers
