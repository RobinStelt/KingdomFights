// ---------------------------------------------------------------------------
// ui_gamemenu.js - the in-game menu popup.
//
// Pause, speed, savegames, help and resigning used to sit in the resource bar,
// where they competed for space with the goods the player actually steers by
// and grew by one button per feature. They live behind a single "Menü" button
// now (Esc), which also gives resigning the confirmation step it always
// needed.
// ---------------------------------------------------------------------------
'use strict';

const GameMenu = { open: false, confirmResign: false };

function gameMenuOpen() { return GameMenu.open; }

function openGameMenu() {
  if (!G.world) { openMenu(); return; }      // no match yet: the start screen
  GameMenu.open = true;
  GameMenu.confirmResign = false;
  el('gameMenuModal').style.display = 'flex';
  refreshGameMenu();
}

function closeGameMenu() {
  GameMenu.open = false;
  el('gameMenuModal').style.display = 'none';
}

function toggleGameMenu() {
  if (GameMenu.open) closeGameMenu(); else openGameMenu();
}

// Labels that carry state (pause, speed) and the two entries that only make
// sense in one of the two modes.
function refreshGameMenu() {
  const net = Net.mode === 'net';
  el('btn-pause').textContent = G.paused ? 'Weiter' : 'Pause';
  el('btn-speed').textContent = `Tempo ${G.speed}x`;
  el('btn-pause').disabled = net;
  el('btn-speed').disabled = net;
  el('btn-save').disabled = net;
  el('btn-resign').textContent = GameMenu.confirmResign ? 'Wirklich aufgeben?' : 'Aufgeben';
  el('btn-resign').classList.toggle('danger', GameMenu.confirmResign);
  el('gameMenuHint').textContent = net
    ? 'Online laufen Pause, Tempo und Speichern für alle gemeinsam — sie sind hier gesperrt.'
    : 'Die Partie läuft weiter, solange dieses Fenster offen ist.';
}

function resignMatch() {
  if (G.gameOver) return;
  netResign();               // works in both modes: a command through the queue
  closeGameMenu();
}

function bindGameMenu() {
  el('btn-menu').onclick = toggleGameMenu;
  el('gameMenuClose').onclick = closeGameMenu;
  el('gameMenuModal').addEventListener('mousedown', (e) => {
    if (e.target === el('gameMenuModal')) closeGameMenu();
  });

  el('btn-pause').onclick = () => {
    if (Net.mode === 'net') { G.toast('Online kann nicht pausiert werden', true); return; }
    G.paused = !G.paused;
    refreshGameMenu();
  };
  el('btn-speed').onclick = () => {
    if (Net.mode === 'net') { G.toast('Das Tempo ist online für alle gleich', true); return; }
    G.speed = G.speed >= 3 ? 1 : G.speed + 1;
    refreshGameMenu();
  };
  el('btn-save').onclick = () => { closeGameMenu(); openSaveDialog(); };
  el('btn-stats').onclick = toggleStatsPanel;
  el('gmStats').onclick = openStatsPanel;
  el('btn-help').onclick = () => {
    closeGameMenu();
    showPane(Menu.mode === 'load' ? 'single' : Menu.mode);
    openMenu();
  };
  // Two clicks, because there is no undo -- the first arms it, the second does
  // it, and closing the menu disarms it again.
  el('btn-resign').onclick = () => {
    if (!GameMenu.confirmResign) { GameMenu.confirmResign = true; refreshGameMenu(); return; }
    resignMatch();
  };
}
