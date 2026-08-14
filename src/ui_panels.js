// ---------------------------------------------------------------------------
// ui_panels.js - the side panels: the warehouse (every good, grouped by
// production tier) and the building/research tree browser.
// ---------------------------------------------------------------------------
'use strict';

function renderStorePanel() {
  const body = el('storeBody');
  if (!body || el('storePanel').hidden) return;
  const p = G.players[G.humanId];
  const cap = playerStockCap(p);
  const tierNames = ['Rohstoffe', 'Verarbeitet', 'Fertigwaren', 'Währung'];

  let html = `<div style="margin-bottom:8px;opacity:.85">`
    + `Lagerkapazität <b>${cap}</b> je Ware · ${p.storeCount} Lagergebäude<br>`
    + `Bevölkerung <b>${p.pop}/${p.popCap}</b> (${p.unitPop || 0} Einheiten, ${p.workersUsed || 0} Betriebe,`
    + ` <b>${p.workersFree}</b> frei) · Zufriedenheit <b>${Math.round(p.happiness)} %</b></div>`;

  let hidden = 0;
  RES_BY_TIER.forEach((list, tier) => {
    const shown = list.filter((r) => UI.storeAll || resRelevant(p, r));
    hidden += list.length - shown.length;
    if (!shown.length) return;
    html += `<div class="storeGroup"><h4>${tierNames[tier]}</h4><div class="storeGrid">`;
    for (const r of shown) {
      const d = RESOURCES[r];
      const amt = Math.floor(p.res[r]);
      const need = p.needState && p.needState[r];
      const short = need && need.want > 0.0001 && need.got < need.want * 0.95;
      const future = !resRelevant(p, r);
      const hint = future && FIRST_AGE[r] !== undefined
        ? ` — ab ${AGES[FIRST_AGE[r]].name}` : '';
      html += `<div class="storeRow${amt <= 0 ? ' zero' : ''}${short ? ' short' : ''}`
        + `${future ? ' future' : ''}" data-res="${r}" title="${uiEscape(d.name + hint + '. ' + d.desc)}">`
        + `<span class="ico"></span>`
        + `<span>${d.short}</span><span class="amt">${future ? AGES[FIRST_AGE[r]].short : amt}</span></div>`;
    }
    html += '</div></div>';
  });
  if (hidden > 0 || UI.storeAll) {
    html += `<div style="margin-top:6px"><button class="tbtn" id="storeAllBtn">`
      + (UI.storeAll ? 'Nur benötigte Waren' : `${hidden} spätere Waren zeigen`)
      + '</button></div>';
  }
  body.innerHTML = html;
  // icons are SVG elements, so they are attached after the markup is in place
  for (const row of body.querySelectorAll('.storeRow')) {
    const slot = row.querySelector('.ico');
    if (slot) slot.appendChild(resIconSvg(row.dataset.res, 18));
  }
  const btn = el('storeAllBtn');
  if (btn) btn.onclick = () => { UI.storeAll = !UI.storeAll; renderStorePanel(); };
}

