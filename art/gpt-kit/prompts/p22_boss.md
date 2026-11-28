# 3D model task: p22_boss

You are an expert 3D hard-surface and environment artist who writes Blender Python. Build the 3D model(s) below for a
web flight game (Three.js) about a squadron that protects a computer network in the sky. The target look is
**realistic and beautiful**, like a polished modern flight game, not a toy, not blocky, not cartoonish.

## What to deliver
- ONE Python file named exactly `p22_boss.py`, given to me as a downloadable file.
- It runs in **Blender 5.2**: `blender --background --factory-startup --python p22_boss.py`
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
- `refs/boss_mothership.png` shows: `boss_mothership`
If you have these images (files in the `art` folder, or attached to this chat), open them before modelling and compare
your preview against them. Follow them for silhouette, proportions, colour layout and character. Generated images can
contradict themselves between views: where they do, and wherever they disagree with the sizes, node names, conventions
or content rules in this prompt, this prompt wins. Without the images, build from the description.

## Notes for this group
These are UNMANNED hostile machines run by the malware swarm: no cockpit, no windows, no people.
Dark graphite hulls, one readable accent colour ('GlowPurple' sensor eyes), silhouettes that are recognisably
different from each other from 500 m away. Believable engineering (intakes, control surfaces, sensor turrets),
a little insect or sea-creature character, never cute and never gory.

## Assets to build (1)
### `boss_mothership`
Gigantic flying drone mothership of the malware swarm: layered manta-crab silhouette, four glowing weak point generators on pylons, armoured Core that is revealed when they are destroyed, two turret mounts (Yaw_1, Yaw_2 each with its Muzzle), launch bays.
- Size (X width, Y length, Z height): **90.0 x 70.0 x 24.0 m** (within 20%)
- Triangle budget: **40000** (visible parts)
- Required nodes: `Body`, `Core`, `WeakPoint_1`, `WeakPoint_2`, `WeakPoint_3`, `WeakPoint_4`, `Yaw_1`, `Yaw_2`, `Muzzle_1`, `Muzzle_2`, `Bay_1`, `Bay_2`, `Wreck`
- Origin: centre of the object


Finish with the file and at most five short lines about anything you could not do.
