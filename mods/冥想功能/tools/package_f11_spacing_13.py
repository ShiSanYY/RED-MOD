"""Package 1.7.13 through the unified entry after build and compatibility checks."""
from pathlib import Path
import sys,json,shutil,hashlib,subprocess,zipfile,configparser,ast
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/f11-spacing-1.7.13'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((B/'BUILD.json').read_text('utf8'));asi=B/'MingXiang.asi'
assert not (B/'SEALED.json').exists()
assert r['version']=='1.7.13' and len(r['checks'])==39 and all(c['passed'] for c in r['checks']) and r['host_rejection_passed']
assert sha(asi)==r['asi_sha256']
for n,h in r['source_hashes'].items():assert sha(M/r['source']/n)==h
c=json.loads((M/'research/f11-spacing-1.7.13/COMPATIBILITY.json').read_text('utf8'))
assert c['all_hook_installation_and_callback_sources_identical_to_1_7_12']
base=M/'build/pinyin-release';backup=M/'build/before-f11-spacing-1.7.13'
previous=M/'dist/冥想-1.7.12-2850-DMM.zip'
assert previous.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(previous)
if not backup.exists():shutil.copytree(base,backup)
else:assert '1.7.12' in json.loads((backup/'INPUT.json').read_text('utf8'))['source']
payload=base/'payload';shutil.copyfile(asi,next(payload.glob('*.asi')))
ini=payload/'MingXiang.ini';before=ini.read_text('utf8');after=before.replace('Crimson Meditation 1.7.12','Crimson Meditation 1.7.13')
assert after!=before
a=configparser.ConfigParser();a.read_string(before);b=configparser.ConfigParser();b.read_string(after);assert a==b
ini.write_text(after,encoding='utf8')
record={'source':str(asi.relative_to(M)),'source_sha256':sha(asi),'evidence':str((B/'BUILD.json').relative_to(M)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},
 'previous_baseline':str(backup.relative_to(M)),'gameplay_verified':False}
(base/'INPUT.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
p=R/'tools/maintenance/repackage_pinyin.py';lines=p.read_text('utf8').splitlines(keepends=True);found=0
for i,line in enumerate(lines):
 if not line.strip().startswith("('冥想功能',"):continue
 spec=list(ast.literal_eval(line.strip().rstrip(',')));assert spec[2]=='1.7.12';spec[2]='1.7.13'
 old='F11舞剑后冥想：双剑按用户选定的长方体模拟摆法换算：主武器左右倾斜-9度、前后倾斜-1.5度、宽面转向-15度；副武器为7度、-1度、7度（模拟器坐标）。保留副武器插地点及两剑20%插入比例，按真实露出高度换算相对距离，左右间距在1.7.11基础上再减少三分之二（保留三分之一）。完整模型边界需留出约1厘米间隙，主武器（单手剑）排在靠近主角的一侧，副武器排在远侧；必要时主武器继续朝主角方向避让，保留正面投影。直接设置最终姿态。篝火正前方1米，可交互，起身保留，起身后计时24游戏小时，冥想期间不计时，退出不留存。F11首次需5段演出定义全部进入缓存后等概率抽选，未齐本次不播放，稍后重试；之后按编号循环，日志记录首次缓存掩码和结果。F10完整坐下接盘坐，单手剑及鞘隐藏，入鞘双手剑右侧摆放，剑柄朝前，无新篝火。F12保留11段闲置动作、首次随机随后循环。盘坐按住空格加速，方向起身；NPC目标15倍、环境动画8倍、主角和火焰正常速度。MingXiang.ini与ASI同目录，四个键码修改后重启。安装前在DMM禁用旧冥想及旧独立闲置动作，仅启用一份。'
 new='F11舞剑后冥想：双剑按用户选定的长方体模拟摆法换算：主武器左右倾斜-9度、前后倾斜-1.5度、宽面转向-15度；副武器为7度、-1度、7度（模拟器坐标）。保留副武器插地点及两剑20%插入比例，按真实露出高度换算相对距离，左右间距在1.7.12基础上再减少三分之二（保留三分之一）。完整模型边界需留出约1厘米间隙，主武器（单手剑）排在靠近主角的一侧，副武器排在远侧；必要时主武器继续朝主角方向避让，保留正面投影。直接设置最终姿态。篝火正前方1米，可交互，起身保留，起身后计时24游戏小时，冥想期间不计时，退出不留存。F11首次需5段演出定义全部进入缓存后等概率抽选，未齐本次不播放，稍后重试；之后按编号循环，日志记录首次缓存掩码和结果。F10完整坐下接盘坐，单手剑及鞘隐藏，入鞘双手剑右侧摆放，剑柄朝前，无新篝火。F12保留11段闲置动作、首次随机随后循环。盘坐按住空格加速，方向起身；NPC目标15倍、环境动画8倍、主角和火焰正常速度。MingXiang.ini与ASI同目录，四个键码修改后重启。安装前在DMM禁用旧冥想及旧独立闲置动作，仅启用一份。'
 assert old in spec[5];spec[5]=spec[5].replace(old,new)
 spec[6]='1.7.13将F11双剑左右间距在1.7.12基础上再减少三分之二，保留三分之一；角度、20%插入比例、副剑锚点、主剑靠近人物顺序及防穿模保留。39组本地检查及火枪双加载顺序通过，游戏内外观及组合待验收。'
 lines[i]=' '+repr(tuple(spec))+',\n';found+=1
assert found==1;p.write_text(''.join(lines),encoding='utf8')
subprocess.run([sys.executable,p,'--mod','冥想功能'],check=True,cwd=R)
package=M/'dist/冥想-1.7.13-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and len(z.namelist())==4
 assert z.read('MingXiang.asi')==asi.read_bytes() and z.read('MingXiang.ini')==ini.read_bytes()
 assert '游戏内外观及组合待验收' in z.read('使用说明.txt').decode('utf-8-sig')
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
(B/'SEALED.json').write_text(json.dumps({'asi_sha256':sha(asi),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
print('1.7.13 ZIP/SHA/source/INI verified; no deployment')
