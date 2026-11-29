"""Pack the built game into ONE html file that runs by double-clicking it (no server, no installation).
npm run build && python tools/make_download.py        -> download/packet-squadron.html and a .zip of it
The models, pictures and songs travel inside the file as data addresses; small hooks hand them to the game."""
import base64
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')
OUT = os.path.join(ROOT, 'download')
NAME = 'packet-squadron'


def read(*parts):
    with open(os.path.join(DIST, *parts), 'rb') as f:
        return f.read()


def data(kind, raw):
    return 'data:%s;base64,%s' % (kind, base64.b64encode(raw).decode('ascii'))


def inside_script(text):
    """Nothing inside the file may look like the end of the script tag."""
    return re.sub(r'</(script)', r'<\\/\1', text, flags=re.I)


def main():
    page = read('index.html').decode('utf-8')
    scripts = re.findall(r'<script type="module"[^>]*src="\./(assets/[^"]+\.js)"[^>]*></script>', page)
    styles = re.findall(r'<link rel="stylesheet"[^>]*href="\./(assets/[^"]+\.css)"[^>]*>', page)
    if len(scripts) != 1 or not styles:
        sys.exit('unexpected build: scripts %s, styles %s (run npm run build first)' % (scripts, styles))
    code = read(*scripts[0].split('/')).decode('utf-8')
    if re.search(r'import\(["\']\./', code):
        sys.exit('the build was split into several files; one file cannot be made from it')

    manifest = json.loads(read('assets', 'models', 'manifest.json'))
    models = {key: data('model/gltf-binary', read(*path.split('/'))) for key, path in manifest.items()}
    pictures = {}
    folder = os.path.join(DIST, 'assets', 'portraits')
    for name in sorted(os.listdir(folder)):
        pictures['assets/portraits/' + name] = data('image/png', read('assets', 'portraits', name))
    songs = {}
    folder = os.path.join(DIST, 'assets', 'music')
    for name in sorted(os.listdir(folder)):
        songs[name[:-4]] = data('audio/mpeg', read('assets', 'music', name))

    hooks = """(() => {
  const models = %s, pictures = %s;
  window.psMusic = %s;
  const real = window.fetch.bind(window);
  window.fetch = (what, how) => what === 'assets/models/manifest.json'
    ? Promise.resolve(new Response(JSON.stringify(models), { headers: { 'Content-Type': 'application/json' } }))
    : real(what, how);
  const src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
  Object.defineProperty(HTMLImageElement.prototype, 'src', {
    configurable: true, get: src.get, set(value) { src.set.call(this, pictures[value] ?? value); },
  });
})();""" % (json.dumps(models, separators=(',', ':')), json.dumps(pictures, separators=(',', ':')),
              json.dumps(songs, separators=(',', ':')))

    page = re.sub(r'\s*<script type="module"[^>]*></script>', '', page)
    page = re.sub(r'\s*<link rel="modulepreload"[^>]*>', '', page)
    for style in styles:
        css = read(*style.split('/')).decode('utf-8')
        page = re.sub(r'<link rel="stylesheet"[^>]*href="\./%s"[^>]*>' % re.escape(style),
                      lambda _: '<style>%s</style>' % css, page)
    tail = '<script>%s</script>\n<script type="module">%s</script>\n' % (inside_script(hooks), inside_script(code))
    page = page.replace('</body>', tail + '</body>')

    os.makedirs(OUT, exist_ok=True)
    html = os.path.join(OUT, NAME + '.html')
    with open(html, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    with zipfile.ZipFile(os.path.join(OUT, NAME + '.zip'), 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(html, NAME + '.html')
    print('%s: %.1f MB, zipped %.1f MB (%d models, %d pictures, %d songs)' % (html, os.path.getsize(html) / 1e6,
          os.path.getsize(os.path.join(OUT, NAME + '.zip')) / 1e6, len(models), len(pictures), len(songs)))


if __name__ == '__main__':
    main()
