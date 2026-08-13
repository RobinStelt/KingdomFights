import math
from mathutils import Vector
from .primitives import FWD, SIDE, UPV, ball, obox, seg, wedge
from .materials import tex_mat
from .figures import _worker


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


PICK_T = {'gf': [(0.00, 0.30), (0.18, 0.20), (0.45, 0.16), (0.72, 0.28), (0.88, 0.32)],
          'gz': [(0.00, 0.74), (0.18, 0.96), (0.45, 1.04), (0.72, 0.84), (0.88, 0.72)],
          'haft': [(0.00, -46.0), (0.18, 10.0), (0.45, 38.0), (0.72, -22.0), (0.88, -48.0)],
          'lean': [(0.00, 40.0), (0.18, 30.0), (0.45, 24.0), (0.72, 36.0), (0.88, 41.0)],
          'knee': [(0.00, 0.42), (0.18, 0.30), (0.45, 0.24), (0.72, 0.38), (0.88, 0.44)]}
def qu_cutter(s, geo, t):
    fx, fy, _ = geo['face']
    p = Vector((fx, fy, 0.0)) + FWD * 0.46
    _worker(PICK_T, t, (p.x, p.y, 0.0), -FWD, 'pick')


