"""Regression for literal byte signatures and full-width item identity evidence."""
import json
from pathlib import Path
import struct
import unittest

from verify_inventory_signatures import compile_signature


class InventoryResearchTests(unittest.TestCase):
    def test_regex_metacharacters_are_literal_bytes(self):
        pattern = compile_signature("48 89 5C 24 ? 2E 2A 5B 5D")
        self.assertIsNotNone(pattern.fullmatch(bytes.fromhex("48 89 5C 24 0A 2E 2A 5B 5D")))
        self.assertIsNone(pattern.fullmatch(bytes.fromhex("48 89 5C 25 0A 2E 2A 5B 5D")))

    def test_zero_is_not_a_wildcard(self):
        pattern = compile_signature("D8 00 00 00")
        self.assertIsNotNone(pattern.fullmatch(bytes.fromhex("D8 00 00 00")))
        self.assertIsNone(pattern.fullmatch(bytes.fromhex("D8 01 00 00")))

    def test_recorded_charm_identity_is_64_bit(self):
        record = json.loads((Path(__file__).resolve().parents[1] /
                            "research/runtime-samples/charm-inventory.json").read_text(encoding="utf-8"))
        for item in record["matches"]:
            raw = bytes.fromhex(item["raw"])
            self.assertEqual(struct.unpack_from("<Q", raw)[0], int(item["instance"], 16))
            self.assertEqual(struct.unpack_from("<H", raw, 8)[0], 6221)
            self.assertEqual(struct.unpack_from("<Q", raw, 0x10)[0], item["quantity"])


if __name__ == "__main__":
    unittest.main()
