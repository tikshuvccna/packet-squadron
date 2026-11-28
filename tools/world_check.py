"""Plays the open world in headless Chrome and takes pictures. The dev server must run.
python -I tools/world_check.py <out_dir> <what> [options]

what:
  missions <id,id,...> [assist]   start each mission at its beacon (?world&task=) and let the test pilot finish it
  fresh                            a new save: menu, take-off, intro, the first missions, the first lesson and its game
  oldsave                          a save from before the open world: progress kept, credits paid, the right next goal
  travel                           Israel done: fly into the routing gate, pick Egypt, arrive in Egypt's open world
  regions                          the open world of every region (the bonus ones too), from the gate
  extras                           a knowledge card, picking from the map, landing at the base and taking off again
  layout                           phone sizes: free flight, the map, a card, a drop and an escort; reports overlaps
  hangar                           the hangar menu: every station, buying upgrades, a plane, taking off, the engine's
                                   effect in flight, an old save, phone sizes (overlaps and clipping)
  iff                              a battle with friends and disguised foes: a shot at a relay is held back and explained
options: --port 5230 --warp 6
"""
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if not os.path.exists(CHROME):
    CHROME = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[1:]


def option(name, default):
    if name in ARGS:
        i = ARGS.index(name)
        value = ARGS[i + 1]
        del ARGS[i:i + 2]
        return value
    return default


PORT = option("--port", os.environ.get("PS_PORT", "5230"))
WARP = option("--warp", "6")
BASE = f"http://localhost:{PORT}/"
REGION = {"israel": 17, "egypt": 18, "france": 19, "london": 20, "usa": 21, "japan": 22}
BONUS = ["dubai", "sydney", "rome"]


def answers(number):
    src = open(os.path.join(ROOT, "src", "lessons", f"l{number}.ts"), encoding="utf-8").read()
    found = re.findall(r"q: '(.*?)',\s*options: \[(.*?)\],\s*correct: (\d)", src, re.S)
    return {q: re.findall(r"'(.*?)'", options)[int(c)] for q, options, c in found}


def save(done, **more):
    return json.dumps({"done": done, "open": more.pop("open", False), "assist": more.pop("assist", "easy"), "v": 2, **more})



