// ---------------------------------------------------------------------------
// ui_scoreboard.js - the per-player score box: a rough score along the lines
// of the original (economy, military, society) and the scoreboard rows.
// ---------------------------------------------------------------------------
'use strict';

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
