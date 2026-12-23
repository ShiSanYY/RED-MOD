"""Bounded debugger attach/detach preflight. No game breakpoints or function calls.

Debug attachment briefly suspends execution; this is not read-only sampling.
Never terminates the game or forcibly kills a debugger on timeout.
"""
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import json
import os
import subprocess
import time
from probe_running_game import ROOT, inspect, find_game, K
from debug_target_policy import reject_game_attachment

K.CheckRemoteDebuggerPresent.argtypes = [w.HANDLE, c.POINTER(w.BOOL)]
K.CheckRemoteDebuggerPresent.restype = w.BOOL
K.GetProcessTimes.argtypes = [w.HANDLE] + [c.POINTER(c.c_uint64)] * 4
K.GetProcessTimes.restype = w.BOOL


def main():
    reject_game_attachment()
    initial = inspect()
    game = find_game()
    if not game or initial.get('pid') != game[0] or not initial.get('actor_survey', {}).get('stable'):
        raise ValueError('Stable validated game required')
    handle = K.OpenProcess(0x400, False, game[0])
    if not handle:
        raise c.WinError(c.get_last_error())
    def debugged():
        value = w.BOOL()
        if not K.CheckRemoteDebuggerPresent(handle, c.byref(value)):
            raise c.WinError(c.get_last_error())
        return bool(value.value)
    def cpu_ticks():
        values = [c.c_uint64() for _ in range(4)]
        if not K.GetProcessTimes(handle, *(c.byref(v) for v in values)):
            raise c.WinError(c.get_last_error())
        return values[2].value + values[3].value
    folder = ROOT/'research/debugger'
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    result = {'utc': stamp, 'game_pid': game[0], 'scope': __doc__}
    try:
        if debugged():
            raise ValueError('An existing debugger is attached; refusing interference')
        env = os.environ.copy()
        env['_NT_SYMBOL_PATH'] = str(folder/'symbols')
        env['_NT_ALT_SYMBOL_PATH'] = ''
        command = '.echo GAME_ATTACH_OK; r rip; .detach /h; q'
        proc = subprocess.Popen([str(folder/'portable/amd64/cdb.exe'), '-pd', '-p', str(game[0]), '-c', command],
                                cwd=folder, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors='replace',
                                creationflags=subprocess.CREATE_NO_WINDOW)
        result['debugger_pid'] = proc.pid
        try:
            output, _ = proc.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            # Queue a detach request if CDB is waiting for console input.
            proc.stdin.write('.detach /h; q\n')
            proc.stdin.flush()
            try:
                output, _ = proc.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                result['status'] = 'debugger_pending_do_not_kill'
                result['debugger_attached_now'] = debugged()
                print(json.dumps(result), flush=True)
                return
        (folder/f'game_attach_{stamp}.log').write_text(output, encoding='utf-8')
        result['debugger_exit_code'] = proc.returncode
        result['attach_marker_seen'] = any(line.strip() == 'GAME_ATTACH_OK' for line in output.splitlines())
        result['debugger_attached_after'] = debugged()
        first = cpu_ticks()
        time.sleep(0.5)
        result['post_detach_cpu_ticks'] = cpu_ticks() - first
        after = find_game()
        result['same_game_process'] = bool(after and after[:3] == game[:3])
        result['passed'] = proc.returncode == 0 and result['attach_marker_seen'] and not result['debugger_attached_after'] and result['same_game_process'] and result['post_detach_cpu_ticks'] > 0
    finally:
        K.CloseHandle(handle)
        (folder/f'game_attach_{stamp}.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
