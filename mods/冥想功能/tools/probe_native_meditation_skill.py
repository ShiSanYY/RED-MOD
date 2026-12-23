"""Bounded read-only lookup of the resurrection sitting skill.

Static evidence: 1450260 -> 144FA30 lowercases then hashes the alias;
ED9CE10 resolves the returned key in SkillInfoManager and reads a u16 index;
381D30 checks that index and may load data. This tool ONLY reads data already
cached. It never calls any of those functions or enters a game state.
"""
import json
import struct
from datetime import datetime, timezone

from match_action_name_hashes import name_hash

ALIAS = 'SIT_MEDIATION_REVIVE'  # Original resource spelling, not a correction.


class Snapshot:
    def __init__(self, reader):
        self.reader = reader
        self.checks = []

    def read(self, address, size):
        value = self.reader.read(address, size)
        self.checks.append((address, value))
        return value

    def ptr(self, address):
        return struct.unpack('<Q', self.read(address, 8))[0]

    def u32(self, address):
        return struct.unpack('<I', self.read(address, 4))[0]

    def stable(self):
        return all(self.reader.read(a, len(v)) == v for a, v in self.checks)


def lookup(snapshot, manager, bucket_count_offset, key):
    """Transcribe one bucket of the two statically verified 0x30 maps.

    Buckets occupy 0x100 bytes. Indices are bounded conservatively; this does
    not claim their upper bound is the map's number of populated entries.
    """
    count = snapshot.u32(manager + bucket_count_offset)
    population = snapshot.u32(manager + bucket_count_offset + 4)
    if not count or not population:
        return None
    if count > 65536 or population > 65536:
        raise ValueError('Skill map exceeds the bounded survey')
    buckets = snapshot.ptr(manager + bucket_count_offset + 0x10)
    entries = snapshot.ptr(manager + bucket_count_offset + 0x18)
    raw = snapshot.read(buckets + (key % count) * 0x100, 0x100)
    used = struct.unpack_from('<I', raw)[0]
    if used > 31:
        raise ValueError('Bucket exceeds its demonstrated 0x100-byte storage')
    hits = []
    for i in range(used):
        candidate, index = struct.unpack_from('<II', raw, 8 + i * 8)
        if candidate != key:
            continue
        if index >= 65536:
            raise ValueError('Entry index exceeds survey bound')
        entry = snapshot.ptr(entries + index * 8)
        value = snapshot.read(entry, 16)
        if struct.unpack_from('<I', value, 4)[0] != key:
            raise ValueError('Map bucket and entry identity disagree')
        hits.append((entry, value))
    if len(hits) > 1:
        raise ValueError('Ambiguous duplicate entries')
    return hits[0] if hits else None


def probe(reader, base, alias=ALIAS):
    if not alias or len(alias) > 128 or not alias.isascii():
        raise ValueError('Expected one bounded ASCII skill name')
    s = Snapshot(reader)
    manager = s.ptr(base + 0x6c2a0a0)
    kind = reader.rtti(manager)
    if kind['type'] != '.?AVSkillInfoManager@pa@@' or kind['subobject_offset'] != 0:
        raise ValueError('Expected original SkillInfoManager')
    if s.ptr(manager) != base + 0x5979518:
        raise ValueError('Skill manager differs from the pinned constructor')
    # The static registration associates this manager with this exact callback.
    subscribers = s.ptr(base + 0x6bb4230)
    count = s.u32(base + 0x6bb4238)
    if count > 16:
        raise ValueError('Too many skill-name resolver subscribers')
    matching = []
    for i in range(count):
        raw = s.read(subscribers + i * 0x20, 0x20)
        obj, callback = struct.unpack_from('<QQ', raw)
        if obj == manager and callback == base + 0x1450260:
            matching.append(i)
    if len(matching) != 1:
        raise ValueError('Exact skill-name resolver registration not found')
    key_hash = name_hash(alias.lower().encode('ascii'))
    out = {'alias': alias, 'normalized_alias_hash': hex(key_hash),
           'manager': hex(manager), 'manager_type': kind,
           'resolver_subscriber': matching[0], 'status': 'alias_not_found',
           'game_function_called': False, 'state_entry_verified': False}
    alias_entry = lookup(s, manager, 0x38, key_hash)
    if alias_entry:
        skill_key = struct.unpack_from('<I', alias_entry[1], 8)[0]
        out.update(skill_key=skill_key, alias_entry=hex(alias_entry[0]),
                   status='skill_key_without_index')
        index_entry = lookup(s, manager, 0x68, skill_key)
        if index_entry:
            index = struct.unpack_from('<H', index_entry[1], 8)[0]
            limit = s.u32(manager + 8)
            if not limit <= 65536 or index >= limit or index == 0xffff:
                raise ValueError('Skill index outside verified cache range')
            info = s.ptr(s.ptr(manager + 0x58) + index * 8)
            out.update(internal_index=index, index_entry=hex(index_entry[0]),
                       cached_info=hex(info), status='skill_info_not_cached')
            if info:
                raw = s.read(info, 0x100)
                actual_key = struct.unpack_from('<I', raw)[0]
                wrapper = struct.unpack_from('<Q', raw, 8)[0]
                chars = s.ptr(wrapper)
                text = reader.read(chars, 160)
                if b'\0' not in text:
                    raise ValueError('Skill name is not bounded')
                name = text.split(b'\0', 1)[0]
                s.read(chars, len(name) + 1)
                if actual_key != skill_key:
                    raise ValueError('Cached skill key disagrees with mapping')
                if name.decode('ascii').lower() != alias.lower():
                    raise ValueError('Exact reverse name differs from requested alias')
                out.update(status='exact_alias_and_cached_info_observed',
                           reverse_name=name.decode('ascii'), cached_prefix=raw.hex(),
                           apply_skill_branch_byte_34=raw[0x34],
                           level_count_f8=struct.unpack_from('<I', raw, 0xf8)[0])
    out['links_stable'] = s.stable()
    if not out['links_stable']:
        out['status'] = 'inconsistent_snapshot'
    return out


def main():
    from probe_running_game import ROOT, Reader, find_game, inspect
    before = inspect()  # Pinned EXE hash and established world-anchor checks.
    game = find_game()
    if not game:
        result = {'status': 'not_running', 'game_function_called': False,
                  'state_entry_verified': False}
    elif before.get('pid') != game[0]:
        raise ValueError('Game process changed during preflight')
    else:
        reader = Reader(*game[:3])
        try:
            result = probe(reader, game[1])
            result.update(pid=game[0], bytes_read=reader.bytes_read)
        finally:
            reader.close()
    result['scope'] = __doc__
    result['observed_at_utc'] = datetime.now(timezone.utc).isoformat()
    path = ROOT / 'research/runtime_observations' / (
        'native_meditation_skill_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **result}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
