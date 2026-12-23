"""Control passive menu capture only; does not open menus or play animations."""
import argparse
import configparser
import io
import json
import os
import time
from load_native_trial import modules, sha
from probe_playback_clock import open_session
from probe_running_game import ROOT

BUILD = ROOT / 'build/menu-return-observer'
CONFIG = BUILD / 'MenuReturnObserver.ini'
LOG = BUILD / 'MenuReturnObserver.jsonl'


def rows():
    return [json.loads(line) for line in LOG.read_text(encoding='ascii').splitlines(keepends=True)
            if line.endswith('\n')]


def preflight(pid):
    game, _ = open_session()
    if game[0] != pid:
        raise ValueError('Game process changed')
    dll = BUILD / 'MenuReturnObserver.dll'
    manifest = json.loads((BUILD / 'BUILD.json').read_text(encoding='utf-8-sig'))
    mapped = [m for m in modules(pid) if m['path'].name.lower() == dll.name.lower()]
    if sha(dll) != manifest['dll_sha256'] or len(mapped) != 1 or mapped[0]['path'].resolve() != dll.resolve():
        raise ValueError('Exact tested observer must already be loaded')
    log = rows()
    starts = [i for i, r in enumerate(log) if r.get('event') == 'loaded_no_hook_yet']
    if not starts or log[starts[-1]].get('pid') != pid:
        raise ValueError('No current PID initialization record')
    log = log[starts[-1]:]
    if not any(r.get('event') == 'ready_passthrough' for r in log):
        raise ValueError('Observer did not initialize')
    if any(r.get('event', '').endswith('failed') for r in log):
        raise ValueError('Observer initialization failed')
    settings = configparser.ConfigParser()
    settings.optionxform = str
    settings.read(CONFIG, encoding='ascii')
    return settings, log, manifest


def write_command(settings, capture, serial):
    settings['Observer']['Capture'] = str(capture)
    settings['Observer']['RequestSerial'] = str(serial)
    out = io.StringIO()
    settings.write(out)
    temporary = CONFIG.with_suffix('.pending.ini')
    temporary.write_text(out.getvalue(), encoding='ascii')
    os.replace(temporary, CONFIG)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--capture', action='store_true')
    mode.add_argument('--stop', action='store_true')
    args = parser.parse_args()
    settings, log, manifest = preflight(args.pid)
    count = sum(r.get('event') == 'menu_call_observed' for r in log)
    report = {'pid': args.pid, 'dll_sha256': manifest['dll_sha256'], 'record_count': count,
              'capture': settings['Observer'].getint('Capture'),
              'game_calls_added': False, 'menu_suppression': False, 'game_files_written': False}
    if args.capture or args.stop:
        value = settings['Observer'].getint('RequestSerial') + 1
        if not 0 < value < 0xfffffffe:
            raise ValueError('Invalid serial')
        if args.capture and (count >= 64 or settings['Observer'].getint('Enabled') != 1
                             or settings['Observer'].getint('Capture') != 0):
            raise ValueError('Capture already pending, disabled, or lifetime capacity exhausted')
        write_command(settings, int(args.capture), value)
        expected = 'armed' if args.capture else 'cancelled'
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            if any(r.get('pid') == args.pid and r.get('serial') == value and r.get('event') == expected for r in rows()):
                report.update(result=expected, serial=value, capture=int(args.capture))
                break
            time.sleep(.05)
        else:
            report.update(result='no_acknowledgment_do_not_retry', serial=value)
            if args.capture:
                write_command(settings, 0, value + 1)
        report['maximum_capture_seconds'] = 120
    else:
        report['result'] = 'read_only_preflight_passed'
    path = BUILD / ('capture-' + str(time.time_ns()) + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(path), **report}, indent=2))


if __name__ == '__main__':
    main()
