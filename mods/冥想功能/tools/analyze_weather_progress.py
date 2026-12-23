"""Summarize saved weather captures only; numerical changes are not visual proof."""
import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / 'research/runtime_observations'
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--capture', required=True, help='Filename within runtime_observations')
p.add_argument('--prefix', required=True)
a = p.parse_args()
if Path(a.capture).name != a.capture or not re.fullmatch(r'[a-z0-9_]{1,48}', a.prefix):
    raise ValueError('Bounded observation filename and output prefix required')
source = (OBS / a.capture).resolve()
if source.parent != OBS.resolve() or source.stat().st_size > 16 * 1024 * 1024:
    raise ValueError('Observation exceeds bounds')
lines = source.read_text(encoding='utf-8').splitlines()
records = [json.loads(line) for line in lines if line.strip()]
header = records[0]
rows = [r for r in records if 't' in r and 'error' not in r]
segments = []
for r in rows:
    identity = (bool(r['space']), r['manager'], r['constant'])
    if not segments or segments[-1][0] != identity or r['t'] - segments[-1][1][-1]['t'] > .6:
        segments.append((identity, []))
    segments[-1][1].append(r)

def at_time(items, at):
    for x, y in zip(items, items[1:]):
        if x['t'] <= at <= y['t'] and y['t'] > x['t']:
            ratio = (at - x['t']) / (y['t'] - x['t'])
            return x['display_ms'] + ratio * (y['display_ms'] - x['display_ms'])
    raise ValueError('Time outside segment')

summary = []
for identity, items in segments:
    first, last = items[0], items[-1]
    seconds = last['t'] - first['t']
    item = {'space': identity[0], 'samples': len(items), 'start': first['t'],
            'end': last['t'], 'real_seconds': seconds,
            'game_hours': (last['display_ms'] - first['display_ms']) / 3600000,
            'phase_delta': last['phase'] - first['phase']}
    if seconds and all('cloud_offset_xy' in r for r in (first, last)):
        change = [y - x for x, y in zip(first['cloud_offset_xy'], last['cloud_offset_xy'])]
        item.update(cloud_offset_delta=change, cloud_offset_units_per_second=math.hypot(*change) / seconds)
    item['ten_second_windows'] = []
    for i in range(int(seconds // 10)):
        start = first['t'] + i * 10
        item['ten_second_windows'].append({'start': start, 'hours': (at_time(items, start + 10) - at_time(items, start)) / 3600000})
    summary.append(item)
parameters = {key: [min(r['parameters'][key] for r in rows), max(r['parameters'][key] for r in rows)]
              for key in rows[0]['parameters']} if rows else {}
out = {'source': a.capture, 'pid': header['pid'], 'samples': len(rows),
       'read_errors': [r for r in records if 'error' in r], 'segments': summary,
       'parameter_ranges': parameters, 'qpc_import_addresses': sorted({r['qpc_import'] for r in rows}),
       'visual_weather_verified': False,
       'note': 'Space is sampled input, not proof of mod eligibility. Clock/offset changes do not establish visible clouds, rain, or weather UI changes.'}
path = OBS / (a.prefix + '.json')
path.write_text(json.dumps(out, indent=2), encoding='utf-8')
print(json.dumps({'output': str(path), 'pid': out['pid'], 'samples': len(rows), 'errors': len(out['read_errors']), 'segments': summary}, indent=2))
