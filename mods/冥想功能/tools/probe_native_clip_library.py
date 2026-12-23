"""Read the current player's native collection lookup; no game calls or writes.

Reproduce only 2BFA2B0's bounded binary search by name hash and exact bytes.
The returned reference is observed, not acquired/owned by this process.
"""
import json
import struct
from datetime import datetime, timezone

from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader
from capture_revival_state import frame
from match_action_name_hashes import name_hash


def observe_library(game, anchor, collection_name='upperaction/1_pc/1_phm/basic_upper', clip_names=None):
    reader = Reader(*game[:3])
    checks = []
    names = {}

    def read(address, size):
        value = reader.read(address, size)
        checks.append((address, value))
        return value

    def ptr(address):
        return struct.unpack('<Q', read(address, 8))[0]

    def name(field):
        if field in names:
            return names[field]
        wrapper = ptr(field)
        chars = ptr(wrapper)
        length, cached_hash = struct.unpack('<II', read(wrapper + 8, 8))
        raw = reader.read(chars, 240)
        if b'\0' not in raw:
            raise ValueError('Name exceeds read limit')
        raw = raw.split(b'\0', 1)[0]
        if not raw or not all(32 <= x < 127 for x in raw):
            raise ValueError('Expected bounded ASCII name')
        checks.append((chars, raw + b'\0'))
        key = name_hash(raw)
        if cached_hash != 0xffffffff and (length != len(raw) or cached_hash != key):
            raise ValueError('Cached name does not match local calculation')
        result = {'text': raw.decode('ascii'), 'hash': hex(key),
                  'cached_length': length, 'cached_hash': hex(cached_hash)}
        names[field] = result
        return result

    def kind(address):
        try:
            return reader.rtti(address)
        except (ValueError, OSError, UnicodeError) as exc:
            return {'unresolved': str(exc)}

    def search_collection(vector, count, target):
        item = {'collection': None, 'visited': []}
        lo, hi = 0, count - 1
        for _ in range(16):
            if lo > hi:
                break
            mid = lo + (hi - lo) // 2
            reference_slot = vector + mid * 8
            collection = ptr(reference_slot)
            candidate = name(collection + 0x28)
            item['visited'].append({'index': mid, 'name': candidate})
            a = (int(target['hash'], 16), target['text'])
            b = (int(candidate['hash'], 16), candidate['text'])
            if a < b:
                hi = mid - 1
            elif a > b:
                lo = mid + 1
            else:
                vtable = ptr(collection)
                lookup = ptr(vtable + 0x10)
                if not game[1] <= lookup < game[1] + game[2]:
                    raise ValueError('Collection lookup outside game image')
                item['collection'] = {'address': hex(collection),
                    'reference_slot': hex(reference_slot), 'name': candidate,
                    'inactive_15': read(collection + 0x15, 1)[0],
                    'vtable_rva': hex(vtable - game[1]),
                    'lookup_rva': hex(lookup - game[1]),
                    'lookup_prefix': reader.read(lookup, 24).hex(),
                    'rtti': kind(collection), 'bytes': reader.read(collection, 0x80).hex()}
                break
        else:
            raise ValueError('Binary search step limit exceeded')
        return item

    def search_clip(collection, target_text):
        # 2C28C20 -> 2C29790, a hash-only binary search. Exact text is
        # additionally required here so a hash collision is not misidentified.
        if (collection['vtable_rva'] != '0x5a23a48'
                or collection['lookup_rva'] != '0x2c28c20'
                or collection['lookup_prefix'] != '89542410534883ec2085d27442488d5938837b0800743848'
                or collection['inactive_15'] != 0):
            raise ValueError('Unsupported collection lookup implementation')
        address = int(collection['address'], 16)
        vector = ptr(address + 0x38)
        count = struct.unpack('<I', read(address + 0x40, 4))[0]
        if not 0 < count <= 16384:
            raise ValueError('Clip count outside bounds')
        target_key = name_hash(target_text.encode('ascii'))
        item = {'target': target_text, 'target_hash': hex(target_key),
                'table_count': count, 'visited': [], 'resource': None}
        lo, hi = 0, count - 1
        for _ in range(16):
            if lo > hi:
                break
            mid = lo + (hi - lo) // 2
            resource = ptr(vector + mid * 8)
            candidate = name(resource + 0x18)
            key = int(candidate['hash'], 16)
            item['visited'].append({'index': mid, 'name': candidate})
            if target_key < key:
                hi = mid - 1
            elif target_key > key:
                lo = mid + 1
            else:
                if target_text != candidate['text']:
                    raise ValueError('Hash collision: exact resource name differs')
                vtable = ptr(resource)
                inactive = read(resource + 0x15, 1)[0]
                raw = reader.read(resource, 0xa0)
                item['resource'] = {'address': hex(resource), 'name': candidate,
                    'vtable_rva': hex(vtable - game[1]), 'inactive_15': inactive,
                    'duration_8c': struct.unpack('<f', read(resource + 0x8c, 4))[0],
                    'bytes': raw.hex(), 'rtti': kind(resource)}
                break
        else:
            raise ValueError('Clip binary search step limit exceeded')
        return item

    try:
        before = frame(reader, game[1], anchor)
        if not before['stable']:
            raise ValueError('Unstable player identity')
        controller = int(before['controller'], 16)
        control = ptr(controller + 0xe8)
        holder = ptr(control + 0x88)
        member = ptr(holder + 0x130)
        owner = ptr(member)
        state = ptr(owner + 8)
        pool = ptr(state + 0x98)
        vector = ptr(pool + 0x30)
        count = struct.unpack('<I', read(pool + 0x38, 4))[0]
        if not 0 < count <= 4096:
            raise ValueError('Collection count outside bounds')
        channels = []
        for channel in (0, 1):
            slot = ptr(holder + 0x88 + channel * 8)
            package = ptr(slot + 8)
            target = name(package + 0x18)
            item = {'channel': channel, 'slot': hex(slot), 'package': hex(package),
                    'package_name': target, 'alternate_flags': read(package + 0x2a6, 2).hex(),
                    **search_collection(vector, count, target)}
            channels.append(item)
        target_text = collection_name
        meditation = search_collection(vector, count, {
            'text': target_text, 'hash': hex(name_hash(target_text.encode('ascii')))})
        if clip_names is None:
            clip_names = ['character/motion/1_pc/1_phm/cd_phm_basic_00_00_sit_std_meditation_' + phase + '_02.paa'
                          for phase in ('stt', 'ing', 'end')]
        if not 1<=len(clip_names)<=5 or any(len(n)>239 for n in clip_names):
            raise ValueError('Requested clip list outside bounds')
        if meditation['collection']:
            meditation['clips'] = [search_clip(meditation['collection'],n) for n in clip_names]
        meditation['requested_collection'] = collection_name
        after = frame(reader, game[1], anchor)
        stable = (after['stable'] and before['actor'] == after['actor']
                  and before['controller'] == after['controller']
                  and all(reader.read(a, len(v)) == v for a, v in checks))
        return {'pid': game[0], 'actor': before['actor'], 'controller': hex(controller),
                'pool': hex(pool), 'pool_rtti': kind(pool), 'count': count,
                'channels': channels, 'meditation': meditation,
                'links_stable': stable, 'bytes_read': reader.bytes_read,
                'function_called': False, 'debugger_started': False, 'owns_references': False}
    finally:
        reader.close()


def main():
    report = observe_library(*open_session())
    path = ROOT / 'research/runtime_observations' / (
        'native_clip_library_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **report}, indent=2))
    if not report['links_stable']:
        raise ValueError('Identity changed; discard association')


if __name__ == '__main__':
    main()
