import math
from mathutils import Vector, Euler
from .primitives import FWD, SIDE, UPV, ball, box, cyl, dome, gable, obox, pyramid, seg
from .materials import ROOF_COLOR, mat, tex_mat
from .clutter import C_crates
from .figures import place_figure


# ---------------------------------------------------------------------------
# hand-built batch 1 -- town centre, smithy, church
#
# See .claude/skills/building-pass/SKILL.md for the procedure. Each of these
# earns a builder of its own because the generic LOOK shapes cannot give their
# moving parts anchor points, and because each has one feature that decides
# whether a player recognises it at a glance.
# ---------------------------------------------------------------------------
def build_towncenter(spec):
    """A market house: open arcade below, jettied hall above.

    This is what the civic centre of a market town actually looked like -- the
    ground floor left open on massive timber posts so trading could happen
    under cover, and the meeting room above oversailing it on three sides. A
    stone box with a banner says nothing; an arcade you can see daylight
    through says market, court and town hall at once.
    """
    stone = tex_mat('tc_stone', 'stone', (0.62, 0.59, 0.52))
    oak = tex_mat('tc_oak', 'darkwood', (0.30, 0.22, 0.15))
    plaster = tex_mat('tc_plaster', 'plaster', (0.86, 0.83, 0.74))
    tiles = tex_mat('tc_tile', 'tile', ROOF_COLOR['tile'])
    dark = mat('tc_dark', (0.09, 0.07, 0.06), 0.95)

    w, d = float(spec['w']), float(spec['h'])
    sx, sy = w * 0.62, d * 0.62
    z_arc, z_up = 0.60, 1.55
    jut = 0.10                                     # the jetty, oversailing

    box('plinth', 0, 0, -0.02, 0.10, sx * 1.14, sy * 1.14, stone)
    for k in range(3):                             # steps up to the arcade
        box('step', sx * 0.60, -sy * 0.30, 0.02 + k * 0.035, 0.06 + k * 0.035,
            0.22 - k * 0.05, sy * 0.44, stone)
    # sixteen posts, and the daylight between them is the whole point
    for i in range(4):
        for j in range(4):
            if 0 < i < 3 and 0 < j < 3:
                continue                           # the middle is open floor
            box('post', -sx / 2 + i * sx / 3, -sy / 2 + j * sy / 3, 0.10, z_arc,
                0.07, 0.07, oak)
    box('bressumer', 0, 0, z_arc, z_arc + 0.09, sx * 1.02, sy * 1.02, oak)

    # the jettied upper storey: frame, then panels, then braces over them
    box('hall', 0, 0, z_arc + 0.06, z_up, sx + jut, sy + jut, plaster)
    for f in (-1, 1):
        for k in range(5):
            t = -0.4 + k * 0.2
            box('stud', (sx + jut) * 0.5 * f, t * sy, z_arc + 0.08, z_up,
                0.035, 0.035, oak)
            box('stud2', t * sx, (sy + jut) * 0.5 * f, z_arc + 0.08, z_up,
                0.035, 0.035, oak)
        box('rail', 0, (sy + jut) * 0.5 * f, z_up - 0.10, z_up - 0.05,
            sx + jut, 0.04, oak)
        box('rail2', (sx + jut) * 0.5 * f, 0, z_up - 0.10, z_up - 0.05,
            0.04, sy + jut, oak)
        for k in range(4):                         # mullioned windows
            t = -0.33 + k * 0.22
            box('win', t * sx, (sy + jut) * 0.5 * f + 0.01 * f, z_arc + 0.35, z_up - 0.20,
                0.13, 0.03, dark)
            box('win2', (sx + jut) * 0.5 * f + 0.01 * f, t * sy, z_arc + 0.35, z_up - 0.20,
                0.03, 0.13, dark)

    gable('roof', 0, 0, z_up, z_up, (sx + jut) * 1.14, (sy + jut) * 1.14,
          0.26 * min(w, d), tiles)
    apex = z_up + 0.26 * min(w, d)
    # the bell turret on the ridge -- and the bell is the moving part
    box('turret', 0, 0, apex - 0.04, apex + 0.30, 0.26, 0.26, oak)
    pyramid('turretcap', 0, 0, apex + 0.30, apex + 0.56, 0.34, 0.34, tiles)

    # --- the clerk's table, at the foot of the steps ------------------------
    # The public business of a market town was judicial: tolls taken, fines
    # entered, pleas heard. Its record was a court roll -- parchment membranes
    # stitched head to head and wound up -- and not a book, which only takes
    # over in the sixteenth century. So what lies on this table is a roll with
    # one end still coiled, a couple of loose membranes and an inkhorn, and
    # the table stands outside on the ground rather than under the arcade,
    # where the half-tile of headroom would have buried it in shadow.
    parch = mat('tc_parch', (0.90, 0.86, 0.74), 0.8)
    parch2 = mat('tc_parch2', (0.80, 0.75, 0.62), 0.8)
    horn = mat('tc_horn', (0.20, 0.16, 0.12), 0.6)
    wax = mat('tc_wax', (0.55, 0.17, 0.14), 0.5)
    tbl = FWD * (w * 0.56) + SIDE * (d * 0.05)
    ttop = 0.27
    for s_ in (-1, 1):                             # a board on two trestles
        c = tbl + SIDE * (0.34 * s_)
        for k in (-1, 1):
            seg('trestle', c + FWD * (0.14 * k),
                c - FWD * (0.14 * k) + UPV * ttop, 0.022, 0.022, oak)
        seg('trestletop', c + FWD * 0.09 + UPV * ttop,
            c - FWD * 0.09 + UPV * ttop, 0.020, 0.020, oak)
    obox('tabletop', tbl + UPV * (ttop + 0.016), SIDE * 0.46, FWD * 0.19,
         UPV * 0.016, oak)

    # He stands square to nothing in particular: turned a third off the line
    # of sight, so that from behind him the writing arm swings clear of his
    # own back instead of disappearing into it. Everything he touches is set
    # out along that line, because the rig can drive a hand forward and up and
    # not one millimetre sideways.
    look = -(FWD * 0.87 + SIDE * 0.50).normalized()
    page = tbl - SIDE * 0.06
    clerk = page - look * 0.21
    obox('roll', page + UPV * (ttop + 0.036), SIDE * 0.155, FWD * 0.125,
         UPV * 0.004, parch)
    o = cyl('rolled', 0, 0, -0.145, 0.145, 0.034, parch2, seg=9)
    o.rotation_euler = UPV.rotation_difference(SIDE).to_euler()
    o.location = (page.x - FWD.x * 0.16, page.y - FWD.y * 0.16, ttop + 0.066)
    ink = tbl - SIDE * 0.10 + FWD * 0.115           # where the dip lands
    cyl('inkstand', ink.x, ink.y, ttop + 0.03, ttop + 0.050, 0.050, oak, seg=8)
    cyl('inkhorn', ink.x, ink.y, ttop + 0.040, ttop + 0.110, 0.029, horn,
        seg=8, r_top=0.021)
    for k in range(3):                             # engrossed membranes, and a
        obox('membrane', tbl + SIDE * (0.31 + k * 0.010) - FWD * 0.02
             + UPV * (ttop + 0.036 + k * 0.006), SIDE * 0.10, FWD * 0.12,
             UPV * 0.003, parch2)                  # stone to hold them flat
    ball('weight', tbl + SIDE * 0.30 - FWD * 0.09 + UPV * (ttop + 0.072),
         0.042, 0.042, 0.028, stone, FWD, SIDE)
    obox('seal', tbl - SIDE * 0.30 + FWD * 0.08 + UPV * (ttop + 0.043),
         SIDE * 0.028, FWD * 0.028, UPV * 0.013, wax)
    for k in range(4):                             # tally sticks in a bundle
        obox('tally', tbl - SIDE * (0.42 - k * 0.017) - FWD * 0.06
             + UPV * (ttop + 0.036), SIDE * 0.011, FWD * 0.105, UPV * 0.009,
             oak)
    chest = tbl + SIDE * 0.74 - FWD * 0.05
    box('chest', chest.x, chest.y, 0.0, 0.28, 0.40, 0.28, oak)
    box('chestlid', chest.x, chest.y, 0.27, 0.31, 0.43, 0.31, dark)

    C_crates(spec)
    return {'apex': apex + 0.56, 'wallTop': z_up, 'bw': sx, 'bd': sy,
            'bell': (0.0, 0.0, apex + 0.16), 'arcade': z_arc,
            'clerk': (clerk.x, clerk.y, 0.0),
            'look': (look.x, look.y, 0.0), 'deskz': ttop}


