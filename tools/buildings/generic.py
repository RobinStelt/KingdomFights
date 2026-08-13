import math
from mathutils import Euler
from .primitives import Z_PER_PX, box, cone, cyl, dome, gable, pyramid, wedge
from .materials import EXTRA, MAT_COLOR, ROOF_COLOR, mat, tex_mat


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


