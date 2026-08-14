// ---------------------------------------------------------------------------
// content_build_food.js - food: hunting/gathering huts, farms and their
// downstream kitchens (mill, bakery, brewery, winery, ...).
// ---------------------------------------------------------------------------
'use strict';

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
