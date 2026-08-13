# ---------------------------------------------------------------------------
# blender_ground.py - the ground itself, as tiling textures.
#
#   blender --background --factory-startup --python tools/blender_ground.py
#
# The map is drawn as five flat colours filled through one Path2D per terrain.
# Replacing that with a sprite per tile would mean ten thousand drawImage calls
# a frame, so the ground stays one fill per terrain -- only now the fill is a
# CanvasPattern instead of a colour, and the pattern comes from here.
#
# For that the image has to tile seamlessly *in screen space*. The lattice of
# tile centres has periods (64, 0) and (0, 32) px, so a 128x64 image repeats
# correctly if its content is periodic over two tiles each way. Everything
# scattered on the ground below is therefore keyed on ((x+y) & 1, (x-y) & 1) --
# four decorations, repeating exactly, and a tuft clipped by the right edge is
# completed by its twin on the left.
#
# The camera is the game's own isometric transform (see blender_buildings), so
# one world unit is 64 px across and 32 px down and the diamonds land on the
# grid without any fitting.
# ---------------------------------------------------------------------------
import json
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_buildings as bb
import blender_villager as v
from blender_villager import tube, ball

OUT_DIR = os.path.join(os.path.dirname(HERE), 'assets', 'ground')

TILE_W, TILE_H = 64, 32
PAT_W, PAT_H = TILE_W * 2, TILE_H * 2      # one period of the screen lattice
SS = 4
UP = Vector((0.0, 0.0, 1.0))

RIGHT = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0))
UPV = Vector((-0.35355339, 0.35355339, 0.8660254))
VIEW = RIGHT.cross(UPV).normalized()


def rng(seed):
    s = [seed * 1664525 + 1013904223]

    def nxt(lo=0.0, hi=1.0):
        s[0] = (s[0] * 1664525 + 1013904223) & 0xFFFFFFFF
        return lo + (hi - lo) * (s[0] / 0xFFFFFFFF)
    return nxt


# terrain index -> base colour, surface material kind, and what grows on it
TERRAIN = [
    dict(name='grass', rgb=(0.34, 0.52, 0.22), kind='thatch', deco='tufts'),
    dict(name='grass2', rgb=(0.38, 0.56, 0.25), kind='thatch', deco='meadow'),
    dict(name='dirt', rgb=(0.46, 0.34, 0.21), kind='sooty', deco='pebbles'),
    # the only one that moves: eight frames carry the crests forward by exactly
    # one spacing, so the loop closes without a jump
    dict(name='water', rgb=(0.06, 0.19, 0.34), kind='sooty', deco='ripples',
         frames=8, period=2.60),
    dict(name='sand', rgb=(0.88, 0.78, 0.52), kind='sooty', deco='dunes'),
]


def _decorate(spec, x, y, M, phase=0.0):
    """What little still needs to be an object. The look lives in the material
    now, so this is a few stones on the dirt and the odd shell in the sand --
    keyed on the tile class, so the image still repeats exactly."""
    cls = ((x + y) & 1) * 2 + ((x - y) & 1)
    r = rng(cls * 977 + 13)
    cx, cy = x + 0.5, -(y + 0.5)                    # Blender Y is -game y
    deco = spec['deco']

    if deco == 'pebbles':
        for k in range(5):
            a, rr = r(0.0, 6.283), r(0.06, 0.42)
            p = Vector((cx + math.cos(a) * rr, cy + math.sin(a) * rr, 0.006))
            s_ = r(0.013, 0.026)
            ball('pebble', p, s_, s_ * 0.8, s_ * 0.35, M['stone'], RIGHT, UPV,
                 seg=6, rings=3)
        # (no cart ruts: a pair of straight bars on every single tile is a
        #  ploughed field, not a path, and their ends showed as hard caps)
    elif deco == 'dunes':
        for k in range(3):
            a, rr = r(0.0, 6.283), r(0.10, 0.40)
            p = Vector((cx + math.cos(a) * rr, cy + math.sin(a) * rr, 0.006))
            s_ = r(0.013, 0.024)
            ball('shell', p, s_, s_ * 0.7, s_ * 0.3, M['stone'], RIGHT, UPV,
                 seg=6, rings=3)


