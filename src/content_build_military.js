// ---------------------------------------------------------------------------
// content_build_military.js - military: outposts, barracks and other troop
// producers, walls, and the castle line.
// ---------------------------------------------------------------------------
'use strict';

b('outpost', 'military', 1, [2, 2], 600, 25, { wood: 60 }, {
  name: 'Außenposten', short: 'Posten', icon: '^', los: 12, atk: 3, range: 6, rate: 2.5,
  ranged: true, garrison: 2,
  desc: 'Billiger Wachposten mit weiter Sicht.',
});
b('palisade', 'military', 1, [1, 1], 250, 4, { wood: 5 }, {
  name: 'Palisade', short: 'Palisade', icon: '|', wall: true, los: 2,
  desc: 'Einfacher Holzzaun. Hält Plünderer auf.',
});
b('barracks', 'military', 2, [3, 3], 1200, 50, { planks: 60, wood: 60 }, {
  name: 'Kaserne', short: 'Kaserne', icon: 'B', workers: 2,
  trains: ['militia', 'spearman', 'pikeman', 'longsword'],
  desc: 'Bildet Infanterie aus.',
});
b('watchtower', 'military', 2, [2, 2], 1020, 60, { wood: 50, stone: 100 }, {
  name: 'Wachturm', short: 'Turm', icon: '^', atk: 5, range: 8, rate: 2.0,
  ranged: true, garrison: 5, los: 10, armor: 1,
  desc: 'Beschießt Feinde im Umkreis. Besatzung erhöht die Feuerkraft.',
});
b('stonewall', 'military', 3, [1, 1], 900, 8, { stone: 12 }, {
  name: 'Steinmauer', short: 'Mauer', icon: '|', wall: true, los: 2, armor: 6, parmor: 10,
  needs: ['quarry'],
  desc: 'Feste Mauer. Nur Belagerungsgerät kommt schnell hindurch.',
});
b('gate', 'military', 3, [2, 2], 1100, 20, { stone: 40, planks: 20 }, {
  name: 'Tor', short: 'Tor', icon: 'n', walkable: true, los: 4, armor: 6, parmor: 10,
  needs: ['stonewall'],
  desc: 'Lässt eigene Einheiten durch die Mauer.',
});
// Vier Kacheln statt drei: der Schiessplatz ist kein Werkstattgebaeude, sondern
// eine Schiessbahn -- Schuetzenstand am einen Ende, Schiesshuegel am anderen.
// Auf 3x3 ragten die Huegel ueber die Grundflaeche hinaus und der Bogenschuetze
// hatte keinen Platz zwischen Standlinie und Ziel.
b('archery', 'military', 3, [4, 4], 1200, 50, { planks: 70, wood: 50 }, {
  name: 'Schießplatz', short: 'Schießpl.', icon: 'A', workers: 2,
  trains: ['archer', 'skirmisher', 'crossbow'],
  desc: 'Bildet Bogenschützen aus.',
});
b('stable', 'military', 3, [3, 3], 1200, 50, { planks: 70, wood: 50 }, {
  name: 'Stall', short: 'Stall', icon: 'S', workers: 2,
  trains: ['scout', 'knight', 'cavalier'],
  desc: 'Bildet Kavallerie aus.',
});
b('blacksmith', 'military', 3, [3, 3], 1200, 45, { planks: 60, bricks: 30 }, {
  name: 'Schmiede', short: 'Schmiede', icon: 'Y', workers: 2,
  techs: ['forging', 'scaleMail', 'fletching', 'paddedArmor', 'ironCasting', 'chainMail'],
  desc: 'Erforscht Waffen- und Rüstungsverbesserungen.',
});
b('barbican', 'military', 4, [3, 3], 1600, 70, { stone: 180, planks: 40 }, {
  name: 'Barbakane', short: 'Barbak.', icon: '^', atk: 8, range: 9, rate: 1.8,
  ranged: true, garrison: 8, los: 12, armor: 4,
  needs: ['watchtower'],
  desc: 'Schwerer Torturm mit hoher Reichweite.',
});
b('siegeworkshop', 'military', 5, [4, 4], 1500, 55, { planks: 100, iron: 40, rope: 20 }, {
  name: 'Belagerungswerkstatt', short: 'Belager.', icon: 'R', workers: 3,
  trains: ['ram', 'mangonel', 'trebuchet'], needs: ['ropery'],
  desc: 'Baut Belagerungsgerät. Braucht Seile.',
});
b('castle', 'military', 5, [4, 4], 4800, 130, { stone: 500, planks: 100 }, {
  name: 'Burg', short: 'Burg', icon: 'C', atk: 11, range: 9, rate: 2.0,
  ranged: true, garrison: 20, los: 13, armor: 8, parmor: 11,
  trains: ['pikeman', 'knight', 'crossbow'],
  desc: 'Mächtige Festung. Schießt weit und bildet Eliteeinheiten aus.',
});
b('cannontower', 'military', 6, [3, 3], 2200, 90, { stone: 250, iron: 100 }, {
  name: 'Kanonenturm', short: 'Kanone', icon: '*', atk: 24, range: 11, rate: 4.0,
  ranged: true, splash: 1.0, garrison: 6, los: 14, armor: 6,
  needs: ['ironsmelter', 'castle'],
  desc: 'Schwerer Geschützturm mit Flächenschaden.',
});
b('fortress', 'military', 6, [5, 5], 7000, 200, { stone: 800, iron: 250, armor: 60 }, {
  name: 'Festung', short: 'Festung', icon: 'F', atk: 18, range: 11, rate: 1.8,
  ranged: true, garrison: 30, los: 16, armor: 12, parmor: 14,
  trains: ['knight', 'cavalier', 'crossbow'], needs: ['castle'],
  desc: 'Das stärkste Bauwerk des Spiels. Voraussetzung für die Imperialzeit.',
});

if (typeof module !== 'undefined') module.exports = { BUILDINGS, CATEGORIES };
