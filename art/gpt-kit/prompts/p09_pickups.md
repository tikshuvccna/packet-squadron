# 3D model task: p09_pickups

You are an expert 3D hard-surface and environment artist who writes Blender Python. Build the 3D model(s) below for a
web flight game (Three.js) about a squadron that protects a computer network in the sky. The target look is
**realistic and beautiful**, like a polished modern flight game, not a toy, not blocky, not cartoonish.

## What to deliver
- ONE Python file named exactly `p09_pickups.py`, given to me as a downloadable file.
- It runs in **Blender 5.2**: `blender --background --factory-startup --python p09_pickups.py`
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
- `refs/grp_pickups.png` shows: `ring_gate`, `pickup_repair`, `pickup_ammo`, `pickup_card`, `supply_crate`, `rescue_chute`
- `refs/router_gate.png` shows: `router_gate`
If you have these images (files in the `art` folder, or attached to this chat), open them before modelling and compare
your preview against them. Follow them for silhouette, proportions, colour layout and character. Generated images can
contradict themselves between views: where they do, and wherever they disagree with the sizes, node names, conventions
or content rules in this prompt, this prompt wins. Without the images, build from the description.



## Assets to build (7)
### `ring_gate`
Floating flight-training ring: segmented metal torus facing +Y with inner 'GlowBlue' strip as node Glow.
- Size (X width, Y length, Z height): **30.0 x 3.0 x 30.0 m** (within 20%)
- Triangle budget: **2500** (visible parts)
- Required nodes: `Body`, `Glow`
- Origin: centre of the object

### `router_gate`
Huge floating network gateway the plane flies through to travel between regions: two counter-rotating ring structures (Ring spins around Y), router-like antennas, 'GlowBlue' ports around the rim, a thin glowing Core disc in the opening. Collision only on the rim.
- Size (X width, Y length, Z height): **120.0 x 20.0 x 120.0 m** (within 20%)
- Triangle budget: **14000** (visible parts)
- Required nodes: `Body`, `Ring`, `Core`, `Col_1`, `Col_2`, `Col_3`, `Col_4`
- Origin: centre of the object

### `pickup_repair`
Floating repair crate with a green wrench emblem as geometry.
- Size (X width, Y length, Z height): **4.0 x 4.0 x 4.0 m** (within 20%)
- Triangle budget: **800** (visible parts)
- Required nodes: `Body`
- Origin: centre of the object

### `pickup_ammo`
Floating ammunition crate with yellow stripes.
- Size (X width, Y length, Z height): **4.0 x 4.0 x 4.0 m** (within 20%)
- Triangle budget: **800** (visible parts)
- Required nodes: `Body`
- Origin: centre of the object

### `pickup_card`
Hidden knowledge card: glowing 'GlowAmber' slab with circuit lines.
- Size (X width, Y length, Z height): **3.0 x 0.6 x 4.0 m** (within 20%)
- Triangle budget: **600** (visible parts)
- Required nodes: `Body`
- Origin: centre of the object

### `supply_crate`
Relief supply crate hanging under a round parachute.
- Size (X width, Y length, Z height): **6.0 x 6.0 x 9.0 m** (within 20%)
- Triangle budget: **2500** (visible parts)
- Required nodes: `Crate`, `Chute`
- Origin: centre of the object

### `rescue_chute`
Helmeted pilot with dark visor and full flight suit descending under a parachute.
- Size (X width, Y length, Z height): **7.0 x 7.0 x 9.0 m** (within 20%)
- Triangle budget: **3000** (visible parts)
- Required nodes: `Body`, `Chute`
- Origin: centre of the object


Finish with the file and at most five short lines about anything you could not do.
