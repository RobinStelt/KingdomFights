---
name: tree-pass
description: Overhaul the Age-of-Kingdoms vegetation props (trees, bushes, felled wood) to low-poly grove standard — research the real species, model it by hand in tools/blender_props.py, render the variant sheet, wire the kind in and verify it in the browser at game size. Use when asked to rework trees, add tree species or a felled tree, or bring the forest "up to the buildings' level".
---

# Tree pass

Buildings got their pass; the forest is still two shapes (`conifer`,
`broadleaf`) stamped across the whole map. A tree pass fixes that species by
species. The reference look is a low-poly grove: flat-shaded, faceted crowns
in a few clear tones, no leaf cards, no billboards — polycount is free in
Blender, only readability at 24-45 px costs anything.

**Start a pass with a single species**, on its own, and take it all the way.
That first tree is where the shared bark/branch/leaf toolkit and the asset
plumbing get their shape, and it is the sample the user signs off on before
anything else is built to match it. Only after it is approved do the remaining
species go in batches of three to four.

A batch is finished when it is rendered, wired, green in the tests and seen in
the browser. Never leave a batch half-done to start the next one.

## 0. Delegate the batch — do this every time

Props live in `tools/blender_props.py`, and every iteration means reading
Python, running Blender and looking at PNGs. None of that needs to sit in the
orchestrator's context, and the user cares about token cost here.

So: **for each batch, spawn one subagent** (`Agent`, `subagent_type:
"general-purpose"`, `run_in_background: true`) and hand it Sections 1–4 below
verbatim plus the species in this batch.

- One subagent per batch, not per species — the batch shares
  `tools/blender_props.py`, and parallel subagents editing it race each other.
  This repo is not a worktree checkout, so sequential is the only safe order.
- Only the Section 5 report re-enters your context. Relay it as-is; do not
  re-open the PNGs or the diff. If something looks wrong, `SendMessage` the
  subagent instead of redoing its work.
- Tools to grant up front: `Read, Edit, Write, Bash, WebSearch, WebFetch,
  Glob, Grep` plus the `mcp__blender__*` tools.

## 1. Research first

Two searches per species and at least one real photo. You are hunting for the
one feature that names the tree from across a field, because that is all that
survives at tile size:

- birch: chalk-white bark with black lenticel scars, thin drooping twigs, crown
  starts high on a slender trunk
- oak: short heavy trunk, gnarled boughs spreading wider than the tree is tall
- pine vs spruce: pine is bare orange trunk with the crown only at the top,
  spruce is a cone of tiers reaching almost to the ground
- poplar: a narrow column, height ~5x width
- willow: leans over water, crown falls *below* the branch line

Write the finding into the code as a comment where it drove a decision. If the
research changed nothing about the model, you have not looked hard enough.

## 2. Model it by hand — down to branches and leaves

Each species gets its own `build_*` function in `tools/blender_props.py` and an
entry in `PROPS` (`key: (builder, variant_count)`). `rng(seed)` gives the
deterministic per-variant jitter — every number that differs between variants
comes from it, never from the clock.

**The bar is the buildings, not the old prop code.** Four faceted blobs on a
tube is what we had and it is not good enough. Polycount is free; only
readability at 24-45 px costs anything. A tree that earns this pass has:

- **A real branch hierarchy.** Trunk -> 3-6 primary limbs that leave the trunk
  at the species' own angle -> secondary branches off those -> visible twigs at
  the ends. Limbs taper along their length and kink; a limb that is a straight
  cylinder of constant radius reads as a broomstick.
- **Leaves are alpha leaf cards, not geometry lumps.** This is how the
  reference asset does it and it is what the user asked for: a texture of real,
  serrated leaves on a transparent background, mapped onto small planes hung
  along the twigs. Faceted lumps read as popcorn no matter how many you make.
  The sprite render is offline, so alpha in the material costs nothing at
  runtime — the sheet already ships with transparency. Make sure the material
  actually blends the alpha (and that the cards are double-sided / not
  shadow-casting solid squares), and that no card shows a visible rectangular
  edge in the render.
- **The leaf texture is an asset you generate**, once, with the leaf shape of
  the species — birch's small doubly-serrated ovals differ from an oak's lobed
  blade. Keep the leaves large enough in the texture that one card carries 3-8
  readable leaves at sprite resolution.
- **Cards still hang in clusters, not a few big lobes.** 30-80 leaf
  clumps hung on the *ends of the branches*, so the canopy outline is ragged
  and light gets through it. If the crown could exist without the branches, the
  branches are decoration and the tree looks like a lollipop.
- **Leaf-scale detail where the camera can see it.** The outer clumps get a few
  individual faceted leaves on their silhouette edge so the outline is not a
  smooth arc. Inner leaves are wasted — spend them on the top and the +X/-Y
  faces.
- **Depth in the canopy.** Clusters vary in tone by height and by how much of
  the crown is above them; a canopy in one flat green is a bush.

## 2b. Textures, not flat colours

Flat `mat()` colours are why the first pass looked like plastic. Every trunk,
limb and canopy surface goes through `tex_mat(name, kind, rgb)` from
`tools/buildings/materials.py`, and the tree kinds live there like every other
procedural texture in this project.

