// ---------------------------------------------------------------------------
// content_build_raw.js - raw materials: lumberyards, quarries, pits and
// mines that work a resource node automatically.
// ---------------------------------------------------------------------------
'use strict';

b('lumberjack', 'raw', 0, [2, 2], 500, 25, { wood: 50 }, {
  name: 'Holzfällerhütte', short: 'Holzfäl.', icon: 'W', workers: 2,
  outputs: { wood: 4 }, cycle: 9, site: 'node:tree', siteRadius: 9,
  dropoff: ['wood'],
  desc: 'Schlägt Holz im Umkreis. Dorfbewohner können hier auch abliefern.',
});
b('sawmill', 'raw', 1, [3, 3], 700, 35, { wood: 100 }, {
  name: 'Sägewerk', short: 'Sägewerk', icon: 'S', workers: 2,
  inputs: { wood: 4 }, outputs: { planks: 3 }, cycle: 9, needs: ['lumberjack'],
  desc: 'Sägt Stämme zu Brettern — der wichtigste Baustoff ab der Bronzezeit.',
});
b('quarry', 'raw', 0, [3, 3], 700, 35, { wood: 80 }, {
  name: 'Steinbruch', short: 'Steinbr.', icon: 'Q', workers: 3,
  outputs: { stone: 3 }, cycle: 11, site: 'node:stone', siteRadius: 8,
  dropoff: ['stone'],
  desc: 'Bricht Stein aus einem Felsvorkommen im Umkreis.',
});
b('claypit', 'raw', 1, [3, 3], 600, 30, { wood: 70 }, {
  name: 'Lehmgrube', short: 'Lehm', icon: 'C', workers: 2,
  outputs: { clay: 3 }, cycle: 10, site: 'node:clay', siteRadius: 8,
  desc: 'Sticht Ton für Ziegel und Töpferei.',
});
b('sandpit', 'raw', 2, [3, 3], 600, 30, { planks: 30 }, {
  name: 'Sandgrube', short: 'Sand', icon: 'n', workers: 2,
  outputs: { sand: 3 }, cycle: 10, site: 'node:sand', siteRadius: 8,
  desc: 'Fördert Sand für die Glashütte.',
});
b('peatbog', 'raw', 1, [2, 2], 500, 25, { wood: 50 }, {
  name: 'Torfstich', short: 'Torf', icon: 't', workers: 2,
  outputs: { coal: 1 }, cycle: 12, site: 'fertile',
  desc: 'Notdürftiger Brennstoff, wenn keine Kohle in der Nähe liegt.',
});
b('charcoal', 'raw', 1, [2, 2], 500, 25, { wood: 60 }, {
  name: 'Köhlerei', short: 'Köhler', icon: 'k', workers: 2,
  inputs: { wood: 4 }, outputs: { charcoal: 3 }, cycle: 10, needs: ['lumberjack'],
  desc: 'Verkohlt Holz. Der frühe Brennstoff für Schmelzen und Brennöfen.',
});
b('coalmine', 'raw', 2, [3, 3], 800, 45, { planks: 50, wood: 40 }, {
  name: 'Kohlemine', short: 'Kohle', icon: 'K', workers: 4,
  outputs: { coal: 4 }, cycle: 11, site: 'node:coal', siteRadius: 6,
  desc: 'Fördert Steinkohle — heißer und ergiebiger als Holzkohle.',
});
b('ironmine', 'raw', 2, [3, 3], 800, 45, { planks: 60, wood: 40 }, {
  name: 'Eisenbergwerk', short: 'Eisenmine', icon: 'I', workers: 4,
  outputs: { ironore: 3 }, cycle: 12, site: 'node:ironore', siteRadius: 6,
  desc: 'Baut Eisenerz ab. Das Rückgrat jeder Rüstungsindustrie.',
});
b('coppermine', 'raw', 1, [3, 3], 750, 40, { wood: 90 }, {
  name: 'Kupferbergwerk', short: 'Kupfermine', icon: 'U', workers: 3,
  outputs: { copperore: 3 }, cycle: 12, site: 'node:copperore', siteRadius: 6,
  desc: 'Baut Kupfererz ab — das erste Metall deiner Siedlung.',
});
b('goldmine', 'raw', 3, [3, 3], 850, 50, { planks: 70, iron: 20 }, {
  name: 'Goldbergwerk', short: 'Goldmine', icon: 'D', workers: 4,
  outputs: { goldore: 2 }, cycle: 14, site: 'node:goldore', siteRadius: 6,
  dropoff: ['goldore'],
  desc: 'Fördert Golderz für Schmuck und Münzen.',
});
b('flaxfield', 'raw', 2, [3, 3], 450, 28, { planks: 30 }, {
  name: 'Flachsfeld', short: 'Flachs', icon: 'l', workers: 2, farmField: true,
  outputs: { flax: 3 }, cycle: 12, site: 'fertile',
  desc: 'Liefert Flachs für Seil und Papier.',
});
