# 3D model task: p08_runway_kit

You are an expert 3D hard-surface and environment artist who writes Blender Python. Build the 3D model(s) below for a
web flight game (Three.js) about a squadron that protects a computer network in the sky. The target look is
**realistic and beautiful**, like a polished modern flight game, not a toy, not blocky, not cartoonish.

## What to deliver
- ONE Python file named exactly `p08_runway_kit.py`, given to me as a downloadable file.
- It runs in **Blender 5.2**: `blender --background --factory-startup --python p08_runway_kit.py`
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
- `refs/grp_runway.png` shows: `runway_light`, `approach_light`, `windsock`, `fuel_truck`, `tow_tractor`, `boarding_ladder`, `field_tent`
If you have these images (files in the `art` folder, or attached to this chat), open them before modelling and compare
your preview against them. Follow them for silhouette, proportions, colour layout and character. Generated images can
contradict themselves between views: where they do, and wherever they disagree with the sizes, node names, conventions
or content rules in this prompt, this prompt wins. Without the images, build from the description.



## Assets to build (7)
### `runway_light`
Low runway edge lamp, material 'GlowAmber'.
- Size (X width, Y length, Z height): **0.4 x 0.4 x 0.5 m** (within 20%)
- Triangle budget: **150** (visible parts)
- Required nodes: `Body`
- Origin: base centre, lowest point z=0

### `approach_light`
Bar of approach lamps on two posts.
- Size (X width, Y length, Z height): **3.0 x 0.5 x 2.0 m** (within 20%)
- Triangle budget: **500** (visible parts)
- Required nodes: `Body`
- Origin: base centre, lowest point z=0

### `windsock`
Pole with striped orange-white sock; Sock pivots at the pole top.
- Size (X width, Y length, Z height): **3.5 x 1.0 x 6.0 m** (within 20%)
- Triangle budget: **600** (visible parts)
- Required nodes: `Body`, `Sock`
- Origin: base centre, lowest point z=0

### `fuel_truck`
Airfield tanker truck, friendly yellow.
- Size (X width, Y length, Z height): **2.8 x 9.0 x 3.2 m** (within 20%)
- Triangle budget: **5000** (visible parts)
- Required nodes: `Body`
- Origin: base centre, lowest point z=0

### `tow_tractor`
Low aircraft tow tractor.
- Size (X width, Y length, Z height): **2.2 x 4.0 x 1.8 m** (within 20%)
- Triangle budget: **2500** (visible parts)
- Required nodes: `Body`
- Origin: base centre, lowest point z=0

### `boarding_ladder`
Cockpit access ladder on wheels.
- Size (X width, Y length, Z height): **1.2 x 3.0 x 3.0 m** (within 20%)
- Triangle budget: **800** (visible parts)
- Required nodes: `Body`
- Origin: base centre, lowest point z=0

### `field_tent`
Canvas field shelter with open front.
- Size (X width, Y length, Z height): **6.0 x 8.0 x 3.5 m** (within 20%)
- Triangle budget: **1000** (visible parts)
- Required nodes: `Body`
- Origin: base centre, lowest point z=0


Finish with the file and at most five short lines about anything you could not do.
