// ---------------------------------------------------------------------------
// content_build_core.js - the b() builder and category list shared by every
// content_build_*.js catalogue module.
//
// Economy model, deliberately a hybrid:
//   * Villagers still gather tier-0 goods from map nodes by hand, as in AoE.
//   * Extraction buildings (mines, quarries, farms) work a site automatically.
//   * Everything above tier 0 is made by buildings that consume from the
//     player's stock and emit new goods -- the Anno production chain.
//
// Every producing building needs three things to run: staff (free population),
// a connection to a storage building, and its inputs in stock. The UI reports
// which of the three is missing, because "my chain stopped" is otherwise the
// most frustrating thing in a game like this.
// ---------------------------------------------------------------------------
'use strict';

const BUILDINGS = {};

// b(key, category, age, size, hp, buildTime, cost, extra)
function b(key, cat, age, size, hp, buildTime, cost, extra) {
  const [w, h] = size;
  BUILDINGS[key] = Object.assign({
    key, cat, age, w, h, hp, buildTime, cost,
    name: key, short: key, icon: '?',
    los: 5, armor: 0, parmor: 7,
    needs: null,          // prerequisite building keys
    inputs: null, outputs: null, cycle: 0, workers: 0,
    site: null,           // 'forest' | 'node:<type>' | 'coast' | 'fertile' | 'water'
    siteRadius: 5,
    storage: 0,           // influence radius if this is a storage building
    pop: 0, popClass: null,
    desc: '',
  }, extra || {});
  return BUILDINGS[key];
}

const CATEGORIES = [
  { key: 'infra',    name: 'Infrastruktur', icon: '⌂' },
  { key: 'housing',  name: 'Wohnen',        icon: '🏠' },
  { key: 'food',     name: 'Nahrung',       icon: '🌾' },
  { key: 'raw',      name: 'Rohstoffe',     icon: '⛏' },
  { key: 'craft',    name: 'Verarbeitung',  icon: '⚒' },
  { key: 'water',    name: 'Hafen & See',   icon: '⚓' },
  { key: 'culture',  name: 'Kultur',        icon: '📖' },
  { key: 'military', name: 'Militär',       icon: '⚔' },
];
