"""Easy mode as a first-time player sees it: press start, wait, press only the arrows.
python -I tools/easy_check.py <out_dir> [WxH]
The server port: --port N or the PS_PORT environment variable (default 5214).
"""
import os
import sys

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
    w, h = [int(v) for v in (sys.argv[2] if len(sys.argv) > 2 else "1366x768").split("x")]
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True,
                              args=["--headless=new", "--use-angle=d3d11", "--enable-gpu"])
        pg = b.new_context(viewport={"width": w, "height": h}).new_page()
        logs = []
        pg.on("pageerror", lambda e: logs.append("PAGEERROR: " + str(e)))
        pg.on("console", lambda m: logs.append(m.text) if m.type == "error" else None)
        shot = lambda name: pg.screenshot(path=os.path.join(out, name + ".png"))
        fs = lambda: pg.evaluate("window.__fs")
        pg.goto(f"http://localhost:{PORT}/")
        pg.wait_for_selector("#menu:not([hidden])", timeout=90000)
        print("handling chosen:", pg.inner_text("#assist button.on").split("\n")[0])
        # the settings are at the radio set, the mission log on the briefing board (the hangar menu)
        pg.click("#stations [data-station=radio]")
        pg.check("#open-all")
        pg.click("#stations [data-station=brief]")
        # the first battle of the story: in the open world it starts in the air at its beacon
        pg.locator("#campaign button", has_text="משימת קרב").click()
        shot("01_menu")
        pg.click("#start")
        pg.wait_for_timeout(3000)
        shot("02_start")
        pg.wait_for_function("window.__fs.world && window.__fs.world.type === 'waves' && window.__fs.stage === 'free'", timeout=60000)
        pg.wait_for_timeout(1500)
        s = fs()
        print("handed over: speed", round(s["speed"]), "height", round(s["pos"][1]), "crashes", s["crashes"])
        shot("03_my_turn")
        pg.keyboard.down("ArrowRight")
        pg.wait_for_timeout(2500)
        shot("04_turning")
        pg.keyboard.up("ArrowRight")
        pg.keyboard.down("ArrowDown")
        pg.wait_for_timeout(7000)
        shot("05_holding_down")
        pg.keyboard.up("ArrowDown")
        print("after holding down: height", round(fs()["pos"][1]), "crashes", fs()["crashes"])
        # let the nose help for a while, pressing the missile key now and then
        for k in range(14):
            pg.wait_for_timeout(2500)
            pg.keyboard.press("KeyE")
            if k in (4, 9, 13):
                shot(f"06_fight{k}")
        s = fs()
        print("fight: kills", s["kills"], "hp", s["hp"], "crashes", s["crashes"], "fps", s["fps"])
        pg.keyboard.press("KeyC")
        pg.keyboard.press("KeyC")
        pg.wait_for_timeout(1200)
        shot("07_cockpit")
        for line in sorted(set(logs)):
            print("  ", line[:300])
        b.close()


if __name__ == "__main__":
    main()
