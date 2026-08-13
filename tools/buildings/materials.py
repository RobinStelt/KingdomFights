import bpy


# --- palettes ---------------------------------------------------------------
MAT_COLOR = {
    'timber':    ((0.62, 0.48, 0.29), (0.44, 0.33, 0.19)),
    'darkwood':  ((0.42, 0.33, 0.21), (0.28, 0.21, 0.13)),
    'brick':     ((0.58, 0.29, 0.20), (0.40, 0.19, 0.13)),
    'stone':     ((0.66, 0.62, 0.53), (0.46, 0.43, 0.36)),
    'paleStone': ((0.78, 0.74, 0.64), (0.56, 0.53, 0.45)),
    'sooty':     ((0.39, 0.37, 0.35), (0.24, 0.23, 0.22)),
    'plaster':   ((0.82, 0.76, 0.65), (0.60, 0.55, 0.46)),
    'marble':    ((0.86, 0.84, 0.78), (0.66, 0.64, 0.58)),
}
ROOF_COLOR = {
    'thatch':  (0.52, 0.40, 0.16),
    'tile':    (0.60, 0.24, 0.15),
    'slate':   (0.24, 0.27, 0.33),
    'shingle': (0.42, 0.28, 0.15),
    'lead':    (0.38, 0.42, 0.47),
    'copper':  (0.20, 0.46, 0.38),
    'none':    None,
}
EXTRA = {
    'wood':   (0.42, 0.28, 0.14),
    'metal':  (0.60, 0.63, 0.68),
    'dark':   (0.14, 0.12, 0.10),
    'glow':   (1.00, 0.52, 0.14),
    'white':  (0.88, 0.86, 0.80),
    'gold':   (0.85, 0.68, 0.20),
    'green':  (0.30, 0.48, 0.20),
    'crop':   (0.78, 0.66, 0.24),
    'earth':  (0.34, 0.26, 0.16),
    'cloth':  (0.80, 0.74, 0.62),
    'water':  (0.20, 0.36, 0.50),
}

_materials = {}


def mat(name, rgb, rough=0.85, emit=0.0):
    key = (name, rgb, emit)
    if key in _materials:
        return _materials[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.15
    if emit > 0:
        bsdf.inputs['Emission Color'].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit
    _materials[key] = m
    return m


# ---------------------------------------------------------------------------
# Procedural surfaces.
#
# Flat colour reads as a toy at this size. Each material gets a node graph that
# breaks the surface up -- courses of stone, rows of roof tiles, the strands of
# a thatch, the grain of sawn timber -- plus a bump so the sun catches it. All
# of it is driven from object coordinates, so the pattern scale stays the same
# whether it is a hut or a cathedral.
# ---------------------------------------------------------------------------
def _objcoord(nt):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    return tc.outputs['Object']


def _mixrgb(nt, fac, c1, c2):
    mx = nt.nodes.new('ShaderNodeMixRGB')
    mx.inputs['Color1'].default_value = (c1[0], c1[1], c1[2], 1)
    mx.inputs['Color2'].default_value = (c2[0], c2[1], c2[2], 1)
    nt.links.new(fac, mx.inputs['Fac'])
    return mx


def _wallcoord(nt, co):
    """Horizontal distance and height -- the two axes a course actually runs
    along on a wall."""
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(co, sep.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath')
    mx.operation = 'MULTIPLY'
    mx.inputs[1].default_value = 0.6
    my = nt.nodes.new('ShaderNodeMath')
    my.operation = 'MULTIPLY'
    my.inputs[1].default_value = 0.8
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'ADD'
    nt.links.new(sep.outputs['X'], mx.inputs[0])
    nt.links.new(sep.outputs['Y'], my.inputs[0])
    nt.links.new(mx.outputs[0], add.inputs[0])
    nt.links.new(my.outputs[0], add.inputs[1])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(add.outputs[0], comb.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb.inputs['Y'])
    return comb.outputs['Vector']


def _flatness(nt):
    """1 on a floor, 0 on a wall -- how upward-facing the surface is."""
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sep.inputs['Vector'])
    ab = nt.nodes.new('ShaderNodeMath')
    ab.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs['Z'], ab.inputs[0])
    sharp = nt.nodes.new('ShaderNodeMapRange')  # snap the blend to the faces
    sharp.interpolation_type = 'SMOOTHSTEP'     # instead of smearing it
    sharp.inputs['From Min'].default_value = 0.45
    sharp.inputs['From Max'].default_value = 0.75
    nt.links.new(ab.outputs[0], sharp.inputs['Value'])
    return sharp.outputs['Result']


