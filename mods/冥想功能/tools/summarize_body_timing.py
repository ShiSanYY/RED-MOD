"""Summarize completed local captures; configuration changes are not completion."""
import argparse
import collections
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def summarize(path):
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    if not rows or rows[-1].get('kind') != 'footer':
        raise ValueError('Capture is not complete')
    groups = collections.defaultdict(list)
    for row in rows:
        if row.get('kind') != 'sample' or not row.get('stable'):
            continue
        for chart in row.get('charts', []):
            timing = chart.get('timing_candidate', {})
            if 'bytes' not in timing:
                continue
            raw = bytes.fromhex(timing['bytes'])
            if timing['offset'] != '0x220' or len(raw) != 0x150:
                raise ValueError('Unexpected timing layout')
            key = (row['alternate_actor'], row['actor'], chart['controller_offset'], timing['address'])
            groups[key].append((row['t'], raw, row.get('hash_candidate_matches', [])))
    result = {'source': str(path), 'counts': rows[-1],
              'limitation': 'Separate source labels may resolve the same actor. Resource hashes and these fields do not prove completion.',
              'groups': []}
    for key, samples in groups.items():
        transitions = []
        previous = None
        for time, raw, names in samples:
            values = {hex(offset): struct.unpack_from('<f', raw, offset-0x220)[0]
                      for offset in (0x228, 0x22c, 0x360, 0x364, 0x368)}
            signature = (values, names)
            if signature != previous:
                transitions.append({'t': time, 'float_candidates': values, 'resource_hash_candidates': names})
                previous = signature
        result['groups'].append({'alternate_actor': key[0], 'actor': key[1],
            'controller_offset': key[2], 'timing_address': key[3], 'samples': len(samples),
            'first_t': samples[0][0], 'last_t': samples[-1][0],
            'changed_byte_offsets': [hex(0x220+i) for i in range(0x150)
                                     if len({sample[1][i] for sample in samples}) > 1],
            'transitions': transitions})
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('capture', type=Path)
    args = parser.parse_args()
    source = args.capture.resolve()
    source.relative_to((ROOT/'research/runtime_observations').resolve())
    report = summarize(source)
    output = ROOT/'research'/(source.stem+'_timing_summary.json')
    output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(output), 'counts': report['counts'], 'groups': len(report['groups'])}))
