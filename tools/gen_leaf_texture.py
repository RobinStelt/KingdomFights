# ---------------------------------------------------------------------------
# gen_leaf_texture.py - bakes a small leaf-sprig texture (RGBA, transparent
# background) for one tree species, straight through Blender's image pixel
# API rather than rendering geometry. That gives exact, deterministic alpha
# at the leaf edge -- no render-engine sampling noise to fight, no risk of a
# black or white fringe -- and it runs in a couple of seconds.
#
#   blender --background --factory-startup --python tools/gen_leaf_texture.py -- birch
#
# The PNG is a real art asset, committed under tools/textures/ alongside the
# rest of the modelling pipeline's inputs (not assets/, which is what ships
# to the client -- this texture is only ever baked into the offline sprite
# render, same as a bark node-graph never leaves the Blender process).
#
# blender_props.py loads the result onto small double-sided cards hung at
# twig tips (see leaf_card / leaf_card_cluster there). Every species after
# birch gets its own leaf shape through the same two-part path: a width
# profile function here, an entry in LEAF_PROFILES, nothing else changes.
# ---------------------------------------------------------------------------
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, 'textures')


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def birch_profile(s):
    """Half-width at position s in [0,1] along the leaf's length (0 = base,
    1 = tip): an oval tapering to a point, doubly serrated -- a coarse tooth
    riding on a finer one, which is the actual tell of a birch leaf up close,
    not just its silhouette."""
    if s <= 0.0:
        return 0.0
    base = math.sin(math.pi * min(1.0, s) ** 0.85)
    coarse = 1.0 + 0.075 * math.sin(2 * math.pi * s * 9.0)
    fine = 1.0 + 0.035 * math.sin(2 * math.pi * s * 27.0 + 1.3)
    tip = _smooth(1.0 - max(0.0, (s - 0.86) / 0.14))    # pulls to a point
    return max(0.0, base * coarse * fine * (0.15 + 0.85 * tip))


LEAF_PROFILES = {'birch': birch_profile}


def _blend(dst, rgb, a):
    """Straight (non-premultiplied) alpha-over of one leaf onto the canvas
    so far, so overlapping leaves read as separate layered shapes."""
    out_a = a + dst[3] * (1 - a)
    if out_a <= 1e-6:
        return (0.0, 0.0, 0.0, 0.0)
    r = (rgb[0] * a + dst[0] * dst[3] * (1 - a)) / out_a
    g = (rgb[1] * a + dst[1] * dst[3] * (1 - a)) / out_a
    b = (rgb[2] * a + dst[2] * dst[3] * (1 - a)) / out_a
    return (r, g, b, out_a)


def render_leaf_texture(species, size=512, count=7, seed=7):
    profile = LEAF_PROFILES[species]
    rnd = random.Random(seed)
    px = [0.0] * (size * size * 4)

    # Several tones so the sprig has depth on its own, before the tree's own
    # lit/shade material pass ever touches it -- a single flat green reads as
    # a sticker no matter how good the serration is.
    tones = [(0.44, 0.58, 0.24), (0.52, 0.63, 0.30), (0.37, 0.51, 0.20),
             (0.58, 0.66, 0.34), (0.47, 0.60, 0.27)]

    leaves = []
    for i in range(count):
        # a tight overlapping cluster, not leaves scattered to the corners --
        # this is a sprig card, most of it should actually be leaf
        cx = rnd.uniform(0.34, 0.66) * size
        cy = rnd.uniform(0.30, 0.70) * size
        length = rnd.uniform(0.22, 0.30) * size
        wscale = length * rnd.uniform(0.50, 0.60)
        ang = rnd.uniform(0.0, 2 * math.pi)
        tone = tones[i % len(tones)]
        leaves.append((cx, cy, length, wscale, ang, tone))
    leaves.sort(key=lambda leaf: leaf[1])          # back-to-front by canvas y

    n_veins = 5
    for (cx, cy, length, wscale, ang, tone) in leaves:
        ca, sa = math.cos(ang), math.sin(ang)
        pad = length * 0.7
        x0 = max(0, int(cx - length - pad))
        x1 = min(size, int(cx + length + pad))
        y0 = max(0, int(cy - length - pad))
        y1 = min(size, int(cy + length + pad))
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                dx = xx + 0.5 - cx
                dy = yy + 0.5 - cy
                lx = dx * ca + dy * sa              # leaf-space: along length
                ly = -dx * sa + dy * ca             # leaf-space: across it
                s = lx / length
                if s < -0.04 or s > 1.02:
                    continue
                w = profile(s) * wscale
                if w <= 0.0:
                    continue
                d = abs(ly) - w
                edge = 1.1                          # px of soft antialiasing
                a = 1.0 - _smooth((d + edge) / (2 * edge))
                if a <= 0.002:
                    continue

                rim = _smooth(1.0 - abs(ly) / max(1e-4, w))
                col = [tone[0], tone[1], tone[2]]
                midrib_w = w * 0.10 + 1.0
                if abs(ly) < midrib_w:
                    mt = 1.0 - abs(ly) / midrib_w   # pale midrib, not a hard line
                    for c in range(3):
                        col[c] = col[c] * (1 - 0.35 * mt) + min(1.0, tone[c] * 1.35) * (0.35 * mt)
                else:
                    for c in range(3):
                        col[c] *= (0.82 + 0.18 * rim)

                for vi in range(n_veins):           # side veins off the midrib
                    vs = 0.16 + vi * (0.64 / (n_veins - 1))
                    vw = profile(vs) * wscale
                    if vw <= 0.0:
                        continue
                    t = abs(ly) / max(1e-4, vw)     # 0 at rib, 1 at margin
                    if not (0.06 < t < 0.98):
                        continue
                    vx = vs * length + t * vw * 0.55  # veins angle toward the tip
                    vdist = abs(lx - vx)
                    if vdist < 1.4:
                        va = 1.0 - _smooth(vdist / 1.4)
                        for c in range(3):
                            col[c] = col[c] * (1 - 0.30 * va) + min(1.0, tone[c] * 1.25) * (0.30 * va)

                idx = (yy * size + xx) * 4
                dst = (px[idx], px[idx + 1], px[idx + 2], px[idx + 3])
                out = _blend(dst, tuple(col), a)
                px[idx] = out[0]; px[idx + 1] = out[1]; px[idx + 2] = out[2]; px[idx + 3] = out[3]

    img = bpy.data.images.new('leaf_%s' % species, size, size, alpha=True)
    img.pixels = px
    os.makedirs(OUT_DIR, exist_ok=True)
    outp = os.path.join(OUT_DIR, 'leaf_%s.png' % species)
    img.filepath_raw = outp
    img.file_format = 'PNG'
    img.save()
    print('LEAF TEXTURE %s -> %s (%d leaves, %dx%d)' % (species, outp, count, size, size))
    return outp


def main():
    args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
            if not a.startswith('-')]
    species = args[0] if args else 'birch'
    render_leaf_texture(species)


if __name__ == '__main__':
    main()
