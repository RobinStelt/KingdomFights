// ---------------------------------------------------------------------------
// stats_history.js - the match recorder.
//
// Every few seconds of simulation time each player's standing is written into
// a set of parallel arrays: score, army size, villagers, buildings, goods
// gathered, kills and losses. That is what turns the end screen from four
// numbers into a story -- who was ahead at minute ten, when the army was
// built, which raid actually cost something.
//
// Two properties matter:
//   * it samples on simulation time, not wall-clock, so fast-forward, pause
//     and a hidden tab all record the same curve, and a lockstep match records
//     the same curve on every client.
//   * it is bounded. Past HISTORY_MAX samples every second one is dropped and
//     the step doubles, so a four-hour match costs the same memory as a
//     one-hour one, just at coarser resolution.
// ---------------------------------------------------------------------------
'use strict';

const HISTORY_STEP = 5;      // simulation seconds between samples
const HISTORY_MAX = 720;     // samples kept before thinning (1h at 5s)

// The metrics, in the order the statistics screen offers them. `fmt` is only
// used for the axis and legend labels; the stored values are plain numbers.
const HISTORY_METRICS = [
  { key: 'score', name: 'Punkte', desc: 'Gesamtpunktzahl aus Wirtschaft, Militär und Gesellschaft.' },
  { key: 'military', name: 'Militär', desc: 'Kampfeinheiten auf der Karte (alles außer Dorfbewohnern).' },
  { key: 'villagers', name: 'Dorfbewohner', desc: 'Dorfbewohner, die Rohstoffe sammeln und bauen.' },
  { key: 'pop', name: 'Bevölkerung', desc: 'Vergebene Bevölkerung: Einheiten plus Betriebsbelegschaft.' },
  { key: 'buildings', name: 'Gebäude', desc: 'Fertiggestellte Gebäude im Besitz des Spielers.' },
  { key: 'gathered', name: 'Rohstoffe', desc: 'Insgesamt gesammelte Rohstoffe aus allen Vorkommen.' },
  { key: 'killed', name: 'Getötet', desc: 'Gegnerische Einheiten, die dieser Spieler getötet hat.' },
  { key: 'lost', name: 'Verloren', desc: 'Eigene Einheiten, die dieser Spieler verloren hat.' },
];

// ---------------------------------------------------------------------------
// The score itself: a rough reading along the lines of the original -- what
// the town produced, what it fields, and how far it has come. It lives here
// rather than in the scoreboard because the recorder needs it every few
// seconds and the scoreboard is only one of its readers.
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

// ---------------------------------------------------------------------------
function historyInit(nPlayers) {
  const series = [];
  for (let i = 0; i < nPlayers; i++) {
    const s = {};
    for (const m of HISTORY_METRICS) s[m.key] = [];
    series.push(s);
  }
  G.history = { step: HISTORY_STEP, next: 0, t: [], p: series };
}

// Called once per tick; cheap until a sample is actually due.
function historyTick() {
  const h = G.history;
  if (!h || G.time < h.next) return;
  h.next = G.time + h.step;
  historySample();
  if (h.t.length > HISTORY_MAX) historyThin();
}

function historySample() {
  const h = G.history;
  const n = G.players.length;
  if (!h || h.p.length !== n) return;

  // One sweep over the world rather than one per player: on a large map with
  // four opponents this runs every five seconds and should stay unnoticeable.
  const mil = new Array(n).fill(0);
  const vil = new Array(n).fill(0);
  const bld = new Array(n).fill(0);
  for (const u of G.units) {
    if (u.dead || u.owner < 0 || u.owner >= n) continue;
    if (u.type === 'villager') vil[u.owner]++;
    else mil[u.owner]++;
  }
  for (const b of G.buildings) {
    if (b.dead || !b.complete || b.owner < 0 || b.owner >= n) continue;
    bld[b.owner]++;
  }

  h.t.push(Math.round(G.time));
  for (let i = 0; i < n; i++) {
    const p = G.players[i];
    const s = h.p[i];
    let raw = 0;
    for (const r in p.stats.gathered) raw += p.stats.gathered[r] || 0;
    s.score.push(playerScore(p));
    s.military.push(mil[i]);
    s.villagers.push(vil[i]);
    s.pop.push(p.pop);
    s.buildings.push(bld[i]);
    s.gathered.push(Math.round(raw));
    s.killed.push(p.stats.killed);
    s.lost.push(p.stats.lost);
  }
}

// Halve the resolution in place: keep every second sample, double the step.
// The last sample is kept whatever its index, so "now" never jumps backwards.
function historyThin() {
  const h = G.history;
  const keep = (arr) => {
    const out = [];
    for (let i = 0; i < arr.length; i += 2) out.push(arr[i]);
    if ((arr.length - 1) % 2 !== 0) out.push(arr[arr.length - 1]);
    return out;
  };
  h.t = keep(h.t);
  for (const s of h.p) for (const m of HISTORY_METRICS) s[m.key] = keep(s[m.key]);
  h.step *= 2;
}

// The value a player holds right now, without waiting for the next sample --
// used for the legend and the summary table so they never lag the game.
function historyLatest(playerIndex, metric) {
  const h = G.history;
  if (!h || !h.p[playerIndex]) return 0;
  const a = h.p[playerIndex][metric];
  return a && a.length ? a[a.length - 1] : 0;
}
