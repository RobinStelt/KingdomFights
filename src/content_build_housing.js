// ---------------------------------------------------------------------------
// content_build_housing.js - housing, one tier per population class.
// ---------------------------------------------------------------------------
'use strict';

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
