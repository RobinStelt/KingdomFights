# ---------------------------------------------------------------------------
# blender_props.py - trees, bushes and the ore deposits.
#
#   blender --background --factory-startup --python tools/blender_props.py
#
# These never move, so the sheet does not hold an animation: the columns are
# variants. A forest of one identical tree stamped a hundred times is the
# single most obvious tell that a map was generated, so each kind gets four or
# five builds that differ in height, lean and crown, and the two rows give the
# mirrored versions for free -- eight looks from one render.
#
# The variant is picked from the node's id, not from the clock, so a tree keeps
# the shape it had last frame.
# ---------------------------------------------------------------------------
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_villager as v
from blender_villager import tube, ball, patch, render_sheet

ROOT_DIR = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT_DIR, 'assets', 'units')
TREE_DIR = os.path.join(ROOT_DIR, 'assets', 'trees')
# Leaf-sprig textures baked once by tools/gen_leaf_texture.py -- a real art
# asset checked in alongside the rest of the modelling pipeline's inputs, not
# assets/ (which is what ships to the client; this is only ever baked into
# the offline sprite render, same as a bark node-graph never leaves Blender).
TEX_DIR = os.path.join(HERE, 'textures')
# Species rendered to their own asset folder (Section 3b). Only the ones
# actually rewritten to the branch/leaf-cluster standard move here -- the
# rest keep shipping from assets/units until their own pass moves them too.
TREE_KEYS = {'birch', 'felled', 'snag'}
# Every prop that is a tree, whichever folder it still ships from. A tree has
# no team colour: teamTint() in src/render_sprites.js is only ever reached
# from drawVillagerSprite, so the mask sheet was a second full render per
# species that nothing ever loaded. Deposits and berries are in the same
# position but stay untouched here -- this pass is about the forest.
TREE_SPECIES = TREE_KEYS | {'tree', 'treeleaf', 'oak', 'pine', 'beech',
                            'poplar', 'willow', 'maple'}
# The square's furniture is in the same position as a tree: nothing ever tints
# a camp fire with a player colour, so the mask render would be a second full
# pass producing a file no one opens.
SQUARE_PROPS = {'campfire', 'logbench', 'woodpile'}
NO_TEAM = TREE_SPECIES | SQUARE_PROPS
UP = Vector((0.0, 0.0, 1.0))


def rng(seed):
    """A tiny deterministic generator, so a variant is the same every render."""
    s = [seed * 1664525 + 1013904223]

    def nxt(lo=0.0, hi=1.0):
        s[0] = (s[0] * 1664525 + 1013904223) & 0xFFFFFFFF
        return lo + (hi - lo) * (s[0] / 0xFFFFFFFF)
    return nxt


def _mats():
    m = {}
    m['bark'] = v.bb.tex_mat('pr_bark', 'darkwood', (0.34, 0.25, 0.17))
    m['needle'] = v.bb.tex_mat('pr_needle', 'thatch', (0.20, 0.36, 0.18))
    m['needle2'] = v.bb.tex_mat('pr_needle2', 'thatch', (0.26, 0.44, 0.22))
    m['leaf'] = v.bb.tex_mat('pr_leaf', 'thatch', (0.30, 0.48, 0.20))
    m['leaf2'] = v.bb.tex_mat('pr_leaf2', 'thatch', (0.38, 0.54, 0.24))
    m['bush'] = v.bb.tex_mat('pr_bush', 'thatch', (0.12, 0.25, 0.10))
    m['berry'] = v.bb.mat('pr_berry', (0.90, 0.07, 0.12), 0.3, 0.12)
    m['soil'] = v.bb.tex_mat('pr_soil', 'sooty', (0.30, 0.24, 0.17))
    # species tones -- a tree keyed only off leaf colour is not a new species,
    # so each of these gets its own bark and its own bright/shade foliage pair
    m['spruce_bark'] = v.bb.tex_mat('pr_spruce_bark', 'sooty', (0.28, 0.21, 0.15))
    # birch: chalk-white peeling bark with dark lenticel scars (Section 2b's
    # 'barkBirch' kind), at trunk scale and again much finer for the twigs --
    # the trunk's furrow size on a twig a tenth as thick is a barber pole.
    m['birch_bark'] = v.bb.tex_mat('pr_birch_bark', 'barkBirch', (0.86, 0.84, 0.78), 1.0)
    m['birch_bark_twig'] = v.bb.tex_mat('pr_birch_bark_twig', 'barkBirch', (0.80, 0.78, 0.72), 3.4)
    m['birch_mark'] = v.bb.mat('pr_birch_mark', (0.07, 0.06, 0.05), 0.6)
    m['birch_leaf'] = v.bb.tex_mat('pr_birch_leaf', 'leafMottle', (0.46, 0.58, 0.26))
    m['birch_leaf2'] = v.bb.tex_mat('pr_birch_leaf2', 'leafMottle', (0.54, 0.64, 0.32))
    # a real leaf texture (tools/gen_leaf_texture.py), not a faceted lobe --
    # two tints of the same baked sprig stand in for the lit/shade pair
    _birch_leaf_png = os.path.join(TEX_DIR, 'leaf_birch.png')
    m['birch_leafcard_lit'] = leaf_card_mat('pr_birch_leafcard_lit', _birch_leaf_png,
                                             tint=(1.08, 1.06, 0.94))
    m['birch_leafcard_shade'] = leaf_card_mat('pr_birch_leafcard_shade', _birch_leaf_png,
                                               tint=(0.74, 0.84, 0.70))
    m['oak_bark'] = v.bb.tex_mat('pr_oak_bark', 'darkwood', (0.22, 0.18, 0.13))
    m['oak_leaf'] = v.bb.tex_mat('pr_oak_leaf', 'thatch', (0.22, 0.32, 0.13))
    m['oak_leaf2'] = v.bb.tex_mat('pr_oak_leaf2', 'thatch', (0.30, 0.40, 0.17))
    m['pine_bark'] = v.bb.tex_mat('pr_pine_bark', 'sooty', (0.64, 0.31, 0.10))
    m['beech_bark'] = v.bb.tex_mat('pr_beech_bark', 'plaster', (0.56, 0.53, 0.46))
    m['beech_leaf'] = v.bb.tex_mat('pr_beech_leaf', 'thatch', (0.26, 0.40, 0.16))
    m['beech_leaf2'] = v.bb.tex_mat('pr_beech_leaf2', 'thatch', (0.34, 0.48, 0.20))
    m['poplar_bark'] = v.bb.tex_mat('pr_poplar_bark', 'darkwood', (0.32, 0.30, 0.27))
    m['poplar_leaf'] = v.bb.tex_mat('pr_poplar_leaf', 'thatch', (0.36, 0.50, 0.22))
    m['poplar_leaf2'] = v.bb.tex_mat('pr_poplar_leaf2', 'thatch', (0.44, 0.58, 0.28))
    m['willow_bark'] = v.bb.tex_mat('pr_willow_bark', 'sooty', (0.30, 0.27, 0.19))
    m['willow_leaf'] = v.bb.tex_mat('pr_willow_leaf', 'thatch', (0.40, 0.52, 0.26))
    m['willow_leaf2'] = v.bb.tex_mat('pr_willow_leaf2', 'thatch', (0.48, 0.58, 0.32))
    m['maple_bark'] = v.bb.tex_mat('pr_maple_bark', 'darkwood', (0.30, 0.22, 0.15))
    m['maple_leaf'] = v.bb.tex_mat('pr_maple_leaf', 'thatch', (0.42, 0.34, 0.10))
    m['maple_leaf2'] = v.bb.tex_mat('pr_maple_leaf2', 'thatch', (0.56, 0.28, 0.10))
    # felled wood. The cut face is the one detail that has to survive to tile
    # size, so it is a texture kind of its own ('cutFace': eccentric growth
    # rings on warm sapwood inside a dark bark rim) and not a pale flat fill.
    # The photo reference is warm cream-amber, not white -- see materials.py.
    #
    # Every value below is entered about 2.5x darker than the colour wanted on
    # screen, and that is not a mistake to tidy up later: this scene's sun and
    # view transform multiply an albedo by roughly that much, so anything fed
    # in at the tone it should *look* clips to white and loses its pattern.
    # The first two renders lost the growth rings entirely to this -- both the
    # light ring and the dark ring came out over 1.0 and the face rendered as
    # one flat cream disc. Judge these against the sheet, never as swatches.
    m['cut'] = v.bb.tex_mat('pr_cut', 'cutFace', (0.30, 0.245, 0.15))
    m['cut_small'] = v.bb.tex_mat('pr_cut_small', 'cutFace', (0.29, 0.235, 0.145), 0.45)
    # The standing stump keeps 'ridged': its furrows genuinely do run up the
    # world Z, which is what that kind draws. A *lying* log cannot use it --
    # 'ridged' is driven from world coordinates, so on a log rolled onto its
    # side the furrows run around the girth instead of along it and the log
    # comes out a barber pole. 'scalyBark' is a Voronoi, which has no
    # direction at all, so it is the same bark whichever way the log fell.
    m['log_bark'] = v.bb.tex_mat('pr_log_bark', 'ridged', (0.22, 0.140, 0.068), 1.1)
    m['log_bark_big'] = v.bb.tex_mat('pr_log_bark_big', 'scalyBark', (0.20, 0.130, 0.062), 1.3)
    m['log_bark_fine'] = v.bb.tex_mat('pr_log_bark_fine', 'scalyBark', (0.195, 0.126, 0.060), 2.6)
    m['chip'] = v.bb.tex_mat('pr_chip', 'wood', (0.29, 0.24, 0.155))
    # the crown of a felled tree is already dying -- brash is dull olive going
    # brown, and a fresh green here just reads as moss on the log
    m['brash'] = v.bb.tex_mat('pr_brash', 'leafMottle', (0.14, 0.15, 0.055), 2.2)
    m['brash2'] = v.bb.tex_mat('pr_brash2', 'leafMottle', (0.20, 0.16, 0.062), 2.2)
    # snag: where the bark has shed, the exposed wood weathers silver-grey
    # (Wikipedia's decay classes call it exactly that). Mid grey, NOT the near
    # white the first render gave -- at that value it was brighter than the
    # birch's chalk bark and the whole snag read as a bleached bone. And it
    # gets 'ridged', not 'smoothBark': weathered dead wood splits into long
    # vertical checks, and the smooth kind left the bole a featureless candle.
    # Twice darkened from the first two renders. "Silver-grey" is a *relative*
    # word -- silver next to living bark, not silver next to the sky -- and at
    # 0.47 the snag came out brighter than the birch's chalk bark and read as
    # a bleached bone standing in the wood. It has to be plainly a dead grey,
    # and warm rather than neutral, or it turns into a plastic pole.
    # A neutral grey is the worst case for the exposure above -- it has no hue
    # left to survive the clip, so it just goes white, and three renders
    # running the snag stood in the wood as a bleached bone brighter than the
    # birch's chalk bark. Kept warm rather than neutral for the same reason.
    # 'sooty' (a direction-free noise) rather than the 'ridged' furrows, which
    # beaded up into a chain pattern running down a round bole.
    m['snag_wood'] = v.bb.tex_mat('pr_snag_wood', 'sooty', (0.130, 0.119, 0.101))
    m['snag_wood_fine'] = v.bb.tex_mat('pr_snag_wood_fine', 'sooty', (0.112, 0.101, 0.085))
    m['snag_bark'] = v.bb.tex_mat('pr_snag_bark', 'ridged', (0.075, 0.062, 0.050), 1.0)
    return m


