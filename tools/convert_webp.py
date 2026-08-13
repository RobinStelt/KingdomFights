# ---------------------------------------------------------------------------
# convert_webp.py - re-encode every asset PNG as WebP for delivery.
#
#   blender --background --factory-startup --python tools/convert_webp.py
#   blender --background --factory-startup --python tools/convert_webp.py -- --q 90
#
# assets/ stays the master tree and is never written to: the renders are the
# only copy we have, and a lossy pass over them would be unrecoverable. The
# WebP files land in build/webp/ mirroring the same layout, and build.js copies
# from there into public/assets/.
#
# The default is quality 100, which WebP treats as lossless. That is not a
# hedge -- a round trip was measured against the sources and every visible
# pixel and every alpha value came back bit for bit identical. The ~60% it
# still saves comes from WebP discarding the RGB hidden underneath alpha=0,
# which no browser ever samples: the canvas composites premultiplied.
#
# Lower quality is a real trade (q90 shifts opaque pixels by up to 20/255) and
# has to be asked for.
# ---------------------------------------------------------------------------
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'assets')
DST = os.path.join(ROOT, 'build', 'webp')
STAMP = os.path.join(DST, '.convert.json')


def args():
    """Everything after the `--` Blender stops parsing at."""
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    q, force = 100, False
    i = 0
    while i < len(argv):
        if argv[i] == '--q' and i + 1 < len(argv):
            q = max(1, min(100, int(argv[i + 1])))
            i += 2
        elif argv[i] == '--force':
            force = True
            i += 1
        else:
            i += 1
    return q, force


def sources():
    for dirpath, _dirs, names in os.walk(SRC):
        for n in sorted(names):
            if n.lower().endswith('.png'):
                full = os.path.join(dirpath, n)
                yield full, os.path.relpath(full, SRC).replace('\\', '/')


def convert(src, dst, quality):
    img = bpy.data.images.load(src)
    # Loading is lazy; saving a buffer that was never read fails outright, so
    # touching one pixel is what actually pulls the file in.
    _ = img.pixels[0]
    img.file_format = 'WEBP'
    img.filepath_raw = dst
    img.save(quality=quality)
    bpy.data.images.remove(img)


def main():
    quality, force = args()
    if not os.path.isdir(SRC):
        print('CONVERT keine assets/ gefunden — nichts zu tun')
        return

    stamp = {}
    if os.path.exists(STAMP) and not force:
        try:
            with open(STAMP, 'r', encoding='utf-8') as fh:
                stamp = json.load(fh)
        except (ValueError, OSError):
            stamp = {}

    files = list(sources())
    fresh = {}
    done = skipped = 0
    src_bytes = out_bytes = 0

    for i, (full, rel) in enumerate(files):
        st = os.stat(full)
        # st_mtime is a float of seconds and does not survive a round trip
        # reproducibly -- the same untouched file kept hashing differently and
        # re-encoding itself. st_mtime_ns is an exact integer.
        key = '%d:%d:%d' % (st.st_mtime_ns, st.st_size, quality)
        out = os.path.join(DST, rel[:-4] + '.webp')
        fresh[rel] = key

        if stamp.get(rel) == key and os.path.exists(out):
            skipped += 1
        else:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            convert(full, out, quality)
            done += 1
            if done % 50 == 0:
                print('CONVERT  %d/%d ...' % (i + 1, len(files)))
        src_bytes += st.st_size
        out_bytes += os.path.getsize(out)

    # A source that disappeared should not leave its WebP behind to be shipped.
    stale = 0
    for dirpath, _dirs, names in os.walk(DST):
        for n in names:
            if not n.lower().endswith('.webp'):
                continue
            p = os.path.join(dirpath, n)
            rel = os.path.relpath(p, DST).replace('\\', '/')
            if rel[:-5] + '.png' not in fresh:
                os.remove(p)
                stale += 1

    os.makedirs(DST, exist_ok=True)
    with open(STAMP, 'w', encoding='utf-8') as fh:
        json.dump(fresh, fh, indent=1, sort_keys=True)

    print('CONVERT q%d — %d neu, %d unveraendert, %d verwaist geloescht'
          % (quality, done, skipped, stale))
    print('CONVERT %.1f MB PNG -> %.1f MB WebP (%.0f%% gespart)'
          % (src_bytes / 1e6, out_bytes / 1e6,
             100 * (1 - out_bytes / max(src_bytes, 1))))


if __name__ == '__main__':
    main()
