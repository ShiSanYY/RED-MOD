"""Bounded original update/end recording; no additional game function calls.

Default: record one ordinary update, at most 3 seconds. --dance: also arm the
already-loaded request observer and its passive stage/body capture; wait for the
user to trigger an original dance only after READ_ONLY_CAPTURE_READY appears.
Both observers cancel via finally. Never unload or restart the game.
"""
import argparse
import configparser
import io
import json
import os
import subprocess
import sys
import time
from load_native_trial import modules, sha
from probe_playback_clock import open_session
from probe_running_game import ROOT

BUILD = ROOT / 'build/sequence-lifecycle-observer'
CONFIG = BUILD / 'SequenceLifecycle.ini'
LOG = BUILD / 'SequenceLifecycle.jsonl'
DLL_NAME = 'SequenceLifecycle.dll'
OBSERVED_EVENTS = ('sequence_update_return', 'stage_callback_28')
CAPACITY = 16
FORCE_DANCE = False


def config():
    value = configparser.ConfigParser()
    value.optionxform = str
    value.read(CONFIG, encoding='ascii')
    return value


def set_capture(raw, enabled, serial):
    raw['Observer']['Capture'] = str(enabled)
    raw['Observer']['RequestSerial'] = str(serial)
    output = io.StringIO()
    raw.write(output)
    temporary = CONFIG.with_suffix('.pending.ini')
    temporary.write_text(output.getvalue(), encoding='ascii')
    os.replace(temporary, CONFIG)


def lines(raw):
    # A producer may still be writing its final line. Consume complete lines only.
    return [json.loads(line) for line in raw.splitlines(keepends=True) if line.endswith('\n')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--dance', action='store_true', default=FORCE_DANCE)
    args = parser.parse_args()
    game, _ = open_session()
    if game[0] != args.pid:
        raise ValueError('Game process changed')
    dll = BUILD / DLL_NAME
    manifest = json.loads((BUILD / 'BUILD.json').read_text(encoding='utf-8-sig'))
    loaded = [m for m in modules(args.pid) if m['path'].name.lower() == dll.name.lower()]
    if sha(dll) != manifest['dll_sha256'] or len(loaded) != 1 or loaded[0]['path'].resolve() != dll.resolve():
        raise ValueError('Exact lifecycle observer must already be loaded')
    old = lines(LOG.read_text())
    if not any(r.get('event') == 'ready_passthrough' for r in old):
        raise ValueError('Lifecycle observer did not initialize')
    recorded = sum(r.get('event') in OBSERVED_EVENTS for r in old)
    if recorded > (CAPACITY-3 if args.dance else CAPACITY-1):
        raise ValueError('Observer lifetime budget insufficient; no automatic reload')
    raw = config()
    settings = raw['Observer']
    serial = settings.getint('RequestSerial')+1
    if settings.getint('Enabled') != 1 or settings.getint('Capture') != 0 or not 0 < serial < 0xfffffffe:
        raise ValueError('Observer disabled or capture already pending')
    offset = LOG.stat().st_size
    report = {'pid': args.pid, 'serial': serial, 'mode': 'dance' if args.dance else 'update',
              'added_game_calls': False, 'game_files_written': False, 'debugger_started': False}

    def tail():
        with LOG.open('rb') as file:
            file.seek(offset)
            return file.read().decode('ascii')

    try:
        set_capture(raw, 1, serial)
        deadline = time.monotonic()+3
        while time.monotonic() < deadline:
            if any(r.get('event') == 'armed' and r.get('serial') == serial for r in lines(tail())):
                break
            time.sleep(.05)
        else:
            raise ValueError('No lifecycle armed acknowledgement')
        if args.dance:
            report['capture_exit_code'] = subprocess.call(
                [sys.executable, str(ROOT/'tools/capture_sequence_request.py'), '--bindings', '--pid', str(args.pid)], cwd=ROOT)
            time.sleep(.5)
        else:
            deadline = time.monotonic()+3
            while time.monotonic() < deadline:
                if any(r.get('event') == 'sequence_update_return' and r.get('serial') == serial for r in lines(tail())):
                    break
                time.sleep(.05)
            else:
                raise ValueError('No matching update within 3 seconds')
    finally:
        latest = config()
        if latest['Observer'].getint('RequestSerial') == serial:
            set_capture(latest, 0, serial+1)
            report['cancel_requested'] = True
        time.sleep(.2)
        report['events'] = lines(tail())
        path = BUILD/('capture-'+str(time.time_ns())+'.json')
        path.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps({'report': str(path), **report}, indent=2), flush=True)


if __name__ == '__main__':
    main()
