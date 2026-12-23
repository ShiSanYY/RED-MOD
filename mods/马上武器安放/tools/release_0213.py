"""User-authorized 1-cm outward configuration release; unchanged ASI/resources."""
from pathlib import Path
import json,hashlib,zipfile,configparser,shutil,subprocess,sys
M=Path(__file__).resolve().parents[1];ROOT=M.parents[1];O=M/'build/0.2.13';R=M/'research/release-0.2.13'
assert not (O/'SEALED.json').exists()
O.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
prior=json.loads((M/'research/release-0.2.12/DELIVERY.json').read_text('utf8'));old=M/prior['package']
assert sha(old.read_bytes())==prior['sha256']
with zipfile.ZipFile(old) as z:
 assert z.testzip() is None;entries={n:z.read(n) for n in z.namelist()}
assert {n:sha(b) for n,b in entries.items()}==prior['entries']
ini='MaShangWuQiAnFang.ini';a=configparser.ConfigParser();b=configparser.ConfigParser()
a.read_string(entries[ini].decode('utf-8-sig'));new=(M/ini).read_bytes();b.read_string(new.decode('utf-8-sig'))
assert a['Placement']['LeftMeters']=='0.163' and b['Placement']['LeftMeters']=='0.173'
assert {k:v for k,v in a['Placement'].items() if k!='leftmeters'}=={k:v for k,v in b['Placement'].items() if k!='leftmeters'}
entries[ini]=new
usage=entries['使用说明.txt'].decode('utf-8-sig').replace('0.2.12','0.2.13').replace('左0.163米','左0.173米')
usage=usage[:usage.index('本正式包沿用')]
usage+='本版按用户要求仅将LeftMeters从0.163改为0.173米，向马自身左侧外移1厘米；前后位置、高度、全部角度及功能保持。ASI及全部资源与0.2.12逐字节相同，内部ASI版本仍0.2.9。新位置尚未游戏内验证；此前距离异常调查尚未定因，本次不宣称修复。\n'
entries['使用说明.txt']=usage.encode('utf-8-sig');(R/'使用说明.txt').write_bytes(entries['使用说明.txt'])
baseline=M/'build/pinyin-release';payload=baseline/'payload'
assert {p.relative_to(payload).as_posix() for p in payload.rglob('*') if p.is_file()}==set(entries)
for n,data in entries.items():
 (payload/n).write_bytes(data);p=O/'payload'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
record=json.loads((M/'build/0.2.12/BUILD.json').read_text('utf8'))
for n,h in record['tests'].items():
 p=M/'build/0.2.12'/n;assert sha(p.read_bytes())==h;shutil.copyfile(p,O/n)
record.update(version='0.2.13',configuration_sha256=sha(new),prior_build='build/0.2.12/BUILD.json',
 live_limit='User authorized formal configuration-only change LeftMeters 0.163 to 0.173 metres. ASI and resources unchanged; new placement not separately retested.')
(O/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
input_record=json.loads((baseline/'INPUT.json').read_text('utf8'))
input_record.update(version='0.2.13',build_record='build/0.2.13/BUILD.json',entries={n:sha(data) for n,data in entries.items()})
(baseline/'INPUT.json').write_text(json.dumps(input_record,ensure_ascii=False,indent=2),encoding='utf8')
packager=ROOT/'tools/maintenance/repackage_pinyin.py'
subprocess.run([sys.executable,str(packager),'--test-mod','马上武器安放'],check=True)
receipt=json.loads((M/'research/pinyin-release/TEST-DELIVERY.json').read_text('utf8'))
(R/'ACCEPTANCE.json').write_text(json.dumps({'status':'user authorized configuration release','version':'0.2.13',
 'user_feedback':'马上武器安放mod：将当前和马匹的距离加大1cm，其他不变','tested_package_sha256':receipt['sha256'],
 'visual_retested':False,'only_parameter_changed':'LeftMeters: 0.163 -> 0.173','prior_release_sha256':prior['sha256']},ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([sys.executable,str(packager),'--promote-test-mod','马上武器安放'],check=True)
delivery=json.loads((R/'DELIVERY.json').read_text('utf8'));package=M/delivery['package']
assert sha(package.read_bytes())==delivery['sha256']
assert {n for n,h in delivery['entries'].items() if h!=prior['entries'][n]}=={ini,'使用说明.txt'}
(O/'SEALED.json').write_text(json.dumps({'version':'0.2.13','binary_version':'0.2.9','configuration_only':True,
 'package_sha256':delivery['sha256'],'build_record_sha256':sha((O/'BUILD.json').read_bytes()),'visual_retested':False},indent=2),encoding='utf8')
removed=[]
for p in M.rglob('马上武器安放-*.zip'):
 if p==package:continue
 assert p.resolve().is_relative_to(M.resolve());removed.append({'path':str(p.relative_to(M)),'sha256':sha(p.read_bytes())});p.unlink()
 check=p.with_suffix('.zip.sha256')
 if check.exists():check.unlink()
(R/'CLEANUP.json').write_text(json.dumps({'removed':removed,'verified_release_sha256':delivery['sha256']},ensure_ascii=False,indent=2),encoding='utf8')
print('Verified formal release: only lateral configuration and instructions changed')