def flat(obj):
    """Kills the smoothing `ball`/`tube` apply by default -- a handful of
    large flat facets reads as a crown at tile size, a smooth blob does not."""
    obj.data.polygons.foreach_set('use_smooth', [False] * len(obj.data.polygons))
    return obj


def lobe(c, rx, ry, rz, mat_lit, mat_shade, fw, lat, seg=6, rings=3):
    """A single low-poly, flat-shaded crown lump. The camera sees +X/-Y, so a
    lobe sitting toward that side gets the lit tone and the rest gets the
    shaded one -- that split is what makes a faceted crown read as lit at all,
    a uniform tint just looks like a flat sticker."""
    litdir = (fw - lat).normalized()
    d = (c.x * fw.x + c.y * fw.y) * fw + (c.x * lat.x + c.y * lat.y) * lat
    mat = mat_lit if d.dot(litdir) >= 0 else mat_shade
    return flat(ball('lobe', c, rx, ry, rz, mat, fw, lat, seg=seg, rings=rings))


# ---------------------------------------------------------------------------
# reusable branch hierarchy and leaf clusters -- the tree-pass toolkit every
# species after birch builds its own silhouette out of. A single lobe on a
# limb tip is decoration; the point of this pair is that the *branches*
# carry the canopy, down to a twig at every leaf cluster.
# ---------------------------------------------------------------------------
def limb_system(base, axis, fw, lat, mat, mat_twig, r, primary_n, primary_len,
                 spread_deg, droop, secondary_n, secondary_len, twig_n, twig_len,
                 r0, seg=6, twig_sag=1.1, twig_out=0.06):
    """Trunk -> primary limbs -> secondary branches -> drooping twigs. Each
    level tapers and kinks partway along instead of running as a straight
    spoke. The twig is the one level that actively arcs downward rather than
    just losing upward push -- it grows out for the first half, then bends
    under `droop` for the second, which is what gives a weeping species its
    hanging tips instead of everything sticking up and out. Returns (pos,
    dir) at every twig tip, where a caller hangs its leaf clusters -- so the
    crown outline is exactly as ragged as the branch tips are scattered.
    """
    tips = []
    for i in range(primary_n):
        a = i * 2 * math.pi / primary_n + r(0.0, 0.7)
        radial = fw * math.cos(a) + lat * math.sin(a)
        this_spread = spread_deg + r(-10.0, 10.0)
        pdir = (radial * math.sin(math.radians(this_spread))
                + axis * math.cos(math.radians(this_spread))).normalized()
        plen = primary_len * (0.78 + r(0.0, 0.44))
        elbow = base + pdir * (plen * 0.5) + axis * (plen * r(0.02, 0.08))
        tip1 = base + pdir * plen
        r1 = r0 * (0.50 + r(0.0, 0.16))
        tube('limb', [base, elbow, tip1],
             [(r0, r0), (r0 * 0.72, r0 * 0.72), (r1, r1)], mat, lat, seg=seg)
        for j in range(secondary_n):
            b = r(0.0, 6.283)
            fan = radial.lerp(fw * math.cos(b) + lat * math.sin(b), 0.6)
            sdir = (pdir + fan * 0.6 - axis * (droop * 0.25)).normalized()
            slen = secondary_len * (0.65 + r(0.0, 0.55))
            selbow = tip1 + sdir * (slen * 0.5)
            tip2 = tip1 + sdir * slen
            r2 = r1 * (0.42 + r(0.0, 0.16))
            tube('branch', [tip1, selbow, tip2],
                 [(r1 * 0.55, r1 * 0.55), (r1 * 0.35, r1 * 0.35), (r2, r2)],
                 mat, lat, seg=max(4, seg - 1))
            for k in range(twig_n):
                c = r(0.0, 6.283)
                twist = fw * math.cos(c) + lat * math.sin(c)
                outdir = (sdir + twist * 0.8).normalized()
                tlen = twig_len * (0.55 + r(0.0, 0.65))
                mid = tip2 + outdir * (tlen * 0.32)
                # the hook: a short outward reach, then a hard bend under
                # `droop` that pulls the rest of the twig back down past its
                # own base -- this is what a weeping species' outline needs,
                # a gentle tilt away from vertical never reads as hanging.
                # A negative `twig_sag` turns the hook the other way for the
                # species that have no sap in them: dead wood is rigid, its
                # twigs stay stuck out where they died, and hanging them is
                # what would make a snag read as a weeping willow in winter.
                sag = (outdir * twig_out
                       - axis * (twig_sag + droop * 0.9)).normalized()
                ttip = mid + sag * (tlen * 1.15)
                tube('twig', [tip2, mid, ttip],
                     [(r2 * 0.5, r2 * 0.5), (r2 * 0.32, r2 * 0.32), (0.0035, 0.0035)],
                     mat_twig, lat, seg=4)
                tips.append((ttip, sag))
    return tips


def leaf_blade(base, tip, mat, lat, fw, roll):
    """One small flat faceted leaf. `roll` turns its cross-section around its
    own length so a scatter of these never all present the same flat face to
    the camera the way copies of one card would -- that uniform broadside is
    what makes a cluster of them read as shattered crockery instead of leaves."""
    mid = base.lerp(tip, 0.5)
    d = tip - base
    length = max(1e-4, d.length)
    ax = d / length
    side = lat * math.cos(roll) + fw * math.sin(roll)
    side = side - ax * side.dot(ax)
    side = side.normalized() if side.length > 1e-5 else lat
    return flat(ball('blade', mid, length * 0.5, length * 0.24, length * 0.10,
                      mat, ax, side, seg=5, rings=2))


def leaf_clump(c, s, mat_lit, mat_shade, fw, lat, r, edge=False):
    """The unit the canopy is built from: one small faceted lobe hung at a
    twig tip -- kept small and numerous rather than few and big, so gaps
    between neighbouring clumps stay open enough for the branch underneath to
    show. `edge` clumps -- the outer silhouette -- add one or two leaf blades
    close against the clump's own surface, not flung out from its centre, so
    they read as loose leaves catching the light rather than broken shards."""
    lobe(c, s, s * 0.88, s * 0.86, mat_lit, mat_shade, fw, lat, seg=5, rings=2)
    if edge:
        for _ in range(1 + int(r(0.0, 1.9))):
            a = r(0.0, 6.283)
            d = Vector((math.cos(a), math.sin(a), r(-0.25, 0.35))).normalized()
            tip = c + d * (s * 0.95)
            leaf_blade(c + d * (s * 0.30), tip,
                       mat_lit if r(0.0, 1.0) < 0.5 else mat_shade, lat, fw,
                       r(0.0, 6.283))


# ---------------------------------------------------------------------------
# leaf cards -- a real leaf texture on small double-sided planes, replacing
# the faceted lobe as the canopy's actual unit. The sprite render is offline
# in Blender and ships as a PNG with alpha already, so an alpha leaf card
# costs nothing at runtime; a faceted lobe reads as popcorn no matter how
# many are made, and this is how the reference grove does it.
#
# Reusable across species: tools/gen_leaf_texture.py bakes one PNG per
# species (its own leaf shape -- birch's small doubly-serrated oval, later
# oak's lobed blade, beech's wavy oval, maple's palmate one), and
# leaf_card_mat/leaf_card_cluster are the same two calls for all of them --
# only the texture path and the material's tint change per species.
# ---------------------------------------------------------------------------
_leaf_card_cache = {}


def leaf_card_mat(name, image_path, tint=None):
    """A small double-sided, alpha-blended material for a leaf-sprig image
    texture. `tint` (an rgb 0-1 tuple) multiplies the texture so one baked
    PNG still serves a lit and a shaded tone, the same job the lit/shade pair
    did for a faceted lobe."""
    key = (image_path, tint)
    if key in _leaf_card_cache:
        return _leaf_card_cache[key]
    img = bpy.data.images.load(image_path, check_existing=True)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'BLENDED'     # real alpha blend, not dithered
    if hasattr(m, 'blend_method'):
        m.blend_method = 'BLEND'
    m.use_backface_culling = False              # seen from behind is still a leaf
    if hasattr(m, 'use_transparent_shadow'):
        m.use_transparent_shadow = True         # no hard rectangle in its own shadow
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.85
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.10
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Linear'
    if tint:
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Fac'].default_value = 1.0
        mix.inputs['Color2'].default_value = (tint[0], tint[1], tint[2], 1.0)
        nt.links.new(tex.outputs['Color'], mix.inputs['Color1'])
        nt.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    else:
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    _leaf_card_cache[key] = m
    return m


def _card_frame(n, hint):
    """An orthonormal (u, v) basis spanning the plane perpendicular to `n`."""
    n = n.normalized()
    h = hint - n * hint.dot(n)
    if h.length < 1e-6:
        alt = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        h = alt - n * alt.dot(n)
    h = h.normalized()
    return h, n.cross(h).normalized()


def leaf_card(name, c, size_u, size_v, mat, u, v):
    """A small double-sided quad carrying a leaf-sprig texture, centred at
    `c` and spanning the `u`/`v` plane. The whole quad UVs 1:1 to the image,
    so the card's visible silhouette is exactly the baked leaves -- alpha
    hides the rest, which is what keeps a card from ever showing a
    rectangular edge."""
    p0 = c - u * size_u - v * size_v
    p1 = c + u * size_u - v * size_v
    p2 = c + u * size_u + v * size_v
    p3 = c - u * size_u + v * size_v
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p0), tuple(p1), tuple(p2), tuple(p3)], [], [(0, 1, 2, 3)])
    me.validate()
    uv = me.uv_layers.new()
    coords = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
    for li in range(4):
        uv.data[li].uv = coords[li]
    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


# render_sheet (blender_villager.lay_out) does not mirror an image for its
# second row: it rebuilds the whole tree with a different FACING[f] forward
# vector and shoots it with the same, unmoving camera. So a card oriented
# against the tree's own fw/lat rotates right along with that rebuild and
# can be camera-facing in row 'r' and edge-on in row 'l' for the very same
# twig -- a tree is rotationally symmetric, the camera is not, and leaf
# cards have to be anchored to the camera's frame, never the tree's.
# CAM_DIR is world space and identical for every facing: RIGHT/UPV are the
# same basis render_sheet builds its camera from, so this is the exact
# direction from any point in the scene back to the lens (see the skill:
# the visible faces are +X and -Y, which is what this vector points into).
CAM_DIR = v.VIEW.normalized()
CAM_U, CAM_V = None, None


def _cam_frame():
    global CAM_U, CAM_V
    if CAM_U is None:
        CAM_U, CAM_V = _card_frame(CAM_DIR, UP)
    return CAM_U, CAM_V


def leaf_card_cluster(c, s, mat_lit, mat_shade, fw, lat, r, n=None):
    """A small sprig of leaf cards around `c` -- the unit the canopy is
    built from now. Every card's normal is biased toward CAM_DIR (world
    space) with only a modest random tilt, so none of them can land near
    edge-on in either of render_sheet's two facings -- variety comes from
    the in-plane roll and jitter, not from letting the normal wander toward
    the camera's own blind side."""
    cam_u, cam_v = _cam_frame()
    if n is None:
        n = 1 + int(r(0.0, 1.4))
    for i in range(n):
        up_amt = r(-0.30, 0.55)
        normal = (CAM_DIR + cam_u * r(-0.55, 0.55) + cam_v * r(-0.55, 0.55)
                  + UP * up_amt).normalized()
        # never edge-on: the component of the normal along CAM_DIR has to
        # clear a real margin, in world space, so it holds in both rows
        d = normal.dot(CAM_DIR)
        if d < 0.55:
            normal = (normal + CAM_DIR * (0.55 - d) * 1.4).normalized()
        u0, v0 = _card_frame(normal, UP)
        roll = r(0.0, 6.283)
        cr, sr = math.cos(roll), math.sin(roll)
        u = u0 * cr + v0 * sr
        v = -u0 * sr + v0 * cr
        cs = s * r(0.80, 1.25)
        jitter = (u * (s * r(-0.4, 0.4)) + v * (s * r(-0.4, 0.4))
                  + normal * (s * r(-0.15, 0.15)))
        mat = mat_lit if up_amt >= 0.05 else mat_shade
        leaf_card('leafcard', c + jitter, cs, cs * r(0.85, 1.05), mat, u, v)


