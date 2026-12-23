"""Read a bounded live basic chart table and match config bytes to local copies.

No writes to the process. Requires the current verified game build. Table indices
and raw fields are evidence only, not certified transition or condition semantics.
"""
import hashlib
import json
from datetime import datetime, timezone
import struct
from capture_alert import ROOT, Reader, inspect, find_game, frame


def main():
    initial = inspect()
    game = find_game()
    if not game or initial.get('pid') != game[0] or not initial.get('actor_survey', {}).get('stable'):
        raise ValueError('Stable gameplay required')
    scan = json.loads((ROOT.parent / '冥想功能/research/runtime_candidate_scan.json').read_text())
    anchors = {int(p['hits'][0]['global_pointer_rva'], 16) for p in scan['patterns']
               if p['role'] == 'WorldSystem' and len(p['hits']) == 1}
    if len(anchors) != 1:
        raise ValueError('Ambiguous anchor')
    reader = Reader(*game[:3])
    try:
        chart = frame(reader, game[1], anchors.pop())
    finally:
        reader.close()
    if not chart['stable']:
        raise ValueError('Unstable chart')
    results = []
    for channel in chart['channels']:
        name = channel['chart']
        if name not in ('loweraction/1_pc/1_phm/basic_lower', 'upperaction/1_pc/1_phm/basic_upper'):
            continue
        source = ROOT / 'research/extracted/0010/actionchart/bin__' / (name + '.paac')
        data = source.read_bytes()
        package = int(channel['node_pointer'], 16)
        reader = Reader(*game[:3])
        try:
            table = reader.ptr(package + 0x238)
            count = struct.unpack('<I', reader.read(package + 0x240, 4))[0]
            if not 1 <= count <= 4096:
                raise ValueError('Table count outside limit')
        finally:
            reader.close()
        entries = []
        for index in range(count):
            reader = Reader(*game[:3])
            try:
                if reader.ptr(package + 0x238) != table or struct.unpack('<I', reader.read(package + 0x240, 4))[0] != count:
                    raise ValueError('Table replaced')
                live_name = reader.read(reader.ptr(reader.ptr(package + 0x18)), 128).split(b'\0')[0].decode('ascii')
                if live_name != name:
                    raise ValueError('Resource replaced')
                state = reader.ptr(table + index * 8)
                block = reader.read(state, 0x58)
                owner = struct.unpack_from('<Q', block, 0x10)[0]
                config = struct.unpack_from('<Q', block, 0x38)[0]
                if owner != package:
                    raise ValueError('State owner mismatch')
                raw = reader.read(config, 0xa0)
                children = {}
                for field in (0x18, 0x20, 0x28, 0x30):
                    address = struct.unpack_from('<Q', block, field)[0]
                    if address < 0x10000:
                        continue
                    child = reader.read(address, 64)
                    found = []
                    cursor = data.find(child)
                    while cursor >= 0:
                        found.append(cursor)
                        cursor = data.find(child, cursor + 1)
                    children[hex(field)] = {'address': hex(address), 'bytes': child.hex(), 'exact_file_offsets': found}
                matches = []
                pos = data.find(raw)
                while pos >= 0:
                    matches.append(pos)
                    pos = data.find(raw, pos + 1)
                if reader.ptr(table + index * 8) != state or reader.read(state, 0x58) != block or reader.read(config, 0xa0) != raw:
                    raise ValueError('State changed')
                entries.append({'index': index, 'state': hex(state), 'state_bytes': block.hex(),
                                'config_bytes': raw.hex(), 'exact_file_offsets': matches, 'children': children})
            finally:
                reader.close()
        results.append({'chart': name, 'package': hex(package), 'count': count,
                        'source_sha256': hashlib.sha256(data).hexdigest(), 'entries': entries})
    if not results:
        raise ValueError('No current basic charts; retry after revival in normal gameplay')
    folder = ROOT / 'research/runtime_observations'
    folder.mkdir(exist_ok=True)
    target = folder / ('chart_map_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    target.write_text(json.dumps({'initial': initial, 'scope': __doc__, 'charts': results}, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(target), 'charts': [{'chart': c['chart'], 'count': c['count'],
        'matched': sum(bool(e['exact_file_offsets']) for e in c['entries'])} for c in results]}))


if __name__ == '__main__':
    main()
