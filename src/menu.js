// ---------------------------------------------------------------------------
// menu.js - start screen, online lobby, network status indicator
// ---------------------------------------------------------------------------
'use strict';

const Menu = { mode: 'single', inLobby: false };

function menuEl(id) { return document.getElementById(id); }

function showPane(name) {
  for (const p of ['single', 'host', 'join', 'load', 'lobby']) {
    menuEl('pane-' + p).hidden = p !== name;
  }
  menuEl('modeTabs').hidden = name === 'lobby';
  if (name === 'load') renderSaveList(menuEl('menuSaveList'), false);
  menuError('');
}

function menuError(msg) { menuEl('menuError').textContent = msg || ''; }

function openMenu() { menuEl('startModal').style.display = 'flex'; }
function closeMenu() { menuEl('startModal').style.display = 'none'; }

// radio-style option rows -------------------------------------------------
function optionRow(rowId) {
  const row = menuEl(rowId);
  row.addEventListener('click', (e) => {
    const t = e.target.closest('.opt');
    if (!t) return;
    row.querySelectorAll('.opt').forEach((o) => o.classList.remove('sel'));
    t.classList.add('sel');
  });
  return () => row.querySelector('.opt.sel').dataset.v;
}

// ---------------------------------------------------------------------------
function renderLobby(msg) {
  const list = menuEl('lobbyPlayers');
  list.innerHTML = '';
  const players = (msg && msg.players) || Net.players || [];
  players.forEach((p, i) => {
    const d = document.createElement('div');
    d.className = 'prow';
    d.innerHTML =
      `<span class="dot" style="background:${PLAYER_COLORS[i % PLAYER_COLORS.length]}"></span>` +
      `<span>${escapeHtml(p.name)}</span>` +
      `<span class="tag">${p.ai ? 'Bot · ' + p.ai : p.slot === Net.slot ? 'du' : 'bereit'}</span>`;
    list.appendChild(d);
  });
  menuEl('lobbyCode').textContent = Net.code || '—';
  menuEl('lobbyStartBtn').hidden = !Net.isHost;
  const humans = players.filter((p) => !p.ai).length;
  const expected = (msg && msg.slots) || humans;
  menuEl('lobbyHint').textContent = Net.isHost
    ? (humans < expected ? `Warte auf ${expected - humans} weitere(n) Spieler …` : 'Alle da — du kannst starten.')
    : 'Warte darauf, dass der Host die Partie startet …';
}

// ---------------------------------------------------------------------------
// The savegame slots, shown both in the start menu (load only) and in the
// in-game dialog (`withSave`, where overwriting a slot makes sense).
// ---------------------------------------------------------------------------
function renderSaveList(list, withSave) {
  if (!list) return;
  list.innerHTML = '';
  for (const entry of listSaves()) {
    const row = document.createElement('div');
    row.className = 'srow' + (entry.save ? '' : ' empty');
    const save = entry.save;
    const info = save
      ? `${saveDateLabel(save)} · ${saveTimeLabel(save)} · ${save.meta.players.map((p) => escapeHtml(p.name)).join(' vs ')}`
      : 'leer';
    const btn = (id, text) => `<button class="tbtn" data-act="${id}" data-slot="${entry.slot}">${text}</button>`;
    row.innerHTML =
      `<span><span class="sname">${escapeHtml(entry.name)}</span><br><span class="sinfo">${info}</span></span>` +
      `<span class="sbtns">${withSave ? btn('save', 'Speichern') : ''}` +
      `${save ? btn('load', 'Laden') + btn('del', '✕') : ''}</span>`;
    list.appendChild(row);
  }
  if (list._bound) return;
  list._bound = true;
  list.addEventListener('click', (e) => {
    const t = e.target.closest('button[data-act]');
    if (!t) return;
    const slot = t.dataset.slot;
    if (t.dataset.act === 'save') { if (writeSave(slot, '')) renderSaveList(list, withSave); }
    else if (t.dataset.act === 'load') { if (loadSave(slot)) closeSaveDialog(); }
    else if (t.dataset.act === 'del') { deleteSave(slot); renderSaveList(list, withSave); }
  });
}

