// ---------------------------------------------------------------------------
// ui.js - resource bar, selection panel, command card, tooltips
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

// ---------------------------------------------------------------------------
// The bar shows the handful of goods you steer by; the other three dozen live
// in the warehouse panel, sorted by production tier.
function buildResBar() {
  const bar = el('resbar');
  bar.innerHTML = '';
  UI.resNodes = {};
  // built with createElement rather than innerHTML so the value node can be
  // held onto directly instead of re-queried every frame
  const add = (key, label) => {
    const d = document.createElement('div');
    d.className = 'res';
    const chip = resIconSvg(key, 22);
    const val = document.createElement('b');
    val.textContent = '0';
    d.appendChild(chip);
    d.appendChild(val);
    d.onmouseenter = (ev) => showTooltip(resTip(key, label), ev);
    d.onmousemove = moveTooltip;
    d.onmouseleave = hideTooltip;
    bar.appendChild(d);
    UI.resNodes[key] = { el: d, val };
  };
  const p0 = G.players && G.players[G.humanId];
  for (const r of RES_BAR) {
    if (p0 && !resRelevant(p0, r)) continue;     // only what the town actually needs
    add(r, RESOURCES[r].name);
  }
  add('__pop', '👥', '#7fa8e0', 'Bevölkerung');
}

function resTip(key, label) {
  const p = G.players && G.players[G.humanId];
  if (!p) return `<b>${label}</b>`;
  if (key === '__pop') {
    const cls = POP_CLASSES.filter((c) => (p.popByClass[c.key] || 0) >= 1)
      .map((c) => `${Math.floor(p.popByClass[c.key])} ${c.name}`).join(' · ');
    return `<b>Bevölkerung</b><br>`
         + `<span style="color:#e8c14a">${p.pop} von ${p.popCap} vergeben · ${p.workersFree} frei</span><br>`
         + `<span style="opacity:.85">`
         + `${p.unitPop || 0} in Einheiten · ${p.workersUsed || 0} in Betrieben<br>`
         + (p.residentsReady > 0 ? `${p.residentsReady} bereit, am Stadtzentrum erstellt zu werden<br>` : '')
         + `${cls || 'Noch keine Wohnhäuser besetzt.'}<br>`
         + `Zufriedenheit ${Math.round(p.happiness)} %. `
         + `Es gibt nur eine Bevölkerung: wer in einer Werkstatt steht, kann nicht zugleich Soldat sein. `
         + `Mehr Wohnhäuser heben die Grenze.</span>`;
  }
  const d = RESOURCES[key];
  const cap = playerStockCap(p);
  const need = p.needState && p.needState[key];
  let s2 = `<b>${d.name}</b><br><span style="color:#e8c14a">${Math.floor(p.res[key])}`
         + (key === 'coins' ? '' : ` / ${cap}`) + `</span><br>`;
  if (!resRelevant(p, key) && FIRST_AGE[key] !== undefined) {
    s2 += `<span style="color:#c8a04a">Herstellbar ab der ${AGES[FIRST_AGE[key]].name}</span><br>`;
  }
  if (need && need.want > 0.0001) {
    const pct = Math.round(Math.min(1, need.got / need.want) * 100);
    s2 += `<span style="color:${pct >= 95 ? '#9ad48a' : '#ff9b9b'}">Bedarf zu ${pct} % gedeckt</span><br>`;
  } else if (need && need.got > 0) {
    s2 += `<span style="color:#9ad48a">deckt den Bedarf mit ab</span><br>`;
  }
  s2 += chainText(key);
  return s2 + `<span style="opacity:.85">${d.desc}</span>`;
}

// Which buildings make a good, and out of what. Answers "where does this come
// from?" without making the player hunt through the tree.
function chainText(key) {
  const makers = [];
  for (const k in BUILDINGS) {
    const bd = BUILDINGS[k];
    if (bd.outputs && bd.outputs[key]) {
      const from = bd.inputs ? Object.keys(bd.inputs).map((r) => RESOURCES[r].name).join(' + ') : null;
      makers.push(from ? `${bd.name} (aus ${from})` : bd.name);
    }
  }
  if (!makers.length) return '';
  return `<span class="chain">Quelle: ${makers.slice(0, 3).join(', ')}</span><br>`;
}

