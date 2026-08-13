import bpy
import math
from mathutils import Vector
from .primitives import SIDE, UPV, _doorway, box, cyl, dome, gable, seg
from .materials import mat, tex_mat
from .figures import TILE_M, _grip, place_figure
from .farmcraft import _hurdle


# ---------------------------------------------------------------------------
# the sheepfarm
# ---------------------------------------------------------------------------
def _place_beast(name, pose, fw, pos):
    """Drop one animal into a building scene, at the right size.

    Mirrors place_figure(): blender_beasts builds at human/animal scale in
    metres, buildings are in tile units, and blender_beasts imports this
    module too -- so the import stays lazy, inside the function.
    """
    import blender_beasts as bb2
    before = set(bpy.data.objects)
    bb2.build_beast(name, pose, fw)
    k = 1.0 / TILE_M
    for o in bpy.data.objects:
        if o in before or o.type != 'MESH':
            continue
        o.scale = (k, k, k)
        o.location = (pos[0], pos[1], pos[2])


def build_sheepfarm(spec):
    """A hurdled fold with a shepherd's hut watching over it.

    Two things from actually reading about sheepfolds changed the model.
    First, a medieval fold was not a fixed pen but portable wattle hurdles --
    hazel or willow rods woven on driven stakes, carried in a bundle and set
    up wherever the flock was to manure that day's strip of ground before it
    went under the plough -- which is why the fence here is `_hurdle()`
    panels rather than a built wall, the same helper the grain field already
    uses to keep stock off the standing corn. Second, surviving shepherd's
    huts describe a stove in one corner and a window in each side wall so
    the shepherd could watch the flock without stepping out -- so the hut
    gets a real window on the face that looks over the pen, not a blank
    timber box with a door stamped on it.

    The flock itself is not modelled here at all: it belongs entirely to the
    animated `flock` layer, per the layer-separation rule (a still sheep
    baked into the body would double up under the animated ones or drift out
    of register with them).
    """
    grass = tex_mat('sf_grass', 'sooty', (0.32, 0.40, 0.20))
    post = tex_mat('sf_post', 'darkwood', (0.30, 0.24, 0.15))
    rod = tex_mat('sf_rod', 'timber', (0.52, 0.42, 0.24))
    thatch = tex_mat('sf_thatch', 'thatch', (0.50, 0.40, 0.19))
    plank = tex_mat('sf_plank', 'timber', (0.42, 0.31, 0.18))
    trim = tex_mat('sf_trim', 'darkwood', (0.30, 0.22, 0.14))
    dark = mat('sf_dark', (0.08, 0.07, 0.06), 0.95)
    # 'thatch' gives a fibrous banded bump instead of 'plaster's smooth
    # masonry-like one -- raw fleece has to read as wool, not as a stone by
    # the door, and the first pass came out as exactly that.
    wool = tex_mat('sf_wool', 'thatch', (0.74, 0.66, 0.46))
    bast = tex_mat('sf_bast', 'thatch', (0.70, 0.62, 0.40))

    w, d = float(spec['w']), float(spec['h'])
    box('field', 0, 0, -0.01, 0.01, w * 0.98, d * 0.98, grass)

    # --- the fold: hurdles around the pen, a gap left at the front for the
    # shepherd to work through, the way a hurdle line is actually opened -----
    sx, sy = w * 0.84, d * 0.84
    nw = Vector((-sx * 0.5, sy * 0.5, 0.0))
    ne = Vector((sx * 0.5, sy * 0.5, 0.0))
    se = Vector((sx * 0.5, -sy * 0.5, 0.0))
    sw = Vector((-sx * 0.5, -sy * 0.5, 0.0))
    H = 0.34
    gate_x = sx * 0.08
    gateL = Vector((gate_x - sx * 0.20, -sy * 0.5, 0.0))
    gateR = Vector((gate_x + sx * 0.20, -sy * 0.5, 0.0))
    _hurdle(nw, ne, H, post, rod, posts=5, rows=3)          # back
    _hurdle(ne, se, H, post, rod, posts=4, rows=3)          # +X side, camera-visible
    _hurdle(sw, nw, H, post, rod, posts=4, rows=3)          # -X side
    _hurdle(sw, gateL, H, post, rod, posts=2, rows=3)       # front, left of the gate
    _hurdle(gateR, se, H, post, rod, posts=2, rows=3)       # front, right of the gate

    # --- the shepherd's hut, tucked in the back corner, clear of the pen ----
    hx, hy = -sx * 0.28, sy * 0.24
    hsx, hsy, hw_ = 0.58, 0.50, 0.46
    # Walled on all four sides, unlike the grain field's open-post shelter --
    # a shepherd's hut had to be closed up, with a stove inside and a window
    # in each side wall to watch the flock without stepping out into the cold.
    for ox in (-1, 1):
        for oy in (-1, 1):
            seg('hutpost', Vector((hx + ox * hsx * 0.5, hy + oy * hsy * 0.5, 0.0)),
                Vector((hx + ox * hsx * 0.5, hy + oy * hsy * 0.5, hw_)), 0.028, 0.028, post)
    box('hutback', hx, hy + hsy * 0.5, 0.0, hw_, hsx * 1.02, 0.05, plank)
    box('hutside', hx - hsx * 0.5, hy, 0.0, hw_, 0.05, hsy * 1.02, plank)
    box('hutfront', hx, hy - hsy * 0.5, 0.0, hw_, hsx * 1.02, 0.05, plank)
    box('hutside2', hx + hsx * 0.5, hy, 0.0, hw_, 0.05, hsy * 1.02, plank)
    gable('hutroof', hx, hy, hw_, hw_, hsx * 1.26, hsy * 1.30, 0.20, thatch)
    # the window that lets the shepherd watch the flock without stepping out,
    # on the wall facing the pen (the +X face, which the camera also sees)
    _doorway(Vector((hx + hsx * 0.5, hy, hw_ * 0.56)), Vector((1, 0, 0)),
             Vector((0, 1, 0)), 0.14, 0.14, trim, dark)
    # the doorway, on the -Y face toward the gate
    _doorway(Vector((hx, hy - hsy * 0.5, hw_ * 0.42)), Vector((0, -1, 0)),
             Vector((1, 0, 0)), 0.16, 0.30, trim, dark, step=post)

    # --- clutter: a woolsack and a basket of fleeces against the hut's +X
    # wall -- the camera-visible face, not the -X one hidden behind the hut
    # -- a trough along the fence clear of the gate where the shepherd works
    sackx, sacky = hx + hsx * 0.5 + 0.15, hy - hsy * 0.32
    cyl('woolsack', sackx, sacky, 0.0, 0.24, 0.13, wool, seg=10, r_top=0.08)
    box('sacktie', sackx, sacky, 0.22, 0.26, 0.09, 0.09, trim)
    b = Vector((hx + hsx * 0.5 + 0.13, hy - hsy * 0.60, 0.0))
    cyl('woolbasket', b.x, b.y, 0.0, 0.15, 0.11, bast, seg=8, r_top=0.09)
    dome('fleece', b.x, b.y, 0.13, 0.10, wool, seg=8, rings=3)
    # the trough: a hollow basin, not a flat board -- raised side and end
    # walls around a sunken, darker floor so it actually reads as holding
    # something rather than as a stack of planks
    tx, ty = sx * 0.5 - 0.32, -sy * 0.08
    tw, td, th = 0.44, 0.18, 0.15
    box('troughbase', tx, ty, 0.0, 0.03, tw, td, plank)
    for side in (-1, 1):
        box('troughwall', tx, ty + side * (td * 0.5 - 0.015), 0.0, th, tw, 0.03, plank)
    for end in (-1, 1):
        box('troughend', tx + end * (tw * 0.5 - 0.02), ty, 0.0, th, 0.04, td, plank)
    box('troughinner', tx, ty, 0.03, 0.11, tw * 0.84, td * 0.62, dark)

    apex = hw_ + 0.20
    return {'apex': apex, 'wallTop': hw_, 'bw': sx, 'bd': sy,
            'work': (gate_x, -sy * 0.5 + 0.30, 0.0),
            # spread across the whole meadow, one to each open quarter, rather
            # than bunched together by the hut -- a fold this size would never
            # have its flock standing on top of itself
            'flock': [((-sx * 0.30, -sy * 0.28, 0.0), Vector((0.65, 0.30, 0.0)).normalized(), 0.00),
                      ((sx * 0.28, -sy * 0.34, 0.0), Vector((-0.30, -1.0, 0.0)).normalized(), 0.34),
                      ((sx * 0.06, sy * 0.32, 0.0), Vector((0.90, -0.20, 0.0)).normalized(), 0.67)],
            # out in the open pasture, upper-right quadrant -- clear of the
            # hut (the west-fence spot tried before this one still put him
            # against the hut wall), the gate, the trough and every flock
            # position, so he reads as resting in the field, not by a wall
            'sleeper': (sx * 0.22, sy * 0.22, 0.0)}


