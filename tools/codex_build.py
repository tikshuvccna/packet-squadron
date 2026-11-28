"""Ask Codex (the CLI bundled with the IDE extension) to write ONE model script. It only writes art/incoming/<id>.py;
its sandbox cannot run Python, so build and review afterwards:  python art/gpt-kit/check.py <id>
python tools/codex_build.py p25_eiffel ["extra notes"]
"""
import glob
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(ROOT, 'art', 'codex_logs')

TASK = """Build ONE model prompt: {pid}. Nothing else.

Work in {art}.

1. Read gpt-kit\\prompts\\{pid}.md and follow it. Its sizes, node names, budgets and conventions are binding.
2. If the prompt lists reference images that exist in refs\\, open them with view_image; where an image disagrees with the
   prompt, the prompt wins. If none exist, build from the description and your knowledge. Do not generate images.
3. You may read incoming\\p01_trainer.py or incoming\\p07_airbase.py (approved) as examples. Do not change them.
4. Write incoming\\{pid}.py. Do NOT try to run Python or Blender (your sandbox cannot): the reviewer runs the check.

Lessons from earlier models:
- fp.Builder.loft runs along +Y (a fuselage). For anything vertical use skin or lathe. Re-check the argument order of
  your own helpers: one swapped tuple produced a 54 m slab instead of a 14 m tower.
- Budgets are checked strictly. Count by construction and aim 15% under.
- A famous landmark must be recognisable at once: real silhouette and proportions first, detail second.
- No checkerboard of alternating shade squares, no coplanar overlapping faces, no saw-tooth intersections, no floating
  parts. Ground objects have their lowest point at z=0.
- No text, letters, flags, logos, religious symbols or people unless the prompt asks for people.
{notes}
Limits: do not edit anything inside gpt-kit\\, do not build any other model, no network.

Finish with at most five short lines.
"""


def codex():
    found = glob.glob(os.path.expanduser(
        r'~\.antigravity-ide\extensions\openai.chatgpt-*\bin\windows-x86_64\codex.exe'))
    if not found:
        sys.exit('codex.exe not found')
    return max(found, key=os.path.getmtime)


def main():
    pid = sys.argv[1]
    art = os.path.join(ROOT, 'art')
    if not os.path.exists(os.path.join(art, 'gpt-kit', 'prompts', pid + '.md')):
        sys.exit('no such prompt: ' + pid)
    if os.path.exists(os.path.join(art, 'incoming', pid + '.py')):
        sys.exit('incoming/%s.py already exists; not overwriting' % pid)
    os.makedirs(LOGS, exist_ok=True)
    notes = ''.join('- %s\n' % n for n in sys.argv[2:])
    last = os.path.join(LOGS, pid + '.last.txt')
    with open(os.path.join(LOGS, pid + '.log'), 'w', encoding='utf-8') as log:
        code = subprocess.run(
            [codex(), 'exec', '-C', ROOT, '-s', 'workspace-write', '--skip-git-repo-check', '-o', last, '-'],
            input=TASK.format(pid=pid, art=art, notes=notes).encode('utf-8'), stdout=log, stderr=subprocess.STDOUT
        ).returncode
    text = open(os.path.join(LOGS, pid + '.log'), encoding='utf-8', errors='replace').read()
    print(open(last, encoding='utf-8').read() if os.path.exists(last) else text[-1500:])
    tail = text.rsplit('tokens used', 1)
    print('exit', code, '| tokens', tail[1].split()[0] if len(tail) == 2 else '?',
          '| file written:', os.path.exists(os.path.join(art, 'incoming', pid + '.py')))
    return code


if __name__ == '__main__':
    sys.exit(main())
