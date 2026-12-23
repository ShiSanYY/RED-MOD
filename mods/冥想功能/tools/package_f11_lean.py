"""Package 1.7.6 through the canonical release entry after verification."""
from pathlib import Path
import sys,json,shutil,hashlib,subprocess,zipfile,configparser,ast
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/f11-lean-1.7.6'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((B/'BUILD.json').read_text('utf8'));asi=B/'MingXiang.asi'
assert r['version']=='1.7.6' and len(r['checks'])==36 and all(c['passed'] for c in r['checks']) and r['host_rejection_passed']
assert sha(asi)==r['asi_sha256']
for n,h in r['source_hashes'].items():assert sha(M/r['source']/n)==h
base=M/'build/pinyin-release';backup=M/'build/before-f11-lean-1.7.6'
if not backup.exists():shutil.copytree(base,backup)
else:assert '1.7.5' in json.loads((backup/'INPUT.json').read_text('utf8'))['source']
payload=base/'payload';shutil.copyfile(asi,next(payload.glob('*.asi')))
ini=payload/'MingXiang.ini';before=ini.read_text('utf8')
after=before.replace('Crimson Meditation 1.7.5','Crimson Meditation 1.7.6').replace(
 'F10: sheathed swords on the right, 1m, CCW 15deg from above; no campfire; hold Accelerate while seated.',
 'F10: hide one-hand sword/scabbard; place sheathed two-hand sword on reference right side, 0.75m, hilt forward; no campfire.')
a=configparser.ConfigParser();a.read_string(before);b=configparser.ConfigParser();b.read_string(after);assert a==b
ini.write_text(after,encoding='utf8')
record={'source':str(asi.relative_to(M)),'source_sha256':sha(asi),'evidence':str((B/'BUILD.json').relative_to(M)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},
 'previous_baseline':str(backup.relative_to(M)),'gameplay_verified':False}
(base/'INPUT.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
p=R/'tools/maintenance/repackage_pinyin.py';lines=p.read_text('utf8').splitlines(keepends=True);found=0
for i,line in enumerate(lines):
 if not line.strip().startswith("('冥想功能',"):continue
 spec=list(ast.literal_eval(line.strip().rstrip(',')));assert spec[2]=='1.7.5';spec[2]='1.7.6'
 spec[5]='F11舞剑后冥想：两剑宽面朝主角，分别偏转-4度/+7度，保留1.7.5两剑各自插地点、间距和剑面朝向，仅将离开竖直方向的倾斜减为相反方向4度/7度，直接设置最终姿态；沿用前版模型边界间距计算，不参考旧图片。篝火正前方1米，可交互，起身保留，起身后计时24游戏小时，冥想期间不计时，退出不留存。F11首次需5段演出定义全部进入缓存后等概率抽选，未齐本次不播放，稍后重试；之后按编号循环，日志记录首次缓存掩码和结果。F10完整坐下接盘坐，单手剑及鞘隐藏，入鞘双手剑右侧摆放，剑柄朝前，无新篝火。F12保留11段闲置动作、首次随机随后循环。盘坐按住空格加速，方向起身；NPC目标15倍、环境动画8倍、主角和火焰正常速度。MingXiang.ini与ASI同目录，四个键码修改后重启。安装前在DMM禁用旧冥想及旧独立闲置动作，仅启用一份。'
 spec[6]=spec[6].replace('1.7.5','1.7.6');lines[i]=' '+repr(tuple(spec))+',\n';found+=1
assert found==1;p.write_text(''.join(lines),encoding='utf8')
subprocess.run([sys.executable,p,'--mod','冥想功能'],check=True,cwd=R)
package=M/'dist/冥想-1.7.6-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and z.read('MingXiang.asi')==asi.read_bytes() and z.read('MingXiang.ini')==ini.read_bytes()
 assert '剑柄朝前' in z.read('使用说明.txt').decode('utf-8-sig')
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
(B/'SEALED.json').write_text(json.dumps({'asi_sha256':sha(asi),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
print('1.7.6 verified; config values preserved; no deployment')
