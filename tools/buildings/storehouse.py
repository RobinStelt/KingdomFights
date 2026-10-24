from .primitives import FWD, SIDE, UPV, box, cyl, gable, obox, seg
from .materials import EXTRA, mat, tex_mat


# ---------------------------------------------------------------------------
# The yard. A store is its goods, so the crates, barrels and sacks are not
# generic clutter here: they are laid out by hand along the two faces the
# camera can see, big enough to be read at sprite size, and -- this is the
# part the generic helper got wrong -- kept inside the footprint. The shared
# _front() spots sit at 0.54 * w, which is past the 0.5 * w edge of the tiles;
# the goods then lay on the neighbours' ground instead of on the store's own.
# ---------------------------------------------------------------------------
def _crate(x, y, z0, s, h, wood, dark, lid):
    """A crate reads as a crate through its corner posts and its lid; a plain
    brown cube at this size reads as a rock."""
    box('crate', x, y, z0, z0 + h, s, s, wood)
    for ox in (-1, 1):
        for oy in (-1, 1):
            box('cpost', x + ox * s * 0.46, y + oy * s * 0.46, z0, z0 + h,
                s * 0.11, s * 0.11, dark)
    box('cband', x, y, z0 + h * 0.44, z0 + h * 0.56, s * 1.03, s * 1.03, dark)
    box('clid', x, y, z0 + h, z0 + h + 0.04, s * 1.10, s * 1.10, lid)


def _barrel(x, y, r, h, wood, hoop, lidwood):
    cyl('barrel', x, y, 0.0, h, r, wood, seg=12, r_top=r * 0.88)
    cyl('hoop', x, y, h * 0.14, h * 0.21, r * 1.03, hoop, seg=12)
    cyl('hoop', x, y, h * 0.70, h * 0.77, r * 0.95, hoop, seg=12)
    cyl('lid', x, y, h, h + 0.03, r * 0.90, lidwood, seg=12)


def _sack(x, y, r, h, cloth, tie):
    cyl('sack', x, y, 0.0, h * 0.55, r, cloth, seg=10, r_top=r * 1.04)
    cyl('sack2', x, y, h * 0.55, h, r * 1.04, cloth, seg=10, r_top=r * 0.60)
    cyl('sackneck', x, y, h, h + 0.09, r * 0.60, cloth, seg=10, r_top=r * 0.34)
    cyl('sacktie', x, y, h + 0.035, h + 0.075, r * 0.62, tie, seg=10)


def storehouse_yard(spec):
    w, d = float(spec['w']), float(spec['h'])
    # everything lives inside +-0.40 * w, so the goods stay on the store's
    # own tiles instead of spilling onto the neighbours'
    rx, ry = w * 0.36, d * 0.36
    # The sprite look is deliberately pale, so goods only separate from the
    # trodden apron and the daub walls if they are pushed dark and warm.
    crate = tex_mat('sh_crate', 'timber', (0.30, 0.16, 0.06))
    dark = tex_mat('sh_cratetrim', 'darkwood', (0.11, 0.07, 0.03))
    lid = tex_mat('sh_cratelid', 'darkwood', (0.20, 0.12, 0.05))
    barrel = tex_mat('sh_barrel', 'darkwood', (0.20, 0.11, 0.05))
    hoop = mat('sh_hoop', EXTRA['metal'], 0.35)
    cloth = tex_mat('sh_sack', 'sooty', (0.40, 0.27, 0.09))
    tie = tex_mat('sh_sacktie', 'darkwood', (0.14, 0.09, 0.04))

    # right-hand face: a crate stack, the tallest thing in the yard
    _crate(rx, -ry * 0.36, 0.0, 0.42, 0.42, crate, dark, lid)
    _crate(rx, ry * 0.18, 0.0, 0.42, 0.42, crate, dark, lid)
    _crate(rx - 0.05, -ry * 0.09, 0.46, 0.34, 0.34, crate, dark, lid)
    _crate(rx * 0.30, ry * 0.86, 0.0, 0.36, 0.36, crate, dark, lid)

    # front-left face: barrels standing on end, in a short row
    for i in range(3):
        _barrel(-rx * 0.60 + i * 0.46, -ry, 0.19, 0.46, barrel, hoop, lid)

    # sacks at the ladder foot, where the porters would set them down
    _sack(rx * 0.46, -ry * 0.98, 0.19, 0.30, cloth, tie)
    _sack(rx * 0.90, -ry * 0.70, 0.19, 0.30, cloth, tie)
    _sack(rx * 0.66, -ry * 0.84, 0.16, 0.25, cloth, tie)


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
    storehouse_yard(spec)
    return {'apex': top + 0.22 * min(w, d), 'wallTop': top, 'bw': sx, 'bd': sy,
            'floor': floor}