function updateTopBar() {
  const p = G.players[G.humanId];
  // the age changes which goods are worth a slot, so rebuild on age change
  if (!UI.resNodes || UI.resBarAge !== p.age) { UI.resBarAge = p.age; buildResBar(); }
  for (const r of RES_BAR) {
    const n = UI.resNodes[r];
    if (!n) continue;
    n.val.textContent = Math.floor(p.res[r]);
    const need = p.needState && p.needState[r];
    n.el.classList.toggle('low', !!(need && need.want > 0.0001 && need.got < need.want * 0.95));
  }
  const pn = UI.resNodes.__pop;
  if (pn) {
    pn.val.textContent = `${p.pop}/${p.popCap}`;
    pn.el.classList.toggle('low', p.workersFree <= 0);
  }
  el('agebadge').textContent = AGES[p.age].name;
  const t = Math.floor(G.time);
  el('clock').textContent = `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`;
}

// ---------------------------------------------------------------------------
function orderLabel(u) {
  const o = u.order;
  switch (o.type) {
    case 'gather': return u.gatherType ? `sammelt ${resName(u.gatherType)}` : 'sammelt';
    case 'build': return 'baut';
    case 'repair': return 'repariert';
    case 'attack': return 'kämpft';
    case 'attackmove': return 'rückt vor';
    case 'move': return 'bewegt sich';
    case 'flee': return 'flieht';
    case 'garrison': return 'bezieht Stellung';
    default: return 'untätig';
  }
}
function resName(r) {
  return RESOURCES[r] ? RESOURCES[r].name : r;
}

// ---------------------------------------------------------------------------
// Resource bar tooltips: what the number means and where it comes from.
// ---------------------------------------------------------------------------
const RES_TIPS = {
  food:  ['Nahrung', 'Von Schafen, Wildschweinen, Hirschen, Beeren und Farmen. Bezahlt Dorfbewohner, Infanterie, Kavallerie und den Vorstoß ins nächste Zeitalter.'],
  wood:  ['Holz', 'Von Bäumen. Bezahlt fast jedes Gebäude sowie Bogenschützen und Belagerungsgerät.'],
  gold:  ['Gold', 'Aus Goldvorkommen. Bezahlt die stärkeren Einheiten und viele Technologien.'],
  stone: ['Stein', 'Aus Steinvorkommen. Für Türme, Burgen und weitere Stadtzentren.'],
  pop:   ['Bevölkerung', 'Belegte von verfügbaren Plätzen. Jedes Haus gibt 5 Plätze, das Stadtzentrum ebenfalls.'],
};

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

function bindResourceTips() {
  for (const el2 of document.querySelectorAll('.res')) {
    const key = el2.dataset.tip;
    const t = RES_TIPS[key];
    if (!t) continue;
    el2.addEventListener('mouseenter', (ev) => {
      let extra = '';
      const p = G.players && G.players[G.humanId];
      if (p) {
        if (key === 'pop') {
          extra = `<span style="color:#e8c14a">${p.pop} von ${p.popCap} belegt</span><br>`;
        } else {
          extra = `<span style="color:#e8c14a">Vorrat ${Math.floor(p.res[key])}`
                + ` · insgesamt gesammelt ${Math.floor(p.stats.gathered[key])}</span><br>`;
        }
      }
      showTooltip(`<b>${t[0]}</b><br>${extra}<span style="opacity:.85">${t[1]}</span>`, ev);
    });
    el2.addEventListener('mousemove', moveTooltip);
    el2.addEventListener('mouseleave', hideTooltip);
  }
}

