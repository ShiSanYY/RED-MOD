"""Pin the distinction between input-action text and numeric skill fields."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from inspect_revival_input_event import decode, prefix, schemas


class EventTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (ROOT / 'research/extracted/0014/sequencer/binary__/stageseq/contents/revivepoint/cd_seq_meditation_revivepoint_00.paseqc').read_bytes()
        cls.types, _ = schemas(cls.data)

    def test_resource_distinguishes_input_from_revive_buff(self):
        out = decode(self.data)
        self.assertEqual(len(out['event_prefixes']), 4)
        inputs = [x for x in out['event_prefixes'] if '_endInputAction' in x['fields']]
        self.assertEqual(len(inputs), 1)
        event = inputs[0]
        self.assertEqual(event['type'], 'GameData_TimelineEvent_Control_Input')
        self.assertEqual(event['fields']['_endInputAction']['value'], 'SIT_MEDIATION_REVIVE')
        self.assertNotIn('_skillKey', event['fields'])
        skills = [x for x in out['event_prefixes'] if '_skillKey' in x['fields']]
        self.assertEqual([x['fields']['_skillKey']['value'] for x in skills], [65499, 65499])

    def test_wrong_payload_offset_rejected(self):
        b = bytearray(self.data)
        struct.pack_into('<I', b, 0x13ca, 0x13cf)
        with self.assertRaisesRegex(ValueError, 'offset'):
            prefix(b, 0x13bb, self.types)

    def test_wrong_type_not_misidentified_as_skill(self):
        b = bytearray(self.data)
        struct.pack_into('<H', b, 0x13bf, 8)
        with self.assertRaises(ValueError):
            prefix(b, 0x13bb, self.types)

    def test_invalid_vector_rejected(self):
        b = bytearray(self.data)
        struct.pack_into('<I', b, 0x13d7, 17)
        with self.assertRaisesRegex(ValueError, 'targets'):
            prefix(b, 0x13bb, self.types)

    def test_oversized_string_rejected(self):
        b = bytearray(self.data)
        struct.pack_into('<I', b, 0x13e3, 0x10000)
        with self.assertRaisesRegex(ValueError, 'String'):
            prefix(b, 0x13bb, self.types)

    def test_truncated_string_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Truncated'):
            prefix(self.data[:0x13f0], 0x13bb, self.types)


if __name__ == '__main__':
    unittest.main()
