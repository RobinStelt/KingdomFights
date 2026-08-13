// ---------------------------------------------------------------------------
// content_unit.js - units, ships and the research tree
// ---------------------------------------------------------------------------
'use strict';

const UNITS = {};

function u(key, o) {
  UNITS[key] = Object.assign({
    key, name: key, short: key, icon: '?',
    hp: 40, atk: 0, armor: 0, parmor: 0, range: 0.7, speed: 1.0,
    los: 5, rate: 2.0, pop: 1, age: 0, buildTime: 20, cost: {},
    desc: '',
  }, o);
  return UNITS[key];
}

// --- land ------------------------------------------------------------------
u('villager', {
  name: 'Dorfbewohner', short: 'Dorfbew.', icon: 'V', cost: { meat: 50 }, buildTime: 25,
  hp: 40, atk: 3, range: 0.6, speed: 1.05, los: 6, age: 0,
  desc: 'Sammelt Rohstoffe von Hand und errichtet Gebäude. Betriebe werden dagegen von der Bevölkerung besetzt.',
});
u('militia', {
  name: 'Miliz', short: 'Miliz', icon: 'M', cost: { meat: 60, copper: 8 }, buildTime: 21,
  hp: 45, atk: 5, armor: 1, parmor: 1, speed: 0.95, age: 2,
  desc: 'Günstige Infanterie aus Bronze- und Eisenzeit.',
});
u('spearman', {
  name: 'Speerträger', short: 'Speer', icon: 'P', cost: { meat: 35, planks: 20 }, buildTime: 22,
  hp: 45, atk: 4, range: 0.8, age: 2, bonusVs: { cavalry: 15 },
  desc: 'Infanterie mit hohem Bonus gegen Kavallerie.',
});
u('archer', {
  name: 'Bogenschütze', short: 'Bogen', icon: 'A', cost: { planks: 25, copper: 12 }, buildTime: 23,
  hp: 30, atk: 4, range: 5.0, speed: 0.96, los: 7, ranged: true, age: 3,
  desc: 'Fernkämpfer. Stark in Masse, schwach gegen Kavallerie.',
});
u('skirmisher', {
  name: 'Plänkler', short: 'Plänkler', icon: 'S', cost: { meat: 25, planks: 30 }, buildTime: 22,
  hp: 30, atk: 2, parmor: 3, range: 4.0, speed: 0.96, los: 6, rate: 3.0, ranged: true, age: 3,
  bonusVs: { archerLine: 3 }, desc: 'Konter gegen Bogenschützen, hohe Fernkampfrüstung.',
});
u('scout', {
  name: 'Berittener Späher', short: 'Späher', icon: 'C', cost: { meat: 80 }, buildTime: 30,
  hp: 45, atk: 5, parmor: 2, range: 0.8, speed: 1.55, los: 8, cavalry: true, age: 3,
  desc: 'Schnelle Kavallerie zum Erkunden und für Überfälle.',
});
u('longsword', {
  name: 'Langschwertkämpfer', short: 'Schwert', icon: 'L', cost: { meat: 60, weapons: 2 }, buildTime: 21,
  hp: 60, atk: 9, armor: 1, parmor: 1, speed: 0.95, age: 4,
  desc: 'Verbesserte Infanterie. Braucht Waffen aus der Schmiede.',
});
u('pikeman', {
  name: 'Pikenier', short: 'Pike', icon: 'I', cost: { meat: 35, planks: 25, iron: 5 }, buildTime: 22,
  hp: 55, atk: 4, range: 0.8, age: 4, bonusVs: { cavalry: 22 },
  desc: 'Harter Konter gegen Kavallerie.',
});
u('crossbow', {
  name: 'Armbrustschütze', short: 'Armbrust', icon: 'X', cost: { planks: 25, iron: 12 }, buildTime: 27,
  hp: 35, atk: 5, range: 5.5, speed: 0.96, los: 7, ranged: true, age: 5,
  desc: 'Verbesserter Bogenschütze mit größerer Reichweite.',
});
u('knight', {
  name: 'Ritter', short: 'Ritter', icon: 'K', cost: { meat: 60, iron: 20, armor: 2 }, buildTime: 30,
  hp: 100, atk: 10, armor: 2, parmor: 2, range: 0.9, speed: 1.35, los: 6, rate: 1.8,
  cavalry: true, age: 5, desc: 'Schwere Kavallerie. Braucht Rüstung.',
});
u('cavalier', {
  name: 'Kavallerist', short: 'Kavall.', icon: 'K', cost: { meat: 60, iron: 30, armor: 3 }, buildTime: 30,
  hp: 120, atk: 12, armor: 2, parmor: 2, range: 0.9, speed: 1.35, los: 6, rate: 1.8,
  cavalry: true, age: 7, desc: 'Schwere Kavallerie der Imperialzeit.',
});
u('ram', {
  name: 'Rammbock', short: 'Ramme', icon: 'R', cost: { planks: 120, rope: 15 }, buildTime: 36,
  hp: 175, atk: 2, parmor: 180, range: 0.9, speed: 0.6, los: 3, rate: 5.0, pop: 2,
  siege: true, age: 5, bonusVs: { building: 125 },
  desc: 'Reißt Gebäude nieder, ist gegen Einheiten aber nutzlos.',
});
u('mangonel', {
  name: 'Mangonel', short: 'Mangonel', icon: 'G', cost: { planks: 140, iron: 30, rope: 10 }, buildTime: 46,
  hp: 50, atk: 40, parmor: 6, range: 7.0, speed: 0.6, los: 9, rate: 6.0, pop: 2,
  siege: true, ranged: true, splash: 1.2, age: 5, bonusVs: { building: 25 },
  desc: 'Belagerungsgerät mit Flächenschaden.',
});
u('trebuchet', {
  name: 'Trebuchet', short: 'Trebuch.', icon: 'T', cost: { planks: 200, iron: 70, rope: 25 }, buildTime: 60,
  hp: 110, atk: 65, parmor: 8, range: 12.0, speed: 0.45, los: 12, rate: 9.0, pop: 3,
  siege: true, ranged: true, splash: 1.6, age: 6, bonusVs: { building: 180 },
  desc: 'Schwerstes Belagerungsgerät. Zerlegt Mauern aus sicherer Entfernung.',
});