// ---------------------------------------------------------------------------
// Score, roughly along the lines of the original: economy, military, society.
// ---------------------------------------------------------------------------
function playerScore(p) {
  // sum over whatever goods exist rather than four hard-coded ones
  let raw = 0, made = 0;
  for (const r in p.stats.gathered) raw += p.stats.gathered[r] || 0;
  for (const r in p.stats.produced) made += (p.stats.produced[r] || 0) * (1 + RESOURCES[r].tier);
  const eco = raw / 20 + made / 10 + Math.floor(p.residents) * 2;
  let army = p.stats.killed * 8;
  let society = p.age * 60;
  for (const k in p.techs) if (p.techs[k] === true) society += 25;
  for (const u of G.units) {
    if (u.dead || u.owner !== p.id) continue;
    army += u.type === 'villager' ? 1 : 3;
  }
  for (const b of G.buildings) {
    if (b.dead || b.owner !== p.id || !b.complete) continue;
    society += b.type === 'towncenter' || b.type === 'castle' ? 20 : 6;
  }
  return Math.floor(eco + army + society);
}

function updateScoreboard() {
  const box = el('scoreboard');
  if (!box || !G.players.length) return;

  const rows = G.players.map((p) => ({ p, score: playerScore(p) }));
  rows.sort((a, b) => b.score - a.score);

  const sig = rows.map((r) => `${r.p.id}:${r.score}:${r.p.defeated ? 1 : 0}`).join('|');
  if (sig === UI.scoreSig) return;      // only touch the DOM when something moved
  UI.scoreSig = sig;

  box.innerHTML = '';
  const head = document.createElement('div');
  head.className = 'sbhead';
  head.innerHTML = '<span>Spieler</span><span>Punkte</span>';
  box.appendChild(head);

  for (const { p, score } of rows) {
    const row = document.createElement('div');
    row.className = 'sbrow' + (p.id === G.humanId ? ' me' : '') + (p.defeated ? ' out' : '');
    const age = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII'][p.age] || '';
    row.innerHTML =
      `<span class="dot" style="background:${p.color}"></span>` +
      `<span class="nm">${uiEscape(p.name)}</span>` +
      `<span class="ag">${age}</span>` +
      `<span class="sc">${score}</span>`;
    row.title = `${p.name} — ${AGES[p.age].name}`
      + `\nGesammelt: ${Math.floor(p.stats.gathered.food + p.stats.gathered.wood + p.stats.gathered.gold + p.stats.gathered.stone)}`
      + `\nEinheiten getötet: ${p.stats.killed} · verloren: ${p.stats.lost}`
      + `\nGebäude errichtet: ${p.stats.built}`;
    box.appendChild(row);
  }
}

