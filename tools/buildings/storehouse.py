from .primitives import FWD, SIDE, UPV, box, cyl, gable, obox, seg
from .materials import tex_mat
from .clutter import C_sacks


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


