"""Capture both actor candidates' dedicated body charts, read-only, <=120 s.

Does not launch, control, pause, inject into, or write to the game.
Hashes identify candidate resources, not actual blend weights or camera playback.
"""
import argparse
from datetime import datetime, timezone
import json
import time
from probe_running_game import ROOT, Reader, inspect, find_game
from probe_body_chart import observe
from match_action_name_hashes import name_hash


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seconds', type=int, default=120)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 120:
        raise ValueError('Duration must be 1..120 seconds')
    initial = inspect()
    if initial.get('actor_survey', {}).get('identity') != 'Kliff' or not initial['actor_survey'].get('stable'):
        raise ValueError('Stable Kliff required')
    game = find_game()
    if not game or game[0] != initial['pid']:
        raise ValueError('Game changed')
    scan = json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors = {int(p['hits'][0]['global_pointer_rva'], 16) for p in scan['patterns'] if p['role'] == 'WorldSystem' and len(p['hits']) == 1}
    if len(anchors) != 1:
        raise ValueError('Ambiguous world anchor')
    anchor = anchors.pop()
    mapping = json.loads((ROOT/'research/sword_dance_mapping.json').read_text(encoding='utf-8'))
    names = [ref['animation'] for pair in mapping for ref in pair['animation_references']]
    names.append('character/motion/1_pc/1_phm/cd_phm_basic_00_00_normal_stand_idle_004.paa')
    candidates = {}
    for name in names:
        candidates.setdefault(hex(name_hash(name.encode('ascii'))), []).append(name)
    path = ROOT/'research/runtime_observations'/('body_chart_capture_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.jsonl')
    counts = {'observations': 0, 'stable': 0, 'errors': 0, 'chart_errors': 0, 'dance_candidate_observations': 0}
    start = time.monotonic()
    with path.open('x', encoding='utf-8') as output:
        output.write(json.dumps({'kind': 'header', 'pid': game[0], 'duration': args.seconds,
            'utc': datetime.now(timezone.utc).isoformat(), 'scope': __doc__, 'candidate_hashes': candidates}) + '\n')
        output.flush()
        print('CAPTURE_STARTED ' + str(path), flush=True)
        for index in range(args.seconds * 10):
            for alternative in (False, True):
                row = {'kind': 'sample', 't': time.monotonic() - start, 'alternate_actor': alternative}
                reader = None
                try:
                    reader = Reader(*game[:3])
                    row.update(observe(reader, game[1], anchor, alternative))
                    counts['observations'] += 1
                    counts['stable'] += bool(row['stable'])
                    matches = []
                    for chart in row['charts']:
                        counts['chart_errors'] += 'error' in chart
                        for entry in chart.get('entries', []):
                            for value in entry['name_hashes']:
                                matches.extend(candidates.get(value, []))
                    row['hash_candidate_matches'] = sorted(set(matches))
                    if row['stable'] and any('skilltree_active' in v for v in matches):
                        counts['dance_candidate_observations'] += 1
                except (OSError, ValueError, UnicodeError) as exc:
                    row['error'] = str(exc)
                    counts['errors'] += 1
                finally:
                    if reader:
                        reader.close()
                output.write(json.dumps(row) + '\n')
            output.flush()
            remaining = start + (index + 1) / 10 - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            if time.monotonic() - start >= args.seconds:
                break
        output.write(json.dumps({'kind': 'footer', **counts}) + '\n')
    print(json.dumps({'output': str(path), **counts}), flush=True)


if __name__ == '__main__':
    main()
