"""Create one empty Google Flow project with a REAL mouse click and print its URL (way A of E:\\imagegen-kit).
Playwright only reads the page. Stops at the first problem, no retries. Hold Esc to abort.
"""
import ctypes
import sys
import time
from ctypes import wintypes

sys.path.insert(0, r'E:\imagegen-kit')
import flowgen  # noqa: E402
import os_enter  # noqa: E402
import flow_a_download as dl  # noqa: E402
import flow_guard  # noqa: E402,F401  (maximises the window, blocks clicks that would miss it)
from playwright.sync_api import sync_playwright  # noqa: E402


def chrome_window(title):
    """The visible Google Chrome window whose caption starts with this page title."""
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(handle, _):
        caption = os_enter._title(handle)
        if (title and os_enter.u.IsWindowVisible(handle) and caption.startswith(title)
                and 'Chrome' in caption[len(title):]):
            found.append(handle)
        return True

    os_enter.u.EnumWindows(each, 0)
    return found[0] if len(found) == 1 else None


def main():
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            user_data_dir=str(flowgen.PROFILE_DIR), headless=False, viewport={'width': 1440, 'height': 900},
            args=['--start-maximized'])
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto('https://flow.google.com/?hl=en', wait_until='domcontentloaded')
            button = dl.wait_rect(page, dl.BTN_JS, 'New project', timeout=45)
            body = page.inner_text('body', timeout=5000).lower()
            if 'unusual activity' in body:
                print('STOPPED - Flow shows "unusual activity"')
                return 3
            if not button:
                page.screenshot(path=str(dl.OUT_ROOT / 'new-project-FAILED.png'))
                print('STOPPED - no "New project" button (signed out?). Nothing was clicked.')
                return 1
            time.sleep(4)
            page.bring_to_front()
            # the home page's title differs from a project's, which is what os_enter looks for: match this page's title
            title = page.title()
            window = os_enter.flow_window()
            print('page title: %r, found by os_enter: %s' % (title, bool(window)))
            window = window or chrome_window(title)
            if not window:
                print('STOPPED - the Flow window was not found; no click was made')
                return 2
            os_enter.flow_window = lambda: window
            if not os_enter.focus_flow():
                print('STOPPED - Windows refused to bring the window to the front; no click was made')
                return 2
            mapper = dl.Mapper(page)
            mapper.real_click(page.evaluate(dl.BTN_JS, 'New project'), 'New project')
            for _ in range(30):
                if '/project/' in page.url:
                    break
                page.wait_for_timeout(1000)  # not time.sleep: page.url only updates while Playwright is waiting
            if '/project/' not in page.url:
                page.screenshot(path=str(dl.OUT_ROOT / 'new-project-FAILED.png'))
                print('STOPPED - the click did not open a project')
                return 4
            time.sleep(5)
            print('PROJECT', page.url.split('?')[0])
        finally:
            ctx.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
