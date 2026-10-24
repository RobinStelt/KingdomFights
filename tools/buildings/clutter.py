import math
from mathutils import Euler
from .primitives import box, cyl, dome
from .materials import EXTRA, mat, tex_mat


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
    # archery brings its own furniture (bow rack, bench, bales, arrow sheaf) and
    # places it along the shooting lane; the generic toolrack/bench landed in
    # the middle of it and read as an unidentifiable pale box.
    'archery':       [],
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
    'storehouse':    [],  # build_storehouse lays out its own goods yard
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