# Undyed medieval fleece was rarely a uniform white -- it ran from cream
# through grey to a dark moorit brown -- so the flock is tinted that way
# instead of stamped out from one colour. `beast_pose(GRAZE)` (in
# blender_beasts.py) already supplies the full head-down/sway/tail/ear
# grazing cycle; this layer just calls it three times, out of step, with
# three different fleece tints.
SHEEP_TINTS = [(0.80, 0.76, 0.66), (0.56, 0.51, 0.42), (0.34, 0.26, 0.18)]


def sf_flock(spec, geo, t):
    """Two or three sheep grazing in the fold, never quite in step."""
    import blender_beasts as bb2
    sp = bb2.SPECIES['sheep']
    saved_coat = sp['coat']
    try:
        for i, (pos, fw, offset) in enumerate(geo['flock']):
            sp['coat'] = SHEEP_TINTS[i % len(SHEEP_TINTS)]
            pose = bb2.beast_pose(bb2.GRAZE)((t + offset) % 1.0)
            _place_beast('sheep', pose, fw, pos)
    finally:
        sp['coat'] = saved_coat


# The shepherd stoops to the gate hurdle to look a ewe over, then straightens
# -- a real check with a beginning and an end, not an idle sway. Poses
# reuse the same vocabulary gf_reaper's REAP_T does (lean/knee/freehand).
SHEP_T = {
    'lean':     [(0.00, 6.0), (0.18, 8.0), (0.40, 34.0), (0.62, 34.0),
                 (0.82, 14.0), (1.00, 6.0)],
    'knee':     [(0.00, 0.0), (0.18, 0.02), (0.40, 0.34), (0.62, 0.34),
                 (0.82, 0.10), (1.00, 0.0)],
    'freehand': [(0.00, 0.10), (0.40, 0.32), (0.62, 0.32), (1.00, 0.10)],
    # gf/gz are the crook hand's grip point, and have to move on the same
    # phase as lean/knee -- a single fixed keyframe here (the first pass)
    # meant the grip never moved, so the crook stayed nailed in place while
    # the body stooped and rose around it.
    'gf': [(0.00, 0.16), (0.40, 0.24), (0.62, 0.24), (1.00, 0.16)],
    'gz': [(0.00, 1.02), (0.40, 0.60), (0.62, 0.60), (1.00, 1.02)],
}


