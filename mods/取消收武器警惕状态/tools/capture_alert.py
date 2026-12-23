"""Read-only, user-labelled locomotion capture; all output belongs to this mod.

Uses existing project readers, never their CLI entry points. No game writes,
injection, function calls or keyboard automation. Labels are user observations.
"""
import argparse
import ctypes
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT.parent / '冥想功能/tools'))
from probe_running_game import Reader, inspect, find_game
from capture_revival_state import frame
from probe_playback_clock import observe_clock


def slots(reader, chart):
    controller = int(chart['controller'], 16)
    control = reader.ptr(controller + 0xe8)
    holder = reader.ptr(control + 0x88)
    result = []
    for channel in chart['channels']:
        slot = reader.ptr(holder + 0x88 + channel['channel'] * 8)
        header = reader.read(slot, 0x20)
        if struct.unpack_from('<Q', header, 0x10)[0] != int(channel['context_pointer'], 16):
            raise ValueError('Context changed')
        state = struct.unpack_from('<Q', header, 0x18)[0]
        block = reader.read(state, 0x58)
        config = struct.unpack_from('<Q', block, 0x38)[0]
        config_bytes = reader.read(config, 0xa0) if config >= 0x10000 else b''
        if reader.read(slot, 0x20) != header or reader.read(state, 0x58) != block:
            raise ValueError('State changed during capture')
        result.append({'channel': channel['channel'], 'state': hex(state),
                       'state_bytes': block.hex(), 'config': hex(config),
                       'config_bytes': config_bytes.hex()})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    parser.add_argument('--seconds', type=int, default=3)
    args = parser.parse_args()
    if not re.fullmatch('[a-z0-9_]{1,40}', args.label) or not 1 <= args.seconds <= 120:
        raise ValueError('Invalid label or duration')
    initial = inspect()
    game = find_game()
    if not game or game[0] != initial.get('pid') or not initial.get('actor_survey', {}).get('stable'):
        raise ValueError('No stable player; enter gameplay first')
    scan = json.loads((ROOT.parent / '冥想功能/research/runtime_candidate_scan.json').read_text())
    anchors = {int(p['hits'][0]['global_pointer_rva'], 16) for p in scan['patterns']
               if p['role'] == 'WorldSystem' and len(p['hits']) == 1}
    if len(anchors) != 1:
        raise ValueError('Ambiguous world anchor')
    anchor = anchors.pop()
    ui = ctypes.WinDLL('user32')
    ui.GetForegroundWindow.restype = ctypes.c_void_p
    ui.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    folder = ROOT / 'research/runtime_observations'
    folder.mkdir(exist_ok=True)
    path = folder / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '_' + args.label + '.jsonl')
    counts = {'samples': 0, 'stable': 0, 'errors': 0}
    start = time.monotonic()
    with path.open('x', encoding='utf-8') as output:
        output.write(json.dumps({'kind': 'header', 'initial': initial, 'label': args.label,
                                 'scope': __doc__, 'seconds': args.seconds}) + '\n')
        output.flush()
        print('CAPTURE_STARTED ' + str(path), flush=True)
        for tick in range(args.seconds * 10):
            if time.monotonic() - start >= args.seconds or (tick % 10 == 0 and find_game() != game):
                break
            row = {'t': time.monotonic() - start}
            try:
                fg = ctypes.c_uint32()
                ui.GetWindowThreadProcessId(ui.GetForegroundWindow(), ctypes.byref(fg))
                row['game_focused'] = fg.value == game[0]
                reader = Reader(*game[:3])
                try:
                    row['chart'] = frame(reader, game[1], anchor)
                    row['slots'] = slots(reader, row['chart'])
                finally:
                    reader.close()
                row['playback'] = observe_clock(game, anchor)
                reader = Reader(*game[:3])
                try:
                    after = frame(reader, game[1], anchor)
                finally:
                    reader.close()
                row['association_stable'] = (row['chart']['stable'] and after['stable']
                    and row['playback']['links_stable']
                    and row['chart']['actor'] == after['actor'] == row['playback']['actor']
                    and [(c['context_pointer'], c['state_lookup_key_candidate']) for c in row['chart']['channels']]
                        == [(c['context_pointer'], c['state_lookup_key_candidate']) for c in after['channels']])
                counts['stable'] += bool(row['association_stable'])
            except (OSError, ValueError, UnicodeError, struct.error) as exc:
                row['error'] = str(exc)
                counts['errors'] += 1
            counts['samples'] += 1
            output.write(json.dumps(row) + '\n')
            output.flush()
            time.sleep(max(0, start + (tick + 1) * .1 - time.monotonic()))
    summary = {'path': str(path), **counts, 'limitation': 'Temporal correlation, not atomic state or verified weapon/enemy semantics'}
    path.with_suffix('.summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary), flush=True)
    if not counts['stable']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
