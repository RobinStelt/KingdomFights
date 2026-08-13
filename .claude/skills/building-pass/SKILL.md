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
  ask: `Read, Edit, Write, Bash, WebSearch, WebFetch, Glob, Grep`.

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

Since render time doesn't cost anything here, don't try to get the geometry
right by reasoning about numbers alone — render, look, adjust, re-render. Two
or three iterations per building is normal, not a sign something went wrong.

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

- Does the door read? Is it on a visible face?
- Does it sit on its tiles, or float / sink?
- Do the moving layers line up with the body, and does the loop close?
- Next to its neighbours, is it obviously *this* building, not a generic shed
  wearing its texture?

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
- Confirm each building in the batch was seen in the browser — do not claim a
  batch is done without having seen it.
- Test/build status (pass/fail, and why if fail).
- Nothing else — no code dumps, no full render descriptions, no transcript of
  the iteration loop.
