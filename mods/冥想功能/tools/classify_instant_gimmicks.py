"""Classify existing diagnostic records using the statically traced descriptor ordinal.

No game access or native invocation. +0xd0 comes from desc+0xc8's +8
in 26ce810 -> 382860, and fbdf6e0's scene-to-chart assignment.
"""
import collections
import json
import struct
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'research/campfire-update'
pid = int(sys.argv[1])
sources = list(OUT.glob(f'native-probe-v2-{pid}-*.jsonl'))
if len(sources) != 1:
    raise ValueError('Expected one diagnostic log for this PID')
table = OUT / 'research/extracted/0008/gamedata/binarystaticinfo__/bin'
header = (table / 'gimmickinfo.staticinfoheader').read_bytes()
body = (table / 'gimmickinfo.staticinfobody').read_bytes()
count = struct.unpack_from('<H', header)[0]
prefix = len(header) - count * 8
if prefix not in (2, 4):
    raise ValueError('Unknown table format')
entries = [struct.unpack_from('<II', header, prefix + i * 8) for i in range(count)]
rows = []
for line in sources[0].read_text().splitlines():
    try:
        record = json.loads(line)
    except json.JSONDecodeError:
        continue  # The logger may be writing its final line.
    if record.get('kind') != 1:
        continue
    data = bytes.fromhex(record['descriptor'])
    ordinal = struct.unpack_from('<H', data, 0xd0)[0]
    row = {'sample': record['sample'], 'actor': record['actor'], 'ordinal': ordinal}
    if ordinal < count:
        key, offset = entries[ordinal]
        end = entries[ordinal + 1][1] if ordinal + 1 < count else len(body)
        stored_key, length = struct.unpack_from('<II', body, offset)
        if stored_key != key or not 0 < length < 256 or offset + 8 + length > end:
            raise ValueError('Invalid table record')
        row.update(key=hex(key), name=body[offset + 8:offset + 8 + length].decode('ascii'))
    else:
        row['name'] = None
    rows.append(row)
report = {'pid': pid, 'source': sources[0].name, 'descriptor_ordinal_offset': '0xd0',
          'evidence': ['26cd3b0 receives descriptor+0xc8',
                       '26ce810 passes subobject+8 to table resolver 382860',
                       'fbdf6e0 assigns subobject+8 from scene chart resolver 2044e30'],
          'counts': dict(collections.Counter(r['name'] for r in rows)), 'rows': rows,
          'limits': 'Classification does not establish spawn, persistence, or destruction contracts.'}
(OUT / f'instant-classification-{pid}.json').write_text(json.dumps(report, indent=2), encoding='utf8')
print(json.dumps({'records': len(rows), 'counts': report['counts']}))