def sawn_face(c, n, rad, mat, hint, seg=12):
    """The flat round face a saw leaves behind.

    Deliberately its own object: the 'cutFace' texture centres its growth
    rings on the object's own bounding box rather than on world space, so a
    face gets rings that fit it wherever the log ended up and whichever way it
    is pointing. Bake it into the log's mesh and the rings drift off the end.
    """
    n = Vector(n).normalized()
    return flat(tube('sawn', [c - n * 0.006, c + n * 0.006],
                     [(rad, rad), (rad, rad)], mat, hint, seg=seg,
                     round0=False, round1=False))


def splinters(c, axis, rad, mat, hint, n, length, r):
    """The fan of torn fibres a snapped trunk or limb leaves.

    This is the one detail that separates *snapped* from *sawn* -- and, on a
    snag, *dead* from *a living tree in winter*: a break is never flat.
    """
    axis = Vector(axis).normalized()
    u = hint - axis * hint.dot(axis)
    u = u.normalized() if u.length > 1e-5 else Vector((1.0, 0.0, 0.0))
    w = axis.cross(u)
    for k in range(n):
        a = k * 2 * math.pi / n + r(0.0, 0.9)
        out = u * math.cos(a) + w * math.sin(a)
        base = c + out * (rad * r(0.30, 0.92))
        dirv = (axis * r(0.55, 1.0) + out * r(-0.30, 0.50)).normalized()
        tip = base + dirv * (length * r(0.35, 1.0))
        tube('splinter', [base, tip],
             [(rad * 0.34, rad * 0.34), (0.006, 0.006)], mat, u, seg=4)


# ---------------------------------------------------------------------------
# trees
# ---------------------------------------------------------------------------
def build_felled(idx, fw, M):
    """A tree in the middle of being cut up.

    The four columns of this sheet are STAGES, not shapes. src/render_scene.js
    picks the column from how much of the node is left, so the column index is
    chopping progress, and each column must carry strictly less wood than the
    one before it or the tree appears to grow back as it is felled:

        0  freshly felled -- stump, the whole trunk beside it, crown brash
        1  bucked         -- stump and three cut logs where the trunk was
        2  mostly hauled  -- stump, one log, a small brash pile
        3  nearly gone    -- bare stump, chips and litter

    Because the columns are stages, `rng` is used only for the scatter of
    chips and litter and the roll of the logs -- never for the amount of wood,
    which is a pure function of the stage.

    research: a hand-felled stump is not a flat disc on a cylinder. The saw
    goes in twice -- a wedge notch on the side the tree is to fall, then a
    back cut an inch or two *higher* than it (OSHA's felling-hinge guidance)
    so the trunk cannot slide back off the stump. That leaves a stepped top
    with two bright faces at two heights, and it is the step, not the pale
    colour, that says "somebody cut this" rather than "this snapped". The
    notch shelf -- the bigger of the two faces -- is turned toward the camera.

    research: the reference photo of a sawn pine stump is warm cream-amber
    with the pith well off centre, not the grey-white that a "pale cut"
    instinct paints. Grey is what a face weathers *to* after a year or two,
    and grey is roughly what the bark around it already is, so a grey face has
    no contrast left at 32 px. See the 'cutFace' kind in materials.py.
    """
    r = rng(idx * 101 + 17)
    lat = Vector((-fw.y, fw.x, 0.0))
    cam = (fw - lat).normalized()             # points at the camera: +X/-Y
    side = (fw + lat).normalized()            # across the screen, so a log
    stage = min(3, idx)                       # laid along it reads longest

    # --- the stump: present in every stage, and the only thing left in the
    # last one, so it carries the whole read once the wood is gone
    # Sized off the first preview, which came out as a pale mushroom cap on a
    # starfish. Two causes: the cut disc was 97% of the stump radius, so no
    # ring of bark was left round it and the top was all there was to see; and
    # the six roots ran out two and a half radii as thin spokes, which from
    # this camera is a spider, not a flare. Now the stump is taller than it is
    # wide, the disc is inset far enough to leave a bark rim, and the flare is
    # four short thick buttresses that die into the ground.
    sr = 0.20
    notch_h = 0.30                            # the felling notch shelf
    back_h = 0.39                             # the back cut, a step above it
    tube('stump', [UP * -0.09, UP * (notch_h * 0.45), UP * notch_h],
         [(sr * 1.55, sr * 1.55), (sr * 1.12, sr * 1.12), (sr, sr)],
         M['log_bark'], lat, seg=13, round0=False, round1=False)
    sawn_face(UP * (notch_h + 0.005), UP, sr * 0.80, M['cut'], lat, seg=13)
    step_c = -cam * (sr * 0.42)               # the back cut sits away from the
    tube('backcut', [step_c + UP * (notch_h - 0.03), step_c + UP * back_h],
         [(sr * 0.60, sr * 0.60), (sr * 0.60, sr * 0.60)],
         M['log_bark'], lat, seg=10, round0=False, round1=False)
    sawn_face(step_c + UP * (back_h + 0.005), UP, sr * 0.50, M['cut_small'],
              lat, seg=10)
    for k in range(4):                        # root flare, or the stump floats
        a = k * math.pi / 2 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.055, d * (sr * 1.45) - UP * 0.05],
             [(sr * 0.66, sr * 0.50), (sr * 0.20, sr * 0.14)],
             M['log_bark'], UP, seg=6)

    # --- where the trunk fell. It lies mostly across the screen but tipped
    # toward the camera, so the butt -- the end with the cut face on it -- is
    # the near end and the taper runs away into the picture.
    ldir = (side * 0.88 + cam * 0.48).normalized()
    perp = Vector((-ldir.y, ldir.x, 0.0))
    if perp.dot(cam) < 0:
        perp = -perp                          # keep the wood in front of the
    pdir = perp
    perp = perp * 0.72                        # stump, not hidden behind it

    def log(a, b, r0, r1, cut_a=True, cut_b=True, fine=True):
        # a hair of sideways bow at the middle: a dead-straight cylinder is
        # the same broomstick problem the branches have
        mid = a.lerp(b, 0.5) + UP * 0.012 + pdir * ((b - a).length * 0.012)
        rm = (r0 + r1) * 0.5
        tube('log', [a, mid, b], [(r0, r0), (rm, rm), (r1, r1)],
             M['log_bark_fine'] if fine else M['log_bark_big'], UP, seg=10,
             round0=False, round1=False)
        d = (b - a).normalized()
        if cut_a:
            sawn_face(a - d * 0.005, d, r0 * 0.99, M['cut'], UP, seg=10)
        if cut_b:
            sawn_face(b + d * 0.005, d, r1 * 0.99, M['cut'], UP, seg=10)

    def brash(c, n, spread, size):
        """The crown end: snapped-off branch ends with dead leaf still on."""
        for k in range(n):
            a = k * 2 * math.pi / n + r(0.0, 0.9)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            p = c + d * (spread * r(0.30, 1.0))
            tube('brashtwig', [c + UP * 0.03, p + UP * r(0.02, 0.09)],
                 [(0.017, 0.017), (0.005, 0.005)], M['log_bark_fine'], UP, seg=4)
            s = size * (0.7 + r(0.0, 0.6))
            lobe(p + UP * (s * 0.55), s, s * 0.92, s * 0.58,
                 M['brash'], M['brash2'], fw, lat, seg=5, rings=2)

    if stage == 0:
        butt = perp + ldir * 0.72 + UP * 0.185
        crown = perp + ldir * -2.28 + UP * 0.095
        log(butt, crown, 0.185, 0.075, cut_a=True, cut_b=False, fine=False)
        brash(crown - ldir * 0.14, 7, 0.46, 0.19)
    elif stage == 1:
        # the same trunk, bucked where it lay: three lengths totalling well
        # under the 3 m that was there in stage 0
        at = 0.66
        for k, L in enumerate((0.86, 0.72, 0.60)):
            z = 0.152 - k * 0.014
            off = pdir * r(-0.10, 0.10)
            a = perp + ldir * at + UP * z + off
            b = perp + ldir * (at - L) + UP * z + off + pdir * r(-0.08, 0.08)
            rr = 0.152 - k * 0.016
            log(a, b, rr, rr * 0.93)
            at -= L + 0.22
        brash(perp * 0.7 - ldir * 1.70, 5, 0.36, 0.16)
    elif stage == 2:
        a = perp * 1.05 + ldir * 0.34 + UP * 0.142
        b = a - ldir * 0.85
        log(a, b, 0.142, 0.132)
        brash(perp * 0.6 - ldir * 0.95, 3, 0.30, 0.14)

    # chips and litter. More of them the further along the chopping is -- the
    # only thing on this sheet that grows with the stage, and the reason the
    # bare stump of stage 3 still reads as a worked tile rather than a bump.
    for k in range(5 + stage * 4):
        a = r(0.0, 6.283)
        rr = r(0.30, 1.05)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.022))
        s = r(0.035, 0.075)
        u = Vector((math.cos(a + r(0.0, 3.14)), math.sin(a + r(0.0, 3.14)), 0.0))
        flat(ball('chip', c, s, s * 0.50, s * 0.20, M['chip'], u,
                  Vector((-u.y, u.x, 0.0)), seg=5, rings=2))
    for k in range(4 + stage):
        a = r(0.0, 6.283)
        rr = r(0.26, 0.95)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.014))
        s = r(0.05, 0.11)
        u = Vector((math.cos(a + 1.1), math.sin(a + 1.1), 0.0))
        flat(ball('litter', c, s, s * 0.68, s * 0.13, M['soil'], u,
                  Vector((-u.y, u.x, 0.0)), seg=5, rings=2))


