"""Reference-image sheets for the models.  Run: python refs.py

Writes ../refs/jobs.json (one image request per sheet), ../refs/index.html (review page) and ../RUN_REFS.md
(instructions for a Codex agent with built-in image generation). It sends nothing anywhere.
"""
import html
import json
import os
import re

from models import PROMPTS

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
OUT = os.path.join(ART, 'refs')

# small or repeated objects share one sheet; every other asset gets its own sheet
GROUPS = {
    'grp_weapons': ('טילים, פצצות ומיכל דלק', 'msl_air msl_ground rocket_pod rocket bomb_standard bomb_guided bomb_emp drop_tank'),
    'grp_airbase': ('בניינים בבסיס', 'control_tower hangar'),
    'grp_runway': ('ציוד מסלול', 'runway_light approach_light windsock fuel_truck tow_tractor boarding_ladder field_tent'),
    'grp_pickups': ('טבעות ואיסופים', 'ring_gate pickup_repair pickup_ammo pickup_card supply_crate rescue_chute'),
    'grp_ground_aa': ('נ"מ ומשגר', 'aa_turret sam_truck'),
    'grp_port': ('מנוף ומכולות', 'port_crane container_stack'),
    'grp_desert': ('יישוב מדברי', 'house_desert_a house_desert_b house_desert_c water_tower resort_hotel salt_formation'),
    'grp_trees': ('עצים', 'tree_palm tree_olive tree_pine tree_broadleaf tree_blossom'),
    'grp_rocks': ('סלעים', 'rock_a rock_b rock_c'),
    'grp_targets': ('מטרות קרקע', 'jammer_tower radar_station fuel_depot'),
    'grp_ships_enemy': ('ספינות אויב', 'gunboat drone_ship'),
    'grp_pyramids': ('הפירמידות', 'pyramid_great pyramid_second pyramid_small'),
    'grp_nile': ('הנילוס', 'felucca house_nile_a house_nile_b'),
    'grp_paris': ('שער הניצחון ופירמידת הזכוכית', 'arc_triomphe glass_pyramid'),
    'grp_alps': ('האלפים', 'chalet cable_pylon cable_cabin'),
    'grp_europe': ('בתי עיר אירופית', 'euro_house_a euro_house_b euro_house_c euro_office clock_hall stone_bridge'),
    'grp_skyscrapers': ('גורדי שחקים', 'sky_deco_spire sky_crown sky_glass_a sky_glass_b sky_brick'),
    'grp_japan': ('רכבת ובתים ביפן', 'bullet_train house_japan_a house_japan_b'),
    'grp_city': ('בניינים מודרניים', 'city_block_a city_block_b city_block_c city_block_d warehouse factory_stacks'),
    'grp_civil': ('ספינות, מגדלור וטורבינה', 'cargo_ship ferry sailboat lighthouse wind_turbine hot_air_balloon'),
    'grp_hangar': ('ציוד האנגר', 'map_table tool_cart workbench jet_engine_stand lockers briefing_board ammo_rack'),
}

