// ---------------------------------------------------------------------------
// content_res.js - resources, ages and population classes
//
// The economy is a production-chain economy in the spirit of Anno: villagers
// only ever extract raw goods, and everything above that is made by buildings
// that consume one set of goods and emit another. A resource therefore carries
// a tier, which is what the warehouse panel and the build menu sort by.
// ---------------------------------------------------------------------------
'use strict';

// tier 0 = extracted from the map, 1 = processed, 2 = finished, 3 = currency
const RESOURCES = {
  // ---- tier 0: raw ------------------------------------------------------
  wood:      { name: 'Holz',        short: 'Holz',   tier: 0, color: '#8a5a2f', glyph: '🪵', desc: 'Gefällt vom Holzfäller. Grundstoff für Bretter, Holzkohle und fast jede Baustelle.' },
  stone:     { name: 'Stein',       short: 'Stein',  tier: 0, color: '#b6b6c2', glyph: '🪨', desc: 'Aus dem Steinbruch. Für Mauern, Türme und feste Bauten.' },
  clay:      { name: 'Ton',         short: 'Ton',    tier: 0, color: '#b06a4a', glyph: '🧱', desc: 'Aus der Lehmgrube. Wird in der Ziegelbrennerei zu Ziegeln.' },
  sand:      { name: 'Sand',        short: 'Sand',   tier: 0, color: '#d8c48a', glyph: '⏳', desc: 'Aus der Sandgrube. Grundstoff für Glas.' },
  ironore:   { name: 'Eisenerz',    short: 'Eisenerz', tier: 0, color: '#8b6f5e', glyph: '⛏', desc: 'Aus dem Eisenbergwerk. Wird in der Schmelze zu Eisen.' },
  copperore: { name: 'Kupfererz',   short: 'Kupfererz', tier: 0, color: '#a2673f', glyph: '⛏', desc: 'Aus dem Kupferbergwerk. Wird zu Kupfer und Bronze.' },
  goldore:   { name: 'Golderz',     short: 'Golderz', tier: 0, color: '#c8a13a', glyph: '⛏', desc: 'Aus dem Goldbergwerk. Wird zu Goldbarren geschmolzen.' },
  coal:      { name: 'Kohle',       short: 'Kohle',  tier: 0, color: '#3c3a38', glyph: '⚫', desc: 'Aus der Kohlemine oder der Köhlerei. Brennstoff für jede Schmelze.' },
  salt:      { name: 'Salz',        short: 'Salz',   tier: 0, color: '#e6e6ee', glyph: '🧂', desc: 'Aus der Saline. Konserviert Fleisch und Fisch.' },
  grain:     { name: 'Getreide',    short: 'Getreide', tier: 0, color: '#d9b845', glyph: '🌾', desc: 'Vom Getreidehof. Wird zu Mehl gemahlen.' },
  fish:      { name: 'Fisch',       short: 'Fisch',  tier: 0, color: '#6aa6c8', glyph: '🐟', desc: 'Aus der Fischerhütte am Wasser. Sofort essbare Nahrung.' },
  meat:      { name: 'Fleisch',     short: 'Fleisch', tier: 0, color: '#c05a52', glyph: '🍖', desc: 'Von Jägern und dem Viehhof.' },
  wool:      { name: 'Wolle',       short: 'Wolle',  tier: 0, color: '#e8e2d4', glyph: '🐑', desc: 'Von der Schafweide. Rohstoff der Weberei.' },
  hides:     { name: 'Häute',       short: 'Häute',  tier: 0, color: '#9a7448', glyph: '🦬', desc: 'Von Jagd und Viehhof. Wird in der Gerberei zu Leder.' },
  herbs:     { name: 'Kräuter',     short: 'Kräuter', tier: 0, color: '#6aa844', glyph: '🌿', desc: 'Aus dem Kräutergarten. Grundstoff für Medizin.' },
  grapes:    { name: 'Trauben',     short: 'Trauben', tier: 0, color: '#7a4a8a', glyph: '🍇', desc: 'Vom Weinberg. Wird in der Kelterei zu Wein.' },
  hops:      { name: 'Hopfen',      short: 'Hopfen', tier: 0, color: '#8aa84a', glyph: '🌱', desc: 'Vom Hopfenfeld. Für die Brauerei.' },
  flax:      { name: 'Flachs',      short: 'Flachs', tier: 0, color: '#b8c86a', glyph: '🌾', desc: 'Vom Flachsfeld. Für Seil und Papier.' },

  // ---- tier 1: processed ------------------------------------------------
  planks:    { name: 'Bretter',     short: 'Bretter', tier: 1, color: '#c09a5e', glyph: '🪵', desc: 'Aus dem Sägewerk. Baustoff jedes größeren Gebäudes.' },
  bricks:    { name: 'Ziegel',      short: 'Ziegel', tier: 1, color: '#b4553c', glyph: '🧱', desc: 'Aus der Ziegelbrennerei. Baustoff der Steinzeitalter.' },
  iron:      { name: 'Eisen',       short: 'Eisen',  tier: 1, color: '#9aa0aa', glyph: '⚙', desc: 'Aus der Eisenschmelze. Für Werkzeug, Waffen und Rüstung.' },
  copper:    { name: 'Kupfer',      short: 'Kupfer', tier: 1, color: '#c47a4a', glyph: '⚙', desc: 'Aus der Kupferschmelze. Für Bronze und Münzen.' },
  goldbar:   { name: 'Goldbarren',  short: 'Gold',   tier: 1, color: '#f0c040', glyph: '🟨', desc: 'Aus der Goldschmelze. Für Schmuck und Münzen.' },
  glass:     { name: 'Glas',        short: 'Glas',   tier: 1, color: '#9fd0d8', glyph: '🔷', desc: 'Aus der Glashütte. Für feine Häuser und Instrumente.' },
  flour:     { name: 'Mehl',        short: 'Mehl',   tier: 1, color: '#e8dcc0', glyph: '🌾', desc: 'Aus der Mühle. Zwischenschritt zum Brot.' },
  bread:     { name: 'Brot',        short: 'Brot',   tier: 1, color: '#c89a52', glyph: '🍞', desc: 'Aus der Bäckerei. Grundnahrung der Bürger.' },
  beer:      { name: 'Bier',        short: 'Bier',   tier: 1, color: '#d8a63a', glyph: '🍺', desc: 'Aus der Brauerei. Bürger verlangen danach.' },
  wine:      { name: 'Wein',        short: 'Wein',   tier: 1, color: '#8a2f4a', glyph: '🍷', desc: 'Aus der Kelterei. Bedarf der wohlhabenden Schichten.' },
  cloth:     { name: 'Stoff',       short: 'Stoff',  tier: 1, color: '#c8b498', glyph: '🧵', desc: 'Aus der Weberei. Für Kleidung und Segel.' },
  leather:   { name: 'Leder',       short: 'Leder',  tier: 1, color: '#8a5f33', glyph: '🟫', desc: 'Aus der Gerberei. Für Rüstung und Bucheinbände.' },
  rope:      { name: 'Seil',        short: 'Seil',   tier: 1, color: '#b8a06a', glyph: '➰', desc: 'Aus der Seilerei. Für Schiffe und Belagerungsgerät.' },
  paper:     { name: 'Papier',      short: 'Papier', tier: 1, color: '#e8e4d4', glyph: '📄', desc: 'Aus der Papiermühle. Grundstoff für Bücher.' },
  charcoal:  { name: 'Holzkohle',   short: 'Holzk.', tier: 1, color: '#4a4643', glyph: '⚫', desc: 'Aus der Köhlerei. Ersatz für Kohle, wenn keine Mine da ist.' },

  // ---- tier 2: finished -------------------------------------------------
  tools:     { name: 'Werkzeug',    short: 'Werkz.', tier: 2, color: '#b0b6c0', glyph: '🔨', desc: 'Vom Werkzeugmacher. Viele Betriebe verlangen es beim Bau.' },
  clothes:   { name: 'Kleidung',    short: 'Kleidung', tier: 2, color: '#7a8ac0', glyph: '👕', desc: 'Aus der Schneiderei. Bedarf der Siedler und Bürger.' },
  weapons:   { name: 'Waffen',      short: 'Waffen', tier: 2, color: '#c0c6d0', glyph: '⚔', desc: 'Aus der Waffenschmiede. Rüstet fortgeschrittene Truppen aus.' },
  armor:     { name: 'Rüstung',     short: 'Rüstung', tier: 2, color: '#8a92a0', glyph: '🛡', desc: 'Aus der Rüstungsschmiede. Für schwere Einheiten.' },
  jewelry:   { name: 'Schmuck',     short: 'Schmuck', tier: 2, color: '#f0d070', glyph: '💍', desc: 'Vom Goldschmied. Bedarf der Patrizier.' },
  books:     { name: 'Bücher',      short: 'Bücher', tier: 2, color: '#9a5a3a', glyph: '📚', desc: 'Aus der Buchbinderei. Treibstoff der Forschung.' },
  sails:     { name: 'Segel',       short: 'Segel',  tier: 2, color: '#e0dcd0', glyph: '⛵', desc: 'Aus der Segelmacherei. Für jedes größere Schiff.' },
  medicine:  { name: 'Medizin',     short: 'Medizin', tier: 2, color: '#6ac0a0', glyph: '⚗', desc: 'Aus der Apotheke. Hält die Bevölkerung gesund.' },
  spices:    { name: 'Gewürze',     short: 'Gewürze', tier: 2, color: '#c07a3a', glyph: '🌶', desc: 'Nur über Seehandel zu bekommen. Bedarf der Oberschicht.' },

  // ---- tier 3: currency -------------------------------------------------
  coins:     { name: 'Münzen',      short: 'Münzen', tier: 3, color: '#e8c14a', glyph: '🪙', desc: 'Steuern deiner Bevölkerung. Bezahlt Forschung, Söldner und Handel.' },
};

