# 3D model task: p46_crew

You are an expert 3D hard-surface and environment artist who writes Blender Python. Build the 3D model(s) below for a
web flight game (Three.js) about a squadron that protects a computer network in the sky. The target look is
**realistic and beautiful**, like a polished modern flight game, not a toy, not blocky, not cartoonish.

## What to deliver
- ONE Python file named exactly `p46_crew.py`, given to me as a downloadable file.
- It runs in **Blender 5.2**: `blender --background --factory-startup --python p46_crew.py`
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

## Notes for this group
The squadron crew as FULL STANDING FIGURES (head to shoes), front toward +Y, standing relaxed on the floor of a hangar,
arms down or one hand holding a small prop. `Head` is a separate node pivoting at the neck; everything else is `Body`.
They are the SAME four people as the busts in `incoming/p18_characters.py`: read that approved script first and reuse its
head, face, hair, headgear, headset and colours (copy the functions you need into your file: it must run on its own), so
that each person is recognisable beside their portrait. Natural adult proportions (about 7 heads tall), smooth lofted
limbs with elbows, knees, hands with a thumb and fingers grouped, shoes with soles. No stiff cylinders, no mannequin
look, no gaps at shoulders, hips, wrists or neck.
Modest clothing: long sleeves and high necklines on everyone. The women wear a loose uniform jacket and a long skirt
reaching the ankles; the men a loose flight suit or work coveralls with long trousers. No insignia, letters or flags.

## Assets to build (4)
### `crew_commander`
The squadron commander (a woman, as in `char_commander`): dark blue-grey uniform jacket, long skirt, headset, cap, the
amber collar tab, a tablet held in one hand. Height about 1.72 m.
### `crew_mechanic`
The mechanic (as in `char_mechanic`): work coveralls, tool belt, a spanner in one hand. Height about 1.78 m.
### `crew_radio`
The radio operator (as in `char_radio`): uniform, large headset, a small radio handset. Height about 1.70 m.
### `crew_wingman`
The wingman (as in `char_wingman`): flight suit with vest, helmet held under one arm if the helmet can be shown that way
without hiding the face, otherwise worn as in the bust. Height about 1.74 m.

Each asset: size within about 0.7 m wide and 0.5 m deep, at most 12,000 triangles (aim for about 10,000).
