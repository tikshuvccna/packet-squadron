"""Render every mood of the soundtrack in real Chrome, report levels and save short WAV files to listen to.
python -I tools/music_check.py <out_dir> [seconds]     (the dev server must be running)
The server port: --port N or the PS_PORT environment variable (default 5214).
"""
import base64
import os
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if not os.path.exists(CHROME):
    CHROME = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"


def _port():
    """The dev server's port: --port N, else the PS_PORT environment variable, else 5214."""
    if "--port" in sys.argv:
        i = sys.argv.index("--port")
        value = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        return value
    return os.environ.get("PS_PORT", "5214")


PORT = _port()
URL = os.environ.get("URL", f"http://localhost:{PORT}/")
out = sys.argv[1]
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 24
os.makedirs(out, exist_ok=True)

RENDER = """async ([mood, region, seconds]) => {
  const { Music } = await import('/src/audio/music.ts');
  const rate = 32000, ctx = new OfflineAudioContext(1, rate * seconds, rate);
  const music = new Music(ctx, ctx.destination);
  music.set(mood, region);
  music.schedule(seconds);
  const data = (await ctx.startRendering()).getChannelData(0);
  let peak = 0, sum = 0;
  for (const v of data) { peak = Math.max(peak, Math.abs(v)); sum += v * v; }
  const pcm = new Int16Array(data.length);
  for (let i = 0; i < data.length; i++) pcm[i] = Math.max(-1, Math.min(1, data[i])) * 32767;
  const bytes = new Uint8Array(pcm.buffer);
  let text = '';
  for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return { peak, rms: Math.sqrt(sum / data.length), rate, pcm: btoa(text) };
}"""


def wav(path, rate, pcm):
    import wave
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(pcm)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--headless=new"])
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL + "compare.html")
    for mood, region in [("menu", "israel"), ("flight", "israel"), ("combat", "israel"), ("boss", "japan"),
                         ("calm", "london"), ("flight", "egypt"), ("flight", "france"), ("flight", "london"),
                         ("flight", "usa"), ("flight", "japan"), ("flight", "dubai"), ("flight", "sydney"),
                         ("flight", "rome"), ("combat", "rome")]:
        r = page.evaluate(RENDER, [mood, region, seconds])
        name = f"{mood}_{region}.wav"
        wav(os.path.join(out, name), r["rate"], base64.b64decode(r["pcm"]))
        print(f"{name:22s} peak {r['peak']:.2f}  rms {r['rms']:.3f}")
    for e in errors:
        print("PAGEERROR", e)
    browser.close()