function updateSelectionPanel() {
  const es = selectedEntities();
  const nameEl = el('selname'), subEl = el('selsub'), statsEl = el('selstats'), gridEl = el('selgrid');
  if (!es.length) {
    nameEl.textContent = 'Nichts ausgewählt';
    subEl.textContent = '';
    statsEl.innerHTML = '';
    gridEl.innerHTML = '';
    return;
  }
  if (es.length === 1) {
    const e = es[0];
    gridEl.innerHTML = '';
    if (e.kind === 'node') {
      nameEl.textContent = RESOURCE_NODES[e.type].name;
      subEl.textContent = 'Rohstoffvorkommen';
      statsEl.innerHTML = `<span class="k">Verbleibend:</span> <b>${Math.ceil(e.amount)}</b> ${resName(e.res)}`;
      return;
    }
    const own = e.owner === G.humanId;
    const p = G.players[G.humanId];
    nameEl.textContent = e.def.name;
    subEl.textContent = own
      ? (e.kind === 'building' ? 'Eigenes Gebäude' : 'Eigene Einheit')
      : G.players[e.owner].name;
    subEl.style.color = G.players[e.owner].color;
    let s = `<span class="k">Leben:</span> <b>${Math.ceil(e.hp)}</b> / ${e.maxHp}<br>`;
    if (e.def.atk) s += `<span class="k">Angriff:</span> ${atkOf(e)} &nbsp; <span class="k">Reichweite:</span> ${rangeOf(e).toFixed(1)}<br>`;
    s += `<span class="k">Rüstung:</span> ${armorOf(e, false)} / ${armorOf(e, true)} (Nah/Fern)<br>`;
    if (e.kind === 'unit') {
      s += `<span class="k">Status:</span> ${orderLabel(e)}<br>`;
      if (e.carrying) s += `<span class="k">Trägt:</span> ${Math.floor(e.carrying.amount)} ${resName(e.carrying.res)}<br>`;
    } else {
      if (!e.complete) s += `<span class="k">Bau:</span> ${Math.floor(e.buildProgress * 100)} %<br>`;
      else if (e.def.inputs || e.def.outputs) {
        const st = statusText(e);
        const good = e.status === 'ok';
        s += `<span class="k">Betrieb:</span> <b style="color:${good ? '#9ad48a' : '#ff9b9b'}">${st}</b>`
           + (good ? ` (${Math.floor((e.prog || 0) * 100)} %)` : '') + '<br>';
        const inp = e.def.inputs ? Object.keys(e.def.inputs).map((r) => `${e.def.inputs[r]} ${RESOURCES[r].short}`).join(' + ') : '—';
        const out = e.def.outputs ? Object.keys(e.def.outputs).map((r) => `${e.def.outputs[r]} ${RESOURCES[r].short}`).join(' + ') : '—';
        s += `<span class="k">Kette:</span> ${inp} → ${out}<br>`;
      }
      if (e.def.workers) {
        const have = e.workers || 0;
        let boxes = '';
        for (let i = 0; i < e.def.workers; i++) {
          boxes += `<span class="wslot${i < have ? ' on' : ''}"></span>`;
        }
        s += `<span class="k">Belegschaft:</span> ${boxes} <b>${have}/${e.def.workers}</b>`
           + (have < e.def.workers && p.workersFree <= 0
              ? ' <span style="color:#ff9b9b">— keine freie Bevölkerung</span>' : '')
           + '<br>';
      }
      if (e.def.storage) s += `<span class="k">Lagerreichweite:</span> ${e.def.storage}<br>`;
      if (e.def.popClass) s += `<span class="k">Bevölkerung:</span> ${Math.floor(e.residents || 0)} / ${e.def.pop} ${POP_CLASS_BY_KEY[e.def.popClass].name}<br>`;
      if (e.def.garrison) s += `<span class="k">Besatzung:</span> ${e.garrison.length} / ${e.def.garrison}<br>`;
      if (e.def.pop) s += `<span class="k">Platz für:</span> +${e.def.pop} Bevölkerung<br>`;
    }
    statsEl.innerHTML = s;
    return;
  }

  // multiple
  const counts = {};
  for (const e of es) {
    const key = e.kind === 'node' ? RESOURCE_NODES[e.type].name : e.def.name;
    counts[key] = (counts[key] || 0) + 1;
  }
  nameEl.textContent = `${es.length} Einheiten`;
  subEl.textContent = Object.keys(counts).map((k) => `${counts[k]}x ${k}`).join(', ');
  subEl.style.color = '';
  statsEl.innerHTML = '';
  gridEl.innerHTML = '';
  for (const e of es.slice(0, 60)) {
    if (e.kind === 'node') continue;
    const d = document.createElement('div');
    d.className = 'selicon';
    d.textContent = e.def.icon || '?';
    d.title = e.def.name;
    const hp = document.createElement('div');
    hp.className = 'hpb';
    hp.style.width = Math.round((e.hp / e.maxHp) * 25) + 'px';
    d.appendChild(hp);
    d.onclick = (ev) => {
      if (ev.shiftKey) { G.selection.delete(selKey(e)); }
      else { clearSelection(); addToSelection(e); }
      G.dirtySelection = true;
    };
    gridEl.appendChild(d);
  }
}

