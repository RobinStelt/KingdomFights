// ---------------------------------------------------------------------------
// ui_core.js - shared UI state, small DOM helpers, tooltips and toasts used
// by every ui_*.js module.
// ---------------------------------------------------------------------------
'use strict';

const UI = {
  cardMode: null,      // null | 'eco' | 'mil'
  slots: [],
  // deliberately avoids a/s/g/h/b/v/p which are global hotkeys
  hotkeyOrder: ['q', 'w', 'e', 'r', 't', 'd', 'f', 'z', 'x', 'c', 'n', 'm', 'j', 'k', 'l'],
  lastSig: '',
};

// Buildings grouped the way the build menu shows them, cheapest first so the
// early game reads top-left to bottom-right.
const BUILDINGS_BY_CAT = (() => {
  const m = {};
  for (const c of CATEGORIES) m[c.key] = [];
  for (const k in BUILDINGS) {
    const d = BUILDINGS[k];
    if (m[d.cat]) m[d.cat].push(k);
  }
  for (const c in m) m[c].sort((a, b2) => BUILDINGS[a].age - BUILDINGS[b2].age || a.localeCompare(b2));
  return m;
})();

function el(id) { return document.getElementById(id); }

function resName(r) {
  return RESOURCES[r] ? RESOURCES[r].name : r;
}

// The age at which a good can first exist, derived from the chains once at
// startup. Used to hide goods, buildings and research the player cannot reach
// yet -- 43 goods and 98 buildings at once is noise, not information.
const FIRST_AGE = (() => {
  const f = {};
  for (const k in RESOURCE_NODES) f[RESOURCE_NODES[k].res] = 0;
  f.coins = 0;                                     // taxes exist from minute one
  for (let pass = 0; pass < 10; pass++) {
    for (const k in BUILDINGS) {
      const d = BUILDINGS[k];
      if (!d.outputs) continue;
      let ready = d.age, ok = true;
      for (const r in d.inputs || {}) {
        if (f[r] === undefined) { ok = false; break; }
        if (f[r] > ready) ready = f[r];
      }
      if (!ok) continue;
      for (const r in d.outputs) if (f[r] === undefined || f[r] > ready) f[r] = ready;
    }
  }
  return f;
})();

// A good is worth showing once it can flow, or as soon as you hold any.
function resRelevant(p, r) {
  return (FIRST_AGE[r] !== undefined && FIRST_AGE[r] <= p.age) || p.res[r] > 0.5;
}

function uiEscape(t) {
  return String(t).replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// ---------------------------------------------------------------------------
function showTooltip(html, ev) {
  const t = el('tooltip');
  t.innerHTML = html;
  t.style.display = 'block';
  moveTooltip(ev);
}
function moveTooltip(ev) {
  const t = el('tooltip');
  const x = Math.min(ev.clientX + 14, window.innerWidth - t.offsetWidth - 8);
  const y = Math.max(8, ev.clientY - t.offsetHeight - 14);
  t.style.left = x + 'px';
  t.style.top = y + 'px';
}
function hideTooltip() { el('tooltip').style.display = 'none'; }

function toast(msg, warn) {
  const c = el('toasts');
  const d = document.createElement('div');
  d.className = 'toast' + (warn ? ' warn' : '');
  d.textContent = msg;
  c.appendChild(d);
  setTimeout(() => d.remove(), 4000);
  while (c.children.length > 5) c.firstChild.remove();
}

function closeMenus() { UI.cardMode = null; G.dirtySelection = true; }

// hotkeys routed from input.js
function uiHotkey(k) {
  if (k === 'b') { UI.cardMode = UI.cardMode === 'eco' ? null : 'eco'; G.dirtySelection = true; return; }
  if (k === 'v') { UI.cardMode = UI.cardMode === 'mil' ? null : 'mil'; G.dirtySelection = true; return; }
  const idx = UI.hotkeyOrder.indexOf(k);
  if (idx >= 0 && UI.slots[idx] && !UI.slots[idx].disabled) {
    UI.slots[idx].action();
    G.dirtySelection = true;
  }
}
