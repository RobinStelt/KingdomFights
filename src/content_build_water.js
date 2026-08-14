// ---------------------------------------------------------------------------
// content_build_water.js - harbour and sea: piers, shipyards and the
// lighthouse.
// ---------------------------------------------------------------------------
'use strict';

b('pier', 'water', 2, [2, 2], 500, 25, { wood: 60 }, {
  name: 'Anlegestelle', short: 'Anleger', icon: '_', site: 'coast', storage: 7,
  desc: 'Kleiner Anleger. Nimmt Waren an und erlaubt Fischerboote.',
});
b('fishingharbor', 'water', 3, [3, 3], 700, 40, { planks: 50, rope: 10 }, {
  name: 'Fischereihafen', short: 'Fischhafen', icon: 'F', workers: 3, site: 'coast',
  outputs: { fish: 5 }, cycle: 10, needs: ['pier'],
  desc: 'Deutlich ergiebiger als die Fischerhütte, braucht aber Seile.',
});
b('harbor', 'water', 4, [4, 4], 1600, 70, { planks: 120, bricks: 80, rope: 20 }, {
  name: 'Hafen', short: 'Hafen', icon: '⚓', site: 'coast', storage: 14, workers: 4,
  trains: ['fishingboat', 'transport', 'tradeship'],
  desc: 'Großer Hafen: Lagerhaus am Wasser und Bauplatz für Handelsschiffe.',
});
b('shipyard', 'water', 5, [4, 4], 1800, 80, { planks: 150, bricks: 100, tools: 30 }, {
  name: 'Werft', short: 'Werft', icon: 'S', site: 'coast', workers: 5,
  trains: ['cog', 'galley'], needs: ['harbor', 'sailmaker'],
  desc: 'Baut seetüchtige Schiffe. Braucht Segel aus der Segelmacherei.',
});
b('navalyard', 'water', 7, [4, 4], 2200, 100, { planks: 200, bricks: 150, iron: 80 }, {
  name: 'Marinewerft', short: 'Marine', icon: 'N', site: 'coast', workers: 6,
  trains: ['frigate', 'warGalley'], needs: ['shipyard'],
  desc: 'Baut Kriegsschiffe für die Beherrschung der See.',
});
b('lighthouse', 'water', 5, [2, 2], 900, 50, { stone: 120, glass: 15 }, {
  name: 'Leuchtturm', short: 'Leuchtt.', icon: '!', site: 'coast', los: 18,
  desc: 'Weite Sicht über das Wasser. Schiffe in der Nähe fahren schneller.',
});
b('tradingpost', 'water', 5, [3, 3], 1200, 60, { planks: 90, bricks: 70 }, {
  name: 'Kontor', short: 'Kontor', icon: 'C', site: 'coast', storage: 12,
  inputs: { coins: 40 }, outputs: { spices: 2 }, cycle: 18, workers: 3, needs: ['harbor'],
  desc: 'Handelt Münzen gegen Gewürze, die es sonst nirgends gibt.',
});
