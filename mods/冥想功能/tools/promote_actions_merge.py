"""Freeze, package, verify, then retire the independent project installers."""
from pathlib import Path
import sys,json,shutil,hashlib,subprocess,zipfile
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/actions-merged-1.5.0'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
save=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
record=json.loads((OUT/'BUILD.json').read_text('utf8'));asi=OUT/'MingXiang.asi'
assert record['version']=='1.5.0' and record['asi_sha256']==sha(asi)
assert len(record['checks'])==30 and all(c['passed'] for c in record['checks']) and record['host_rejection_passed']
for n,h in record['source_hashes'].items():assert sha(MOD/record['source']/n)==h
packager=ROOT/'tools/maintenance/repackage_pinyin.py';s=packager.read_text('utf8')
s='\n'.join(line for line in s.split('\n') if not line.startswith(" ('体术与勇气动作',"))
s=s.replace("'MingXiang','1.4.1'","'MingXiang','1.5.0'")
s=s.replace("'体术勇气动作',",'')
s=s.replace('F11冥想，盘坐后','F12播放11段闲置动作，首次随机随后循环；与F11共用入口，忙碌时互斥。F12不盘坐、不生火。安装本版必须在DMM禁用旧独立动作Mod（ShengJiDongHua.asi／CrimsonMartialValor.asi）及旧冥想。F11冥想，盘坐后')
s=s.replace('INI配置沿用原交付','INI配置与本次封装输入核对一致')
packager.write_text(s,encoding='utf8')
baseline=MOD/'build/pinyin-release';backup=MOD/'build/before-actions-merged-1.5.0'
assert not backup.exists(),'Already promoted: inspect evidence rather than overwrite baseline'
shutil.copytree(baseline,backup)
payload=baseline/'payload';shutil.copyfile(asi,payload/'CrimsonMeditation.asi')
ini=payload/'CrimsonMeditation.ini';s=ini.read_text('utf8')
s=s.replace('speed-effects preview','1.5.0 shared F11/F12')
s=s.replace('; Use two distinct spare keyboard keys.','; F12 idle actions: first random, then cycle through 11. No sitting or campfire.\n; Use three distinct spare keyboard keys.')
s=s.replace('fall back together to F11/Space','fall back together to F11/Space/F12')
s+='\nIdleAction=0x7B\n';ini.write_text(s,encoding='utf8')
inputs={'source':str(asi.relative_to(MOD)),'source_sha256':sha(asi),'evidence':str((OUT/'BUILD.json').relative_to(MOD)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},
 'previous_baseline':str(backup.relative_to(MOD)),'gameplay_verified':False,'patch_coordination':'v1'}
save(baseline/'INPUT.json',inputs)
subprocess.run([sys.executable,ROOT/'tools/maintenance/repackage_pinyin.py','--mod','冥想功能'],check=True,cwd=ROOT)
package=MOD/'dist/冥想-1.5.0-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and z.read('MingXiang.asi')==asi.read_bytes()
 assert not any('ShengJiDongHua' in n for n in z.namelist())
 assert b'IdleAction=0x7B' in z.read('CrimsonMeditation.ini')
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
# Removal is restricted to project-local installation ZIPs and their checksums.
old=ROOT/'mods/体术与勇气动作';removed=[]
for base in [old/'dist',old/'build',old/'research']:
 for p in list(base.rglob('*.zip')):
  if base!=old/'dist' and 'DMM' not in p.name:continue
  assert p.resolve().is_relative_to(old.resolve())
  removed.append({'path':str(p.relative_to(old)),'sha256':sha(p)});p.unlink()
  check=p.with_suffix('.zip.sha256')
  if check.exists():check.unlink()
retired={'date':'2026-09-13','reason':'User authorized merging F12 into meditation and deleting independent Mod',
 'replacement':str(package.relative_to(ROOT)),'replacement_sha256':sha(package),'removed_installers':removed,
 'source_and_diagnostics_retained':True,'game_directory_modified':False}
save(old/'research/MERGED-RETIRED.json',retired)
save(OUT/'SEALED.json',{'asi_sha256':sha(asi),'package_sha256':sha(package),'gameplay_verified':False})
print('Merged package verified; independent project installers retired. No deployment.')
