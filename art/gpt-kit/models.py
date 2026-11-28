"""The model list of the flight game. make_prompts.py turns it into prompts and specs.json.

A(id, (width_x, length_y, height_z), triangle_budget, nodes, description, ground=True)
A size value of 0 means "not checked".
"""


def A(aid, size, tris, nodes, desc, ground=True):
    return dict(id=aid, size=list(size), tris=tris, nodes=nodes.split(), desc=desc, ground=ground)


PLANE = ('Body Canopy AileronL AileronR ElevatorL ElevatorR FlapL FlapR GearF GearL GearR '
         'Gun_1 Hardpoint_1 Hardpoint_2 Hardpoint_3 Hardpoint_4 Trail_L Trail_R Cam_cockpit Exhaust_1 ')

AIRCRAFT_NOTES = """Aircraft rules (very important, the player looks at this model for hours):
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
  and no flags, roundels, text or brand marks."""

DRONE_NOTES = """These are UNMANNED hostile machines run by the malware swarm: no cockpit, no windows, no people.
Dark graphite hulls, one readable accent colour ('GlowPurple' sensor eyes), silhouettes that are recognisably
different from each other from 500 m away. Believable engineering (intakes, control surfaces, sensor turrets),
a little insect or sea-creature character, never cute and never gory."""

GROUND_NOTES = """Unmanned hostile ground / sea machines of the malware swarm: graphite and rust-grey with
'GlowPurple' sensors, no people, no flags. Every target also has a node 'Wreck' at the same place: the destroyed
version (collapsed, charred 'Burnt' material, bent parts). The game hides 'Wreck' until the target is hit.
Rotating parts are separate nodes: 'Yaw' turns around Z, 'Pitch' (child of Yaw) turns around X,
muzzles are empties named Muzzle_1, Muzzle_2 (children of Pitch)."""

LANDMARK_NOTES = """A famous real landmark seen from a flying aircraft. It must be recognisable at once and have
accurate proportions and silhouette. Rich structure as geometry (lattice beams with `beam`, arches, window grids,
cornices, buttresses), instanced with `Builder.add` to stay efficient. Warm realistic colours.
Required extra nodes: 'LOD1' = a simplified copy (at most 12% of the triangles) at the same place, and collision
boxes 'Col_1', 'Col_2', ... (use fp.collision_box) that follow the solid parts and LEAVE OPEN every gap a plane
could fly through (under bridge decks, between towers, under arches).
No religious symbols, no statues of people or deities, no text or logos."""

SCENERY_NOTES = """Scenery that the game repeats thousands of times: keep it light and clean, readable from the air.
Windows as inset geometry or alternating material strips, roofs with detail (units, rails, tiles).
No text, no logos, no religious symbols, no people."""


def P(pid, wave, title_he, assets, notes='', brief=''):
    return dict(id=pid, wave=wave, title=title_he, assets=assets, notes=notes, brief=brief)


