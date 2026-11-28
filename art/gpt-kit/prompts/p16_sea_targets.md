# 3D model task: p16_sea_targets

You are an expert 3D hard-surface and environment artist who writes Blender Python. Build the 3D model(s) below for a
web flight game (Three.js) about a squadron that protects a computer network in the sky. The target look is
**realistic and beautiful**, like a polished modern flight game, not a toy, not blocky, not cartoonish.

## What to deliver
- ONE Python file named exactly `p16_sea_targets.py`, given to me as a downloadable file.
- It runs in **Blender 5.2**: `blender --background --factory-startup --python p16_sea_targets.py`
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
- `refs/grp_ships_enemy.png` shows: `gunboat`, `drone_ship`
If you have these images (files in the `art` folder, or attached to this chat), open them before modelling and compare
your preview against them. Follow them for silhouette, proportions, colour layout and character. Generated images can
contradict themselves between views: where they do, and wherever they disagree with the sizes, node names, conventions
or content rules in this prompt, this prompt wins. Without the images, build from the description.

## Notes for this group
Unmanned hostile ground / sea machines of the malware swarm: graphite and rust-grey with
'GlowPurple' sensors, no people, no flags. Every target also has a node 'Wreck' at the same place: the destroyed
version (collapsed, charred 'Burnt' material, bent parts). The game hides 'Wreck' until the target is hit.
Rotating parts are separate nodes: 'Yaw' turns around Z, 'Pitch' (child of Yaw) turns around X,
muzzles are empties named Muzzle_1, Muzzle_2 (children of Pitch).

## Assets to build (2)
### `gunboat`
Unmanned patrol boat with a front turret.
- Size (X width, Y length, Z height): **8.0 x 30.0 x 10.0 m** (within 20%)
- Triangle budget: **7000** (visible parts)
- Required nodes: `Base`, `Yaw`, `Pitch`, `Muzzle_1`, `Wreck`
- Origin: centre in X and Y; z=0 is the waterline (the hull may go below it)

### `drone_ship`
Large unmanned drone-carrier ship with a flat launch deck.
- Size (X width, Y length, Z height): **40.0 x 180.0 x 35.0 m** (within 20%)
- Triangle budget: **15000** (visible parts)
- Required nodes: `Base`, `Yaw`, `Pitch`, `Muzzle_1`, `WeakPoint_1`, `WeakPoint_2`, `Wreck`, `Col_1`
- Origin: centre in X and Y; z=0 is the waterline (the hull may go below it)


Finish with the file and at most five short lines about anything you could not do.
