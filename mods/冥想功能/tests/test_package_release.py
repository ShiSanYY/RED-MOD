"""Release packaging guards checked against the actual built ASI and old DLL."""
import configparser
import importlib.util
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('package_dmm',ROOT/'tools/package_dmm.py')
package=importlib.util.module_from_spec(spec);spec.loader.exec_module(package)
class PackagingTests(unittest.TestCase):
    def test_real_release(self):
        package.validate_plugin((ROOT/'build/release-1.2.0-rc4/CrimsonMeditation.asi').read_bytes())
        package.validate_config((ROOT/'CrimsonMeditation.ini').read_bytes())
    def test_cancelled_backshield_absent(self):
        data=(ROOT/'build/release-1.2.0-rc4/CrimsonMeditation.asi').read_bytes()
        self.assertNotIn(b'CrimsonBackShieldStatus',data)
        self.assertNotIn(b'backshield_hidden',data)
        self.assertNotIn('EnableBackShield'.encode('utf-16-le'),data)
        self.assertIn(b'equipment_restored',data)
        self.assertNotIn(b'owned_dance_skip_prompt_hidden',data)
        self.assertNotIn(b'unsupported_skip_ui_code',data)
        config=(ROOT/'CrimsonMeditation.ini').read_bytes()
        with self.assertRaises(ValueError):package.validate_config(config.replace(b'Enabled=1',b'Enabled=1\nEnableBackShield=1'))
    def test_research_dll_not_renamed_release(self):
        old=ROOT/'build/sequence-equipment-v8/SequenceFullTrial.dll'
        if not old.is_file():old=ROOT/'verification/v8/SequenceFullTrial.dll'
        with self.assertRaises(ValueError):package.validate_plugin(old.read_bytes())
    def test_exe_rejected(self):
        with self.assertRaises(ValueError):package.validate_plugin((ROOT/'build/release-1.2.0-rc4/release_load_host.exe').read_bytes())
    def test_config_does_not_claim_unwired_keys(self):
        with self.assertRaises(ValueError):package.validate_config((ROOT/'config.ini').read_bytes())
        with self.assertRaises(ValueError):package.validate_config((ROOT/'CrimsonMeditation.ini').read_bytes().replace(b'Enabled=1',b'Enabled=9'))
    def test_outside_project_and_version_rejected(self):
        with self.assertRaises(ValueError):package.inside(ROOT.parent/'bad.asi')
        with self.assertRaises(ValueError):package.build('unused','unused','../bad',ROOT/'dist')
if __name__=='__main__':unittest.main()
