import math
from .primitives import FWD, SIDE, UPV, box, cone, cyl, obox
from .materials import mat, tex_mat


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


