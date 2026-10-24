---
name: building-pass
description: Overhaul a batch of Age-of-Kingdoms buildings to the standard the mill set — research the real structure, model it by hand in Blender, give it moving layers, wire it in and verify it in the browser. Use when asked to rework buildings, add building animations, or bring a building "up to the mill's level".
---

# Building pass

The mill is the benchmark. Everything below is what it actually took to get
there, in the order it has to happen. Do **not** skip the research step and do
**not** skip looking at the render — both were where every real mistake got
caught.

Work in batches of three to five buildings. A batch is finished when it is
rendered, wired, green in the tests and seen in the browser. Never leave a
batch half-done to start the next one.

## 0. Delegate the batch — do this every time

`tools/blender_buildings.py` is ~5500 lines (~265KB). Reading it, editing it,
and eyeballing renders from the orchestrator thread burns tokens on every line
and every PNG for no benefit — none of that detail needs to sit in the
top-level conversation. Render time is free; orchestrator context is not.

So: **for each batch, spawn one subagent** (`Agent`, `subagent_type:
"general-purpose"`) and hand it Sections 1–4 below verbatim as its prompt,
plus the list of buildings in this batch. Do the research, modeling, animating
and rendering *inside that subagent* — it reads the big file, runs Blender,
looks at the PNGs, iterates. None of that touches your context.

- One subagent per batch, not per building — buildings in a batch share
  `blender_buildings.py`, and parallel subagents editing the same file race
  each other. Run the batch's subagent, wait for it, then move to the next
  batch.
- This repo is not a git worktree checkout, so there is no isolation between
  subagents either — sequential is the only safe order.
- Run it with `run_in_background: true`. Nothing else useful happens while it
  works, but backgrounding still lets the user interject if they want to
  redirect before it finishes, and keeps your context free of its tool calls.
- The subagent's report (Section 5) is the *only* thing that should reach your
  context. Relay it to the user as-is — do not re-open the PNGs or the diff
  yourself to double-check; that defeats the point. If something in the report
  is worrying, send the subagent a follow-up via `SendMessage` instead of
  redoing its work.
- Give the subagent the full tool set it needs up front so it doesn't have to
  ask: `Read, Edit, Write, Bash, WebSearch, WebFetch, Glob, Grep`, plus the
  `mcp__blender__*` tools (see Section 2) for the modeling loop.

## 1. Research first

Look up how the thing was actually built and how it actually worked. Two or
three searches per building, and pull at least one real photo or diagram —
`WebFetch`/image search, not just prose. What you are hunting for is the
detail that makes it *that* building and not a shed with a sign on it:

- the mill: reed-thatched cap shaped like an upturned boat (never shingles),
  lattice sails with cloth over the inner two thirds, a gallery to wind it from
- Grime's Graves: flint was cut with shed red-deer antler picks, one tine left
- Draved Wood: a polished stone axe shatters if swung like a steel one

Write the finding into the code as a comment where it drove a decision. If the
research changed nothing about the model, you have not looked hard enough.
Keep the reference image/description in mind for step 4 — you'll compare the
render against it, not just against a general impression of "looks fine."

## 2. Model it by hand

Generic shapes from `LOOK` are the floor, not the goal. A building that earns
this pass gets an entry in `HAND_BUILT` in `tools/blender_buildings.py` and its
own builder function, because the generic path cannot give it the anchor points
its moving parts need.

Rules learned the hard way:

- **Box helpers take half extents.** A number that reads like a width is twice
  the width. Check with the measuring tool before believing a render.
- **`tube` closes a rounded end with a hemisphere of its own radius.** On a
  wide ring that dome is enormous — it is what swallowed the villager's head.
  Taper the last rings or pass `round1=False`.
- **Nest parts, do not stack them.** A hair ball as big as the skull hides the
  head; a cap over that hides the hair. Each layer sits *on* the one below and
  is pushed back clear of the face.
- **A texture has a scale.** Wood grain on a 4 cm shaft is a barber pole.
- **Tone carries the silhouette at 24-45 px.** If coat, sleeves and collar are
  one beige, the whole thing reads as a plank whatever its geometry.
- **Real things are worn, not clean.** Vary roughness/tint between adjacent
  boards or stones instead of one flat material; weather the roofline, dirty
  the base where it meets the ground. Uniform material on every face is the
  fastest way to look like a placeholder.
- **Check scale against a known unit**, not by eye: a door is ~2m tall, a
  person ~1.7m. If the door dwarfs the villager or vice versa, the geometry is
  wrong even if the render "looks okay" in isolation.
- The camera sees the **+X and −Y** faces. Anything on the other two is wasted.

Give it the clutter that says what happens there: flour sacks and a cart at the
mill, firewood at the bakery, drying racks at the fishing hut. Doors are real
recesses with jambs, a lintel and a sill, on a face the camera can see.

Don't try to get the geometry right by reasoning about numbers alone — build,
look, adjust, rebuild. Two or three iterations per building is normal, not a
sign something went wrong.

