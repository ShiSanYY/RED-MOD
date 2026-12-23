"""Offline regression checks for closed game evidence; never opens a process."""
import copy
import json
import struct
import unittest
from probe_running_game import ROOT
from probe_dance_transform import decode
from summarize_sequence_request import bind_matches


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        path = ROOT/'build/sequence-observer-bindings/capture-1788804641503048600.association.json'
        self.capture=json.loads(path.read_text())['requests'][0]

    def test_real_binding_matches(self):
        result=bind_matches(self.capture['observed_request'],self.capture['matching_stages'])
        self.assertTrue(result['all_matched'])
        self.assertEqual(result['entries'][0]['slot'],'0x20000001')

    def test_stale_actor_or_foreign_slot_rejected(self):
        for offset in (0,4,8):
            event=copy.deepcopy(self.capture['observed_request'])
            raw=bytearray.fromhex(event['binding_records']);raw[offset]^=2
            event['binding_records']=raw.hex()
            self.assertFalse(bind_matches(event,self.capture['matching_stages'])['all_matched'])

    def test_missing_truncated_and_padding(self):
        event=copy.deepcopy(self.capture['observed_request'])
        event['bindings_read']=False
        self.assertFalse(bind_matches(event,self.capture['matching_stages'])['all_matched'])
        event['bindings_read']=True
        raw=bytearray.fromhex(event['binding_records']);raw[11]^=255
        event['binding_records']=raw.hex()
        self.assertTrue(bind_matches(event,self.capture['matching_stages'])['all_matched'])
        event['binding_records']=raw[:-1].hex()
        with self.assertRaises(ValueError):bind_matches(event,self.capture['matching_stages'])

    def test_actual_transform_negative_cells(self):
        saved=json.loads((ROOT/'research/runtime_observations/dance_transform_20260907T182213316961Z.json').read_text())
        result=decode(bytes.fromhex(saved['raw']),1000.)
        for got,expected in zip(result['position'],saved['position']):
            self.assertAlmostEqual(got,expected,delta=.001)
        self.assertAlmostEqual(result['angle'],saved['angle'])
        self.assertEqual(result['cells'],[-10,-3])

    def test_transform_parent_and_nan_rejected(self):
        raw=bytearray(0x78)
        struct.pack_into('<3f4f',raw,0x38,1,1,1,0,0,0,1)
        struct.pack_into('<4f',raw,0xc,0,0,0,1)
        self.assertEqual(decode(raw,1000.)['position'],[0.,0.,0.])
        struct.pack_into('<f',raw,0x38+0x1c,1.)
        with self.assertRaises(ValueError):decode(raw,1000.)
        struct.pack_into('<f',raw,0x38+0x1c,0.)
        struct.pack_into('<f',raw,0x1c,float('nan'))
        with self.assertRaises(ValueError):decode(raw,1000.)


if __name__=='__main__':unittest.main()
