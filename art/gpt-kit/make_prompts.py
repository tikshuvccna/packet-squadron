"""Build prompts/*.md, specs.json, RUN_ALL.md and index.html from models.py.  Run: python make_prompts.py"""
import html
import json
import os

from models import PROMPTS
from refs import for_prompt

HERE = os.path.dirname(os.path.abspath(__file__))

BASE = """# 3D model task: {pid}

You are an expert 3D hard-surface and environment artist who writes Blender Python. Build the 3D model(s) below for a
web flight game (Three.js) about a squadron that protects a computer network in the sky. The target look is
**realistic and beautiful**, like a polished modern flight game, not a toy, not blocky, not cartoonish.

## What to deliver
- ONE Python file named exactly `{pid}.py`, given to me as a downloadable file.
- It runs in **Blender 5.2**: `blender --background --factory-startup --python {pid}.py`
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
{refs}
If you have these images (files in the `art` folder, or attached to this chat), open them before modelling and compare
your preview against them. Follow them for silhouette, proportions, colour layout and character. Generated images can
contradict themselves between views: where they do, and wherever they disagree with the sizes, node names, conventions
or content rules in this prompt, this prompt wins. Without the images, build from the description.

{notes}

## Assets to build ({count})
{assets}

Finish with the file and at most five short lines about anything you could not do.
"""


def asset_block(a):
    w, l, h = a['size']
    return ('### `{id}`\n{desc}\n- Size (X width, Y length, Z height): **{w} x {l} x {h} m** (within 20%)\n'
            '- Triangle budget: **{tris}** (visible parts)\n- Required nodes: {nodes}\n- Origin: {origin}\n').format(
        id=a['id'], desc=a['desc'], w=w, l=l, h=h, tris=a['tris'],
        nodes=', '.join('`%s`' % n for n in a['nodes']),
        origin={True: 'base centre, lowest point z=0', False: 'centre of the object',
                'water': 'centre in X and Y; z=0 is the waterline (the hull may go below it)'}[a['ground']])


def main():
    pdir = os.path.join(HERE, 'prompts')
    os.makedirs(pdir, exist_ok=True)
    specs, items = {}, []
    for p in PROMPTS:
        assets = []
        for a in p['assets']:
            a = dict(a)
            if a['id'] in specs:
                raise SystemExit('duplicate asset id ' + a['id'])
            specs[a['id']] = {k: a[k] for k in ('size', 'tris', 'nodes', 'ground')}
            assets.append(a)
        refs = '\n'.join('- `refs/%s.png` shows: %s' % (s['id'], ', '.join('`%s`' % i for i in s['assets']))
                         for s in for_prompt(p))
        text = BASE.format(pid=p['id'], refs=refs, notes=('## Notes for this group\n' + p['notes']) if p['notes'] else '',
                           count=len(assets), assets='\n'.join(asset_block(a) for a in assets))
        with open(os.path.join(pdir, p['id'] + '.md'), 'w', encoding='utf-8') as f:
            f.write(text)
        items.append(dict(id=p['id'], wave=p['wave'], title=p['title'], count=len(assets), text=text))
    with open(os.path.join(HERE, 'specs.json'), 'w', encoding='utf-8') as f:
        json.dump(specs, f, indent=1)
    write_run_all(items)
    write_html(items, len(specs))
    for w in (1, 2, 3):
        ws = [i for i in items if i['wave'] == w]
        print('wave %d: %d prompts, %d assets' % (w, len(ws), sum(i['count'] for i in ws)))
    print('total: %d prompts, %d assets' % (len(items), len(specs)))