**Iterate live via Blender MCP, not by relaunching headless Blender each
time.** The project's `.mcp.json` registers a `blender` MCP server
(`uvx blender-mcp`) that talks to a running Blender GUI over `localhost:9876`.
One-time human setup (already done once per machine): the `blender-mcp`
add-on installed and enabled in Blender's preferences — it auto-starts its
server on every Blender launch after that, no manual "Connect" click needed.

Loop:

1. Start Blender once, in the background, on the building you're working on:
   `node tools/blender.js --gui tools/blender_show.py -- <key>` with
   `run_in_background: true` (it's a GUI process — a foreground Bash call
   would just hang). Leave it running for the whole building, not per
   iteration.
2. After each edit to the builder function in `tools/blender_buildings.py`,
   use `mcp__blender__execute_blender_code` to clear the scene and rebuild
   just that one function — re-running `blender_show.py`'s `build()` logic
   for the key you're on is enough; you do not need to reload the whole
   module from disk unless you changed something other Python already
   imported holds a stale reference to.
3. Use `mcp__blender__get_viewport_screenshot` to look at the result instead
   of round-tripping a full headless render — this is the fast "render, look,
   adjust" cycle from the paragraph above.
4. `mcp__blender__get_object_info` gives you exact dimensions to check against
   the known-unit rule (door ≈ 2 m, person ≈ 1.7 m) without eyeballing.

This loop is for shaping geometry quickly. It does not replace Section 4's
headless render — that's what actually produces the sprite sheet the game
ships (correct camera, lighting, frame count, layer isolation), and is the
only render that counts for the checklist. Close the Blender GUI process
once you move to Section 4 or the next building.

## 3. Animate what moves

Moving parts render as **separate transparent layers over the still body**,
through the same camera and the same framing, so the client composites them
with a plain `drawImage` at the same anchor. Register them in `ANIM`:

```python
ANIM = {'mill': [('sails', 16, 1.20, mill_sails),
                 ('miller', 20, 7.00, mill_miller)]}
```

- Every layer image must contain **only** that layer. `render_one` sets
  `hide_render` on the body for the layer passes — leave that alone. Without it
  the second layer's copy of the body paints over the first.
- Frame the sprite across **every frame of every layer at once**, or a sail is
  clipped halfway through its turn. `render_one` already builds all of them to
  measure and throws them away again.
- Exploit symmetry. A four-fold sail cross only needs 16 frames over 90°.
- Two kinds of movement earn their frames: the machine (sails, a wheel, a
  hammer) and a person doing the work. The person is what makes a building look
  inhabited; give them a real task with a beginning and an end — fetch, carry,
  set down, walk back.

## 4. Wire and verify

```bash
node tools/export_looks.js                    # catalogue -> looks.json
blender --background --factory-startup --python tools/blender_buildings.py -- <key>
node build.js && npm test
```

Then **look at the PNG** (`assets/buildings/<key>.png`), compare it side by
side against the reference from step 1, and then look at it in the browser at
a couple of zoom levels. Every proportion error in this project survived the
sheet and died at the preview. Checklist in the browser:

- **Name every object in the sprite.** Point at each thing and say what it is.
  Anything you cannot name is noise, and the player will not name it either.
  This is the test the archery range failed: two green domes that were meant
  to be turf butts, an unidentifiable rack, and a bench — only the bench read.
- Does the door read? Is it on a visible face?
- Does it sit on its tiles, or float / sink? Does every roof actually *touch*
  its walls or posts? A floating roof is invisible in the code and obvious in
  the render — check it in the viewport, not by reasoning about z-values.
- Do the moving layers line up with the body, and does the loop close?
- Next to its neighbours, is it obviously *this* building, not a generic shed
  wearing its texture?
- Is there a composition, or objects scattered on an oversized ground plane
  with dead space between them? Related things belong near each other along
  the visible diagonal, connected by what the place actually does — a worn
  path, a work line, a fence.

**Check it at in-game size, not just at 4x.** Downscale the body PNG to the
manifest's `sw`/`sh` and look at *that*. An object that only reads zoomed in
does not exist in the game. Small, low-contrast detail is worse than no
detail: prefer fewer, larger, high-contrast shapes, and give each object a
tone that separates it from whatever is behind it. One instantly-readable
detail (arrows stuck in a butt, a curved bow on a rack) beats five vague ones.

If anything on the checklist fails, fix it and re-render — do not ship a
render you have a doubt about. `manifest.json` carries `apex` as **pixels
above the footprint centre** — the pennant and the occlusion silhouette both
read it. If a full re-render is not wanted, `--manifest-only` measures cells
and rebuilds the manifest for sheets already on disk.

## 5. Report

This is what the subagent hands back to the orchestrator — keep it tight,
this is the only part that re-enters the parent's context:

- Per building: the research finding that changed the model, the mistake
  caught in the preview, and what is still generic.
- Per building, **one line naming every object in the sprite**, so the user
  can check that list against what they actually see. If you cannot write
  that list, the building is not done.
- Confirm each building in the batch was seen in the browser — do not claim a
  batch is done without having seen it.
- Test/build status (pass/fail, and why if fail).
- Nothing else — no code dumps, no full render descriptions, no transcript of
  the iteration loop.
