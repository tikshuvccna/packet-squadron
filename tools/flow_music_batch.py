"""Make a few songs in Google Flow Music, politely: a visible window, human pauses, and a full stop at the first
problem (nothing is retried). It reuses the page steps of the shared tool flow_music.py (not edited) but starts the
browser itself, with no setting that hides that it is automated.

  python tools/flow_music_batch.py ps-menu ps-flight-sky ps-combat
  python tools/flow_music_batch.py --download <session url> <tag>      (only download what a session already has)
FLOW_TOOLS must name the folder that holds the shared flow_music.py and flowgen.py.

Prompts: music/music-prompts.md. Songs: music/raw/. A tag whose two songs are already there is skipped.
Never run it while another script uses the same Chrome profile.
"""
import os
import pathlib
import random
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
if not os.environ.get('FLOW_TOOLS'):
    sys.exit(__doc__)
sys.path.insert(0, os.environ['FLOW_TOOLS'])
sys.stdout.reconfigure(encoding='utf-8')
import flow_music as fm  # noqa: E402
import flowgen  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PROMPTS = ROOT / 'music' / 'music-prompts.md'
OUT = ROOT / 'music' / 'raw'
BAD = re.compile(r'unusual activity|out of credits|not enough credits|insufficient credits|something went wrong|'
                 r'rate limit|too many requests|generation failed', re.I)


def stop(page, why):
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        page.screenshot(path=str(OUT / 'stopped.png'))
    except Exception:
        pass
    fm.log('STOPPED: ' + why + ' (screenshot music/raw/stopped.png). Nothing is retried.')
    sys.exit(2)


def pause(page, low, high):
    page.wait_for_timeout(int(random.uniform(low, high) * 1000))


def check(page):
    found = BAD.search(page.inner_text('body'))
    if found:
        stop(page, 'the page says "%s"' % found.group(0))


def generate(page, prompt, timeout_s=720):
    page.get_by_role('button', name='New session').first.click()
    pause(page, 4, 8)
    check(page)
    before = set(fm.song_labels(page))
    box = page.get_by_role('textbox', name='Chat message').first
    if not box.count():
        box = page.locator('textarea').first
    box.click()
    pause(page, 1.5, 4)
    box.fill(prompt)
    pause(page, 4, 9)
    page.get_by_role('button', name='Send message').first.click()
    fm.log('Prompt sent.')
    started = time.time()
    while time.time() - started < timeout_s:
        page.wait_for_timeout(20000)
        check(page)
        busy = re.search(r'\b\d{1,2}%|Generating|Creating', page.inner_text('body'))
        new = [x for x in fm.song_labels(page) if x not in before]
        fm.log('%ds: %d song(s)%s' % (time.time() - started, len(new), ' - still rendering' if busy else ''))
        if len(new) >= 2 and not busy:
            fm.log('Session: ' + page.url)
            return
    stop(page, 'no two songs after %d seconds, session %s' % (timeout_s, page.url))


def session_songs(page):
    """The "more options" buttons of the songs in the open session (two songs may share a title; the player bar at the
    bottom is left out)."""
    found = []
    for b in page.locator('button[aria-label^="More options for"]').all():
        box = b.bounding_box() if b.is_visible() else None
        if box is None:
            b.scroll_into_view_if_needed(timeout=3000) if b.count() else None
            box = b.bounding_box()
        if box and box['y'] < page.viewport_size['height'] - 70:
            found.append(b)
    return found


def download_only(url, tag):
    """Download the songs that a session already has. Nothing is generated."""
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(user_data_dir=str(flowgen.PROFILE_DIR), headless=False,
                                                    accept_downloads=True, viewport={'width': 1440, 'height': 900})
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(url, wait_until='domcontentloaded')
        pause(page, 9, 14)
        if page.get_by_role('button', name='Log in').count():
            stop(page, 'not signed in to Flow Music')
        check(page)
        page.screenshot(path=str(OUT / 'session.png'))
        every = page.locator('button[aria-label^="More options for"]')
        for i in range(every.count()):
            b = every.nth(i)
            fm.log('button %d: %r visible=%s at %s' % (i, b.get_attribute('aria-label'), b.is_visible(), b.bounding_box()))
        songs = session_songs(page)
        fm.log('%d song(s) in the session' % len(songs))
        for n, button in enumerate(songs, 1):
            if n > 1:
                pause(page, 20, 40)
                songs = session_songs(page)
                button = songs[n - 1]
            label = button.get_attribute('aria-label')
            button.scroll_into_view_if_needed()
            pause(page, 1, 2.5)
            button.click()
            pause(page, 1.2, 2.5)
            option = fm.open_format_item(page, 'MP3')
            if option is None:
                stop(page, 'the download menu did not open for ' + label)
            option.focus()
            with page.expect_download(timeout=90000) as d:
                page.keyboard.press('Enter')
            title = re.sub(r'[\\/:*?"<>|]', '', label.replace('More options for ', ''))
            target = OUT / ('%s-%d %s.mp3' % (tag, n, title))
            d.value.save_as(str(target))
            fm.log('Saved ' + target.name)
            for _ in range(2):
                page.keyboard.press('Escape')
                pause(page, 0.4, 0.9)
            check(page)
        page.screenshot(path=str(OUT / 'session-after.png'))
        ctx.close()


def main():
    tags = sys.argv[1:]
    if not tags:
        sys.exit(__doc__)
    if tags[0] == '--download':
        download_only(tags[1], tags[2])
        return
    todo = [t for t in tags if len(list(OUT.glob(t + '-*.mp3'))) < 2]
    prompts = {t: fm.read_prompt(PROMPTS, t) for t in todo}   # fails here, before any browser, if a tag is missing
    if not todo:
        fm.log('All songs are already there.')
        return
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(user_data_dir=str(flowgen.PROFILE_DIR), headless=False,
                                                    accept_downloads=True, viewport={'width': 1440, 'height': 900})
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(fm.HOME, wait_until='domcontentloaded')
        pause(page, 7, 11)
        OUT.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(OUT / 'opened.png'))
        if page.get_by_role('button', name='Log in').count():
            stop(page, 'not signed in to Flow Music')
        check(page)
        for i, tag in enumerate(todo):
            if i:
                wait = random.uniform(70, 170)
                fm.log('Pause %.0f s before the next one.' % wait)
                page.wait_for_timeout(int(wait * 1000))
            fm.log('=== ' + tag)
            generate(page, prompts[tag])
            pause(page, 8, 18)
            saved = fm.download(page, OUT, tag, 'MP3')
            if len(saved) < 2:
                stop(page, 'only %d of 2 songs downloaded, session %s' % (len(saved), page.url))
            check(page)
        fm.log('All done.')
        pause(page, 3, 6)
        ctx.close()


if __name__ == '__main__':
    main()
