"""Summarize stable runtime observations and exact config matches in local PAAC copies."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def summarize(path):
    assets = {str(p.relative_to(ROOT)): p.read_bytes() for p in (ROOT / 'research/extracted').rglob('*.paac')}
    groups = {}
    errors = Counter()
    segments = []
    header = None
    for line in path.read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        if row.get('kind') == 'header':
            header = row
            continue
        if not row.get('association_stable'):
            errors[row.get('error', 'unstable')] += 1
            continue
        keyparts = []
        for ch in row['chart']['channels']:
            channel = ch['channel']
            slot = next(s for s in row['slots'] if s['channel'] == channel)
            playback = next(s for s in row['playback']['channels'] if s['channel'] == channel)
            names = [n.get('embedded_request', {}).get('resource_name', {}).get('text')
                     for n in playback.get('query_chain', [])]
            names = [n for n in names if n]
            key = (channel, ch['chart'], ch['state_lookup_key_candidate'], slot['config_bytes'], tuple(names))
            if key not in groups:
                raw = bytes.fromhex(slot['config_bytes'])
                matches = {name: [hex(m.start()) for m in re.finditer(re.escape(raw), data)]
                           for name, data in assets.items()} if raw else {}
                groups[key] = {'id': len(groups), 'channel': channel, 'chart': ch['chart'],
                    'lookup_candidate': ch['state_lookup_key_candidate'], 'animations': names,
                    'query_rvas': [n['query_rva'] for n in playback.get('query_chain', [])],
                    'config_bytes': raw.hex(), 'exact_file_matches': {n: v for n, v in matches.items() if v},
                    'count': 0, 'focused_count': 0, 'first_t': row['t'], 'last_t': row['t']}
            item = groups[key]
            item['count'] += 1
            item['focused_count'] += bool(row.get('game_focused'))
            item['last_t'] = row['t']
            keyparts.append(item['id'])
        if segments and segments[-1]['groups'] == keyparts and row['t'] - segments[-1]['end'] < .5:
            segments[-1]['end'] = row['t']
            segments[-1]['count'] += 1
        else:
            segments.append({'start': row['t'], 'end': row['t'], 'groups': keyparts, 'count': 1})
    return {'source': str(path.relative_to(ROOT)), 'header': header, 'groups': list(groups.values()),
            'segments': segments, 'discarded': dict(errors),
            'scope': 'Exact byte matches and temporal groups only; user labels still required. Lookup values are not proven serialized state IDs.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    args = parser.parse_args()
    path = args.capture.resolve()
    if not path.is_relative_to(ROOT / 'research/runtime_observations') or path.suffix != '.jsonl':
        raise ValueError('Expected this mod runtime capture')
    result = summarize(path)
    target = path.with_suffix('.analysis.json')
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(target), 'discarded': result['discarded'], 'groups': [
        {k: v for k, v in g.items() if k != 'config_bytes'} for g in result['groups']], 'segments': result['segments']}, ensure_ascii=False, indent=2))
