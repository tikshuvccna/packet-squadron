"""Click through the campaign like a player: menu, the whole lesson, the quiz, into the ring game.
python -I tools/campaign_check.py <out_dir> [WxH]
The server port: --port N or the PS_PORT environment variable (default 5214).
"""
import json
import os
import re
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
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def correct_answers():
    """question text -> the text of the right option, read from the lesson file."""
    src = open(os.path.join(ROOT, "src", "lessons", "l17.ts"), encoding="utf-8").read()
    found = re.findall(r"q: '(.*?)',\s*options: \[(.*?)\],\s*correct: (\d)", src, re.S)
    return {q: re.findall(r"'(.*?)'", options)[int(c)] for q, options, c in found}


def main():
    out = sys.argv[1]
    w, h = [int(v) for v in (sys.argv[2] if len(sys.argv) > 2 else "1366x768").split("x")]
    os.makedirs(out, exist_ok=True)
    answers = correct_answers()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True,
                              args=["--headless=new", "--use-angle=d3d11", "--enable-gpu"])
        ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900)
        pg = ctx.new_page()
        logs = []
        pg.on("console", lambda m: logs.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: logs.append("PAGEERROR: " + str(e)))
        shot = lambda name: pg.screenshot(path=os.path.join(out, name + ".png"))
        pg.goto(f"http://localhost:{PORT}/")
        pg.wait_for_selector("#menu:not([hidden])", timeout=90000)
        shot("01_menu_first_visit")
        print("steps open:", pg.eval_on_selector_all("#campaign button", "e => e.map(b => !b.disabled)"))
        # the settings are at the radio set, the mission log on the briefing board (the hangar menu)
        pg.click("#stations [data-station=radio]")
        pg.check("#open-all")
        pg.click("#stations [data-station=brief]")
        pg.locator("#campaign button", has_text="תדריך").first.click()
        pg.click("#start")
        pg.wait_for_selector("#lesson:not([hidden])")
        seen, widgets, guard = 0, 0, 0
        while pg.is_visible("#lesson") and guard < 60:
            guard += 1
            if pg.is_visible("#lesson-panel .question") and pg.locator("#lesson-panel .option").count():
                q = pg.inner_text("#lesson-panel .question")
                pg.get_by_role("button", name=answers[q], exact=True).click()
                if seen == 0:
                    shot("03_check_answered")
                    seen = 1
            if pg.locator("#lesson-panel .widget").count():
                widgets += 1
                if widgets == 1:
                    for n in (0, 1):
                        pg.locator("#lesson-panel .bit").nth(n).click()
                shot(f"04_widget{widgets}")
            if guard == 1:
                shot("02_first_card")
            button = pg.locator("#lesson-panel > button.primary")
            if button.inner_text() == "למשחק":
                shot("05_quiz_passed")
                print("summary:", pg.inner_text("#lesson-panel .question"))
            button.click()
        print("cards clicked:", guard, "widgets:", widgets)
        pg.wait_for_timeout(3500)
        shot("06_rings_start")
        print("state:", json.dumps(pg.evaluate("window.__fs"), ensure_ascii=False)[:220])
        # keys: the arrows must steer in flight
        x0 = pg.evaluate("window.__fs.pos[0]")
        pg.keyboard.down("ArrowRight")
        pg.wait_for_timeout(1500)
        pg.keyboard.up("ArrowRight")
        pg.wait_for_timeout(500)
        print("steering right moved x by", round(pg.evaluate("window.__fs.pos[0]") - x0, 1))
        print("saved:", pg.evaluate("localStorage.getItem('ps-progress')"))
        for line in sorted(set(logs)):
            if "AudioContext" not in line:
                print("  ", line[:300])
        b.close()


if __name__ == "__main__":
    main()
