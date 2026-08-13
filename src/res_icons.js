// ---------------------------------------------------------------------------
// res_icons.js - drawn icons for every good
//
// These were emoji for a while, which was a mistake: the glyphs a system has
// are not the glyphs you assume it has, and on a machine without a colour
// emoji font every resource turns into an identical grey box. So each good
// gets a real little picture built from SVG shapes -- a log with growth rings,
// a stack of planks, an ingot, a loaf.
//
// Shapes are shared and recoloured where that reads honestly (the three ores
// are the same rock with different mineral specks), and bespoke where it does
// not (bread is not a recoloured fish).
// ---------------------------------------------------------------------------
'use strict';

// Each entry: [shape, ...colours]. Colours feed the shape's own slots.
const RES_ICON = {
  // --- raw ---------------------------------------------------------------
  wood:      ['log',      '#8a5a2f', '#a3703a', '#c08a4e'],
  stone:     ['rocks',    '#b6b6c2', '#8f8f9c', '#d5d5de'],
  clay:      ['lump',     '#b06a4a', '#8a4f36', '#c98a6a'],
  sand:      ['pile',     '#d8c48a', '#bda869', '#efe0b0'],
  ironore:   ['ore',      '#8b6f5e', '#6d5647', '#b5714a'],
  copperore: ['ore',      '#8a6b52', '#6d543f', '#4fae94'],
  goldore:   ['ore',      '#8a7a4a', '#6d5f38', '#f2cf4a'],
  coal:      ['chunks',   '#3f3c3a', '#262422', '#6a6560'],
  charcoal:  ['chunks',   '#4a4643', '#2e2b29', '#7a736c'],
  salt:      ['crystals', '#e6e6ee', '#c2c2d0', '#ffffff'],
  grain:     ['wheat',    '#d9b845', '#b8964a', '#8a7a3a'],
  flax:      ['wheat',    '#b8c86a', '#9aa855', '#8aa8d8'],
  fish:      ['fish',     '#6aa6c8', '#4a83a3', '#dceaf2'],
  meat:      ['meat',     '#c05a52', '#9a413a', '#efe4d2'],
  wool:      ['fluff',    '#eee8db', '#cfc7b4', '#4a4238'],
  hides:     ['hide',     '#9a7448', '#7a5a34', '#b8956a'],
  herbs:     ['leaf',     '#6aa844', '#4d8230', '#8fcc68'],
  grapes:    ['grapes',   '#7a4a8a', '#5c3468', '#6aa844'],
  hops:      ['cone',     '#8aa84a', '#6d8837', '#b6cc78'],

  // --- processed ---------------------------------------------------------
  planks:    ['planks',   '#c09a5e', '#a37f45', '#dcb87c'],
  bricks:    ['bricks',   '#b4553c', '#8f402c', '#cf7a5f'],
  iron:      ['ingot',    '#9aa0aa', '#767c86', '#c2c8d2'],
  copper:    ['ingot',    '#c47a4a', '#9c5c34', '#e5a077'],
  goldbar:   ['ingot',    '#f0c040', '#c69a20', '#ffe488'],
  glass:     ['pane',     '#9fd0d8', '#7aaeb8', '#e2f4f8'],
  flour:     ['sack',     '#e8dcc0', '#c6b99b', '#8a7a5a'],
  bread:     ['loaf',     '#c89a52', '#a3763a', '#e8c890'],
  beer:      ['mug',      '#d8a63a', '#b0821f', '#f2e8d0'],
  wine:      ['bottle',   '#8a2f4a', '#5f1e33', '#c88aa0'],
  cloth:     ['cloth',    '#c8b498', '#a5947a', '#e2d5be'],
  leather:   ['hide',     '#8a5f33', '#6a4622', '#ab7d4d'],
  rope:      ['coil',     '#b8a06a', '#94804e', '#d6c496'],
  paper:     ['sheet',    '#e8e4d4', '#c4c0b0', '#9a968a'],

  // --- finished ----------------------------------------------------------
  tools:     ['tools',    '#b0b6c0', '#8a6a44', '#8a9099'],
  clothes:   ['shirt',    '#7a8ac0', '#5b6b9e', '#a8b6e0'],
  weapons:   ['sword',    '#c0c6d0', '#8a9099', '#8a6a44'],
  armor:     ['armor',    '#8a92a0', '#6a7280', '#c0c6d0'],
  jewelry:   ['gem',      '#f0d070', '#c9a63f', '#ffffff'],
  books:     ['books',    '#9a5a3a', '#3a5a8a', '#e8e4d4'],
  sails:     ['sail',     '#e0dcd0', '#b9b4a6', '#7a5a35'],
  medicine:  ['flask',    '#6ac0a0', '#48957a', '#dceee6'],
  spices:    ['bowl',     '#c07a3a', '#96591f', '#e8a45c'],

  // --- currency ----------------------------------------------------------
  coins:     ['coins',    '#f0c040', '#c69a20', '#ffe488'],
};

