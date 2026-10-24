// ---------------------------------------------------------------------------
// ui_scoreboard.js - the per-player score box. The score itself is computed
// in stats_history.js, which also records it over time; this file only shows
// the rows.
// ---------------------------------------------------------------------------
'use strict';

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
      + `\nGesammelt: ${Math.floor(gatheredTotal(p))}`
      + `\nEinheiten getötet: ${p.stats.killed} · verloren: ${p.stats.lost}`
      + `\nGebäude errichtet: ${p.stats.built}`;
    box.appendChild(row);
  }
}
