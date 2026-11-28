# 3D model task: p02_fighter

You are an expert 3D hard-surface and environment artist who writes Blender Python. Build the 3D model(s) below for a
web flight game (Three.js) about a squadron that protects a computer network in the sky. The target look is
**realistic and beautiful**, like a polished modern flight game, not a toy, not blocky, not cartoonish.

## What to deliver
- ONE Python file named exactly `p02_fighter.py`, given to me as a downloadable file.
- It runs in **Blender 5.2**: `blender --background --factory-startup --python p02_fighter.py`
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
- `refs/plane_fighter.png` shows: `plane_fighter`
If you have these images (files in the `art` folder, or attached to this chat), open them before modelling and compare
your preview against them. Follow them for silhouette, proportions, colour layout and character. Generated images can
contradict themselves between views: where they do, and wherever they disagree with the sizes, node names, conventions
or content rules in this prompt, this prompt wins. Without the images, build from the description.

## Notes for this group
Aircraft rules (very important, the player looks at this model for hours):
- Fuselage with `loft` using at least 14 sections; a clear nose, cockpit hump, intakes and tail. No tube-with-wings look.
- Wings and tail with `wing` / `fin` (airfoil sections), correct sweep, dihedral and wing-root blending.
- Moving parts are separate nodes whose pivot lies ON the hinge line. `axis` runs along the hinge toward +X
  (for rudders: toward +Z). Cut them out of the wing outline (build the fixed wing narrower), do not overlap two surfaces.
- AileronL/R, FlapL/R, ElevatorL/R (if the design has all-moving tailplanes or canards, those nodes are them).
- GearF / GearL / GearR: strut + wheels + door, pivot at the top attachment, modelled in the DOWN position.
  The lowest point of the model is the bottom of the wheels. Origin stays at the fuselage centre.
- Canopy: separate node, material 'Glass' (alpha 0.35). Under it a seat and a pilot with helmet and dark visor
  (part of Body).
- Empties: Gun_1 (cannon muzzle), Hardpoint_1..4 (under-wing weapon points, 1 and 2 left, 3 and 4 right),
  Trail_L / Trail_R (wing tips), Exhaust_1 (and Exhaust_2 if twin engine), Cam_cockpit (pilot eye position).
- Materials: 'Paint' (main body), 'Paint2' (accent areas: tail, wing tips, nose band), 'Glass', 'Metal', 'DarkMetal',
  'Rubber', 'GlowRed', 'GlowGreen' (wing-tip lights).
- Detail as geometry: panel strips, intake lips, nozzle petals, antennas, pitot tube, vents, access hatches.
- Original design. Realistic like a real aircraft of this class, but NOT a copy of a specific real type,
  and no flags, roundels, text or brand marks.

## Assets to build (1)
### `plane_fighter`
Single-engine agile interceptor: blended wing body, cropped delta wing with leading-edge extensions, chin air intake, bubble canopy, one tall tail fin, ventral strakes. Node Afterburner = flame cone behind the nozzle, material 'GlowBlue' (the game hides it until boost). Blue-grey Paint, deep blue Paint2.
- Size (X width, Y length, Z height): **10.5 x 15.5 x 4.8 m** (within 20%)
- Triangle budget: **30000** (visible parts)
- Required nodes: `Body`, `Canopy`, `AileronL`, `AileronR`, `ElevatorL`, `ElevatorR`, `FlapL`, `FlapR`, `GearF`, `GearL`, `GearR`, `Gun_1`, `Hardpoint_1`, `Hardpoint_2`, `Hardpoint_3`, `Hardpoint_4`, `Trail_L`, `Trail_R`, `Cam_cockpit`, `Exhaust_1`, `Rudder`, `Afterburner`
- Origin: centre of the object


Finish with the file and at most five short lines about anything you could not do.
