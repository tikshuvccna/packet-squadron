# Agent mode: build the models yourself (for a GPT agent that can read this folder and run Blender)

Work in `E:\Tikshuv Games\packet-squadron\art`. Blender: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`.

1. Do ONLY the wave the user asked for (default: only `p02_fighter`, then stop and show the preview).
2. For each prompt file in `gpt-kit\prompts\`, write `incoming\<prompt_id>.py` exactly as the prompt says.
3. Check it with `python gpt-kit\check.py <prompt_id>`; previews and reports appear in `out\`.
4. Look at every preview image, improve, and repeat until all assets are OK and look excellent.
   Then run `python tools\sync_models.py` from `packet-squadron` to put the models into the game.
5. At most 3 models in progress at the same time. Do not edit anything inside `gpt-kit\`.

## Order
- wave 1: `p01_trainer` (1 assets)
- wave 1: `p02_fighter` (1 assets)
- wave 1: `p03_cockpit` (1 assets)
- wave 1: `p04_drones_basic` (2 assets)
- wave 1: `p05_ground_aa` (2 assets)
- wave 1: `p06_weapons` (8 assets)
- wave 1: `p07_airbase` (2 assets)
- wave 1: `p08_runway_kit` (7 assets)
- wave 1: `p09_pickups` (7 assets)
- wave 2: `p10_masada` (1 assets)
- wave 2: `p11_israel_city` (3 assets)
- wave 2: `p12_desert_village` (6 assets)
- wave 2: `p13_nature` (8 assets)
- wave 2: `p14_drones_advanced` (3 assets)
- wave 2: `p15_ground_targets` (5 assets)
- wave 2: `p16_sea_targets` (2 assets)
- wave 2: `p17_cargo_heli` (2 assets)
- wave 2: `p18_characters` (5 assets)
- wave 3: `p19_strike` (1 assets)
- wave 3: `p20_elite` (1 assets)
- wave 3: `p21_carrier` (1 assets)
- wave 3: `p22_boss` (1 assets)
- wave 3: `p23_pyramids` (3 assets)
- wave 3: `p24_nile` (4 assets)
- wave 3: `p25_eiffel` (1 assets)
- wave 3: `p26_paris_alps` (5 assets)
- wave 3: `p27_tower_bridge` (1 assets)
- wave 3: `p28_westminster_eye` (2 assets)
- wave 3: `p29_europe_city` (6 assets)
- wave 3: `p30_golden_gate` (1 assets)
- wave 3: `p31_hoover` (1 assets)
- wave 3: `p32_skyscrapers` (5 assets)
- wave 3: `p33_tokyo` (2 assets)
- wave 3: `p34_japan_land` (4 assets)
- wave 3: `p35_modern_city` (6 assets)
- wave 3: `p36_sea_air_civil` (6 assets)
- wave 3: `p37_hangar_menu` (7 assets)
- wave 2: `p38_delta` (1 assets)
- wave 2: `p39_twin` (1 assets)
- wave 3: `p40_swing` (1 assets)
- wave 3: `p41_vtol` (1 assets)
- wave 3: `p42_classic` (1 assets)
- wave 3: `p43_dubai` (3 assets)
- wave 3: `p44_sydney` (2 assets)
- wave 3: `p45_rome` (2 assets)
