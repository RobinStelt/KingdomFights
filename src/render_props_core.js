// ---------------------------------------------------------------------------
// render_props_core.js - the PROPS registry shared by every render_props_*.js
// module.
//
// A prop draws one piece of visual evidence: a smoking chimney, a turning
// windmill, an anvil being struck, a winding frame over a mine shaft. Several
// of them read the building's production status, so an idle workshop visibly
// stops working -- the kiln goes dark, the sails stand still, the smoke stops.
// ---------------------------------------------------------------------------
'use strict';

const PROPS = {};
function P(name, fn) { PROPS[name] = fn; }

const busy = (b) => !b.status || b.status === 'ok';
