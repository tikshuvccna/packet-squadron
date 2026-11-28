"""Copy built models into the game and write the manifest.
python tools/sync_models.py                 copy art/out/*.glb (real models replace placeholders)
python tools/sync_models.py --placeholder   first rebuild the temporary trainer plane in Blender
"""
import glob
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, 'art', 'gpt-kit')
PLACE = os.path.join(ROOT, 'art', 'placeholder')
OUT = os.path.join(ROOT, 'art', 'out')
DEST = os.path.join(ROOT, 'public', 'assets', 'models')
BLENDER = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')

if '--placeholder' in sys.argv:
    boot = 'import sys; sys.path.insert(0, %r)' % KIT
    subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python-expr', boot,
                    '--python', os.path.join(ROOT, 'tools', 'placeholder_plane.py')],
                   env=dict(os.environ, FP_OUT=PLACE), check=True, capture_output=True)

os.makedirs(DEST, exist_ok=True)
manifest = {}
for folder in (PLACE, OUT):                       # later folders win
    for path in sorted(glob.glob(os.path.join(folder, '*.glb'))):
        name = os.path.basename(path)[:-4]
        shutil.copyfile(path, os.path.join(DEST, name + '.glb'))
        manifest[name] = 'assets/models/%s.glb' % name
        report = path[:-4] + '.json'
        if folder == OUT and os.path.exists(report):
            with open(report, encoding='utf-8') as f:
                for problem in json.load(f).get('problems', []):
                    print('warning %s: %s' % (name, problem))
with open(os.path.join(DEST, 'manifest.json'), 'w', encoding='utf-8') as f:
    json.dump(manifest, f, indent=1)
# smaller downloads: the game's copies are packed, art/out keeps the originals
subprocess.run(['node', os.path.join(ROOT, 'tools', 'compress_models.mjs'), DEST], check=True,
               stdout=None, stderr=subprocess.DEVNULL)
print('%d models: %s' % (len(manifest), ', '.join(sorted(manifest)) or 'none'))