def build_snag(idx, fw, M):
    """A dead standing tree -- a species in its own right, not a stage.

    research: Wikipedia's snag article defines one as "a standing dead or
    dying tree, often missing a top or most of the smaller branches", and its
    decay classes have snags getting steadily shorter while the exposed wood
    weathers to silver-grey. So the four variants are decay stages rather than
    four unrelated dead trees: each is shorter than the last, has lost another
    level of branching and shows more bare wood where the bark has gone.

    research -- and the mistake it caught: the Commons photo of a beech snag
    in Eastgate Park has it standing in a stand of *living* winter trees, all
    of them just as bare, and the snag is still unmistakable at a hundred
    metres. The difference is not the leaves. The living trees carry fine,
    dense twig crowns tapering to a point; the snag is a blunt truncated spar
    whose every branch ends in a break, with a splintered top and bark shed in
    big plates over pale wood. Modelling this as "a broadleaf minus its leaf
    clumps" would have produced a winter birch. So: the top is snapped with a
    fan of torn fibres, several primaries are cut back to blunt splintered
    stubs, what twigs are left stand out rigid instead of hanging (a dead twig
    has no sap to droop with -- hence twig_sag below), and the trunk is
    two-tone, dark bark plates over silver-grey weathered sapwood.
    """
    r = rng(idx * 113 + 61)
    lat = Vector((-fw.y, fw.x, 0.0))
    decay = min(3, idx)
    h = 4.3 - decay * 0.62 + r(0.0, 0.7)      # snags shorten as they rot
    # A dead tree leans, and it leans much harder than a live one -- the first
    # render's timid lean left four variants that were one pole at four
    # heights. The lean grows with decay: the roots are rotting too.
    tilt = 0.10 + decay * 0.07
    lean = fw * r(-tilt, tilt * 1.4) + lat * r(-tilt * 1.2, tilt * 1.2)
    # thinner than the first pass, which gave a fat even candle. A snag is a
    # spar: strong taper, and a kink where the bole has settled off plumb.
    tr = 0.070 + h * 0.013
    axis = ((UP * 0.9 + lean.normalized() * 0.1).normalized()
            if lean.length > 1e-4 else UP)
    top = UP * h + lean
    foot = UP * -0.07
    kink = (UP * (h * 0.58) + lean * 0.42
            + (fw * r(-0.14, 0.14) + lat * r(-0.14, 0.14)))
    # round1=False: the bole ends in a flat break, never a rounded dome. A
    # domed top is the single fastest way to make a snag read as alive.
    tube('bole', [foot, UP * (h * 0.26) + lean * 0.18, kink, top],
         [(tr * 1.80, tr * 1.80), (tr * 1.30, tr * 1.30),
          (tr * 0.90, tr * 0.90), (tr * 0.58, tr * 0.58)],
         M['snag_wood'], lat, seg=9, round1=False)
    # few and long, not many and short: a fistful of short spikes read as a
    # flower on top of the pole in the second render
    splinters(top, axis, tr * 0.58, M['snag_wood_fine'], lat,
              2 + int(r(0, 2.4)), h * (0.10 + 0.045 * decay), r)

    # Bark still clinging in plates over the pale wood -- fewer of them the
    # further gone the snag is. Patches, not a second tube: bark comes off a
    # snag in irregular sheets with bare wood between, and a full second skin
    # would just be a tree with dark bark again. The first render had four
    # narrow strips that read as sticking plaster; these are wider than they
    # are tall and there are enough of them to be a pattern.
    for k in range(max(3, 13 - decay * 3)):
        t0 = r(0.02, 0.82)
        t1 = min(0.97, t0 + r(0.05, 0.13))
        a0 = r(0.0, 6.283)
        p0, p1 = foot.lerp(top, t0), foot.lerp(top, t1)
        rr0 = tr * (1.78 - 1.20 * t0)
        rr1 = tr * (1.78 - 1.20 * t1)
        rrm = (rr0 + rr1) * 0.5
        patch('barkplate', [p0, p0.lerp(p1, 0.5), p1],
              [(rr0, rr0), (rrm, rrm), (rr1, rr1)], M['snag_bark'], lat,
              a0, a0 + r(1.1, 2.8), lift=0.008, seg=7)

    # What is left of the crown. twig_sag negative: rigid dead twigs standing
    # out from the branch, not the sap-heavy hanging ones a live birch gets.
    #
    # Two attachment heights, not one. The first render hung every primary off
    # a single point and the result was a TV aerial -- a real crown, live or
    # dead, has limbs leaving the bole at several heights, and on a snag those
    # staggered forks are most of what there is to look at.
    pn, sn, tn = [(4, 3, 5), (4, 2, 4), (3, 2, 2), (2, 1, 0)][decay]
    for tier, (t, nf, lf) in enumerate([(0.44, 1.0, 1.0), (0.66, 0.7, 0.72)]):
        n = max(2, int(pn * nf))
        limb_system(
            foot.lerp(top, t), axis, fw, lat,
            M['snag_bark'] if decay < 2 else M['snag_wood'],
            M['snag_wood_fine'], r,
            primary_n=n, primary_len=h * 0.25 * lf, spread_deg=62 - tier * 16,
            droop=0.0, secondary_n=sn, secondary_len=h * 0.11 * lf,
            twig_n=tn, twig_len=h * 0.040,
            r0=tr * (0.60 - tier * 0.12), twig_sag=-0.20, twig_out=0.80)

    # snapped-off primaries: thick, short, blunt-ended, splintered. These are
    # what stop the branch hierarchy above from reading as a winter crown.
    stubs = 2 + decay
    for k in range(stubs):
        a = k * 2 * math.pi / stubs + r(0.0, 1.0)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        base = foot.lerp(top, r(0.30, 0.80))
        sr0 = tr * (0.44 + r(0.0, 0.22))      # thick and short: the first
        sd = (d * 0.86 + UP * r(0.10, 0.55)).normalized()   # pass' thin ones
        end = base + sd * (h * (0.05 + r(0.0, 0.07)))       # read as thorns
        tube('stub', [base, end], [(sr0, sr0), (sr0 * 0.82, sr0 * 0.82)],
             M['snag_bark'] if r(0.0, 1.0) < 0.5 else M['snag_wood'], UP,
             seg=6, round1=False)
        splinters(end, sd, sr0 * 0.85, M['snag_wood_fine'], UP,
                  3 + int(r(0, 2.4)), h * 0.035, r)

    for k in range(4):                        # short thick buttresses -- the
        a = k * math.pi / 2 + r(0.0, 0.7)     # first pass' long thin spokes
        d = Vector((math.cos(a), math.sin(a), 0.0))   # read as spider legs
        tube('root', [UP * 0.06, d * (tr * 1.9) - UP * 0.05],
             [(tr * 0.85, tr * 0.65), (tr * 0.24, tr * 0.16)],
             M['snag_wood'], UP, seg=6)
    # the bark that peeled off is lying at the foot -- and there is more of it
    # the further gone the snag is, which is the litter and the decay clock in
    # one. A snag standing on clean ground floats the same way a trunk does.
    for k in range(4 + decay * 2):
        a = r(0.0, 6.283)
        rr = r(0.30, 0.85)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.02))
        s = r(0.06, 0.15)
        u = Vector((math.cos(a + 1.0), math.sin(a + 1.0), 0.0))
        flat(ball('barkfall', c, s, s * 0.5, s * 0.10, M['snag_bark'], u,
                  Vector((-u.y, u.x, 0.0)), seg=5, rings=2))


def build_spruce(idx, fw, M):
    # research: Norway spruce reads from a Scots pine by its tiers running
    # almost to the ground in a full cone, not just a crown on a bare pole,
    # and by grey-brown bark with a faint rusty tint rather than pine's orange
    r = rng(idx * 7 + 3)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 3.6 + r(0.0, 1.6)
    lean = fw * r(-0.10, 0.10) + lat * r(-0.10, 0.10)
    trunk_r = 0.085 + h * 0.012
    tube('trunk', [UP * -0.05, UP * (h * 0.35) + lean * 0.3, UP * h + lean],
         [(trunk_r * 1.5, trunk_r * 1.5), (trunk_r, trunk_r), (trunk_r * 0.45, trunk_r * 0.45)],
         M['spruce_bark'], lat, seg=8)
    tiers = 6 + int(r(0, 2.4))
    needle = M['needle'] if idx % 2 else M['needle2']
    for k in range(tiers):
        t = 0.06 + 0.90 * k / (tiers - 1.0)           # tiers run almost to grade
        c = UP * (h * t) + lean * t
        rad = (1.02 - 0.90 * t) * (0.62 + h * 0.10) * (0.92 + r(0.0, 0.18))
        drop = 0.16 + 0.10 * (1 - t)
        tube('tier', [c - UP * drop, c + UP * (h * 0.10)],
             [(rad, rad * 0.55), (rad * 0.28, rad * 0.16)], needle, lat, seg=11,
             round0=False)
    for k in range(5):
        a = k * 2 * math.pi / 5 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.10, d * (trunk_r * 3.4) - UP * 0.04],
             [(trunk_r * 0.7, trunk_r * 0.7), (0.02, 0.02)], M['spruce_bark'], UP, seg=6)


def build_pine(idx, fw, M):
    # research: Scots pine's tell is the bare orange bark climbing most of
    # the trunk with the crown held only near the top, an oval/flattened cap
    # -- the opposite silhouette of the spruce's ground-to-tip cone
    r = rng(idx * 37 + 41)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 4.4 + r(0.0, 1.8)
    lean = fw * r(-0.14, 0.14) + lat * r(-0.14, 0.14)
    trunk_r = 0.075 + h * 0.010
    crown0 = h * 0.62                                 # crown starts high, bare pole below
    tube('trunk', [UP * -0.05, UP * (crown0 * 0.55) + lean * 0.3,
                    UP * crown0 + lean * 0.6, UP * h + lean],
         [(trunk_r * 1.6, trunk_r * 1.6), (trunk_r * 1.1, trunk_r * 1.1),
          (trunk_r * 0.7, trunk_r * 0.7), (trunk_r * 0.35, trunk_r * 0.35)],
         M['pine_bark'], lat, seg=8)
    needle = M['needle'] if idx % 2 else M['needle2']
    tiers = 3 + int(r(0, 1.4))                        # a compact cap, not a full cone
    for k in range(tiers):
        t = k / max(1.0, tiers - 1.0)
        c = UP * (crown0 + (h - crown0) * (0.15 + 0.75 * t)) + lean * (0.6 + 0.4 * t)
        rad = (0.95 - 0.35 * t) * (0.50 + h * 0.075)
        drop = 0.14 + 0.08 * (1 - t)
        tube('tier', [c - UP * drop, c + UP * (h * 0.06)],
             [(rad, rad * 0.5), (rad * 0.22, rad * 0.14)], needle, lat, seg=10,
             round0=False)
    for k in range(4):
        a = k * math.pi / 2 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.10, d * (trunk_r * 3.2) - UP * 0.04],
             [(trunk_r * 0.7, trunk_r * 0.7), (0.02, 0.02)], M['pine_bark'], UP, seg=6)


