// ---------------------------------------------------------------------------
// ui_topbar.js - the resource bar across the top: building it, keeping it
// live, and its tooltips (including where a good comes from and whether
// current demand is being met).
// ---------------------------------------------------------------------------
'use strict';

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
// Resource bar tooltips: what the number means and where it comes from.
// ---------------------------------------------------------------------------
const RES_TIPS = {
  food:  ['Nahrung', 'Von Schafen, Wildschweinen, Hirschen, Beeren und Farmen. Bezahlt Dorfbewohner, Infanterie, Kavallerie und den Vorstoß ins nächste Zeitalter.'],
  wood:  ['Holz', 'Von Bäumen. Bezahlt fast jedes Gebäude sowie Bogenschützen und Belagerungsgerät.'],
  gold:  ['Gold', 'Aus Goldvorkommen. Bezahlt die stärkeren Einheiten und viele Technologien.'],
  stone: ['Stein', 'Aus Steinvorkommen. Für Türme, Burgen und weitere Stadtzentren.'],
  pop:   ['Bevölkerung', 'Belegte von verfügbaren Plätzen. Jedes Haus gibt 5 Plätze, das Stadtzentrum ebenfalls.'],
};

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
