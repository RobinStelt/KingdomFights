import math
from mathutils import Vector
from .primitives import DOOR_ACROSS, DOOR_OUT, FWD, SIDE, UPV, _doorway, box, cyl, gable, obox, seg


# ---------------------------------------------------------------------------
# epoch 0 -- the three working huts
#
# These were open lean-tos, and an open lean-to has no door: what this camera
# looks at is its closed back, so beside the town centre and the storehouse
# they read as a heap of poles rather than as a building. They are now one-room
# huts of the same family as the roundhouse -- hazel wattle, daub, thatch --
# with the doorway cut into the +X gable end, which is one of the two walls
# the camera sees, and the work that names each of them laid out in the yard
# in front of it.
#
# The yard always lies toward FWD, i.e. toward the camera. That is not a taste
# decision: the animated layers are composited over the finished body with no
# depth buffer, so a worker who strayed behind the hut would still be painted
# over its roof. Keeping every moving figure in front of the building is what
# makes that overdraw come out right.
# ---------------------------------------------------------------------------
def _workhut(spec, post, daub, wattle, thatch, dark, wall=0.80, ridge=0.40,
             hw=0.115, hh=0.22):
    """One room under a thatched gable, with a doorway the camera sees into.

    Returns the point on the ground in the middle of the threshold.
    """
    w, d = float(spec['w']), float(spec['h'])
    cx, cy = -w * 0.13, d * 0.10
    sx, sy = w * 0.42, d * 0.45
    box('walls', cx, cy, 0.0, wall, sx, sy, daub)
    for k in range(3):                        # coursed hazel showing through
        z = 0.16 + k * (wall - 0.32) / 2.0
        box('weave', cx, cy, z - 0.011, z + 0.011, sx * 1.008, sy * 1.008, wattle)
    for ox in (-1, 1):                        # corner posts, only just proud:
        for oy in (-1, 1):                    # standing far off the wall they
            cyl('cornerpost', cx + ox * sx * 0.5, cy + oy * sy * 0.5,
                0.0, wall + 0.04, 0.036, post, seg=6)   # read as ladders
    # The eaves oversail, but far less over the gable ends than along the
    # sides: at thirty degrees of elevation a deep overhang on this wall hides
    # the top of the very doorway it is there to shelter.
    gable('roof', cx, cy, wall, wall, sx * 1.16, sy * 1.32, ridge, thatch)
    seg('ridgepole', Vector((cx, cy - sy * 0.68, wall + ridge + 0.01)),
        Vector((cx, cy + sy * 0.68, wall + ridge + 0.01)), 0.028, 0.028, post)
    for s_ in (-1, 1):                        # spars holding the thatch down
        for k in range(3):
            y = cy + (-0.28 + k * 0.28) * sy
            seg('spar', Vector((cx + sx * 0.56 * s_, y, wall - 0.02)),
                Vector((cx, y, wall + ridge)), 0.015, 0.015, post)
    door = Vector((cx + sx * 0.5, cy, 0.0))
    # No stone step: _doorway's sill is a slab a third of a tile deep, which
    # from up here reads as a loading ramp. A doorway this low gets a threshold
    # beam instead, which is what you actually step over.
    _doorway(door + UPV * hh, DOOR_OUT, DOOR_ACROSS, hw, hh, post, dark)
    obox('threshold', door + DOOR_OUT * 0.02 + UPV * 0.022,
         DOOR_ACROSS * (hw + 0.03), DOOR_OUT * 0.045, UPV * 0.022, post)
    return door


def _forkpost(p, h, m):
    """A post with a fork at the top -- what a bar is laid into."""
    seg('post', p, p + UPV * h, 0.030, 0.030, m)
    for s_ in (-1, 1):
        seg('fork', p + UPV * (h - 0.10),
            p + UPV * (h + 0.06) + SIDE * (0.05 * s_), 0.015, 0.015, m)


def _dryrack(centre, half, h, m):
    """Two forked posts and a bar between them, laid across the view.

    Kept deliberately low. A rack tall enough to walk under stands, on screen,
    straight across the doorway behind it, and that doorway is the one thing
    these three buildings were rebuilt to show.
    """
    for s_ in (-1, 1):
        _forkpost(centre + SIDE * (half * s_), h, m)
    seg('bar', centre + SIDE * half + UPV * h, centre - SIDE * half + UPV * h,
        0.020, 0.020, m)
    return centre + UPV * h


