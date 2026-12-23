"""Arm the bounded passive observer alongside a passive sequence recording.

The DLL only forwards existing calls. This script issues no playback request.
It cancels its capture setting in finally and never unloads the pinned DLL.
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

BUILD = ROOT / 'build/sequence-observer'
CONFIG = BUILD / 'SequenceObserver.ini'
LOG = BUILD / 'SequenceObserver.jsonl'


def config():
    value = configparser.ConfigParser()
    value.optionxform = str
    value.read(CONFIG, encoding='ascii')
    return value


def set_capture(raw, enabled, serial):
    raw['Observer']['Capture'] = str(enabled)
    raw['Observer']['RequestSerial'] = str(serial)
    out = io.StringIO()
    raw.write(out)
    temporary = CONFIG.with_suffix('.pending.ini')
    temporary.write_text(out.getvalue(), encoding='ascii')
    os.replace(temporary, CONFIG)


def main():
    global BUILD, CONFIG, LOG
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--bindings', action='store_true')
    args = parser.parse_args()
    if args.bindings:
        BUILD = ROOT / 'build/sequence-observer-bindings'
        CONFIG = BUILD / 'SequenceObserver.ini'
        LOG = BUILD / 'SequenceObserver.jsonl'
    game, _ = open_session()
    if game[0] != args.pid:
        raise ValueError('Game process changed')
    dll = BUILD / 'SequenceObserver.dll'
    manifest = json.loads((BUILD / 'BUILD.json').read_text(encoding='utf-8-sig'))
    loaded = [m for m in modules(args.pid) if m['path'].name.lower() == dll.name.lower()]
    if sha(dll) != manifest['dll_sha256'] or len(loaded) != 1 or loaded[0]['path'].resolve() != dll.resolve():
        raise ValueError('Exact observer must already be loaded')
    current_log = [json.loads(s) for s in LOG.read_text().splitlines() if s]
    if not any(r.get('event') == 'ready_passthrough' for r in current_log):
        raise ValueError('Observer did not initialize')
    if sum(r.get('event') == 'native_request_observed' for r in current_log) >= 8:
        raise ValueError('Observer lifetime capture budget exhausted; no automatic reload')
    raw = config()
    setting = raw['Observer']
    serial = setting.getint('RequestSerial') + 1
    if setting.getint('Enabled') != 1 or setting.getint('Capture') != 0 or not 0 < serial < 0xfffffffe:
        raise ValueError('Observer disabled or another capture pending')
    offset = LOG.stat().st_size
    report = {'pid': args.pid, 'serial': serial, 'added_game_calls': False,
              'debugger_started': False, 'game_files_written': False}
    def tail():
        with LOG.open('rb') as f:
            f.seek(offset)
            return f.read().decode('ascii')
    try:
        set_capture(raw, 1, serial)
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            if any(json.loads(s).get('event') == 'armed' and json.loads(s).get('serial') == serial
                   for s in tail().splitlines() if s):
                break
            time.sleep(.05)
        else:
            raise ValueError('No observer armed acknowledgement')
        report['capture_exit_code'] = subprocess.call(
            [sys.executable, str(ROOT / 'tools/capture_dance_sequence.py'), '--seconds', '110', '--require-idle'], cwd=ROOT)
    finally:
        current = config()
        if current['Observer'].getint('RequestSerial') == serial:
            set_capture(current, 0, serial + 1)
            report['capture_cancel_requested'] = True
        time.sleep(.2)
        report['native_log'] = tail()
        path = BUILD / ('capture-' + str(time.time_ns()) + '.json')
        path.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps({'report': str(path), **report}, indent=2), flush=True)


if __name__ == '__main__':
    main()