// ---------------------------------------------------------------------------
function costTooltip(name, cost, desc, extra) {
  let s = `<b>${name}</b><br>`;
  if (cost) {
    const parts = RES.filter((r) => cost[r]).map((r) => `${cost[r]} ${resName(r)}`);
    if (parts.length) s += `<span style="color:#e8c14a">${parts.join(' · ')}</span><br>`;
  }
  if (extra) s += `${extra}<br>`;
  if (desc) s += `<span style="opacity:.85">${desc}</span>`;
  return s;
}

function buildProblemFor(type) {
  const t = G.hoverTile;
  const p = G.players[G.humanId];
  const d = BUILDINGS[type];
  if (d.needs) for (const req of d.needs) if (!hasBuilding(G.humanId, req)) return `Benötigt: ${BUILDINGS[req].name}`;
  if (!canAfford(p, d.cost)) return 'Fehlt: ' + missingFor(p, d.cost).join(', ');
  return null;
}

function costLine(cost) {
  if (!cost) return '';
  const p = G.players[G.humanId];
  return Object.keys(cost).map((r) => {
    const short = p.res[r] < cost[r];
    return `<span style="color:${short ? '#ff9b9b' : '#e8c14a'}">${cost[r]} ${RESOURCES[r].name}</span>`;
  }).join(' · ');
}

// A building tooltip has to answer: what does it cost, what does it need
// around it, and what does it turn into what.
function buildingTip(d, problem) {
  let s2 = `<b>${d.name}</b><br>${costLine(d.cost)}<br>`;
  if (d.inputs || d.outputs) {
    const inp = d.inputs ? Object.keys(d.inputs).map((r) => `${d.inputs[r]} ${RESOURCES[r].short}`).join(' + ') : '—';
    const out = d.outputs ? Object.keys(d.outputs).map((r) => `${d.outputs[r]} ${RESOURCES[r].short}`).join(' + ') : '—';
    s2 += `<span class="chain">${inp} → ${out} alle ${d.cycle}s</span><br>`;
  }
  const bits = [];
  if (d.workers) bits.push(`braucht ${d.workers} Bevölkerung`);
  if (d.pop) bits.push(`+${d.pop} Bevölkerung${d.popClass ? ' (' + POP_CLASS_BY_KEY[d.popClass].name + ')' : ''}`);
  if (d.storage) bits.push(`Lagerreichweite ${d.storage}`);
  if (d.site === 'coast') bits.push('am Wasser');
  if (d.site === 'fertile') bits.push('fruchtbarer Boden');
  if (d.site && d.site.startsWith('node:')) bits.push('nahe Vorkommen');
  if (bits.length) s2 += `<span style="opacity:.8">${bits.join(' · ')}</span><br>`;
  if (problem) s2 += `<span style="color:#ff9b9b">${problem}</span><br>`;
  s2 += `<span style="opacity:.85">${d.desc}</span>`;
  return s2;
}

