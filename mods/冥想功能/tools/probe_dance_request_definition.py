"""Read the already cached category-4 definition referenced by an observed request.

Reproduces only the cached lookup branches of 1F9F120/39A0D0. Never invokes
their lazy-load branches or reuses an old heap/stack address from the recording.
"""
import argparse
import json
import struct
from datetime import datetime, timezone
from pathlib import Path
from probe_running_game import ROOT, Reader
from probe_playback_clock import open_session


def observe(game, key):
    reader = Reader(*game[:3])
    checks = []
    def read(address, count):
        value = reader.read(address, count)
        checks.append((address, value))
        return value
    def pointer(address):
        return struct.unpack('<Q', read(address, 8))[0]
    def u32(address):
        return struct.unpack('<I', read(address, 4))[0]
    def name(address):
        wrapper = pointer(address)
        raw = read(wrapper, 16)
        chars = struct.unpack_from('<Q', raw)[0]
        value = reader.read(chars, 240)
        if b'\0' not in value:
            raise ValueError('Definition name outside bound')
        value = value.split(b'\0', 1)[0]
        if not value or not all(32 <= x < 127 for x in value):
            raise ValueError('Not a bounded ASCII definition name')
        checks.append((chars, value + b'\0'))
        return value.decode('ascii')
    try:
        root = pointer(game[1] + 0x6c2afd8)
        high, low = key >> 32, key & 0xffffffff
        buckets, entries = u32(root + 0x68), u32(root + 0x6c)
        if not 0 < buckets <= 65536 or not 0 < entries <= 65536:
            raise ValueError('Static definition map outside bounds')
        bucket = pointer(root + 0x78) + (high % buckets) * 0x100
        count = u32(bucket)
        if count > 31:
            raise ValueError('Definition bucket exceeds its 0x100 stride')
        rows = pointer(root + 0x80)
        found = []
        for index in range(count):
            stored, slot = struct.unpack('<II', read(bucket + 8 + index * 8, 8))
            if stored != high:
                continue
            if slot >= 65536:
                raise ValueError('Definition row index outside bounds')
            row = pointer(rows + slot * 8)
            if u32(row + 4) == high:
                found.append(u32(row + 8))
        if len(found) != 1:
            raise ValueError('Requested category-4 key not uniquely mapped')
        index = found[0]
        if not index < u32(root + 8) <= 65536:
            raise ValueError('Definition cache index outside bounds')
        owner = pointer(pointer(root + 0x58) + index * 8)
        if not owner:
            raise ValueError('Definition not already cached; no native lazy load attempted')
        fallback = pointer(owner + 0x28)
        count = u32(owner + 0x58)
        array = pointer(owner + 0x50)
        if count > 256:
            raise ValueError('Definition array exceeds bounded survey')
        selected = fallback if fallback and low else array + low * 0xf0
        if not (fallback and low) and low >= count:
            raise ValueError('Selected definition index outside array')
        definitions = []
        # The full bounded array lets us identify available variants by their
        # actual names, not by assuming that low-word indices are 00..04.
        for i in range(count):
            entry = array + i * 0xf0
            try:
                text = name(entry + 8)
            except (ValueError, OSError, UnicodeError) as exc:
                definitions.append({'index': i, 'name_error': str(exc)})
                continue
            definitions.append({'index': i, 'name': text, 'address': hex(entry),
                                'selected': entry == selected,
                                'bytes': reader.read(entry, 0xf0).hex()})
        return {'pid': game[0], 'key': hex(key), 'category': 4, 'staticinfo_index': index,
                'root': hex(root), 'owner': hex(owner), 'selected': hex(selected),
                'fallback': hex(fallback), 'definitions': definitions,
                'links_stable': all(reader.read(a, len(b)) == b for a, b in checks),
                'bytes_read': reader.bytes_read, 'function_called': False,
                'scope': __doc__}
    finally:
        reader.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request_report', type=Path)
    args = parser.parse_args()
    path = args.request_report.resolve()
    allowed = [(ROOT / 'build' / name).resolve() for name in ('sequence-observer', 'sequence-observer-bindings')]
    if not any(path.is_relative_to(folder) for folder in allowed) or path.stat().st_size > 65536:
        raise ValueError('Only bounded project observer reports are accepted')
    saved = json.loads(path.read_text())
    records = [json.loads(s) for s in saved['native_log'].splitlines() if s]
    requests = [r for r in records if r['event'] == 'native_request_observed']
    if len(requests) != 1:
        raise ValueError('One unambiguous request is required')
    request = bytes.fromhex(requests[0]['before'])
    if len(request) != 0x70 or request[0x11] != 4:
        raise ValueError('Unexpected request size/category')
    game, _ = open_session()
    if game[0] != saved['pid']:
        raise ValueError('Process changed since capture')
    report = observe(game, struct.unpack_from('<Q', request, 0x18)[0])
    output = ROOT / 'research/runtime_observations' / ('dance_request_definition_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(output), **{k:v for k,v in report.items() if k != 'definitions'},
                     'definitions': [{k:v for k,v in d.items() if k != 'bytes'} for d in report['definitions']]}, indent=2))
    if not report['links_stable']:
        raise ValueError('Definition associations changed; discard')
