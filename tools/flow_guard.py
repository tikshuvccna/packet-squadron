"""Safety for the real-input Flow scripts in E:\\imagegen-kit (the kit itself is not edited).

Importing this module:
  1. maximises the Flow window before it is used, so the 1440x900 page fits inside the window;
  2. blocks every real click unless the window under the cursor IS the Flow window;
  3. asks Windows to keep the display on while the script runs (ends with the process, no setting is changed).
Without (2) a click below the window's edge lands on whatever is behind it (happened 2026-11-26).

Run as a script, with the same arguments as the kit script it wraps:
  python tools/flow_guard.py send jobs.json --project <url> --only ID
  python tools/flow_guard.py download --project <url> --count 2
"""
import ctypes
import sys
import time
from ctypes import wintypes

sys.path.insert(0, r'E:\imagegen-kit')
import os_enter  # noqa: E402
import rnd_curs  # noqa: E402

SW_MAXIMIZE = 3
GA_ROOT = 2

u = ctypes.WinDLL('user32')  # a private handle, so the type settings below do not affect the kit
u.WindowFromPoint.argtypes = [wintypes.POINT]
u.WindowFromPoint.restype = wintypes.HWND
u.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
u.GetAncestor.restype = wintypes.HWND
u.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]

_focus = os_enter.focus_flow
_click = rnd_curs.click


def window_at(x, y):
    """The top-level window that a click at this screen point would reach."""
    return u.GetAncestor(u.WindowFromPoint(wintypes.POINT(x, y)), GA_ROOT)


def cursor():
    point = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(point))
    return point.x, point.y


def wait_for_still_mouse(still=8.0, limit=90.0):
    """True once nobody has moved the mouse for `still` seconds; False if that does not happen within `limit`."""
    start = since = time.time()
    last = cursor()
    while time.time() - since < still:
        time.sleep(0.25)
        now = cursor()
        if now != last:
            last, since = now, time.time()
        if time.time() - start > limit:
            return False
    return True


def focus_maximised():
    if not wait_for_still_mouse():
        print('STOPPED - the mouse keeps moving; real clicks need it untouched')
        return False
    window = os_enter.flow_window()
    if not window:
        return False
    u.ShowWindow(window, SW_MAXIMIZE)
    time.sleep(1.0)
    return _focus()


def click_only_on_flow(*args, **kwargs):
    x, y = cursor()
    if window_at(x, y) != os_enter.flow_window():
        raise RuntimeError('STOPPED - the window under the cursor at (%d,%d) is not Flow; no click was made' % (x, y))
    return _click(*args, **kwargs)


os_enter.focus_flow = focus_maximised
rnd_curs.click = click_only_on_flow
# ES_CONTINUOUS | ES_DISPLAY_REQUIRED | ES_SYSTEM_REQUIRED
ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000002 | 0x00000001)

if __name__ == '__main__':
    mode = sys.argv.pop(1) if len(sys.argv) > 1 else ''
    if mode not in ('send', 'download'):
        sys.exit('usage: flow_guard.py send|download <kit script arguments>')
    kit = __import__('flow_a_' + mode)
    try:
        sys.exit(kit.main())
    except KeyboardInterrupt as error:
        print(str(error) or 'interrupted')
        sys.exit(9)
