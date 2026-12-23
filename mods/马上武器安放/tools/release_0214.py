"""Apply the user's saved preview settings; preserve the verified binary/resources."""
from pathlib import Path
import json,hashlib,zipfile,configparser,shutil,subprocess,sys
M=Path(__file__).resolve().parents[1];ROOT=M.parents[1];O=M/'build/0.2.14';R=M/'research/release-0.2.14'
assert not (O/'SEALED.json').exists();O.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
prior=json.loads((M/'research/release-0.2.13/DELIVERY.json').read_text('utf8'));old=M/prior['package'];assert sha(old.read_bytes())==prior['sha256']
with zipfile.ZipFile(old) as z:
 assert z.testzip() is None;entries={n:z.read(n) for n in z.namelist()}
assert {n:sha(b) for n,b in entries.items()}==prior['entries']
selection=json.loads((R/'selection.json').read_text('utf8'));s=selection['values']['mounted']
assert selection['baseVersion']=='0.2.13' and s=={'x':20.7,'z':13.6,'y':173.4,'rx':16.4,'rz':-14.2,'ry':4.6}
ini='MaShangWuQiAnFang.ini';text='; 用户真实模型预览选择；米/度，修改后重新挂载并重启。\n[Placement]\n'
values={'LeftMeters':s['x']/100,'ForwardMeters':s['z']/100,'HeightMeters':s['y']/100,'ForwardTiltDegrees':s['rx'],'OutwardTiltDegrees':s['rz'],'FaceDegrees':s['ry']}
text+=''.join(f'{k}={v:.3f}\n' for k,v in values.items());new=text.encode('utf8');entries[ini]=new;(M/ini).write_bytes(new)
a=configparser.ConfigParser();a.read_string(text);assert all(abs(a.getfloat('Placement',k)-v)<1e-10 for k,v in values.items())
usage=entries['使用说明.txt'].decode('utf-8-sig').replace('0.2.13','0.2.14').replace('左0.173米、前0.017米、高1.734米；倾斜10度、侧倾-14.4度、刀面6.4度','左0.207米、前0.136米、高1.734米；倾斜16.4度、侧倾-14.2度、刀面4.6度')
usage=usage[:usage.index('本版按用户要求')]
usage+='本版按用户“我调好了”保存的真实模型预览参数更新六项配置（高度数值不变）；ASI及全部资源与0.2.13逐字节相同，内部ASI版本仍0.2.9。游戏内新位置仍待验收；预览确认不等于游戏实测通过。\n'
entries['使用说明.txt']=usage.encode('utf-8-sig');(R/'使用说明.txt').write_bytes(entries['使用说明.txt'])
baseline=M/'build/pinyin-release';shutil.copytree(baseline,M/'build/before-placement-0.2.14');payload=baseline/'payload'
for n,data in entries.items():
 (payload/n).write_bytes(data);p=O/'payload'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
record=json.loads((M/'build/0.2.13/BUILD.json').read_text('utf8'))
for n,h in record['tests'].items():
 p=M/'build/0.2.13'/n;assert sha(p.read_bytes())==h;shutil.copyfile(p,O/n)
record.update(version='0.2.14',configuration_sha256=sha(new),prior_build='build/0.2.13/BUILD.json',live_limit='User-selected configuration update only. Binary/resources unchanged. New appearance not game tested.')
(O/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
inp=json.loads((baseline/'INPUT.json').read_text('utf8'));inp.update(version='0.2.14',build_record='build/0.2.14/BUILD.json',entries={n:sha(data) for n,data in entries.items()})
(baseline/'INPUT.json').write_text(json.dumps(inp,ensure_ascii=False,indent=2),encoding='utf8')
packager=ROOT/'tools/maintenance/repackage_pinyin.py';subprocess.run([sys.executable,packager,'--test-mod','马上武器安放'],check=True)
receipt=json.loads((M/'research/pinyin-release/TEST-DELIVERY.json').read_text('utf8'))
(R/'ACCEPTANCE.json').write_text(json.dumps({'status':'user authorized configuration release','version':'0.2.14','user_feedback':'我调好了','scope':'Implement saved preview selection, not gameplay acceptance','selection_sha256':sha((R/'selection.json').read_bytes()),'tested_package_sha256':receipt['sha256'],'visual_retested':False},ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([sys.executable,packager,'--promote-test-mod','马上武器安放'],check=True)
delivery=json.loads((R/'DELIVERY.json').read_text('utf8'));package=M/delivery['package'];assert sha(package.read_bytes())==delivery['sha256']
assert {n for n,h in delivery['entries'].items() if h!=prior['entries'][n]}=={ini,'使用说明.txt'}
(O/'SEALED.json').write_text(json.dumps({'version':'0.2.14','binary_version':'0.2.9','configuration_only':True,'package_sha256':delivery['sha256'],'visual_retested':False},indent=2),encoding='utf8')
removed=[]
for p in M.rglob('马上武器安放-*.zip'):
 if p==package:continue
 assert p.resolve().is_relative_to(M.resolve());removed.append({'path':str(p.relative_to(M)),'sha256':sha(p.read_bytes())});p.unlink()
 check=p.with_suffix('.zip.sha256')
 if check.exists():check.unlink()
(R/'CLEANUP.json').write_text(json.dumps({'removed':removed,'verified_release_sha256':delivery['sha256']},ensure_ascii=False,indent=2),encoding='utf8')
print('Verified 0.2.14 settings; ASI/resources identical; no deployment')