const RES = Object.keys(RESOURCES);
const RES_BY_TIER = [0, 1, 2, 3].map((t) => RES.filter((r) => RESOURCES[r].tier === t));

// Shown in the top bar; everything else lives in the warehouse panel.
const RES_BAR = ['bread', 'wood', 'planks', 'stone', 'iron', 'coins'];

// ---------------------------------------------------------------------------
// Population classes. Each house holds people of one class; a class consumes
// goods and pays taxes. Meeting the demands is what unlocks the next age.
// ---------------------------------------------------------------------------
// A need is either a specific good or a group of interchangeable ones. People
// eat what is on the table: a settler with no bread will happily live on fish
// or meat. Without that substitution a town starves beside a full larder,
// which then leaves nobody to staff the bakery that would have made the bread.
// `w` is the weight in the satisfaction average -- food matters most.
const POP_CLASSES = [
  {
    key: 'nomads', name: 'Nomaden', color: '#9a8a6a', tax: 0.010,
    needs: [{ any: ['meat', 'fish', 'bread'], per: 0.0045, w: 3, label: 'Nahrung' }],
  },
  {
    key: 'settlers', name: 'Siedler', color: '#8aa86a', tax: 0.018,
    needs: [{ any: ['bread', 'fish', 'meat'], per: 0.0065, w: 3, label: 'Nahrung' }],
  },
  {
    key: 'citizens', name: 'Bürger', color: '#6a9ac8', tax: 0.030,
    needs: [{ any: ['bread', 'fish', 'meat'], per: 0.0075, w: 3, label: 'Nahrung' },
            { res: 'beer', per: 0.0028, w: 1 },
            { res: 'clothes', per: 0.0018, w: 1 }],
  },
  {
    key: 'merchants', name: 'Kaufleute', color: '#c8a04a', tax: 0.048,
    needs: [{ any: ['bread', 'fish', 'meat'], per: 0.0080, w: 3, label: 'Nahrung' },
            { res: 'beer', per: 0.0032, w: 1 },
            { res: 'clothes', per: 0.0022, w: 1 },
            { res: 'books', per: 0.0014, w: 1 }],
  },
  {
    key: 'patricians', name: 'Patrizier', color: '#b06ac8', tax: 0.075,
    needs: [{ any: ['bread', 'fish', 'meat'], per: 0.0085, w: 3, label: 'Nahrung' },
            { res: 'wine', per: 0.0032, w: 1 },
            { res: 'clothes', per: 0.0026, w: 1 },
            { res: 'books', per: 0.0018, w: 1 },
            { res: 'jewelry', per: 0.0011, w: 1 }],
  },
];

