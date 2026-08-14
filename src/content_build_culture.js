// ---------------------------------------------------------------------------
// content_build_culture.js - culture and research: shrines through
// cathedral, and the school/library/university research chain.
// ---------------------------------------------------------------------------
'use strict';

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
