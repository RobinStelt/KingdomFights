from mathutils import Vector
from .primitives import FWD, SIDE, UPV, box, cyl, gable, obox, seg, tube
from .materials import mat, tex_mat
from .figures import _worker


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


STOOP_T = {'gf': [(0.00, 0.34), (0.30, 0.40), (0.60, 0.30), (0.85, 0.36)],
           'gz': [(0.00, 0.42), (0.30, 0.30), (0.60, 0.46), (0.85, 0.38)],
           'lean': [(0.00, 52.0), (0.30, 60.0), (0.60, 46.0), (0.85, 54.0)],
           'knee': [(0.00, 0.44), (0.30, 0.52), (0.60, 0.38), (0.85, 0.46)]}


def fi_mender(s, geo, t):
    n = geo['net']
    p = Vector((n.x, n.y, 0.0)) - FWD * 0.38
    _worker(STOOP_T, t, (p.x, p.y, 0.0), FWD, None, hands=1)


