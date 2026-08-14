// ---------------------------------------------------------------------------
// content_build.js - the building catalogue
//
// Economy model, deliberately a hybrid:
//   * Villagers still gather tier-0 goods from map nodes by hand, as in AoE.
//   * Extraction buildings (mines, quarries, farms) work a site automatically.
//   * Everything above tier 0 is made by buildings that consume from the
//     player's stock and emit new goods -- the Anno production chain.
//
// Every producing building needs three things to run: staff (free population),
// a connection to a storage building, and its inputs in stock. The UI reports
// which of the three is missing, because "my chain stopped" is otherwise the
// most frustrating thing in a game like this.
// ---------------------------------------------------------------------------
'use strict';

const BUILDINGS = {};

// b(key, category, age, size, hp, buildTime, cost, extra)
function b(key, cat, age, size, hp, buildTime, cost, extra) {
  const [w, h] = size;
  BUILDINGS[key] = Object.assign({
    key, cat, age, w, h, hp, buildTime, cost,
    name: key, short: key, icon: '?',
    los: 5, armor: 0, parmor: 7,
    needs: null,          // prerequisite building keys
    inputs: null, outputs: null, cycle: 0, workers: 0,
    site: null,           // 'forest' | 'node:<type>' | 'coast' | 'fertile' | 'water'
    siteRadius: 5,
    storage: 0,           // influence radius if this is a storage building
    pop: 0, popClass: null,
    desc: '',
  }, extra || {});
  return BUILDINGS[key];
}

const CATEGORIES = [
  { key: 'infra',    name: 'Infrastruktur', icon: '⌂' },
  { key: 'housing',  name: 'Wohnen',        icon: '🏠' },
  { key: 'food',     name: 'Nahrung',       icon: '🌾' },
  { key: 'raw',      name: 'Rohstoffe',     icon: '⛏' },
  { key: 'craft',    name: 'Verarbeitung',  icon: '⚒' },
  { key: 'water',    name: 'Hafen & See',   icon: '⚓' },
  { key: 'culture',  name: 'Kultur',        icon: '📖' },
  { key: 'military', name: 'Militär',       icon: '⚔' },
];

// ===========================================================================
// INFRASTRUCTURE
// ===========================================================================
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

// ===========================================================================
// HOUSING
// ===========================================================================
b('hut', 'housing', 0, [2, 2], 300, 15, { wood: 25 }, {
  name: 'Hütte', short: 'Hütte', icon: 'h', pop: 4, popClass: 'nomads',
  desc: 'Einfachster Unterstand. Beherbergt 4 Nomaden.',
});
b('house', 'housing', 1, [2, 2], 550, 25, { wood: 40, clay: 15 }, {
  name: 'Haus', short: 'Haus', icon: 'H', pop: 6, popClass: 'settlers',
  needs: ['storehouse'],
  desc: 'Festes Haus für 6 Siedler. Siedler verlangen Brot und Fisch.',
});
b('halftimber', 'housing', 3, [2, 2], 800, 35, { planks: 30, bricks: 20 }, {
  name: 'Fachwerkhaus', short: 'Fachwerk', icon: 'H', pop: 10, popClass: 'citizens',
  needs: ['brickworks'],
  desc: 'Für 10 Bürger. Bürger wollen Bier und Kleidung, zahlen aber deutlich mehr Steuern.',
});
b('townhouse', 'housing', 5, [2, 2], 1100, 45, { planks: 50, bricks: 45, glass: 12 }, {
  name: 'Stadthaus', short: 'Stadthaus', icon: 'H', pop: 16, popClass: 'merchants',
  needs: ['glassworks'],
  desc: 'Für 16 Kaufleute. Sie verlangen zusätzlich Bücher.',
});
b('villa', 'housing', 7, [3, 3], 1600, 60, { planks: 80, bricks: 80, glass: 30, jewelry: 5 }, {
  name: 'Villa', short: 'Villa', icon: 'V', pop: 24, popClass: 'patricians',
  needs: ['goldsmith'],
  desc: 'Für 24 Patrizier — die höchste Steuerklasse, mit entsprechend teuren Ansprüchen.',
});

