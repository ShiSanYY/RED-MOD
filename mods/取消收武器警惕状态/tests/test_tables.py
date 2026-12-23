"""Validate table framing against real resources and malformed input."""
import hashlib
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from inspect_tables import discover, string_at


class TablesTest(unittest.TestCase):
    def test_actual_lower_tables(self):
        p = ROOT / 'research/extracted/0010/actionchart/bin__/loweraction/1_pc/1_phm/basic_lower.paac'
        data = p.read_bytes()
        tables = {t['offset']: t for t in discover(data)}
        labels, animations = tables[0x3f716], tables[0x3ff42]
        self.assertEqual(labels['count'], 76)
        self.assertEqual(labels['end'], animations['offset'])
        self.assertEqual(animations['count'], 374)
        self.assertTrue(all(e['text'].endswith('.paa') for e in animations['entries']))
        self.assertEqual(animations['end'], 0x4606d)

    def test_fresh_extraction_matches_prior_evidence(self):
        evidence = json.loads((ROOT / 'research/alert_evidence.json').read_text(encoding='utf-8'))
        prior = next(e for e in evidence if Path(e['copy']).name == 'basic_lower.paac')
        current = (ROOT / prior['copy']).read_bytes()
        self.assertEqual(hashlib.sha256(current).hexdigest(), prior['sha256'])

    def test_input_key_independent(self):
        data = struct.pack('<H', 2) + b'\x04one\0\x04two\0'
        tables = discover(data)
        self.assertEqual(len(tables), 1)
        self.assertEqual([e['text'] for e in tables[0]['entries']], ['one', 'two'])

    def test_truncated_counted_table_rejected(self):
        data = struct.pack('<H', 3) + b'\x04one\0\x04two\0'
        self.assertEqual(discover(data), [])

    def test_invalid_string_framing(self):
        for data in (b'\x05abc', b'\x04abcd', b'\x04a\0b\0', b'\x04a\xffb\0'):
            self.assertIsNone(string_at(data, 0))


if __name__ == '__main__':
    unittest.main()
