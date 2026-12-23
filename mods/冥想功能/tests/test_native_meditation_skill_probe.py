"""Synthetic read-only memory: exact identity and bounds, never game calls."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from probe_native_meditation_skill import ALIAS, Snapshot, lookup, probe, name_hash


class Memory:
    def __init__(self):
        self.data = {}

    def put(self, address, raw):
        self.data.update((address + i, x) for i, x in enumerate(raw))

    def pack(self, address, fmt, *values):
        self.put(address, struct.pack(fmt, *values))

    def read(self, address, size):
        if not 0 < size <= 512:
            raise ValueError('Read bound')
        return bytes(self.data[address + i] for i in range(size))

    def rtti(self, address):
        return {'type': '.?AVSkillInfoManager@pa@@', 'subobject_offset': 0}


def fixture():
    m = Memory()
    base, manager = 0x140000000, 0x200000
    m.put(manager, bytes(0x100))
    m.pack(base + 0x6c2a0a0, '<Q', manager)
    m.pack(manager, '<Q', base + 0x5979518)
    m.pack(base + 0x6bb4230, '<QI', 0x300000, 1)
    m.put(0x300000, bytes(0x20))
    m.pack(0x300000, '<QQ', manager, base + 0x1450260)
    h, key, index = name_hash(ALIAS.lower().encode()), 40123, 7
    for off, query, value, bucket, vector, entry in (
        (0x38, h, key, 0x400000, 0x500000, 0x600000),
        (0x68, key, index, 0x410000, 0x510000, 0x610000),
    ):
        m.pack(manager + off, '<II', 1, 1)
        m.pack(manager + off + 0x10, '<QQ', bucket, vector)
        m.put(bucket, bytes(0x100))
        m.pack(bucket, '<IIII', 1, 0, query, 0)
        m.pack(vector, '<Q', entry)
        m.pack(entry, '<IIII', 0, query, value, 0)
    m.pack(manager + 8, '<I', 8)
    m.pack(manager + 0x58, '<Q', 0x700000)
    m.pack(0x700000 + index * 8, '<Q', 0x710000)
    m.put(0x710000, bytes(0x100))
    m.pack(0x710000, '<I', key)
    m.pack(0x710008, '<Q', 0x720000)
    m.pack(0x7100f8, '<I', 1)
    m.pack(0x720000, '<Q', 0x730000)
    m.put(0x730000, ALIAS.encode() + bytes(160 - len(ALIAS)))
    return m, base, manager


class ProbeTests(unittest.TestCase):
    def test_exact_alias_requires_reverse_name_and_stability(self):
        m, base, _ = fixture()
        out = probe(m, base)
        self.assertEqual(out['status'], 'exact_alias_and_cached_info_observed')
        self.assertTrue(out['links_stable'])
        self.assertFalse(out['state_entry_verified'])
        self.assertFalse(out['game_function_called'])

    def test_hash_collision_is_not_a_verified_alias(self):
        m, base, _ = fixture()
        m.put(0x730000, b'OtherSkill\0')
        with self.assertRaisesRegex(ValueError, 'reverse name'):
            probe(m, base)

    def test_uncached_skill_is_not_loaded(self):
        m, base, _ = fixture()
        m.pack(0x700038, '<Q', 0)
        self.assertEqual(probe(m, base)['status'], 'skill_info_not_cached')

    def test_foreign_callback_rejected(self):
        m, base, _ = fixture()
        m.pack(0x300008, '<Q', base + 0x1450270)
        with self.assertRaisesRegex(ValueError, 'registration'):
            probe(m, base)

    def test_oversized_bucket_rejected(self):
        m, _, manager = fixture()
        m.pack(0x400000, '<I', 32)
        with self.assertRaisesRegex(ValueError, 'storage'):
            lookup(Snapshot(m), manager, 0x38, name_hash(ALIAS.lower().encode()))

    def test_wrong_entry_key_rejected(self):
        m, base, _ = fixture()
        m.pack(0x600004, '<I', 1)
        with self.assertRaisesRegex(ValueError, 'identity'):
            probe(m, base)

    def test_out_of_range_cache_index_rejected(self):
        m, base, _ = fixture()
        m.pack(0x610008, '<I', 8)
        with self.assertRaisesRegex(ValueError, 'cache range'):
            probe(m, base)

    def test_changed_links_are_not_success(self):
        m, base, _ = fixture()
        original = m.read
        hits = 0
        def read(address, size):
            nonlocal hits
            value = original(address, size)
            if address == base + 0x6c2a0a0:
                hits += 1
                if hits > 1:
                    return struct.pack('<Q', 0x999999)
            return value
        m.read = read
        self.assertEqual(probe(m, base)['status'], 'inconsistent_snapshot')


if __name__ == '__main__':
    unittest.main()