def build_birch(idx, fw, M):
    # research: silver birch is named by its chalk-white bark broken by black
    # horizontal lenticel scars, and by a slender bole that stays clear a long
    # way up before the crown starts and thin twigs droop from the branch
    # tips. The TurboSquid low-poly grove reference (2585867) confirmed the
    # crown itself: every preview is built from hundreds of small leaf sprigs
    # threaded on fine, repeatedly forking twigs, never a single mass, which
    # is what keeps the canopy edge ragged and lets bare branch show through
    # near the base of the crown -- reproduced here as limb_system()'s twig
    # tips each carrying one small leaf_clump instead of a few big lobes.
    r = rng(idx * 43 + 19)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 4.6 + r(0.0, 1.8)
    lean = fw * r(-0.10, 0.10) + lat * r(-0.10, 0.10)
    trunk_r = 0.058 + h * 0.0075                      # slender, unlike oak/spruce
    fork = h * 0.60                                   # clear bole most of the height
    kink1 = UP * (fork * 0.35) + lean * 0.14 + lat * r(-0.03, 0.03)
    kink2 = UP * (fork * 0.70) + lean * 0.30 + fw * r(-0.03, 0.03)
    top = UP * fork + lean * 0.44
    tube('trunk', [UP * -0.06, kink1, kink2, top],
         [(trunk_r * 1.6, trunk_r * 1.6), (trunk_r * 1.15, trunk_r * 1.15),
          (trunk_r * 0.85, trunk_r * 0.85), (trunk_r * 0.62, trunk_r * 0.62)],
         M['birch_bark'], lat, seg=9)
    for k in range(int(5 + r(0, 4.4))):                # lenticel scars up the bole
        a = r(0.0, 6.283)
        d = fw * math.cos(a) + lat * math.sin(a)
        tdir = fw * -math.sin(a) + lat * math.cos(a)
        t = r(0.06, 0.92)
        rr = trunk_r * (1.5 - 0.7 * t)
        c = UP * (fork * t) + lean * (0.4 * t) + d * (rr * 1.02)
        ball('lenticel', c, 0.05, 0.015, 0.015, M['birch_mark'], tdir, UP, seg=4, rings=2)

    # A birch crown is an egg standing on its point, taller than it is wide,
    # and it overlaps the upper trunk rather than balancing on the tip -- a
    # single limb_system() radiating from one apex only ever gives a flat
    # disc. So three tiers attach at different heights on the upper bole:
    # the lowest is the widest and lowest, closest to the crown's actual
    # base, each one narrower and shorter than the one below it, closing to
    # a point near the top. That also puts limbs at three different heights
    # inside the foliage, which is what makes the branch structure visible
    # through the canopy instead of disappearing into one mass.
    axis = (UP * 0.85 + lean.normalized() * 0.15).normalized() if lean.length > 1e-4 else UP
    crown_lo = UP * (fork * 0.42) + lean * 0.16
    # Counts roughly 2-3x the previous pass: the reference grove's crown is a
    # continuous mass with holes punched through it, not scattered lumps with
    # more air than leaf, and that only comes from twig-tip *density* -- the
    # clumps hung on them stay just as small as before. The bottom tier is
    # also a little wider now (bigger spread_deg/primary_len): too narrow and
    # the silhouette reads as a poplar's column instead of a birch's egg.
    tier_specs = [
        # (t along crown_lo->top, primary_n, primary_len, spread_deg, secondary_n, twig_n, r0f)
        (0.00, 5 + int(r(0, 1.9)), h * 0.19, 42, 3, 6 + int(r(0, 2.4)), 0.60),
        (0.50, 4 + int(r(0, 1.9)), h * 0.14, 30, 3, 5 + int(r(0, 1.9)), 0.46),
        (1.00, 3 + int(r(0, 1.4)), h * 0.11, 18, 2, 4 + int(r(0, 1.4)), 0.34),
    ]
    tips = []
    for t, pn, plen, spread, sn, tn, r0f in tier_specs:
        tbase = crown_lo.lerp(top, t)
        # secondary/twig runs stay short relative to the primary reach -- that
        # is what packs their tips close enough for neighbouring clumps to
        # overlap instead of leaving daylight between separate lumps.
        tips += limb_system(
            tbase, axis, fw, lat, M['birch_bark'], M['birch_bark_twig'], r,
            primary_n=pn, primary_len=plen, spread_deg=spread, droop=1.0,
            secondary_n=sn, secondary_len=h * 0.042, twig_n=tn, twig_len=h * 0.038,
            r0=trunk_r * r0f)

    leaf_lit = M['birch_leafcard_lit']
    leaf_shade = M['birch_leafcard_shade']
    crown_c = crown_lo.lerp(top, 0.5)
    # The outer third of twigs by radius get an extra hanging streamer before
    # their cards go on: a per-twig droop this small reads as noise, but a
    # visible length of bare drooping twig below the branch mass is the
    # pendulous silhouette that actually names the species.
    outs = sorted(math.sqrt((tp.x - crown_c.x) ** 2 + (tp.y - crown_c.y) ** 2)
                  for tp, _ in tips)
    pendant_out = outs[int(len(outs) * 0.62)] if outs else 0.0
    for (tp, td) in tips:
        rel = tp - crown_c
        out = math.sqrt(rel.x * rel.x + rel.y * rel.y)
        if out >= pendant_out and td.z < -0.2:
            hang = h * (0.045 + r(0.0, 0.045))
            new_tp = tp + td * hang
            tube('streamer', [tp, new_tp], [(0.0032, 0.0032), (0.0018, 0.0018)],
                 M['birch_bark_twig'], lat, seg=4)
            tp = new_tp
        # small and numerous: neighbouring sprigs overlap their neighbours so
        # they fuse into one canopy mass instead of staying separate cards --
        # the twig-tip density is what buys this, the card itself stays small
        s = h * (0.050 + r(0.0, 0.024))
        leaf_card_cluster(tp, s, leaf_lit, leaf_shade, fw, lat, r)

    for k in range(3):
        a = k * 2 * math.pi / 3 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.08, d * (trunk_r * 3.0) - UP * 0.04],
             [(trunk_r * 0.7, trunk_r * 0.7), (0.02, 0.02)], M['birch_bark'], UP, seg=6)


def build_oak(idx, fw, M):
    # research: English oak reads by its short heavy trunk forking close to
    # the ground into gnarled boughs that spread wider than the tree is tall,
    # never a tall clear bole -- the crown is the whole silhouette
    r = rng(idx * 53 + 29)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 3.4 + r(0.0, 0.9)                             # short overall
    lean = fw * r(-0.10, 0.10) + lat * r(-0.10, 0.10)
    trunk_r = 0.15 + h * 0.02                         # heavy trunk
    fork = h * 0.26                                   # forks low
    tube('trunk', [UP * -0.05, UP * (fork * 0.6), UP * fork + lean * 0.2],
         [(trunk_r * 1.7, trunk_r * 1.7), (trunk_r * 1.2, trunk_r * 1.2),
          (trunk_r, trunk_r)], M['oak_bark'], lat, seg=9)
    limbs = 4 + int(r(0, 2.4))
    for k in range(limbs):
        a = k * 2 * math.pi / limbs + r(0.0, 0.7)
        d = Vector((math.cos(a) * 0.85, math.sin(a) * 0.85, r(0.30, 0.55))).normalized()
        elbow = UP * fork + lean * 0.2 + d * (h * 0.20)
        # a bend partway along -- gnarled, not a straight spoke
        kink = elbow + d * (h * 0.07) + UP * r(0.04, 0.12) + lat * r(-0.09, 0.09) * (1 if k % 2 else -1)
        tip = kink + d * (h * 0.17)
        tube('limb', [UP * fork + lean * 0.2, elbow, kink, tip],
             [(trunk_r * 0.85, trunk_r * 0.85), (trunk_r * 0.6, trunk_r * 0.6),
              (trunk_r * 0.4, trunk_r * 0.4), (trunk_r * 0.22, trunk_r * 0.22)],
             M['oak_bark'], lat, seg=7)
        s = h * 0.17 * (0.85 + r(0, 0.4))
        lobe(tip + d * 0.06, s, s * 0.92, s * 0.8, M['oak_leaf'], M['oak_leaf2'], fw, lat)
    # a broad low canopy mass tying the limb-tip lobes into one wide crown
    for k in range(5):
        a = k * 2 * math.pi / 5 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        c = UP * (fork + h * 0.42) + lean * 0.3 + d * (h * r(0.10, 0.20))
        s = h * 0.16 * (0.85 + r(0, 0.35))
        lobe(c, s, s * 0.94, s * 0.82, M['oak_leaf'], M['oak_leaf2'], fw, lat)
    for k in range(5):
        a = k * 2 * math.pi / 5 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.10, d * (trunk_r * 3.6) - UP * 0.04],
             [(trunk_r * 0.8, trunk_r * 0.8), (0.02, 0.02)], M['oak_bark'], UP, seg=6)


def build_beech(idx, fw, M):
    # research: European beech reads by smooth pale-grey bark -- never
    # furrowed like oak -- carrying a single dense, tight oval crown that is
    # taller than it is wide and packed solid, not split into separate
    # limb-tip clumps the way oak and maple are
    r = rng(idx * 61 + 7)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 4.6 + r(0.0, 1.4)
    lean = fw * r(-0.08, 0.08) + lat * r(-0.08, 0.08)
    trunk_r = 0.11 + h * 0.014                        # sturdier than birch, smoother than oak
    fork = h * 0.46
    tube('trunk', [UP * -0.05, UP * (fork * 0.6) + lean * 0.2, UP * fork + lean * 0.35],
         [(trunk_r * 1.5, trunk_r * 1.5), (trunk_r * 1.1, trunk_r * 1.1),
          (trunk_r * 0.85, trunk_r * 0.85)], M['beech_bark'], lat, seg=8)
    leaf = M['beech_leaf'] if idx % 2 else M['beech_leaf2']
    crown = UP * fork + lean * 0.35
    # two packed rings, wider mid-crown then narrowing, plus a cap -- an oval
    # mass rather than the sparse spread of an oak
    for ti, (t, ring_r, n) in enumerate([(0.10, 0.24, 5), (0.30, 0.20, 5)]):
        cz = crown + UP * (h * t)
        for k in range(n):
            a = k * 2 * math.pi / n + r(0.0, 0.6) + ti * 0.5
            d = Vector((math.cos(a), math.sin(a), 0.0))
            c = cz + d * (h * ring_r * r(0.6, 1.0))
            s = h * 0.18 * (0.85 + r(0, 0.3))
            lobe(c, s, s * 0.95, s * 1.05, M['beech_leaf'], M['beech_leaf2'], fw, lat)
    lobe(crown + UP * (h * 0.42), h * 0.20, h * 0.19, h * 0.24,
         M['beech_leaf'], M['beech_leaf2'], fw, lat)   # closes the oval at the top
    for k in range(4):
        a = k * math.pi / 2 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.10, d * (trunk_r * 3.4) - UP * 0.04],
             [(trunk_r * 0.75, trunk_r * 0.75), (0.02, 0.02)], M['beech_bark'], UP, seg=6)


def build_poplar(idx, fw, M):
    # research: Lombardy poplar reads as a narrow column, roughly five times
    # taller than it is wide, its branches held close and upright against the
    # trunk instead of spreading -- the opposite silhouette of oak or maple
    r = rng(idx * 71 + 13)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 5.6 + r(0.0, 1.8)
    width = (h / 5.0) * (0.85 + r(0.0, 0.3))
    lean = fw * r(-0.04, 0.04) + lat * r(-0.04, 0.04)  # almost no lean -- stays a column
    trunk_r = 0.075 + h * 0.008
    tube('trunk', [UP * -0.05, UP * (h * 0.5) + lean * 0.3, UP * (h * 0.95) + lean * 0.6],
         [(trunk_r * 1.4, trunk_r * 1.4), (trunk_r, trunk_r), (trunk_r * 0.6, trunk_r * 0.6)],
         M['poplar_bark'], lat, seg=7)
    leaf = M['poplar_leaf'] if idx % 2 else M['poplar_leaf2']
    tiers = 8 + int(r(0, 3))
    for k in range(tiers):
        t = 0.20 + 0.78 * k / (tiers - 1.0)
        cz = UP * (h * t) + lean * t
        rad = width * 0.5 * (0.7 + 0.3 * math.sin(t * math.pi)) * (0.85 + r(0.0, 0.3))
        for j in range(3):
            a = j * 2 * math.pi / 3 + r(0.0, 0.8) + k * 0.5
            d = Vector((math.cos(a), math.sin(a), 0.0))
            c = cz + d * (rad * r(0.5, 1.0))
            s = width * 0.30 * (0.8 + r(0.0, 0.3))
            lobe(c, s, s * 0.9, s * 1.1, M['poplar_leaf'], M['poplar_leaf2'], fw, lat)
    for k in range(3):
        a = k * 2 * math.pi / 3 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.08, d * (trunk_r * 2.8) - UP * 0.04],
             [(trunk_r * 0.65, trunk_r * 0.65), (0.02, 0.02)], M['poplar_bark'], UP, seg=6)


