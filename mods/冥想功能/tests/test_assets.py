"""Reader regressions plus reproducibility checks for actual extracted assets."""
from pathlib import Path
import csv
import hashlib
import json
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from pamt_readonly import parse_pamt


def fixture(cyclic=False):
    # Full folder tree: character/motion. Full 16-bit archive ID: 300.
    root = struct.pack('<IB',0xffffffff,9) + b'character'
    child = struct.pack('<IB',len(root) if cyclic else 0,7) + b'/motion'
    folders = root + child
    files = struct.pack('<IB',0xffffffff,8) + b'pose.paa'
    return (struct.pack('<III',0,1,0x610e0232) + struct.pack('<III',300,0,1000)
            + struct.pack('<I',len(folders)) + folders + struct.pack('<I',len(files)) + files
            + struct.pack('<I',1) + struct.pack('<IIII',0,len(root),0,1)
            + struct.pack('<I',1) + struct.pack('<IIIIHH',0,16,10,20,300,2))


class ReaderTests(unittest.TestCase):
    def setUp(self):
        (ROOT/'build').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT/'build')
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'0.pamt'

    def test_full_directory_tree_and_archive_id(self):
        self.path.write_bytes(fixture())
        row, = parse_pamt(self.path,Path(self.temp.name))
        self.assertEqual(row.path,'character/motion/pose.paa')
        self.assertEqual(Path(row.paz_file).name,'300.paz')
        self.assertEqual(row.flags,0x20000|300)

    def test_corrupt_and_cyclic_data_rejected(self):
        for data in [fixture()[:-1],fixture()+b'x',fixture(True)]:
            self.path.write_bytes(data)
            with self.assertRaises(ValueError): list(parse_pamt(self.path,Path(self.temp.name)))


class EvidenceTests(unittest.TestCase):
    def test_sword_camera_motion_references_are_extracted(self):
        mappings=json.loads((ROOT/'research/sword_dance_mapping.json').read_text(encoding='utf-8'))
        manifest=json.loads((ROOT/'research/extraction_manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(mappings),5)
        for mapping in mappings:
            self.assertEqual(len(mapping['animation_references']),1)
            for reference in mapping['animation_references']:
                self.assertIn('0009/'+reference['animation'],manifest)

    def test_executable_source_and_copy_match_fingerprint(self):
        info=json.loads((ROOT/'research/executable_inspection.json').read_text(encoding='utf-8'))
        for path in [Path(info['source']),ROOT/'research/binary_copy/CrimsonDesert.exe']:
            digest=hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b''): digest.update(chunk)
            self.assertEqual(digest.hexdigest(),info['sha256'])

    def test_catalog_matches_all_index_counts(self):
        summary=json.loads((ROOT/'research/catalog_summary.json').read_text(encoding='utf-8'))
        with (ROOT/'research/asset_catalog.csv').open(encoding='utf-8-sig',newline='') as f:
            counts={}
            for row in csv.DictReader(f):
                self.assertTrue(all(row[k] for k in ['group','index','path','paz_file','offset']))
                counts[row['group']]=counts.get(row['group'],0)+1
        self.assertEqual(sum(counts.values()),sum(x['entries'] for x in summary))
        for item in summary:
            self.assertEqual(item['invalid_entries'],0)
            group=Path(item['source']).parent.name
            self.assertEqual(counts[group],item['entries'])

    def test_index_sources_unchanged_since_copy(self):
        summary=json.loads((ROOT/'research/catalog_summary.json').read_text(encoding='utf-8'))
        for item in summary:
            source=Path(item['source'])
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),item['sha256'])
            copy=ROOT/'research/index_copies'/source.parent.name/source.name
            self.assertEqual(hashlib.sha256(copy.read_bytes()).hexdigest(),item['sha256'])

    def test_extracted_hashes_and_original_slices(self):
        manifest=json.loads((ROOT/'research/extraction_manifest.json').read_text(encoding='utf-8'))
        self.assertGreater(len(manifest),0)
        for entry in manifest.values():
            decoded=(ROOT/entry['output']).read_bytes()
            self.assertEqual(len(decoded),int(entry['orig_size']))
            self.assertEqual(hashlib.sha256(decoded).hexdigest(),entry['decoded_sha256'])
            with Path(entry['paz_file']).open('rb') as source:
                source.seek(int(entry['offset'])); data=source.read(int(entry['comp_size']))
            self.assertEqual(hashlib.sha256(data).hexdigest(),entry['stored_sha256'])
            self.assertEqual((ROOT/entry['raw_copy']).read_bytes(),data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