const POP_CLASS_BY_KEY = {};
POP_CLASSES.forEach((c, i) => { c.index = i; POP_CLASS_BY_KEY[c.key] = c; });

// ---------------------------------------------------------------------------
// Ages. Each one demands goods, a population of a given class, and specific
// buildings -- so advancing is an economic problem, not just a savings problem.
// ---------------------------------------------------------------------------
const AGES = [
  {
    id: 0, name: 'Steinzeit', short: 'Steinzeit',
    cost: null, time: 0, needPop: 0, needClass: null, needBuildings: [],
    desc: 'Jäger und Sammler. Holz, Stein und was die Jagd hergibt.',
  },
  {
    id: 1, name: 'Bronzezeit', short: 'Bronze',
    cost: { wood: 250, stone: 120, meat: 150 }, time: 40,
    needPop: 12, needClass: 'nomads', needBuildings: ['storehouse'],
    desc: 'Erste feste Siedlung: Lagerhaus, Töpferei und der Weg zum Metall.',
  },
  {
    id: 2, name: 'Eisenzeit', short: 'Eisen',
    cost: { planks: 120, bricks: 80, copper: 40, bread: 100 }, time: 55,
    needPop: 30, needClass: 'settlers', needBuildings: ['market', 'bakery'],
    desc: 'Eisen verändert alles: Werkzeug, Waffen, und Betriebe, die Betriebe beliefern.',
  },
  {
    id: 3, name: 'Dunkle Zeit', short: 'Dunkel',
    cost: { planks: 200, bricks: 150, iron: 80, tools: 40 }, time: 60,
    needPop: 60, needClass: 'settlers', needBuildings: ['ironsmelter', 'toolmaker'],
    desc: 'Befestigte Dörfer, Klöster und die ersten Handelswege über Land.',
  },
  {
    id: 4, name: 'Feudalzeit', short: 'Feudal',
    cost: { planks: 300, bricks: 220, iron: 150, clothes: 60, coins: 400 }, time: 70,
    needPop: 110, needClass: 'citizens', needBuildings: ['church', 'weaver'],
    desc: 'Bürger verlangen Bier und Kleidung — und zahlen dafür Steuern.',
  },
  {
    id: 5, name: 'Ritterzeit', short: 'Ritter',
    cost: { planks: 400, bricks: 320, iron: 250, glass: 80, books: 40, coins: 900 }, time: 85,
    needPop: 180, needClass: 'citizens', needBuildings: ['university', 'harbor'],
    desc: 'Burgen, Universitäten und Häfen. Die See wird zur zweiten Front.',
  },
  {
    id: 6, name: 'Renaissance', short: 'Renaiss.',
    cost: { planks: 550, bricks: 450, iron: 400, glass: 160, books: 120, coins: 1800 }, time: 100,
    needPop: 280, needClass: 'merchants', needBuildings: ['cathedral', 'shipyard'],
    desc: 'Gelehrte, Werften und Fernhandel. Wohlstand wird zur Waffe.',
  },
  {
    id: 7, name: 'Imperialzeit', short: 'Imperial',
    cost: { planks: 800, bricks: 700, iron: 650, jewelry: 100, books: 250, coins: 3500 }, time: 120,
    needPop: 420, needClass: 'patricians', needBuildings: ['fortress', 'mint'],
    desc: 'Ein Reich mit Festungen, Flotten und einer Oberschicht, die Schmuck verlangt.',
  },
];