// --- ships -----------------------------------------------------------------
// Ships move on water only; the pathfinder uses a separate passability test.
u('fishingboat', {
  name: 'Fischerboot', short: 'Fischboot', icon: 'f', cost: { planks: 40 }, buildTime: 25,
  hp: 90, speed: 1.15, los: 7, ship: true, age: 5,
  gathers: 'fish', gatherRate: 0.5,
  desc: 'Fischt auf offener See und liefert im Hafen ab.',
});
u('transport', {
  name: 'Transporter', short: 'Transport', icon: 't', cost: { planks: 80, rope: 8 }, buildTime: 35,
  hp: 200, armor: 2, parmor: 6, speed: 1.05, los: 6, ship: true, age: 5, capacity: 10,
  desc: 'Setzt Landeinheiten über Wasser über.',
});
u('tradeship', {
  name: 'Handelsschiff', short: 'Handel', icon: 'h', cost: { planks: 120, sails: 2 }, buildTime: 45,
  hp: 220, armor: 2, parmor: 6, speed: 1.1, los: 7, ship: true, age: 5,
  trade: 8, desc: 'Pendelt zwischen Häfen und bringt stetig Münzen ein.',
});
u('cog', {
  name: 'Kogge', short: 'Kogge', icon: 'k', cost: { planks: 150, sails: 3, rope: 15 }, buildTime: 50,
  hp: 320, atk: 8, armor: 3, parmor: 8, range: 5.5, speed: 1.0, los: 8, rate: 3.0,
  ranged: true, ship: true, age: 6, pop: 2,
  desc: 'Bewaffnetes Handelsschiff. Verteidigt sich selbst.',
});
u('galley', {
  name: 'Galeere', short: 'Galeere', icon: 'g', cost: { planks: 180, sails: 3, iron: 25 }, buildTime: 55,
  hp: 380, atk: 12, armor: 4, parmor: 9, range: 6.5, speed: 1.25, los: 9, rate: 2.6,
  ranged: true, ship: true, age: 6, pop: 2,
  desc: 'Schnelles Kriegsschiff für die Küstenkontrolle.',
});
u('warGalley', {
  name: 'Kriegsgaleere', short: 'Kriegsg.', icon: 'w', cost: { planks: 220, sails: 4, iron: 50, weapons: 8 }, buildTime: 65,
  hp: 520, atk: 20, armor: 5, parmor: 10, range: 7.5, speed: 1.2, los: 10, rate: 2.4,
  ranged: true, ship: true, age: 7, pop: 3,
  desc: 'Schwer bewaffnete Galeere mit großer Reichweite.',
});
u('frigate', {
  name: 'Fregatte', short: 'Fregatte', icon: 'F', cost: { planks: 300, sails: 6, iron: 100, weapons: 18 }, buildTime: 85,
  hp: 800, atk: 32, armor: 7, parmor: 12, range: 9.0, speed: 1.15, los: 12, rate: 3.2,
  ranged: true, ship: true, splash: 0.9, age: 7, pop: 4,
  bonusVs: { building: 40 },
  desc: 'Das stärkste Schiff. Beschießt auch Küstenbefestigungen.',
});

