# ---------------------------------------------------------------------------
# preview_building.py - composite a building's animation layers over its body
#
#   blender --background --factory-startup --python tools/preview_building.py \
#           -- <key> [frame] [scale]
#
# The client draws every animation layer over body.png with a plain drawImage
# at the same anchor. This does the same thing offline and writes the result
# to build/preview/<key>_<frame>.png, so a layer can be checked -- does the
# figure line up, is the tool where the hands are -- without starting a game.
# ---------------------------------------------------------------------------
import bpy
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets', 'buildings')
OUT = os.path.join(ROOT, 'build', 'preview')


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return px


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    key = argv[0] if argv else 'mill'
    frame = int(argv[1]) if len(argv) > 1 else 0
    scale = int(argv[2]) if len(argv) > 2 else 2

    manifest = json.load(open(os.path.join(SRC, 'manifest.json'),
                              encoding='utf-8'))
    info = manifest[key]
    home = os.path.join(SRC, key)
    out = load(os.path.join(home, 'body.png'))
    for layer in info.get('anim') or []:
        k = frame % layer['frames']
        px = load(os.path.join(home, '%s_%02d.png' % (layer['name'], k)))
        a = px[:, :, 3:4]
        out = px * a + out * (1.0 - a)          # straight-alpha over, as canvas

    out = np.repeat(np.repeat(out, scale, axis=0), scale, axis=1)
    h, w = out.shape[:2]
    os.makedirs(OUT, exist_ok=True)
    img = bpy.data.images.new('preview', width=w, height=h, alpha=True)
    img.pixels = out.reshape(-1)
    img.filepath_raw = os.path.join(OUT, '%s_%02d.png' % (key, frame))
    img.file_format = 'PNG'
    img.save()
    print('PREVIEW %s' % img.filepath_raw)


main()