// ---------------------------------------------------------------------------
// Map deposits. Villagers gather some of these by hand; extraction buildings
// work the rest automatically from a site in their radius.
// ---------------------------------------------------------------------------
const RESOURCE_NODES = {
  tree:      { res: 'wood',      amount: 120,  gather: 0.39, blocks: true,  name: 'Baum' },
  stone:     { res: 'stone',     amount: 350,  gather: 0.36, blocks: true,  name: 'Felsen' },
  clay:      { res: 'clay',      amount: 400,  gather: 0.34, blocks: true,  name: 'Tonvorkommen' },
  sand:      { res: 'sand',      amount: 400,  gather: 0.34, blocks: true,  name: 'Sandvorkommen' },
  coal:      { res: 'coal',      amount: 500,  gather: 0.32, blocks: true,  name: 'Kohlevorkommen' },
  ironore:   { res: 'ironore',   amount: 600,  gather: 0.32, blocks: true,  name: 'Eisenvorkommen' },
  copperore: { res: 'copperore', amount: 450,  gather: 0.32, blocks: true,  name: 'Kupfervorkommen' },
  goldore:   { res: 'goldore',   amount: 700,  gather: 0.30, blocks: true,  name: 'Goldvorkommen' },
  berry:     { res: 'herbs',     amount: 150,  gather: 0.31, blocks: true,  name: 'Beerenbusch' },
  // Wild und Vieh. `animal` haelt die Fallunterscheidung an einer Stelle --
  // vier Module haben den Typ vorher einzeln aufgezaehlt, was jedes neue Tier
  // an genau einer davon vergessen liess. `roam` ist die Chance, ein Feld
  // weiterzuziehen, ausgewertet alle 0,5 s in updateAnimals -- nicht pro Tick.
  // 0 bedeutet standfest (das Wildschwein wartet ab).
  // `gait` sagt, wie der Weg zum Nachbarfeld aussieht: 'walk' laeuft ihn in
  // `stride` Sekunden gleichmaessig ab, 'hop' setzt in einem Bogen darueber.
  // Schaf und Hirsch trotten, nur der Hase springt.
  sheep:     { res: 'meat',      amount: 100,  gather: 0.33, blocks: false, name: 'Schaf',        animal: true, roam: 0.004, gait: 'walk', stride: 2.6 },
  boar:      { res: 'meat',      amount: 420,  gather: 0.41, blocks: false, name: 'Wildschwein',  animal: true, roam: 0 },
  deer:      { res: 'meat',      amount: 220,  gather: 0.41, blocks: false, name: 'Hirsch',       animal: true, roam: 0.004, gait: 'walk', stride: 2.2 },
  // Der Hase: wenig Fleisch, aber schnell gejagt und ueberall zu finden. Bei
  // 0,08 setzt er im Schnitt alle sechs Sekunden an -- er sitzt also meist
  // still und springt nur ab und zu, statt dauernd herumzuhuepfen. `fidget`
  // ist der Anteil dieser Spruenge, der nur ein Stueck zur Seite geht statt
  // aufs Nachbarfeld: ein Hase, der jedes Mal ein ganzes Feld weiterspringt,
  // wandert in Minuten quer ueber die Karte, und die kleinen Haken sind
  // ohnehin das, was ihn ausmacht.
  hare:      { res: 'meat',      amount: 45,   gather: 0.36, blocks: false, name: 'Hase',         animal: true, roam: 0.08, fidget: 0.75, gait: 'hop', stride: 0.6 },
};