def build_willow(idx, fw, M):
    # research: willow's tell is a crown that hangs *below* the branch line --
    # long shoots arc up from the head and fall past their own base, and the
    # whole tree leans as if reaching for water, unlike any upright crown here
    r = rng(idx * 83 + 31)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 3.8 + r(0.0, 1.2)
    lean = fw * r(0.10, 0.30) + lat * r(-0.12, 0.12)   # pronounced lean toward water
    trunk_r = 0.10 + h * 0.015
    head = h * 0.55
    tube('trunk', [UP * -0.05, UP * (head * 0.5) + lean * 0.3, UP * head + lean * 0.6],
         [(trunk_r * 1.6, trunk_r * 1.6), (trunk_r * 1.1, trunk_r * 1.1),
          (trunk_r * 0.8, trunk_r * 0.8)], M['willow_bark'], lat, seg=8)
    leaf = M['willow_leaf'] if idx % 2 else M['willow_leaf2']
    head_c = UP * head + lean * 0.6
    shoots = 6 + int(r(0, 3))
    for k in range(shoots):
        a = k * 2 * math.pi / shoots + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        peak = head_c + d * (h * 0.08) + UP * (h * r(0.02, 0.08))  # only just clears the head
        droop = h * (0.34 + r(0.0, 0.22))
        tip = peak + d * (h * 0.05) - UP * droop        # falls well below head_c -- below the branch line
        tube('shoot', [head_c, peak, tip],
             [(0.022, 0.022), (0.014, 0.014), (0.006, 0.006)], M['willow_bark'], lat, seg=4)
        s = h * 0.11 * (0.8 + r(0.0, 0.3))
        lobe(peak, s * 0.7, s * 0.6, s * 0.55, M['willow_leaf'], M['willow_leaf2'], fw, lat)
        mid = peak.lerp(tip, 0.55)
        lobe(mid, s * 0.85, s * 0.72, s * 0.62, M['willow_leaf'], M['willow_leaf2'], fw, lat)
        lobe(tip, s, s * 0.9, s * 0.8, M['willow_leaf'], M['willow_leaf2'], fw, lat)
    for k in range(3):
        a = k * 2 * math.pi / 3 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.08, d * (trunk_r * 3.0) - UP * 0.04],
             [(trunk_r * 0.7, trunk_r * 0.7), (0.02, 0.02)], M['willow_bark'], UP, seg=6)


def build_maple(idx, fw, M):
    # research: maple reads by a vase/goblet silhouette -- a handful of major
    # limbs forking low and fanning outward before curving back up and inward
    # near the top, so the crown is widest above head height and narrows
    # again at the very top, unlike oak's flat wide spread or beech's oval
    r = rng(idx * 97 + 53)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 4.0 + r(0.0, 1.3)
    lean = fw * r(-0.08, 0.08) + lat * r(-0.08, 0.08)
    trunk_r = 0.11 + h * 0.016
    fork = h * 0.32
    tube('trunk', [UP * -0.05, UP * (fork * 0.6), UP * fork + lean * 0.2],
         [(trunk_r * 1.6, trunk_r * 1.6), (trunk_r * 1.15, trunk_r * 1.15),
          (trunk_r, trunk_r)], M['maple_bark'], lat, seg=8)
    leaf = M['maple_leaf'] if idx % 2 else M['maple_leaf2']
    limbs = 4 + int(r(0, 2.4))
    base = UP * fork + lean * 0.2
    for k in range(limbs):
        a = k * 2 * math.pi / limbs + r(0.0, 0.6)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        mid = base + out * (h * 0.20) + UP * (h * 0.20)
        top = base + out * (h * 0.10) + UP * (h * 0.44)  # curves back in near the top -- vase, not spoke
        tube('limb', [base, mid, top],
             [(trunk_r * 0.75, trunk_r * 0.75), (trunk_r * 0.45, trunk_r * 0.45),
              (trunk_r * 0.22, trunk_r * 0.22)], M['maple_bark'], lat, seg=6)
        s = h * 0.19 * (0.85 + r(0.0, 0.3))
        lobe(top + out * 0.03, s, s * 0.95, s * 0.85, M['maple_leaf'], M['maple_leaf2'], fw, lat)
    for k in range(4):
        a = k * math.pi / 2 + r(0.0, 0.6)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        c = base + UP * (h * 0.46) + d * (h * 0.14)
        s = h * 0.17 * (0.85 + r(0.0, 0.3))
        lobe(c, s, s * 0.95, s * 0.8, M['maple_leaf'], M['maple_leaf2'], fw, lat)
    for k in range(4):
        a = k * math.pi / 2 + r(0.0, 0.7)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.10, d * (trunk_r * 3.4) - UP * 0.04],
             [(trunk_r * 0.75, trunk_r * 0.75), (0.02, 0.02)], M['maple_bark'], UP, seg=6)


def build_broadleaf(idx, fw, M):
    r = rng(idx * 13 + 11)
    lat = Vector((-fw.y, fw.x, 0.0))
    h = 3.0 + r(0.0, 1.2)
    lean = fw * r(-0.16, 0.16) + lat * r(-0.16, 0.16)
    trunk_r = 0.10 + h * 0.014
    fork = h * 0.44
    tube('trunk', [UP * -0.05, UP * (fork * 0.6) + lean * 0.25, UP * fork + lean * 0.45],
         [(trunk_r * 1.6, trunk_r * 1.6), (trunk_r, trunk_r), (trunk_r * 0.8, trunk_r * 0.8)],
         M['bark'], lat, seg=8)
    leaf = M['leaf'] if idx % 2 else M['leaf2']
    crown = UP * (h * 0.80) + lean
    limbs = 3 + int(r(0, 2.4))
    for k in range(limbs):
        a = k * 2 * math.pi / limbs + r(0.0, 0.8)
        d = Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 1.0)).normalized()
        tip = UP * fork + lean * 0.45 + d * (h * 0.34)
        tube('limb', [UP * fork + lean * 0.45, tip],
             [(trunk_r * 0.7, trunk_r * 0.7), (trunk_r * 0.3, trunk_r * 0.3)],
             M['bark'], lat, seg=6)
        ball('leafmass', tip + d * 0.10, h * 0.20 * (0.8 + r(0, 0.5)),
             h * 0.19 * (0.8 + r(0, 0.5)), h * 0.16 * (0.8 + r(0, 0.5)), leaf, fw, lat)
    ball('crown', crown, h * 0.30, h * 0.28, h * 0.22, leaf, fw, lat)
    for k in range(4):
        a = k * math.pi / 2 + r(0.0, 0.7)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        tube('root', [UP * 0.10, d * (trunk_r * 3.2) - UP * 0.04],
             [(trunk_r * 0.7, trunk_r * 0.7), (0.02, 0.02)], M['bark'], UP, seg=6)


def build_berry(idx, fw, M):
    r = rng(idx * 17 + 5)
    lat = Vector((-fw.y, fw.x, 0.0))
    n = 4 + int(r(0, 2.4))
    for k in range(n):
        a = k * 2 * math.pi / n + r(0.0, 0.5)
        c = Vector((math.cos(a) * r(0.10, 0.30), math.sin(a) * r(0.10, 0.30),
                    r(0.24, 0.42)))
        rad = r(0.20, 0.30)
        ball('bush', c, rad, rad * 0.94, rad * 0.82, M['bush'], fw, lat)
    for k in range(18):                              # the berries themselves
        a = r(0.0, 6.283)
        rr = r(0.26, 0.46)                           # weiter aussen: liegen auf
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, r(0.24, 0.64)))
        ball('berry', c, 0.058, 0.058, 0.058, M['berry'], fw, lat)


# ---------------------------------------------------------------------------
# The village square.
#
# What stands round the town centre where the idle residents gather: the camp
# fire itself with a pot slung over it, a bench to sit on and the firewood the
# fire is fed from. Everything a real village square had and nothing it did
# not -- a well and a market cross are buildings in this game already.
#
# The fire is the one prop in this file whose columns are not variants. They
# are frames of a loop: the flames grow, lean and shrink over six steps and
# then start again, and drawSquareProps in src/render_square.js walks them off
# the clock. So every column must be the same fire -- same stones, same logs,
# same pot -- with only the flames moved, which is why the pit is built from a
# fixed seed and only the flames read `idx`.
# ---------------------------------------------------------------------------
CAMPFIRE_FRAMES = 6


def _square_mats():
    return dict(
        stone=v.bb.tex_mat('sq_stone', 'stone', (0.34, 0.32, 0.29)),
        log=v.bb.tex_mat('sq_log', 'darkwood', (0.21, 0.14, 0.09)),
        charred=v.bb.tex_mat('sq_charred', 'sooty', (0.12, 0.10, 0.09)),
        ash=v.bb.tex_mat('sq_ash', 'sooty', (0.42, 0.40, 0.38)),
        ember=v.bb.mat('sq_ember', (0.86, 0.22, 0.03), 0.7, emit=0.8),
        flame=v.bb.mat('sq_flame', (0.92, 0.26, 0.03), 0.6, emit=0.7),
        flame2=v.bb.mat('sq_flame2', (1.00, 0.60, 0.10), 0.6, emit=1.0),
        iron=v.bb.mat('sq_iron', (0.16, 0.15, 0.15), 0.55),
        pole=v.bb.tex_mat('sq_pole', 'timber', (0.44, 0.33, 0.20)),
    )


def build_campfire(idx, fw, M):
    lat = Vector((-fw.y, fw.x, 0.0))
    S = _square_mats()
    r = rng(31)                          # the pit: identical in every frame

    # ring of stones, set close so the fire cannot creep out of it
    n = 11
    for k in range(n):
        a = k * 2 * math.pi / n
        rr = 0.62 + r(-0.03, 0.03)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, r(0.02, 0.06)))
        sx = r(0.09, 0.13)
        ball('stone', c, sx, sx * r(0.7, 0.95), sx * r(0.6, 0.8), S['stone'], fw, lat)

    # bed of ash with embers glowing through it
    tube('ash', [UP * 0.0, UP * 0.10], [(0.60, 0.60), (0.48, 0.48)],
         S['ash'], lat, seg=14, round0=False, round1=False)
    for k in range(9):
        a = r(0.0, 6.283)
        rr = r(0.0, 0.42)
        ball('ember', Vector((math.cos(a) * rr, math.sin(a) * rr, 0.11)),
             0.07, 0.07, 0.035, S['ember'], fw, lat)

    # four logs leaning into a cone, their inner ends burnt through
    for k in range(4):
        a = k * math.pi / 2 + 0.5
        base = Vector((math.cos(a) * 0.52, math.sin(a) * 0.52, 0.05))
        tip = Vector((math.cos(a) * 0.10, math.sin(a) * 0.10, 0.56))
        mid = base.lerp(tip, 0.55)
        tube('log', [base, mid, tip], [(0.09, 0.09), (0.08, 0.08), (0.05, 0.05)],
             S['log'], lat, seg=8)
        tube('char', [mid, tip], [(0.081, 0.081), (0.052, 0.052)],
             S['charred'], lat, seg=8, round0=False)

    # flames: four tongues on the same loop, each a beat behind the last, so
    # the fire never freezes into one shape mid-cycle
    ph = idx / float(CAMPFIRE_FRAMES)
    for k in range(4):
        a = k * math.pi / 2 + 0.9
        beat = ph * 2 * math.pi + k * 1.9
        h = 0.52 + 0.20 * math.sin(beat)
        sway = 0.18 * math.sin(beat * 0.5 + k)
        foot = Vector((math.cos(a) * 0.17, math.sin(a) * 0.17, 0.10))
        top = foot + Vector((math.cos(a + 1.2) * sway, math.sin(a + 1.2) * sway, h))
        waist = foot.lerp(top, 0.45)
        tube('flame', [foot, waist, top],
             [(0.11, 0.11), (0.07, 0.07), (0.01, 0.01)],
             S['flame'], lat, seg=8, round0=False)
    # a smaller, hotter core so the fire is not one flat orange shape
    core_h = 0.34 + 0.10 * math.sin(ph * 2 * math.pi)
    tube('core', [UP * 0.10, UP * (0.10 + core_h * 0.5), UP * (0.10 + core_h)],
         [(0.14, 0.14), (0.08, 0.08), (0.01, 0.01)],
         S['flame2'], lat, seg=8, round0=False)

    # tripod with the pot the village's soup hangs in
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.4
        tube('tripod', [Vector((math.cos(a) * 0.62, math.sin(a) * 0.62, 0.0)),
                        Vector((math.cos(a) * 0.05, math.sin(a) * 0.05, 1.18))],
             [(0.035, 0.035), (0.024, 0.024)], S['pole'], lat, seg=6)
    tube('chain', [UP * 1.16, UP * 0.94], [(0.011, 0.011), (0.011, 0.011)],
         S['iron'], lat, seg=6)
    tube('pot', [UP * 0.94, UP * 0.80, UP * 0.66],
         [(0.09, 0.09), (0.20, 0.20), (0.15, 0.15)], S['iron'], lat, seg=12)
    tube('rim', [UP * 0.92, UP * 0.96], [(0.185, 0.185), (0.185, 0.185)],
         S['iron'], lat, seg=12, round0=False, round1=False)


