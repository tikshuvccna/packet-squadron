"""Let the autopilot fly the whole mission in real Chrome; screenshot on every stage and ring.
python -I tools/flight_check.py <out_dir> [WxH] [warp] [extra query]
The server port: --port N or the PS_PORT environment variable (default 5214).
"""
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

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


def main():
    out = sys.argv[1]
    w, h = [int(v) for v in (sys.argv[2] if len(sys.argv) > 2 else "1200x760").split("x")]
    warp = sys.argv[3] if len(sys.argv) > 3 else "5"
    extra = sys.argv[4] if len(sys.argv) > 4 else ""
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True,
                              args=["--headless=new", "--use-angle=d3d11", "--enable-gpu"])
        ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900)
        pg = ctx.new_page()
        logs = []
        pg.on("console", lambda m: logs.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: logs.append("PAGEERROR: " + str(e)))
        pg.goto(f"http://localhost:{PORT}/?auto&warp={warp}&{extra}")
        pg.wait_for_function("window.__fs", timeout=30000)
        seen, start, shots, slow = None, time.time(), 0, []
        while time.time() - start < 240:
            s = pg.evaluate("window.__fs")
            key = (s["stage"], s["next"], s["crashes"])
            if key != seen:
                seen = key
                name = f"{shots:02d}_{s['stage']}_{s['next']}.png"
                pg.screenshot(path=os.path.join(out, name))
                shots += 1
                print(name, "speed %d pos %s fps %d calls %d tris %d crashes %d" % (
                    s["speed"] * 3.6, [round(v) for v in s["pos"]], s["fps"], s["calls"], s["tris"], s["crashes"]))
                slow.append(s["fps"])
            if s["stage"] == "done" or s["crashes"] >= 3:
                break
            pg.wait_for_timeout(400)
        s = pg.evaluate("window.__fs")
        print("END stage=%s next=%d crashes=%d grade=%s" % (s["stage"], s["next"], s["crashes"], s["grade"]))
        for line in logs[:10]:
            print("  ", line)
        b.close()


main()