// ===========================================================================
// FOOD
// ===========================================================================
b('hunter', 'food', 0, [2, 2], 400, 20, { wood: 40 }, {
  name: 'Jägerhütte', short: 'Jäger', icon: 'J', workers: 2,
  outputs: { meat: 3, hides: 1 }, cycle: 9, site: 'node:animal', siteRadius: 18,
  desc: 'Erlegt Wild im Umkreis. Liefert Fleisch und Häute.',
});
b('gatherer', 'food', 0, [2, 2], 350, 15, { wood: 30 }, {
  name: 'Sammlerhütte', short: 'Sammler', icon: 'S', workers: 2,
  outputs: { herbs: 2 }, cycle: 9, site: 'node:herb', siteRadius: 14,
  desc: 'Sammelt Kräuter und Beeren im Umkreis.',
});
b('fisher', 'food', 0, [2, 2], 400, 20, { wood: 40 }, {
  name: 'Fischerhütte', short: 'Fischer', icon: 'f', workers: 2,
  outputs: { fish: 4 }, cycle: 9, site: 'coast',
  desc: 'Muss ans Wasser gebaut werden. Liefert Fisch.',
});
b('grainfarm', 'food', 1, [4, 4], 500, 30, { wood: 60 }, {
  name: 'Getreidehof', short: 'Getreide', icon: '#', workers: 3, farmField: true,
  outputs: { grain: 5 }, cycle: 12, site: 'fertile',
  desc: 'Bestellt die Felder rundherum. Grundlage jeder größeren Bevölkerung.',
});
b('sheepfarm', 'food', 1, [3, 3], 450, 28, { wood: 55 }, {
  name: 'Schafweide', short: 'Schafe', icon: 'w', workers: 2, farmField: true,
  outputs: { wool: 3 }, cycle: 12, site: 'fertile',
  desc: 'Liefert Wolle für die Weberei.',
});
b('mill', 'food', 1, [3, 3], 600, 35, { wood: 90 }, {
  name: 'Mühle', short: 'Mühle', icon: 'm', workers: 2,
  inputs: { grain: 4 }, outputs: { flour: 3 }, cycle: 10, needs: ['grainfarm'],
  desc: 'Mahlt Getreide zu Mehl.',
});
b('bakery', 'food', 1, [3, 3], 700, 40, { planks: 40, clay: 25 }, {
  name: 'Bäckerei', short: 'Bäckerei', icon: 'b', workers: 3,
  inputs: { flour: 3, charcoal: 1 }, outputs: { bread: 4 }, cycle: 10, needs: ['mill'],
  desc: 'Backt Brot — das Grundnahrungsmittel ab der Siedlerstufe.',
});
b('cattlefarm', 'food', 2, [4, 4], 600, 35, { planks: 40, wood: 40 }, {
  name: 'Viehhof', short: 'Viehhof', icon: 'c', workers: 3, farmField: true,
  inputs: { grain: 2 }, outputs: { meat: 3, hides: 2 }, cycle: 12, site: 'fertile',
  desc: 'Mästet Vieh mit Getreide. Verlässlicher als die Jagd.',
});
b('butcher', 'food', 2, [2, 2], 600, 30, { planks: 30, clay: 20 }, {
  name: 'Schlachthaus', short: 'Metzger', icon: 'x', workers: 2,
  inputs: { meat: 3, salt: 1 }, outputs: { meat: 5 }, cycle: 12, needs: ['saltworks'],
  desc: 'Pökelt Fleisch und macht so mehr daraus, als hineingeht.',
});
b('saltworks', 'food', 2, [3, 3], 600, 35, { planks: 35, stone: 25 }, {
  name: 'Saline', short: 'Saline', icon: 's', workers: 2,
  outputs: { salt: 2 }, cycle: 12, site: 'coast',
  desc: 'Gewinnt Salz aus Meerwasser. Muss an der Küste stehen.',
});
b('smokehouse', 'food', 3, [2, 2], 600, 30, { planks: 35, bricks: 20 }, {
  name: 'Räucherei', short: 'Räucher', icon: 'r', workers: 2,
  inputs: { fish: 3, salt: 1 }, outputs: { fish: 5 }, cycle: 12, needs: ['saltworks'],
  desc: 'Räuchert Fisch haltbar und vermehrt so den Ertrag.',
});
b('hopfield', 'food', 3, [3, 3], 450, 28, { planks: 30 }, {
  name: 'Hopfenfeld', short: 'Hopfen', icon: 'p', workers: 2, farmField: true,
  outputs: { hops: 3 }, cycle: 12, site: 'fertile',
  desc: 'Liefert Hopfen für die Brauerei.',
});
b('brewery', 'food', 4, [3, 3], 800, 45, { planks: 60, bricks: 40 }, {
  name: 'Brauerei', short: 'Brauerei', icon: 'B', workers: 3,
  inputs: { hops: 2, grain: 3 }, outputs: { beer: 3 }, cycle: 12, needs: ['hopfield'],
  desc: 'Braut Bier. Ohne Bier wandern Bürger ab.',
});
b('vineyard', 'food', 4, [3, 3], 500, 30, { planks: 40 }, {
  name: 'Weinberg', short: 'Weinberg', icon: 'v', workers: 2, farmField: true,
  outputs: { grapes: 3 }, cycle: 14, site: 'fertile',
  desc: 'Baut Trauben an. Braucht Sonne und Platz.',
});
b('winery', 'food', 4, [3, 3], 800, 45, { planks: 60, bricks: 40 }, {
  name: 'Kelterei', short: 'Kelterei', icon: 'V', workers: 3,
  inputs: { grapes: 3 }, outputs: { wine: 2 }, cycle: 14, needs: ['vineyard'],
  desc: 'Keltert Wein für die gehobenen Schichten.',
});
b('herbgarden', 'food', 3, [2, 2], 400, 22, { planks: 25 }, {
  name: 'Kräutergarten', short: 'Kräuter', icon: 'k', workers: 1, farmField: true,
  outputs: { herbs: 2 }, cycle: 11, site: 'fertile',
  desc: 'Zieht Heilkräuter für die Apotheke.',
});
b('orchard', 'food', 2, [3, 3], 450, 26, { planks: 30 }, {
  name: 'Obstplantage', short: 'Obst', icon: 'O', workers: 2, farmField: true,
  outputs: { grapes: 2, herbs: 1 }, cycle: 13, site: 'fertile',
  desc: 'Obst und Beeren — ein früher Weg zu Trauben und Kräutern.',
});