def build_logbench(idx, fw, M):
    """A trunk split flat side up on two chocks, and the odd stool beside it."""
    lat = Vector((-fw.y, fw.x, 0.0))
    S = _square_mats()
    r = rng(idx * 13 + 3)
    half = 0.95 + r(0.0, 0.35)                       # bench half-length
    seat = 0.38 + r(0.0, 0.06)
    a = Vector((-half, 0.0, seat))
    b = Vector((half, 0.0, seat))
    tube('seat', [a, b], [(0.16, 0.11), (0.16, 0.11)], S['log'], UP, seg=10)
    for sgn in (-1, 1):                              # chocks holding it up
        c = Vector((sgn * half * 0.62, 0.0, 0.0))
        tube('chock', [c, c + UP * seat],
             [(0.15, 0.15), (0.13, 0.13)], S['log'], lat, seg=8, round1=False)
    if idx % 2:                                      # a stump pulled up to it
        c = Vector((half * 0.4 + r(0.5, 0.8), r(0.55, 0.85), 0.0))
        tube('stool', [c, c + UP * (0.34 + r(0.0, 0.05))],
             [(0.19, 0.19), (0.18, 0.18)], S['log'], lat, seg=10, round1=False)


def build_woodpile(idx, fw, M):
    """Split firewood stacked for the fire, with the axe left in the block."""
    lat = Vector((-fw.y, fw.x, 0.0))
    S = _square_mats()
    r = rng(idx * 29 + 11)
    rows = 3 + idx % 2
    for row in range(rows):
        n = 5 - row // 2
        for k in range(n):
            y = (k - (n - 1) / 2.0) * 0.19 + r(-0.02, 0.02)
            z = 0.11 + row * 0.19
            ln = 0.42 + r(0.0, 0.10)
            tube('billet', [Vector((-ln, y, z)), Vector((ln, y, z))],
                 [(0.09, 0.09), (0.09, 0.09)], S['log'], UP, seg=7)
    if idx % 2 == 0:                                 # chopping block and axe
        c = Vector((r(0.9, 1.1), r(-0.9, -0.6), 0.0))
        tube('block', [c, c + UP * 0.46], [(0.26, 0.26), (0.25, 0.25)],
             S['log'], lat, seg=12, round1=False)
        haft_b = c + UP * 0.44
        haft_t = haft_b + Vector((0.10, 0.34, 0.62))
        tube('haft', [haft_b, haft_t], [(0.030, 0.030), (0.034, 0.034)],
             S['pole'], lat, seg=6)
        tube('head', [haft_t - Vector((0.02, 0.06, 0.11)),
                      haft_t + Vector((0.02, 0.06, 0.02))],
             [(0.055, 0.11), (0.045, 0.13)], S['iron'], lat, seg=6)


# ---------------------------------------------------------------------------
# deposits
# ---------------------------------------------------------------------------
# research: no builder-game shows worked clay or sand as a heap. Anno 1800's
# clay pit is a terraced wanne cut into the turf with a spoil lip round it;
# Manor Lords' mining pit is an irregular hollow with the aushub thrown up on
# one side; Farthest Frontier's clay deposit is a small crater of wet, cracked
# red clay inside an earth wall. A pile is what you get *out* of the ground, so
# a pile standing on the ground reads as something a cart dropped there.
#
# The two split the way the real workings do: clay is dug flaechig in terraces
# and holds water at the bottom, while a sand pit is worked at one steep face
# with a rutschkegel of loose sand at its foot and -- per de.wikipedia
# "Sandgrube" -- does not fill with groundwater the way clay and gravel pits
# do. So: clay is round, dark, wet, stepped; sand is pale, dry, one open wall.
DEPOSITS = {
    'stone':     dict(rock=(0.62, 0.62, 0.66), vein=(0.80, 0.80, 0.86), form='boulder'),
    'clay':      dict(rock=(0.46, 0.20, 0.11), vein=(0.66, 0.34, 0.19), form='pit',
                      depth=0.50, wet=(0.10, 0.08, 0.06)),
    'sand':      dict(rock=(0.70, 0.60, 0.39), vein=(0.88, 0.81, 0.60), form='pit',
                      depth=0.54, face=True),
    'coal':      dict(rock=(0.17, 0.16, 0.15), vein=(0.34, 0.33, 0.31), form='boulder'),
    'ironore':   dict(rock=(0.44, 0.34, 0.28), vein=(0.62, 0.33, 0.20), form='boulder'),
    'copperore': dict(rock=(0.42, 0.32, 0.24), vein=(0.24, 0.60, 0.48), form='boulder'),
    'goldore':   dict(rock=(0.44, 0.39, 0.24), vein=(0.86, 0.72, 0.24), form='boulder'),
}


def _wobbler(r, amp=0.075):
    """One outline shared by every ring of a pit.

    Each ring wobbling on its own seed would stack into a heap of wavy circles;
    driving them all from the same three harmonics makes them wobble together,
    which is what reads as one hole dug by hand.
    """
    ph = [r(0.0, 6.283) for _ in range(3)]

    def w(a):
        return 1.0 + amp * (math.sin(a * 2 + ph[0]) * 0.50
                            + math.sin(a * 3 + ph[1]) * 0.32
                            + math.sin(a * 5 + ph[2]) * 0.18)
    return w


def _basin(name, profile, wob, material, seg=26, deep=None):
    """Loft concentric rings into a dish.

    `profile` runs from the outside in as (radius, z) pairs; a final radius of
    zero closes the surface at the centre, anything above it leaves a ring.
    `deep` scales the drop by angle, which is what turns an even bowl into a
    pit worked at one steep face with a ramp opposite it.
    """
    verts, faces, rings = [], [], []
    for rad, z in profile:
        if rad <= 1e-4:
            rings.append([len(verts)])
            verts.append((0.0, 0.0, z))
            continue
        idx = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            zz = z * (deep(a) if (deep and z < 0.0) else 1.0)
            k = rad * wob(a)
            idx.append(len(verts))
            verts.append((math.cos(a) * k, math.sin(a) * k, zz))
        rings.append(idx)
    for o, n in zip(rings, rings[1:]):
        if len(n) == 1:
            for i in range(len(o)):
                faces.append((o[i], o[(i + 1) % len(o)], n[0]))
        else:
            for i in range(len(o)):
                j = (i + 1) % len(o)
                faces.append((o[i], o[j], n[j], n[i]))
    return v.smooth_mesh(name, verts, faces, material)


def _apron_mat(name, inner, outer, r0, r1):
    """Trodden earth that fades into the grass instead of ending at a line.

    Two things kill the collar's hard ellipse. The colour runs from bare earth
    at the pit edge to a green-shifted, grass-dirtied tone at the outside, so
    the far end of the ramp is already most of the way to the terrain it sits
    on; and the alpha runs out over the same span, so the last few pixels
    dissolve into whatever the sprite is composited onto. That second half is
    the one that matters -- a fade painted in colour still has an edge, an
    alpha ramp has none, and the ramp works over grass, dirt and sand alike
    without the sprite ever knowing which it landed on.
    """
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.92
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.10

    co = nt.nodes.new('ShaderNodeTexCoord')          # radius in object space
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(co.outputs['Object'], sep.inputs['Vector'])
    ln = nt.nodes.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    comb = nt.nodes.new('ShaderNodeCombineXYZ')      # drop z: a flat radius
    nt.links.new(sep.outputs['X'], comb.inputs['X'])
    nt.links.new(sep.outputs['Y'], comb.inputs['Y'])
    nt.links.new(comb.outputs['Vector'], ln.inputs[0])

    def ramp(lo, hi):
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.clamp = True
        mr.inputs['From Min'].default_value = lo
        mr.inputs['From Max'].default_value = hi
        nt.links.new(ln.outputs['Value'], mr.inputs['Value'])
        return mr

    # a little noise on both ramps, so the fade frays rather than banding
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 9.0
    noise.inputs['Detail'].default_value = 5.0
    nt.links.new(co.outputs['Object'], noise.inputs['Vector'])
    grain = nt.nodes.new('ShaderNodeMapRange')
    grain.inputs['From Min'].default_value = 0.0
    grain.inputs['From Max'].default_value = 1.0
    grain.inputs['To Min'].default_value = -0.12
    grain.inputs['To Max'].default_value = 0.12
    nt.links.new(noise.outputs['Fac'], grain.inputs['Value'])

    tint = ramp(r0, r1)
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs['Color1'].default_value = tuple(inner) + (1.0,)
    mix.inputs['Color2'].default_value = tuple(outer) + (1.0,)
    nt.links.new(tint.outputs['Result'], mix.inputs['Fac'])
    nt.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])

    fade = ramp(r0, r1)
    fade.inputs['To Min'].default_value = 1.0
    fade.inputs['To Max'].default_value = 0.0
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'ADD'
    nt.links.new(fade.outputs['Result'], add.inputs[0])
    nt.links.new(grain.outputs['Result'], add.inputs[1])
    clamp = nt.nodes.new('ShaderNodeClamp')
    nt.links.new(add.outputs['Value'], clamp.inputs['Value'])
    nt.links.new(clamp.outputs['Result'], bsdf.inputs['Alpha'])

    try:                                             # EEVEE Next
        m.surface_render_method = 'BLENDED'
    except (AttributeError, TypeError):
        m.blend_method = 'BLEND'
    try:
        m.use_transparent_shadow = False
    except AttributeError:
        pass
    return m


def _tufts(r, w, r0, r1, n=20):
    """Grass standing in the disturbed ground round the rim.

    The alpha ramp softens the edge but leaves it a clean oval. Blades poking
    up through the last of the trodden earth are what stops it reading as a
    stamped decal -- a dozen of them are three green pixels each at tile size,
    which is exactly the amount of noise the outline wants.
    """
    blade = v.bb.mat('dp_tuft', (0.26, 0.40, 0.16), 0.9)
    for k in range(n):
        a = r(0.0, 6.283)
        rr = w * r(r0, r1)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, -0.01))
        h = r(0.07, 0.13)
        lean = Vector((r(-0.05, 0.05), r(-0.05, 0.05), 0.0))
        tube('tuft', [c, c + lean + UP * h],
             [(0.045, 0.036), (0.006, 0.005)], blade, UP, seg=5, round0=False)


