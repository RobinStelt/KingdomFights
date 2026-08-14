// ---------------------------------------------------------------------------
// content.js - validates the building and research tree.
//
// With ~100 buildings, 40 goods and 8 ages, the tree is far too large to hold
// in your head. This checks the invariants that make it playable at all:
// nothing may require something unreachable, every good must be obtainable,
// and no age may demand a building that the same age unlocks. That last one
// was a real deadlock before this test existed.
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
const C = vm.runInContext(
  '({RESOURCES,RES,BUILDINGS,UNITS,TECHS,TECH_LIST,AGES,POP_CLASSES,CATEGORIES,RESOURCE_NODES})', ctx);
const { RESOURCES, RES, BUILDINGS, UNITS, TECHS, TECH_LIST, AGES, POP_CLASSES, CATEGORIES } = C;

const problems = [];
const warn = [];
const P = (m) => problems.push(m);

// --- 1. an age may only demand what an earlier age unlocks -----------------
for (const a of AGES) {
  for (const req of a.needBuildings || []) {
    const d = BUILDINGS[req];
    if (!d) { P('Zeitalter ' + a.name + ' verlangt unbekanntes Gebaeude "' + req + '"'); continue; }
    if (d.age >= a.id) {
      P('Deadlock: ' + a.name + ' verlangt ' + d.name + ', verfuegbar erst in ' + AGES[d.age].name);
    }
  }
  for (const r in a.cost || {}) if (!RESOURCES[r]) P('Zeitalter ' + a.name + ' kostet unbekannte Ware "' + r + '"');
  if (a.needClass && !POP_CLASSES.some((c) => c.key === a.needClass)) {
    P('Zeitalter ' + a.name + ' verlangt unbekannte Schicht "' + a.needClass + '"');
  }
}

// --- 2. building prerequisites must not arrive later than the building -----
for (const k in BUILDINGS) {
  const d = BUILDINGS[k];
  if (!CATEGORIES.some((c) => c.key === d.cat)) P(k + ': unbekannte Kategorie "' + d.cat + '"');
  for (const r in d.cost || {}) if (!RESOURCES[r]) P(k + ': Kosten in unbekannter Ware "' + r + '"');
  for (const r in d.inputs || {}) if (!RESOURCES[r]) P(k + ': Eingang unbekannte Ware "' + r + '"');
  for (const r in d.outputs || {}) if (!RESOURCES[r]) P(k + ': Ausgang unbekannte Ware "' + r + '"');
  for (const req of d.needs || []) {
    const rd = BUILDINGS[req];
    if (!rd) { P(k + ': unbekannte Voraussetzung "' + req + '"'); continue; }
    if (rd.age > d.age) P(k + ' (' + AGES[d.age].short + ') verlangt ' + req + ' (' + AGES[rd.age].short + ')');
  }
  if ((d.inputs || d.outputs) && !d.cycle) P(k + ': Produktion ohne Zyklusdauer');
  if (d.popClass && !POP_CLASSES.some((c) => c.key === d.popClass)) P(k + ': unbekannte Bevoelkerungsschicht');
  for (const t of d.trains || []) if (!UNITS[t]) P(k + ': bildet unbekannte Einheit "' + t + '" aus');
  for (const t of d.techs || []) if (!TECHS[t]) P(k + ': erforscht unbekannte Technologie "' + t + '"');
}

// --- 3. every good must be obtainable somewhere ---------------------------
const nodeRes = Object.keys(C.RESOURCE_NODES).map((k) => C.RESOURCE_NODES[k].res);
const sources = {};
for (const k in BUILDINGS) {
  for (const r in BUILDINGS[k].outputs || {}) (sources[r] = sources[r] || []).push(k);
}
for (const r of RES) {
  if (sources[r] || nodeRes.indexOf(r) >= 0) continue;
  P('Ware "' + RESOURCES[r].name + '" wird von nichts erzeugt und liegt auf keiner Karte');
}

// --- 4. earliest age each good can actually flow --------------------------
const firstAge = {};
for (const r of nodeRes) firstAge[r] = 0;
// Coins are not produced by a building: they are the tax your population pays,
// so they exist from the first minute regardless of the tree.
firstAge.coins = 0;
for (let pass = 0; pass < 10; pass++) {
  for (const k in BUILDINGS) {
    const d = BUILDINGS[k];
    if (!d.outputs) continue;
    let ready = d.age;
    let ok = true;
    for (const r in d.inputs || {}) {
      if (firstAge[r] === undefined) { ok = false; break; }
      if (firstAge[r] > ready) ready = firstAge[r];
    }
    if (!ok) continue;
    for (const r in d.outputs) {
      if (firstAge[r] === undefined || firstAge[r] > ready) firstAge[r] = ready;
    }
  }
}

