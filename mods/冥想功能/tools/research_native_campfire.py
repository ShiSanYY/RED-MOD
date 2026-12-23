"""Read original EXE and preserved assets; output only inside this Mod."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/campfire-update'
SOURCE = ROOT.parent / '体术与勇气动作'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assets = json.loads((SOURCE / 'research/campfire/assets.json').read_text(encoding='utf8'))
    selected = []
    for row in assets:
        if not any(s in row['path'] for s in ('gimmick_craft_cook_campfire_05.', 'gimmick_craft_cook_campfire_04.')):
            continue
        data = (SOURCE / row['output']).read_bytes()
        if hashlib.sha256(data).hexdigest() != row['decoded_sha256']:
            raise ValueError('Preserved asset hash mismatch')
        target = OUT / 'assets' / Path(row['path'])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        selected.append({**row, 'project_copy': str(target.relative_to(ROOT))})
    exe = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
    digest = hashlib.sha256(exe).hexdigest()
    if digest != 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':
        raise ValueError('Expected pinned 2850 executable')
    # Names are research leads, never callable address/signature evidence.
    names = []
    for match in re.finditer(rb'[\x20-\x7e]{8,240}\x00', exe):
        value = match.group()[:-1].decode('ascii')
        if re.search(r'(?:spawn|create|destroy|remove).*(?:gimmick|prefab)|(?:gimmick|prefab).*(?:spawn|create|destroy|remove)|campfire', value, re.I):
            names.append({'file_offset': hex(match.start()), 'text': value})
    report = {'exe_sha256': digest, 'assets': selected, 'native_name_leads': names,
              'native_spawn_verified': False, 'native_destroy_verified': False,
              'initial_lit_verified': False, 'nonpersistent_verified': False}
    (OUT / 'resource-evidence.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({'assets': [r['path'] for r in selected], 'name_leads': names}, ensure_ascii=False))


if __name__ == '__main__':
    main()
