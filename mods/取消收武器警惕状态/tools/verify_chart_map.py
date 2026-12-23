"""Verify mapped config and graph bytes against the hashed local source.

Uses the common loaded-file base to disambiguate identical config blocks.
This verifies resource layout, not the meaning of graph conditions.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]


def verify(chart, data):
    if hashlib.sha256(data).hexdigest() != chart['source_sha256']:
        raise ValueError('Source hash mismatch')
    if chart['count'] != len(chart['entries']) or struct.unpack_from('<I', data)[0] != chart['count']:
        raise ValueError('Serialized and runtime counts differ')
    bases = set()
    for e in chart['entries']:
        offsets = e['exact_file_offsets']
        if len(offsets) == 1:
            address = struct.unpack_from('<Q', bytes.fromhex(e['state_bytes']), 0x38)[0]
            bases.add(address - offsets[0])
    if len(bases) != 1:
        raise ValueError('No single loaded source base')
    base = bases.pop()
    rows = []
    for index, e in enumerate(chart['entries']):
        if e['index'] != index:
            raise ValueError('Missing or duplicate runtime index')
        state = bytes.fromhex(e['state_bytes'])
        offset = struct.unpack_from('<Q', state, 0x38)[0] - base
        raw = bytes.fromhex(e['config_bytes'])
        if offset < 4 or offset not in e['exact_file_offsets'] or data[offset:offset + len(raw)] != raw:
            raise ValueError('Config identity mismatch')
        node = e['children']['0x18']
        graph_offset = int(node['address'], 16) - base
        graph = bytes.fromhex(node['bytes'])
        if graph_offset < 0 or graph_offset not in node['exact_file_offsets'] or data[graph_offset:graph_offset + len(graph)] != graph:
            raise ValueError('Graph identity mismatch')
        rows.append({'index': index, 'config_offset': offset, 'graph_offset': graph_offset,
                     'graph_field_54_candidate': struct.unpack_from('<I', data, graph_offset + 0x54)[0]})
    if [e['config_offset'] for e in rows] != sorted({e['config_offset'] for e in rows}):
        raise ValueError('Config records are not distinct and ordered')
    return {'chart': chart['chart'], 'count': len(rows), 'loaded_source_base': hex(base),
            'unique_graph_records': len({r['graph_offset'] for r in rows}), 'entries': rows}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mapping', type=Path)
    a = p.parse_args()
    source = a.mapping.resolve()
    if not source.is_relative_to(ROOT / 'research/runtime_observations'):
        raise ValueError('Expected project-local mapping')
    mapping = json.loads(source.read_text())
    verified = []
    for chart in mapping['charts']:
        name = chart['chart']
        if name not in ('loweraction/1_pc/1_phm/basic_lower', 'upperaction/1_pc/1_phm/basic_upper'):
            raise ValueError('Unexpected chart')
        data = (ROOT / 'research/extracted/0010/actionchart/bin__' / (name + '.paac')).read_bytes()
        verified.append(verify(chart, data))
    result = {'source': str(source.relative_to(ROOT)), 'scope': __doc__, 'charts': verified}
    target = source.with_suffix('.verified.json')
    target.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(target), 'charts': [{k: v for k, v in c.items() if k != 'entries'} for c in verified]}))
