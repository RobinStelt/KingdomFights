// ---------------------------------------------------------------------------
// ui_selection.js - the bottom-left selection panel: one entity's stats, or
// a summary grid when several are selected.
// ---------------------------------------------------------------------------
'use strict';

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
