"""Bounded read-only index of one current actor's native animation collections.

Names and object links are rechecked; no resource is retained or invoked.
This enumerates collection names, not every clip or arbitrary process memory.
"""
import json
import struct
from datetime import datetime, timezone
from capture_revival_state import frame
from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader
from match_action_name_hashes import name_hash


def observe_index(game, anchor):
    reader = Reader(*game[:3])
    checks = []

    def read(address, size):
        value = reader.read(address, size)
        checks.append((address, value))
        return value

    def ptr(address):
        return struct.unpack('<Q', read(address, 8))[0]

    try:
        before = frame(reader, game[1], anchor)
        if not before['stable']:
            raise ValueError('Unstable actor')
        controller = int(before['controller'], 16)
        control = ptr(controller + 0xe8)
        holder = ptr(control + 0x88)
        member = ptr(holder + 0x130)
        owner = ptr(member)
        state = ptr(owner + 8)
        pool = ptr(state + 0x98)
        vector = ptr(pool + 0x30)
        count = struct.unpack('<I', read(pool + 0x38, 4))[0]
        if not 0 < count <= 192:
            raise ValueError('Collection index exceeds 64KB observation budget')
        entries = []
        previous = None
        ordering_anomalies = []
        for index in range(count):
            collection = ptr(vector + 8 * index)
            vtable = ptr(collection)
            inactive = read(collection + 0x15, 1)[0]
            wrapper = ptr(collection + 0x28)
            chars, length, cached = struct.unpack('<QII', read(wrapper, 16))
            if cached != 0xffffffff and not 0 < length <= 159:
                raise ValueError('Invalid cached namespace length')
            raw = reader.read(chars, 160 if cached == 0xffffffff else length + 1)
            if b'\0' not in raw:
                raise ValueError('Unterminated bounded namespace')
            raw = raw.split(b'\0', 1)[0]
            if not raw or not all(32 <= v < 127 for v in raw):
                raise ValueError('Invalid ASCII namespace')
            checks.append((chars, raw + b'\0'))
            key = name_hash(raw)
            if cached != 0xffffffff and (key != cached or len(raw) != length):
                raise ValueError('Cached namespace mismatch')
            ordering = (key, raw)
            if previous is not None and ordering <= previous:
                ordering_anomalies.append({'index': index, 'previous_hash': hex(previous[0]),
                    'previous_name': previous[1].decode('ascii'), 'hash': hex(key),
                    'name': raw.decode('ascii'), 'equal': ordering == previous})
            previous = ordering
            entries.append({'index': index, 'address': hex(collection),
                            'namespace_wrapper': hex(wrapper),
                            'name': raw.decode('ascii'), 'hash': hex(key),
                            'vtable_rva': hex(vtable - game[1]), 'inactive_15': inactive})
        after = frame(reader, game[1], anchor)
        stable = (after['stable'] and before['actor'] == after['actor']
                  and before['controller'] == after['controller']
                  and all(reader.read(a, len(b)) == b for a, b in checks))
        return {'pid': game[0], 'actor': before['actor'], 'pool': hex(pool),
                'entries': entries, 'ordering_anomalies': ordering_anomalies,
                'links_stable': stable, 'bytes_read': reader.bytes_read,
                'scope': __doc__, 'function_called': False, 'owns_references': False}
    finally:
        reader.close()


if __name__ == '__main__':
    report = observe_index(*open_session())
    path = ROOT / 'research/runtime_observations' / (
        'native_collection_index_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **report}, indent=2))
    if not report['links_stable']:
        raise ValueError('Links changed; discard index')