function buildCommandCard() {
  const cmds = [];
  const p = G.players[G.humanId];
  const es = selectedEntities().filter((e) => e.owner === G.humanId);
  const units = es.filter((e) => e.kind === 'unit');
  const buildings = es.filter((e) => e.kind === 'building');
  const vills = units.filter((u) => u.type === 'villager');

  // ---- building selected ----
  if (buildings.length && !units.length) {
    const b = buildings[0];
    if (!b.complete) {
      cmds.push({ icon: '✖', label: 'Abreißen', tip: 'Baustelle entfernen',
        action: () => submitCommand({ c: CMD.DELETE, b: b.id }) });
      return cmds;
    }
    if (b.def.trains) {
      for (const t of b.def.trains) {
        if (t === 'villager') continue;   // one button below, not two
        const d = UNITS[t];
        const locked = d.age > p.age;
        cmds.push({
          icon: d.icon, label: d.short || d.name,
          tip: costTooltip(d.name, d.cost, d.desc, locked ? `Benötigt ${AGES[d.age].name}` : `Dauer ${d.buildTime}s`),
          disabled: locked || !canAfford(p, d.cost) || p.pop >= p.popCap,
          action: () => {
            // validated again on execution; this is just early feedback
            if (p.pop >= p.popCap) { G.toast('Baue Häuser für mehr Bevölkerung', true); return; }
            if (!canAfford(p, d.cost)) { G.toast('Nicht genug Rohstoffe', true); return; }
            submitCommand({ c: CMD.TRAIN, b: b.id, t });
          },
        });
      }
      // One "Dorfbewohner" button covers both cases so the player never has
      // to reason about which of two buttons to click: grown housing
      // headroom comes out free and instant, and once that runs dry the same
      // button falls back to the old paid, timed training queue.
      if (b.def.trains.includes('villager')) {
        const d = UNITS.villager;
        const ready = p.residentsReady || 0;
        const locked = d.age > p.age;
        cmds.push({
          icon: d.icon, label: d.short || d.name,
          tip: ready > 0
            ? `<b>Dorfbewohner erstellen</b><br>`
              + `<span style="color:#e8c14a">${ready} bereit</span><br>`
              + '<span style="opacity:.85">Setzt gewachsenen Wohnraum sofort in einen Bewohner um, der am '
              + 'Stadtzentrum erscheint und dann Betrieben zugewiesen werden kann. Kostenlos.</span>'
            : costTooltip(d.name, d.cost, d.desc, locked ? `Benötigt ${AGES[d.age].name}`
              : `Kein Wohnraum frei -- wird stattdessen ausgebildet. Dauer ${d.buildTime}s`),
          disabled: locked || (ready <= 0 && (!canAfford(p, d.cost) || p.pop >= p.popCap)),
          action: () => {
            if (locked) return;
            if (p.residentsReady > 0) { submitCommand({ c: CMD.SPAWN_RESIDENT, b: b.id }); return; }
            if (p.pop >= p.popCap) { G.toast('Baue Häuser für mehr Bevölkerung', true); return; }
            if (!canAfford(p, d.cost)) { G.toast('Nicht genug Rohstoffe', true); return; }
            submitCommand({ c: CMD.SPAWN_RESIDENT, b: b.id });
          },
        });
      }
    }
    if (b.def.techs) {
      for (const id of b.def.techs) {
        const t = TECHS[id];
        if (p.techs[id] === true) continue;
        cmds.push({
          icon: '★', label: t.short || t.name,
          tip: costTooltip(t.name, t.cost, t.desc),
          disabled: t.age > p.age || !canAfford(p, t.cost) || !!p.techs[id],
          action: () => {
            if (!canAfford(p, t.cost)) { G.toast('Nicht genug Rohstoffe', true); return; }
            submitCommand({ c: CMD.RESEARCH, b: b.id, t: id });
          },
        });
      }
    }
    if (b.type === 'towncenter') {
      for (const id of ['loom', 'wheelbarrow', 'handCart']) {
        const t = TECHS[id];
        if (p.techs[id] === true) continue;
        cmds.push({
          icon: '★', label: t.short || t.name,
          tip: costTooltip(t.name, t.cost, t.desc),
          disabled: t.age > p.age || !canAfford(p, t.cost) || !!p.techs[id],
          action: () => {
            if (!canAfford(p, t.cost)) { G.toast('Nicht genug Rohstoffe', true); return; }
            submitCommand({ c: CMD.RESEARCH, b: b.id, t: id });
          },
        });
      }
      // The button used to disappear above the Dark Age -- a leftover from
      // when there were four of them -- so the last four were unreachable.
      if (p.age + 1 < AGES.length) {
        const next = AGES[p.age + 1];
        const blockers = ageBlockers(p);
        const why = blockers.length
          ? `<br><span style="color:#ff9b9b">Fehlt: ${blockers.join(', ')}</span>` : '';
        cmds.push({
          icon: '⇧', label: 'Zeitalter',
          tip: costTooltip(`Vorstoß in die ${next.name}`, next.cost,
            `Schaltet neue Gebäude und Einheiten frei. Dauer ${next.time}s.` + why),
          disabled: p.advancing || blockers.length > 0,
          action: () => {
            // Cost is only one of the conditions. Checking it alone meant a
            // click with the population or a building missing did nothing at
            // all and said nothing either.
            const miss = ageBlockers(p);
            if (miss.length) { G.toast('Fehlt noch: ' + miss.join(', '), true); return; }
            submitCommand({ c: CMD.ADVANCE_AGE, b: b.id });
          },
        });
      }
    }
    if (b.def.workers) {
      const have = b.workers || 0;
      cmds.push({
        icon: '＋', label: 'Arbeiter',
        tip: `<b>Bevölkerung zuweisen</b><br>`
           + `<span style="color:#e8c14a">${have} von ${b.def.workers} · ${p.workersFree} frei</span><br>`
           + '<span style="opacity:.85">Ein halb besetzter Betrieb arbeitet halb so schnell. '
           + 'Wer hier arbeitet, steht nicht in der Armee.</span>',
        disabled: have >= b.def.workers || p.workersFree <= 0,
        action: () => submitCommand({ c: CMD.WORKERS, b: b.id, d: 1 }),
      });
      cmds.push({
        icon: '－', label: 'Abziehen',
        tip: `<b>Bevölkerung abziehen</b><br>`
           + `<span style="color:#e8c14a">${have} von ${b.def.workers} im Einsatz</span><br>`
           + '<span style="opacity:.85">Gibt Leute frei — für einen anderen Betrieb oder für Einheiten.</span>',
        disabled: have <= 0,
        action: () => submitCommand({ c: CMD.WORKERS, b: b.id, d: -1 }),
      });
    }
    if (b.def.garrison && b.garrison.length) {
      cmds.push({ icon: '⇩', label: 'Ausrücken', tip: 'Besatzung verlässt das Gebäude',
        action: () => submitCommand({ c: CMD.UNGARRISON, b: b.id }) });
    }
    cmds.push({ icon: '✖', label: 'Abreißen', tip: 'Gebäude zerstören', action: () => {
      if (b.type === 'towncenter' && G.buildings.filter((x) => !x.dead && x.owner === G.humanId && x.type === 'towncenter').length <= 1) {
        G.toast('Das letzte Stadtzentrum kann nicht abgerissen werden', true); return;
      }
      submitCommand({ c: CMD.DELETE, b: b.id });
    } });
    return cmds;
  }

  // ---- villagers ----
  if (vills.length) {
    if (UI.cardMode && BUILDINGS_BY_CAT[UI.cardMode]) {
      for (const type of BUILDINGS_BY_CAT[UI.cardMode]) {
        const d = BUILDINGS[type];
        if (d.age > p.age) continue;                  // only what you can build now
        const problem = buildProblemFor(type);
        cmds.push({
          icon: d.icon, label: d.short || d.name,
          tip: buildingTip(d, problem),
          disabled: !!problem,
          action: () => {
            if (d.roadTool) { G.placing = { type, road: d.roadTool }; return; }
            startPlacing(type);
          },
        });
      }
      cmds.push({ icon: '↩', label: 'Zurück', tip: 'Zurück zum Hauptmenü',
        action: () => { UI.cardMode = null; G.dirtySelection = true; } });
      return cmds;
    }
    for (const c of CATEGORIES) {
      const list = BUILDINGS_BY_CAT[c.key].filter((k) => BUILDINGS[k].age <= p.age);
      if (!list.length) continue;                     // empty category, no button
      const next = BUILDINGS_BY_CAT[c.key].filter((k) => BUILDINGS[k].age === p.age + 1).length;
      cmds.push({
        icon: c.icon, label: c.name.split(' ')[0],
        tip: `<b>${c.name}</b><br><span style="opacity:.85">${list.length} verfügbar`
           + (next ? ` · ${next} weitere in der ${AGES[p.age + 1].name}` : '') + '.</span>',
        action: () => { UI.cardMode = c.key; G.dirtySelection = true; },
      });
    }
    cmds.push({ icon: '⛏', label: 'Sammeln', tip: 'Nächstes Rohstoffvorkommen abbauen', action: () => {
      for (const v of vills) {
        const n = findNearestNode(v.x, v.y, 'meat', 20) || findNearestNode(v.x, v.y, 'wood', 30);
        if (n) submitCommand({ c: CMD.GATHER, u: [v.id], n: n.id });
      }
    } });
  }

  // ---- any own units ----
  if (units.length) {
    cmds.push({ icon: '■', label: 'Halten', tip: 'Alle Befehle abbrechen (S)',
      action: () => submitCommand({ c: CMD.STOP, u: units.map((u) => u.id) }) });
    if (units.some((u) => u.def.atk > 0)) {
      cmds.push({ icon: '⚔', label: 'Angriff', tip: 'Angriffsbefehl: danach Ziel anklicken (A)', action: () => {
        G.attackMoveArmed = true; G.toast('Angriffsbefehl: Ziel anklicken');
      } });
    }
    cmds.push({ icon: '⌂', label: 'Einquart.', tip: 'In das nächste Gebäude mit Besatzung einrücken',
      action: () => submitCommand({ c: CMD.GARRISON, u: units.map((u) => u.id) }) });
  }
  return cmds;
}

