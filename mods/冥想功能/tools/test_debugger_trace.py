"""Exercise CDB only against our own fixture; never selects a game process."""
from pathlib import Path
import json
import os
import queue
import subprocess
import threading
import time
from debug_target_policy import assert_debug_target_allowed

ROOT = Path(__file__).resolve().parents[1]


def main():
    folder = ROOT / 'research/debugger'
    debuggers = list((folder / 'portable').rglob('cdb.exe'))
    debuggers = [p for p in debuggers if 'amd64' in p.parts or 'x64' in p.parts]
    if len(debuggers) != 1:
        raise ValueError(f'Expected one x64 CDB, got {debuggers}')
    fixture = ROOT / 'build/trace_fixture.exe'
    env = os.environ.copy()
    symbols = folder / 'symbols'
    symbols.mkdir(exist_ok=True)
    env['_NT_SYMBOL_PATH'] = str(symbols)
    env['_NT_ALT_SYMBOL_PATH'] = ''
    target = subprocess.Popen([str(fixture), 'fixture_heartbeat.txt'], cwd=folder, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    messages = queue.Queue()
    def read_lines():
        for line in target.stdout:
            messages.put((time.monotonic(), line.strip()))
    threading.Thread(target=read_lines, daemon=True).start()
    result = {'scope': 'Own fixture only; no game attachment', 'fixture_pid': target.pid}
    try:
        _, ready = messages.get(timeout=5)
        if ready != f'READY {target.pid}':
            raise RuntimeError(f'Unexpected fixture start: {ready}')
        # One hardware execution breakpoint. Clear all our breakpoints before
        # quitting with detach. -pd also requests preservation on debugger exit.
        command = 'ba e 1 /1 trace_fixture!TracePoint ".echo TRACE_HIT; r rcx,rdx; k 3; bc *; .detach /h; q"; g'
        assert_debug_target_allowed(target.pid)
        run = subprocess.run([str(debuggers[0]), '-pd', '-p', str(target.pid), '-c', command],
                             cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, errors='replace', timeout=25,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        detached_at = time.monotonic()
        (folder / 'fixture_trace.log').write_text(run.stdout, encoding='utf-8')
        result['debugger_exit_code'] = run.returncode
        result['trace_hit'] = any(line.strip() == 'TRACE_HIT' for line in run.stdout.splitlines())
        result['known_argument_seen'] = '13572468' in run.stdout
        result['target_alive_after_detach'] = target.poll() is None
        beat_file = folder/'fixture_heartbeat.txt'
        result['file_heartbeat_at_detach'] = beat_file.read_text() if beat_file.exists() else None
        heartbeat_after = []
        end = time.monotonic() + 3
        while time.monotonic() < end and len(heartbeat_after) < 3:
            try:
                when, line = messages.get(timeout=0.5)
            except queue.Empty:
                continue
            if when > detached_at and line.startswith('HEARTBEAT '):
                heartbeat_after.append(line)
        result['post_detach_heartbeats'] = heartbeat_after
        result['file_heartbeat_after_wait'] = beat_file.read_text() if beat_file.exists() else None
        result['passed'] = run.returncode == 0 and result['trace_hit'] and result['known_argument_seen'] and result['target_alive_after_detach'] and len(heartbeat_after) == 3
    except Exception as exc:
        result['error'] = str(exc)
        result['passed'] = False
    finally:
        # This handle belongs exclusively to the fixture we created above.
        if target.poll() is None:
            target.terminate()
        target.wait(timeout=5)
        (folder / 'fixture_trace_result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))
    if not result['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
