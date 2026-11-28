# 3D model task: p26_paris_alps

You are an expert 3D hard-surface and environment artist who writes Blender Python. Build the 3D model(s) below for a
web flight game (Three.js) about a squadron that protects a computer network in the sky. The target look is
**realistic and beautiful**, like a polished modern flight game, not a toy, not blocky, not cartoonish.

## What to deliver
- ONE Python file named exactly `p26_paris_alps.py`, given to me as a downloadable file.
- It runs in **Blender 5.2**: `blender --background --factory-startup --python p26_paris_alps.py`
- It uses the helper library `fpkit.py` (attached). Read all of it first. Use only functions that exist in it, or write
  your own helpers with `bpy`, `bmesh`, `mathutils`, `math`, `random` (with a fixed seed) and `numpy`.
- No downloads, no external files, no add-ons, no `subprocess` or network code. Do not change `fpkit.py`.
- For each asset: `fp.reset()`, build, `fp.finish('<asset_id>')`. One function per asset.

## Fixed conventions
- Units are metres. Blender Z is up. The front / nose points to **+Y**. The right side is +X.
- Flying things, weapons and pickups: origin at the centre. Ground things, buildings, boats, characters: origin at the
  centre of the base with the lowest point at z = 0.
- Node names are a contract with the game code: spell them exactly as listed. Moving parts need correct pivots.
- Nodes whose names start with `Wreck`, `LOD1`, `Col_`, `Afterburner` are hidden by the game until needed.
- Materials: flat PBR through `fp.mat(name, '#hex', rough, metal, emit, alpha)`. At most 14 per asset.
  `Paint` and `Paint2` are recoloured by the game, `Glass` is glass, names starting with `Glow` are lights (give them emit).
- The game lights the model itself: no baked shadows, no lights or cameras in your script.

## Quality bar (this matters most)
1. Get proportions and silhouette right first. Study how the real thing (or the real class of thing) is built.
2. Use `loft`, `wing`, `fin`, `lathe`, `skin` for curved shapes. Boxes only for things that are really boxes, with bevels.
3. Add three levels of detail: large form, medium parts (intakes, frames, ledges), small accents (rivet strips, antennas,
   railings, lamps). Spend most of the triangle budget, never exceed it.
4. No gaps, floating parts, flickering overlapping faces or inside-out surfaces. Offset trim 1-3 cm from surfaces.
5. Use 4 to 10 materials with believable colour variation so it does not look flat.

## Content rules
- Original designs. No real military insignia, flags, brand names, logos or readable text.
- Enemies are unmanned machines. No injured people, no blood. No religious symbols. Clothing is modest.

## Check your work
If you can run Blender: run the script, open the preview sheet `out/<asset_id>.png`
(top row: front three-quarter, top view, straight front; bottom row: right side, rear three-quarter, straight rear),
look at it critically, and improve until every asset prints `FPKIT OK` AND looks excellent. Do at least two rounds.
In the straight front and rear views check mirror symmetry, floating parts, and openings (nozzles, intakes, doors).
If you cannot run Blender: re-read your code line by line against `fpkit.py` and check sizes and pivots by calculation.

## Reference images
- `refs/grp_paris.png` shows: `arc_triomphe`, `glass_pyramid`
- `refs/grp_alps.png` shows: `chalet`, `cable_pylon`, `cable_cabin`
If you have these images (files in the `art` folder, or attached to this chat), open them before modelling and compare
your preview against them. Follow them for silhouette, proportions, colour layout and character. Generated images can
contradict themselves between views: where they do, and wherever they disagree with the sizes, node names, conventions
or content rules in this prompt, this prompt wins. Without the images, build from the description.

## Notes for this group
A famous real landmark seen from a flying aircraft. It must be recognisable at once and have
accurate proportions and silhouette. Rich structure as geometry (lattice beams with `beam`, arches, window grids,
cornices, buttresses), instanced with `Builder.add` to stay efficient. Warm realistic colours.
Required extra nodes: 'LOD1' = a simplified copy (at most 12% of the triangles) at the same place, and collision
boxes 'Col_1', 'Col_2', ... (use fp.collision_box) that follow the solid parts and LEAVE OPEN every gap a plane
could fly through (under bridge decks, between towers, under arches).
No religious symbols, no statues of people or deities, no text or logos.

## Assets to build (5)
### `arc_triomphe`
Triumphal arch (relief panels as abstract framed blocks, no figures).
- Size (X width, Y length, Z height): **45.0 x 22.0 x 50.0 m** (within 20%)
- Triangle budget: **14000** (visible parts)
- Required nodes: `Body`, `LOD1`, `Col_1`, `Col_2`, `Col_3`
- Origin: base centre, lowest point z=0

### `glass_pyramid`
The Louvre glass pyramid with its metal diamond grid.
- Size (X width, Y length, Z height): **35.0 x 35.0 x 22.0 m** (within 20%)
- Triangle budget: **4000** (visible parts)
- Required nodes: `Body`, `LOD1`, `Col_1`
- Origin: base centre, lowest point z=0

### `chalet`
Swiss wooden chalet with balcony and wide roof.
- Size (X width, Y length, Z height): **11.0 x 13.0 x 9.0 m** (within 20%)
- Triangle budget: **1500** (visible parts)
- Required nodes: `Body`
- Origin: base centre, lowest point z=0

### `cable_pylon`
Steel cable-car pylon.
- Size (X width, Y length, Z height): **10.0 x 10.0 x 40.0 m** (within 20%)
- Triangle budget: **1500** (visible parts)
- Required nodes: `Body`, `Col_1`
- Origin: base centre, lowest point z=0

### `cable_cabin`
Red cable-car cabin with hanger arm.
- Size (X width, Y length, Z height): **3.5 x 4.5 x 4.0 m** (within 20%)
- Triangle budget: **900** (visible parts)
- Required nodes: `Body`
- Origin: centre of the object


Finish with the file and at most five short lines about anything you could not do.
