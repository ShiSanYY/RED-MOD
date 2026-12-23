"""Seal the saved real-model placement using the project packaging entry."""
from pathlib import Path
import json,hashlib,shutil,ast,subprocess,sys,zipfile,configparser
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/placement-1.7.15';O=M/'research/placement-1.7.15'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((B/'BUILD.json').read_text('utf8'));assert len(r['checks'])==39 and all(c['passed'] for c in r['checks']) and r['host_rejection_passed']
assert not (B/'SEALED.json').exists() and sha(B/'MingXiang.asi')==r['asi_sha256']
for n,h in r['source_hashes'].items():assert sha(M/r['source']/n)==h
assert json.loads((O/'MESH-SEPARATION.json').read_text('utf8'))['surface_intersection_pairs']==0
errors=json.loads((O/'SAVED-MATRIX-COMPARISON.json').read_text('utf8'))
assert all(e['translation_m']<.0015 and e['rotation_max']<1e-6 for e in errors.values())
base=M/'build/pinyin-release';backup=M/'build/before-placement-1.7.15';shutil.copytree(base,backup)
old=M/'dist/冥想-1.7.14-2850-DMM.zip';assert old.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(old)
payload=base/'payload';original_asis=list(payload.glob('*.asi'));assert len(original_asis)==1
shutil.copyfile(B/'MingXiang.asi',original_asis[0])
ini=payload/'MingXiang.ini';before=ini.read_text('utf8');after=before.replace('1.7.14','1.7.15')
a=configparser.ConfigParser();a.read_string(before);b=configparser.ConfigParser();b.read_string(after);assert a==b
ini.write_text(after,encoding='utf8')
record={'source':str((B/'MingXiang.asi').relative_to(M)),'source_sha256':sha(B/'MingXiang.asi'),'evidence':str((B/'BUILD.json').relative_to(M)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},'previous_baseline':str(backup.relative_to(M)),'gameplay_verified':False}
(base/'INPUT.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
p=R/'tools/maintenance/repackage_pinyin.py';lines=p.read_text('utf8').splitlines(keepends=True)
for i,line in enumerate(lines):
 if not line.strip().startswith("('冥想功能',"):continue
 spec=list(ast.literal_eval(line.strip().rstrip(',')));assert spec[2]=='1.7.14';spec[2]='1.7.15'
 tail=spec[5][spec[5].index('篝火正前方'):]
 spec[5]='F11依据1.7.13采样及本次真实模型保存结果：主剑右移11.3厘米、后移0.4厘米，人物局部Y轴转向增加25.5度；副剑右移2.5厘米、前移6.9厘米，局部X/Y/Z旋转增量4.3/19/3.6度。按YXZ顺序围绕20%插入锚点旋转，不叠加1.7.14调整。当前两剑真实网格未发现表面相交，其他装备尺寸未逐项验证。'+tail
 spec[6]='1.7.15仅更新F11摆放；39组本地回归、火枪双加载顺序和保存矩阵核对通过。本次采样与生产计算位置误差小于1.2毫米；游戏内新外观及组合待验收。'
 lines[i]=' '+repr(tuple(spec))+',\n';break
else:raise AssertionError('missing spec')
p.write_text(''.join(lines),encoding='utf8');subprocess.run([sys.executable,p,'--mod','冥想功能'],check=True)
package=M/'dist/冥想-1.7.15-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and len(z.namelist())==4
 assert z.read('MingXiang.asi')==(B/'MingXiang.asi').read_bytes() and z.read('MingXiang.ini')==ini.read_bytes()
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
(B/'SEALED.json').write_text(json.dumps({'asi_sha256':sha(B/'MingXiang.asi'),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
print('Verified 1.7.15; no deployment')
