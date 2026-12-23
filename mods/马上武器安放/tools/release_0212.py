"""User-authorized 10-degree configuration release; unchanged ASI/resources."""
from pathlib import Path
import json,hashlib,zipfile,configparser,shutil,subprocess,sys
M=Path(__file__).resolve().parents[1];ROOT=M.parents[1];O=M/'build/0.2.12';R=M/'research/release-0.2.12'
assert not (O/'SEALED.json').exists()
O.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
prior=json.loads((M/'research/release-0.2.11/DELIVERY.json').read_text('utf8'));old=M/prior['package']
assert sha(old.read_bytes())==prior['sha256']
with zipfile.ZipFile(old) as z:
 assert z.testzip() is None;entries={n:z.read(n) for n in z.namelist()}
assert {n:sha(b) for n,b in entries.items()}==prior['entries']
ini='MaShangWuQiAnFang.ini';a=configparser.ConfigParser();b=configparser.ConfigParser()
a.read_string(entries[ini].decode('utf-8-sig'));new=(M/ini).read_bytes();b.read_string(new.decode('utf-8-sig'))
assert a['Placement']['ForwardTiltDegrees']=='8' and b['Placement']['ForwardTiltDegrees']=='10'
assert {k:v for k,v in a['Placement'].items() if k!='forwardtiltdegrees'}=={k:v for k,v in b['Placement'].items() if k!='forwardtiltdegrees'}
entries[ini]=new
usage=entries['使用说明.txt'].decode('utf-8-sig').replace('0.2.11','0.2.12').replace('倾斜8度','倾斜10度')
usage+='\n本版按用户要求仅将前后倾斜8度改为10度并直接正式封装；其余配置、ASI和资源不变。10度新外观未单独实机复测。\n'
entries['使用说明.txt']=usage.encode('utf-8-sig');(R/'使用说明.txt').write_bytes(entries['使用说明.txt'])
baseline=M/'build/pinyin-release';payload=baseline/'payload'
assert {p.relative_to(payload).as_posix() for p in payload.rglob('*') if p.is_file()}==set(entries)
for n,data in entries.items():
 (payload/n).write_bytes(data);p=O/'payload'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
record=json.loads((M/'build/0.2.11/BUILD.json').read_text('utf8'))
for n,h in record['tests'].items():
 p=M/'build/0.2.11'/n;assert sha(p.read_bytes())==h;shutil.copyfile(p,O/n)
record.update(version='0.2.12',configuration_sha256=sha(new),prior_build='build/0.2.11/BUILD.json',
 live_limit='User authorized formal configuration-only change 8 to 10 degrees. ASI and resources unchanged; new visual angle not separately retested.')
(O/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
input_record=json.loads((baseline/'INPUT.json').read_text('utf8'))
input_record.update(version='0.2.12',build_record='build/0.2.12/BUILD.json',entries={n:sha(data) for n,data in entries.items()})
(baseline/'INPUT.json').write_text(json.dumps(input_record,ensure_ascii=False,indent=2),encoding='utf8')
packager=ROOT/'tools/maintenance/repackage_pinyin.py'
subprocess.run([sys.executable,str(packager),'--test-mod','马上武器安放'],check=True)
receipt=json.loads((M/'research/pinyin-release/TEST-DELIVERY.json').read_text('utf8'))
(R/'ACCEPTANCE.json').write_text(json.dumps({'status':'user authorized configuration release','version':'0.2.12',
 'user_feedback':'前后倾斜修改为十度，打包正式版','tested_package_sha256':receipt['sha256'],
 'visual_retested':False,'only_parameter_changed':'ForwardTiltDegrees: 8 -> 10','prior_release_sha256':prior['sha256']},ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([sys.executable,str(packager),'--promote-test-mod','马上武器安放'],check=True)
delivery=json.loads((R/'DELIVERY.json').read_text('utf8'));package=M/delivery['package']
assert sha(package.read_bytes())==delivery['sha256']
assert {n for n,h in delivery['entries'].items() if h!=prior['entries'][n]}=={ini,'使用说明.txt'}
(O/'SEALED.json').write_text(json.dumps({'version':'0.2.12','binary_version':'0.2.9','configuration_only':True,
 'package_sha256':delivery['sha256'],'build_record_sha256':sha((O/'BUILD.json').read_bytes()),'visual_retested':False},indent=2),encoding='utf8')
removed=[]
for p in M.rglob('马上武器安放-*.zip'):
 if p==package:continue
 assert p.resolve().is_relative_to(M.resolve());removed.append({'path':str(p.relative_to(M)),'sha256':sha(p.read_bytes())});p.unlink()
 check=p.with_suffix('.zip.sha256')
 if check.exists():check.unlink()
(R/'CLEANUP.json').write_text(json.dumps({'removed':removed,'verified_release_sha256':delivery['sha256']},ensure_ascii=False,indent=2),encoding='utf8')
print('Verified formal release: only tilt configuration and instructions changed')
