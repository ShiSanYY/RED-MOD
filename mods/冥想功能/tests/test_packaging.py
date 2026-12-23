import io
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from package_dmm import build,validate_plugin,validate_config


def synthetic_pe(dll=True):
    """Non-runnable PE fixture for package format tests; never distributed."""
    data=bytearray(1024);data[:2]=b'MZ';struct.pack_into('<I',data,0x3c,0x80)
    data[0x80:0x84]=b'PE\0\0'
    struct.pack_into('<HHIIIHH',data,0x84,0x8664,1,0,0,0,240,0x22|(0x2000 if dll else 0))
    struct.pack_into('<H',data,0x98,0x20b)
    struct.pack_into('<Q',data,0x98+24,0x180000000)
    struct.pack_into('<II',data,0x98+32,4096,512)
    struct.pack_into('<II',data,0x98+56,8192,512)
    section=0x98+240;data[section:section+8]=b'.text\0\0\0'
    struct.pack_into('<IIII',data,section+8,1,4096,512,512)
    struct.pack_into('<I',data,section+36,0x60000020)
    return bytes(data)


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='package-test-',dir=ROOT/'build')
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name);self.asi=self.folder/'format-test-only.asi'
        self.asi.write_bytes(synthetic_pe())
        self.config=self.folder/'config.ini';self.config.write_bytes((ROOT/'config.ini').read_bytes())

    def test_minimal_zip_contents_and_config_namespace(self):
        path=build(self.asi,self.config,'0.0.0-format-test',self.folder/'out')
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(archive.namelist(),['CrimsonMeditation.asi','CrimsonMeditation.ini'])
            self.assertEqual(archive.read('CrimsonMeditation.asi'),self.asi.read_bytes())
            self.assertEqual(archive.read('CrimsonMeditation.ini'),self.config.read_bytes())
        self.assertTrue(path.with_suffix('.zip.sha256').is_file())

    def test_test_exe_is_not_a_plugin(self):
        with self.assertRaises(ValueError):validate_plugin(synthetic_pe(False))
        with self.assertRaises(ValueError):validate_plugin(b'not a plugin')

    def test_invalid_keys_or_version_cannot_package(self):
        with self.assertRaises(ValueError):build(self.asi,self.config,'../escape',self.folder)
        self.config.write_text('[Keys]\nToggleMeditation=F7\nAccelerate=F7\n')
        with self.assertRaises(ValueError):build(self.asi,self.config,'0.0.0-test',self.folder)

    def test_no_output_outside_mod_or_version_overwrite(self):
        with self.assertRaises(ValueError):build(self.asi,self.config,'0.0.0-test',ROOT.parent/'outside')
        build(self.asi,self.config,'0.0.0-test',self.folder)
        with self.assertRaises(FileExistsError):build(self.asi,self.config,'0.0.0-test',self.folder)

    def test_direction_bindings_and_legacy_entry_alias(self):
        validate_config(b'[Keys]\nToggleMeditation=F7\nAccelerate=Space\n')
        prefix=b'[Keys]\nEnterMeditation=F7\nAccelerate=Space\n'
        validate_config(prefix+b'ExitDirections=I,J,K,L\n')
        for value in (b'',b'W,',b'W,,A',b'W,W',b'Space',b'F7'):
            with self.subTest(value=value),self.assertRaises(ValueError):
                validate_config(prefix+b'ExitDirections='+value)
        with self.assertRaises(ValueError):validate_config(prefix+b'ToggleMeditation=F8\n')


if __name__=='__main__':unittest.main(verbosity=2)