def _coord(nt):
    """Object coordinates: they repeat per tile, which is what keeps the
    pattern periodic and therefore seamless when the fill tiles it."""
    tc = nt.nodes.new('ShaderNodeTexCoord')
    return tc.outputs['Object']


def _noise2(nt, tv, tw, scale, detail=8.0, rough=0.55):
    return _noise(nt, tv, scale, detail, rough, tw)


def _mapped(nt, src, scale, rot=0.0):
    m = nt.nodes.new('ShaderNodeMapping')
    m.inputs['Scale'].default_value = (scale, scale, scale)
    m.inputs['Rotation'].default_value = (0.0, 0.0, rot)
    nt.links.new(src, m.inputs['Vector'])
    return m.outputs['Vector']


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    if hasattr(a, 'default_value') or hasattr(a, 'is_linked'):
        nt.links.new(a, n.inputs[0])
    else:
        n.inputs[0].default_value = a
    if b is not None:
        if hasattr(b, 'is_linked'):
            nt.links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = b
    return n.outputs[0]


def _torus(nt, co):
    """A coordinate that makes any noise tile exactly over the pattern period.

    Blender's noise is not tileable, and sampling it per tile gives a visible
    diamond quilt -- the same patch stamped on every tile. Wrapping the two
    diagonal directions onto a circle each turns the plane into a torus: the
    noise then varies continuously across tiles and still comes back to itself
    after two tiles, which is exactly the period the screen lattice needs.
    """
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(co, sep.inputs['Vector'])
    x, y = sep.outputs['X'], sep.outputs['Y']
    PI = 3.14159265
    u = _math(nt, 'MULTIPLY', _math(nt, 'ADD', x, y), PI)       # period 2
    v = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', x, y), PI)
    com = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(_math(nt, 'COSINE', u), com.inputs['X'])
    nt.links.new(_math(nt, 'SINE', u), com.inputs['Y'])
    nt.links.new(_math(nt, 'COSINE', v), com.inputs['Z'])
    return com.outputs['Vector'], _math(nt, 'SINE', v)


def _noise(nt, vec, scale, detail=8.0, rough=0.55, w=None):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.noise_dimensions = '4D'
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    nt.links.new(vec, n.inputs['Vector'])
    if w is not None:
        nt.links.new(w, n.inputs['W'])
    return n.outputs['Fac']


def _wave(nt, vec, scale, distort, detail, phase):
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.wave_profile = 'SIN'
    w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = distort
    w.inputs['Detail'].default_value = detail
    if 'Phase Offset' in w.inputs:
        w.inputs['Phase Offset'].default_value = phase
    nt.links.new(vec, w.inputs['Vector'])
    return w.outputs['Fac']


