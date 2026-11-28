"""Click through every chapter like a player: each lesson to its end, then each board game to its result card.
python -I tools/chapters_check.py <out_dir> [WxH] [chapters]
The server port: --port N or the PS_PORT environment variable (default 5214).
"""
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
LESSON = {"israel": 17, "egypt": 18, "france": 19, "london": 20, "usa": 21, "japan": 22}


def answers(number):
    src = open(os.path.join(ROOT, "src", "lessons", f"l{number}.ts"), encoding="utf-8").read()
    found = re.findall(r"q: '(.*?)',\s*options: \[(.*?)\],\s*correct: (\d)", src, re.S)
    return {q: re.findall(r"'(.*?)'", options)[int(c)] for q, options, c in found}


def lesson(pg, number, shot, chapter):
    right, widgets, guard = answers(number), 0, 0
    while pg.is_visible("#lesson") and guard < 60:
        guard += 1
        options = pg.locator("#lesson-panel .option")
        if pg.locator("#lesson-panel .question").count() and options.count() and options.first.is_enabled():
            q = pg.inner_text("#lesson-panel .question")
            pg.get_by_role("button", name=right[q], exact=True).click()
        if pg.locator("#lesson-panel .widget").count():
            widgets += 1
            shot(f"{chapter}_widget{widgets}")
        pg.locator("#lesson-panel > button.primary").click()
    return guard, widgets


def board(pg, shot, chapter):
    """Press the first live button until the game closes; take a picture of the first rounds."""
    pg.wait_for_selector("#arcade:not([hidden])", timeout=10000)
    pg.wait_for_timeout(700)
    shot(f"{chapter}_game")
    presses = 0
    while pg.is_visible("#arcade") and presses < 160:
        presses += 1
        for selector in ("#arcade-body button.primary:enabled", "#arcade-body .macs button:enabled",
                         "#arcade-body button.runway:enabled", "#arcade-body button.hop:enabled:not([data-asked])",
                         "#arcade-body button.zone:enabled:not(.on)", "#arcade-body button.node:enabled"):
            target = pg.locator(selector)
            if target.count():
                target.first.click()
                break
        else:
            pg.wait_for_timeout(300)
        pg.wait_for_timeout(120)
        if presses == 3:
            shot(f"{chapter}_game_after")
    return presses


def main():
    out = sys.argv[1]
    w, h = [int(v) for v in (sys.argv[2] if len(sys.argv) > 2 else "1366x768").split("x")]
    chapters = (sys.argv[3] if len(sys.argv) > 3 else "egypt,france,london,usa,japan").split(",")
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True,
                              args=["--headless=new", "--use-angle=d3d11", "--enable-gpu"])
        ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900)
        ctx.add_init_script("if (!localStorage.getItem('ps-progress')) localStorage.setItem('ps-progress', '{\"open\":true}')")
        pg = ctx.new_page()
        logs = []
        pg.on("pageerror", lambda e: logs.append("PAGEERROR: " + str(e)))
        pg.on("console", lambda m: logs.append(m.text) if m.type == "error" else None)
        shot = lambda name: pg.screenshot(path=os.path.join(out, name + ".png"))
        for chapter in chapters:
            pg.goto(f"http://localhost:{PORT}/?region={chapter}&step={chapter}-lesson")
            pg.wait_for_selector("#menu:not([hidden])", timeout=90000)
            pg.wait_for_timeout(1500)
            shot(f"{chapter}_menu")
            pg.click("#start")
            pg.wait_for_selector("#lesson:not([hidden])")
            cards, widgets = lesson(pg, LESSON[chapter], shot, chapter)
            line = f"{chapter}: lesson {cards} clicks, {widgets} widgets"
            if chapter in ("israel", "usa"):
                pg.wait_for_function("window.__fs.gate >= 0 && window.__fs.mode === 'fly'", timeout=15000)
                pg.wait_for_timeout(2500)
                shot(f"{chapter}_game")
                line += "; flying game started"
            else:
                presses = board(pg, shot, chapter)
                # the open world shows the result as a card over the flight; the old menu flow as #result
                pg.wait_for_selector("#result:not([hidden]), #dialog:not([hidden])", timeout=10000)
                shot(f"{chapter}_result")
                card = '#dialog-panel' if pg.is_visible('#dialog') else '#result'
                line += f"; game finished after {presses} presses: {pg.inner_text(card)[:160]}"
            saved = pg.evaluate("JSON.parse(localStorage.getItem('ps-progress')).done")
            print(line, "| saved", sorted(saved))
        for line in sorted(set(logs)):
            print("  ", line[:300])
        b.close()


if __name__ == "__main__":
    main()