for (const k in BUILDINGS) {
  const d = BUILDINGS[k];
  for (const r in d.cost || {}) {
    if (firstAge[r] === undefined) { P(k + ' kostet ' + r + ', das nie herstellbar ist'); continue; }
    if (firstAge[r] > d.age) {
      P(k + ' (' + AGES[d.age].short + ') kostet ' + RESOURCES[r].name + ', erst ab ' + AGES[firstAge[r]].short);
    }
  }
  for (const r in d.inputs || {}) {
    if (firstAge[r] !== undefined && firstAge[r] > d.age) {
      warn.push(k + ' verarbeitet ' + RESOURCES[r].name + ', das erst ab ' + AGES[firstAge[r]].short + ' fliesst');
    }
  }
}
for (const a of AGES) {
  for (const r in a.cost || {}) {
    if (firstAge[r] === undefined || firstAge[r] > a.id - 1) {
      P(a.name + ' kostet ' + RESOURCES[r].name + ', im Vorgaengerzeitalter nicht herstellbar');
    }
  }
}

// --- 5. population needs must be servable when the class appears ----------
POP_CLASSES.forEach((c, i) => {
  const cls = AGES.filter((a) => a.needClass === c.key)[0];
  const clsAge = cls ? cls.id - 1 : i;
  for (const n of c.needs) {
    const opts = n.any || [n.res];
    let earliest = 99;
    for (const r of opts) {
      if (!RESOURCES[r]) { P('Schicht ' + c.name + ': unbekannte Ware "' + r + '"'); continue; }
      if (firstAge[r] !== undefined && firstAge[r] < earliest) earliest = firstAge[r];
    }
    if (earliest === 99) { P('Schicht ' + c.name + ' braucht unerzeugbare Waren'); continue; }
    if (earliest > clsAge + 1) {
      warn.push(c.name + ' verlangt ' + opts.map((r) => RESOURCES[r].name).join('/')
        + ' erst ab ' + AGES[earliest].short);
    }
  }
});

// --- 6. units and techs ---------------------------------------------------
for (const k in UNITS) {
  for (const r in UNITS[k].cost || {}) {
    if (!RESOURCES[r]) { P('Einheit ' + k + ': unbekannte Ware "' + r + '"'); continue; }
    if (firstAge[r] !== undefined && firstAge[r] > UNITS[k].age) {
      P('Einheit ' + k + ' (' + AGES[UNITS[k].age].short + ') kostet ' + RESOURCES[r].name
        + ', erst ab ' + AGES[firstAge[r]].short);
    }
  }
}
for (const key of TECH_LIST) {
  const t = TECHS[key];
  if (!BUILDINGS[t.at]) P('Technologie ' + key + ': unbekanntes Forschungsgebaeude "' + t.at + '"');
  else if (BUILDINGS[t.at].age > t.age) P('Technologie ' + key + ' vor ihrem Gebaeude ' + t.at);
  for (const n of t.needs || []) {
    if (!TECHS[n]) { P('Technologie ' + key + ': unbekannte Voraussetzung "' + n + '"'); continue; }
    if (TECHS[n].age > t.age) P('Technologie ' + key + ' vor ihrer Voraussetzung ' + n);
  }
  for (const r in t.cost || {}) {
    if (firstAge[r] !== undefined && firstAge[r] > t.age) {
      P('Technologie ' + key + ' kostet ' + RESOURCES[r].name + ', erst ab ' + AGES[firstAge[r]].short);
    }
  }
}

// --- report ---------------------------------------------------------------
const nB = Object.keys(BUILDINGS).length;
console.log('Inhaltspruefung: ' + nB + ' Gebaeude, ' + RES.length + ' Waren, '
  + TECH_LIST.length + ' Technologien, ' + Object.keys(UNITS).length + ' Einheiten, '
  + AGES.length + ' Zeitalter');
console.log('  Gebaeude je Zeitalter: '
  + AGES.map((a) => a.short + ' ' + Object.keys(BUILDINGS).filter((k) => BUILDINGS[k].age === a.id).length).join(' | '));
console.log('  Waren je Stufe: '
  + [0, 1, 2, 3].map((t) => 'T' + t + ' ' + RES.filter((r) => RESOURCES[r].tier === t).length).join(' | '));

if (warn.length) {
  console.log('\n' + warn.length + ' Hinweise:');
  for (const w of warn.slice(0, 10)) console.log('  - ' + w);
}
if (problems.length) {
  console.log('\nFEHLGESCHLAGEN: ' + problems.length + ' Probleme im Baum');
  for (const m of problems.slice(0, 30)) console.log('  x ' + m);
  process.exit(1);
}
console.log('\nBESTANDEN: der Baum ist widerspruchsfrei und vollstaendig erreichbar.');