// Fallback-Dauer fuer einen Ortswechsel (Sekunden), falls ein Tier kein
// `stride` mitbringt, und wie weit ein Hase sich beim Haken aus der Feldmitte
// entfernen darf (in Feldern). Sim und Renderer teilen sich die Werte -- die
// Sprungphase in beastCell rechnet gegen genau diese Dauer.
const ANIMAL_HOP = 0.6;
const ANIMAL_FIDGET_RANGE = 0.34;

// Wie lange dieses Tier fuer einen Ortswechsel braucht.
function animalStride(type) {
  const d = RESOURCE_NODES[type];
  return (d && d.stride) || ANIMAL_HOP;
}

// Ist dieser Knotentyp ein Tier? Einzige Quelle fuer die Frage.
function isAnimalNode(type) {
  const d = RESOURCE_NODES[type];
  return !!(d && d.animal);
}

// The bonus keys a player accumulates from research. Listed explicitly so a
// typo in a tech effect fails loudly instead of silently doing nothing.
const BONUS_KEYS = [
  'meleeAtk', 'rangedAtk', 'meleeArmor', 'pierceArmor', 'rangedRange',
  'gatherRate', 'villagerSpeed', 'villagerHp', 'villagerParmor',
  'prodBonus', 'farmBonus', 'smeltBonus', 'mintBonus', 'taxBonus', 'tradeBonus',
  'storageRadius', 'researchSpeed', 'buildBonus', 'trainSpeed',
  'buildingHp', 'buildingArmor', 'towerAtk', 'siegeAtk',
  'shipSpeed', 'shipHp', 'shipArmor', 'losBonus', 'happiness', 'healRate',
];

const PLAYER_COLORS = ['#3b7dd8', '#d64545', '#2fa84f', '#d9a227'];

if (typeof module !== 'undefined') {
  module.exports = { RESOURCES, RES, RES_BY_TIER, RES_BAR, POP_CLASSES, AGES, PLAYER_COLORS, RESOURCE_NODES, isAnimalNode, BONUS_KEYS, ANIMAL_HOP, ANIMAL_FIDGET_RANGE, animalStride };
}