- Reusing `'darkwood'`/`'thatch'` for all bark is the bug, not the fix. Add
  bark kinds in `materials.py` with the same node-graph style as the masonry
  kinds already there: **birch** (near-white base, dark horizontal lenticel
  dashes, papery peel), **ridged** (deep vertical furrows — oak, ash, poplar),
  **scaly plate** (pine's orange plates over a darker ground), **smooth grey**
  (beech). Bark needs a bump/height output, not just a colour: the furrows have
  to catch the light or the trunk is a painted tube.
- Canopy foliage gets a mottled leaf kind — noise-broken two-tone green with
  bump, so a clump has lit and shaded leaves inside it instead of one fill.
- **A texture has a scale.** Bark furrows sized for a 4 m trunk turn a twig
  into a barber pole. Set the scale per part, not once per species.
- Autumn/seasonal tints are a colour input to the same leaf kind, never a
  separate flat material.

Variants (4-5 per species) differ in **height, lean, branch layout and crown
shape**, not in tint. `render_sheet` mirrors them into a second row, so that is
8-10 looks per sheet.

**Silhouette still decides the species.** Trunk-to-crown ratio, branch angle
and crown outline are what separate a birch from an oak at 32 px. Two species
that differ only in leaf tint are one species.

Also: root flare and litter at the base (a trunk ending in a clean cylinder on
flat ground floats), the camera sees the **+X and -Y** faces, and scale checks
go against a known unit — a villager is ~1.7 m, game trees run 3.5-6 m so they
do not swallow the buildings.

Iterate live via Blender MCP, not by relaunching headless Blender:
`node tools/blender.js --gui tools/blender_show.py -- <key>` once in the
background, then `mcp__blender__execute_blender_code` to rebuild just the one
builder, `mcp__blender__get_viewport_screenshot` to look, and
`mcp__blender__get_object_info` for exact dimensions. Two or three iterations
per species is normal; for the first species of a pass, expect more, because
that is where the shared branch/leaf/bark toolkit gets its shape.

## 3. Felled and dead wood

Props are variant sheets, not animations — nothing here moves. The felled tree
is a normal `PROPS` key whose variants are *stages*, not shapes: fresh stump
with a bright cut face, trunk lying beside it, cut logs, brash. The cut face is
the readable detail — pale, flat, facing the camera, with visible growth rings
(that is a texture, not a colour).

A dead standing snag counts as a species: bare forked branches with the full
hierarchy still visible, grey bark peeling off in patches.

## 3b. Trees live in their own asset folder

Trees are not units. Their sheets go to `assets/trees/` with their own
`manifest.json`, not into `assets/units/`:

- `tools/blender_props.py` writes tree keys to `assets/trees/`; deposits and
  berries stay where they are unless the batch says otherwise.
- The client needs its own loader alongside `Sprites`/`UnitSprites` in
  `src/render_sprites.js` (same shape, `base: 'assets/trees/'`), and
  `propCell` in `src/render_wildlife.js` must read tree kinds from it.
- `build.js` and `tools/convert_webp.py` walk all of `assets/`, so a new folder
  is picked up with no change there — but check `test/browser.js` and the
  preload lists for hardcoded `assets/units` paths.
- Delete the stale `assets/units/prop_<tree>.png` files you replaced. Two
  copies of a sheet in two folders is how the wrong one ends up shipped.

## 4. Wire and verify

```bash
blender --background --factory-startup --python tools/blender_props.py -- <key> [<key>...]
node build.js && npm test
```

Then wire the kind in. `src/render_scene.js` currently picks the sheet with

```js
const kind = n.type === 'tree' && (n.id & 3) === 0 ? 'treeleaf' : n.type;
```

Replace that with a lookup over the species list keyed off `n.id` (stable per
node, never off the clock), keep `tree` as the fallback name so an unrendered
sheet still falls through to `drawTree` in `src/render_wildlife.js`, and give
species mixes a plausible distribution — a forest is one or two dominant
species with the rest scattered, not ten in equal parts.

Then **look at the PNG** (`assets/units/prop_<key>.png`) against the reference
photo, and look at it in the browser at a couple of zoom levels. Checklist:

- Can you name the species from the silhouette alone, with the colour off?
- Downscale the cell to the manifest's `cw`/`ch` and look at *that*. A tree
  that only reads at 4x does not exist in the game.
- Does it sit on its tile, or float / sink?
- Do the variants actually differ, or is it the same tree nudged?
- Stand a stretch of forest next to the existing trees: does the new species
  read as a different tree, or as the old one recoloured?
- Do trunks stay visible where they meet the crown? A crown that eats its own
  trunk turns the tree into a bush.

If anything fails, fix it and re-render — do not ship a sheet you have a doubt
about. `--manifest-only` re-measures cells for sheets already on disk.

## 5. Report

The only part that re-enters the parent's context — keep it tight:

- Per species: the research finding that changed the model, the mistake caught
  in the preview, and what is still generic.
- Per species: one line saying what tells it apart at tile size.
- Confirm the batch was seen in the browser.
- Test/build status (pass/fail, and why if fail).
- Nothing else — no code dumps, no iteration transcript.
