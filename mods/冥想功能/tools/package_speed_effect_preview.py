"""Package a locally checked preview in build, never deploy or replace the release."""
from pathlib import Path
import json,hashlib,zipfile
r=Path(__file__).resolve().parents[1]; b=r/'build/speed-effects-2850'
record=json.loads((b/'BUILD.json').read_text(encoding='utf8'))
asi=(b/'CrimsonMeditation.asi').read_bytes()
assert len(record['passed_suites'])==25 and record['wrong_host_hash']=='passed'
assert hashlib.sha256(asi).hexdigest()==record['asi_sha256']
ini=(r/'CrimsonMeditation.ini').read_text(encoding='utf8').replace('1.2.1 candidate','speed-effects preview').replace('EnableLantern=1\n','').replace('nearby NPCs 8x, environment animation clocks 4x.','nearby NPCs 15x, environment animation clocks 8x; native fire simulation unchanged.')
contents={'CrimsonMeditation.asi':asi,'CrimsonMeditation.ini':ini.encode('utf8'),
 'README.txt':(r/'docs/冥想速度与飘叶测试版.md').read_bytes(),
 'THIRD_PARTY_NOTICES.txt':(r/'THIRD_PARTY_NOTICES.txt').read_bytes()}
target=b/'CrimsonMeditation-speed-effects-preview-DMM.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for name,data in contents.items():z.writestr(name,data)
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None and z.namelist()==list(contents)
    for name,data in contents.items():assert z.read(name)==data
sha=hashlib.sha256(target.read_bytes()).hexdigest()
target.with_suffix('.zip.sha256').write_text(f'{sha}  {target.name}\n',encoding='utf8')
record.update(package=str(target),sha256=sha,package_verified=True,game_verified=False,deployed=False,
 source_sha256={str(p.relative_to(r/'src/speed-effects-2850')):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (r/'src/speed-effects-2850').rglob('*') if p.is_file()})
(b/'PREVIEW.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(json.dumps({'package':str(target),'sha256':sha,'verified':True,'game_verified':False}))