class Run:
    def __init__(self, p, out, w=1366, h=768, touch=False, storage=None):
        self.out = out
        self.b = p.chromium.launch(executable_path=CHROME, headless=True,
                                   args=["--headless=new", "--use-angle=d3d11", "--enable-gpu"])
        self.ctx = self.b.new_context(viewport={"width": w, "height": h}, has_touch=touch, is_mobile=touch)
        if storage is not None:
            self.ctx.add_init_script(
                "if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); "
                f"localStorage.setItem('ps-progress', {json.dumps(storage)}); }}")
        self.pg = self.ctx.new_page()
        self.logs = []
        self.pg.on("console", lambda m: self.logs.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        self.pg.on("pageerror", lambda e: self.logs.append("PAGEERROR: " + str(e)))

    def shot(self, name):
        self.pg.screenshot(path=os.path.join(self.out, name + ".png"))

    def go(self, query, menu=False):
        self.pg.goto(BASE + "?" + query)
        self.pg.wait_for_function("window.__fs !== undefined", timeout=120000)
        if menu:
            self.pg.wait_for_selector("#menu:not([hidden])", timeout=60000)

    def fs(self):
        return self.pg.evaluate("window.__fs")

    def saved(self):
        return self.pg.evaluate("JSON.parse(localStorage.getItem('ps-progress') || '{}')")

    def wait(self, js, seconds, every=0.5):
        end = time.time() + seconds
        while time.time() < end:
            if self.pg.evaluate(js):
                return True
            time.sleep(every)
        return False

    def lesson(self, region):
        right = answers(REGION[region])
        guard = 0
        while self.pg.is_visible("#lesson") and guard < 60:
            guard += 1
            options = self.pg.locator("#lesson-panel .option")
            if self.pg.locator("#lesson-panel .question").count() and options.count() and options.first.is_enabled():
                q = self.pg.inner_text("#lesson-panel .question")
                self.pg.get_by_role("button", name=right[q], exact=True).click()
            self.pg.locator("#lesson-panel > button.primary").click()
        return guard

    def report(self):
        for line in sorted(set(self.logs)):
            if "AudioContext" not in line and "GPU stall" not in line:
                print("   log:", line[:300])

    def close(self):
        self.b.close()


def missions(p, out, ids, assist):
    for step_id in ids:
        region = step_id.split("-")[0]
        r = Run(p, out, storage=save({}, open=True, seen=["intro"], assist=assist))
        r.go(f"world&region={region}&task={step_id}&auto&warp={WARP}&assist={assist}")
        r.wait("window.__fs.world && window.__fs.world.task", 20)
        time.sleep(2)
        r.shot(f"{step_id}_1start")
        start = time.time()
        mid = False
        ok = False
        while not ok and time.time() - start < 420:
            if not mid and time.time() - start > 25:
                r.shot(f"{step_id}_2during")
                mid = True
            ok = r.wait(f"!!JSON.parse(localStorage.getItem('ps-progress')).done['{step_id}']", 5)
        time.sleep(1.5)
        r.shot(f"{step_id}_3done")
        fs = r.fs()
        print(f"{step_id}: {'DONE' if ok else 'NOT DONE'} in {round(time.time() - start)} s real;"
              f" crashes {fs['crashes']}, credits {fs['credits']}, world {json.dumps(fs['world'], ensure_ascii=False)[:160]}")
        print("   objective:", r.pg.inner_text("#objective"), "| comms:", r.pg.inner_text("#comms") if r.pg.is_visible("#comms") else "-")
        r.report()
        r.close()


def fresh(p, out):
    r = Run(p, out)
    r.go(f"auto&menu&warp={WARP}&assist=easy", menu=True)
    time.sleep(1.5)
    r.shot("fresh_01_menu")
    print("menu:", r.pg.inner_text("#fly"), "|", r.pg.inner_text("#wallet"))
    r.pg.click("#fly")
    time.sleep(2.5)
    r.shot("fresh_02_takeoff_intro")
    print("comms:", r.pg.inner_text("#comms") if r.pg.is_visible("#comms") else "-", "| objective:", r.pg.inner_text("#objective"))
    r.wait("window.__fs.stage === 'free'", 60)
    time.sleep(1)
    r.shot("fresh_03_free_flight")
    print("free flight:", r.pg.inner_text("#objective"), "| goal", r.fs()["world"])
    for step_id in ("israel-school", "israel-photo"):
        r.wait(f"window.__fs.world.task === '{step_id}'", 120)
        time.sleep(1)
        r.shot(f"fresh_04_{step_id}_started")
        print(step_id, "started:", r.pg.inner_text("#objective"))
        ok = r.wait(f"!!JSON.parse(localStorage.getItem('ps-progress')).done['{step_id}']", 400)
        time.sleep(1)
        r.shot(f"fresh_05_{step_id}_done")
        print(step_id, "done:", ok, "| comms:", r.pg.inner_text("#comms") if r.pg.is_visible("#comms") else "-",
              "| credits", r.fs()["credits"])
    # the lesson beacon opens a briefing card
    seen = r.wait("!document.getElementById('dialog').hidden", 240)
    # the way to the briefing room can pass a side mission's beacon: say not now and fly on
    while seen and 'משימת צד' in r.pg.inner_text("#dialog-panel"):
        print("on the way:", r.pg.inner_text("#dialog-panel")[:40].replace(chr(10), " / "), "-> not now")
        r.pg.get_by_role("button", name="לא עכשיו").click()
        time.sleep(4)
        seen = r.wait("!document.getElementById('dialog').hidden", 240)
    r.shot("fresh_06_lesson_card")
    print("lesson card:", seen, r.pg.inner_text("#dialog-panel")[:200].replace("\n", " / "))
    r.pg.get_by_role("button", name="לתדריך").click()
    r.pg.wait_for_selector("#lesson:not([hidden])")
    clicks = r.lesson("israel")
    print("lesson clicks:", clicks)
    r.wait("window.__fs.gate >= 0 && window.__fs.mode === 'fly'", 30)
    time.sleep(2)
    r.shot("fresh_07_rings_game")
    ok = r.wait("!document.getElementById('dialog').hidden", 300)
    r.shot("fresh_08_game_result")
    print("game result:", ok, r.pg.inner_text("#dialog-panel")[:200].replace("\n", " / "))
    r.pg.get_by_role("button", name="חזרה לטיסה").click()
    time.sleep(3)
    r.shot("fresh_09_back_in_world")
    s = r.saved()
    print("back in world:", r.pg.inner_text("#objective"), "| done", sorted(s["done"]), "| credits", s["credits"], "| seen", s.get("seen"))
    r.report()
    r.close()


def oldsave(p, out):
    old = json.dumps({"done": {"israel-school": 1, "israel-lesson": 1, "israel-game": 2, "israel-raid": 1, "egypt-lesson": 1},
                      "open": False, "assist": "easy", "paint": None, "plane": "plane_fighter", "low": None, "sea": 1})
    r = Run(p, out, storage=old)
    r.go("", menu=True)
    time.sleep(1.5)
    r.shot("old_01_menu")
    print("old save menu:", r.pg.inner_text("#menu-sub"), "|", r.pg.inner_text("#fly"), "|", r.pg.inner_text("#wallet"))
    r.pg.click("#stations [data-station=brief]")
    time.sleep(0.5)
    r.shot("old_02_log")
    print("log:", r.pg.inner_text("#campaign").replace("\n", " / ")[:300])
    r.pg.click("#fly")
    time.sleep(4)
    r.shot("old_03_world")
    s = r.saved()
    print("in world:", r.pg.inner_text("#objective"), "| goal", r.fs()["world"]["picked"], "| v", s.get("v"),
          "| credits", s.get("credits"), "| done", sorted(s["done"]))
    r.report()
    r.close()


def travel(p, out):
    israel = {k: 1 for k in ("israel-school", "israel-photo", "israel-lesson", "israel-game", "israel-low", "israel-raid")}
    r = Run(p, out, storage=save(israel, seen=["intro", "arrive-israel"]))
    r.go(f"world&region=israel&auto&warp={WARP}&assist=easy")
    time.sleep(2)
    r.shot("travel_01_israel_goal")
    print("goal:", r.fs()["world"]["picked"], "|", r.pg.inner_text("#objective"))
    ok = r.wait("!document.getElementById('dialog').hidden", 240)
    r.shot("travel_02_gate_map")
    print("gate card:", ok, r.pg.inner_text("#dialog-panel")[:200].replace("\n", " / "))
    r.pg.locator("#dialog-panel .regions button", has_text="מצרים").click()
    r.pg.wait_for_function("window.__fs && window.__fs.region === 'egypt' && window.__fs.mode === 'fly'", timeout=120000)
    time.sleep(3)
    r.shot("travel_03_egypt_arrival")
    print("arrived:", r.fs()["region"], r.fs()["mode"], "| comms:", r.pg.inner_text("#comms") if r.pg.is_visible("#comms") else "-",
          "| objective:", r.pg.inner_text("#objective"), "| url", r.pg.url)
    r.report()
    r.close()


def regions(p, out):
    for region in [*REGION, *BONUS]:
        r = Run(p, out, storage=save({}, open=True, seen=["intro"]))
        r.go(f"world&region={region}")
        time.sleep(4)
        r.shot(f"region_{region}")
        fs = r.fs()
        print(region, "| objective:", r.pg.inner_text("#objective"), "| tris", fs["tris"], "calls", fs["calls"], "fps", fs["fps"])
        r.report()
        r.close()


def extras(p, out):
    """A knowledge card (question, wrong then right), the map (pick a side mission), landing at the base and up again."""
    done = {k: 1 for k in ("israel-school", "israel-photo", "israel-lesson")}
    r = Run(p, out, storage=save(done, seen=["intro", "arrive-israel"]))
    # 600 m south of the first card (2700, 150, 2700), flying north into it
    r.go(f"world&region=israel&card=israel-1&warp=2&assist=beginner")
    ok = r.wait("!document.getElementById('dialog').hidden", 60)
    r.shot("extra_01_card")
    print("card question:", ok, r.pg.inner_text("#dialog-panel")[:160].replace("\n", " / "))
    right = answers(17)[r.pg.inner_text("#dialog-panel .question")]
    wrong = r.pg.locator("#dialog-panel .option").filter(has_not_text=right).first
    wrong.click()
    r.pg.get_by_role("button", name=right, exact=True).click()
    r.shot("extra_02_card_answered")
    print("after answers:", r.pg.inner_text("#dialog-panel .explain"))
    r.pg.get_by_role("button", name="להמשיך לטוס").click()
    time.sleep(1)
    s = r.saved()
    print("cards", s["cards"], "credits", s["credits"], "mode", r.fs()["mode"])
    r.pg.keyboard.press("KeyM")
    time.sleep(0.8)
    r.shot("extra_03_map")
    r.pg.locator("#map-list button", has_text="פעלולים").first.click()
    time.sleep(0.8)
    print("picked from the map:", r.fs()["world"]["picked"], "|", r.pg.inner_text("#objective"))
    r.report()
    r.close()
    # landing needs easy mode (it lands by itself) or a pilot
    r = Run(p, out, storage=save(done, seen=["intro", "arrive-israel"]))
    r.go(f"world&region=israel&warp={WARP}")
    time.sleep(2)
    r.pg.click("#mapbtn")
    time.sleep(0.5)
    r.pg.locator("#map-list button", has_text="נחיתה בבסיס").click()
    ok = r.wait("window.__fs.stage === 'done' || window.__fs.stage === 'rollout'", 240)
    r.shot("extra_04_landed")
    print("landed:", ok, r.fs()["stage"])
    ok = r.wait("window.__fs.stage === 'free'", 120)
    r.shot("extra_05_up_again")
    print("up again:", ok, "| crashes", r.fs()["crashes"])
    r.report()
    r.close()


PANELS = ["#objective", "#comms", "#map", "#buttons", "#dash", "#stick", "#lever", "#triggers", "#status", "#keyhelp", "#hint",
          "#gate-info", "#iff", "#triggers [data-weapon=flare]", "#triggers [data-weapon=rocket]"]


def overlaps(pg):
    """Pairs of visible HUD panels that overlap, and panels cut by the screen edge."""
    return pg.evaluate("""(ids) => {
      const box = (id) => { const e = document.querySelector(id); if (!e) return null;
        const s = getComputedStyle(e); if (e.closest('[hidden]') || s.display === 'none' || s.visibility === 'hidden') return null;
        if (id === '#warning' && !e.textContent) return null;
        const r = e.getBoundingClientRect(); return r.width && r.height ? r : null; };
      const out = [], rects = ids.map((id) => [id, box(id)]).filter(([, r]) => r);
      for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
        const [a, ra] = rects[i], [b, rb] = rects[j];
        if (document.querySelector(a).contains(document.querySelector(b))) continue;
        if (ra.left < rb.right - 1 && rb.left < ra.right - 1 && ra.top < rb.bottom - 1 && rb.top < ra.bottom - 1) out.push(a + ' x ' + b);
      }
      for (const [id, r] of rects) if (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1) out.push(id + ' clipped');
      return out; }""", PANELS + ["#warning"])


def layout(p, out):
    sizes = [(390, 780), (360, 640), (844, 390), (667, 375)]
    for w, h in sizes:
        tag = f"{w}x{h}"
        r = Run(p, out, w, h, touch=True, storage=save({"israel-school": 1}, open=True, seen=["intro"]))
        r.go("world&region=israel&touch")
        time.sleep(3)
        r.pg.evaluate("document.getElementById('comms').hidden = false")
        r.shot(f"layout_{tag}_1free")
        print(tag, "free flight overlaps:", overlaps(r.pg))
        r.pg.click("#mapbtn")
        time.sleep(0.8)
        r.shot(f"layout_{tag}_2map")
        cut = r.pg.evaluate("(() => { const p = document.getElementById('map-panel').getBoundingClientRect();"
                            " return [p.left < 0, p.right > innerWidth + 1, p.top < 0, p.bottom > innerHeight + 1]; })()")
        print(tag, "map panel cut (l,r,t,b):", cut)
        r.pg.click("#map-close")
        r.close()
        for step_id in ("france-drop", "egypt-escort"):
            region = step_id.split("-")[0]
            r = Run(p, out, w, h, touch=True, storage=save({}, open=True, seen=["intro"],
                                                              upgrades={"rockets": 1, "flares": 1}))
            r.go(f"world&region={region}&task={step_id}&touch")
            time.sleep(3)
            r.pg.evaluate("document.getElementById('comms').hidden = false")
            r.shot(f"layout_{tag}_3{step_id}")
            print(tag, step_id, "overlaps:", overlaps(r.pg))
            r.close()
        r = Run(p, out, w, h, touch=True, storage=save({"israel-school": 1, "israel-photo": 1}, open=True, seen=["intro"]))
        r.go("world&region=israel&touch&task=israel-lesson")
        time.sleep(3)
        r.shot(f"layout_{tag}_4lesson_card")
        cut = r.pg.evaluate("(() => { const p = document.getElementById('dialog-panel').getBoundingClientRect();"
                            " return [p.left < 0, p.right > innerWidth + 1, p.top < 0, p.bottom > innerHeight + 1]; })()")
        print(tag, "briefing card cut (l,r,t,b):", cut, "| visible:", r.pg.is_visible("#dialog"))
        r.report()
        r.close()


STATIONS = ["plane", "rack", "bench", "map", "brief", "radio", "photo"]


def hangar_overlaps(pg):
    return pg.evaluate("""() => { const ids = ['#h-top', '#h-panel', '#h-dock', '#fly', '#stations', '#wallet'];
      const r = ids.map(i => [i, document.querySelector(i)]).filter(([, e]) => e && !e.closest('[hidden]'))
        .map(([i, e]) => [i, e.getBoundingClientRect()]);
      const o = [];
      for (const [i, a] of r) if (a.left < -1 || a.top < -1 || a.right > innerWidth + 1 || a.bottom > innerHeight + 1) o.push(i + ' clipped');
      for (const [x, y] of [['#h-top', '#h-panel'], ['#h-panel', '#h-dock'], ['#h-top', '#h-dock']]) {
        const a = r.find(q => q[0] === x), c = r.find(q => q[0] === y);
        if (a && c && a[1].left < c[1].right - 1 && c[1].left < a[1].right - 1 && a[1].top < c[1].bottom - 1 && c[1].top < a[1].bottom - 1) o.push(x + ' x ' + y); }
      for (const b of document.querySelectorAll('#stations button, #fly'))
        { const q = b.getBoundingClientRect(); if (q.width < 36 || q.height < 36) o.push('small button ' + (b.dataset.station || b.id)); }
      const body = document.querySelector('#h-body'); if (body && !body.closest('[hidden]') && body.scrollWidth > body.clientWidth + 2) o.push('panel scrolls sideways');
      return o; }""")


def speed_after(p, out, upgrades, tag):
    """Take off from the hangar in easy mode and read the speed it holds at the same throttle."""
    done = {k: 1 for k in ("israel-school", "israel-photo", "israel-lesson")}
    r = Run(p, out, storage=save(done, seen=["intro", "arrive-israel"], upgrades=upgrades))
    r.go(f"warp={WARP}", menu=True)
    r.pg.click("#fly")
    r.wait("window.__fs.stage === 'free'", 120)
    time.sleep(2)
    r.pg.keyboard.down("KeyW")
    time.sleep(2.5)
    r.pg.keyboard.up("KeyW")
    time.sleep(4)
    r.shot(f"hangar_speed_{tag}")
    speed = r.fs()["speed"]
    r.close()
    return speed


def hangar(p, out):
    done = {k: 1 for k in ("israel-school", "israel-photo", "israel-lesson", "israel-game", "israel-low", "israel-raid")}
    r = Run(p, out, storage=save(done, credits=2000, seen=["intro"]))
    r.go("", menu=True)
    time.sleep(2)
    r.shot("hangar_00_home")
    print("home:", r.pg.inner_text("#fly").replace("\n", " / "), "| wallet:", r.pg.inner_text("#wallet"), "| overlaps", hangar_overlaps(r.pg))
    # pointing at the plane in the room opens its station
    r.pg.mouse.click(683, 430)
    time.sleep(1.2)
    print("clicked the plane in the room ->", r.pg.inner_text("#h-title") if r.pg.is_visible("#h-panel") else "(nothing)")
    r.pg.keyboard.press("Escape")
    time.sleep(0.8)
    for i, s in enumerate(STATIONS):
        r.pg.click(f"#stations [data-station={s}]")
        time.sleep(1.2)
        r.shot(f"hangar_{i + 1:02d}_{s}")
        print(s, "| title:", r.pg.inner_text("#h-title"), "| overlaps", hangar_overlaps(r.pg), "| tris", r.fs()["tris"])
    # the keyboard: the left arrow goes on, Esc goes back to the middle
    r.pg.keyboard.press("ArrowLeft")
    time.sleep(0.3)
    print("arrow from photo ->", r.pg.inner_text("#h-title"))
    r.pg.keyboard.press("Escape")
    time.sleep(0.3)
    print("Esc -> panel hidden:", r.pg.is_hidden("#h-panel"))
    # the number keys open the stations (3: the work bench)
    r.pg.keyboard.press("Digit3")
    time.sleep(1.2)
    before = r.saved()["credits"]
    for _ in range(3):
        r.pg.click("[data-upgrade=engine]")
        time.sleep(0.3)
    r.shot("hangar_20_bought")
    s = r.saved()
    print("bought engine x3:", s.get("upgrades"), "credits", before, "->", s["credits"], "| shop line:",
          r.pg.locator(".item", has_text="מנוע").inner_text().replace("\n", " / "))
    r.pg.click("[data-upgrade=flares]")
    r.pg.click("#stations [data-station=rack]")
    time.sleep(0.8)
    r.pg.click("[data-upgrade=rockets]")
    time.sleep(0.3)
    print("rockets bought:", r.saved().get("upgrades"))
    r.pg.click("#stations [data-station=plane]")
    time.sleep(0.8)
    second = r.pg.locator("#planes button:enabled").nth(1)
    name = second.inner_text()
    second.click()
    time.sleep(2)
    r.shot("hangar_21_plane_chosen")
    print("plane chosen:", name, "->", r.saved().get("plane"), "| stats:", r.pg.inner_text("#plane-stats").replace("\n", " "))
    r.pg.click("#stations [data-station=map]")
    time.sleep(0.8)
    print("map:", r.pg.inner_text("#h-regions").replace("\n", " "), "|", r.pg.inner_text("#map-fly"))
    r.pg.click("#map-fly")
    ok = r.wait("window.__fs.mode === 'fly'", 30)
    time.sleep(2)
    r.shot("hangar_22_took_off")
    print("took off from the map table:", ok, r.fs()["mode"], r.fs()["stage"])
    r.report()
    r.close()
    slow, fast = speed_after(p, out, {}, "engine0"), speed_after(p, out, {"engine": 3}, "engine3")
    print(f"easy mode, same throttle: engine 0 holds {slow * 3.6:.0f} km/h, engine 3 holds {fast * 3.6:.0f} km/h")
    # a save from before the workshop
    old = json.dumps({"done": {"israel-school": 1, "israel-lesson": 1}, "open": False, "assist": "easy", "v": 2, "credits": 300})
    r = Run(p, out, storage=old)
    r.go("", menu=True)
    r.pg.click("#stations [data-station=rack]")
    time.sleep(0.8)
    r.pg.click("[data-upgrade=gun]")
    time.sleep(0.3)
    s = r.saved()
    print("old save: upgrades", s.get("upgrades"), "credits", s.get("credits"), "iff", s.get("iff"))
    r.report()
    r.close()
    for w, h in [(390, 780), (360, 640), (844, 390), (667, 375)]:
        r = Run(p, out, w, h, touch=True, storage=save(done, credits=900, seen=["intro"]))
        r.go("touch", menu=True)
        time.sleep(1.5)
        problems = {"home": hangar_overlaps(r.pg)}
        r.shot(f"hangar_{w}x{h}_home")
        for s in STATIONS:
            r.pg.tap(f"#stations [data-station={s}]")
            time.sleep(1.1)
            problems[s] = hangar_overlaps(r.pg)
            if s in ("bench", "plane", "brief", "map"):
                r.shot(f"hangar_{w}x{h}_{s}")
        print(f"{w}x{h}:", {k: v for k, v in problems.items() if v} or "no overlaps or clipping")
        r.report()
        r.close()


def iff(p, out):
    """Teacher mode, so the battle identifies by the region's rule. Easy mode steers to the targets by itself."""
    for step_id in ("israel-raid", "london-raid"):
        region = step_id.split("-")[0]
        r = Run(p, out, storage=save({}, open=True, seen=["intro"]))
        r.go(f"world&region={region}&task={step_id}")
        r.wait("window.__fs.world && window.__fs.world.task", 30)
        seen, held, end = set(), None, time.time() + 80
        while time.time() < end and len(seen) < 2:
            st = r.pg.evaluate("""() => { const l = document.getElementById('lock'), em = l.querySelector('em');
              return { on: !l.hidden && !em.hidden, ally: l.classList.contains('ally'), ip: em.textContent }; }""")
            kind = "ally" if st["ally"] else "foe"
            if st["on"] and kind not in seen:
                seen.add(kind)
                r.shot(f"iff_{step_id}_{kind}")
                print(step_id, "locked", kind, st["ip"])
                if kind == "ally":
                    r.pg.keyboard.press("KeyE")
                    time.sleep(0.4)
                    held = r.pg.inner_text("#toast")
                    r.shot(f"iff_{step_id}_held")
            time.sleep(0.3)
        print(step_id, "| our network:", r.pg.inner_text("#iff").replace("\n", " "), "| shot at a relay:", held)
        r.report()
        r.close()


def main():
    out, what = ARGS[0], ARGS[1]
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        if what == "missions":
            missions(p, out, ARGS[2].split(","), ARGS[3] if len(ARGS) > 3 else "easy")
        elif what == "fresh":
            fresh(p, out)
        elif what == "oldsave":
            oldsave(p, out)
        elif what == "travel":
            travel(p, out)
        elif what == "regions":
            regions(p, out)
        elif what == "extras":
            extras(p, out)
        elif what == "layout":
            layout(p, out)
        elif what == "hangar":
            hangar(p, out)
        elif what == "iff":
            iff(p, out)


if __name__ == "__main__":
    main()
