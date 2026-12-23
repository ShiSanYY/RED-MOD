"""One authorized cached-dance trial via the already loaded project DLL's INI.

No injection, remote thread, direct game calls, debugger, game-file writes or
automatic retry. The pinned DLL executes the requested replacement on its
existing native submit thread. Body clock observations are read-only.
"""
import argparse
import configparser
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import time
from load_native_trial import modules, sha
from probe_playback_clock import open_session, observe_clock
from probe_special_clip_cache import observe_special_cache
from probe_running_game import ROOT

TRIAL = ROOT / 'build/native-trial-cached-dance'
CONFIG = TRIAL / 'NativeClipTrial.ini'
LOG = TRIAL / 'NativeClipTrial.log'
STANDING = {
    'character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_std_idle_00.paa',
    'character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_stt_00.paa',
    'character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_00.paa',
    'character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_01.paa',
}


def config():
    raw = CONFIG.read_text(encoding='ascii')
    parsed = configparser.ConfigParser()
    parsed.read_string(raw)
    return raw, parsed['Trial']


def set_command(raw, choice, serial):
    for key, value in (('Clip', choice), ('RequestSerial', serial)):
        raw, count = re.subn(rf'(?m)^{key}=\d+\s*$', f'{key}={value}', raw)
        if count != 1:
            raise ValueError('Ambiguous command configuration')
    pending = CONFIG.with_suffix('.pending.ini')
    pending.write_text(raw, encoding='ascii')
    os.replace(pending, CONFIG)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--variant', type=int, choices=range(5), required=True)
    parser.add_argument('--wait-for-focus', type=int, choices=(0, 60), default=0,
                        help='Wait before preflight/INI write; never renew an issued command')
    parser.add_argument('--near-idle-end', action='store_true',
                        help='Read-only scheduling near the current idle clip end; not completion detection')
    args = parser.parse_args()
    if args.wait_for_focus:
        ui = ctypes.WinDLL('user32', use_last_error=True)
        ui.GetForegroundWindow.argtypes = []
        ui.GetForegroundWindow.restype = wintypes.HWND
        ui.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        ui.GetWindowThreadProcessId.restype = wintypes.DWORD
        print(json.dumps({'event': 'WAITING_FOR_GAME_FOREGROUND', 'seconds': args.wait_for_focus,
                          'command_issued': False}), flush=True)
        deadline = time.monotonic() + args.wait_for_focus
        while True:
            active = wintypes.DWORD()
            ui.GetWindowThreadProcessId(ui.GetForegroundWindow(), ctypes.byref(active))
            if active.value == args.pid:
                break
            if time.monotonic() >= deadline:
                raise ValueError('Game did not become foreground; no command issued')
            time.sleep(0.125)
        # All identity/resource checks happen after the wait, not against a
        # snapshot taken up to a minute before issuing the command.
    game, anchor = open_session()
    if game[0] != args.pid:
        raise ValueError('Game process changed')
    scheduling = None
    if args.near_idle_end:
        print(json.dumps({'event': 'WAITING_FOR_IDLE_TRANSITION', 'maximum_seconds': 45,
                          'command_issued': False}), flush=True)
        deadline = time.monotonic() + 45
        while True:
            observed = observe_clock(game, anchor)
            if observed['links_stable']:
                upper = [c for c in observed['channels'] if c['channel'] == 0]
                for channel in upper:
                    for node in channel.get('query_chain', []):
                        request = node.get('embedded_request', {})
                        fields = node.get('query_fields', {})
                        end, current = fields.get('0xf0', math.nan), fields.get('0x100', math.nan)
                        remaining = end - current
                        if (request.get('resource_name', {}).get('text') in STANDING
                                and math.isfinite(end) and math.isfinite(current)
                                and current >= 0 and 1.0 <= remaining <= 2.5):
                            scheduling = {'remaining': remaining, 'observed_body': observed,
                                          'scope': 'Scheduling hint only; not a natural-end signal'}
            if scheduling is not None:
                break
            if time.monotonic() >= deadline:
                raise ValueError('No eligible idle scheduling window; no command issued')
            time.sleep(0.2)
    dll = TRIAL / 'NativeClipTrial.dll'
    manifest = json.loads((TRIAL / 'BUILD.json').read_text(encoding='utf-8'))
    if sha(dll) != manifest['dll_sha256']:
        raise ValueError('DLL differs from tested build')
    loaded = [m for m in modules(args.pid) if m['path'].name.lower() == dll.name.lower()]
    if len(loaded) != 1 or loaded[0]['path'].resolve() != dll.resolve():
        raise ValueError('Exact cached-dance DLL must already be loaded')
    cache = observe_special_cache(game, anchor)
    clock = observe_clock(game, anchor)
    expected = f'character/motion/1_pc/1_phm/cd_phm_swd_00_01_nor_std_skilltree_active_{args.variant:02d}.paa'
    clip = cache['receiver_cached_clip']
    if (not cache['links_stable'] or not clock['links_stable']
            or cache['actor'] != clock['actor'] or clip.get('name', {}).get('text') != expected
            or clip.get('inactive_15') != 0 or clip.get('vtable_rva') != '0x5a46a48'
            or not 0 < clip.get('duration', 0) <= 10):
        raise ValueError('Current exact dance cache or actor is not eligible')
    if len(cache['charts']) != 2 or any(
            chart.get('namespace', {}).get('text') != 'SeqBodyAnimationActionChartPackage'
            or chart.get('special_lookup_flags_2a6_2a7') != [0, 0] for chart in cache['charts']):
        raise ValueError('Current synthetic chart differs')
    for channel in clock['channels']:
        names = [node.get('embedded_request', {}).get('resource_name', {}).get('text')
                 for node in channel.get('query_chain', []) if node.get('embedded_request')]
        if len(names) != 1 or names[0] not in STANDING:
            raise ValueError('Current body is not in verified idle')
    raw, settings = config()
    serial = settings.getint('RequestSerial') + 1
    if settings.getint('Enabled') != 1 or settings.getint('Clip') != 0 or not 1 <= serial < 0xfffffffe:
        raise ValueError('Trial is disabled or another command is pending')
    log_start = LOG.stat().st_size
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output = TRIAL / ('replay-' + stamp + '.jsonl')
    summary = {'pid': args.pid, 'variant': args.variant, 'expected_body': expected,
               'serial': serial, 'samples': 0, 'unstable_samples': 0, 'read_errors': 0,
               'game_files_written': False, 'debugger_started': False,
               'completion_callback_observed': False, 'visible_playback_confirmed': False}
    issued = False
    with output.open('w', encoding='utf-8', buffering=1) as out:
        def write(value):
            out.write(json.dumps(value) + '\n')
        write({'event': 'before', 'cache': cache, 'clock': clock, 'scheduling': scheduling, **summary})
        try:
            set_command(raw, args.variant + 10, serial)
            issued = True
            print(json.dumps({'event': 'ONE_TRIAL_REQUESTED', 'serial': serial, 'output': str(output)}), flush=True)
            started = time.monotonic()
            while time.monotonic() - started < 20:
                tick = time.monotonic()
                try:
                    body = observe_clock(game, anchor)
                    summary['samples'] += 1
                    if not body['links_stable']:
                        summary['unstable_samples'] += 1
                    write({'event': 'sample', 'elapsed': tick - started, 'body_clock': body})
                except (OSError, ValueError, UnicodeError) as exc:
                    summary['read_errors'] += 1
                    write({'event': 'read_error', 'elapsed': tick - started, 'error': str(exc)})
                    if summary['read_errors'] >= 3:
                        break
                time.sleep(max(0, 0.2 - (time.monotonic() - tick)))
        finally:
            if issued:
                current_raw, current = config()
                if current.getint('RequestSerial') == serial:
                    set_command(current_raw, 0, serial + 1)
                    summary['pending_command_cancelled'] = True
                else:
                    summary['configuration_changed_externally'] = True
            with LOG.open('rb') as log:
                log.seek(log_start)
                summary['new_native_log'] = log.read().decode('ascii')
            write({'event': 'end', **summary})
            output.with_suffix('.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(output), **summary}, indent=2), flush=True)


if __name__ == '__main__':
    main()
