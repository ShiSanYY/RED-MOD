"""A stale code image must never pass the independent-entry preflight."""
from pathlib import Path
import struct
import sys
import unittest

import pefile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from probe_native_input_entry import check_code, inspect_live, WINDOWS, ENTRY_RVA, BODY_RVA
from test_native_revival_capture import fixture


class EntryCodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pe = pefile.PE(str(ROOT/'research/binary_copy/CrimsonDesert.exe'), fast_load=True)

    def reader(self, base=0, corrupt=None):
        def read(address, size):
            rva = address-base
            raw = bytearray(self.pe.get_data(rva, size))
            if corrupt is not None and rva <= corrupt < rva+size:
                raw[corrupt-rva] ^= 1
            return bytes(raw)
        return read

    def test_pinned_route_and_relocated_image(self):
        expected = check_code(self.reader(), 0)
        self.assertEqual(len(expected), 5)
        self.assertEqual(check_code(self.reader(0x7ff600000000), 0x7ff600000000), expected)

    def test_entry_opcode_and_destination_changes_rejected(self):
        for at in (ENTRY_RVA, ENTRY_RVA+1, ENTRY_RVA+4):
            with self.subTest(at=hex(at)), self.assertRaises(ValueError):
                check_code(self.reader(corrupt=at), 0)

    def test_nonzero_target_branch_cannot_be_silently_changed(self):
        for at in range(0xda883ef, 0xda883f3):
            with self.subTest(at=hex(at)), self.assertRaises(ValueError):
                check_code(self.reader(corrupt=at), 0)

    def test_foreign_field_or_wrong_event_parameter_rejected(self):
        for at in (BODY_RVA+0x13, 0xda88478, 0x1eab23b, 0x1eab52f, 0x1eab532):
            with self.subTest(at=hex(at)), self.assertRaises(ValueError):
                check_code(self.reader(corrupt=at), 0)


class LiveAssociationTests(unittest.TestCase):
    def setUp(self):
        self.mem, self.base, self.anchor, self.actor, self.comp = fixture()
        original = pefile.PE(str(ROOT/'research/binary_copy/CrimsonDesert.exe'), fast_load=True)
        self.table_rva = 0x2000000
        overrides = {self.table_rva+slot: struct.pack('<Q', original.OPTIONAL_HEADER.ImageBase+ENTRY_RVA)
                     for slot in (0x3c8, 0x400)}
        class Image:
            OPTIONAL_HEADER = original.OPTIONAL_HEADER
            sections = original.sections
            def get_data(inner, rva, size):
                return overrides[rva] if rva in overrides else original.get_data(rva, size)
        self.pe = Image()
        self.game = (123, self.base, original.OPTIONAL_HEADER.SizeOfImage, 'unused')
        self.mem.put(self.comp+0x148, bytes(4))
        self.mem.put(self.actor, struct.pack('<Q', self.base+self.table_rva))
        for slot in (0x3c8, 0x400):
            self.mem.put(self.base+self.table_rva+slot, struct.pack('<Q', self.base+ENTRY_RVA))
        for rva, size in (*WINDOWS, (ENTRY_RVA, 32)):
            self.mem.put(self.base+rva, original.get_data(rva, size))

    def observe(self):
        return inspect_live(self.mem, self.game, self.anchor, self.pe)

    def test_stable_empty_input_reports_observation_only(self):
        value = self.observe()
        self.assertTrue(value['association_stable'])
        self.assertTrue(value['pending_input_empty'])
        self.assertFalse(value['atomic_snapshot'])
        self.assertLess(value['bytes_read'], 4096)

    def test_existing_input_is_reported_and_never_cleared(self):
        self.mem.put(self.comp+0x148, struct.pack('<I', 0x1234))
        self.assertFalse(self.observe()['pending_input_empty'])
        self.assertEqual(self.mem.read(self.comp+0x148, 4), struct.pack('<I', 0x1234))

    def test_actor_replaced_between_observations_rejected(self):
        def replace(mem, address, count):
            if address == 0x400d8 and count == 3:
                mem.put(self.comp+8, struct.pack('<Q', 0x99999))
        self.mem.replace = replace
        with self.assertRaisesRegex(ValueError, 'owner'):
            self.observe()

    def test_pending_input_changes_between_observations_rejected(self):
        def replace(mem, address, count):
            if address == self.comp+0x148 and count == 3:
                mem.put(address, struct.pack('<I', 0x1234))
        self.mem.replace = replace
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.observe()

    def test_other_module_method_or_modified_code_rejected(self):
        address = self.base+self.table_rva+0x3c8
        self.mem.put(address, struct.pack('<Q', self.base+ENTRY_RVA+1))
        with self.assertRaisesRegex(ValueError, 'virtual method'):
            self.observe()
        self.mem.put(address, struct.pack('<Q', self.base+ENTRY_RVA))
        self.mem.put(self.base+BODY_RVA, b'\xcc')
        with self.assertRaisesRegex(ValueError, 'differs'):
            self.observe()


if __name__ == '__main__':
    unittest.main()
