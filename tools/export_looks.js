// ---------------------------------------------------------------------------
// export_looks.js - hands the building catalogue to the Blender renderer.
//
// The catalogue stays the single source of truth in src/: this only reads it
// and writes a flat JSON the Python side can consume, so a building added to
// the game never silently misses its 3D model.
// ---------------------------------------------------------------------------
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.join(__dirname, '..');
const ctx = vm.createContext({ Math, JSON, console });
for (const f of ['utils.js', 'content_res.js',
  'content_build_core.js', 'content_build_infra.js', 'content_build_housing.js',
  'content_build_food.js', 'content_build_raw.js', 'content_build_craft.js',
  'content_build_water.js', 'content_build_culture.js', 'content_build_military.js',
  'content_unit.js']) {
  vm.runInContext(fs.readFileSync(path.join(root, 'src', f), 'utf8'), ctx, { filename: f });
}
// the LOOK table lives above buildingGeom, which needs a canvas
const buildSrc = fs.readFileSync(path.join(root, 'src', 'render_build.js'), 'utf8');
vm.runInContext(buildSrc.slice(0, buildSrc.indexOf('function buildingGeom')), ctx, { filename: 'look' });

const { BUILDINGS, LOOK } = vm.runInContext('({BUILDINGS,LOOK})', ctx);

const out = [];
for (const key in BUILDINGS) {
  const d = BUILDINGS[key];
  if (d.roadTool) continue;                    // roads are tiles, not models
  const l = LOOK[key];
  if (!l) { console.error(`kein LOOK-Eintrag fuer ${key}`); process.exit(1); }
  out.push({
    key, name: d.name, cat: d.cat, w: d.w, h: d.h,
    shape: l.shape, mat: l.mat, roof: l.roof, height: l.h, props: l.props,
  });
}
out.sort((a, b) => a.key.localeCompare(b.key));

const dest = path.join(__dirname, 'looks.json');
fs.writeFileSync(dest, JSON.stringify(out, null, 1), 'utf8');
console.log(`${out.length} Gebaeude nach tools/looks.json exportiert`);
