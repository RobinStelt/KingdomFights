// ---------------------------------------------------------------------------
// looks.js - every building must be visually identifiable.
//
// The point of the LOOK table is that you can tell a bakery from a brickworks
// at a glance. That only holds if each building actually has an entry, if its
// props exist, and if no two buildings end up with an identical description.
// This checks all three -- a new building added to the catalogue without a
// look would otherwise silently fall back to a plain brown box.
// ---------------------------------------------------------------------------
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.join(__dirname, '..');
const ctx = vm.createContext({ Math, JSON, console, G: { time: 0 }, Cam: { zoom: 1 } });
for (const f of ['utils.js', 'content_res.js',
  'content_build_core.js', 'content_build_infra.js', 'content_build_housing.js',
  'content_build_food.js', 'content_build_raw.js', 'content_build_craft.js',
  'content_build_water.js', 'content_build_culture.js', 'content_build_military.js',
  'content_unit.js']) {
  vm.runInContext(fs.readFileSync(path.join(root, 'src', f), 'utf8'), ctx, { filename: f });
}
// the look table and the prop library, minus anything that needs a canvas
const buildSrc = fs.readFileSync(path.join(root, 'src', 'render_build.js'), 'utf8');
vm.runInContext(buildSrc.slice(0, buildSrc.indexOf('function buildingGeom')), ctx, { filename: 'look' });
for (const f of ['render_props_core.js', 'render_props_generic.js', 'render_props_culture.js',
                 'render_props_industry.js', 'render_props_extraction.js', 'render_props_farm.js',
                 'render_props_harbor.js', 'render_props_military.js']) {
  vm.runInContext(fs.readFileSync(path.join(root, 'src', f), 'utf8')
    .replace(/^'use strict';$/m, ''), ctx, { filename: f });
}

const { BUILDINGS, LOOK, PROPS } = vm.runInContext('({BUILDINGS,LOOK,PROPS})', ctx);

const SHAPES = ['box', 'gable', 'hall', 'long', 'tower', 'keep', 'round', 'yard',
                'field', 'tent', 'dock', 'mine', 'wall', 'gate', 'obelisk'];

const problems = [];
const sigs = {};
let propUse = {};

for (const key in BUILDINGS) {
  const d = BUILDINGS[key];
  if (d.roadTool) continue;                       // roads are tiles, not buildings
  const l = LOOK[key];
  if (!l) { problems.push(`${key} (${d.name}) hat keinen Eintrag in LOOK — wird als brauner Kasten gezeichnet`); continue; }
  if (SHAPES.indexOf(l.shape) < 0) problems.push(`${key}: unbekannte Grundform "${l.shape}"`);
  if (l.shape !== 'field' && l.h <= 0) problems.push(`${key}: Höhe 0`);
  if (!l.props.length && l.shape !== 'wall') {
    problems.push(`${key} (${d.name}) hat keine Merkmale — nicht von anderen unterscheidbar`);
  }
  for (const p of l.props) {
    if (!PROPS[p]) problems.push(`${key}: Merkmal "${p}" ist nicht definiert`);
    propUse[p] = (propUse[p] || 0) + 1;
  }
  // two buildings with the same shape, material, roof and props look identical
  const sig = [l.shape, l.mat, l.roof, l.props.slice().sort().join('+')].join('|');
  if (sigs[sig]) problems.push(`${key} sieht genauso aus wie ${sigs[sig]}`);
  else sigs[sig] = key;
}

for (const p in PROPS) if (!propUse[p]) problems.push(`Merkmal "${p}" wird von keinem Gebäude benutzt`);

const total = Object.keys(BUILDINGS).filter((k) => !BUILDINGS[k].roadTool).length;
console.log(`Aussehen: ${total} Gebäude, ${Object.keys(sigs).length} verschiedene Erscheinungsbilder, `
  + `${Object.keys(PROPS).length} Merkmale`);
const byShape = {};
for (const k in LOOK) byShape[LOOK[k].shape] = (byShape[LOOK[k].shape] || 0) + 1;
console.log('  Grundformen: ' + Object.keys(byShape).sort().map((s) => `${s} ${byShape[s]}`).join(' | '));

if (problems.length) {
  console.log(`\nFEHLGESCHLAGEN: ${problems.length} Probleme`);
  for (const m of problems.slice(0, 30)) console.log('  x ' + m);
  process.exit(1);
}
console.log('\nBESTANDEN: jedes Gebäude hat ein eigenes, erkennbares Erscheinungsbild.');
