# ---------------------------------------------------------------------------
# shrink_sheets.py - halve the stored resolution of every unit sheet.
#
#   blender --background --factory-startup --python tools/shrink_sheets.py
#
# The sheets were rendered at four times supersampling and then *kept* at that
# size, on the reasoning that the browser downsamples better than anything
# worth writing here. That is true and it is also how the tab ran out of
# memory: 290 sheets at 4x came to 259 megapixels, and a decoded bitmap is four
# bytes a pixel, so the page was asking for a gigabyte before the first frame.
#
# Supersampling is a rendering technique, not a storage format. The quality it
# buys is already baked into the pixels once the image is resampled, so the
# files go to 2x -- crisp to twice the default zoom, and a quarter of the
# memory. `ss` in the manifest is what keeps the client's cell arithmetic in
# step, so it has to move with them.
# ---------------------------------------------------------------------------
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
UNITS = os.path.join(ROOT, 'assets', 'units')
TARGET_SS = 2


def shrink(path, factor):
    img = bpy.data.images.load(path)
    w, h = img.size
    img.scale(max(1, w // factor), max(1, h // factor))
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)
    return w, h


def walk(node, out):
    """Every leaf that names a sheet, wherever it sits in the manifest."""
    if not isinstance(node, dict):
        return
    if 'sheet' in node:
        out.append(node)
        return
    for v in node.values():
        walk(v, out)


def main():
    mpath = os.path.join(UNITS, 'manifest.json')
    with open(mpath, 'r', encoding='utf-8') as fh:
        manifest = json.load(fh)
    entries = []
    walk(manifest, entries)

    done = 0
    saved = 0
    for e in entries:
        ss = e.get('ss', 1)
        if ss <= TARGET_SS:
            continue
        factor = ss // TARGET_SS
        for suffix in ('', '_team'):
            p = os.path.join(UNITS, e['sheet'] + suffix + '.png')
            if not os.path.exists(p):
                continue
            w, h = shrink(p, factor)
            saved += w * h - (w // factor) * (h // factor)
            done += 1
        e['ss'] = TARGET_SS

    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(manifest, fh, indent=1)
    print('SHRINK %d Dateien, %.1f MP gespart (%.0f MB weniger im Speicher)'
          % (done, saved / 1e6, saved * 4 / 1e6))


if __name__ == '__main__':
    main()
