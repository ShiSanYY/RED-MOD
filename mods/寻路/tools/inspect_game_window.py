"""Read-only Windows window-style survey for an independent route overlay."""

from pathlib import Path
import ctypes as c
from ctypes import wintypes as w
import json
import sys

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/tools'))
from probe_running_game import find_game

U = c.WinDLL('user32', use_last_error=True)
U.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
U.GetWindowThreadProcessId.restype = w.DWORD
U.GetWindowLongPtrW.argtypes = [w.HWND, c.c_int]
U.GetWindowLongPtrW.restype = c.c_ssize_t
U.GetWindowTextLengthW.argtypes = [w.HWND]
U.GetWindowTextLengthW.restype = c.c_int
U.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, c.c_int]
U.GetWindowTextW.restype = c.c_int
U.IsWindowVisible.argtypes = [w.HWND]
U.IsWindowVisible.restype = w.BOOL
U.GetWindowRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
U.GetWindowRect.restype = w.BOOL
U.GetClientRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
U.GetClientRect.restype = w.BOOL
U.GetForegroundWindow.restype = w.HWND
CALLBACK = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)


def rectangle(rect):
    return [rect.left, rect.top, rect.right, rect.bottom]


game = find_game()
report = {'read_only': True, 'status': 'game_not_running', 'windows': []}
if game:
    pid = game[0]
    report.update(status='observed', pid=pid)
    foreground = U.GetForegroundWindow()

    @CALLBACK
    def collect(hwnd, _):
        owner = w.DWORD()
        U.GetWindowThreadProcessId(hwnd, c.byref(owner))
        if owner.value != pid:
            return True
        length = U.GetWindowTextLengthW(hwnd)
        title = c.create_unicode_buffer(length + 1)
        U.GetWindowTextW(hwnd, title, length + 1)
        outer, client = w.RECT(), w.RECT()
        U.GetWindowRect(hwnd, c.byref(outer))
        U.GetClientRect(hwnd, c.byref(client))
        report['windows'].append({
            'hwnd': hex(hwnd), 'title': title.value,
            'visible': bool(U.IsWindowVisible(hwnd)),
            'foreground': hwnd == foreground,
            'style': hex(U.GetWindowLongPtrW(hwnd, -16) & 0xffffffff),
            'ex_style': hex(U.GetWindowLongPtrW(hwnd, -20) & 0xffffffff),
            'outer_rect': rectangle(outer), 'client_rect': rectangle(client)})
        return True

    U.EnumWindows.argtypes = [CALLBACK, w.LPARAM]
    U.EnumWindows.restype = w.BOOL
    U.EnumWindows(collect, 0)
out = MOD / 'research/standalone-2976/GAME-WINDOW-STATE.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report))
