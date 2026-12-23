"""Game debugging suspended after the second reported post-observation crash.

Only explicitly named test executables in this Mod's build directory may use
the shared debugger. No environment/command-line bypass is provided.
"""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REASON = ('Game debugger attachment suspended after the crash reported following '
          'narrow_animation_20260907T133850152569Z; see research/PROGRESS_63.md. '
          'Only owned offline fixtures are permitted.')
FIXTURES = frozenset(('trace_fixture.exe', 'hot_trace_fixture.exe',
    'lifecycle_fixture.exe', 'context_write_fixture.exe', 'binding_fixture.exe',
    'end_capture_fixture.exe'))


def reject_game_attachment():
    raise RuntimeError(REASON)


def validate_fixture_path(path):
    image = Path(path).resolve()
    if image.parent != (ROOT / 'build').resolve() or image.name.lower() not in FIXTURES:
        raise RuntimeError(REASON)


def assert_debug_target_allowed(pid):
    # Query-only rights before debugger/full-access handles or process launch.
    kernel = c.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel.OpenProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.CloseHandle.restype = w.BOOL
    kernel.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD)]
    kernel.QueryFullProcessImageNameW.restype = w.BOOL
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        raise c.WinError(c.get_last_error())
    try:
        buffer = c.create_unicode_buffer(32768)
        size = w.DWORD(len(buffer))
        if not kernel.QueryFullProcessImageNameW(handle, 0, buffer, c.byref(size)):
            raise c.WinError(c.get_last_error())
        validate_fixture_path(buffer.value)
    finally:
        kernel.CloseHandle(handle)
