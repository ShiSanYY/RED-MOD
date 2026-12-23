"""Prepare this diagnostic build's sealed-package wrapper and unchanged resources."""
from pathlib import Path
import hashlib,json,shutil,zipfile
MOD=Path(__file__).resolve().parents[1]
OUT=MOD/'build/0.2.5'
assert not (OUT/'SEALED.json').exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
shutil.copytree(MOD/'build/0.2.4/Resources',OUT/'Resources',dirs_exist_ok=True)
manifest_path=OUT/'Resources/manifest.json'
manifest=json.loads(manifest_path.read_text('utf8'));manifest['version']='0.2.5'
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
for row in manifest['files']:
    path=OUT/'Resources/files'/row['path']
    assert sha(path)==row['sha256']==sha(MOD/'build/0.2.4/Resources/files'/row['path'])
paths={r['path'].lower() for r in manifest['files']};collisions=[]
for archive in (MOD.parents[1]/'mods').glob('*/dist/*.zip'):
    with zipfile.ZipFile(archive) as z:
        collisions.extend((str(archive),n) for n in z.namelist() if 'files/' in n and n.split('files/',1)[-1].lower() in paths)
assert not collisions
research=MOD/'research/diagnostic-0.2.5';research.mkdir(exist_ok=True)
(research/'RESOURCE-PATCH.json').write_text(json.dumps({'restored_from':'build/0.2.4/Resources','files':manifest['files'],
    'byte_identical':True,'current_release_collisions':collisions,'flash_fixed':False},ensure_ascii=False,indent=2),encoding='utf8')
text=(MOD/'tools/package_024.py').read_text('utf8').replace('0.2.4','0.2.5').replace('bone-follow-0.2.5','diagnostic-0.2.5')
text=text.replace("replace('MaShangWuQiAnFang 0.2.3','MaShangWuQiAnFang 0.2.5')","replace('MaShangWuQiAnFang 0.2.4','MaShangWuQiAnFang 0.2.5')")
text=text.replace('PID23680 0.2.3 audit and Python bone matrix samples; new C++ bone-reader live check unavailable because game no longer running. Offline native wrapper and old flat/obstacle replay passed. Modified-animation flash unresolved.',
    'No current game process; historical PID2648 failure and PID23680 live audit only. Four hook sites have static checks and isolated callback tests; actual event timing, bone following and game combination pending. Modified-animation flash unresolved.')
(MOD/'tools/package_025.py').write_text(text,encoding='utf8')
p=MOD/'tools/package.py';p.write_text(p.read_text('utf8').replace('package_024','package_025'),encoding='utf8')
print('PASS four unchanged resources; manifest version; collision check; 0.2.5 wrapper prepared')
