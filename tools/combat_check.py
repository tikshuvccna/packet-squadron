"""The autopilot flies the combat sortie in headless Chrome; screenshots along the way and any page errors.
python -I tools/combat_check.py <out_dir> [warp] [extra query] [WxH] [max seconds]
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
    warp = sys.argv[2] if len(sys.argv) > 2 else "4"
    extra = sys.argv[3] if len(sys.argv) > 3 else ""
    w, h = [int(v) for v in (sys.argv[4] if len(sys.argv) > 4 else "1366x768").split("x")]
    limit = float(sys.argv[5]) if len(sys.argv) > 5 else 200
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True,
                              args=["--headless=new", "--use-angle=d3d11", "--enable-gpu"])
        ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900)
        pg = ctx.new_page()
        logs = []
        pg.on("console", lambda m: logs.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: logs.append("PAGEERROR: " + str(e)))
        mission = "" if "mission=" in extra else "mission=strike&"
        pg.goto(f"http://localhost:{PORT}/?auto&{mission}warp={warp}&{extra}")
        pg.wait_for_function("window.__fs !== undefined", timeout=90000)
        start, shots, seen, last_shot, fs = time.time(), 0, None, 0, {}
        low_fps = 999
        while time.time() - start < limit:
            fs = pg.evaluate("window.__fs")
            key = (fs["stage"], fs["wave"], fs["kills"] // 2)
            if (key != seen or time.time() - last_shot > 7) and shots < 40:
                time.sleep(0.25)
                pg.screenshot(path=os.path.join(out, f"{shots:02d}_{fs['stage']}_w{fs['wave']}_k{fs['kills']}.png"))
                print(f"{shots:02d} stage {fs['stage']} wave {fs['wave']} kills {fs['kills']} hp {fs['hp']} fps {fs['fps']}"
                      f" calls {fs['calls']} tris {fs['tris']} losses {fs['crashes']}")
                shots, seen, last_shot = shots + 1, key, time.time()
                low_fps = min(low_fps, fs["fps"])
            if fs["stage"] == "done":
                break
            time.sleep(0.4)
        print("END stage", fs.get("stage"), "kills", fs.get("kills"), "losses", fs.get("crashes"), "lowest fps", low_fps,
              "seconds", round(time.time() - start))
        for line in sorted(set(logs)):
            if "AudioContext" not in line:
                print("  ", line[:300])
        b.close()


if __name__ == "__main__":
    main()