// ===========================================================================
// Research tree
//
// Every tech names the building that researches it and, where it matters, the
// techs that must come first. `effect` keys are applied to player.bonus.
// ===========================================================================
const TECHS = {};
function t(key, o) { TECHS[key] = Object.assign({ key, needs: null, time: 40 }, o); return TECHS[key]; }

// --- economy: school ---
t('writing',     { name: 'Schrift', short: 'Schrift', at: 'school', age: 3, cost: { coins: 120 },
                   effect: { researchSpeed: 0.15 }, desc: 'Forschung läuft 15 % schneller.' });
t('mathematics', { name: 'Mathematik', short: 'Mathe', at: 'school', age: 3, cost: { coins: 220 },
                   needs: ['writing'], effect: { prodBonus: 0.08 }, desc: 'Alle Betriebe arbeiten 8 % schneller.' });
t('bookkeeping', { name: 'Buchführung', short: 'Buchf.', at: 'school', age: 4, cost: { coins: 250, books: 4 },
                   needs: ['mathematics'], effect: { taxBonus: 0.15 }, desc: '+15 % Steuereinnahmen.' });
t('cartography', { name: 'Kartografie', short: 'Karten', at: 'school', age: 4, cost: { coins: 260 },
                   effect: { losBonus: 2, shipSpeed: 0.1 }, desc: '+2 Sichtweite, Schiffe fahren schneller.' });

// --- economy: library / university ---
t('mechanics',   { name: 'Mechanik', short: 'Mechanik', at: 'library', age: 4, cost: { coins: 300, books: 6 },
                   effect: { prodBonus: 0.10 }, desc: 'Alle Betriebe arbeiten weitere 10 % schneller.' });
t('metallurgy',  { name: 'Metallurgie', short: 'Metall.', at: 'library', age: 5, cost: { coins: 400, books: 8, iron: 40 },
                   needs: ['mechanics'], effect: { smeltBonus: 0.25 }, desc: 'Schmelzen liefern 25 % mehr Ausbeute.' });
t('agronomy',    { name: 'Agrarwissenschaft', short: 'Agrar', at: 'library', age: 4, cost: { coins: 280, books: 5 },
                   effect: { farmBonus: 0.25 }, desc: 'Höfe und Felder liefern 25 % mehr.' });
t('logistics',   { name: 'Logistik', short: 'Logistik', at: 'library', age: 5, cost: { coins: 350, books: 6 },
                   effect: { storageRadius: 4 }, desc: 'Lagerhäuser reichen 4 Felder weiter.' });
t('optics',      { name: 'Optik', short: 'Optik', at: 'university', age: 6, cost: { coins: 500, books: 10, glass: 20 },
                   needs: ['mechanics'], effect: { rangedRange: 1, losBonus: 2 }, desc: '+1 Reichweite für Fernkämpfer.' });
t('chemistry',   { name: 'Chemie', short: 'Chemie', at: 'university', age: 6, cost: { coins: 600, books: 12 },
                   needs: ['metallurgy'], effect: { rangedAtk: 2 }, desc: '+2 Fernkampfangriff für alle Einheiten.' });