// ---------------------------------------------------------------------------
// Rebuilding the DOM every tick would kill hover tooltips, so the grid is only
// rebuilt when its *shape* changes; otherwise we just refresh enabled state.
function renderCommandCard() {
  const grid = el('cmdgrid');
  const cmds = buildCommandCard();
  const sig = cmds.map((c) => c.icon + c.label).join('|');

  if (sig !== UI.lastSig) {
    UI.lastSig = sig;
    grid.innerHTML = '';
    UI.nodes = [];
    cmds.forEach((c, i) => {
      const d = document.createElement('div');
      d.className = 'cmd';
      const hk = UI.hotkeyOrder[i];
      d.innerHTML = `<div class="big">${c.icon}</div><div>${c.label}</div>` + (hk ? `<div class="hk">${hk.toUpperCase()}</div>` : '');
      d.onmouseenter = (ev) => showTooltip((UI.slots[i] || c).tip || c.label, ev);
      d.onmousemove = (ev) => moveTooltip(ev);
      d.onmouseleave = hideTooltip;
      d.onclick = () => {
        const cur = UI.slots[i];
        if (cur && !cur.disabled) { cur.action(); G.dirtySelection = true; }
      };
      grid.appendChild(d);
      UI.nodes.push(d);
    });
  }
  UI.slots = cmds;
  if (UI.nodes) {
    for (let i = 0; i < UI.nodes.length; i++) {
      UI.nodes[i].classList.toggle('disabled', !!cmds[i] && !!cmds[i].disabled);
    }
  }
  renderQueue();
  updateScoreboard();
  renderStorePanel();
  renderTreePanel();
}

function renderQueue() {
  const q = el('queue');
  q.innerHTML = '';
  const es = selectedEntities().filter((e) => e.kind === 'building' && e.owner === G.humanId);
  if (!es.length) return;
  const b = es[0];
  b.queue.forEach((job, i) => {
    const d = document.createElement('div');
    d.className = 'qitem';
    const label = job.kind === 'unit' ? UNITS[job.type].icon : job.kind === 'tech' ? '★' : '⇧';
    d.textContent = label;
    d.title = (job.kind === 'unit' ? UNITS[job.type].name : job.kind === 'tech' ? TECHS[job.type].name : AGES[job.age].name) + ' — Klick zum Abbrechen';
    const pg = document.createElement('div');
    pg.className = 'pg';
    pg.style.width = Math.round((job.t / job.total) * 28) + 'px';
    d.appendChild(pg);
    d.onclick = () => { submitCommand({ c: CMD.CANCEL_QUEUE, b: b.id, i }); G.dirtySelection = true; };
    q.appendChild(d);
  });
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

// ---------------------------------------------------------------------------
// Warehouse panel: every good, grouped by production tier.
// ---------------------------------------------------------------------------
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
