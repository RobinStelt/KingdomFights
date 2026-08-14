import math
import random
from mathutils import Euler, Vector
from .primitives import FWD, SIDE, UPV, box, cyl, mesh_from, obox, seg
from .materials import EXTRA, mat, tex_mat
from .figures import place_figure


# ---------------------------------------------------------------------------
# Research (2026 pass, rebuilt from scratch after the first attempt read as a
# shed with two mossy blobs beside it):
#
#  * A butt is NOT a dome. The parish records and the archaeology agree on a
#    wedge: "earth mounded to form a wedge-shaped structure approximately 6 to
#    10 feet high at the front face, tapering to blend into the ground behind"
#    (Grokipedia / en.wikipedia "Archery butt"). So the thing the shooter looks
#    at is a steep flat wall, and everything behind it is a ramp. That flat
#    wall is the whole reason a butt is legible at sprite size -- a dome has no
#    face to put a target on.
#  * Tudor churchwardens' accounts (loadesofhistory.substack.com, "Tudor
#    archery - from the records") itemise the build: faggots for the core,
#    *pales and rails* -- vertical stakes and horizontal bars -- as a grid to
#    hold it, turves clad over the shell, and "sand and clay" as the facing
#    layer of the front. Hence the timber revetment on the front face here, the
#    green turf on the sloping sides, and the clay-coloured face between them.
#    Three tones on one object is what makes it read; the old all-green mound
#    had one.
#  * They stood on common land and were fenced: "paling fences to protect butts
#    from grazing livestock ... panels that could be lifted during shooting".
#  * The mark was not concentric rings. The Luttrell Psalter (BL Add. 42130
#    f.147v, c.1325-35 -- the best surviving picture of a longbow butt) shows a
#    white circlet, "a plated garland at the height of a man's chest", pinned
#    to the middle of the butt, and the butt itself "pockmarked, cratered with
#    divots" where the arrows have struck. So: one big white ring, chest high,
#    on a dark face, plus a peppering of arrow scars. Maximum contrast from the
#    period source rather than a modern target face in pale pastels.
#  * Butts came in pairs and were shot both ways along a level lane. On three
#    tiles the lane is the long screen diagonal: butts at the far end, the
#    shooting line at the near end, and the worn ground between them is what
#    ties the two ends into one place.
#
# Layout is in a (u, v) frame: u runs along FWD (toward the camera, i.e. down
# the screen), v along SIDE (across the screen). The ground square is a diamond
# in this frame with corners at (+-2.12, 0) and (0, +-2.12), which is exactly
# why the lane can be long: it runs down the diamond's long screen diagonal.
# ---------------------------------------------------------------------------


def _p(u, v, z=0.0):
    return FWD * u + SIDE * v + UPV * z


# The butt's front face leans back this far from vertical -- see the long note
# in butt() for why 27 degrees and not 0.
TILT = math.radians(27)
UPF = UPV * math.cos(TILT) - FWD * math.sin(TILT)     # up the sloping face
NRM = FWD * math.cos(TILT) + UPV * math.sin(TILT)     # out of the sloping face


def _yawed(yaw):
    """The (forward, sideways) pair for a thing turned `yaw` off the view axis.

    Everything used to be built straight on the FWD/SIDE axes, which means every
    structure presented exactly one face to the camera and its two flanks went
    edge-on -- the butts came out looking like painted boards and the shelter
    like a wall with no way in. Turning each structure a few degrees is what
    gives it a second visible face, and a second face is what makes a thing look
    solid on an isometric projection.
    """
    c, s = math.cos(yaw), math.sin(yaw)
    return (Vector((FWD.x * c - FWD.y * s, FWD.x * s + FWD.y * c, 0.0)),
            Vector((SIDE.x * c - SIDE.y * s, SIDE.x * s + SIDE.y * c, 0.0)))


def _tilted(fwd):
    """Up-the-face and out-of-the-face for a face leaning back by TILT."""
    return (UPV * math.cos(TILT) - fwd * math.sin(TILT),
            fwd * math.cos(TILT) + UPV * math.sin(TILT))