t('banking',     { name: 'Bankwesen', short: 'Bank', at: 'university', age: 6, cost: { coins: 700, books: 14 },
                   needs: ['bookkeeping'], effect: { taxBonus: 0.25 }, desc: 'Weitere +25 % Steuereinnahmen.' });
t('navigation',  { name: 'Navigation', short: 'Navig.', at: 'university', age: 6, cost: { coins: 500, books: 8, sails: 4 },
                   needs: ['cartography'], effect: { shipSpeed: 0.2, tradeBonus: 0.3 }, desc: 'Schiffe schneller, Handel ertragreicher.' });
t('printing',    { name: 'Buchdruck', short: 'Druck', at: 'university', age: 7, cost: { coins: 900, books: 20 },
                   needs: ['banking'], effect: { researchSpeed: 0.3, happiness: 6 }, desc: 'Forschung deutlich schneller, Bevölkerung zufriedener.' });

// --- villagers: town center ---
t('loom',        { name: 'Webstuhl', short: 'Webstuhl', at: 'towncenter', age: 1, cost: { wood: 60 },
                   effect: { villagerHp: 15, villagerParmor: 1 }, desc: 'Dorfbewohner erhalten +15 Leben.' });
t('wheelbarrow', { name: 'Schubkarre', short: 'Schubk.', at: 'towncenter', age: 2, cost: { wood: 120, planks: 30 },
                   effect: { gatherRate: 0.15, villagerSpeed: 0.10 }, desc: 'Dorfbewohner sammeln und laufen schneller.' });
t('handCart',    { name: 'Handkarren', short: 'Handk.', at: 'towncenter', age: 4, cost: { planks: 120, iron: 30 },
                   needs: ['wheelbarrow'], effect: { gatherRate: 0.15, villagerSpeed: 0.10 }, desc: 'Nochmals schneller.' });
t('irrigation',  { name: 'Bewässerung', short: 'Bewäss.', at: 'towncenter', age: 3, cost: { planks: 80, stone: 60 },
                   effect: { farmBonus: 0.20 }, desc: 'Felder liefern 20 % mehr.' });
t('crop_rotation', { name: 'Dreifelderwirtschaft', short: 'Dreifeld', at: 'towncenter', age: 5, cost: { coins: 400, tools: 20 },
                   needs: ['irrigation'], effect: { farmBonus: 0.25 }, desc: 'Felder liefern weitere 25 % mehr.' });

// --- military: blacksmith ---
t('forging',     { name: 'Schmiedekunst', short: 'Schmied', at: 'blacksmith', age: 3, cost: { iron: 30 },
                   effect: { meleeAtk: 1 }, desc: '+1 Nahkampfangriff.' });
t('ironCasting', { name: 'Eisenguss', short: 'Guss', at: 'blacksmith', age: 5, cost: { iron: 80, coal: 40 },
                   needs: ['forging'], effect: { meleeAtk: 1 }, desc: 'Weitere +1 Nahkampfangriff.' });
t('scaleMail',   { name: 'Schuppenpanzer', short: 'Panzer', at: 'blacksmith', age: 3, cost: { iron: 25 },
                   effect: { meleeArmor: 1 }, desc: '+1 Nahkampfrüstung.' });
t('chainMail',   { name: 'Kettenhemd', short: 'Kette', at: 'blacksmith', age: 5, cost: { iron: 70, leather: 20 },
                   needs: ['scaleMail'], effect: { meleeArmor: 1, pierceArmor: 1 }, desc: '+1 Nah- und Fernkampfrüstung.' });
t('fletching',   { name: 'Befiederung', short: 'Befied.', at: 'blacksmith', age: 3, cost: { wood: 60, copper: 15 },
                   effect: { rangedAtk: 1, rangedRange: 1 }, desc: '+1 Angriff und Reichweite für Fernkämpfer.' });
t('paddedArmor', { name: 'Gepolsterte Rüstung', short: 'Polster', at: 'blacksmith', age: 3, cost: { cloth: 20 },
                   effect: { pierceArmor: 1 }, desc: '+1 Fernkampfrüstung.' });
