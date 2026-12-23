"""Compare one controlled read-only native map open/closed sample pair."""

from pathlib import Path
import json
import struct


BASE = Path(__file__).resolve().parents[1] / 'research/standalone-2976'
opened = json.loads((BASE / 'MAP-VISIBILITY-OPEN.json').read_text(encoding='utf-8'))
closed = json.loads((BASE / 'MAP-VISIBILITY-CLOSED.json').read_text(encoding='utf-8'))
if any(sample.get('status') != 'observed' for sample in (opened, closed)):
    raise SystemExit('both map samples must be observed')
if opened['pid'] != closed['pid']:
    raise SystemExit('map samples came from different game processes')

report = {'pid': opened['pid'], 'open_time': opened['sampled_at_utc'],
          'closed_time': closed['sampled_at_utc'], 'surfaces': {}}
for name in ('world', 'mini'):
    left = bytes.fromhex(opened[f'{name}_native_hex'])
    right = bytes.fromhex(closed[f'{name}_native_hex'])
    if len(left) != len(right):
        raise SystemExit(f'{name} sample sizes differ')
    if name == 'world':
        fixture = BASE.parent.parent / 'build/standalone'
        fixture.mkdir(parents=True, exist_ok=True)
        (fixture / 'worldmap-open-2976.bin').write_bytes(left)
        (fixture / 'worldmap-closed-2976.bin').write_bytes(right)
    changed = [index for index, (a, b) in enumerate(zip(left, right)) if a != b]
    runs = []
    for index in changed:
        if not runs or index > runs[-1][-1] + 1:
            runs.append([index])
        else:
            runs[-1].append(index)
    ranges = []
    for run in runs:
        start, end = run[0], run[-1] + 1
        lo, hi = max(0, start - 4), min(len(left), end + 4)
        ranges.append({'offset': hex(start), 'length': end - start,
                       'open_context': left[lo:hi].hex(),
                       'closed_context': right[lo:hi].hex()})
    byte_flags = [{'offset': hex(index), 'open': left[index],
                   'closed': right[index]}
                  for index in changed if left[index] in (0, 1) and right[index] in (0, 1)]
    scalar_changes = []
    for offset in range(0, len(left) - 3, 4):
        a, b = struct.unpack_from('<f', left, offset)[0], struct.unpack_from('<f', right, offset)[0]
        if a != b and all(map(lambda x: x == x and abs(x) < 100000, (a, b))) and (a != 0 or b != 0):
            scalar_changes.append({'offset': hex(offset), 'open': a, 'closed': b})
    report['surfaces'][name] = {'open_pointer': opened[f'{name}_pointer'],
                                'closed_pointer': closed[f'{name}_pointer'],
                                'changed_byte_count': len(changed),
                                'byte_flags': byte_flags,
                                'float_candidates': scalar_changes,
                                'ranges': ranges}

destination = BASE / 'MAP-VISIBILITY-DIFF.json'
destination.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({name: {'changed_bytes': data['changed_byte_count'],
                         'byte_flags': data['byte_flags'],
                         'changed_ranges': len(data['ranges'])}
                  for name, data in report['surfaces'].items()}))
