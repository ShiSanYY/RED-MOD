"""Seal only a tested 1.3.4 build; no game deployment."""
from pathlib import Path
import json, hashlib, zipfile, shutil
r=Path(__file__).resolve().parents[1]
b=r/'build/release-1.3.4'
record=json.loads((b/'BUILD.json').read_text())
if (b/'DELIVERED.json').exists():raise RuntimeError('Already sealed')
asi=(b/'CrimsonMeditation.asi').read_bytes()
if hashlib.sha256(asi).hexdigest()!=record['asi_sha256']:raise RuntimeError('Untested ASI')
ini=(r/'CrimsonMeditation.ini').read_text(encoding='utf8').replace('1.2.1 candidate','1.3.4').replace('EnableLantern=1\n','').replace('environment animation clocks 4x.','wind/water 4x; shared scene clock remains 1x while campfire exists.')
(b/'CrimsonMeditation.ini').write_text(ini,encoding='utf8')
contents={'CrimsonMeditation.asi':asi,'CrimsonMeditation.ini':ini.encode('utf8'),'README.txt':(r/'docs/冥想1.3.4安装与验证.md').read_bytes(),'THIRD_PARTY_NOTICES.txt':(r/'THIRD_PARTY_NOTICES.txt').read_bytes()}
target=r/'dist/CrimsonMeditation-1.3.4-DMM.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for name,data in contents.items():z.writestr(name,data)
with zipfile.ZipFile(target) as z:
    if z.testzip() or z.namelist()!=list(contents):raise RuntimeError('Bad archive')
    for name,data in contents.items():
        if z.read(name)!=data:raise RuntimeError('Archive mismatch')
sha=hashlib.sha256(target.read_bytes()).hexdigest()
target.with_suffix('.zip.sha256').write_text(f'{sha}  {target.name}\n',encoding='utf8')
record.update(package=str(target),sha256=sha,package_verified=True,game_integration_verified=False)
record['source_sha256']={str(p.relative_to(r/'src/release-1.3.4')):hashlib.sha256(p.read_bytes()).hexdigest() for p in (r/'src/release-1.3.4').rglob('*') if p.is_file()}
shutil.copytree(r/'src/release-1.3.4',b/'source')
for p in [Path(__file__),r/'tools/build_release_134.py',r/'tools/test_release_campfire_wiring.py']:shutil.copyfile(p,b/'source'/p.name)
(b/'DELIVERED.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print('Sealed SHA256',sha)
