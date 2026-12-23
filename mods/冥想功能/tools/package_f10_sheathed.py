"""Verify 1.7.0, preserve its predecessor, and invoke the canonical packager."""
from pathlib import Path
import sys,json,shutil,hashlib,subprocess,zipfile,configparser
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/f10-sheathed-1.7.0'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((B/'BUILD.json').read_text('utf8'));asi=B/'MingXiang.asi'
assert r['version']=='1.7.0' and len(r['checks'])==36 and all(c['passed'] for c in r['checks']) and r['host_rejection_passed']
assert sha(asi)==r['asi_sha256']
for n,h in r['source_hashes'].items():assert sha(M/r['source']/n)==h
base=M/'build/pinyin-release';backup=M/'build/before-f10-sheathed-1.7.0'
assert not backup.exists();shutil.copytree(base,backup)
payload=base/'payload';shutil.copyfile(asi,next(payload.glob('*.asi')))
ini=payload/'MingXiang.ini';before=ini.read_text('utf8')
after=before.replace('Crimson Meditation 1.6.0','Crimson Meditation 1.7.0').replace(
 'F10: direct sitting, no weapon placement or campfire; hold Accelerate while seated.',
 'F10: sheathed swords on the right, 1m, CCW 15deg from above; no campfire; hold Accelerate while seated.')
a=configparser.ConfigParser();a.read_string(before);b=configparser.ConfigParser();b.read_string(after);assert a==b
ini.write_text(after,encoding='utf8')
record={'source':str(asi.relative_to(M)),'source_sha256':sha(asi),'evidence':str((B/'BUILD.json').relative_to(M)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},
 'previous_baseline':str(backup.relative_to(M)),'gameplay_verified':False}
(base/'INPUT.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
p=R/'tools/maintenance/repackage_pinyin.py';s=p.read_text('utf8');assert "'MingXiang','1.6.3'" in s
lines=s.splitlines(keepends=True)
for i,line in enumerate(lines):
 if "('冥想功能','MingXiang','1.6.3'" not in line:continue
 line=line.replace("'MingXiang','1.6.3'","'MingXiang','1.7.0'")
 line=line.replace('针对落地切换上弹的调整尚需游戏画面确认。','沿用已验收1.6.3的完整坐下与盘坐衔接。')
 line=line.replace('F10跳过舞剑，不摆放武器、不生成篝火；',
  'F10跳过舞剑，将剑及剑鞘按入鞘形态直接放到人物右侧约1米处，俯视相对人物朝向逆时针15度；两组剑并排放置，起身恢复，仅处理剑和剑鞘，不生成篝火；')
 line=line.replace('2026-09-13启动保护优化：统一自制ASI的进程级修改互斥，功能和按键沿用原版Mod；本地并发与回归检查通过，新二进制尚未进行游戏内验收。',
  '1.7.0本地36项检查及错误宿主拒绝通过，保留进程级修改互斥。入鞘对齐、左右方位和角度、坐下衔接及坡地视觉均待游戏内验收；当前按角色脚底高度摆放，未实现独立地形探测，斜坡可能悬空或穿地。未知非标准模型偏移拒绝摆放。')
 lines[i]=line
p.write_text(''.join(lines),encoding='utf8')
subprocess.run([sys.executable,p,'--mod','冥想功能'],check=True,cwd=R)
package=M/'dist/冥想-1.7.0-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and z.read('MingXiang.asi')==asi.read_bytes()
 assert z.read('MingXiang.ini')==ini.read_bytes()
 assert '不摆放武器' not in z.read('使用说明.txt').decode('utf-8-sig')
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
(B/'SEALED.json').write_text(json.dumps({'asi_sha256':sha(asi),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
print('1.7.0 package verified; configuration values preserved; no deployment')
