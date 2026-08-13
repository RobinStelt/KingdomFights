// ---------------------------------------------------------------------------
// blender.js - run a Blender script without caring where Blender lives.
//
//   node tools/blender.js tools/blender_ground.py [-- extra args]
//
// Every render script used to be invoked as a bare `blender`, which works only
// if it happens to be on PATH. On a machine where it is not, `npm run
// assets:webp` failed with "Der Befehl blender konnte nicht gefunden werden",
// the build then reported "0 neu geschrieben" and shipped the *previous* WebP
// files -- so freshly rendered artwork silently never reached the browser.
// A missing tool has to fail loudly, and a findable one should just be found.
//
// Order: $BLENDER, then PATH, then the usual install locations.
// ---------------------------------------------------------------------------
'use strict';

const { spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

function candidates() {
  const out = [];
  if (process.env.BLENDER) out.push(process.env.BLENDER);
  out.push('blender');
  const roots = [
    'C:/Program Files/Blender Foundation',
    'C:/Program Files (x86)/Blender Foundation',
    process.env.LOCALAPPDATA
      ? path.join(process.env.LOCALAPPDATA, 'Programs', 'Blender Foundation') : null,
  ].filter(Boolean);
  for (const root of roots) {
    let dirs = [];
    try { dirs = fs.readdirSync(root); } catch (e) { continue; }
    // newest version first, so a fresh install wins over an old one
    dirs.sort().reverse();
    for (const d of dirs) out.push(path.join(root, d, 'blender.exe'));
  }
  out.push('/Applications/Blender.app/Contents/MacOS/Blender');
  out.push('/usr/bin/blender', '/usr/local/bin/blender', '/snap/bin/blender');
  return out;
}

function resolve() {
  for (const c of candidates()) {
    if (c === 'blender' || c === process.env.BLENDER) {
      // let the OS look it up; --version is cheap and proves it runs
      const probe = spawnSync(c, ['--version'], { stdio: 'ignore' });
      if (!probe.error && probe.status === 0) return c;
      continue;
    }
    if (fs.existsSync(c)) return c;
  }
  return null;
}

const exe = resolve();
if (!exe) {
  console.error('Blender nicht gefunden. Entweder in den PATH aufnehmen oder den '
    + 'vollen Pfad setzen:\n  BLENDER="C:/Program Files/Blender Foundation/'
    + 'Blender 5.2/blender.exe" npm run render:world');
  process.exit(1);
}

// --gui keeps Blender's window open: that is the whole point of `npm run show`
let args = process.argv.slice(2);
const gui = args[0] === '--gui';
if (gui) args = args.slice(1);
if (!args.length) {
  console.error('Aufruf: node tools/blender.js <script.py> [-- args]');
  process.exit(1);
}
const script = args[0];
const rest = args.slice(1);
const res = spawnSync(exe, (gui ? ['--factory-startup', '--python', script]
  : ['--background', '--factory-startup', '--python', script])
  .concat(rest.length ? ['--'].concat(rest.filter((a) => a !== '--')) : []),
{ stdio: 'inherit' });
process.exit(res.status === null ? 1 : res.status);
