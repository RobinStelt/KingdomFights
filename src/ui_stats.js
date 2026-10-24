// ---------------------------------------------------------------------------
// ui_stats.js - the statistics screen: a line chart of the recorded match
// history (stats_history.js) plus the summary table that the end screen also
// uses.
//
// The chart is inline SVG rather than a canvas. It is drawn a handful of times
// a second at most, the numbers involved are small, and SVG gives crisp text
// and hit-testing for free -- a canvas would only add a second render path.
// ---------------------------------------------------------------------------
'use strict';

const Stats = { metric: 'score', open: false, timer: 0, hover: -1 };

// ---------------------------------------------------------------------------
// Formatting
// ---------------------------------------------------------------------------
function statsFmt(v) {
  if (v >= 1e6) return (v / 1e6).toFixed(1).replace('.', ',') + ' Mio.';
  if (v >= 10000) return (v / 1000).toFixed(1).replace('.', ',') + ' Tsd.';
  return String(Math.round(v));
}

function statsClock(sec) {
  const t = Math.max(0, Math.floor(sec));
  return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`;
}

// A round number at or above `v`, so the top gridline reads 400 and not 387.
function statsNiceMax(v) {
  if (v <= 0) return 4;
  const mag = Math.pow(10, Math.floor(Math.log10(v)));
  for (const s of [1, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10]) {
    if (v <= s * mag) return s * mag;
  }
  return 10 * mag;
}

// ---------------------------------------------------------------------------
// The chart
// ---------------------------------------------------------------------------
const CHART_PAD = { l: 56, r: 16, t: 14, b: 28 };

function statsChartSvg(metric, w, h) {
  const hs = G.history;
  const P = CHART_PAD;
  const pw = Math.max(10, w - P.l - P.r);
  const ph = Math.max(10, h - P.t - P.b);
  const frame = (inner) =>
    `<svg class="chart" viewBox="0 0 ${w} ${h}" width="100%" height="${h}" preserveAspectRatio="none">${inner}</svg>`;

  if (!hs || hs.t.length < 2) {
    return frame(`<text x="${w / 2}" y="${h / 2}" class="cnote" text-anchor="middle">`
      + `Noch keine Daten — die Aufzeichnung beginnt mit der Partie.</text>`);
  }

  const n = hs.t.length;
  const t0 = hs.t[0], t1 = Math.max(hs.t[n - 1], t0 + 1);
  let peak = 0;
  for (const s of hs.p) for (const v of s[metric]) if (v > peak) peak = v;
  const ymax = statsNiceMax(peak);

  const X = (i) => P.l + ((hs.t[i] - t0) / (t1 - t0)) * pw;
  const Y = (v) => P.t + ph - (v / ymax) * ph;

  let g = '';
  // Horizontal gridlines. Four bands normally, but a metric that peaks at two
  // units gets two -- quartering it would print "1, 1, 0, 0" up the axis.
  const bands = ymax >= 4 ? 4 : Math.max(1, Math.round(ymax));
  for (let k = 0; k <= bands; k++) {
    const v = (ymax * k) / bands;
    const y = Y(v);
    g += `<line x1="${P.l}" y1="${y}" x2="${P.l + pw}" y2="${y}" class="cgrid"/>`
       + `<text x="${P.l - 8}" y="${y + 4}" class="clab" text-anchor="end">${statsFmt(v)}</text>`;
  }
  // vertical time ticks
  const ticks = Math.min(6, Math.max(2, Math.round(pw / 110)));
  for (let k = 0; k <= ticks; k++) {
    const x = P.l + (pw * k) / ticks;
    const t = t0 + ((t1 - t0) * k) / ticks;
    g += `<line x1="${x}" y1="${P.t}" x2="${x}" y2="${P.t + ph}" class="cgrid faint"/>`
       + `<text x="${x}" y="${P.t + ph + 18}" class="clab" text-anchor="middle">${statsClock(t)}</text>`;
  }

  // One polyline per player. Drawn in reverse score order so the leader ends
  // up on top and is never hidden under a line that runs alongside it.
  const order = G.players.map((p, i) => i)
    .sort((a, b) => historyLatest(a, metric) - historyLatest(b, metric));
  let lines = '';
  for (const i of order) {
    const s = hs.p[i];
    if (!s) continue;
    const arr = s[metric];
    let d = '';
    for (let k = 0; k < n && k < arr.length; k++) d += `${k ? 'L' : 'M'}${X(k).toFixed(1)} ${Y(arr[k]).toFixed(1)} `;
    lines += `<path d="${d}" fill="none" stroke="${G.players[i].color}" stroke-width="2.2"`
           + ` stroke-linejoin="round" stroke-linecap="round"`
           + (G.players[i].defeated ? ' stroke-dasharray="5 4" opacity=".65"' : '') + '/>';
  }

  const hover = Stats.hover >= 0 && Stats.hover < n
    ? `<line class="cxhair" x1="${X(Stats.hover)}" y1="${P.t}" x2="${X(Stats.hover)}" y2="${P.t + ph}"/>`
      + G.players.map((p, i) => {
        const a = hs.p[i] && hs.p[i][metric];
        if (!a || Stats.hover >= a.length) return '';
        return `<circle cx="${X(Stats.hover)}" cy="${Y(a[Stats.hover])}" r="3.2" fill="${p.color}"`
             + ` stroke="#1a140d" stroke-width="1"/>`;
      }).join('')
    : '';

  return frame(g + lines + hover
    + `<rect x="${P.l}" y="${P.t}" width="${pw}" height="${ph}" fill="none" class="cframe"/>`);
}

// The chart lives in a wrapper so the mouse handler can be bound once and the
// SVG replaced underneath it as the match goes on.
function statsRenderChart(wrapId, metric, height) {
  const wrap = el(wrapId);
  if (!wrap) return;
  const w = Math.max(320, wrap.clientWidth || 640);
  wrap._w = w;
  wrap._h = height;
  wrap.innerHTML = statsChartSvg(metric, w, height);
  wrap.dataset.metric = metric;
  if (wrap._bound) return;
  wrap._bound = true;
  const redraw = () => statsRenderChart(wrapId, wrap.dataset.metric || metric, wrap._h || height);
  wrap.addEventListener('mousemove', (ev) => {
    const hs = G.history;
    if (!hs || hs.t.length < 2) return;
    const r = wrap.getBoundingClientRect();
    // the viewBox is stretched to the box width, so map through the ratio
    const sx = ((ev.clientX - r.left) / r.width) * (wrap._w || r.width);
    const pw = (wrap._w || r.width) - CHART_PAD.l - CHART_PAD.r;
    const f = (sx - CHART_PAD.l) / Math.max(1, pw);
    const i = Math.round(U.clamp(f, 0, 1) * (hs.t.length - 1));
    if (i !== Stats.hover) { Stats.hover = i; redraw(); }
    showTooltip(statsHoverTip(wrap.dataset.metric || metric, i), ev);
  });
  wrap.addEventListener('mouseleave', () => {
    hideTooltip();
    if (Stats.hover !== -1) { Stats.hover = -1; redraw(); }
  });
}

function statsHoverTip(metric, i) {
  const hs = G.history;
  const m = HISTORY_METRICS.find((x) => x.key === metric) || HISTORY_METRICS[0];
  const rows = G.players.map((p, k) => ({ p, v: (hs.p[k] && hs.p[k][metric][i]) || 0 }))
    .sort((a, b) => b.v - a.v)
    .map(({ p, v }) =>
      `<span style="color:${p.color}">■</span> ${uiEscape(p.name)}: <b>${statsFmt(v)}</b>`)
    .join('<br>');
  return `<b>${m.name} · ${statsClock(hs.t[i])}</b><br>${rows}`;
}

// ---------------------------------------------------------------------------
// Legend and summary table
// ---------------------------------------------------------------------------
function statsLegendHtml(metric) {
  const rows = G.players.map((p, i) => ({ p, i, v: historyLatest(i, metric) }))
    .sort((a, b) => b.v - a.v);
  return rows.map(({ p, v }) =>
    `<div class="lrow${p.defeated ? ' out' : ''}${p.id === G.humanId ? ' me' : ''}">`
    + `<span class="dot" style="background:${p.color}"></span>`
    + `<span class="lname">${uiEscape(p.name)}</span>`
    + `<span class="lval">${statsFmt(v)}</span>`
    + `<span class="ltag">${p.defeated ? 'besiegt' : AGES[p.age].name}</span></div>`).join('');
}

// Every good that comes out of the ground, in the order the node table lists
// them. Derived rather than hard-coded: the raw goods have changed twice and a
// fixed list of four quietly showed zeroes for the ones that were renamed.
const RAW_RES = (() => {
  const out = [];
  for (const k in RESOURCE_NODES) {
    const r = RESOURCE_NODES[k].res;
    if (!out.includes(r)) out.push(r);
  }
  return out;
})();

function gatheredTotal(p) {
  let sum = 0;
  for (const r in p.stats.gathered) sum += p.stats.gathered[r] || 0;
  return sum;
}

// The numbers that do not fit a curve: totals at the moment of asking.
function statsSummaryHtml() {
  const cols = G.players.map((p) =>
    `<th style="color:${p.color}">${uiEscape(p.name)}${p.defeated ? ' †' : ''}</th>`).join('');
  const row = (label, fn) =>
    `<tr><td>${label}</td>${G.players.map((p) => `<td>${fn(p)}</td>`).join('')}</tr>`;
  const got = (p, r) => Math.floor(p.stats.gathered[r] || 0);

  // Only the goods somebody actually brought in, richest first -- eighteen
  // rows of zeroes would bury the four that matter.
  const resRows = RAW_RES
    .map((r) => ({ r, tot: G.players.reduce((s, p) => s + got(p, r), 0) }))
    .filter((x) => x.tot >= 1)
    .sort((a, b) => b.tot - a.tot)
    .slice(0, 8)
    .map(({ r }) => row(resName(r), (p) => got(p, r)))
    .join('');

  return `<table class="stats">
      <tr><th></th>${cols}</tr>
      ${row('Punkte', (p) => playerScore(p))}
      ${row('Zeitalter', (p) => AGES[p.age].name)}
      ${row('Bevölkerung', (p) => `${p.pop}/${p.popCap}`)}
      ${row('Gesammelt gesamt', (p) => Math.floor(gatheredTotal(p)))}
      ${resRows}
      ${row('Einheiten getötet', (p) => p.stats.killed)}
      ${row('Einheiten verloren', (p) => p.stats.lost)}
      ${row('Gebäude errichtet', (p) => p.stats.built)}
      <tr><td>Spielzeit</td><td colspan="${G.players.length}">${statsClock(Math.floor(G.time))}</td></tr>
    </table>`;
}

// ---------------------------------------------------------------------------
// The panel
// ---------------------------------------------------------------------------
function statsTabsHtml() {
  return HISTORY_METRICS.map((m) =>
    `<button class="tab${m.key === Stats.metric ? ' sel' : ''}" data-m="${m.key}"`
    + ` title="${uiEscape(m.desc)}">${m.name}</button>`).join('');
}

function statsRefresh() {
  if (!Stats.open) return;
  const m = HISTORY_METRICS.find((x) => x.key === Stats.metric) || HISTORY_METRICS[0];
  el('statsTabs').innerHTML = statsTabsHtml();
  el('statsHint').textContent = m.desc;
  statsRenderChart('statsChart', Stats.metric, 260);
  el('statsLegend').innerHTML = statsLegendHtml(Stats.metric);
  el('statsTable').innerHTML = statsSummaryHtml();
}

function openStatsPanel() {
  closeGameMenu();
  Stats.open = true;
  Stats.hover = -1;
  el('statsModal').style.display = 'flex';
  statsRefresh();
}

function closeStatsPanel() {
  Stats.open = false;
  hideTooltip();
  el('statsModal').style.display = 'none';
}

function toggleStatsPanel() {
  if (Stats.open) closeStatsPanel(); else openStatsPanel();
}

// Live while it is open: the chart is the one panel whose point is watching a
// number move, so it may not wait for the next selection change.
function statsFrame(dt) {
  if (!Stats.open) return;
  Stats.timer -= dt;
  if (Stats.timer > 0) return;
  Stats.timer = 1;
  statsRefresh();
}

function bindStats() {
  el('statsTabs').addEventListener('click', (e) => {
    const t = e.target.closest('button[data-m]');
    if (!t) return;
    Stats.metric = t.dataset.m;
    statsRefresh();
  });
  el('statsCloseBtn').onclick = closeStatsPanel;
  el('endStatsBtn').onclick = openStatsPanel;
  // The end screen's own chart is static, but it wants the same crosshair.
  statsRenderChart('endChart', 'score', 220);
  el('statsModal').addEventListener('mousedown', (e) => {
    if (e.target === el('statsModal')) closeStatsPanel();
  });
}
