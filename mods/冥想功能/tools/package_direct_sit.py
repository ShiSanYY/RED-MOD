from pathlib import Path
import json,hashlib,shutil,subprocess,sys,zipfile
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/direct-sit-1.6.0'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
save=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
r=json.loads((B/'BUILD.json').read_text('utf8'));asi=B/'MingXiang.asi'
assert r['version']=='1.6.0' and len(r['checks'])==31 and all(c['passed'] for c in r['checks'])
assert r['asi_sha256']==sha(asi) and r['host_rejection_passed']
for n,h in r['source_hashes'].items():assert sha(M/r['source']/n)==h
base=M/'build/pinyin-release';backup=M/'build/before-direct-sit-1.6.0';assert not backup.exists()
shutil.copytree(base,backup);shutil.copyfile(asi,base/'payload/CrimsonMeditation.asi')
ini=base/'payload/CrimsonMeditation.ini';s=ini.read_text('utf8')
s=s.replace('1.5.0 shared F11/F12','1.6.0 F10/F11/F12').replace('three distinct','four distinct').replace('F11/Space/F12','F11/Space/F12/F10')
s+='\n; F10: direct sitting, no weapon placement or campfire; hold Accelerate while seated.\nDirectSit=0x79\n'
ini.write_text(s,encoding='utf8')
save(base/'INPUT.json',{'source':str(asi.relative_to(M)),'source_sha256':sha(asi),'evidence':str((B/'BUILD.json').relative_to(M)),
 'entries':{str(p.relative_to(base/'payload')):sha(p) for p in (base/'payload').rglob('*') if p.is_file()},
 'previous_baseline':str(backup.relative_to(M)),'gameplay_verified':False,'patch_coordination':'v1'})
p=R/'tools/maintenance/repackage_pinyin.py';s=p.read_text('utf8')
assert "'MingXiang','1.5.0'" in s
s=s.replace("'MingXiang','1.5.0'","'MingXiang','1.6.0'")
s=s.replace("'F12播放11段闲置动作，", "'F10直接坐下，跳过舞剑，不摆放武器、不生成篝火；盘坐后空格时间加速保留，方向键起身。配置文件CrimsonMeditation.ini的[Keys]可修改DirectSit、EnterMeditation、IdleAction和Accelerate键码，重启生效。F12播放11段闲置动作，")
p.write_text(s,encoding='utf8')
subprocess.run([sys.executable,p,'--mod','冥想功能'],check=True,cwd=R)
package=M/'dist/冥想-1.6.0-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and z.read('MingXiang.asi')==asi.read_bytes()
 assert b'DirectSit=0x79' in z.read('CrimsonMeditation.ini')
assert sha(package)==package.with_suffix('.zip.sha256').read_text('utf8').split()[0]
save(B/'SEALED.json',{'asi_sha256':sha(asi),'package_sha256':sha(package),'gameplay_verified':False})
print('F10 package verified; no deployment')
