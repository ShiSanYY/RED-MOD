"""Compare existing captures only; no process access or semantic inference."""
import argparse
import json
from pathlib import Path
import struct


def compare(paths):
    reports = [json.loads(p.read_text(encoding='utf-8')) for p in paths]
    if len({r['pid'] for r in reports}) != 1:
        raise ValueError('Compare within one process session')
    signatures = [[(v['name'], v['address']) for v in r['roots']] for r in reports]
    if any(s != signatures[0] for s in signatures):
        raise ValueError('Observed objects differ between captures')
    groups = [[s for s in r['samples'] if s.get('game_focused')] for r in reports]
    if any(not g for g in groups):
        raise ValueError('A capture has no focused samples')
    output = {'scope': 'Focused samples only; variation is not animation semantics',
              'captures': [], 'fields_changing_outside_idle': []}
    for p, r, samples in zip(paths, reports, groups):
        output['captures'].append({'file': p.name, 'label': r['label'],
            'focused_samples': len(samples), 'total_samples': len(r['samples']),
            'space_down_samples': sum(s.get('space_down', False) for s in samples),
            'mouse_down_samples': sum(s.get('left_mouse_down', False) for s in samples),
            'aborted': r['aborted']})
    for root in reports[0]['roots']:
        name = root['name']
        blocks = [[bytes.fromhex(s['data'][name]) for s in g] for g in groups]
        for offset in range(0, 512, 4):
            values = [[struct.unpack_from('<I', b, offset)[0] for b in group] for group in blocks]
            unique = [list(dict.fromkeys(v)) for v in values]
            if len(unique[0]) == 1 and any(len(v) > 1 for v in unique[1:]):
                output['fields_changing_outside_idle'].append({'root': name, 'offset': hex(offset),
                    'groups': [{'label': r['label'], 'distinct': len(u),
                        'values_hex_first_12': [hex(v) for v in u[:12]],
                        'transitions': sum(a != b for a, b in zip(vs, vs[1:]))}
                        for r, u, vs in zip(reports, unique, values)]})
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('captures', type=Path, nargs='+', help='Idle first, then action captures')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if len(args.captures) < 2:
        parser.error('At least two captures required')
    result = compare(args.captures)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'captures': result['captures'],
        'candidate_count': len(result['fields_changing_outside_idle'])}, ensure_ascii=False))
