// ---------------------------------------------------------------------------
// content_build_craft.js - craft: smelters, workshops and the chains that
// turn raw materials into planks, bricks, tools, weapons and finished goods.
// ---------------------------------------------------------------------------
'use strict';

b('pottery', 'craft', 1, [2, 2], 550, 28, { wood: 60, clay: 10 }, {
  name: 'Töpferei', short: 'Töpferei', icon: 'p', workers: 2,
  inputs: { clay: 3, charcoal: 1 }, outputs: { bricks: 2 }, cycle: 11, needs: ['claypit'],
  desc: 'Brennt einfache Ziegel und Gefäße. Vorstufe der Ziegelbrennerei.',
});
b('brickworks', 'craft', 2, [3, 3], 750, 40, { planks: 40, clay: 30 }, {
  name: 'Ziegelbrennerei', short: 'Ziegelei', icon: 'Z', workers: 3,
  inputs: { clay: 4, coal: 2 }, outputs: { bricks: 4 }, cycle: 10, needs: ['claypit'],
  desc: 'Brennt Ziegel im großen Ofen. Baustoff aller festen Gebäude.',
});
b('coppersmelter', 'craft', 1, [3, 3], 750, 40, { wood: 100 }, {
  name: 'Kupferschmelze', short: 'Kupfersch.', icon: 'u', workers: 3,
  inputs: { copperore: 3, charcoal: 2 }, outputs: { copper: 2 }, cycle: 12,
  needs: ['coppermine'],
  desc: 'Schmilzt Kupfererz zu Barren.',
});
b('ironsmelter', 'craft', 2, [3, 3], 850, 50, { planks: 60, bricks: 30 }, {
  name: 'Eisenschmelze', short: 'Eisensch.', icon: 'E', workers: 4,
  inputs: { ironore: 3, coal: 2 }, outputs: { iron: 2 }, cycle: 12, needs: ['ironmine'],
  desc: 'Verhüttet Eisenerz. Ohne sie gibt es kein Werkzeug und keine Waffen.',
});
b('goldsmelter', 'craft', 3, [3, 3], 850, 50, { planks: 60, bricks: 40 }, {
  name: 'Goldschmelze', short: 'Goldsch.', icon: 'd', workers: 3,
  inputs: { goldore: 2, coal: 2 }, outputs: { goldbar: 1 }, cycle: 14, needs: ['goldmine'],
  desc: 'Gießt Golderz zu Barren.',
});
b('glassworks', 'craft', 4, [3, 3], 800, 50, { planks: 70, bricks: 50 }, {
  name: 'Glashütte', short: 'Glas', icon: 'g', workers: 3,
  inputs: { sand: 3, coal: 2 }, outputs: { glass: 2 }, cycle: 13, needs: ['sandpit'],
  desc: 'Bläst Glas für Fenster, Apotheken und Instrumente.',
});
b('tannery', 'craft', 2, [3, 3], 700, 38, { planks: 40, clay: 20 }, {
  name: 'Gerberei', short: 'Gerberei', icon: 'y', workers: 2,
  inputs: { hides: 3 }, outputs: { leather: 2 }, cycle: 11,
  desc: 'Gerbt Häute zu Leder.',
});
b('weaver', 'craft', 3, [3, 3], 700, 40, { planks: 50, bricks: 20 }, {
  name: 'Weberei', short: 'Weberei', icon: 'e', workers: 3,
  inputs: { wool: 3 }, outputs: { cloth: 2 }, cycle: 11, needs: ['sheepfarm'],
  desc: 'Webt Wolle zu Stoff.',
});
b('tailor', 'craft', 3, [3, 3], 750, 42, { planks: 60, bricks: 30 }, {
  name: 'Schneiderei', short: 'Schneider', icon: 'T', workers: 3,
  inputs: { cloth: 2 }, outputs: { clothes: 2 }, cycle: 12, needs: ['weaver'],
  desc: 'Näht Kleidung — ein Grundbedürfnis der Bürger.',
});
b('ropery', 'craft', 3, [2, 2], 600, 32, { planks: 35 }, {
  name: 'Seilerei', short: 'Seilerei', icon: 'R', workers: 2,
  inputs: { flax: 3 }, outputs: { rope: 2 }, cycle: 11, needs: ['flaxfield'],
  desc: 'Dreht Seile für Schiffe und Belagerungsgerät.',
});
b('sailmaker', 'craft', 5, [3, 3], 750, 45, { planks: 60, bricks: 30 }, {
  name: 'Segelmacherei', short: 'Segel', icon: 'A', workers: 3,
  inputs: { cloth: 2, rope: 1 }, outputs: { sails: 1 }, cycle: 14, needs: ['ropery', 'weaver'],
  desc: 'Näht Segel. Jedes größere Schiff braucht sie.',
});
b('papermill', 'craft', 5, [3, 3], 750, 45, { planks: 60, bricks: 40 }, {
  name: 'Papiermühle', short: 'Papier', icon: 'P', workers: 3,
  inputs: { flax: 2, wood: 2 }, outputs: { paper: 2 }, cycle: 12, needs: ['flaxfield'],
  desc: 'Schöpft Papier aus Flachs und Holz.',
});
b('bookbinder', 'craft', 5, [3, 3], 800, 48, { planks: 70, bricks: 40 }, {
  name: 'Buchbinderei', short: 'Bücher', icon: 'K', workers: 3,
  inputs: { paper: 2, leather: 1 }, outputs: { books: 1 }, cycle: 14,
  needs: ['papermill', 'tannery'],
  desc: 'Bindet Bücher. Ohne sie stockt jede Forschung.',
});
b('toolmaker', 'craft', 2, [3, 3], 800, 45, { planks: 60, bricks: 30 }, {
  name: 'Werkzeugmacher', short: 'Werkzeug', icon: 'w', workers: 3,
  inputs: { iron: 2, planks: 1 }, outputs: { tools: 2 }, cycle: 11, needs: ['ironsmelter'],
  desc: 'Fertigt Werkzeug — viele spätere Betriebe verlangen es beim Bau.',
});
b('weaponsmith', 'craft', 4, [3, 3], 900, 50, { planks: 70, bricks: 50, tools: 10 }, {
  name: 'Waffenschmiede', short: 'Waffen', icon: 'X', workers: 4,
  inputs: { iron: 3, planks: 1 }, outputs: { weapons: 2 }, cycle: 13, needs: ['toolmaker'],
  desc: 'Schmiedet Waffen für die fortgeschrittenen Truppen.',
});
b('armorsmith', 'craft', 5, [3, 3], 950, 55, { planks: 80, bricks: 60, tools: 15 }, {
  name: 'Rüstungsschmiede', short: 'Rüstung', icon: 'Y', workers: 4,
  inputs: { iron: 3, leather: 1 }, outputs: { armor: 2 }, cycle: 14, needs: ['weaponsmith'],
  desc: 'Fertigt Rüstungen für schwere Einheiten.',
});
b('goldsmith', 'craft', 6, [3, 3], 900, 55, { planks: 80, bricks: 60, glass: 20 }, {
  name: 'Goldschmied', short: 'Goldschm.', icon: 'j', workers: 3,
  inputs: { goldbar: 1, glass: 1 }, outputs: { jewelry: 1 }, cycle: 16,
  needs: ['goldsmelter', 'glassworks'],
  desc: 'Fertigt Schmuck — das Statusgut der Patrizier.',
});
b('apothecary', 'craft', 4, [2, 2], 700, 40, { planks: 50, bricks: 30 }, {
  name: 'Apotheke', short: 'Apotheke', icon: 'a', workers: 2,
  inputs: { herbs: 3, glass: 1 }, outputs: { medicine: 2 }, cycle: 13, needs: ['herbgarden'],
  desc: 'Mischt Medizin aus Kräutern.',
});
b('mint', 'craft', 6, [3, 3], 1000, 60, { planks: 90, bricks: 80, tools: 20 }, {
  name: 'Münzprägerei', short: 'Münze', icon: '$', workers: 4,
  inputs: { goldbar: 1, copper: 2 }, outputs: { coins: 60 }, cycle: 15,
  needs: ['goldsmelter', 'coppersmelter'],
  desc: 'Prägt Münzen aus Gold und Kupfer — die zweite Einnahmequelle neben Steuern.',
});