def _blend(nt, fac, a, b):
    """Blend two scalar factors: a*(1-fac) + b*fac.

    Built out of Math nodes on purpose. ShaderNodeMix has a different socket
    layout per data type and quietly produced a constant here, which is why
    three rounds of tuning noise scales changed nothing at all.
    """
    m1 = nt.nodes.new('ShaderNodeMath')
    m1.operation = 'MULTIPLY'
    m1.inputs[1].default_value = 1.0 - fac
    nt.links.new(a, m1.inputs[0])
    m2 = nt.nodes.new('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    m2.inputs[1].default_value = fac
    nt.links.new(b, m2.inputs[0])
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'ADD'
    nt.links.new(m1.outputs[0], add.inputs[0])
    nt.links.new(m2.outputs[0], add.inputs[1])
    return add.outputs[0]


def _contrast(nt, sock, k):
    """Stretch a factor around 0.5. Blender noise sits in a narrow band about
    the middle, and averaging two of them narrows it further -- mixed straight
    into a colour ramp that gives a flat field, which is what three rounds of
    scale tuning were fighting."""
    sub = nt.nodes.new('ShaderNodeMath')
    sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = 0.5
    nt.links.new(sock, sub.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = k
    nt.links.new(sub.outputs[0], mul.inputs[0])
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'ADD'
    add.use_clamp = True
    add.inputs[1].default_value = 0.5
    nt.links.new(mul.outputs[0], add.inputs[0])
    return add.outputs[0]


def _tone(rgb, f):
    return tuple(max(0.0, min(1.0, c * f)) for c in rgb)


def _surface(spec, phase):
    """The terrain itself, as a material.

    Age of Empires ground is fine-grained noise with soft patches, not drawn
    lines. Every earlier pass here built the detail out of geometry, and
    geometry at this scale gives corrugated iron and cable -- which is exactly
    how the sand and the sea looked. Layered procedural noise is the right
    tool, and for water two crossed wave systems give a shimmer that never
    forms a stripe.
    """
    base = spec['rgb']
    name = spec['name']
    m = bpy.data.materials.new('gr_surf_%s_%.3f' % (name, phase))
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.32 if name == 'water' else 0.94
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.5 if name == 'water' else 0.08
    co = _coord(nt)
    tv, tw = _torus(nt, co)

    if name == 'water':
        # No wave texture: bands always end up as stripes or a check once two
        # of them cross. Water shimmer is directionless, so it is 4D noise
        # whose fourth coordinate travels -- the blotches then evolve in place
        # instead of marching, and the loop closes because the travel is a
        # sine. The spatial period is untouched, so it still tiles.
        w1 = _math(nt, 'ADD', tw, 1.8 * math.sin(phase))
        w2 = _math(nt, 'ADD', tw, 1.8 * math.cos(phase))
        a = _noise(nt, tv, 2.1, 9.0, 0.62, w1)
        b = _noise(nt, tv, 5.2, 7.0, 0.55, w2)
        mixw = _blend(nt, 0.42, a, b)
        grain = _noise2(nt, tv, tw, 9.0, 6.0)
        surf = _blend(nt, 0.22, mixw, grain)
        col = bb._mixrgb(nt, _contrast(nt, surf, 4.8), _tone(base, 0.62), _tone(base, 1.75))
        nt.links.new(col.outputs['Color'], bsdf.inputs['Base Color'])
        bb._addbump(nt, bsdf, surf, 0.34)
        return m

    if name == 'sand':
        # No wave here either -- it striped the beach like woodgrain. Fine
        # grain over broad damp patches is what sand looks like from above.
        fine = _noise2(nt, tv, tw, 12.0, 9.0, 0.66)
        patch = _noise2(nt, tv, tw, 2.2, 5.0, 0.48)
        both = _blend(nt, 0.40, patch, fine)
        col = bb._mixrgb(nt, _contrast(nt, both, 2.6), _tone(base, 0.84), _tone(base, 1.14))
        nt.links.new(col.outputs['Color'], bsdf.inputs['Base Color'])
        bb._addbump(nt, bsdf, fine, 0.12)
        return m

    if name == 'dirt':
        fine = _noise2(nt, tv, tw, 13.0, 9.0, 0.70)    # grain and clods
        patch = _noise2(nt, tv, tw, 3.4, 6.0, 0.55)    # dry and damp patches
        broad = _noise2(nt, tv, tw, 1.4, 3.0, 0.40)    # where it is worn bare
        a = _blend(nt, 0.45, broad, patch)
        both = _blend(nt, 0.38, a, fine)
        col = bb._mixrgb(nt, _contrast(nt, both, 2.8), _tone(base, 0.62), _tone(base, 1.34))
        nt.links.new(col.outputs['Color'], bsdf.inputs['Base Color'])
        bb._addbump(nt, bsdf, fine, 0.28)
        return m

    # grass and meadow: a dense carpet mottled at three scales. No blades --
    # at tile size a blade of geometry only ever reads as a little fir tree.
    fine = _noise2(nt, tv, tw, 9.5, 9.0, 0.68)
    clump = _noise2(nt, tv, tw, 3.2, 5.0, 0.55)
    broad = _noise2(nt, tv, tw, 1.3, 3.0, 0.40)
    a = _blend(nt, 0.40, broad, clump)
    both = _blend(nt, 0.45, a, fine)
    dark = (base[0] * 0.52, base[1] * 0.64, base[2] * 0.46)
    light = (min(1.0, base[0] * 1.38), min(1.0, base[1] * 1.24), min(1.0, base[2] * 1.05))
    col = bb._mixrgb(nt, _contrast(nt, both, 3.2), dark, light)
    nt.links.new(col.outputs['Color'], bsdf.inputs['Base Color'])
    bb._addbump(nt, bsdf, fine, 0.30)
    return m


def _mats(spec, phase=0.0):
    base = spec['rgb']

    def dim(f):
        return (base[0] * f, base[1] * f, base[2] * f)
    return {
        'surface': _surface(spec, phase),
        'stone': bb.mat('gr_stone_%s' % spec['name'], dim(1.22), 0.85),
        'rut': bb.mat('gr_rut_%s' % spec['name'], dim(0.80), 0.9),
    }


def render_terrain(spec, out_dir, frame=0, frames=1):
    bb.clear_scene()
    bb.setup_world()
    # Ground gets its own, flatter light. The buildings' sun is strong on
    # purpose -- it is what gives a roof its two faces -- but on a flat tile it
    # simply burns the colour out, and every ripple turns into a white cord.
    for o in bpy.context.collection.objects:
        if o.type == 'LIGHT':
            o.data.energy *= 0.42
    bpy.context.scene.world.node_tree.nodes['Background']         .inputs['Strength'].default_value = 0.30
    phase = frame / float(frames)
    M = _mats(spec, phase * 2.0 * math.pi)
    # The surface runs well past the framed rectangle so the image has no bare
    # edge; the decoration is periodic, so the overrun matches the repeat.
    # One plate, not a grid of tiles. Its object transform is identity, so
    # object coordinates are world coordinates and the torus mapping runs
    # continuously across the whole surface -- a per-tile box would restart the
    # noise at every tile and stamp a diamond quilt over the map.
    bb.box('ground', 2.5, -0.5, -0.05, 0.0, 26.0, 26.0, M['surface'])
    for y in range(-6, 7):
        for x in range(-4, 9):
            _decorate(spec, x, y, M, phase)

    scene = bpy.context.scene
    scene.render.resolution_x = PAT_W * SS
    scene.render.resolution_y = PAT_H * SS
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    cam_data = bpy.data.cameras.new('Cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = max(PAT_W, PAT_H) / bb.PX_PER_UNIT
    cam = bpy.data.objects.new('Cam', cam_data)
    cam.rotation_euler = Euler((math.radians(60), 0, math.radians(45)))
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    # iso (0,0) lands on pixel (0,0), so the pattern can be placed with the
    # same offset the game already computes for the camera
    cam.location = (RIGHT * ((PAT_W / 2.0) / bb.PX_PER_UNIT)
                    + UPV * ((-PAT_H / 2.0) / bb.PX_PER_UNIT) + VIEW * 60.0)
    name = spec['name'] if frames == 1 else '%s_%02d' % (spec['name'], frame)
    scene.render.filepath = os.path.join(out_dir, 'terrain_%s.png' % name)
    bpy.ops.render.render(write_still=True)
    print('GROUND %s (%dx%d)' % (name, PAT_W, PAT_H))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for spec in TERRAIN:
        n = spec.get('frames', 1)
        for f in range(n):
            render_terrain(spec, OUT_DIR, f, n)
    manifest = {'w': PAT_W, 'h': PAT_H, 'ss': SS,
                'names': [t['name'] for t in TERRAIN],
                'terrains': [{'name': t['name'], 'frames': t.get('frames', 1),
                              'period': t.get('period', 0)} for t in TERRAIN]}
    with open(os.path.join(OUT_DIR, 'manifest.json'), 'w', encoding='utf-8') as fh:
        json.dump(manifest, fh, indent=1)
    print('MANIFEST %d Boeden' % len(TERRAIN))


if __name__ == '__main__':
    main()