# plain visual descriptions where the model prompt talks about code (nodes, pivots, collision boxes)
LOOK = {
    'plane_trainer': 'Two-seat tandem turboprop military trainer: long bubble canopy, low straight-tapered wing, '
                     'five-blade propeller with a pointed spinner, tricycle landing gear down. Warm white with orange accents.',
    'plane_fighter': 'Single-engine agile interceptor: blended wing body, cropped delta wing with leading-edge extensions, '
                     'chin air intake under the nose, bubble canopy with a clearly visible pilot in a light helmet, one tall '
                     'tail fin, small ventral strakes, one round engine nozzle with petals, landing gear down with doors '
                     'attached. Blue-grey body, deep blue accents on tail, wing tips and nose band.',
    'cockpit': 'Interior of a modern single-seat jet cockpit: curved canopy frame arch, glare shield, three display screens '
               '(switched on, abstract shapes only), physical switches, knobs and gauges, side consoles, control stick, '
               'throttle, a transparent head-up display glass. No pilot body or hands. Wide open forward view.',
    'router_gate': 'Huge floating network gateway that a plane flies through: two large concentric ring structures with '
                   'antenna masts, glowing blue sockets around the rim, a thin glowing energy disc in the opening.',
    'ring_gate': 'floating flight-training ring: segmented metal ring with a glowing blue inner strip',
    'masada_ruins': 'The ancient fortress ruins on the flat boat-shaped top of Masada: double perimeter walls, rows of '
                    'long storerooms, the three-terrace northern palace at one end, open cisterns. Sandstone colours. Show '
                    'the ruins on a flat base without the mountain.',
    'eiffel_tower': 'The Eiffel Tower with its real lattice structure, four curved legs, the great open arches, three '
                    'platforms and the antenna on top.',
    'tower_bridge': 'London Tower Bridge: two stone Gothic-style towers, two high walkways, blue-and-white suspension '
                    'chains, two lifting road leaves, lowered.',
    'london_eye': 'Giant observation wheel with glass capsules on an A-frame support, as on the London riverside.',
    'westminster': 'The Palace of Westminster river facade with the Elizabeth Tower (Big Ben, clock faces with hands and '
                   'no numerals) at one end and the large square tower at the other. No crosses.',
    'colosseum': 'The Roman Colosseum: broken outer wall at full height on one side only, tiers of arches, exposed arena '
                 'floor passages. No crosses.',
    'carrier': 'Friendly aircraft carrier with a flat flight deck, angled landing strip, deck lines and lights, arresting '
               'wires near the stern, two catapult tracks at the bow, island superstructure on the right side.',
    'boss_mothership': 'Gigantic unmanned flying drone mothership: layered manta-and-crab silhouette, four glowing purple '
                       'generator pods on pylons, armoured central core, two turrets, launch bays.',
    'drone_factory': 'Armoured hangar-factory for drones: wide sliding door, launch rails, vents, graphite and rust-grey '
                     'panels with glowing purple sensors.',
    'malware_core': 'Enemy citadel: black monolith server racks standing in a circle around a floating glowing purple core.',
    'char_static': "The villain 'Static': a floating machine head made of shifting angular dark shards, one wide glowing "
                   'purple eye band, trailing cables instead of shoulders. Clearly not human, menacing but not gory.',
    'plane_swing': 'Variable-sweep naval fighter, two seats in tandem, wide twin-engine body, outer wings shown fully '
                   'spread, twin tails, landing gear down. Sea-grey with navy accents.',
    'plane_vtol': 'Compact jump jet that can hover: huge semicircular side intakes, shoulder wing angled downward, four '
                  'side exhaust nozzles pointing backward, one tail, landing gear down. Forest-grey with amber accents.',
    'plane_classic': '1940s-style single-seat propeller fighter: elliptical-tapered low wing, long engine cowling with '
                     'exhaust stubs, framed bubble canopy, four-blade propeller, two main wheels and a small tail wheel. '
                     'Polished aluminium with red accents.',
    'map_table': 'round holographic map table with a glowing flat top',
    'briefing_board': 'standing briefing board with a blank glowing screen',
    'hangar': 'Arched aircraft hangar with a wide open entrance, two sliding doors slid open, interior ribs, floor '
              'markings and lamps.',
    'windsock': 'Pole with a striped orange-and-white windsock.',
    'control_tower': 'Airfield control tower: concrete shaft, wide glass cab, railing, antennas, a radar dish on top.',
    'drone_manta': 'Slow flying-wing bomber drone shaped like a manta ray, with a belly bay door.',
    'plane_delta': 'Nimble delta-canard fighter: large pure delta wing, moving canards ahead of it, twin side intakes '
                   'under the canards, single engine, tall tail, landing gear down. Sand-grey with teal accents.',
    'plane_twin': 'Large powerful twin-engine air-superiority fighter: broad lifting body, square side intakes, shoulder '
                  'wing, two vertical tails, twin nozzles with petals, long nose, big bubble canopy, landing gear down. '
                  'Two-tone grey with crimson accents.',
    'plane_elite': 'Futuristic stealth fighter: faceted blended body, diamond wings, canted twin tails, twin flat '
                   'nozzles, landing gear down. Midnight blue with gold accents.',
    'bullet_train': 'Three-car high-speed train',
    'lighthouse': 'Striped lighthouse with a glass lamp room',
    'wind_turbine': 'Wind turbine with three blades',
    'pickup_card': 'Hidden knowledge card: glowing amber slab with circuit lines',
    'pickup_repair': 'Floating repair crate with a raised green wrench emblem',
    'port_crane': (
        'Giant ship-to-shore container crane with a long boom.'),
    'jammer_tower': (
        'Lattice jamming tower with a crown emitter glowing purple.'),
    'plane_cargo': (
        'Four-engine high-wing transport plane with four propellers and a rear ramp. Friendly white and sky blue.'),
    'heli_rescue': (
        'Orange rescue helicopter with a main rotor and a tail rotor.'),
    'pyramid_great': (
        'Great Pyramid with stepped stone courses and a worn top'),
    'stone_bridge': (
        'Three-arch stone river bridge'),
    'hoover_dam': (
        'The Hoover Dam: curved concrete arch dam with four intake towers, a road on the crest and power houses at the foot.'),
    'aqueduct': (
        'Roman aqueduct with two tiers of open arches.'),
    'golden_gate': (
        'Golden Gate Bridge: two art-deco orange towers, main cables, many vertical hangers, truss deck.'),
    'rainbow_bridge': (
        'Tokyo Rainbow Bridge: white two-deck suspension bridge.'),
    'harbour_bridge': (
        'Sydney Harbour Bridge: great steel through-arch lattice, hangers, deck, granite pylons at both ends.'),
}

