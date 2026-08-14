// ---------------------------------------------------------------------------
// ui_commands.js - the bottom-right command card: what buttons the current
// selection offers (train, research, build menu, worker +/-, ...), their
// tooltips, and the training/research queue strip beneath them.
// ---------------------------------------------------------------------------
'use strict';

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