def build_pit(spec, idx, r, fw, lat, grit, vein):
    """A working dug into the ground, not a heap standing on it.

    The apron matters as much as the hole: the sprite is composited onto flat
    terrain, so without a collar of trodden earth around it the pit would be a
    bowl-shaped hole cut out of the grass with nothing to explain it. The
    collar is a separate mesh from the interior on purpose -- the seam between
    the two meshes is where the shading breaks, and that break is the rim.

    The apron's width is not a taste decision. The camera sits 30 degrees above
    the horizon, so anything at depth d is hidden behind the ground only if the
    apron reaches 1.73*d past it on the near side -- otherwise the outside of
    the funnel shows under the near rim and the pit reads as a flower pot
    standing on the grass. That is also why the hole stays shallow: every unit
    of depth costs nearly two units of apron.
    """
    w = r(0.98, 1.10) * (1.0 + idx * 0.035)
    depth = spec['depth'] * r(0.92, 1.10)
    wob = _wobbler(r)
    face = spec.get('face')

    # The apron reaches a good way further than the 1.73*d rule needs, because
    # the last third of it is the fade: full earth out to the old edge, then a
    # skirt that thins to nothing. The extra width costs no silhouette.
    out = (1.40 if face else 1.32) + 0.34
    # the collar takes its tone from what is dug out of it: a sand working
    # throws pale sandy soil about, a clay one dark red spoil. One brown for
    # both put a red-brown ring round the white sand pit that read as a halo.
    inner, outer = ((0.34, 0.30, 0.20), (0.24, 0.25, 0.15)) if face else                    ((0.25, 0.19, 0.12), (0.20, 0.21, 0.12))
    earth = _apron_mat('dp_apron_%s' % ('sand' if face else 'clay'),
                       inner, outer, w * 1.05, w * out)
    _basin('apron', [(w * out, -0.035), (w * (out - 0.22), -0.02),
                     (w * 1.10, 0.02), (w * 0.91, 0.08), (w * 0.80, 0.02)],
           wob, earth, seg=34)

    if face:
        # a sand pit is worked at one wall: the ramp side barely drops, the
        # face side takes the full depth. Two close-set ledges in the profile
        # stand in for the bedding lines that make a sand wall read as sand.
        fa = math.atan2(fw.y, fw.x) + math.pi + r(-0.5, 0.5)

        def deep(a):
            return 0.58 + 0.42 * (0.5 + 0.5 * math.cos(a - fa)) ** 1.4
        # walls and floor are two meshes with two tones on purpose. A sand
        # pit lit evenly is a pale blob: the sky fills a shallow dish and
        # nothing says "hole". Sunlit dry sand on the walls against damp,
        # shaded sand on the sohle gives the same dark centre that the water
        # gives the clay pit, which is what the eye reads as depth at 40 px.
        wall = v.bb.tex_mat('dp_wall_sand', 'sooty', (0.70, 0.62, 0.42))
        sohle = v.bb.tex_mat('dp_floor_sand', 'sooty', (0.27, 0.23, 0.16))
        _basin('pit', [(w * 0.80, 0.02), (w * 0.74, -depth * 0.36),
                       (w * 0.70, -depth * 0.42), (w * 0.64, -depth * 0.70)],
               wob, wall, deep=deep)
        _basin('sohle', [(w * 0.64, -depth * 0.70), (w * 0.48, -depth),
                         (0.0, -depth)], wob, sohle, deep=deep)
        # the rutschkegel of loose sand shed from the foot of the face. Flat
        # and wide, not a cone: a peaked heap in the middle of the hole is the
        # very pile this pass set out to get rid of.
        for k in range(2):
            a = fa + (k - 0.5) * 0.80
            rr = w * r(0.42, 0.50)
            c = Vector((math.cos(a) * rr, math.sin(a) * rr, -depth * 0.98))
            tube('talus', [c, c + UP * r(0.07, 0.10)],
                 [(w * 0.28, w * 0.18), (w * 0.10, w * 0.06)], wall, lat,
                 seg=10, round0=False)
    else:
        # clay is dug flaechig, so the whole ring steps down twice
        prof = [(w * 0.80, 0.02), (w * 0.72, -depth * 0.44),
                (w * 0.63, -depth * 0.50), (w * 0.52, -depth * 0.94),
                (w * 0.46, -depth), (0.0, -depth)]
        _basin('pit', prof, wob, grit)
        # the water that always stands in the bottom of a clay working
        pond = v.bb.mat('dp_pond', spec['wet'], 0.16)
        _basin('pond', [(w * 0.44, -depth + 0.03), (0.0, -depth + 0.03)],
               wob, pond)
        for k in range(3):                          # cut lumps left on the tread
            a = r(0.0, 6.283)
            rr = r(0.56, 0.66) * w
            s = r(0.06, 0.10)
            ball('lump', Vector((math.cos(a) * rr, math.sin(a) * rr,
                                 -depth * 0.47 + s * 0.6)),
                 s, s * 0.85, s * 0.62, grit, fw, lat, seg=6, rings=3)

    if not face:
        # a plank down the wall, the one thing that gives the hole a scale. The
        # sand pit goes without: against pale sand the dark board is a smudge,
        # and the ramp side it would lie on is already walkable.
        ra = r(0.0, 6.283)
        dirv = Vector((math.cos(ra), math.sin(ra), 0.0))
        plank = v.bb.tex_mat('dp_plank', 'darkwood', (0.26, 0.19, 0.12))
        tube('plank', [dirv * (w * 0.74) + UP * 0.04,
                       dirv * (w * 0.30) + UP * (-depth * 0.90 + 0.03)],
             [(0.070, 0.016), (0.070, 0.016)], plank,
             Vector((-dirv.y, dirv.x, 0.0)), seg=6, round0=False, round1=False)

    _tufts(r, w, 0.96, out - 0.12)

    sa = r(0.0, 6.283)                              # aushub thrown up outside
    for k in range(3):
        a = sa + (k - 1) * 0.52 + r(-0.22, 0.22)
        rr = w * r(0.92, 1.14)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.02))
        s = r(0.08, 0.14)
        ball('spoil', c + UP * (s * 0.30), s * 1.6, s * 1.15, s * 0.50,
             grit, fw, lat, seg=7, rings=4)


def build_deposit(kind, idx, fw, M):
    """Boulders are angular and stacked; clay and sand are dug pits."""
    spec = DEPOSITS[kind]
    rock = v.bb.tex_mat('dp_rock_%s' % kind, 'stone', spec['rock'])
    vein = v.bb.mat('dp_vein_%s' % kind, spec['vein'], 0.35)
    grit = v.bb.tex_mat('dp_grit_%s' % kind, 'sooty', spec['rock'])
    r = rng(idx * 23 + sum(ord(c) for c in kind) * 7)
    lat = Vector((-fw.y, fw.x, 0.0))

    if spec['form'] == 'pit':
        build_pit(spec, idx, r, fw, lat, grit, vein)
        return

    n = 3 + int(r(0, 2.4))
    for k in range(n):                               # a cluster of angular blocks
        a = k * 2 * math.pi / n + r(0.0, 0.7)
        rr = r(0.0, 0.52)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.0))
        s = r(0.34, 0.62) * (1.25 if k == 0 else 1.0)
        b = ball('block', c + UP * (s * 0.62), s, s * r(0.72, 1.0), s * r(0.60, 0.92),
                 rock, fw, lat, seg=7, rings=4)
        b.rotation_euler = (r(-0.2, 0.2), r(-0.2, 0.2), r(0.0, 3.14))
        for j in range(2):                           # the ore showing in the face
            aa = r(0.0, 6.283)
            p = c + UP * (s * 0.62) + Vector((math.cos(aa) * s * 0.55,
                                              math.sin(aa) * s * 0.55, r(0.0, s * 0.4)))
            ball('vein', p, s * 0.20, s * 0.16, s * 0.10, vein, fw, lat, seg=6, rings=3)
    for k in range(6):                               # chippings at the foot
        a = r(0.0, 6.283)
        rr = r(0.55, 0.95)
        ball('chip', Vector((math.cos(a) * rr, math.sin(a) * rr, 0.045)),
             0.075, 0.065, 0.045, rock, fw, lat, seg=6, rings=3)


PROPS = {
    'tree':      (build_spruce, 5),     # fallback name stays -- now a spruce build
    'treeleaf':  (build_broadleaf, 4),
    'birch':     (build_birch, 5),
    'oak':       (build_oak, 5),
    'pine':      (build_pine, 5),
    'beech':     (build_beech, 5),
    'poplar':    (build_poplar, 4),
    'willow':    (build_willow, 4),
    'maple':     (build_maple, 5),
    # columns are decay stages / chopping stages, not random variants
    'snag':      (build_snag, 4),
    'felled':    (build_felled, 4),
    'berry':     (build_berry, 4),
    # the village square. campfire's columns are animation frames, the other
    # two are ordinary variants.
    'campfire':  (build_campfire, CAMPFIRE_FRAMES),
    'logbench':  (build_logbench, 4),
    'woodpile':  (build_woodpile, 3),
}
for _k in DEPOSITS:
    PROPS[_k] = ((lambda kk: (lambda i, fw, M: build_deposit(kk, i, fw, M)))(_k), 4)


def _write_manifest(out_dir, entries):
    mpath = os.path.join(out_dir, 'manifest.json')
    prev = {}
    if os.path.exists(mpath):
        with open(mpath, 'r', encoding='utf-8') as fh:
            prev = json.load(fh)
    prev.setdefault('prop', {}).update(entries)
    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(prev, fh, indent=1)
    return len(prev['prop'])


def main():
    args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
            if not a.startswith('-')]
    dry = '--manifest-only' in sys.argv
    want = set(args)
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TREE_DIR, exist_ok=True)
    info = {}          # assets/units -- deposits, berries, unmoved tree keys
    tree_info = {}      # assets/trees -- species rewritten to the new standard

    for name, (fn, variants) in PROPS.items():
        if want and name not in want:
            continue
        is_tree = name in TREE_KEYS
        out_dir = TREE_DIR if is_tree else OUT_DIR
        sheet = 'prop_' + name
        entry = render_sheet(
            sheet, lambda t, n=variants: min(n - 1, int(t * n)), variants, out_dir,
            None, dry,
            builder=lambda idx, fw, M, team, kit, f=fn: f(idx, fw, _mats()),
            team=name not in NO_TEAM)
        entry.update(sheet=sheet, variants=variants)
        (tree_info if is_tree else info)[name] = entry
        print('PROP %s fertig (%d Varianten) -> %s' % (name, variants, out_dir))

        if not dry:
            # A tree's team sheet is dead weight -- drop any left from an
            # earlier render so the folder does not keep shipping it.
            stale_team = os.path.join(out_dir, 'prop_%s_team.png' % name)
            if name in NO_TEAM and os.path.exists(stale_team):
                os.remove(stale_team)

        if is_tree and not dry:
            # A species that just moved to assets/trees/ leaves a stale copy
            # behind in assets/units/ -- shipping both is how the old one
            # ends up loaded.
            for suffix in ('.png', '_team.png'):
                stale = os.path.join(OUT_DIR, 'prop_%s%s' % (name, suffix))
                if os.path.exists(stale):
                    os.remove(stale)

    if info:
        n = _write_manifest(OUT_DIR, info)
        print('MANIFEST %d Requisiten (units)' % n)
    if tree_info:
        n = _write_manifest(TREE_DIR, tree_info)
        print('MANIFEST %d Baeume (trees)' % n)

    # Drop any moved species out of the old units manifest too, or the
    # client's unit-sheet fallback still offers the stale entry.
    upath = os.path.join(OUT_DIR, 'manifest.json')
    if os.path.exists(upath):
        with open(upath, 'r', encoding='utf-8') as fh:
            prev = json.load(fh)
        moved = [k for k in TREE_KEYS if k in prev.get('prop', {})]
        if moved:
            for k in moved:
                del prev['prop'][k]
            with open(upath, 'w', encoding='utf-8') as fh:
                json.dump(prev, fh, indent=1)
            print('MANIFEST bereinigt: %s aus assets/units entfernt' % ', '.join(moved))


if __name__ == '__main__':
    main()