def tc_bell(s, geo, t):
    """The bell swinging in the turret."""
    bx, by, bz = geo['bell']
    a = math.sin(t * 2 * math.pi) * 0.55
    brass = mat('tc_brass', (0.66, 0.52, 0.20), 0.35)
    piv = Vector((bx, by, bz + 0.10))
    d = Vector((math.sin(a) * 0.5, 0.0, -math.cos(a))).normalized()
    c = piv + d * 0.11
    o = dome('bell', 0, 0, 0, 1.0, brass, seg=10, rings=4)
    o.scale = (0.085, 0.085, 0.10)
    o.rotation_euler = Euler((0, -a, 0))
    o.location = (c.x, c.y, c.z)
    box('yoke', bx, by, bz + 0.10, bz + 0.13, 0.20, 0.05, mat('tc_yoke', (0.28, 0.20, 0.13), 0.9))


def tc_clerk(s, geo, t):
    """The clerk of the market, entering the day's tolls on the roll.

    He writes in three short lines and dips the quill once a loop. The hand
    can only be driven forward and back -- the rig gives a grip a reach and a
    height and no sideways at all -- but in this projection a stroke away from
    the body runs diagonally across the page, which is all the eye needs.
    """
    pos = geo['clerk']
    face = Vector(geo['look'])
    if t < 0.13:                                   # charging the quill
        u = t / 0.13
        d = math.sin(u * math.pi)
        pose = {'gf': 0.36 - 0.10 * d, 'gz': 0.92 - 0.15 * d,
                'haft': -20.0 - 30.0 * d, 'lean': 40.0 + 10.0 * d,
                'knee': 0.06, 'fa': -0.16, 'fb': 0.15,
                'ofx': 0.42, 'ofz': 0.82}
    elif t < 0.86:                                 # three lines down the page
        u = (t - 0.13) / 0.73
        k = (u * 3.0) % 1.0
        run = k / 0.80 if k < 0.80 else 1.0 - (k - 0.80) / 0.20
        pose = {'gf': 0.30 + 0.36 * run, 'gz': 0.87 - 0.04 * run,
                'haft': -22.0 - 8.0 * run, 'lean': 43.0 - 21.0 * run,
                'knee': 0.09 - 0.06 * run,
                'fa': -0.16, 'fb': 0.15, 'ofx': 0.42, 'ofz': 0.82}
    else:                                          # straighten up and read it
        u = (t - 0.86) / 0.14
        d = math.sin(u * math.pi)
        pose = {'gf': 0.34 + 0.10 * d, 'gz': 0.86 + 0.30 * d,
                'haft': -22.0 + 46.0 * d, 'lean': 43.0 - 38.0 * d,
                'knee': 0.04, 'fa': -0.16, 'fb': 0.15,
                'ofx': 0.42, 'ofz': 0.82}
    place_figure(pose, pos, face, age=4, tool='quill', hands=1)