def write_run_all(items):
    lines = ['# Agent mode: build the models yourself (for a GPT agent that can read this folder and run Blender)', '',
             'Work in `E:\\Tikshuv Games\\packet-squadron\\art`. Blender: '
             '`C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe`.', '',
             '1. Do ONLY the wave the user asked for (default: only `p02_fighter`, then stop and show the preview).',
             '2. For each prompt file in `gpt-kit\\prompts\\`, write `incoming\\<prompt_id>.py` exactly as the prompt says.',
             '3. Check it with `python gpt-kit\\check.py <prompt_id>`; previews and reports appear in `out\\`.',
             '4. Look at every preview image, improve, and repeat until all assets are OK and look excellent.',
             '   Then run `python tools\\sync_models.py` from `packet-squadron` to put the models into the game.',
             '5. At most 3 models in progress at the same time. Do not edit anything inside `gpt-kit\\`.', '',
             '## Order']
    for i in items:
        lines.append('- wave %d: `%s` (%d assets)' % (i['wave'], i['id'], i['count']))
    with open(os.path.join(HERE, 'RUN_ALL.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def write_html(items, total):
    names = {1: 'גל 1: אב טיפוס ראשון (להתחיל כאן)', 2: 'גל 2: ישראל, שיעור 17 ומטוסי קרב נוספים',
             3: 'גל 3: שאר העולם, אזורי בונוס ומטוסים'}
    cards = []
    for w in (1, 2, 3):
        cards.append('<h2>%s</h2>' % names[w])
        for i in items:
            if i['wave'] != w:
                continue
            cards.append(
                '<div class="card" id="c-{id}"><div class="row"><label><input type="checkbox" data-id="{id}"> '
                '<b>{title}</b></label><span class="meta" dir="ltr">{id}.py · {n}</span>'
                '<button data-copy="{id}">העתק פרומפט</button></div>'
                '<details><summary>הצג את הפרומפט</summary><pre dir="ltr" id="t-{id}">{text}</pre></details></div>'
                .format(id=i['id'], title=html.escape(i['title']), n=i['count'], text=html.escape(i['text'])))
    page = PAGE.replace('{TOTAL}', str(total)).replace('{PROMPTS}', str(len(items))).replace('{CARDS}', '\n'.join(cards))
    with open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page)


PAGE = """<!doctype html>
<html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>מודלים לטייסת</title>
<style>
body{font-family:Rubik,Arial,sans-serif;background:#0f1824;color:#e8eef6;margin:0;padding:24px 16px;line-height:1.6}
main{max-width:880px;margin:auto}
h1{margin:0 0 4px}h2{margin:28px 0 8px;color:#ffb347;font-size:1.15rem}
.how{background:#17263a;border-radius:12px;padding:14px 20px}
.card{background:#17263a;border-radius:10px;padding:10px 14px;margin:8px 0}
.card.done{opacity:.5}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.row label{flex:1}
.meta{color:#8fa6c2;font-size:.85rem}
button{background:#ffb347;color:#111;border:0;border-radius:8px;padding:8px 14px;font:inherit;cursor:pointer}
pre{white-space:pre-wrap;background:#0b121c;padding:12px;border-radius:8px;font-size:.8rem;text-align:left}
summary{cursor:pointer;color:#8fa6c2}
code{direction:ltr;unicode-bidi:isolate;background:#0b121c;padding:1px 6px;border-radius:5px}
</style></head><body><main>
<h1>מודלים תלת-ממדיים למשחק הטיסה</h1>
<p>{PROMPTS} פרומפטים, {TOTAL} מודלים.</p>
<div class="how"><ol>
<li>פותחים שיחה חדשה ב-GPT (מודל 6 Sol) לכל פרומפט.</li>
<li>מצרפים את הקובץ <code>fpkit.py</code> (נמצא בתיקייה הזו), ואת תמונות הייחוס של המודל מתיקיית <code>art\\refs</code>.</li>
<li>לוחצים "העתק פרומפט", מדביקים ושולחים.</li>
<li>שומרים את קובץ ה-<code>.py</code> שמתקבל בתיקייה <code>packet-squadron\\art\\incoming</code>, בלי לשנות את שמו.</li>
<li>מתחילים רק ב-<code>p02_fighter</code> (מטוס הקרב), שולחים אותו לבדיקה, ורק אם הוא טוב ממשיכים.</li>
</ol></div>
{CARDS}
</main>
<script>
var KEY='squadron.models.done', done={};
try{done=JSON.parse(localStorage.getItem(KEY))||{}}catch(e){}
document.querySelectorAll('input[data-id]').forEach(function(c){
  var id=c.dataset.id, card=document.getElementById('c-'+id);
  c.checked=!!done[id]; card.classList.toggle('done',c.checked);
  c.onchange=function(){done[id]=c.checked;card.classList.toggle('done',c.checked);
    try{localStorage.setItem(KEY,JSON.stringify(done))}catch(e){}};
});
document.querySelectorAll('button[data-copy]').forEach(function(b){
  b.onclick=function(){
    var text=document.getElementById('t-'+b.dataset.copy).textContent;
    function ok(){b.textContent='הועתק';setTimeout(function(){b.textContent='העתק פרומפט'},1500)}
    function old(){var a=document.createElement('textarea');a.value=text;document.body.appendChild(a);a.select();
      var r=document.execCommand('copy');a.remove();if(r)ok();else b.textContent='ההעתקה נכשלה, העתיקו ידנית'}
    if(navigator.clipboard)navigator.clipboard.writeText(text).then(ok,old);else old();
  };
});
</script>
</body></html>
"""

if __name__ == '__main__':
    main()