// Extra icons the bar needs that are not goods.
const UI_ICON = { __pop: ['person', '#8fb4e8', '#6f96cc', '#e2ecf9'] };

// ---------------------------------------------------------------------------
// Shapes. Each returns SVG body markup for a 24x24 viewBox.
// ---------------------------------------------------------------------------
const ICON_SHAPE = {
  log: (a, b, c) =>
    `<rect x="1.5" y="7.5" width="14" height="9" rx="1.6" fill="${a}"/>
     <rect x="1.5" y="7.5" width="14" height="3" rx="1.4" fill="${b}"/>
     <ellipse cx="15.8" cy="12" rx="4.2" ry="4.6" fill="${c}"/>
     <ellipse cx="15.8" cy="12" rx="2.6" ry="2.9" fill="none" stroke="${b}" stroke-width="1.1"/>
     <ellipse cx="15.8" cy="12" rx="1" ry="1.1" fill="${a}"/>`,
  planks: (a, b, c) =>
    `<rect x="2" y="6" width="19" height="3.6" rx="1" fill="${c}"/>
     <rect x="2.6" y="10.2" width="19" height="3.6" rx="1" fill="${a}"/>
     <rect x="2" y="14.4" width="19" height="3.6" rx="1" fill="${b}"/>`,
  rocks: (a, b, c) =>
    `<path d="M2 18l3.4-7 5.6-1.4 4.8 3.6L20 18z" fill="${a}"/>
     <path d="M2 18l3.4-7 4.6 7z" fill="${b}"/>
     <path d="M11 9.6l4.8 3.6-3.4 1.3z" fill="${c}"/>`,
  lump: (a, b, c) =>
    `<path d="M3 17c0-4 3-7 8-7s10 2.6 10 6.2c0 1.4-1 1.8-3 1.8H5c-1.4 0-2-.6-2-1z" fill="${a}"/>
     <path d="M3 17c0-2.4 1.2-4.4 3.2-5.6C5 13 4.4 15 4.4 17z" fill="${b}"/>
     <ellipse cx="12.5" cy="12.6" rx="3.4" ry="1.5" fill="${c}" opacity=".7"/>`,
  pile: (a, b, c) =>
    `<path d="M2 18l9-10 10 10z" fill="${a}"/>
     <path d="M11 8l4.6 5.2L2 18z" fill="${b}"/>
     <circle cx="9" cy="15" r="1" fill="${c}"/><circle cx="14" cy="16" r=".9" fill="${c}"/>`,
  ore: (a, b, c) =>
    `<path d="M2.5 17.5l3-7.5 6-2 5.5 4 4.5 5.5z" fill="${a}"/>
     <path d="M2.5 17.5l3-7.5 5 9z" fill="${b}"/>
     <path d="M9 11.5l3.6-1.2 2 3.2-3.4 1z" fill="${c}"/>
     <circle cx="16.5" cy="14.5" r="1.5" fill="${c}"/>
     <circle cx="7" cy="15.5" r="1.1" fill="${c}"/>`,
  chunks: (a, b, c) =>
    `<path d="M2.5 17l3-5 4.5-1 2 6z" fill="${a}"/>
     <path d="M11 17l2.5-6 5.5 1 2.5 5z" fill="${b}"/>
     <path d="M6 13.5l2.4-.6.6 1.8z" fill="${c}"/>
     <path d="M15 12.4l2.6.5.5 1.6z" fill="${c}"/>`,
  crystals: (a, b, c) =>
    `<path d="M6 18l3-8 3 8z" fill="${a}"/><path d="M9 10l3 8H9z" fill="${b}"/>
     <path d="M13 18l2.4-5.6L18 18z" fill="${a}"/><path d="M15.4 12.4L18 18h-2.6z" fill="${b}"/>
     <path d="M3 18l1.8-4 1.8 4z" fill="${c}"/>`,
  wheat: (a, b, c) =>
    `<path d="M11.2 20V7" stroke="${b}" stroke-width="1.6" fill="none"/>
     <path d="M11.2 7c2.6 0 3.8 1.6 3.8 3.4-2.6 0-3.8-1.6-3.8-3.4z" fill="${a}"/>
     <path d="M11.2 7c-2.6 0-3.8 1.6-3.8 3.4 2.6 0 3.8-1.6 3.8-3.4z" fill="${a}"/>
     <path d="M11.2 11.4c2.6 0 3.8 1.6 3.8 3.4-2.6 0-3.8-1.6-3.8-3.4z" fill="${a}"/>
     <path d="M11.2 11.4c-2.6 0-3.8 1.6-3.8 3.4 2.6 0 3.8-1.6 3.8-3.4z" fill="${a}"/>
     <circle cx="16.6" cy="8.4" r="1.6" fill="${c}"/>`,
  fish: (a, b, c) =>
    `<path d="M3 12c3-4 8-5 12-3.6 1.8.6 3 1.8 4 3.6-1 1.8-2.2 3-4 3.6C11 17 6 16 3 12z" fill="${a}"/>
     <path d="M19 12c1-1.8 1.4-1.8 2.6-3.4V15.4C20.4 13.8 20 13.8 19 12z" fill="${b}"/>
     <circle cx="7.4" cy="11" r="1.2" fill="${c}"/>
     <path d="M10 9.4c1.6 1.6 1.6 3.6 0 5.2" stroke="${b}" stroke-width="1" fill="none"/>`,
  meat: (a, b, c) =>
    `<path d="M6 16c-2-2-2-5.4.6-7.4C9.2 6.6 13 7 15.4 9.4s2.8 6.2.8 8.2-8.2.4-10.2-1.6z" fill="${a}"/>
     <path d="M8 14.4c-1.2-1.2-1.2-3.2.4-4.4 1.6-1.2 3.8-1 5.2.4z" fill="${b}" opacity=".6"/>
     <rect x="15.6" y="15.4" width="6.4" height="2.6" rx="1.3" fill="${c}"/>
     <circle cx="21" cy="15" r="1.8" fill="${c}"/><circle cx="21" cy="18.4" r="1.8" fill="${c}"/>`,
  fluff: (a, b, c) =>
    `<circle cx="8" cy="12" r="4.2" fill="${a}"/><circle cx="13" cy="9.6" r="4" fill="${a}"/>
     <circle cx="14.4" cy="14" r="4.2" fill="${a}"/><circle cx="10.4" cy="15.4" r="3.6" fill="${b}"/>
     <circle cx="17.6" cy="8.6" r="2.4" fill="${c}"/>`,
  hide: (a, b, c) =>
    `<path d="M6 5l3 2 6-.4 3-1.6 1.6 4-2 2.4.6 5.6-3.6 2-5.6-.4-3.4-2 .8-5.4L4.4 8.6z" fill="${a}"/>
     <path d="M9 7l6-.4-.6 10-4.8-.4z" fill="${b}" opacity=".55"/>
     <path d="M18 5l1.6 4-2 2.4z" fill="${c}"/>`,
  leaf: (a, b, c) =>
    `<path d="M12 20C7 17 5 12 7 6c6-1 10 2 11 7 .6 3.4-2 6-6 7z" fill="${a}"/>
     <path d="M8 7c4 2 7 6 8 11" stroke="${b}" stroke-width="1.3" fill="none"/>
     <path d="M13.6 5.6c2.6.6 4 2.4 4.4 4.6-2-.4-3.6-2-4.4-4.6z" fill="${c}"/>`,
  grapes: (a, b, c) =>
    `<circle cx="9" cy="12" r="2.6" fill="${a}"/><circle cx="14" cy="12" r="2.6" fill="${a}"/>
     <circle cx="11.5" cy="15.4" r="2.6" fill="${b}"/><circle cx="7" cy="16" r="2.4" fill="${b}"/>
     <circle cx="16" cy="16" r="2.4" fill="${b}"/><circle cx="11.5" cy="19" r="2.4" fill="${a}"/>
     <path d="M11.5 9.4V5.4" stroke="${c}" stroke-width="1.5" fill="none"/>
     <path d="M11.6 6c2.4-1.8 4.4-1.4 5 -.6-1 1.8-3 2.4-5 .6z" fill="${c}"/>`,
  cone: (a, b, c) =>
    `<path d="M12 4c3.4 2 5 5 5 8 0 3.4-2.2 6-5 8-2.8-2-5-4.6-5-8 0-3 1.6-6 5-8z" fill="${a}"/>
     <path d="M12 4c-3.4 2-5 5-5 8 0 3.4 2.2 6 5 8z" fill="${b}"/>
     <path d="M7.4 10h9M7.6 13.6h8.8" stroke="${c}" stroke-width="1" fill="none"/>`,
  bricks: (a, b, c) =>
    `<rect x="2" y="6" width="9" height="4.6" rx=".6" fill="${a}"/>
     <rect x="12" y="6" width="9" height="4.6" rx=".6" fill="${c}"/>
     <rect x="6.6" y="11.4" width="9" height="4.6" rx=".6" fill="${c}"/>
     <rect x="2" y="16.8" width="9" height="4.6" rx=".6" fill="${b}"/>
     <rect x="12" y="16.8" width="9" height="4.6" rx=".6" fill="${a}"/>`,
  ingot: (a, b, c) =>
    `<path d="M4 17.4l2.4-4.4h11.2l2.4 4.4z" fill="${a}"/>
     <path d="M6.4 13h11.2l-1 1.8H7.4z" fill="${c}"/>
     <path d="M4 17.4h16.4v2.2H4z" fill="${b}"/>
     <path d="M8 8.6l1.6-3h6.8l1.6 3z" fill="${a}" opacity=".85"/>`,
  pane: (a, b, c) =>
    `<rect x="4" y="4.5" width="16" height="15" rx="1.2" fill="${a}" opacity=".8"/>
     <rect x="4" y="4.5" width="16" height="15" rx="1.2" fill="none" stroke="${b}" stroke-width="1.4"/>
     <path d="M6 17.5L17 6.5" stroke="${c}" stroke-width="2" opacity=".8"/>
     <path d="M11 18.5L18.5 11" stroke="${c}" stroke-width="1.4" opacity=".6"/>`,
  sack: (a, b, c) =>
    `<path d="M7 9c0-1.6 1.4-2.4 5-2.4s5 .8 5 2.4c1.4 3 2 6 1.4 8.4-.4 1.6-2.6 2.4-6.4 2.4s-6-.8-6.4-2.4C5 15 5.6 12 7 9z" fill="${a}"/>
     <path d="M7 9c1.6 1 3 1.4 5 1.4S15.4 10 17 9" stroke="${b}" stroke-width="1.2" fill="none"/>
     <path d="M9.6 6.6l1.2-2.4h2.4l1.2 2.4z" fill="${c}"/>`,
  loaf: (a, b, c) =>
    `<path d="M3.5 15c0-4 3.6-7 8.5-7s8.5 3 8.5 7c0 2-1 3.2-2.6 3.2H6.1C4.5 18.2 3.5 17 3.5 15z" fill="${a}"/>
     <path d="M3.5 15c0-2.6 1.6-4.8 4-6-1 1.8-1.4 3.8-1.4 6z" fill="${b}"/>
     <path d="M8.6 9.6l1.6 2.8M12 8.8l1.6 2.8M15.2 9.8l1.5 2.6" stroke="${c}" stroke-width="1.4" fill="none"/>`,
  mug: (a, b, c) =>
    `<path d="M5 9h11v9.4c0 1.2-.8 2-2 2H7c-1.2 0-2-.8-2-2z" fill="${a}"/>
     <path d="M5 9h11v3H5z" fill="${c}"/>
     <path d="M16 11h2.4c1.6 0 2.6 1.2 2.6 2.8s-1 2.8-2.6 2.8H16z" fill="none" stroke="${b}" stroke-width="1.8"/>
     <path d="M5.6 7.4c1.6-1.6 3.4-1 5.2-1s3.6-.6 5.2 1z" fill="${c}"/>`,
  bottle: (a, b, c) =>
    `<path d="M10 3.6h4v4l2.4 3.4c.6.8.8 1.6.8 2.6v6c0 1.2-.8 2-2 2H8.8c-1.2 0-2-.8-2-2v-6c0-1 .2-1.8.8-2.6L10 7.6z" fill="${a}"/>
     <path d="M8.8 13.6h6.4v5.4H8.8z" fill="${b}"/>
     <rect x="9.6" y="2.2" width="4.8" height="2" rx=".8" fill="${c}"/>`,
  cloth: (a, b, c) =>
    `<path d="M3 8c3-2 6-2 9 0s6 2 9 0v4c-3 2-6 2-9 0s-6-2-9 0z" fill="${a}"/>
     <path d="M3 13c3-2 6-2 9 0s6 2 9 0v4c-3 2-6 2-9 0s-6-2-9 0z" fill="${b}"/>
     <path d="M3 8c3-2 6-2 9 0" stroke="${c}" stroke-width="1.2" fill="none"/>`,
  coil: (a, b, c) =>
    `<ellipse cx="12" cy="12" rx="9" ry="8" fill="none" stroke="${a}" stroke-width="2.6"/>
     <ellipse cx="12" cy="12" rx="5.4" ry="4.6" fill="none" stroke="${b}" stroke-width="2.4"/>
     <path d="M18 6.4c1.6-.6 2.8-.4 3.6.6" stroke="${c}" stroke-width="2" fill="none"/>`,
  sheet: (a, b, c) =>
    `<path d="M5 3.4h9.4L19 8v12.6H5z" fill="${a}"/>
     <path d="M14.4 3.4L19 8h-4.6z" fill="${b}"/>
     <path d="M7.6 11h8.4M7.6 14h8.4M7.6 17h5.4" stroke="${c}" stroke-width="1.2" fill="none"/>`,
  tools: (a, b, c) =>
    `<path d="M4 18.4l7-7" stroke="${b}" stroke-width="2.4" fill="none" stroke-linecap="round"/>
     <path d="M10 10.4l3.4-3.4 4.6 4.6-3.4 3.4z" fill="${a}"/>
     <path d="M17 4.6l3 3-2 2-3-3z" fill="${c}"/>
     <path d="M20 19.6l-5-5" stroke="${a}" stroke-width="2.4" fill="none" stroke-linecap="round"/>`,
  shirt: (a, b, c) =>
    `<path d="M8.4 3.6L12 6l3.6-2.4 5 2.6-2 4.4-2-1v10.8H6.4V9.6l-2 1-2-4.4z" fill="${a}"/>
     <path d="M8.4 3.6L12 6l3.6-2.4-1 2.6c-1.6 1.2-3.6 1.2-5.2 0z" fill="${c}"/>
     <path d="M6.4 14h11.2v6.4H6.4z" fill="${b}" opacity=".5"/>`,
  sword: (a, b, c) =>
    `<path d="M12.8 2.4l2.6 2.6-8.4 8.4-3 .4.4-3z" fill="${a}"/>
     <path d="M12.8 2.4l2.6 2.6-1.4 1.4-2.6-2.6z" fill="${b}"/>
     <path d="M4 16.6l3.4 3.4" stroke="${c}" stroke-width="2.6" fill="none" stroke-linecap="round"/>
     <path d="M15 14.4l5 5M17.6 12.6l2 2" stroke="${a}" stroke-width="2" fill="none" stroke-linecap="round"/>`,
  armor: (a, b, c) =>
    `<path d="M12 2.6l8 2.6v6.4c0 5-3.4 8.6-8 10.4-4.6-1.8-8-5.4-8-10.4V5.2z" fill="${a}"/>
     <path d="M12 2.6v19.4c-4.6-1.8-8-5.4-8-10.4V5.2z" fill="${b}"/>
     <path d="M12 7.4l3.4 1.2v3c0 2.2-1.4 3.8-3.4 4.6-2-.8-3.4-2.4-3.4-4.6v-3z" fill="${c}" opacity=".7"/>`,
  gem: (a, b, c) =>
    `<path d="M12 2.6l6.4 6-6.4 12.8L5.6 8.6z" fill="${a}"/>
     <path d="M12 2.6L5.6 8.6h12.8z" fill="${c}" opacity=".85"/>
     <path d="M12 21.4L5.6 8.6h6.4z" fill="${b}"/>`,
  books: (a, b, c) =>
    `<rect x="3.4" y="6" width="4.4" height="14" rx=".8" fill="${a}"/>
     <rect x="8.4" y="4.4" width="4.4" height="15.6" rx=".8" fill="${b}"/>
     <rect x="13.4" y="7.4" width="4.4" height="12.6" rx=".8" fill="${a}" opacity=".75"/>
     <rect x="4.4" y="8.4" width="2.4" height="1.4" fill="${c}"/>
     <rect x="9.4" y="7" width="2.4" height="1.4" fill="${c}"/>`,
  sail: (a, b, c) =>
    `<path d="M12 2.6v18" stroke="${c}" stroke-width="2" fill="none"/>
     <path d="M11 4c5 2.6 7.6 7 8 12.6H11z" fill="${a}"/>
     <path d="M13 4C8 6.6 5.4 11 5 16.6h8z" fill="${b}" opacity=".65"/>`,
  flask: (a, b, c) =>
    `<path d="M10 2.6h4v6l4.4 8.6c.8 1.6-.2 3.4-2 3.4H7.6c-1.8 0-2.8-1.8-2-3.4L10 8.6z" fill="${c}" opacity=".5"/>
     <path d="M7.2 15.4h9.6l1.6 3.2c.8 1.6-.2 3.4-2 3.4H7.6c-1.8 0-2.8-1.8-2-3.4z" fill="${a}"/>
     <rect x="9" y="1.4" width="6" height="2" rx=".8" fill="${b}"/>`,
  bowl: (a, b, c) =>
    `<path d="M3 12h18c0 5-4 8.4-9 8.4S3 17 3 12z" fill="${b}"/>
     <path d="M6 12c0-3 2.6-5 6-5s6 2 6 5z" fill="${a}"/>
     <circle cx="9.6" cy="10" r="1.2" fill="${c}"/><circle cx="14" cy="9.4" r="1.2" fill="${c}"/>`,
  coins: (a, b, c) =>
    `<ellipse cx="12" cy="17" rx="8.4" ry="3.4" fill="${b}"/>
     <ellipse cx="12" cy="14" rx="8.4" ry="3.4" fill="${a}"/>
     <ellipse cx="12" cy="11" rx="8.4" ry="3.4" fill="${c}"/>
     <ellipse cx="12" cy="10.6" rx="5" ry="1.9" fill="${a}" opacity=".55"/>`,
  person: (a, b, c) =>
    `<circle cx="12" cy="7" r="4" fill="${c}"/>
     <path d="M3.6 21c0-4.6 3.8-8.4 8.4-8.4s8.4 3.8 8.4 8.4z" fill="${a}"/>
     <path d="M12 12.6c2 0 3.9.7 5.4 2-1.5 1.3-3.4 2-5.4 2s-3.9-.7-5.4-2c1.5-1.3 3.4-2 5.4-2z" fill="${b}" opacity=".8"/>`,
};

// ---------------------------------------------------------------------------
// Returns an <svg> element for a resource (or a UI key such as __pop).
// ---------------------------------------------------------------------------
function resIconSvg(key, px) {
  const spec = RES_ICON[key] || UI_ICON[key];
  const size = px || 22;
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', size);
  svg.setAttribute('height', size);
  svg.setAttribute('class', 'resicon');
  svg.setAttribute('aria-hidden', 'true');
  if (!spec) {
    // never silently blank: an unstyled good still gets a visible marker
    const c = (RESOURCES[key] && RESOURCES[key].color) || '#999';
    svg.innerHTML = `<circle cx="12" cy="12" r="8" fill="${c}"/>`;
    return svg;
  }
  const fn = ICON_SHAPE[spec[0]];
  svg.innerHTML = fn ? fn(spec[1], spec[2], spec[3]) : '';
  return svg;
}

if (typeof module !== 'undefined') module.exports = { RES_ICON, ICON_SHAPE };
