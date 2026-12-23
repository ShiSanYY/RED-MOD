"""Read only the current actor's special clip cache used by native 9D7CF0.

No historical pointers, resource retention, game calls, debugger or writes.
At most 48 live cache entries and two current synthetic chart namespaces.
"""
import json
import math
import struct
from datetime import datetime, timezone
from capture_revival_state import frame
from match_action_name_hashes import name_hash
from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader


def observe_special_cache(game, anchor):
    reader = Reader(*game[:3])
    checks = []

    def read(address, size):
        value = reader.read(address, size)
        checks.append((address, value))
        return value

    def ptr(address):
        return struct.unpack('<Q', read(address, 8))[0]

    def name(wrapper):
        chars, length, cached = struct.unpack('<QII', read(wrapper, 16))
        if cached != 0xffffffff and not 0 < length < 240:
            raise ValueError('Invalid cached name length')
        raw = reader.read(chars, 240 if cached == 0xffffffff else length + 1)
        if b'\0' not in raw:
            raise ValueError('Unterminated bounded name')
        raw = raw.split(b'\0', 1)[0]
        if not raw or not all(32 <= byte < 127 for byte in raw):
            raise ValueError('Invalid bounded ASCII name')
        checks.append((chars, raw + b'\0'))
        key = name_hash(raw)
        if cached != 0xffffffff and (length != len(raw) or cached != key):
            raise ValueError('Cached name mismatch')
        return {'wrapper': hex(wrapper), 'text': raw.decode('ascii'),
                'hash': hex(key), 'cache_initialized': cached != 0xffffffff}

    try:
        prefix = read(game[1] + 0x9d7cf0, 15)
        if prefix.hex() != '48895c240848896c24184889742420':
            raise ValueError('Special cache lookup code changed')
        before = frame(reader, game[1], anchor)
        if not before['stable']:
            raise ValueError('Unstable actor')
        controller = int(before['controller'], 16)
        control = ptr(controller + 0xe8)
        vector = ptr(control + 0x140)
        count = struct.unpack('<I', read(control + 0x148, 4))[0]
        if count > 48:
            raise ValueError('Special cache exceeds observation limit')
        clips = []
        for index in range(count):
            address = ptr(vector + index * 8)
            item = {'index': index, 'address': hex(address)}
            clips.append(item)
            if not address:
                continue
            inactive = read(address + 0x15, 1)[0]
            item['inactive_15'] = inactive
            if inactive:
                continue
            table = ptr(address)
            item['vtable_rva'] = hex(table - game[1])
            if table != game[1] + 0x5a46a48:
                item['unresolved'] = 'Not the verified native clip layout'
                continue
            item['name'] = name(ptr(address + 0x18))
            duration = struct.unpack('<f', read(address + 0x8c, 4))[0]
            if not math.isfinite(duration) or not 0 < duration < 3600:
                raise ValueError('Implausible native clip duration')
            item['duration'] = duration
        # Normal branch of 9D7CF0 first checks this receiver-owned reference,
        # before consulting the ordinary collection pool. Never follow an old
        # captured request pointer to obtain it.
        holder = ptr(control + 0x88)
        receiver = ptr(holder + 0x110)
        direct = ptr(receiver + 0xd8)
        cached_clip = {'receiver': hex(receiver), 'address': hex(direct)}
        if direct:
            inactive = read(direct + 0x15, 1)[0]
            cached_clip['inactive_15'] = inactive
            table = ptr(direct)
            cached_clip['vtable_rva'] = hex(table - game[1])
            if not inactive and table == game[1] + 0x5a46a48:
                cached_clip['name'] = name(ptr(direct + 0x18))
                cached_clip['duration'] = struct.unpack('<f', read(direct + 0x8c, 4))[0]
        charts = []
        for offset in (0x70, 0x78):
            manager = ptr(controller + offset)
            item = {'offset': hex(offset), 'manager': hex(manager)}
            charts.append(item)
            if not manager:
                continue
            if reader.rtti(manager)['type'] != '.?AVActionChartPackageSet@pa@@':
                raise ValueError('Unexpected chart set type')
            package = ptr(manager + 0x48)
            item['package'] = hex(package)
            if not package:
                continue
            if reader.rtti(package)['type'] != '.?AVActionChartPackage_BaseData@pa@@':
                raise ValueError('Unexpected chart package type')
            item['namespace'] = name(ptr(package + 0x18))
            item['special_lookup_flags_2a6_2a7'] = list(read(package + 0x2a6, 2))
        after = frame(reader, game[1], anchor)
        stable = (after['stable'] and before['actor'] == after['actor']
                  and before['controller'] == after['controller']
                  and all(reader.read(a, len(b)) == b for a, b in checks))
        return {'pid': game[0], 'actor': before['actor'], 'controller': hex(controller),
                'control': hex(control), 'cache': hex(vector), 'clips': clips,
                'receiver_cached_clip': cached_clip,
                'charts': charts, 'links_stable': stable, 'bytes_read': reader.bytes_read,
                'scope': __doc__, 'function_called': False, 'owns_references': False}
    finally:
        reader.close()


if __name__ == '__main__':
    report = observe_special_cache(*open_session())
    path = ROOT / 'research/runtime_observations' / (
        'special_clip_cache_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **report}, indent=2))
    if not report['links_stable']:
        raise ValueError('Links changed; discard association')
