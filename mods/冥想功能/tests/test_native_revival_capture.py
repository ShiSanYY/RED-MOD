"""Reject stale/foreign associations before a one-session revival observation."""
import copy
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from capture_native_revival import COMPONENT_VTABLE, INPUT_KEY, input_state, paired_identity, actual_clips


class Memory:
    def __init__(self):
        self.data = {}
        self.types = {}
        self.bytes_read = 0
        self.counts = {}
        self.replace = None

    def put(self, address, data):
        self.data.update((address + i, b) for i, b in enumerate(data))

    def read(self, address, size):
        if not 0 < size <= 512:
            raise ValueError('Read limit')
        self.bytes_read += size
        self.counts[address] = self.counts.get(address, 0) + 1
        if self.replace:
            self.replace(self, address, self.counts[address])
        return bytes(self.data[address + i] for i in range(size))

    def ptr(self, address):
        return struct.unpack('<Q', self.read(address, 8))[0]

    def rtti(self, address):
        return {'type': self.types[address], 'subobject_offset': 0}


def fixture():
    m = Memory()
    base, anchor, actor, comp = 0x140000000, 0x1230, 0x50000, 0x70000
    for source, target in ((base + anchor, 0x20000), (0x20030, 0x30000),
                           (0x30058, 0x40000), (0x400d8, actor),
                           (actor + 0x68, 0x60000), (0x600b0, comp)):
        m.put(source, struct.pack('<Q', target))
    m.put(comp, bytes(0x180))
    m.put(comp, struct.pack('<QQ', base + COMPONENT_VTABLE, actor))
    m.put(comp + 0x148, struct.pack('<I', INPUT_KEY))
    m.types = {0x40000: '.?AVClientUserActor@pa@@',
               actor: '.?AVClientChildOnlyInGameActor@pa@@',
               comp: '.?AVClientSequencerPlayDataActorComponent@pa@@'}
    return m, base, anchor, actor, comp


class CaptureTests(unittest.TestCase):
    def test_known_input_is_observation_not_proven_entry(self):
        m, base, anchor, _, _ = fixture()
        result = input_state(m, base, anchor, True)
        self.assertTrue(result['matches_resource_input_key'])
        self.assertTrue(result['links_stable'])
        self.assertTrue(result['key_stable'])
        self.assertFalse(result['state_entry_verified'])
        self.assertFalse(result['function_called'])
        self.assertEqual(len(bytes.fromhex(result['component_prefix_180'])), 0x180)

    def test_other_actor_owner_rejected(self):
        m, base, anchor, _, comp = fixture()
        m.put(comp + 8, struct.pack('<Q', 0x90000))
        with self.assertRaisesRegex(ValueError, 'owner'):
            input_state(m, base, anchor)

    def test_other_component_type_rejected(self):
        m, base, anchor, _, comp = fixture()
        m.types[comp] = '.?AVClientSelfSequencerActorComponent@pa@@'
        with self.assertRaisesRegex(ValueError, 'identity'):
            input_state(m, base, anchor)

    def test_changed_published_actor_marks_unstable(self):
        m, base, anchor, _, _ = fixture()
        def replace(mem, address, count):
            if address == 0x400d8 and count == 2:
                mem.put(address, struct.pack('<Q', 0x90000))
        m.replace = replace
        self.assertFalse(input_state(m, base, anchor)['links_stable'])

    def test_transient_key_preserves_both_values(self):
        m, base, anchor, _, comp = fixture()
        def replace(mem, address, count):
            if address == comp + 0x148 and count == 2:
                mem.put(address, bytes(4))
        m.replace = replace
        value = input_state(m, base, anchor)
        self.assertEqual(value['end_input_key'], hex(INPUT_KEY))
        self.assertEqual(value['end_input_key_after'], '0x0')
        self.assertFalse(value['key_stable'])
        self.assertTrue(value['links_stable'])

    def test_pair_requires_same_actor_component_key_and_stable_clock(self):
        m, base, anchor, actor, _ = fixture()
        before = input_state(m, base, anchor)
        clock = {'actor': hex(actor), 'links_stable': True}
        self.assertTrue(paired_identity(before, clock, before))
        for field, value in (('actor', '0x99999'), ('component', '0x99999'),
                             ('end_input_key', '0x0'), ('key_stable', False), ('links_stable', False)):
            changed = copy.deepcopy(before)
            changed[field] = value
            self.assertFalse(paired_identity(before, clock, changed), field)
        self.assertFalse(paired_identity(before, {**clock, 'links_stable': False}, before))

    def test_unverified_resource_name_not_promoted_to_clip(self):
        name = {'text': 'meditation_ing_02', 'length_matches': True, 'hash_matches': False}
        clock = {'channels': [{'channel': 0, 'query_chain': [
            {'embedded_request': {'record_id': 10, 'resource_name': name}}]}]}
        self.assertEqual(actual_clips(clock), [])
        name['hash_matches'] = True
        self.assertEqual(actual_clips(clock)[0]['record_id'], 10)


if __name__ == '__main__':
    unittest.main()