BASE = ('Reference sheet for a 3D modeller, for a realistic and beautiful modern flight game. Photorealistic game-asset '
        'render, soft even daylight, plain light grey background, crisp readable edges, believable materials. '
        'Absolutely no text, letters, numbers, labels, arrows, dimension lines, logos, flags, military insignia or '
        'watermark. No religious symbols.')

SINGLE = ('Show ONE object four times in a 2x2 grid with wide margins, exactly the same design, colours and proportions '
          'in every view: top-left a front three-quarter view; top-right a straight top view; bottom-left a straight '
          'side view facing right; bottom-right a straight front view. The three straight views are flat orthographic '
          'views without perspective. Nothing is cropped or overlapping.')

CHARACTER = ('Show ONE character bust (from the waist up) three times in a row, exactly the same face, clothes and '
             'colours: front view, three-quarter view, side view. Stylised-realistic, warm expressive face, smooth '
             'shapes that are easy to model in 3D. Modest clothing with long sleeves and a high neckline. Not a real '
             'person. A new, distinctive design.')

COCKPIT = ('Two views of the same cockpit: a large view from the pilot eye looking forward (left two thirds), and a '
           'smaller view from above and behind (right third).')

GROUP = ('Show these {n} different objects, each exactly once, each in a front three-quarter view, fully visible, '
         'evenly spaced in a tidy grid in this order (left to right, top to bottom), all in the same art style:\n{items}')

THEME = {
    'drone': 'Unmanned hostile machine of a malware swarm: dark graphite hull, glowing purple sensors, no cockpit, no '
             'people, a slight insect or sea-creature character, not cute, believable engineering.',
}


def _assets():
    out = {}
    for p in PROMPTS:
        for a in p['assets']:
            out[a['id']] = (a, p)
    return out


def _look(a):
    """The description without code talk: an image model would try to draw node names and collision boxes."""
    text = LOOK.get(a['id'], a['desc'])
    text = re.sub(r'\bPaint2\b', 'accents', re.sub(r'\bPaint\b(?!2)', 'body colour', text))
    text = re.sub(r'\s*\((?:[^()]*\b(?:pivot|node|nodes|rotates)\b|material )[^()]*\)', '', text)
    text = re.sub(r"\s*(?:with )?(?:as )?(?:[Nn]odes? [A-Z]\w*(?: ?/ ?\w+)?)", '', text)
    text = re.sub(r"(?:material )?'Glow(\w+)'", lambda m: 'glowing ' + m.group(1).lower(), text)
    text = text.replace("'Glass'", 'glass').replace("'Burnt'", 'charred')
    keep = [s for s in re.split(r'(?<=\.)\s+', text)
            if not re.search(r'\bCol_|\bEmpt|\bz=|\bBuilder\b|\bpivot|\bCam_|\borigin\b', s)]
    return re.sub(r'\s{2,}', ' ', ' '.join(keep)).strip()


def _theme(aid, p):
    if p['id'] in ('p04_drones_basic', 'p14_drones_advanced', 'p05_ground_aa', 'p15_ground_targets',
                   'p16_sea_targets', 'p22_boss'):
        return ' ' + THEME['drone']
    return ''


def sheets():
    """Ordered list of dict(id, wave, title, assets, prompt)."""
    assets = _assets()
    owner = {}
    for gid, (_, ids) in GROUPS.items():
        for aid in ids.split():
            if aid not in assets or aid in owner:
                raise SystemExit('bad group entry ' + aid)
            owner[aid] = gid
    result, done = [], set()
    for aid, (a, p) in assets.items():
        sid = owner.get(aid, aid)
        if sid in done:
            continue
        done.add(sid)
        if sid in GROUPS:
            title, ids = GROUPS[sid]
            ids = ids.split()
            items = '\n'.join('%d. %s (about %s m long, %s m high)' % (
                n, _look(assets[i][0]).rstrip('.'), assets[i][0]['size'][1], assets[i][0]['size'][2])
                for n, i in enumerate(ids, 1))
            text = '\n\n'.join([BASE, GROUP.format(n=len(ids), items=items) + _theme(aid, p)])
            wave = min(assets[i][1]['wave'] for i in ids)
        else:
            ids, title, wave = [aid], p['title'], p['wave']
            w, length, h = a['size']
            if aid.startswith('char_'):
                layout = CHARACTER
            elif aid == 'cockpit':
                layout = COCKPIT
            else:
                layout = SINGLE
            scale = '' if aid.startswith('char_') else ' Real proportions: width %s, length %s, height %s metres.' % (w, length, h)
            text = '\n\n'.join([BASE, layout, 'The object: ' + _look(a) + scale + _theme(aid, p)])
        result.append(dict(id=sid, wave=wave, title=title, assets=ids, prompt=text))
    return sorted(result, key=lambda s: s['wave'])


