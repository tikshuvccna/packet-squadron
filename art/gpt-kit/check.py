"""Run model scripts from art/incoming in Blender and report problems.
python check.py                 all scripts
python check.py p01_trainer     one script
"""
import glob
import os
import re
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(KIT)
BLENDER = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
# these scripts come from an outside model: refuse anything a modelling script never needs
FORBIDDEN = re.compile(r'\b(subprocess|socket|urllib|requests|http\.client|ftplib|ctypes|shutil|winreg|importlib|'
                       r'__import__|eval|exec)\b|os\.(system|popen|remove|unlink|rmdir|rename|replace|spawn)|'
                       r'bpy\.ops\.wm\.(url_open|save)')


def run(path):
    name = os.path.basename(path)
    with open(path, encoding='utf-8') as f:
        bad = sorted({m.group(0) for m in FORBIDDEN.finditer(f.read())})
    if bad:
        print('%s: NOT RUN, review first, found: %s' % (name, ', '.join(bad)))
        return False
    env = dict(os.environ, FP_OUT=os.path.join(ART, 'out'))
    boot = 'import sys; sys.path.insert(0, %r)' % KIT
    r = subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1',
                        '--python-expr', boot, '--python', path],
                       env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
    lines = [l for l in r.stdout.splitlines() if l.startswith('FPKIT')]
    print('== %s (exit %d)' % (name, r.returncode))
    print('\n'.join(lines) or 'no asset was finished')
    if r.returncode:
        print((r.stdout + r.stderr)[-3000:])
    return r.returncode == 0 and bool(lines) and not any('PROBLEM' in l for l in lines)


def main():
    names = sys.argv[1:]
    paths = ([os.path.join(ART, 'incoming', n if n.endswith('.py') else n + '.py') for n in names]
             or sorted(glob.glob(os.path.join(ART, 'incoming', '*.py'))))
    if not paths:
        print('nothing in art/incoming')
        return 0
    results = [run(p) for p in paths if os.path.basename(p) != 'fpkit.py']
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
