"""Offline summary of saved native-revival streams. Never reads the game."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    if path.stat().st_size > 128 * 1024 * 1024:
        raise ValueError('Saved stream exceeds 128 MiB analysis bound')
    with path.open(encoding='utf-8') as source:
        for line in source:
            yield json.loads(line)


def analyze(stem):
    folder = ROOT / 'research/runtime_observations'
    fast = list(rows(folder / (stem + '.fast.jsonl')))
    details = list(rows(folder / (stem + '.details.jsonl')))
    if fast[0]['pid'] != details[0]['pid'] or fast[0]['utc'] != details[0]['utc']:
        raise ValueError('Streams are from different sessions')
    report = {'pid': fast[0]['pid'], 'utc': fast[0]['utc'],
              'scope': 'Observed intervals, not exact event times or a callable contract',
              'key_runs': [], 'key_read_errors': 0, 'keys': {}, 'fast_gaps': {},
              'clip_runs': {'0': [], '1': []}, 'clip_stats': {},
              'detail_errors': {}, 'sequences': {}, 'meditation_examples': {},
              'state_entry_verified': False, 'game_function_called': False}
    counts = Counter()
    key_last = None
    times = []
    for row in fast[1:]:
        times.append(row['begin'])
        value = row.get('value', {})
        if not value.get('links_stable') or not value.get('key_stable'):
            report['key_read_errors'] += 1
            key_last = None
            continue
        key = (value['actor'], value['component'], value['end_input_key'])
        counts[key[2]] += 1
        if key != key_last:
            report['key_runs'].append({'actor': key[0], 'component': key[1], 'key': key[2],
                                       'first': row['begin'], 'last': row['end'], 'samples': 0})
        run = report['key_runs'][-1]
        run['last'] = row['end']
        run['samples'] += 1
        key_last = key
    gaps = [b - a for a, b in zip(times, times[1:])]
    if gaps:
        report['fast_gaps'] = {'samples': len(times), 'median_seconds': statistics.median(gaps),
                               'max_seconds': max(gaps), 'gaps_over_100ms': sum(g > .1 for g in gaps)}
    report['keys'] = dict(counts)
    previous = {}
    records = {}
    for row in details[1:]:
        t = row['begin']
        for label, item in row.items():
            if isinstance(item, dict) and 'error' in item:
                report['detail_errors'][label] = report['detail_errors'].get(label, 0) + 1
        body = row.get('body_clock', {}).get('value', {})
        chart = row.get('charts', {}).get('value', {})
        if not body.get('links_stable'):
            previous.clear()
        else:
            for channel in body['channels']:
                ch = str(channel['channel'])
                for node in channel.get('query_chain', []):
                    req = node.get('embedded_request', {})
                    name = req.get('resource_name', {})
                    if not name.get('length_matches') or not name.get('hash_matches'):
                        continue
                    text = name['text']
                    identity = (body['actor'], text)
                    if previous.get(ch) != identity:
                        report['clip_runs'][ch].append({'name': text, 'actor': body['actor'],
                                                        'first': t, 'last': t, 'samples': 0})
                    run = report['clip_runs'][ch][-1]
                    run['last'] = t
                    run['samples'] += 1
                    previous[ch] = identity
                    k = ch + ':' + text
                    stat = report['clip_stats'].setdefault(k, {'first': t, 'last': t, 'samples': 0,
                                                               'wrap_modes': [], 'chart_keys': []})
                    stat['last'] = t
                    stat['samples'] += 1
                    records.setdefault(k, set()).add(req['record_id'])
                    mode = node.get('wrap_mode_91')
                    if mode not in stat['wrap_modes']:
                        stat['wrap_modes'].append(mode)
                    if chart.get('stable') and chart.get('actor') == body['actor']:
                        for c in chart['channels']:
                            if c['channel'] == channel['channel']:
                                key = c['state_lookup_key_candidate']
                                if key not in stat['chart_keys']:
                                    stat['chart_keys'].append(key)
                    if text.endswith(('_meditation_ing_02.paa', '_meditation_end_02.paa')):
                        examples = report['meditation_examples'].setdefault(k, {})
                        sample = {'t': t, 'clock': node, 'charts': chart,
                                  'input_before': row['input_before'], 'resources': row['resources']}
                        examples.setdefault('first', sample)
                        examples['last'] = sample
        seq = row.get('sequences', {}).get('value', {})
        if seq.get('links_stable'):
            for group in seq['lists']:
                for entry in group['entries']:
                    if 'name' not in entry:
                        continue
                    key = str(entry['id']) + ':' + entry['name']['text']
                    stat = report['sequences'].setdefault(key, {'first': t, 'last': t, 'samples': 0})
                    stat.update(last=t, samples=stat['samples'] + 1)
                    for related in entry.get('related_objects', []):
                        context = related.get('stage_context', {})
                        if context.get('links_stable') and context.get('sequence_id_matches'):
                            stat.setdefault('first_stage_context', context)
                            stat['last_stage_context'] = context
    for key, ids in records.items():
        report['clip_stats'][key]['distinct_record_count'] = len(ids)
        report['clip_stats'][key]['record_ids_first_128'] = sorted(ids)[:128]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'native_revival_\d{8}T\d{12}Z', args.capture):
        raise ValueError('Expected saved capture stem, no arbitrary paths')
    report = analyze(args.capture)
    output = ROOT / 'research/runtime_observations' / (args.capture + '.analysis.json')
    output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    selected = {key: value for key, value in report['clip_stats'].items() if 'meditation' in key}
    print(json.dumps({'output': str(output), 'keys': report['keys'],
                      'fast_gaps': report['fast_gaps'], 'errors': report['detail_errors'],
                      'meditation': selected}, indent=2))


if __name__ == '__main__':
    main()