def for_prompt(prompt):
    """Reference sheets that show any asset of one model prompt."""
    ids = {a['id'] for a in prompt['assets']}
    return [s for s in sheets() if ids & set(s['assets'])]


RUN = """# Agent mode: make the reference images (Codex, built-in image generation)

Work in `E:\\Tikshuv Games\\packet-squadron\\art`.

1. Use your `imagegen` skill in its **built-in** mode only. Never use the API-key CLI fallback.
2. Read `refs\\jobs.json`. Do ONLY the wave the user asked for (default: wave 1, {w1} images).
3. One image call per job, landscape 4:3, using the job's `prompt` as written. Skip jobs whose `refs\\<job id>.png`
   already exists. `refs\\plane_fighter.png` is the style standard: if it exists, load it with `view_image` and attach
   it to every call as a style reference only (say so: "match the rendering style, background and lighting, not the
   object"); if it does not exist, make it first. After the FIRST image you generate, show it and wait for the user's
   approval before making the others.
4. Copy each result to `refs\\<job id>.png`. Never overwrite: use `<job id>-v2.png`, and keep `<job id>.png` for the
   approved one.
5. Look at every image. Redo it once if it contains text, crops the object, or the views clearly show different
   designs. Do not redo more than once; list the weak ones instead.
6. At most 3 images in progress at the same time. At the first error or usage-limit message, stop and report.
   Do not retry in a loop.
7. After the wave, run `python gpt-kit\\refs.py` (refreshes `refs\\index.html`) and wait for the user's approval
   before building any model. Do not edit anything inside `gpt-kit\\`.
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    items = sheets()
    # one line per prompt (typed into a web prompt box), 4:3 is the landscape shape Flow offers
    jobs = [dict(id=s['id'], wave=s['wave'], aspect='4:3', assets=s['assets'], refs=[], prompt=' '.join(s['prompt'].split()))
            for s in items]
    with open(os.path.join(OUT, 'jobs.json'), 'w', encoding='utf-8') as f:
        json.dump({'jobs': jobs}, f, indent=1, ensure_ascii=False)
    counts = {w: sum(s['wave'] == w for s in items) for w in (1, 2, 3)}
    with open(os.path.join(ART, 'RUN_REFS.md'), 'w', encoding='utf-8') as f:
        f.write(RUN.format(w1=counts[1]))
    cards = []
    for w in (1, 2, 3):
        cards.append('<h2>גל %d: %d תמונות</h2>' % (w, counts[w]))
        for s in items:
            if s['wave'] != w:
                continue
            ready = os.path.exists(os.path.join(OUT, s['id'] + '.png'))
            img = '<img src="%s.png" alt="" loading="lazy">' % s['id'] if ready else '<p class="meta">עדיין אין תמונה</p>'
            cards.append('<div class="card"><b>%s</b> <span class="meta" dir="ltr">%s.png · %s</span>%s'
                         '<details><summary>הפרומפט</summary><pre dir="ltr">%s</pre></details></div>'
                         % (html.escape(s['title']), s['id'], ', '.join(s['assets']), img, html.escape(s['prompt'])))
    with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(PAGE.replace('{TOTAL}', str(len(items))).replace('{CARDS}', '\n'.join(cards)))
    total_assets = sum(len(s['assets']) for s in items)
    print('sheets: %d (wave 1: %d, wave 2: %d, wave 3: %d), assets covered: %d'
          % (len(items), counts[1], counts[2], counts[3], total_assets))
    print('single sheets: %d, group sheets: %d' % (sum(len(s['assets']) == 1 for s in items), len(GROUPS)))


PAGE = """<!doctype html>
<html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>תמונות ייחוס לטייסת</title>
<style>
body{font-family:Rubik,Arial,sans-serif;background:#0f1824;color:#e8eef6;margin:0;padding:24px 16px;line-height:1.6}
main{max-width:960px;margin:auto}h2{color:#ffb347;font-size:1.15rem;margin:28px 0 8px}
.card{background:#17263a;border-radius:10px;padding:10px 14px;margin:8px 0}
.meta{color:#8fa6c2;font-size:.85rem;overflow-wrap:anywhere}
img{display:block;width:100%;border-radius:8px;margin-top:8px}
pre{white-space:pre-wrap;background:#0b121c;padding:12px;border-radius:8px;font-size:.8rem;text-align:left}
summary{cursor:pointer;color:#8fa6c2}
</style></head><body><main>
<h1>תמונות ייחוס למודלים</h1>
<p>{TOTAL} תמונות.</p>
{CARDS}
</main></body></html>
"""

if __name__ == '__main__':
    main()