def _masonry(nt, co, setup):
    """A course pattern that is right on a wall and right on a pavement.

    The brick node reads the x and y of the vector it is handed, so on a flat
    wall -- where one of the two never changes -- every course collapses into
    a vertical stripe, and a stone church came out looking like a palisade.
    Feeding it horizontal-distance and height fixes the walls and breaks the
    pavements instead, which is the same bug the other way up. So both are
    built and blended by how far the surface faces the sky.
    """
    outs = []
    for vec in (_wallcoord(nt, co), co):
        b = nt.nodes.new('ShaderNodeTexBrick')
        setup(b)
        nt.links.new(vec, b.inputs['Vector'])
        outs.append(b)
    fac = _flatness(nt)
    col = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(fac, col.inputs['Fac'])
    nt.links.new(outs[0].outputs['Color'], col.inputs['Color1'])
    nt.links.new(outs[1].outputs['Color'], col.inputs['Color2'])
    hgt = nt.nodes.new('ShaderNodeMix')
    hgt.data_type = 'FLOAT'
    nt.links.new(fac, hgt.inputs['Factor'])
    nt.links.new(outs[0].outputs['Fac'], hgt.inputs[2])
    nt.links.new(outs[1].outputs['Fac'], hgt.inputs[3])
    return col.outputs['Color'], hgt.outputs['Result']


def _addbump(nt, bsdf, height_out, strength):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = 0.07
    nt.links.new(height_out, b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])


def _sh(rgb, f):
    return (max(0.0, min(1.0, rgb[0] * f)),
            max(0.0, min(1.0, rgb[1] * f)),
            max(0.0, min(1.0, rgb[2] * f)))


_tex_cache = {}


