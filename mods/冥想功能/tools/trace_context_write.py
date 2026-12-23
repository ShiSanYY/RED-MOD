"""Read-only preflight by default; --observe watches one context-pointer write.

The default context watch requires a fresh stable Kliff meditation-ing
association. --time-fields watches +20/+24 during ordinary gameplay instead.
A write may repeat the same value and does not prove an animation transition.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from bounded_debugger import run_session
from debug_target_policy import reject_game_attachment
from one_shot_context_setup import context_setup
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame
from probe_context_resources import observe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observe', action='store_true')
    parser.add_argument('--time-fields', action='store_true',
                        help='Watch the aligned +20/+24 time pair; no seated pose required')
    args = parser.parse_args()
    if args.observe:
        reject_game_attachment()
    folder = ROOT/'research/debugger'
    for name in ('autonomous_cleanup_tests.json', 'context_write_test.json'):
        value = json.loads((folder/name).read_text(encoding='utf-8'))
        tests = value if isinstance(value, list) else [value]
        if not tests or not all(test['passed'] for test in tests):
            raise ValueError('Required fixture tests failed: ' + name)
    for signature in json.loads((folder/'signatures.json').read_text(encoding='utf-8-sig')):
        file = folder/'portable/amd64'/signature['File']
        if signature['Status'] != 'Valid' or hashlib.sha256(file.read_bytes()).hexdigest().upper() != signature['SHA256']:
            raise ValueError('Debugger fingerprint changed')
    initial = inspect()  # Includes pinned executable/anchor validation.
    game = find_game()
    actor = initial.get('actor_survey', {})
    if not game or game[0] != initial.get('pid') or actor.get('identity') != 'Kliff' or not actor.get('stable'):
        raise ValueError('Stable Kliff required')
    scan = json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors = {int(p['hits'][0]['global_pointer_rva'], 16) for p in scan['patterns']
               if p['role'] == 'WorldSystem' and len(p['hits']) == 1}
    if len(anchors) != 1:
        raise ValueError('Ambiguous world anchor')
    anchor = anchors.pop()
    reader = Reader(*game[:3])
    try:
        before = frame(reader, game[1], anchor)
        resources = observe(reader, game[1], anchor)
        control = reader.ptr(int(before['controller'], 16) + 0xe8)
        holder = reader.ptr(control + 0x88)
        slot = reader.ptr(holder + 0x88)
        watch = slot + (0x20 if args.time_fields else 0x10)
        old_context = reader.ptr(slot + 0x10)
        old_watch_bits = reader.ptr(watch)
        setup = context_setup(watch)
        upper = next(c for c in resources['channels'] if c['channel'] == 0)
        paths = [p.get('path', '') for e in upper['entries'] for p in e['path_index_candidates']]
        seated = any(p.endswith('cd_phm_basic_00_00_sit_std_meditation_ing_02.paa') for p in paths)
        after = frame(reader, game[1], anchor)
        stable = (before['stable'] and resources['stable'] and after['stable']
            and before['actor'] == resources['actor'] == after['actor']
            and before['controller'] == after['controller']
            and before['channels'] == after['channels']
            and old_context == int(before['channels'][0]['context_pointer'], 16)
            and reader.ptr(slot + 0x10) == old_context and reader.ptr(holder + 0x88) == slot
            and reader.ptr(control + 0x88) == holder
            and reader.ptr(int(before['controller'], 16) + 0xe8) == control)
    finally:
        reader.close()
    stem = 'context_write_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    report = {'pid': game[0], 'module_base': hex(game[1]), 'actor': before['actor'],
              'watch_address': hex(watch), 'old_context': hex(old_context),
              'resource_paths': paths, 'stable': stable, 'seated_association': seated,
              'ready': stable and (seated or args.time_fields), 'maximum_raw_hits': 1,
              'maximum_armed_seconds': 10 if args.time_fields else 30,
              'mode': 'time_pair_write' if args.time_fields else 'context_write',
              'old_watch_bits': hex(old_watch_bits),
              'animation_playback_attempted': False, 'debugger_started': False,
              'observation_meaning': 'First watched write, including same-value writes; not playback completion'}
    path = folder/(stem + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    if args.observe:
        if not report['ready']:
            raise ValueError('Required stable state absent; debugger not started. ' + str(path))
        report['debugger_started'] = True
        report['session_start_utc'] = datetime.now(timezone.utc).isoformat()
        path.write_text(json.dumps(report, indent=2), encoding='utf-8')
        report['session'] = run_session(game[0], setup, folder, stem,
                                       report['maximum_armed_seconds'], autonomous_cleanup=True)
        report['session_end_utc'] = datetime.now(timezone.utc).isoformat()
        path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **report}, indent=2))


if __name__ == '__main__':
    main()