t('masonry',     { name: 'Steinmetzkunst', short: 'Steinm.', at: 'blacksmith', age: 4, cost: { stone: 150, tools: 10 },
                   effect: { buildingHp: 0.20, buildingArmor: 1 }, desc: 'Gebäude erhalten +20 % Leben.' });
t('architecture',{ name: 'Architektur', short: 'Archit.', at: 'blacksmith', age: 6, cost: { stone: 300, tools: 30, coins: 500 },
                   needs: ['masonry'], effect: { buildingHp: 0.25, buildBonus: 0.25 }, desc: 'Gebäude zäher und schneller gebaut.' });

// --- military: castle ---
t('conscription',{ name: 'Wehrpflicht', short: 'Wehrpfl.', at: 'castle', age: 6, cost: { coins: 600, weapons: 20 },
                   effect: { trainSpeed: 0.3 }, desc: 'Einheiten werden 30 % schneller ausgebildet.' });
t('siegeEng',    { name: 'Belagerungskunst', short: 'Belager.', at: 'castle', age: 6, cost: { coins: 500, iron: 100 },
                   effect: { siegeAtk: 15 }, desc: 'Belagerungsgerät richtet deutlich mehr Schaden an.' });
t('fortification',{ name: 'Befestigung', short: 'Befest.', at: 'castle', age: 6, cost: { stone: 400, iron: 80 },
                   needs: ['masonry'], effect: { towerAtk: 4, buildingArmor: 2 }, desc: 'Türme und Mauern deutlich stärker.' });

// --- harbour ---
t('shipwright',  { name: 'Schiffsbaukunst', short: 'Schiffb.', at: 'shipyard', age: 6, cost: { planks: 200, rope: 40 },
                   effect: { shipHp: 0.25, shipSpeed: 0.1 }, desc: 'Schiffe zäher und schneller.' });
t('careening',   { name: 'Kielholen', short: 'Kiel', at: 'shipyard', age: 7, cost: { coins: 700, sails: 10 },
                   needs: ['shipwright'], effect: { shipArmor: 2 }, desc: '+2 Rüstung für alle Schiffe.' });
t('dryDock',     { name: 'Trockendock', short: 'Dock', at: 'navalyard', age: 7, cost: { planks: 300, iron: 150 },
                   effect: { shipSpeed: 0.25 }, desc: 'Schiffe fahren deutlich schneller.' });

// --- monastery ---
t('herbalism',   { name: 'Kräuterkunde', short: 'Kräuter', at: 'monastery', age: 4, cost: { herbs: 40, coins: 150 },
                   effect: { healRate: 1 }, desc: 'Einheiten regenerieren nahe eigenen Gebäuden.' });
t('sanitation',  { name: 'Hygiene', short: 'Hygiene', at: 'monastery', age: 5, cost: { medicine: 15, coins: 300 },
                   needs: ['herbalism'], effect: { happiness: 8 }, desc: 'Deutlich zufriedenere Bevölkerung.' });
t('theology',    { name: 'Theologie', short: 'Theol.', at: 'cathedral', age: 6, cost: { books: 15, coins: 600 },
                   effect: { happiness: 12, taxBonus: 0.1 }, desc: 'Zufriedenheit und Steuern steigen.' });

// --- market ---
t('caravans',    { name: 'Karawanen', short: 'Karaw.', at: 'market', age: 4, cost: { coins: 250, planks: 60 },
                   effect: { storageRadius: 3, tradeBonus: 0.2 }, desc: 'Größere Reichweite und mehr Handelsertrag.' });
t('guilds',      { name: 'Zünfte', short: 'Zünfte', at: 'market', age: 5, cost: { coins: 450, tools: 25 },
                   needs: ['caravans'], effect: { prodBonus: 0.12 }, desc: 'Handwerk arbeitet 12 % schneller.' });
t('coinage',     { name: 'Münzwesen', short: 'Münzw.', at: 'mint', age: 7, cost: { goldbar: 30, coins: 1000 },
                   effect: { mintBonus: 0.5 }, desc: 'Die Münzprägerei liefert 50 % mehr.' });

const TECH_LIST = Object.keys(TECHS);

if (typeof module !== 'undefined') module.exports = { UNITS, TECHS, TECH_LIST };
