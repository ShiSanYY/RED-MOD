"""Bounded read-only inspection of the submit path's controller +70/+78 charts."""
from datetime import datetime, timezone
import json
import struct
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame


def observe(reader, base, anchor, ui_candidate=False):
    checks = []
    def read(address, length):
        raw = reader.read(address, length)
        checks.append((address, raw))
        return raw
    def ptr(address):
        return struct.unpack('<Q', read(address, 8))[0]
    before = frame(reader, base, anchor, ui_candidate)
    if not before['stable']:
        raise ValueError('Unstable actor')
    controller = int(before['controller'], 16)
    # 226FD50 -> EA2B1E0 examines two 0x78-byte request slots via +0x80.
    # Their counters may legitimately change during a read, so record separately
    # from the rechecked structural links; do not interpret as a completion flag.
    request_pointer = ptr(controller + 0x80)
    request_sample = {'address': hex(request_pointer), 'scope': 'Volatile request bytes; semantics and atomicity unverified'}
    if request_pointer:
        request_sample['bytes'] = reader.read(request_pointer, 0xf0).hex()
    charts = []
    for offset in (0x70, 0x78):
        item = {'controller_offset': hex(offset)}
        charts.append(item)
        manager = ptr(controller + offset)
        item['manager'] = hex(manager)
        if not manager:
            continue
        try:
            item['manager_rtti'] = reader.rtti(manager)
            if item['manager_rtti']['type'] != '.?AVActionChartPackageSet@pa@@':
                raise ValueError('Unexpected chart set type')
            package = ptr(manager + 0x48)
            item['package'] = hex(package)
            if not package:
                continue
            item['package_rtti'] = reader.rtti(package)
            if item['package_rtti']['type'] != '.?AVActionChartPackage_BaseData@pa@@':
                raise ValueError('Not an ActionChartPackage')
            # 23784A0 writes timing-related values through package+308.
            # These may be configuration, not a ticking playback position.
            timing = ptr(package + 0x308)
            item['timing_candidate'] = {'address': hex(timing),
                'scope': 'Volatile bounded bytes; not a verified completion signal'}
            if timing:
                item['timing_candidate']['offset'] = '0x220'
                item['timing_candidate']['bytes'] = reader.read(timing + 0x220, 0x150).hex()
            count = struct.unpack('<I', read(package + 0x240, 4))[0]
            item['resource_count'] = count
            if count > 16:
                raise ValueError('Not a small synthetic resource table')
            array = ptr(package + 0x238)
            entries = []
            for index in range(count):
                entry = ptr(array + 8 * index)
                raw = read(entry, 0x50)
                resource = struct.unpack_from('<Q', raw, 0x40)[0]
                record = {'index': index, 'entry': hex(entry), 'bytes': raw.hex(), 'resource': hex(resource)}
                record['name_hashes'] = [hex(v) for v in struct.unpack_from('<2I', raw)]
                header = struct.unpack_from('<Q', raw, 0x38)[0]
                if header:
                    header_bytes = read(header, 0x9c)
                    path_count = struct.unpack('<I', read(package + 0x48, 4))[0]
                    path_data, path_offsets = ptr(package + 0x38), ptr(package + 0x40)
                    record['path_candidates'] = []
                    for field in (0x90, 0x92):
                        path_index = struct.unpack_from('<H', header_bytes, field)[0]
                        if 0 < path_count <= 8192 and path_index < path_count:
                            path_offset = struct.unpack('<I', read(path_offsets + path_index * 4, 4))[0]
                            if path_offset > 4 * 1024 * 1024:
                                raise ValueError('Path offset exceeds bound')
                            encoded = reader.read(path_data + path_offset, 240).split(b'\0', 1)[0]
                            if len(encoded) == 240 or not all(32 <= v < 127 for v in encoded):
                                raise ValueError('Invalid bounded path')
                            checks.append((path_data + path_offset, encoded + b'\0'))
                            record['path_candidates'].append({'field': hex(field), 'path': encoded.decode('ascii')})
                if resource:
                    record['resource_rtti'] = reader.rtti(resource)
                    # Store bounded pointer candidates for offline comparison, not arbitrary scans.
                    record['resource_prefix'] = reader.read(resource, 256).hex()
                entries.append(record)
            item['entries'] = entries
        except (OSError, ValueError, UnicodeError) as exc:
            item['error'] = str(exc)
    after = frame(reader, base, anchor, ui_candidate)
    return {'actor': before['actor'], 'actor_source': before['actor_source'], 'charts': charts, 'request_sample': request_sample,
            'stable': after['stable'] and after['actor'] == before['actor'] and after['controller'] == before['controller'] and all(reader.read(a, len(b)) == b for a,b in checks),
            'bytes_read': reader.bytes_read}


def main():
    initial = inspect()
    if initial.get('actor_survey', {}).get('identity') != 'Kliff' or not initial['actor_survey'].get('stable'):
        raise ValueError('Stable Kliff required')
    game = find_game()
    if not game or game[0] != initial['pid']:
        raise ValueError('Game changed')
    scan = json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors = {int(p['hits'][0]['global_pointer_rva'], 16) for p in scan['patterns'] if p['role'] == 'WorldSystem' and len(p['hits']) == 1}
    if len(anchors) != 1:
        raise ValueError('Ambiguous anchor')
    reader = Reader(*game[:3])
    try:
        result = observe(reader, game[1], anchors.pop())
    finally:
        reader.close()
    result['utc'] = datetime.now(timezone.utc).isoformat()
    path = ROOT/'research/runtime_observations'/('body_chart_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **result}, indent=2))


if __name__ == '__main__':
    main()