function openSaveDialog() {
  renderSaveList(menuEl('gameSaveList'), true);
  menuEl('saveModal').style.display = 'flex';
}
function closeSaveDialog() { menuEl('saveModal').style.display = 'none'; }

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// ---------------------------------------------------------------------------
function bindMenu() {
  const getDiff = optionRow('diffRow');
  const getBots = optionRow('botRow');
  const getSize = optionRow('sizeRow');
  const getSlots = optionRow('slotRow');
  const getHostAi = optionRow('hostAiRow');
  const getHostSize = optionRow('hostSizeRow');

  // remember the player's name between sessions
  const savedName = (() => { try { return localStorage.getItem('aok.name') || ''; } catch (e) { return ''; } })();
  menuEl('hostName').value = savedName;
  menuEl('joinName').value = savedName;
  const rememberName = (n) => { try { localStorage.setItem('aok.name', n); } catch (e) {} };

  menuEl('modeTabs').addEventListener('click', (e) => {
    const t = e.target.closest('.tab');
    if (!t) return;
    menuEl('modeTabs').querySelectorAll('.tab').forEach((o) => o.classList.remove('sel'));
    t.classList.add('sel');
    Menu.mode = t.dataset.mode;
    showPane(Menu.mode);
  });

  // ---- singleplayer ----
  menuEl('startBtn').onclick = () => {
    const bots = parseInt(getBots(), 10);
    const diff = getDiff();
    const players = [{ name: 'Du', ai: null }];
    const botNames = ['Gegner', 'Rivale', 'Widersacher'];
    for (let i = 0; i < bots; i++) players.push({ name: botNames[i] || `Bot ${i + 1}`, ai: diff });
    netLocal(0);
    closeMenu();
    menuEl('endModal').style.display = 'none';
    menuEl('btn-resign').hidden = true;
    startGame({ size: parseInt(getSize(), 10), players, mySlot: 0 });
  };

  // ---- host ----
  menuEl('hostBtn').onclick = async () => {
    const name = (menuEl('hostName').value || 'Spieler').trim().slice(0, 16);
    rememberName(name);
    menuError('Verbinde …');
    try {
      await netHost({
        name, size: parseInt(getHostSize(), 10),
        slots: parseInt(getSlots(), 10), ai: getHostAi() || null,
      });
      Menu.inLobby = true;
      showPane('lobby');
    } catch (e) {
      menuError('Server nicht erreichbar: ' + e.message + '. Läuft "npm start"?');
    }
  };

  // ---- join ----
  menuEl('joinBtn').onclick = async () => {
    const name = (menuEl('joinName').value || 'Spieler').trim().slice(0, 16);
    const code = menuEl('joinCode').value.trim();
    if (code.length < 4) { menuError('Bitte den fünfstelligen Beitrittscode eingeben.'); return; }
    rememberName(name);
    menuError('Verbinde …');
    try {
      await netJoin(code, name);
    } catch (e) {
      menuError('Server nicht erreichbar: ' + e.message);
    }
  };
  menuEl('joinCode').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') menuEl('joinBtn').click();
  });

  // ---- lobby ----
  menuEl('lobbyStartBtn').onclick = () => { menuError(''); netStartMatch(); };
  menuEl('lobbyLeaveBtn').onclick = () => {
    netLeave();
    Menu.inLobby = false;
    showPane(Menu.mode === 'lobby' ? 'single' : Menu.mode);
  };

  // ---- network callbacks ----
  Net.onLobby = (msg) => { Menu.inLobby = true; showPane('lobby'); renderLobby(msg); };
  Net.onError = (msg) => { menuError(msg); if (!G.running) showPane(Menu.mode); };
  Net.onStart = (msg) => {
    Menu.inLobby = false;
    closeMenu();
    menuEl('endModal').style.display = 'none';
    menuEl('btn-resign').hidden = false;
    startGame({ seed: msg.seed, size: msg.size, players: msg.players, mySlot: msg.you });
  };

  // ---- in-game buttons ----
  menuEl('againBtn').onclick = () => {
    menuEl('endModal').style.display = 'none';
    showPane(Menu.mode === 'lobby' ? 'single' : Menu.mode);
    openMenu();
  };
  menuEl('btn-idle').onclick = findIdleVillager;
  menuEl('btn-store').onclick = toggleStorePanel;
  menuEl('btn-tree').onclick = toggleTreePanel;
  menuEl('storeClose').onclick = () => { menuEl('storePanel').hidden = true; };
  menuEl('treeClose').onclick = () => { menuEl('treePanel').hidden = true; };
  menuEl('btn-pause').onclick = () => {
    if (Net.mode === 'net') { G.toast('Online kann nicht pausiert werden', true); return; }
    G.paused = !G.paused;
    menuEl('btn-pause').textContent = G.paused ? 'Weiter' : 'Pause';
  };
  menuEl('btn-speed').onclick = () => {
    if (Net.mode === 'net') { G.toast('Das Tempo ist online für alle gleich', true); return; }
    G.speed = G.speed >= 3 ? 1 : G.speed + 1;
    menuEl('btn-speed').textContent = `Tempo ${G.speed}x`;
  };
  menuEl('btn-resign').onclick = () => {
    if (Net.mode !== 'net') return;
    netResign();
    menuEl('btn-resign').hidden = true;
  };
  menuEl('btn-help').onclick = () => { showPane(Menu.mode === 'load' ? 'single' : Menu.mode); openMenu(); };

  // ---- savegames ----
  menuEl('btn-save').onclick = openSaveDialog;
  menuEl('saveCloseBtn').onclick = closeSaveDialog;
  menuEl('saveExportBtn').onclick = downloadSave;
  const fileInput = menuEl('saveFile');
  const pickFile = () => { fileInput.value = ''; fileInput.click(); };
  menuEl('saveImportBtn').onclick = pickFile;
  menuEl('menuImportBtn').onclick = pickFile;
  fileInput.addEventListener('change', () => {
    const f = fileInput.files && fileInput.files[0];
    if (f) { uploadSave(f); closeSaveDialog(); }
  });

  showPane('single');
}

// ---------------------------------------------------------------------------
// Network status line in the top bar. In singleplayer it stays empty.
// ---------------------------------------------------------------------------
function updateNetStatus() {
  const el = menuEl('netstatus');
  if (!el) return;
  if (Net.mode !== 'net') { el.textContent = ''; el.className = ''; return; }
  if (Net.desynced) {
    el.textContent = '⚠ Desync';
    el.className = 'bad';
  } else if (!Net.connected) {
    el.textContent = '⚠ getrennt';
    el.className = 'bad';
  } else if (Net.waiting) {
    el.textContent = '⌛ warte auf Mitspieler';
    el.className = 'warn';
  } else {
    el.textContent = `● online · ${Net.players.filter((p) => !p.ai).length} Spieler`;
    el.className = '';
  }
}
