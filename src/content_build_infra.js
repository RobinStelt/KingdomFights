// ---------------------------------------------------------------------------
// content_build_infra.js - infrastructure: town centre, storage, roads,
// market and the other civic buildings.
// ---------------------------------------------------------------------------
'use strict';

b('towncenter', 'infra', 0, [4, 4], 2400, 100, { wood: 275, stone: 100 }, {
  name: 'Stadtzentrum', short: 'Stadtz.', icon: 'T', los: 9, armor: 3,
  pop: 8, popClass: 'nomads', storage: 16,
  trains: ['villager'], garrison: 15, atk: 5, range: 6, rate: 2.0,
  needsGarrisonToShoot: true,
  desc: 'Herz der Siedlung: bildet Dorfbewohner aus, nimmt alle Waren an und versorgt die Umgebung.',
});
b('storehouse', 'infra', 0, [3, 3], 800, 30, { wood: 100 }, {
  name: 'Lagerhaus', short: 'Lager', icon: 'L', storage: 11,
  desc: 'Nimmt Waren an und versorgt Betriebe im Umkreis. Ohne Anbindung steht jeder Betrieb still.',
});
b('road', 'infra', 0, [1, 1], 60, 2, { wood: 4 }, {
  name: 'Straße', short: 'Straße', icon: '=', roadTool: 1, roadSpeed: 0.45,
  los: 0, desc: 'Einheiten laufen schneller und Lagerhäuser reichen weiter.',
});
b('pavedroad', 'infra', 4, [1, 1], 120, 3, { stone: 6 }, {
  name: 'Pflasterstraße', short: 'Pflaster', icon: '#', roadTool: 2, roadSpeed: 0.85,
  los: 0, needs: ['quarry'],
  desc: 'Doppelt so schnell wie ein Feldweg und reicht weiter in die Umgebung.',
});
b('market', 'infra', 1, [4, 4], 1400, 60, { planks: 60, bricks: 40 }, {
  name: 'Marktplatz', short: 'Markt', icon: 'M', storage: 16, taxBonus: 0.25,
  needs: ['storehouse'],
  desc: 'Großes Versorgungszentrum. Erhöht zusätzlich die Steuereinnahmen im Umkreis.',
});
b('granary', 'infra', 2, [3, 3], 900, 40, { planks: 40, clay: 30 }, {
  name: 'Kornspeicher', short: 'Speicher', icon: 'G', storage: 9,
  desc: 'Lager mit Schwerpunkt auf Nahrung. Schützt Vorräte vor dem Verderben.',
});
b('well', 'infra', 1, [1, 1], 300, 15, { stone: 25 }, {
  name: 'Brunnen', short: 'Brunnen', icon: 'o', happiness: 4, radius: 8,
  desc: 'Frisches Wasser hebt die Zufriedenheit der Bewohner im Umkreis.',
});
b('tavern', 'infra', 4, [3, 3], 800, 40, { planks: 60, bricks: 40 }, {
  name: 'Gasthaus', short: 'Gasthaus', icon: 'B', happiness: 8, radius: 12,
  inputs: { beer: 2 }, outputs: { coins: 12 }, cycle: 12, workers: 3,
  needs: ['brewery'],
  desc: 'Schenkt Bier aus und bringt Münzen. Zufriedene Bürger zahlen mehr Steuern.',
});
b('bathhouse', 'infra', 5, [3, 3], 900, 45, { planks: 60, bricks: 60, glass: 20 }, {
  name: 'Badehaus', short: 'Bad', icon: 'W', happiness: 10, radius: 12,
  workers: 3, needs: ['well'],
  desc: 'Hygiene und Wohlbefinden. Deutlicher Zufriedenheitsschub.',
});
b('hospital', 'infra', 5, [3, 3], 1000, 55, { planks: 80, bricks: 60 }, {
  name: 'Hospital', short: 'Hospital', icon: 'H', happiness: 6, radius: 14,
  inputs: { medicine: 1 }, cycle: 15, workers: 4, needs: ['apothecary'],
  desc: 'Versorgt die Umgebung mit Medizin und hält die Bevölkerung gesund.',
});
b('firestation', 'infra', 4, [2, 2], 700, 30, { planks: 40, stone: 30 }, {
  name: 'Feuerwache', short: 'Feuer', icon: 'F', radius: 14, workers: 2,
  desc: 'Schützt Gebäude im Umkreis vor Brandschaden.',
});
b('courthouse', 'infra', 6, [3, 3], 1200, 60, { planks: 90, bricks: 80, glass: 30 }, {
  name: 'Gericht', short: 'Gericht', icon: 'J', taxBonus: 0.35, radius: 16, workers: 4,
  needs: ['market'],
  desc: 'Ordnung schafft Vertrauen — und deutlich höhere Steuereinnahmen.',
});
b('guildhall', 'infra', 5, [3, 3], 1100, 55, { planks: 80, bricks: 60 }, {
  name: 'Gildehaus', short: 'Gilde', icon: 'Z', workers: 3, prodBonus: 0.15, radius: 16,
  needs: ['market'],
  desc: 'Handwerksbetriebe im Umkreis arbeiten 15 % schneller.',
});
b('bridge', 'infra', 3, [1, 1], 200, 8, { planks: 10, stone: 6 }, {
  name: 'Brücke', short: 'Brücke', icon: '=', roadTool: 3, roadSpeed: 0.35,
  overWater: true, los: 0, needs: ['sawmill'],
  desc: 'Überquert Wasser. Kann nur auf Wasserfeldern gebaut werden.',
});