// ---------------------------------------------------------------------------
// Building and research tree browser.
// ---------------------------------------------------------------------------
function renderTreePanel() {
  const panel = el('treePanel');
  if (!panel || panel.hidden) return;
  const p = G.players[G.humanId];
  const tabs = el('treeTabs');

  if (!UI.treeTab) UI.treeTab = 'age';
  if (!tabs.dataset.built) {
    tabs.dataset.built = '1';
    const mk = (key, label) => {
      const d = document.createElement('div');
      d.className = 'sptab';
      d.textContent = label;
      d.dataset.k = key;
      d.onclick = () => { UI.treeTab = key; renderTreePanel(); };
      tabs.appendChild(d);
    };
    mk('age', 'Zeitalter');
    for (const c of CATEGORIES) mk(c.key, c.name);
    mk('tech', 'Forschung');
    const all = document.createElement('div');
    all.className = 'sptab';
    all.style.marginLeft = 'auto';
    all.dataset.k = '__all';
    all.textContent = 'Alle Epochen';
    all.onclick = () => { UI.treeAll = !UI.treeAll; renderTreePanel(); };
    tabs.appendChild(all);
  }
  const allTab = tabs.querySelector('.sptab[data-k="__all"]');
  if (allTab) {
    allTab.classList.toggle('sel', !!UI.treeAll);
    allTab.textContent = UI.treeAll ? 'Alle Epochen' : 'Nur diese Epoche';
  }
  for (const t of tabs.children) {
    if (t.dataset.k === '__all') continue;
    t.classList.toggle('sel', t.dataset.k === UI.treeTab);
  }

  const body = el('treeBody');
  let html = '';

  if (UI.treeTab === 'age') {
    for (const a of AGES) {
      if (!UI.treeAll && a.id > p.age + 1) continue;
      const done = p.age >= a.id;
      const next = a.id === p.age + 1;
      const blockers = next ? ageBlockers(p) : [];
      html += `<div class="treeRow${done ? ' done' : next ? '' : ' locked'}">`
        + `<div class="ti">${['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII'][a.id]}</div><div style="flex:1">`
        + `<div class="tn">${a.name}${done ? ' ✓' : ''}</div>`
        + `<div class="td">${a.desc}</div>`;
      if (a.cost) html += `<div class="tc">${costLine(a.cost)}</div>`;
      if (a.needClass) html += `<div class="td">Braucht ${a.needPop} ${POP_CLASS_BY_KEY[a.needClass].name}`
        + (a.needBuildings.length ? ' · ' + a.needBuildings.map((k) => BUILDINGS[k].name).join(', ') : '') + '</div>';
      if (next && blockers.length) html += `<div class="tc" style="color:#ff9b9b">Fehlt: ${blockers.join(', ')}</div>`;
      html += '</div></div>';
    }
  } else if (UI.treeTab === 'tech') {
    for (const key of TECH_LIST) {
      const t = TECHS[key];
      const done = p.techs[key] === true;
      if (!UI.treeAll && t.age > p.age && !done) continue;
      const locked = t.age > p.age || (t.needs && t.needs.some((n) => p.techs[n] !== true));
      html += `<div class="treeRow${done ? ' done' : locked ? ' locked' : ''}">`
        + `<div class="ti">★</div><div style="flex:1">`
        + `<div class="tn">${t.name}${done ? ' ✓' : ''}</div>`
        + `<div class="td">${t.desc}</div>`
        + `<div class="tc">${costLine(t.cost)} · ${BUILDINGS[t.at] ? BUILDINGS[t.at].name : t.at} · ${AGES[t.age].name}</div>`;
      if (t.needs) html += `<div class="td">Setzt voraus: ${t.needs.map((n) => TECHS[n].name).join(', ')}</div>`;
      html += '</div></div>';
    }
  } else {
    for (const key of BUILDINGS_BY_CAT[UI.treeTab] || []) {
      const d = BUILDINGS[key];
      const locked = d.age > p.age;
      if (!UI.treeAll && locked) continue;
      const built = hasBuilding(G.humanId, key);
      html += `<div class="treeRow${built ? ' done' : locked ? ' locked' : ''}">`
        + `<div class="ti">${d.icon}</div><div style="flex:1">`
        + `<div class="tn">${d.name}${built ? ' ✓' : ''} <span style="opacity:.5;font-weight:400">${AGES[d.age].short}</span></div>`
        + `<div class="td">${d.desc}</div>`
        + `<div class="tc">${costLine(d.cost)}</div>`;
      if (d.inputs || d.outputs) {
        const inp = d.inputs ? Object.keys(d.inputs).map((r) => `${d.inputs[r]} ${RESOURCES[r].short}`).join(' + ') : '—';
        const out = d.outputs ? Object.keys(d.outputs).map((r) => `${d.outputs[r]} ${RESOURCES[r].short}`).join(' + ') : '—';
        html += `<div class="chain">${inp} → ${out} · alle ${d.cycle}s · ${d.workers} Arbeiter</div>`;
      }
      if (d.needs) html += `<div class="td">Setzt voraus: ${d.needs.map((k) => BUILDINGS[k].name).join(', ')}</div>`;
      html += '</div></div>';
    }
  }
  body.innerHTML = html;
}

function toggleStorePanel() {
  const el2 = el('storePanel');
  el2.hidden = !el2.hidden;
  if (!el2.hidden) { el('treePanel').hidden = true; renderStorePanel(); }
}
function toggleTreePanel() {
  const el2 = el('treePanel');
  el2.hidden = !el2.hidden;
  if (!el2.hidden) { el('storePanel').hidden = true; renderTreePanel(); }
}
