"""Identify category headers in the copied 2976 fielddefault.road sample."""

from pathlib import Path
import hashlib
import json
import struct

MOD = Path(__file__).resolve().parents[1]
SAMPLE = MOD / 'research/standalone-2976/samples/fielddefault.road'
OUT = MOD / 'research/standalone-2976/FIELDDEFAULT-CATEGORIES.json'
EXPECTED = 'e241fa2b9e109cacd7586e07ca6a200aec8a7abc920d666b9828ec9ace3e84dd'
data = SAMPLE.read_bytes()
if hashlib.sha256(data).hexdigest() != EXPECTED:
    raise RuntimeError('copied native resource changed')
version, _, _, _, _, count = struct.unpack_from('<I4iI', data)
if version != 46 or count != 4:
    raise RuntimeError('unexpected road header')
names = ('worldmaproad', 'wagon', 'train', 'ship')
headers = []
for name in names:
    marker = struct.pack('<I', len(name)) + name.encode('ascii')
    if data.count(marker) != 1:
        raise RuntimeError(f'nonunique category marker: {name}')
    offset = data.index(marker)
    node_count = struct.unpack_from('<I', data, offset + len(marker))[0]
    if node_count > 1000000:
        raise RuntimeError(f'invalid node count: {name}')
    headers.append({'name': name, 'header_offset': offset,
                    'node_count': node_count})
if headers[0]['header_offset'] != 24 or any(
    a['header_offset'] >= b['header_offset'] for a, b in zip(headers, headers[1:])):
    raise RuntimeError('unexpected category order')
for i, entry in enumerate(headers):
    entry['next_header_or_file_end'] = (
        headers[i + 1]['header_offset'] if i + 1 < len(headers) else len(data))
assert headers[1]['header_offset'] == 2732175  # fully decoded first-category end
report = {'source_sha256': EXPECTED, 'format_version': version,
          'category_count': count, 'file_bytes': len(data),
          'categories': headers,
          'scope': 'unique headers and order; wagon/train/ship bodies not decoded',
          'caution': 'No terrain category in this resource does not prove no terrain routes elsewhere.'}
OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps([(row['name'], row['node_count']) for row in headers]))
