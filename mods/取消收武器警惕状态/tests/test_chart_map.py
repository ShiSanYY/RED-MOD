"""Reject corrupted evidence before it can be used to select a patch location."""
import copy
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tools'))
from verify_chart_map import verify


class MappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = json.loads((ROOT / 'research/runtime_observations/chart_map_20260908T143139860903Z.json').read_text())
        cls.lower = cls.mapping['charts'][1]
        cls.data = (ROOT / 'research/extracted/0010/actionchart/bin__/loweraction/1_pc/1_phm/basic_lower.paac').read_bytes()

    def test_full_live_mapping_and_unique_file_offsets(self):
        total = 0
        for chart in self.mapping['charts']:
            data = (ROOT / 'research/extracted/0010/actionchart/bin__' / (chart['chart'] + '.paac')).read_bytes()
            result = verify(chart, data)
            total += result['count']
        self.assertEqual(total, 945)

    def test_changed_source_rejected(self):
        data = bytearray(self.data)
        data[100] ^= 1
        with self.assertRaisesRegex(ValueError, 'hash'):
            verify(self.lower, data)

    def test_config_pointer_shift_rejected(self):
        chart = copy.deepcopy(self.lower)
        raw = bytearray.fromhex(chart['entries'][3]['state_bytes'])
        struct.pack_into('<Q', raw, 0x38, struct.unpack_from('<Q', raw, 0x38)[0] + 1)
        chart['entries'][3]['state_bytes'] = raw.hex()
        with self.assertRaises(ValueError):
            verify(chart, self.data)

    def test_graph_pointer_shift_rejected(self):
        chart = copy.deepcopy(self.lower)
        child = chart['entries'][3]['children']['0x18']
        child['address'] = hex(int(child['address'], 16) + 1)
        with self.assertRaisesRegex(ValueError, 'Graph identity'):
            verify(chart, self.data)

    def test_missing_entry_rejected(self):
        chart = copy.deepcopy(self.lower)
        chart['entries'].pop()
        with self.assertRaisesRegex(ValueError, 'counts'):
            verify(chart, self.data)


if __name__ == '__main__':
    unittest.main()