// ===========================================================================
// RAW MATERIALS
// ===========================================================================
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

// ===========================================================================
// CRAFT
// ===========================================================================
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

// ===========================================================================
// HARBOUR & SEA
// ===========================================================================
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

// ===========================================================================
// CULTURE & RESEARCH
// ===========================================================================
b('shrine', 'culture', 1, [2, 2], 500, 25, { wood: 50, stone: 20 }, {
  name: 'Schrein', short: 'Schrein', icon: '†', happiness: 4, radius: 10,
  desc: 'Ein einfacher Ort der Andacht. Hebt die Zufriedenheit.',
});
b('chapel', 'culture', 3, [2, 2], 700, 35, { planks: 40, stone: 40 }, {
  name: 'Kapelle', short: 'Kapelle', icon: '†', happiness: 7, radius: 12,
  workers: 1, needs: ['shrine'],
  desc: 'Kleine Kirche für die wachsende Siedlung.',
});
b('church', 'culture', 3, [3, 3], 1200, 55, { planks: 80, bricks: 70, stone: 60 }, {
  name: 'Kirche', short: 'Kirche', icon: '†', happiness: 12, radius: 16,
  workers: 2, needs: ['chapel'],
  desc: 'Voraussetzung für die Feudalzeit. Deutlicher Zufriedenheitsschub.',
});
b('monastery', 'culture', 4, [4, 4], 1400, 65, { planks: 100, bricks: 80 }, {
  name: 'Kloster', short: 'Kloster', icon: 'M', workers: 4,
  inputs: { herbs: 2 }, outputs: { medicine: 1, books: 1 }, cycle: 16, needs: ['church'],
  desc: 'Mönche brauen Medizin und schreiben Bücher ab.',
});
b('cathedral', 'culture', 5, [5, 5], 2600, 120, { planks: 200, bricks: 200, glass: 60 }, {
  name: 'Kathedrale', short: 'Kathedr.', icon: '†', happiness: 22, radius: 24,
  workers: 6, needs: ['church'],
  desc: 'Das Wahrzeichen deiner Stadt. Voraussetzung für die Renaissance.',
});
b('school', 'culture', 3, [3, 3], 800, 45, { planks: 50, bricks: 30 }, {
  name: 'Schule', short: 'Schule', icon: 'E', workers: 2, research: 1,
  desc: 'Erste Forschungsstätte. Schaltet frühe Technologien frei.',
});
b('library', 'culture', 4, [3, 3], 1000, 55, { planks: 70, bricks: 50 }, {
  name: 'Bibliothek', short: 'Biblio.', icon: 'L', workers: 3, research: 2,
  inputs: { books: 1 }, cycle: 20, needs: ['school'],
  desc: 'Verbraucht Bücher und beschleunigt jede laufende Forschung.',
});
b('university', 'culture', 4, [4, 4], 1400, 75, { planks: 120, bricks: 100, glass: 30 }, {
  name: 'Universität', short: 'Uni', icon: 'U', workers: 5, research: 3,
  inputs: { books: 2 }, cycle: 20, needs: ['library'],
  desc: 'Höchste Forschungsstätte. Voraussetzung für die Ritterzeit.',
});
b('theater', 'culture', 6, [4, 4], 1300, 70, { planks: 110, bricks: 90, glass: 25 }, {
  name: 'Theater', short: 'Theater', icon: 'H', happiness: 16, radius: 18,
  workers: 4, needs: ['market'],
  desc: 'Unterhaltung für Kaufleute und Patrizier.',
});
b('monument', 'culture', 7, [4, 4], 3000, 140, { stone: 300, bricks: 200, jewelry: 20 }, {
  name: 'Denkmal', short: 'Denkmal', icon: '▲', happiness: 30, radius: 30,
  desc: 'Ein Zeichen imperialer Macht. Hebt die Zufriedenheit der ganzen Stadt.',
});

// ===========================================================================
// MILITARY
// ===========================================================================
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