PROMPTS = [
    # ============================== wave 1: first playable prototype
    P('p01_trainer', 1, 'מטוס אימון (המטוס הראשון של השחקן)', [
        A('plane_trainer', (10.5, 10.5, 4.0), 30000, PLANE + 'Rudder Prop',
          'Two-seat tandem turboprop military trainer: long bubble canopy, low straight-tapered wing, five-blade '
          'propeller with spinner as node Prop (pivot on the spin axis, it rotates around Y), tricycle gear. '
          'Friendly livery: warm white Paint with orange Paint2.', ground=False)], AIRCRAFT_NOTES),
    P('p02_fighter', 1, 'מטוס קרב מהיר (יירוט)', [
        A('plane_fighter', (10.5, 15.5, 4.8), 30000, PLANE + 'Rudder Afterburner',
          'Single-engine agile interceptor: blended wing body, cropped delta wing with leading-edge extensions, '
          'chin air intake, bubble canopy, one tall tail fin, ventral strakes. Node Afterburner = flame cone behind '
          "the nozzle, material 'GlowBlue' (the game hides it until boost). Blue-grey Paint, deep blue Paint2.",
          ground=False)], AIRCRAFT_NOTES),
    P('p03_cockpit', 1, 'תא הטייס (מבט מבפנים)', [
        A('cockpit', (1.5, 2.2, 1.4), 30000,
          'Frame Panel Stick Throttle Screen_Radar Screen_Left Screen_Right Hud_Glass Cam_cockpit',
          'Interior of a modern single-seat cockpit seen from the pilot eye. Origin at the pilot eye point '
          '(Cam_cockpit empty at 0,0,0), instrument panel about 0.7 m ahead (+Y) and below. Canopy frame arch, glare '
          'shield, three display screens made with Builder.screen (each its own node, the game draws on them), '
          'physical switches, knobs, gauges, side consoles, Stick and Throttle as separate nodes pivoting at their '
          "base, a transparent HUD combiner glass Hud_Glass (material 'Glass'), the pilot's knees and gloved hands "
          'are NOT included. Keep the forward view open and wide.', ground=False)]),
    P('p04_drones_basic', 1, 'רחפני אויב בסיסיים', [
        A('drone_mosquito', (3.0, 3.2, 1.0), 3500, 'Body Muzzle_1 Exhaust_1',
          'Tiny fast swarm drone: needle nose, swept X wings, pusher fan.', ground=False),
        A('drone_wasp', (8.0, 8.5, 2.2), 8000, 'Body AileronL AileronR Muzzle_1 Muzzle_2 Exhaust_1',
          'The standard enemy fighter drone: forward-swept wings, V tail, faceted nose with sensor eyes.',
          ground=False)], DRONE_NOTES),
    P('p05_ground_aa', 1, 'תותחי נ"מ ומשגר טילים', [
        A('aa_turret', (5.0, 6.0, 4.0), 5000, 'Base Yaw Pitch Muzzle_1 Muzzle_2 Wreck',
          'Twin-barrel automatic anti-air turret on an armoured pedestal with ammo drums and a small tracking dish.'),
        A('sam_truck', (3.2, 10.0, 4.0), 8000, 'Base Yaw Pitch Muzzle_1 Muzzle_2 Wreck',
          'Unmanned 8-wheel launcher vehicle (no cab windows) with a tilting box of four missile tubes. '
          'Base = chassis and wheels.')], GROUND_NOTES),
    P('p06_weapons', 1, 'טילים, פצצות, רקטות ומיכל דלק', [
        A('msl_air', (0.6, 3.0, 0.6), 900, 'Body Exhaust_1', 'Slim air-to-air homing missile with canard fins.', False),
        A('msl_ground', (0.8, 2.6, 0.8), 900, 'Body Exhaust_1', 'Thicker air-to-ground missile with a glass seeker.', False),
        A('rocket_pod', (0.45, 2.0, 0.45), 1200, 'Body Muzzle_1', 'Cylindrical pod with visible rocket tube openings.', False),
        A('rocket', (0.25, 1.4, 0.25), 400, 'Body Exhaust_1', 'Small unguided rocket with folding fins open.', False),
        A('bomb_standard', (0.7, 2.4, 0.7), 700, 'Body', 'Streamlined bomb with box tail fins, yellow band.', False),
        A('bomb_guided', (0.9, 2.8, 0.9), 1100, 'Body', 'Guided bomb with seeker nose and larger steering fins.', False),
        A('bomb_emp', (0.8, 2.0, 0.8), 1200, 'Body',
          "Sci-fi electro-magnetic pulse bomb: rounded capsule with copper coils and 'GlowBlue' rings.", False),
        A('drop_tank', (0.9, 5.0, 0.9), 600, 'Body', 'External fuel tank with small fins.', False)],
        'Every weapon points along +Y, origin at its centre. They must read clearly from the chase camera.'),
    P('p07_airbase', 1, 'בסיס האוויר: מגדל פיקוח והאנגר', [
        A('control_tower', (14.0, 14.0, 32.0), 8000, 'Body RadarDish Col_1',
          "Airfield control tower: concrete shaft, wide glass cab ('Glass'), railing, antennas, rotating RadarDish."),
        A('hangar', (40.0, 35.0, 14.0), 10000, 'Body DoorL DoorR Col_1 Col_2 Col_3',
          'Arched aircraft hangar with the open side facing +Y, two sliding doors modelled open, interior ribs, '
          'floor markings, lamps. Collision boxes cover walls and roof only, the entrance stays open.')]),
    P('p08_runway_kit', 1, 'ציוד מסלול ורכבי שדה', [
        A('runway_light', (0.4, 0.4, 0.5), 150, 'Body', "Low runway edge lamp, material 'GlowAmber'."),
        A('approach_light', (3.0, 0.5, 2.0), 500, 'Body', 'Bar of approach lamps on two posts.'),
        A('windsock', (3.5, 1.0, 6.0), 600, 'Body Sock', 'Pole with striped orange-white sock; Sock pivots at the pole top.'),
        A('fuel_truck', (2.8, 9.0, 3.2), 5000, 'Body', 'Airfield tanker truck, friendly yellow.'),
        A('tow_tractor', (2.2, 4.0, 1.8), 2500, 'Body', 'Low aircraft tow tractor.'),
        A('boarding_ladder', (1.2, 3.0, 3.0), 800, 'Body', 'Cockpit access ladder on wheels.'),
        A('field_tent', (6.0, 8.0, 3.5), 1000, 'Body', 'Canvas field shelter with open front.')]),
    P('p09_pickups', 1, 'טבעות טיסה, איסופים ושער הניתוב', [
        A('ring_gate', (30.0, 3.0, 30.0), 2500, 'Body Glow',
          "Floating flight-training ring: segmented metal torus facing +Y with inner 'GlowBlue' strip as node Glow.", False),
        A('router_gate', (120.0, 20.0, 120.0), 14000, 'Body Ring Core Col_1 Col_2 Col_3 Col_4',
          'Huge floating network gateway the plane flies through to travel between regions: two counter-rotating ring '
          "structures (Ring spins around Y), router-like antennas, 'GlowBlue' ports around the rim, a thin glowing "
          'Core disc in the opening. Collision only on the rim.', False),
        A('pickup_repair', (4.0, 4.0, 4.0), 800, 'Body', "Floating repair crate with a green wrench emblem as geometry.", False),
        A('pickup_ammo', (4.0, 4.0, 4.0), 800, 'Body', 'Floating ammunition crate with yellow stripes.', False),
        A('pickup_card', (3.0, 0.6, 4.0), 600, 'Body', "Hidden knowledge card: glowing 'GlowAmber' slab with circuit lines.", False),
        A('supply_crate', (6.0, 6.0, 9.0), 2500, 'Crate Chute', 'Relief supply crate hanging under a round parachute.', False),
        A('rescue_chute', (7.0, 7.0, 9.0), 3000, 'Body Chute',
          'Helmeted pilot with dark visor and full flight suit descending under a parachute.', False)]),

    # ============================== wave 2: first full region (Israel) + lesson 17
    P('p10_masada', 2, 'מצדה: חורבות המבצר', [
        A('masada_ruins', (180.0, 400.0, 14.0), 22000, 'Body LOD1 Col_1',
          'The ancient fortress ruins that stand on the flat top of Masada: perimeter casemate walls following a '
          'boat-shaped outline, storerooms, the three-terrace northern palace (at the +Y end, stepping DOWN below '
          'z=0 is not allowed: build the terraces upward from z=0), cisterns. Sandstone colours. The mountain itself '
          'is made by the game, do not model it.')], LANDMARK_NOTES),
    P('p11_israel_city', 2, 'תל אביב ונמל חיפה', [
        A('tlv_towers', (170.0, 140.0, 185.0), 18000, 'Body LOD1 Col_1 Col_2 Col_3',
          'The three famous Tel Aviv towers (round, triangular and square floor plans, different heights) on a shared '
          'low podium. No signs.'),
        A('port_crane', (35.0, 90.0, 70.0), 7000, 'Body LOD1 Col_1 Col_2', 'Giant ship-to-shore container crane, boom toward +Y.'),
        A('container_stack', (24.0, 12.0, 13.0), 1500, 'Body', 'Stacked shipping containers in several colours.')], LANDMARK_NOTES),
    P('p12_desert_village', 2, 'יישוב מדברי ומלון בים המלח', [
        A('house_desert_a', (10.0, 10.0, 7.0), 1200, 'Body', 'Flat-roof stone house with solar water heater.'),
        A('house_desert_b', (14.0, 10.0, 8.0), 1500, 'Body', 'Two-storey house with pergola.'),
        A('house_desert_c', (8.0, 14.0, 6.0), 1200, 'Body', 'Long low house with courtyard.'),
        A('water_tower', (10.0, 10.0, 24.0), 1500, 'Body', 'Mushroom-shaped concrete water tower.'),
        A('resort_hotel', (60.0, 24.0, 40.0), 3500, 'Body', 'White stepped lakeside hotel with balconies.'),
        A('salt_formation', (20.0, 20.0, 3.0), 900, 'Body', 'Cluster of white salt crystal mounds.')], SCENERY_NOTES),
    P('p13_nature', 2, 'עצים וסלעים', [
        A('tree_palm', (7.0, 7.0, 10.0), 900, 'Body', 'Date palm with curved fronds.'),
        A('tree_olive', (7.0, 7.0, 6.0), 900, 'Body', 'Gnarled olive tree.'),
        A('tree_pine', (6.0, 6.0, 14.0), 700, 'Body', 'Tall pine.'),
        A('tree_broadleaf', (10.0, 10.0, 12.0), 900, 'Body', 'Round broadleaf tree.'),
        A('tree_blossom', (9.0, 9.0, 9.0), 900, 'Body', 'Pink blossom tree.'),
        A('rock_a', (8.0, 7.0, 5.0), 400, 'Body', 'Desert boulder with layered strata.'),
        A('rock_b', (14.0, 10.0, 12.0), 600, 'Body', 'Tall sandstone pillar.'),
        A('rock_c', (6.0, 6.0, 3.0), 300, 'Body', 'Grey alpine rock.')], SCENERY_NOTES),
    P('p14_drones_advanced', 2, 'רחפנים מתקדמים: אס, מפציץ, ספינת שיבוש', [
        A('drone_hornet', (9.0, 10.0, 2.5), 9000, 'Body AileronL AileronR Muzzle_1 Muzzle_2 Exhaust_1 Exhaust_2',
          'Elite ace drone: twin engine, canards, predatory striped nose, clearly more dangerous than the Wasp.', False),
        A('drone_manta', (24.0, 12.0, 3.5), 9000, 'Body BayDoor Muzzle_1 Exhaust_1 Exhaust_2',
          'Slow flying-wing bomber drone shaped like a manta ray, belly bay door node.', False),
        A('drone_jellyfish', (18.0, 18.0, 26.0), 9000, 'Body Dish WeakPoint_1 WeakPoint_2 WeakPoint_3',
          'Floating jammer airship like a mechanical jellyfish: domed envelope, hanging antenna tentacles, rotating '
          'Dish, three glowing weak points.', False)], DRONE_NOTES),
    P('p15_ground_targets', 2, 'מטרות קרקע: שיבוש, מכ"ם, מפעל רחפנים', [
        A('jammer_tower', (10.0, 10.0, 35.0), 7000, 'Body Emitter Wreck Col_1',
          "Lattice jamming tower with spinning Emitter crown glowing 'GlowPurple'."),
        A('radar_station', (14.0, 14.0, 16.0), 6000, 'Body Dish Wreck Col_1', 'Radar with a large rotating parabolic Dish.'),
        A('drone_factory', (40.0, 60.0, 16.0), 10000, 'Body Door Wreck Col_1',
          'Armoured drone hangar-factory with launch rails and vents.'),
        A('fuel_depot', (25.0, 20.0, 10.0), 4000, 'Body Wreck Col_1', 'Cluster of fuel tanks and pipes behind a low wall.'),
        A('malware_core', (20.0, 20.0, 24.0), 9000, 'Body Core WeakPoint_1 WeakPoint_2 Wreck Col_1',
          "Server-rack citadel of the malware: black monolith racks around a floating 'GlowPurple' Core.")], GROUND_NOTES),
    P('p16_sea_targets', 2, 'ספינות אויב (לא מאוישות)', [
        A('gunboat', (8.0, 30.0, 10.0), 7000, 'Base Yaw Pitch Muzzle_1 Wreck',
          'Unmanned patrol boat with a front turret.', 'water'),
        A('drone_ship', (40.0, 180.0, 35.0), 15000, 'Base Yaw Pitch Muzzle_1 WeakPoint_1 WeakPoint_2 Wreck Col_1',
          'Large unmanned drone-carrier ship with a flat launch deck.', 'water')], GROUND_NOTES),
    P('p17_cargo_heli', 2, 'מטוס תובלה (ליווי) ומסוק חילוץ', [
        A('plane_cargo', (40.0, 34.0, 12.0), 18000, 'Body Prop_1 Prop_2 Prop_3 Prop_4 RampDoor',
          'Four-engine high-wing transport plane that the player escorts. Friendly white and sky blue. Each Prop_n '
          'spins around Y. Origin at fuselage centre, gear up.', False),
        A('heli_rescue', (14.0, 17.0, 5.0), 12000, 'Body Rotor TailRotor',
          'Orange rescue helicopter; Rotor spins around Z, TailRotor around X.', False)],
        "Friendly aircraft. Materials 'Paint', 'Paint2', 'Glass', 'Metal', 'DarkMetal'. Original designs, no markings."),
    P('p18_characters', 2, 'חמש דמויות: ארבע בטייסת והנבל (לתדריכים)', [
        A('char_commander', (0.6, 0.45, 0.9), 8000, 'Body Head Visor',
          'Squadron commander: calm older officer, headset, head covering, high-collar uniform jacket.'),
        A('char_mechanic', (0.6, 0.45, 0.9), 8000, 'Body Head Visor',
          'Cheerful chief mechanic: work cap, round goggles pushed up (Visor), overalls over long sleeves.'),
        A('char_radio', (0.6, 0.45, 0.9), 8000, 'Body Head Visor',
          'Radio operator: large headphones, glasses (Visor), cardigan with high neckline, head covering.'),
        A('char_wingman', (0.6, 0.45, 0.9), 8000, 'Body Head Visor',
          'Young competitive wingman: flight helmet with tinted Visor, flight suit, scarf.'),
        A('char_static', (0.7, 0.5, 0.9), 8000, 'Body Head Visor',
          "The villain 'Static', the mind of the malware swarm: a floating non-human machine head made of shifting "
          "angular shards, one wide 'GlowPurple' eye band (Visor), trailing cables instead of shoulders.")],
        "Stylised-realistic busts from the waist up, front toward +Y, Head is a separate node pivoting at the neck. "
        'These are NEW characters: each has its own face shape, build, colours and silhouette, recognisable even as '
        'a small icon. The four humans look like real aviation people; the villain is clearly not human. '
        'Modest clothing with long sleeves and high necklines. Warm, expressive faces built from smooth lofted shapes. '
        'No real people, no insignia.'),

    # ============================== wave 3: the rest of the world
    P('p19_strike', 3, 'מטוס תקיפה (פצצות כבדות)', [
        A('plane_strike', (17.0, 16.0, 5.0), 30000, PLANE + 'RudderL RudderR Hardpoint_5 Hardpoint_6 Exhaust_2',
          'Sturdy twin-engine ground-attack aircraft: straight thick wings, twin tails, engine pods high on the rear '
          'fuselage, many weapon points, six-barrel nose cannon. Olive-sand Paint, dark Paint2.', False)], AIRCRAFT_NOTES),
    P('p20_elite', 3, 'מטוס העל (פרס אחרון)', [
        A('plane_elite', (14.0, 19.0, 5.0), 30000, PLANE + 'RudderL RudderR Afterburner Exhaust_2',
          'Futuristic stealth fighter: faceted blended body, diamond wings, canted twin tails, twin flat nozzles, '
          "Afterburner node ('GlowBlue'). Midnight Paint with gold Paint2.", False)], AIRCRAFT_NOTES),
    P('p21_carrier', 3, 'נושאת המטוסים של הטייסת', [
        A('carrier', (75.0, 300.0, 55.0), 30000,
          'Body Radar Wire_1 Wire_2 Wire_3 Wire_4 Catapult_1 Catapult_2 Spawn Col_1 Col_2',
          'Friendly aircraft carrier, flat flight deck at exactly z=18 with angled landing strip, '
          'deck markings and lights as geometry, island superstructure on the right side. Empties: Wire_1..4 across '
          'the landing strip near the stern (-Y), Catapult_1..2 near the bow, Spawn on the deck. Col_1 = deck slab, '
          'Col_2 = island.', 'water')]),
    P('p22_boss', 3, 'הבוס: מלכת הסטטיק (ספינת אם)', [
        A('boss_mothership', (90.0, 70.0, 24.0), 40000,
          'Body Core WeakPoint_1 WeakPoint_2 WeakPoint_3 WeakPoint_4 Yaw_1 Yaw_2 Muzzle_1 Muzzle_2 Bay_1 Bay_2 Wreck',
          'Gigantic flying drone mothership of the malware swarm: layered manta-crab silhouette, four glowing weak '
          'point generators on pylons, armoured Core that is revealed when they are destroyed, two turret mounts '
          '(Yaw_1, Yaw_2 each with its Muzzle), launch bays.', False)], DRONE_NOTES),
    P('p23_pyramids', 3, 'מצרים: הפירמידות', [
        A('pyramid_great', (230.0, 230.0, 139.0), 12000, 'Body LOD1 Col_1 Col_2 Col_3',
          'Great Pyramid with stepped stone courses and worn top. Collision boxes stacked to follow the slope.'),
        A('pyramid_second', (215.0, 215.0, 143.0), 12000, 'Body LOD1 Col_1 Col_2 Col_3',
          'Second pyramid with the smooth casing still on its peak.'),
        A('pyramid_small', (105.0, 105.0, 65.0), 6000, 'Body LOD1 Col_1 Col_2', 'Smaller pyramid with an entrance notch.')],
        LANDMARK_NOTES),
    P('p24_nile', 3, 'קהיר והנילוס', [
        A('cairo_tower', (30.0, 30.0, 187.0), 14000, 'Body LOD1 Col_1', 'Cairo Tower: lattice-patterned cylinder with a lotus-shaped top.'),
        A('felucca', (5.0, 15.0, 17.0), 1200, 'Body', 'Traditional Nile sailing boat with a tall lateen sail.', 'water'),
        A('house_nile_a', (12.0, 12.0, 9.0), 1200, 'Body', 'Mud-brick riverside house.'),
        A('house_nile_b', (16.0, 12.0, 14.0), 1500, 'Body', 'Brick apartment block with rooftop details.')], LANDMARK_NOTES),
    P('p25_eiffel', 3, 'פריז: מגדל אייפל', [
        A('eiffel_tower', (125.0, 125.0, 330.0), 40000, 'Body LOD1 Col_1 Col_2 Col_3 Col_4 Col_5 Col_6',
          'The Eiffel Tower with real lattice structure, four curved legs, the great arches (open: a plane can fly '
          'through the base), three platforms and the antenna.')], LANDMARK_NOTES),
    P('p26_paris_alps', 3, 'שער הניצחון, פירמידת הזכוכית והאלפים', [
        A('arc_triomphe', (45.0, 22.0, 50.0), 14000, 'Body LOD1 Col_1 Col_2 Col_3',
          'Triumphal arch (relief panels as abstract framed blocks, no figures).'),
        A('glass_pyramid', (35.0, 35.0, 22.0), 4000, 'Body LOD1 Col_1', 'The Louvre glass pyramid with its metal diamond grid.'),
        A('chalet', (11.0, 13.0, 9.0), 1500, 'Body', 'Swiss wooden chalet with balcony and wide roof.'),
        A('cable_pylon', (10.0, 10.0, 40.0), 1500, 'Body Col_1', 'Steel cable-car pylon.'),
        A('cable_cabin', (3.5, 4.5, 4.0), 900, 'Body', 'Red cable-car cabin with hanger arm.', False)], LANDMARK_NOTES),
    P('p27_tower_bridge', 3, 'לונדון: גשר המגדל', [
        A('tower_bridge', (244.0, 28.0, 65.0), 35000, 'Body LOD1 BasculeL BasculeR Col_1 Col_2 Col_3 Col_4',
          'Tower Bridge spanning along X: two Gothic-style stone towers, high walkways, blue-and-white suspension '
          'chains, two lifting road leaves as nodes BasculeL / BasculeR (pivot at their hinges). Open gaps under the '
          'walkways and under the deck.')], LANDMARK_NOTES),
    P('p28_westminster_eye', 3, 'לונדון: ביג בן, הפרלמנט וגלגל הענק', [
        A('westminster', (260.0, 80.0, 98.0), 35000, 'Body LOD1 Col_1 Col_2 Col_3',
          'The Palace of Westminster river facade with the Elizabeth Tower (Big Ben, clock faces with hands, no '
          'numerals needed) at the +X end and the square tower at the -X end.'),
        A('london_eye', (130.0, 35.0, 135.0), 20000, 'Body Wheel LOD1 Col_1',
          'Giant observation wheel with capsules; Wheel rotates around Y, A-frame support in Body.')], LANDMARK_NOTES),
    P('p29_europe_city', 3, 'בתי עיר אירופית', [
        A('euro_house_a', (12.0, 10.0, 14.0), 1500, 'Body', 'Brick terraced house with chimneys.'),
        A('euro_house_b', (20.0, 14.0, 20.0), 2000, 'Body', 'Paris-style stone block with dark mansard roof.'),
        A('euro_house_c', (14.0, 14.0, 24.0), 1800, 'Body', 'Corner building with turret.'),
        A('euro_office', (24.0, 20.0, 36.0), 2000, 'Body', 'Modern glass office block.'),
        A('clock_hall', (30.0, 18.0, 22.0), 2500, 'Body', 'Market hall with a small clock gable.'),
        A('stone_bridge', (80.0, 12.0, 12.0), 2500, 'Body Col_1', 'Three-arch stone river bridge along X.')], SCENERY_NOTES),
    P('p30_golden_gate', 3, 'סן פרנסיסקו: גשר שער הזהב', [
        A('golden_gate', (900.0, 32.0, 200.0), 35000, 'Body LOD1 Col_1 Col_2 Col_3',
          'Golden Gate Bridge along X (length compressed for the game): two art-deco orange towers, main cables, '
          'many vertical hangers, truss deck about 55 m above z=0. Col_1/Col_2 = towers, Col_3 = deck.')], LANDMARK_NOTES),
    P('p31_hoover', 3, 'ארה"ב: סכר הובר', [
        A('hoover_dam', (380.0, 200.0, 220.0), 22000, 'Body LOD1 Col_1 Col_2',
          'The curved concrete arch dam spanning along X with four intake towers, road on the crest and power houses '
          'at the foot. The canyon is made by the game.')], LANDMARK_NOTES),
    P('p32_skyscrapers', 3, 'ניו יורק: גורדי שחקים', [
        A('sky_deco_spire', (60.0, 60.0, 380.0), 12000, 'Body LOD1 Col_1 Col_2', 'Art-deco setback skyscraper with a tall spire.'),
        A('sky_crown', (45.0, 45.0, 300.0), 10000, 'Body LOD1 Col_1', 'Art-deco tower with a stacked metal sunburst crown.'),
        A('sky_glass_a', (50.0, 40.0, 260.0), 5000, 'Body LOD1 Col_1', 'Tapering blue glass tower.'),
        A('sky_glass_b', (40.0, 40.0, 190.0), 4000, 'Body LOD1 Col_1', 'Twisting glass tower.'),
        A('sky_brick', (50.0, 35.0, 110.0), 4000, 'Body LOD1 Col_1', 'Brick high-rise with rooftop water tank.')], LANDMARK_NOTES),
    P('p33_tokyo', 3, 'טוקיו: מגדל טוקיו וגשר הקשת', [
        A('tokyo_tower', (80.0, 80.0, 333.0), 30000, 'Body LOD1 Col_1 Col_2 Col_3 Col_4 Col_5',
          'Red-and-white lattice Tokyo Tower with two observation decks, open between the legs.'),
        A('rainbow_bridge', (800.0, 32.0, 126.0), 25000, 'Body LOD1 Col_1 Col_2 Col_3',
          'White two-deck suspension bridge along X (compressed), deck about 50 m above z=0.')], LANDMARK_NOTES),
    P('p34_japan_land', 3, 'יפן: טירה, רכבת מהירה ובתים', [
        A('japan_castle', (55.0, 45.0, 50.0), 20000, 'Body LOD1 Col_1',
          'White multi-tier Japanese castle keep (Himeji style) on a stone base, sweeping grey roofs.'),
        A('bullet_train', (3.5, 80.0, 4.5), 8000, 'Car_1 Car_2 Car_3', 'Three-car high-speed train along Y, each car its own node.'),
        A('house_japan_a', (10.0, 9.0, 7.0), 1200, 'Body', 'Wooden house with tiled roof.'),
        A('house_japan_b', (14.0, 10.0, 18.0), 1500, 'Body', 'Narrow modern apartment block.')], LANDMARK_NOTES),
    P('p35_modern_city', 3, 'בנייני עיר מודרנית (לכל האזורים)', [
        A('city_block_a', (24.0, 24.0, 30.0), 1800, 'Body', 'Apartment block with balconies.'),
        A('city_block_b', (30.0, 20.0, 18.0), 1500, 'Body', 'Wide shopping building with roof units.'),
        A('city_block_c', (20.0, 20.0, 60.0), 2200, 'Body', 'Glass office tower.'),
        A('city_block_d', (18.0, 26.0, 45.0), 2000, 'Body', 'Stepped residential tower.'),
        A('warehouse', (40.0, 24.0, 10.0), 1200, 'Body', 'Industrial warehouse with sawtooth roof.'),
        A('factory_stacks', (35.0, 30.0, 45.0), 2000, 'Body Col_1', 'Factory with two striped chimneys.')], SCENERY_NOTES),
    P('p36_sea_air_civil', 3, 'ספינות אזרחיות, מגדלור וטורבינות', [
        A('cargo_ship', (30.0, 180.0, 40.0), 5000, 'Body Col_1', 'Loaded container ship.', 'water'),
        A('ferry', (16.0, 50.0, 18.0), 3000, 'Body', 'White passenger ferry (no people).', 'water'),
        A('sailboat', (4.0, 12.0, 15.0), 900, 'Body', 'Small sailing yacht.', 'water'),
        A('lighthouse', (14.0, 14.0, 35.0), 2500, 'Body Lamp Col_1', 'Striped lighthouse with rotating Lamp.'),
        A('wind_turbine', (90.0, 10.0, 135.0), 2500, 'Body Rotor', 'Wind turbine; Rotor spins around Y.'),
        A('hot_air_balloon', (18.0, 18.0, 24.0), 2500, 'Body', 'Colourful hot air balloon, empty basket.')], SCENERY_NOTES),
    P('p37_hangar_menu', 3, 'חדר התדריכים (התפריט הראשי בתוך ההאנגר)', [
        A('map_table', (4.0, 4.0, 1.4), 6000, 'Body Screen',
          'Round holographic map table; Screen = flat top made with Builder.screen rotated to face up.'),
        A('tool_cart', (1.4, 0.8, 1.2), 2500, 'Body', 'Rolling tool chest with tools on top.'),
        A('workbench', (3.0, 1.2, 1.8), 3500, 'Body', 'Workbench with pegboard, lamp and parts.'),
        A('jet_engine_stand', (1.6, 4.0, 2.0), 6000, 'Body', 'Jet engine on a maintenance stand.'),
        A('lockers', (3.0, 0.7, 2.2), 1200, 'Body', 'Row of pilot lockers.'),
        A('briefing_board', (4.0, 0.4, 2.6), 1200, 'Body Screen', 'Standing briefing board; Screen made with Builder.screen.'),
        A('ammo_rack', (3.0, 1.2, 1.4), 2000, 'Body', 'Wheeled weapon rack (empty cradles).')]),

    # ============================== more player aircraft
    P('p38_delta', 2, 'מטוס קרב דלתא עם כנפונים קדמיים', [
        A('plane_delta', (10.5, 15.0, 4.8), 30000, PLANE + 'Rudder Afterburner',
          'Nimble delta-canard fighter: large pure delta wing, all-moving canards ahead of it (they are ElevatorL / '
          'ElevatorR), twin side intakes under the canards, single engine, tall tail. Node Afterburner (GlowBlue). '
          'Sand-grey Paint, teal Paint2.', False)], AIRCRAFT_NOTES),
    P('p39_twin', 2, 'מטוס קרב כבד דו-מנועי (עליונות אווירית)', [
        A('plane_twin', (14.0, 19.5, 5.2), 30000,
          PLANE + 'RudderL RudderR Afterburner Hardpoint_5 Hardpoint_6 Exhaust_2',
          'Large powerful twin-engine air-superiority fighter: broad lifting fuselage, square side intakes, shoulder '
          'wing, two vertical tails, twin nozzles with petals, long nose, big bubble canopy. Node Afterburner holds '
          'both flames. Two-tone grey Paint, crimson Paint2.', False)], AIRCRAFT_NOTES),
    P('p40_swing', 3, 'מטוס קרב עם כנפיים מתקפלות', [
        A('plane_swing', (17.0, 18.0, 5.0), 30000,
          PLANE + 'RudderL RudderR Afterburner WingL WingR Exhaust_2',
          'Variable-sweep naval fighter: two-seat tandem, wide twin-engine body, moving outer wings as nodes WingL / '
          'WingR (pivot at the glove joint, they rotate around Z, modelled fully spread; AileronL/R and FlapL/R are '
          'their children), twin tails. Sea-grey Paint, navy Paint2.', False)], AIRCRAFT_NOTES),
    P('p41_vtol', 3, 'מטוס קרב בהמראה אנכית', [
        A('plane_vtol', (9.5, 14.0, 4.5), 30000, PLANE + 'Rudder Nozzle_1 Nozzle_2 Nozzle_3 Nozzle_4',
          'Compact jump jet that can hover: huge semicircular intakes, shoulder wing with downward angle, four '
          'rotating side nozzles Nozzle_1..4 (each rotates around X, modelled pointing backward). Forest-grey Paint, '
          'amber Paint2.', False)], AIRCRAFT_NOTES),
    P('p42_classic', 3, 'מטוס קרב קלאסי עם מדחף (פרס סודי)', [
        A('plane_classic', (11.0, 9.8, 3.8), 30000, PLANE + 'Rudder Prop',
          '1940s-style single-seat propeller fighter: elliptical-tapered low wing, long engine cowling with exhaust '
          'stubs, framed bubble canopy, four-blade Prop (rotates around Y). Tail-dragger: GearF is the small TAIL '
          'wheel. Polished aluminium Paint, red Paint2.', False)], AIRCRAFT_NOTES),

    # ============================== bonus regions
    P('p43_dubai', 3, 'דובאי: בורג\' חליפה, מלון המפרש ומוזיאון הטבעת', [
        A('burj_khalifa', (90.0, 90.0, 600.0), 30000, 'Body LOD1 Col_1 Col_2 Col_3',
          'Burj Khalifa (height compressed): three-lobed stepped silver-glass tower with spiralling setbacks and spire.'),
        A('sail_hotel', (100.0, 100.0, 260.0), 18000, 'Body LOD1 Col_1',
          'The sail-shaped Burj Al Arab hotel on its small round island, with the helipad disc near the top.'),
        A('ring_museum', (70.0, 40.0, 75.0), 12000, 'Body LOD1 Col_1 Col_2',
          'The Museum of the Future: a silver torus building with an open hole a small plane can pass through, '
          'abstract curved window slits only (no writing), on a green mound.')], LANDMARK_NOTES),
    P('p44_sydney', 3, 'סידני: בית האופרה וגשר הנמל', [
        A('opera_house', (120.0, 185.0, 67.0), 25000, 'Body LOD1 Col_1 Col_2',
          'Sydney Opera House: the groups of white sail shells with tiled ridges on the stepped stone podium.'),
        A('harbour_bridge', (500.0, 50.0, 134.0), 25000, 'Body LOD1 Col_1 Col_2 Col_3',
          'Sydney Harbour Bridge along X: great steel through-arch lattice, hangers, deck about 50 m above z=0, '
          'granite pylons at both ends. Open under the deck and between arch and deck.')], LANDMARK_NOTES),
    P('p45_rome', 3, 'רומא: הקולוסיאום ואמת המים', [
        A('colosseum', (188.0, 156.0, 50.0), 35000, 'Body LOD1 Col_1 Col_2 Col_3 Col_4',
          'The Colosseum with its broken outer wall (full height on one side only), tiers of arches, exposed arena '
          'floor passages. Open from above.'),
        A('aqueduct', (200.0, 6.0, 35.0), 8000, 'Body LOD1 Col_1',
          'Roman aqueduct along X with two tiers of open arches.')], LANDMARK_NOTES),
]
