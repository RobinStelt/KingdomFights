import math
from mathutils import Euler, Vector
from .primitives import DOOR_ACROSS, DOOR_OUT, UPV, box, cyl, obox, seg
from .materials import EXTRA, MAT_COLOR, mat, tex_mat


def build_barbican(spec):
    """A gatehouse outwork, not a plain tower.

    A barbican's job was to turn its own gate passage into a kill box: twin
    towers flanking a narrow throat, murder holes in the vault overhead to
    drop stones or worse on whoever was stopped there by the grille, and the
    grille itself -- a portcullis -- as the thing that actually closes the
    building (medievalchronicles.com, "Barbican: Parts of a Medieval
    Castle"). So the model is built axis-aligned around that passage rather
    than as one stone box: two round towers, a gate block between them with
    a real hole through it, and the portcullis is what the layer animates.
    """
    stone = tex_mat('bb_stone', 'stone', MAT_COLOR['stone'][0])
    stone2 = tex_mat('bb_stone2', 'stone', MAT_COLOR['stone'][1])
    dark = mat('bb_dark', (0.06, 0.05, 0.05), 0.95)
    iron = mat('bb_iron', (0.22, 0.20, 0.19), 0.55)
    wood = tex_mat('bb_wood', 'darkwood', (0.30, 0.22, 0.14))
    cloth = mat('bb_cloth', (0.55, 0.10, 0.10), 0.85)
    gold = mat('bb_gold', EXTRA['gold'], 0.4)

    w, d = float(spec['w']), float(spec['h'])
    rt = 0.40                                    # flanking tower radius
    ty = d * 0.30                                 # how far off-centre they sit
    thz = 1.55                                    # tower wall-top height
    ghz = 0.95                                    # gate block wall-top height
    gw = w * 0.30                                 # gate block depth (along X)
    sy = ty * 2 + rt * 2.0                         # overall span the block spans

    for s_ in (-1, 1):
        cyl('tower', 0, ty * s_, 0, thz, rt, stone, seg=16, r_top=rt * 0.94)
        for k in range(3):                        # coursing read as banding
            z = thz * (0.25 + k * 0.25)
            cyl('course', 0, ty * s_, z - 0.012, z + 0.012, rt * 1.01, stone2, seg=16)
        _crenels(0, ty * s_, rt, thz, stone2)
        _slit(Vector((rt * 0.90, ty * s_, thz * 0.60)), dark)
        _slit(Vector((-rt * 0.90, ty * s_, thz * 0.60)), dark)

    box('gateblock', 0, 0, 0, ghz, gw, sy - rt * 0.2, stone)
    _crenels_rect(0, 0, gw, sy - rt * 0.2, ghz, stone2)

    # --- the passage: a real hole through the block, not a painted arch ------
    pw, ph = 0.34, 0.62
    obox('passage', Vector((0, 0, ph * 0.5)), DOOR_OUT * (gw * 0.5 + 0.02),
         DOOR_ACROSS * pw, UPV * ph, dark)
    for sgn in (-1, 1):
        obox('jamb', DOOR_ACROSS * (pw + 0.045) * sgn, DOOR_OUT * (gw * 0.52),
             DOOR_ACROSS * 0.045, UPV * (ph + 0.03), stone2)
    obox('lintel', UPV * (ph + 0.03), DOOR_OUT * (gw * 0.52),
         DOOR_ACROSS * (pw + 0.10), UPV * 0.035, stone2)
    # the murder hole -- a slot cut in the soffit of the passage, right where
    # anyone stopped by the grille below would be standing
    obox('murderhole', UPV * (ph - 0.03), DOOR_OUT * 0.09, DOOR_ACROSS * 0.10,
         UPV * 0.02, dark)

    # the grooves the portcullis rides in, either side of the passage
    for sgn in (-1, 1):
        obox('groove', DOOR_ACROSS * (pw + 0.01) * sgn, DOOR_OUT * (gw * 0.5),
             DOOR_ACROSS * 0.018, UPV * (ph * 0.5), iron)

    banner = Vector((0, ty, thz + 0.16))
    seg('pole', banner, banner + UPV * 0.62, 0.020, 0.020, wood)
    obox('flag', banner + UPV * 0.50 + DOOR_OUT * 0.12, DOOR_OUT * 0.14,
         Vector((0, 0.006, 0)), UPV * 0.11, cloth)
    obox('finial', banner + UPV * 0.63, DOOR_OUT * 0.02, DOOR_ACROSS * 0.02,
         UPV * 0.03, gold)

    apex = thz + 0.16 + 0.63
    return {'apex': apex, 'wallTop': ghz, 'bw': gw, 'bd': sy,
            'gate': (0.0, 0.0, 0.0), 'pw': pw, 'ph': ph, 'gw': gw}


def _crenels(cx, cy, r, z, m):
    """Battlements on a round tower top."""
    n = 8
    for i in range(n):
        a = i * 2 * math.pi / n
        if i % 2:
            continue
        p = Vector((cx + math.cos(a) * r * 0.86, cy + math.sin(a) * r * 0.86, z))
        o = box('crenel', 0, 0, 0, 0.16, 0.16, 0.16, m)
        o.location = (p.x, p.y, z)
        o.rotation_euler = Euler((0, 0, a))


def _crenels_rect(cx, cy, sx, sy, z, m):
    n = max(3, int(round(sx * 3.2)))
    for i in range(n):
        t = -0.5 + (i + 0.5) / n
        box('gcrenel', cx + t * sx, cy - sy * 0.5, z, z + 0.15, sx / n * 0.55, 0.09, m)
        box('gcrenel', cx + t * sx, cy + sy * 0.5, z, z + 0.15, sx / n * 0.55, 0.09, m)


def _slit(p, m):
    """A vertical arrow loop -- a hairline of dark against the stone."""
    obox('slit', p, DOOR_ACROSS * 0.10, DOOR_OUT * 0.014, UPV * 0.16, m)


def bb_portcullis(s, geo, t):
    """The grille winched up to let a garrison out, and dropped again.

    Held down at both ends of the loop -- a portcullis that is never fully
    shut reads as a broken fence, not as the building's one working part.
    """
    ph, pw, gw = geo['ph'], geo['pw'], geo['gw']
    iron = mat('bb_iron', (0.22, 0.20, 0.19), 0.55)
    u = 0.5 - 0.5 * math.cos(t * 2 * math.pi)      # 0 (down) .. 1 (up) .. 0
    lift = u * (ph * 0.62)
    bars = 5
    for i in range(bars):
        x = -pw * 0.8 + i * (pw * 1.6) / (bars - 1)
        seg('bar', Vector((x, gw * 0.5 + 0.01, lift)),
            Vector((x, gw * 0.5 + 0.01, lift + ph * 0.9)), 0.012, 0.012, iron)
    for k in range(3):
        z = lift + ph * (0.15 + k * 0.35)
        seg('cross', Vector((-pw * 0.8, gw * 0.5 + 0.01, z)),
            Vector((pw * 0.8, gw * 0.5 + 0.01, z)), 0.010, 0.010, iron)
    for x in (-pw * 0.85, pw * 0.85):              # the spiked foot, always low
        seg('spike', Vector((x, gw * 0.5 + 0.01, lift)),
            Vector((x, gw * 0.5 + 0.01, lift - 0.05)), 0.010, 0.006, iron)
