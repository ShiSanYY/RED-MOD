"""Freeze the tested payload and evidence before formal repackaging."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sha = lambda b: hashlib.sha256(b).hexdigest()
out = ROOT / 'research/release-0.2.0'
out.mkdir(parents=True, exist_ok=True)
trial = ROOT / 'research/temporary-trial/猫猫-0.2.0-2850-DMM.zip'
validation = json.loads((trial.parent / 'VALIDATION.json').read_text('utf8'))
assert sha(trial.read_bytes()) == validation['zip_sha256']
with zipfile.ZipFile(trial) as z:
    assert z.testzip() is None and z.namelist() == ['MaoMao.asi']
    binary = z.read('MaoMao.asi')
assert sha(binary) == validation['asi_sha256']
assert binary == (ROOT / 'build/equipment-toggle/MaoMao.asi').read_bytes()
log = (ROOT / 'research/equipment-toggle.log').read_bytes()
recent = log.decode('utf8').split('event=temporary_charm_trial_0_2_0_active')[-1]
for item in ['f43ed', 'f43ee', 'f43ef']:
    for event in ['temporary_created_both_stores', 'temporary_removed_both_stores']:
        assert any('event=' + event in line and 'item=' + item + ' ' in line for line in recent.splitlines())
(out / 'equipment-toggle.log').write_bytes(log)
frozen = ROOT / 'build/release-0.2.0'
frozen.mkdir(parents=True, exist_ok=True)
(frozen / 'MaoMao.asi').write_bytes(binary)
shutil.copytree(ROOT / 'src/equipment-toggle', frozen / 'source', dirs_exist_ok=True)
record = {'status': 'user accepted', 'date': '2026-09-15', 'version': '0.2.0',
          'user_statement': '没问题了 封装正式版', 'asi_sha256': sha(binary),
          'tested_zip_sha256': sha(trial.read_bytes()), 'log_sha256': sha(log),
          'confirmed_temporary_ids': ['f43ed', 'f43ee', 'f43ef'],
          'scope': 'F9 existing charm equip/unequip and three temporary creation/equip/unequip/removal cycles',
          'limitations': ['No temporary provenance restoration across restart/load', 'Other characters and all third-party combinations not established'],
          'binary_rebuilt': False, 'game_files_written': False}
(out / 'ACCEPTANCE.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print('Tested payload and three completed temporary cycles frozen; hashes verified.')
