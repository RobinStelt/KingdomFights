import math
from mathutils import Vector, Euler
from .primitives import FWD, SIDE, _doorway, box, dome, gable, pyramid
from .materials import EXTRA, MAT_COLOR, ROOF_COLOR, mat, tex_mat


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