def sf_shepherd(spec, geo, t):
    """One look at the flock: stoop at the gate, check a ewe, straighten."""
    import blender_villager as bv
    haft = tex_mat('sf_haft', 'darkwood', (0.32, 0.24, 0.15))
    # worn horn, not iron -- a grey hook against a grey figure vanished in
    # the first preview, so the crook's head is pale wood/horn instead
    horn = mat('sf_horn', (0.68, 0.60, 0.44), 0.45)

    p = Vector(geo['work'])
    fw = SIDE                             # profile to the camera, like the reaper
    pose = {k: bv._key(t, v) for k, v in SHEP_T.items()}
    place_figure(pose, (p.x, p.y, 0.0), fw, age=3, tool=None, hands=1)

    # the crook, gripped in the shepherd's tool hand exactly the way
    # gf_reaper's sickle is -- the 'freehand' is busy on the ewe, so the
    # other hand carries the crook. Two more mistakes on top of the fixed
    # grip above: planting the foot on the ground (base.z forced to 0) threw
    # away the grip's own height, so the shaft's length was whatever was
    # left over above a fixed 0.62-unit top -- taller than the whole
    # figure (~0.61 units at this scale) and, at a flat 0.020 radius,
    # thick enough to read as a fence rail. Handheld like the sickle, short
    # on both sides of the grip, is both correctly sized and correctly
    # anchored to the moving hand.
    g = _grip(pose, p, fw)
    base = g - UPV * 0.20
    top = g + UPV * 0.14
    seg('crookshaft', base, top, 0.010, 0.010, haft)
    # the curled hook, swung out along SIDE (across the screen) rather than
    # FWD (nearly into it) -- curled the other way, the whole hook foreshortened
    # to a cap on the shaft's end and never read at all
    for k in range(5):
        a0, a1 = math.pi * k / 5.0, math.pi * (k + 1) / 5.0
        c0 = top + SIDE * (math.sin(a0) * 0.075) + UPV * (math.cos(a0) * 0.075 - 0.075)
        c1 = top + SIDE * (math.sin(a1) * 0.075) + UPV * (math.cos(a1) * 0.075 - 0.075)
        seg('crookhook', c0, c1, 0.009, 0.007, horn)


def sf_sleeper(spec, geo, t):
    """A second shepherd, dozing on the grass -- not every hand on a flock is
    tending it at once. Reuses blender_villager's own 'IDLE' table (seated,
    knees up, breathing) rather than inventing a lying-down pose the rig was
    never built for; that table already carries its own slow breathing sway
    in 'lean', so it is worth the second animated layer rather than a
    one-frame statue in the body.
    """
    import blender_villager as bv
    p = Vector(geo['sleeper'])
    fw = Vector((-1.0, 0.35, 0.0)).normalized()
    pose = {k: bv._key(t, v) for k, v in bv.IDLE.items()}
    # hands=1 sends one arm to the tool-grip point -- fine for gf_reaper's
    # sickle, but with no tool and IDLE's sit=1.0 not lowering that grip (its
    # z stays at the DEFAULTS standing height), it reads as a raised, alert
    # arm instead of a sleeping one. hands=0 leaves both arms free to swing
    # naturally at rest.
    place_figure(pose, (p.x, p.y, 0.0), fw, age=4, tool=None, hands=0)


