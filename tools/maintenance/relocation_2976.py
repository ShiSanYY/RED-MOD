"""Read-only 2944 native-code pattern scan for 2976 migration research."""

from pathlib import Path

import audit_2944 as audit


audit.OLD = audit.ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
audit.NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
audit.OUT = audit.ROOT / 'research/update-2976/relocation'


if __name__ == '__main__':
    assert audit.sha(audit.OLD.read_bytes()) == '6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
    assert audit.sha(audit.NEW.read_bytes()) == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
    audit.OUT.mkdir(parents=True, exist_ok=True)
    audit.main()