def _hurdle(p0, p1, h, m_post, m_rod, posts=4, rows=4):
    """A woven hazel hurdle between two points -- pen, fold, field edge."""
    d = p1 - p0
    for i in range(posts + 1):
        p = p0 + d * (i / float(posts))
        seg('hurdlepost', p, p + UPV * h, 0.022, 0.022, m_post)
    n = Vector((-d.y, d.x, 0.0))
    n = n.normalized() * 0.020 if n.length > 1e-6 else Vector((0.02, 0.0, 0.0))
    for k in range(rows):
        z = h * (k + 0.5) / rows
        o = 1 if k % 2 else -1
        seg('hurdlerod', p0 + UPV * z + n * o, p1 + UPV * z + n * o,
            0.016, 0.013, m_rod)


def _trestle_table(c, half, top, m, cross=0.20):
    """A board on two trestles: the only furniture a market square owned."""
    for s_ in (-1, 1):
        t = c + SIDE * (half * 0.72 * s_)
        for k in (-1, 1):
            seg('trestleleg', t + FWD * (cross * k) + SIDE * (0.05 * k),
                t - FWD * (cross * k * 0.15) + UPV * top, 0.020, 0.020, m)
        seg('trestlebar', t + FWD * (cross * 0.5) + UPV * (top - 0.02),
            t - FWD * (cross * 0.5) + UPV * (top - 0.02), 0.018, 0.018, m)
    obox('board', c + UPV * (top + 0.016), SIDE * half, FWD * cross,
         UPV * 0.016, m)
    return c + UPV * (top + 0.032)


def _awning(c, half, cross, z0, m_pole, m_cloth):
    """Four poles and a cloth sloped toward the front, over a stall."""
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            p = c + SIDE * (half * sx_) + FWD * (cross * sy_)
            seg('awnpole', p, p + UPV * (z0 + (0.12 if sy_ < 0 else 0.0)),
                0.020, 0.020, m_pole)
    back = c - FWD * cross + UPV * (z0 + 0.12)
    front = c + FWD * cross + UPV * z0
    n = (front - back).normalized()
    obox('awning', (back + front) * 0.5 + UPV * 0.012, SIDE * (half + 0.06),
         n * ((front - back).length * 0.5 + 0.06), UPV * 0.010, m_cloth)
    obox('valance', front - UPV * 0.055, SIDE * (half + 0.06), FWD * 0.008,
         UPV * 0.055, m_cloth)
    return front


def _wheat(p, standing, ear_m, straw_m, h=0.52):
    """One tuft of emmer. Standing: three stalks, each carrying an ear, with
    awns over them. Reaped: the same straw with the head taken off it, because
    the ears were cut and the straw left where it stood."""
    tops = []
    for k in range(3):
        a = 2.1 * k + (p.x + p.y) * 3.0
        lean = Vector((math.cos(a) * 0.035, math.sin(a) * 0.035, 0.0))
        top = p + lean + UPV * (h * (0.84 + 0.10 * (k % 2)))
        seg('stalk', p, top, 0.008, 0.007, straw_m)
        tops.append((top, lean))
    if not standing:
        return
    for top, lean in tops:
        obox('ear', top + UPV * 0.055, Vector((0.018, 0.0, 0.0)),
             Vector((0.0, 0.018, 0.0)), UPV * 0.055, ear_m)
    top, lean = tops[0]
    for j in range(3):                    # the awns, which catch the light
        seg('awn', top + UPV * 0.10,
            top + UPV * 0.21 + lean * (2.2 * (j - 1)), 0.005, 0.004, ear_m)


def _shovel(grip, fw, m_haft, m_blade, L=0.46):
    """A long-handled spade, held at the top of the haft."""
    d = Vector((fw.x, fw.y, -0.55)).normalized()
    tip = grip + d * L
    seg('haft', grip - d * 0.10, tip - d * 0.09, 0.016, 0.014, m_haft)
    side = Vector((-d.y, d.x, 0.0)).normalized()
    obox('blade', tip, d * 0.085, side * 0.075, UPV * 0.010, m_blade)
    return tip


