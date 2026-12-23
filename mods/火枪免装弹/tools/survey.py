"""Read-only catalog and executable evidence. No runtime or patch operations."""
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import pefile

ROOT = Path(__file__).resolve().parents[1]
PRIOR = ROOT.parent / '冥想功能/research'
GAME = Path(r'E:\Steam\steamapps\common\Crimson Desert')

def main():
    out = ROOT / 'research'
    out.mkdir(exist_ok=True)
    source = GAME / 'bin64/CrimsonDesert.exe'
    target = out / 'binary_copy/CrimsonDesert.exe'
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(source, target)
    data = target.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Source changed during copy')
    pe = pefile.PE(data=data, fast_load=True)
    terms = re.compile(rb'musket|shotgun|rifle|reload|ammunition|bulletcount|loadedammo', re.I)
    strings = [{'offset':hex(m.start()), 'rva':hex(pe.get_rva_from_offset(m.start())), 'text':m.group().decode('ascii')}
               for m in re.finditer(rb'[\x20-\x7e]{5,512}', data) if terms.search(m.group())]
    (out / 'executable_strings.json').write_text(json.dumps({'source':str(source),'sha256':digest,'strings':strings},indent=2),encoding='utf-8')
    with (PRIOR / 'asset_catalog.csv').open(encoding='utf-8-sig',newline='') as f:
        rows = [r for r in csv.DictReader(f) if re.search(r'musket|shotgun|rifle|reload',r['path'],re.I)
                and r['path'].startswith(('actionchart/','character/motion/','animation/','script/','gameplay/'))]
    (out / 'catalog_candidates.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    print('EXE SHA256',digest,'strings',len(strings),'catalog candidates',len(rows))
    for item in strings:
        if re.search(r'EventData|ConditionData|Reload|BulletCount|Ammunition',item['text']):
            print(item['rva'],item['text'])
    for row in rows:
        if row['path'].endswith('.paac') or ('1_pc/' in row['path'] and 'reload' in row['path']):
            print(row['path'])

if __name__ == '__main__':
    main()