def tex_mat(name, kind, rgb):
    if rgb is None:
        return mat(name, (0.5, 0.5, 0.5))
    key = (kind, tuple(rgb))
    if key in _tex_cache:
        return _tex_cache[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.88
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.12
    co = _objcoord(nt)

    if kind in ('brick', 'stone', 'paleStone', 'marble'):
        def _course(brick, kind=kind, rgb=rgb):
            brick.offset = 0.5
            if kind == 'brick':
                brick.inputs['Scale'].default_value = 14.0
                brick.inputs['Mortar Size'].default_value = 0.020
                brick.inputs['Brick Width'].default_value = 0.55
                brick.inputs['Row Height'].default_value = 0.26
            else:
                brick.inputs['Scale'].default_value = 5.5
                brick.inputs['Mortar Size'].default_value = 0.016
                brick.inputs['Brick Width'].default_value = 0.85
                brick.inputs['Row Height'].default_value = 0.42
            brick.inputs['Color1'].default_value = _sh(rgb, 1.16) + (1,)
            brick.inputs['Color2'].default_value = _sh(rgb, 0.78) + (1,)
            brick.inputs['Mortar'].default_value = _sh(rgb, 0.62) + (1,)
            brick.inputs['Bias'].default_value = -0.15
        colour, height = _masonry(nt, co, _course)
        nt.links.new(colour, bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, height, 1.0)

    elif kind in ('tile', 'slate', 'lead', 'copper', 'shingle'):
        brick = nt.nodes.new('ShaderNodeTexBrick')
        brick.inputs['Scale'].default_value = 22.0
        brick.inputs['Mortar Size'].default_value = 0.028
        brick.inputs['Brick Width'].default_value = 0.34
        brick.inputs['Row Height'].default_value = 0.22
        brick.offset = 0.5
        brick.inputs['Color1'].default_value = _sh(rgb, 1.22) + (1,)
        brick.inputs['Color2'].default_value = _sh(rgb, 0.74) + (1,)
        brick.inputs['Mortar'].default_value = _sh(rgb, 0.70) + (1,)
        nt.links.new(co, brick.inputs['Vector'])
        nt.links.new(brick.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, brick.outputs['Fac'], 0.85)

    elif kind == 'thatch':
        wave = nt.nodes.new('ShaderNodeTexWave')
        wave.wave_type = 'BANDS'
        wave.bands_direction = 'Z'
        wave.inputs['Scale'].default_value = 26.0
        wave.inputs['Distortion'].default_value = 9.0
        wave.inputs['Detail'].default_value = 4.0
        nt.links.new(co, wave.inputs['Vector'])
        mx = _mixrgb(nt, wave.outputs['Fac'], _sh(rgb, 1.18), _sh(rgb, 0.72))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, wave.outputs['Fac'], 1.0)
        bsdf.inputs['Roughness'].default_value = 0.98

    elif kind in ('timber', 'darkwood', 'wood'):
        wave = nt.nodes.new('ShaderNodeTexWave')
        wave.wave_type = 'BANDS'
        wave.bands_direction = 'Z'
        wave.inputs['Scale'].default_value = 9.0
        wave.inputs['Distortion'].default_value = 2.0
        wave.inputs['Detail'].default_value = 3.0
        nt.links.new(co, wave.inputs['Vector'])
        mx = _mixrgb(nt, wave.outputs['Fac'], _sh(rgb, 1.10), _sh(rgb, 0.82))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, wave.outputs['Fac'], 0.7)

    elif kind == 'sooty':
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 12.0
        noise.inputs['Detail'].default_value = 6.0
        nt.links.new(co, noise.inputs['Vector'])
        mx = _mixrgb(nt, noise.outputs['Fac'], _sh(rgb, 1.15), _sh(rgb, 0.70))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, noise.outputs['Fac'], 0.35)

    elif kind == 'fleece':
        # Wolle ist nicht gestreift, sondern geklumpt: eine feine, kontrastreiche
        # Voronoi-Kraeuselung mit kraeftigem Bump, damit die Sonne die einzelnen
        # Locken fasst und ein Schaf bei 24 px nicht als weisser Kiesel liest.
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.feature = 'F1'
        vor.inputs['Scale'].default_value = 34.0
        vor.inputs['Randomness'].default_value = 1.0
        nt.links.new(co, vor.inputs['Vector'])
        mx = _mixrgb(nt, vor.outputs['Distance'], _sh(rgb, 0.66), _sh(rgb, 1.20))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, vor.outputs['Distance'], 1.30)
        bsdf.inputs['Roughness'].default_value = 1.0

    elif kind == 'fur':
        # Kurzes Fell: viel feiner als 'sooty', damit die Flanke eines Rehs
        # lebendig wirkt, ohne dass die Flecken beim Herunterskalieren zu
        # Schmutz werden.
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 38.0
        noise.inputs['Detail'].default_value = 8.0
        noise.inputs['Roughness'].default_value = 0.75
        nt.links.new(co, noise.inputs['Vector'])
        mx = _mixrgb(nt, noise.outputs['Fac'], _sh(rgb, 1.12), _sh(rgb, 0.84))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, noise.outputs['Fac'], 0.55)
        bsdf.inputs['Roughness'].default_value = 0.95

    else:                                    # plaster and anything unlisted
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 18.0
        noise.inputs['Detail'].default_value = 5.0
        nt.links.new(co, noise.inputs['Vector'])
        mx = _mixrgb(nt, noise.outputs['Fac'], _sh(rgb, 1.06), _sh(rgb, 0.90))
        nt.links.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
        _addbump(nt, bsdf, noise.outputs['Fac'], 0.22)

    _tex_cache[key] = m
    return m