def _disc2(name, centre, r, material, yaw=0.0, seg_=20):
    """A thin disc lying in the butt's sloping, yawed face."""
    o = cyl(name, 0, 0, -0.004, 0.004, r, material, seg=seg_)
    o.rotation_euler = Euler((0, math.radians(90) - TILT,
                              math.radians(-45) + yaw))
    o.location = (centre.x, centre.y, centre.z)
    return o


def _prism(name, c, hw, profile, material, fwd=FWD, side=SIDE):
    """A closed (f, z) profile in the fwd/UP plane, extruded +-hw along side.

    The butts are earthworks, so their cross-section is the thing that has to be
    right; giving it as a profile is far easier to reason about than stacking
    boxes and wedges, and it guarantees the front slope, the flat top and the
    back ramp are one watertight solid.
    """
    n = len(profile)
    v = []
    for s in (-1, 1):
        for pt in profile:
            f, z = pt[0], pt[1]
            w = hw * (pt[2] if len(pt) > 2 else 1.0)
            p = c + side * (s * w) + fwd * f + UPV * z
            v.append((p.x, p.y, p.z))
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return mesh_from(name, v, faces, material)


def _bowstave(name, foot, top, bulge, material):
    """A bow as a chain of short beams following an arc.

    A straight stick is a stick; the recognisable thing about a bow at 30 px is
    the curve, so the stave is bent in the SIDE/UP plane -- the screen plane --
    where the camera can actually see the bend.
    """
    n = 6
    pts = []
    for i in range(n + 1):
        t = i / float(n)
        p = foot.lerp(top, t) + bulge * math.sin(t * math.pi)
        pts.append(p)
    for i in range(n):
        seg(name, pts[i], pts[i + 1], 0.011, 0.016, material)
    return pts


def _arrow(name, tail, head, shaft, fletch, th=0.007):
    """Shaft plus a fletching stub -- the fletching is what says 'arrow'.

    A real 8 mm shaft is 0.003 tile units, a fifth of a pixel; anything meant to
    be seen has to be drawn several times life size, so `th` is deliberately a
    lie on the butts and honest in the sheaf where the shafts are bunched.
    """
    seg(name, tail, head, th, th, shaft)
    d = (head - tail).normalized()
    obox(name + 'fl', tail + d * 0.034,
         d * 0.038, SIDE * 0.005, UPV * (th * 3.4), fletch)


