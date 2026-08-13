import math
from mathutils import Vector
from .primitives import box, cyl, gable
from .materials import EXTRA, MAT_COLOR, ROOF_COLOR, mat, tex_mat
from .figures import place_figure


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


