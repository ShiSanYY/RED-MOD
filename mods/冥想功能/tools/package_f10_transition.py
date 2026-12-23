from pathlib import Path
import sys,json,shutil,hashlib,subprocess,zipfile
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/f10-transition-1.6.2'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((B/'BUILD.json').read_text('utf8'));asi=B/'MingXiang.asi'
assert r['version']=='1.6.2' and len(r['checks'])==33 and all(c['passed'] for c in r['checks']) and r['host_rejection_passed']
assert sha(asi)==r['asi_sha256']
for n,h in r['source_hashes'].items():assert sha(M/r['source']/n)==h
base=M/'build/pinyin-release';backup=M/'build/before-f10-transition-1.6.2';assert not backup.exists();shutil.copytree(base,backup)
payload=base/'payload';shutil.copyfile(asi,next(payload.glob('*.asi')))
record={'source':str(asi.relative_to(M)),'source_sha256':sha(asi),'evidence':str((B/'BUILD.json').relative_to(M)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},'previous_baseline':str(backup.relative_to(M)),'gameplay_verified':False}
(base/'INPUT.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
p=R/'tools/maintenance/repackage_pinyin.py';s=p.read_text('utf8');assert "'MingXiang','1.6.1'" in s
s=s.replace("'MingXiang','1.6.1'","'MingXiang','1.6.2'")
s=s.replace('F10直接坐下，跳过舞剑，','F10改用原版直接盘坐入口，取消手动坐下片段到盘坐的二次切换；过滤本角色盘坐飘叶特效。针对落地切换上弹的调整尚需游戏画面确认。F10跳过舞剑，')
p.write_text(s,encoding='utf8');subprocess.run([sys.executable,p,'--mod','冥想功能'],check=True,cwd=R)
package=M/'dist/冥想-1.6.2-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and z.read('MingXiang.asi')==asi.read_bytes() and 'MingXiang.ini' in z.namelist()
 assert z.read('MingXiang.ini')==(backup/'payload/MingXiang.ini').read_bytes()
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
(B/'SEALED.json').write_text(json.dumps({'asi_sha256':sha(asi),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
print('1.6.2 verified; INI unchanged; no deployment')