# ---------------------------------------------------------------------------
def build_archery(spec):
    """The Butts: a shooting lane, not a workshop.

    Read up the file header for the sources. In short -- wedge-shaped turfed
    mounds with a steep timber-revetted front face, a white garland pinned at
    chest height, a paling fence, a lean-to for the archers at the near end of
    the lane and the trampled ground between the two ends.
    """
    rng = random.Random(11)

    # The yard is laid out in (u, v) normalised to the three-tile plot it was
    # first drawn on, then scaled to whatever footprint the catalogue gives it.
    # Object sizes deliberately do NOT scale: a butt is 2 m tall and 3.8 m wide
    # whatever the plot, and the extra tiles turn into lane, which is the point
    # of making it four tiles -- on three the mounds hung over the edge of their
    # own ground and there was no room to stand behind the line.
    SC = max(float(spec['w']), float(spec['h'])) / 3.0

    def P(u, v, z=0.0):
        return _p(u * SC, v * SC, z)

    # The mounds are the brightest green in the picture and the common they
    # stand on is the darkest: the butt has to win the tonal fight against its
    # own background, which is the whole reason the first attempt failed.
    turf = tex_mat('ar_turf', 'fur', (0.34, 0.45, 0.19))
    turf2 = tex_mat('ar_turf2', 'fur', (0.31, 0.41, 0.17))
    grass = tex_mat('ar_grass', 'fur', (0.21, 0.28, 0.13))
    grass2 = tex_mat('ar_grass2', 'fur', (0.25, 0.32, 0.15))
    clay = tex_mat('ar_clay', 'sooty', (0.52, 0.41, 0.26))    # sand+clay facing
    lane = tex_mat('ar_lane', 'sooty', (0.46, 0.39, 0.28))    # trodden lighter
    # Anything thinner than about 10 cm gets a flat colour, not the timber
    # texture: the grain runs at a fixed world scale, so on a 7 cm stake it
    # bands into rungs and the corner pales read as little ladders. Caught in
    # the third preview -- same trap as wood grain on an arrow shaft.
    pale = mat('ar_pale', (0.21, 0.15, 0.09), 0.92)           # weathered dark
    beam = mat('ar_beam', (0.29, 0.20, 0.11), 0.90)
    baulk = tex_mat('ar_baulk', 'timber', (0.30, 0.21, 0.12))  # the big members
    plank = tex_mat('ar_plank', 'timber', (0.38, 0.27, 0.15))
    thatch = tex_mat('ar_thatch', 'thatch', (0.30, 0.23, 0.10))
    strawm = tex_mat('ar_straw', 'thatch', (0.72, 0.60, 0.28))
    ash = mat('ar_ash', (0.80, 0.72, 0.54), 0.8)              # arrow shafts
    shaft = mat('ar_shaft', (0.17, 0.12, 0.08), 0.9)          # dark, on the butt
    white = mat('ar_white', (0.93, 0.92, 0.87), 0.7)          # the garland
    dark = mat('ar_dark', (0.09, 0.08, 0.07), 0.95)
    horn = mat('ar_horn', (0.55, 0.44, 0.24), 0.6)

    # --- ground: a worn lane down the middle, rough grass at the edges -------
    # The old version laid a second flat tan slab over the apron and left it
    # empty. Instead the apron shows through as the trodden lane and everything
    # off the lane gets a darker green skirt, so the eye is told where the
    # shooting happens.
    # The worn lane, as four overlapping yawed patches rather than one slab. A
    # rectangle laid on the FWD/SIDE axes projects to a perfectly axis-aligned
    # rectangle on screen -- it came out looking like a pale panel pasted over
    # the yard instead of like ground people have walked on.
    for (lu, lv, lw, ld, la) in ((-1.15, 0.10, 0.42, 0.70, 0.10),
                                 (-0.35, 0.02, 0.46, 0.65, -0.14),
                                 (0.45, 0.06, 0.44, 0.62, 0.18),
                                 (1.15, 0.00, 0.50, 0.50, -0.08)):
        p = P(lu, lv)
        o = box('lane', 0, 0, 0.006, 0.016, lw * 2 * SC, ld * 2 * SC, lane)
        o.rotation_euler = Euler((0, 0, math.radians(45) + la))
        o.location = (p.x, p.y, 0.0)
    # Each patch gets its own yaw. Laid out on the FWD/SIDE frame they all came
    # out as identical screen-aligned diamonds and the common read as a tiled
    # floor; a few degrees of scatter each is enough to make it a field.
    for (gu, gv, gw, gd) in ((-1.50, -0.75, 0.42, 0.40), (-1.30, 0.95, 0.55, 0.50),
                             (-0.20, 1.30, 0.55, 0.65), (1.15, 1.10, 0.45, 0.42),
                             (1.60, -0.20, 0.48, 0.40), (0.35, -1.30, 0.55, 0.60),
                             (-0.60, -1.35, 0.50, 0.48), (-1.80, 0.20, 0.42, 0.38)):
        p = P(gu * 0.88, gv * 0.88)
        o = box('sward', 0, 0, 0.004, 0.013, gw * 1.7 * SC, gd * 1.7 * SC,
                grass2 if rng.random() < 0.5 else grass)
        o.rotation_euler = Euler((0, 0, rng.uniform(0, math.pi)))
        o.location = (p.x, p.y, 0.0)
    for _ in range(46):                       # tufts, to break the flat edges
        a = rng.uniform(0, math.tau)
        rr = 0.95 + rng.random() * 0.95
        u, v = math.cos(a) * rr, math.sin(a) * rr * 1.2
        if abs(u + v) > 1.98 or abs(v - u) > 1.98:
            continue
        cyl('tuft', 0, 0, 0.0, 0.04 + rng.random() * 0.07,
            0.05 + rng.random() * 0.06,
            grass if rng.random() < 0.6 else grass2,
            seg=5).location = P(u, v, 0.0)
    # the lane's edging pegs -- the eye follows the row from the shooting line
    # straight to the butts, which is what ties the two ends into one place
    for u in (0.75, 0.15, -0.45):
        for s in (-1, 1):
            p = P(u, s * 0.56)
            box('peg', p.x, p.y, 0.0, 0.13 + rng.random() * 0.04, 0.05, 0.05, pale)

    # --- the butts ----------------------------------------------------------
    # The front face leans back 27 degrees from vertical. Three reasons, and the
    # first two were only found by looking at the render:
    #  * Light. The scene's sun comes from azimuth 230 degrees. A wall whose
    #    normal is FWD -- straight at the camera -- gets N.L = 0.07, i.e. it is
    #    lit by nothing but the blue sky, and the target on it came out a cold
    #    grey. Tilting the face back 27 degrees swings the normal up into the
    #    sun for N.L = 0.35 while the camera still sees it almost square on
    #    (0.99 of full).
    #  * Projection. On this isometric axis a plane tilted back 27 degrees
    #    projects one unit of up-slope to almost exactly one unit of screen
    #    height, so the garland lands on the sprite as a true circle rather
    #    than a squashed ellipse.
    #  * It is what the thing was. A rammed-earth mound "6 to 10 feet high at
    #    the front face, tapering to blend into the ground behind" stands at its
    #    angle of repose, not plumb.
    def butt(u, v, hw, ht, dtop, dramp, skin, yaw):
        """`c` is the foot of the front face, in the middle of its width.

        `yaw` turns the butt off the view axis so the camera catches the turf
        flank as well as the face; square-on it was a flat board with a ring
        painted on it, which is what the user saw and said so.
        """
        c = P(u, v)
        F, S = _yawed(yaw)
        UPF, NRM = _tilted(F)
        L = ht / math.cos(TILT)                  # length up the sloping face
        setback = ht * math.tan(TILT)
        # profile: face foot -> face top -> back of the flat turf top -> the
        # ramp's foot. Flat-topped because the sources say so ("round
        # flat-topped and turf-covered target mounds") and because a horizontal
        # top is the one surface this camera sees in full -- a pure wedge hides
        # its own back slope behind its front face and renders as a billboard,
        # which is what the first preview showed.
        # The third number on each profile point is a width scale: the mound is
        # battered, narrowing as it goes back, because a prism with parallel
        # flanks and a flat top reads as a green-roofed hut rather than as
        # heaped earth. Only the front face stays full width, which is where the
        # target has to go.
        _prism('mound', c, hw, [(0.0, 0.0, 1.00), (-setback, ht, 0.98),
                                (-setback - dtop, ht, 0.80),
                                (-setback - dtop - dramp, 0.0, 0.70)], skin, F, S)

        obox('buttface', c + UPF * (L * 0.5) + NRM * 0.014,
             S * (hw * 0.98), UPF * (L * 0.5), NRM * 0.016, clay)
        # The pales and rails the accounts pay for, but only as a plinth and two
        # corner posts. A full grid across the face -- which is what the second
        # preview had -- turns the butt into a lattice fence: the timber wins
        # and the mound disappears. The revetment belongs where it does the
        # work, holding the foot of the face up.
        for lt in (0.07, 0.21):
            obox('rail', c + UPF * (L * lt) + NRM * 0.040,
                 S * (hw + 0.02), UPF * 0.030, NRM * 0.018, beam)
        for s in (-1, 1):
            obox('pale', c + UPF * (L * 0.5) + NRM * 0.030
                 + S * (s * (hw - 0.035)), S * 0.035,
                 UPF * (L * 0.5 - 0.01), NRM * 0.020, pale)
        # a turf roll along the top edge: "given a rounded roof, so that water
        # would run off and they would stay out in all weathers". Euler XYZ
        # (90, 0, 135) puts the roll's axis on SIDE -- (90, 0, 45) points it at
        # the camera, where a 1.1 m log reads as a green post standing on the
        # butt. Caught in the first preview.
        top = c + UPF * L
        o = cyl('cap', 0, 0, -(hw + 0.03), hw + 0.03, 0.055, skin, seg=8)
        o.rotation_euler = Euler((math.radians(90), 0, math.radians(135) + yaw))
        o.location = (top.x, top.y, top.z - 0.02)

        # the garland: one white ring at chest height, big enough to survive the
        # downscale, with the dark prick at its centre
        lg = 0.56
        g = c + UPF * (L * lg) + NRM * 0.030
        rg = min(hw * 0.62, L * 0.40)
        _disc2('garland', g, rg, white, yaw)
        _disc2('garlandin', g + NRM * 0.006, rg * 0.66, clay, yaw)
        _disc2('prick', g + NRM * 0.012, rg * 0.17, dark, yaw)

        # pockmarks -- the butt is chewed where the arrows have been pulled out
        for _ in range(11):
            du = rng.uniform(-hw * 0.9, hw * 0.9)
            dl = rng.uniform(0.08, 0.94)
            if abs(du) < rg * 1.2 and abs(dl - lg) * L < rg * 1.2:
                continue
            _disc2('divot', c + UPF * (L * dl) + NRM * 0.026 + S * du,
                   0.018 + rng.random() * 0.014, dark, yaw, seg_=6)

        # Arrows still standing in it, clustered on the mark: nothing says
        # "archery" faster than shafts sticking out of the target. They must NOT
        # protrude along the face normal, which is where they were in the third
        # preview -- that normal points almost exactly at the camera, projects
        # to nothing, and six arrows came out as six two-pixel specks. Splayed
        # sideways along the flight line instead, they read.
        for k in range(6):
            a2 = k * 1.05 + 0.4
            rr = rg * (0.5 + 0.8 * (k % 3) / 2.0)
            h = (c + S * (math.cos(a2) * rr)
                 + UPF * max(0.10, L * lg + math.sin(a2) * rr) + NRM * 0.022)
            # tails up and back toward the shooting line: a direction with real
            # screen extent. FWD*0.45 down against UPV*0.85 up still nets +0.51
            # of screen height per unit, so the shaft draws a diagonal stroke
            # instead of the flat scratch the fourth preview had.
            sp = -0.60 + 0.24 * k
            t = h + (FWD * 0.45 + SIDE * sp + UPV * 0.85).normalized() * 0.30
            _arrow('stuck', t, h, shaft, white, th=0.016)

        # paling fence flanking the butt, against the common's livestock
        for s in (-1, 1):
            for k in range(4):
                p = c + S * (s * (hw + 0.07)) - F * (k * 0.22)
                box('paling', p.x, p.y, 0.0, 0.26 + rng.random() * 0.06,
                    0.05, 0.05, pale)
        return ht

    # Yawed toward -Y, the direction the sun actually comes from, so the turn
    # that gives the mound a visible flank also improves the light on the face.
    # 2.05 m tall, 3.4 m wide, 1.3 m of flat top, 2.6 m of ramp behind.
    h_main = butt(-1.05, -0.10, 0.66, 0.76, 0.55, 1.15, turf,
                  math.radians(-30))
    butt(-0.48, 1.06, 0.44, 0.60, 0.40, 0.80, turf2,       # the pair's second
         math.radians(-20))

    # --- the lean-to at the shooting end ------------------------------------
    # One structure, built so the roof cannot float: the slab is placed from the
    # post tops themselves, not at a guessed height.
    # Shallow and high-eaved on purpose: the camera sits only 30 degrees above
    # the horizon, so a deep lean-to with a low eave puts its own roof between
    # the viewer and everything under it -- the bench and the racked bows were
    # invisible in the first preview. 0.28 deep with a 2.3 m eave shows them.
    # Yawed like the butts, and for the same reason: square-on it showed one
    # boarded wall and read as a shed with no way in. Turned 34 degrees it
    # presents a gable end AND the open front, and the opening -- framed by two
    # waist-high side walls, the front posts and the eave -- is unmistakably the
    # way in. Waist-high on purpose: full side walls would close the view of the
    # bench and the racked staves again.
    SYAW = math.radians(34)
    SF, SS_ = _yawed(SYAW)
    sh = P(0.36, -1.02)
    hw_s, hd_s = 0.42, 0.34
    z_back, z_front = 1.02, 0.78                # 2.9 m at the back, 2.2 at the eave
    back = sh - SF * hd_s
    front = sh + SF * hd_s
    for s in (-1, 1):
        obox('shpost', back + SS_ * (s * hw_s) + UPV * (z_back * 0.5),
             SF * 0.045, SS_ * 0.045, UPV * (z_back * 0.5), beam)
        obox('shpost', front + SS_ * (s * hw_s) + UPV * (z_front * 0.5),
             SF * 0.045, SS_ * 0.045, UPV * (z_front * 0.5), beam)
    obox('shplate', back + UPV * (z_back - 0.03), SF * 0.045,
         SS_ * (hw_s + 0.05), UPV * 0.035, beam)
    obox('shplate', front + UPV * (z_front - 0.03), SF * 0.045,
         SS_ * (hw_s + 0.05), UPV * 0.035, beam)
    # boarded back wall, boards varied in tint so it is not one flat panel
    for k in range(7):
        z0 = 0.04 + k * 0.140
        obox('shboard', back - SF * 0.035 + UPV * (z0 + 0.065),
             SF * 0.028, SS_ * hw_s, UPV * 0.065,
             plank if k % 2 else baulk)
    # waist-high side walls, so the opening between them reads as an opening
    for s in (-1, 1):
        for k in range(3):
            z0 = 0.05 + k * 0.150
            obox('shside', sh + SS_ * (s * (hw_s + 0.030)) + UPV * (z0 + 0.070),
                 SF * (hd_s - 0.02), SS_ * 0.028, UPV * 0.070,
                 baulk if k % 2 else plank)
    # the roof: built from the two plate tops, so it rests on them by
    # construction. Verified against get_object_info in the viewport, not by
    # trusting the arithmetic.
    a = back + UPV * z_back
    b = front + UPV * z_front
    d = b - a
    along = d.normalized()
    nrm = Vector((-along.z * SF.x, -along.z * SF.y, math.hypot(along.x, along.y)))
    nrm.normalize()
    obox('shroof', (a + b) * 0.5 + nrm * 0.045,
         along * (d.length * 0.60), SS_ * (hw_s + 0.11), nrm * 0.045, thatch)
    for s in (-1, 0, 1):                        # rafters showing under the eave
        seg('rafter', a + SS_ * (s * hw_s * 0.66) - UPV * 0.02,
            b + SS_ * (s * hw_s * 0.66) - UPV * 0.02 + SF * 0.10, 0.022, 0.022, beam)

    # The bench sits toward the OPEN front, not tucked against the back wall:
    # from this camera anything deep under the roof is behind the eave, and in
    # the first preview it disappeared completely.
    bs = sh + SF * 0.14
    obox('seat', bs + UPV * 0.21, SF * 0.11, SS_ * (hw_s * 0.80), UPV * 0.032, plank)
    obox('seatback', bs - SF * 0.09 + UPV * 0.36,
         SF * 0.030, SS_ * (hw_s * 0.80), UPV * 0.055, plank)
    for s in (-1, 1):
        obox('seatleg', bs + SS_ * (s * hw_s * 0.66) + UPV * 0.095,
             SF * 0.045, SS_ * 0.042, UPV * 0.095, beam)
    # one stave leaning against the left front post. There were two, splayed
    # outward, and at sprite size a pair of outward-curving staves either side
    # of a hut reads as tusks, not as bows -- the fourth preview made that
    # embarrassingly clear. One, curving inward against its post, reads as a bow.
    _bowstave('shbow', front + SS_ * (-hw_s * 0.98) + SF * 0.15,
              front + SS_ * (-hw_s * 0.82) + UPV * 0.68, SIDE * 0.12, horn)
    # and a basket of spare shafts by the other post
    bk = front + SS_ * (hw_s * 0.92) + SF * 0.12
    cyl('basket', bk.x, bk.y, 0.0, 0.20, 0.10, plank, seg=9)
    for k in range(6):
        a2 = k * 1.05
        _arrow('bskarrow', bk + UPV * 0.16,
               bk + UPV * 0.50 + SIDE * (math.cos(a2) * 0.07)
               + FWD * (math.sin(a2) * 0.07), ash, white if k % 2 else dark)

    # --- the bow rack, on the far side of the lane --------------------------
    br = P(0.86, 0.92)
    RF, RS = _yawed(math.radians(22))           # turned, like everything else
    for s in (-1, 1):
        obox('rackpost', br + RS * (s * 0.30) + UPV * 0.33,
             RF * 0.042, RS * 0.042, UPV * 0.33, beam)
    obox('rackrail', br + UPV * 0.60, RF * 0.038, RS * 0.34, UPV * 0.032, beam)
    obox('racksill', br + UPV * 0.06, RF * 0.055, RS * 0.34, UPV * 0.045, beam)
    # all four staves bent the same way: alternating the bulge made them cross
    # into an X in the first preview and the row stopped reading as bows
    for k in range(4):
        v = -0.22 + k * 0.147
        _bowstave('bow', br + RS * v + RF * 0.02,
                  br + RS * (v + 0.04) + RF * 0.10 + UPV * 0.68,
                  SIDE * (-0.12), horn)
    # a quiver of spare shafts hung on the rail
    q = br + RS * 0.32 + RF * 0.10
    cyl('quiver', q.x, q.y, 0.10, 0.44, 0.055, plank, seg=8)
    for k in range(7):
        a2 = k * 0.9
        _arrow('spare', q + UPV * 0.40,
               q + UPV * 0.66 + Vector((math.cos(a2) * 0.05, math.sin(a2) * 0.05, 0)),
               ash, white if k % 2 else dark)

    # --- the shooting line ---------------------------------------------------
    line = P(1.40, 0.05)
    obox('sleeper', line + UPV * 0.035, FWD * 0.055, SIDE * 0.58, UPV * 0.035, beam)
    for s in (-1, 1):                           # the marks either end of it
        obox('mark', line + SIDE * (s * 0.58) + UPV * 0.19,
             FWD * 0.050, SIDE * 0.050, UPV * 0.19, pale)
        obox('markcap', line + SIDE * (s * 0.58) + UPV * 0.40,
             FWD * 0.065, SIDE * 0.065, UPV * 0.024, white)

    # a sheaf of arrows stuck point-down in the turf beside the line, the way
    # the Luttrell archers keep them -- the readable "this is archery" prop
    sheaf = P(1.14, -0.18)
    for k in range(11):
        a2 = k * 2.399
        rr = 0.035 + 0.030 * (k % 3)
        off = SIDE * (math.cos(a2) * rr) + FWD * (math.sin(a2) * rr)
        _arrow('sheaf', sheaf + off * 2.1 + UPV * 0.30, sheaf + off, ash,
               white if k % 2 else dark)

    # shafts that fell short, lying where they landed: the trodden lane between
    # the line and the butts was a dead pale area otherwise, and loose arrows
    # are the cheapest thing that both fills it and says what happens here
    for (u, v, ang) in ((-0.30, 0.34, 0.5), (0.10, -0.26, 2.3),
                        (0.48, 0.34, 1.1), (-0.52, -0.14, 2.8)):
        p = P(u, v, 0.016)
        dv = SIDE * math.cos(ang) + FWD * math.sin(ang)
        _arrow('lost', p - dv * 0.15, p + dv * 0.15, ash, dark, th=0.010)

    # straw bales: the stuff the butt faces are packed and patched with
    for k, (u, v) in enumerate(((1.08, -0.92), (0.86, -1.16))):
        c = P(u, v)
        o = cyl('bale', 0, 0, -0.22, 0.22, 0.20, strawm, seg=10)
        o.rotation_euler = Euler((math.radians(90), 0, math.radians(45 + 12 * k)))
        o.location = (c.x, c.y, 0.20)
        for zt in (-0.09, 0.09):                # the binding cords
            r2 = cyl('cord', 0, 0, zt - 0.012, zt + 0.012, 0.205, pale, seg=10)
            r2.rotation_euler = o.rotation_euler
            r2.location = o.location

    return {'apex': z_back + 0.10, 'wallTop': z_front, 'bw': hw_s * 2, 'bd': hd_s * 2,
            'shoot': tuple(P(1.22, 0.34)), 'butt': tuple(P(-0.95, -0.05, 0.44)),
            'hmain': h_main}


def ar_archer(s, geo, t):
    """Nock, draw, loose -- the game's own archer SHOOT table, so the yard
    animates the same motion the soldier fights with. He stands behind the
    shooting line and faces the main butt: the direction is taken from the two
    anchors the builder returned, not hand-typed, so it stays honest if the
    layout ever moves again."""
    import blender_soldiers as bsold
    import blender_villager as bv
    pose = {k: bv._key(t, v) for k, v in bsold.SHOOT.items()}
    p = Vector(geo['shoot'])
    aim = (Vector(geo['butt']) - p)
    aim.z = 0.0
    place_figure(pose, (p.x, p.y, 0.0), aim.normalized(), age=3, tool='bow', hands=2)
