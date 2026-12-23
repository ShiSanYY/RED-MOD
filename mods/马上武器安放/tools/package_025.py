"""Seal the local 0.2.5 test build through the project packager; never deploy."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile

MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/0.2.5'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert not (OUT/'SEALED.json').exists()
record_path=OUT/'BUILD.json';record=json.loads(record_path.read_text('utf8'))
assert record['version']=='0.2.5' and record['asi_sha256']==sha(OUT/'MaShangWuQiAnFang.asi')
assert record['checks']['live_replay'].startswith('PASS')
for path,digest in record['sources'].items():assert sha(MOD/path)==digest,path
compat=json.loads((MOD/'research/compatibility/CANDIDATE.json').read_text('utf8'));assert not compat['overlaps']
record.update(status='test; gameplay verification pending',
    live_limit='No current game process; historical PID2648 failure and PID23680 live audit only. Four hook sites have static checks and isolated callback tests; actual event timing, bone following and game combination pending. Modified-animation flash unresolved.',
    tests={p.name:sha(p) for p in OUT.glob('*.log')},
    compatibility_record='research/compatibility/CANDIDATE.json',
    resource_checks='research/diagnostic-0.2.5/RESOURCE-PATCH.json')
record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
baseline=MOD/'build/pinyin-release';payload=baseline/'payload'
assert payload.is_dir()
shutil.copyfile(OUT/'MaShangWuQiAnFang.asi',payload/'MaShangWuQiAnFang.asi')
shutil.copyfile(MOD/'MaShangWuQiAnFang.ini',payload/'MaShangWuQiAnFang.ini')
shutil.copytree(OUT/'Resources',payload/'Resources',dirs_exist_ok=True)
readme=(OUT/'USAGE.txt').read_text(encoding='utf8')
(payload/'使用说明.txt').write_text(readme,encoding='utf-8-sig')
notice=payload/'THIRD_PARTY_NOTICES.txt'
notice.write_text(notice.read_text('utf8').replace('MaShangWuQiAnFang 0.2.4','MaShangWuQiAnFang 0.2.5'),encoding='utf8')
entries={p.relative_to(payload).as_posix():sha(p) for p in payload.rglob('*') if p.is_file()}
assert len(entries)==9
manifest=json.loads((payload/'Resources/manifest.json').read_text('utf8'));assert manifest['file_count']==4
for row in manifest['files']:
    p=payload/'Resources/files'/row['path'];assert sha(p)==row['sha256'] and p.stat().st_size==row['size']
input_record={'name':'马上武器安放','version':'0.2.5','asi_name':'MaShangWuQiAnFang.asi',
              'status':'test candidate','build_record':'build/0.2.5/BUILD.json','entries':entries}
(baseline/'INPUT.json').write_text(json.dumps(input_record,ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([sys.executable,str(ROOT/'tools/maintenance/repackage_pinyin.py'),'--test-mod','马上武器安放'],check=True)
package=MOD/'build/test-delivery/马上武器安放-0.2.5-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
    assert z.testzip() is None and set(z.namelist())==set(entries)
    for n,digest in entries.items():assert hashlib.sha256(z.read(n)).hexdigest()==digest
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
for folder in ('src','tests','tools'):
    shutil.copytree(MOD/folder,OUT/'source'/folder,ignore=shutil.ignore_patterns('__pycache__'))
shutil.copyfile(MOD/'MaShangWuQiAnFang.ini',OUT/'source/MaShangWuQiAnFang.ini')
(OUT/'SEALED.json').write_text(json.dumps({'version':'0.2.5','build_record_sha256':sha(record_path),
    'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
removed=[]
for p in MOD.rglob('*.zip'):
    if p==package or 'research/public' in p.relative_to(MOD).as_posix():continue
    # Only this Mod's prior delivery packages, never research archives or tools.
    if not p.name.startswith('马上武器安放-'):continue
    assert p.resolve().is_relative_to(MOD.resolve())
    removed.append({'path':str(p.relative_to(MOD)),'sha256':sha(p)})
    p.unlink();check=p.with_suffix('.zip.sha256')
    if check.exists():check.unlink()
(MOD/'research/diagnostic-0.2.5/DELIVERY.json').write_text(json.dumps({'package':str(package),'sha256':sha(package),
    'removed_old_packages':removed,'gameplay_verified':False},ensure_ascii=False,indent=2),encoding='utf8')
print('Verified and sealed:',package)
