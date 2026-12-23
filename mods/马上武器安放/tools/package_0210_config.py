"""Configuration-only release. Preserve sealed 0.2.9 ASI, resources and tests."""
from pathlib import Path
import json,hashlib,shutil,subprocess,sys,zipfile,configparser
M=Path(__file__).resolve().parents[1];ROOT=M.parents[1];old=M/'build/0.2.9';out=M/'build/0.2.10'
research=M/'research/forward-4cm-0.2.10';baseline=M/'build/pinyin-release';payload=baseline/'payload'
assert not (out/'SEALED.json').exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
record=json.loads((old/'BUILD.json').read_text('utf8'));sealed=json.loads((old/'SEALED.json').read_text('utf8'))
assert sha(old/'BUILD.json')==sealed['build_record_sha256']
assert sha(old/'MaShangWuQiAnFang.asi')==record['asi_sha256']
previous=configparser.ConfigParser();previous.read(old/'source/MaShangWuQiAnFang.ini',encoding='utf-8-sig')
current=configparser.ConfigParser();current.read(M/'MaShangWuQiAnFang.ini',encoding='utf-8-sig')
before=dict(previous['Placement']);after=dict(current['Placement'])
assert abs(float(after['forwardmeters'])-float(before['forwardmeters'])-.04)<1e-9
assert {k:v for k,v in before.items() if k!='forwardmeters'}=={k:v for k,v in after.items() if k!='forwardmeters'}
out.mkdir(exist_ok=True);research.mkdir(exist_ok=True)
for name,digest in record['tests'].items():
 assert sha(old/name)==digest;shutil.copyfile(old/name,out/name)
shutil.copyfile(old/'MaShangWuQiAnFang.asi',out/'MaShangWuQiAnFang.asi')
shutil.copyfile(M/'MaShangWuQiAnFang.ini',out/'MaShangWuQiAnFang.ini')
shutil.copytree(old/'Resources',out/'Resources',dirs_exist_ok=True)
record.update(version='0.2.10',binary_version='0.2.9',configuration_only=True,
 configuration_sha256=sha(out/'MaShangWuQiAnFang.ini'),prior_build='build/0.2.9/BUILD.json',
 live_limit='Configuration-only move toward horse head by 0.04m. ASI/resources byte-identical to sealed 0.2.9; no new hooks or runtime changes. Visual result pending.')
(out/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
shutil.copyfile(out/'MaShangWuQiAnFang.ini',payload/'MaShangWuQiAnFang.ini')
assert sha(payload/'MaShangWuQiAnFang.asi')==record['asi_sha256']
usage='''马上武器安放 0.2.10 位置配置更新（构建2850）

仅将0.2.9位置朝马头前移4厘米：ForwardMeters=-0.023 → 0.017米。
左侧0.163米、高度1.694米不变；前后倾斜15度、侧向倾斜-14.4度、刀面旋转6.4度不变。
ASI和四份动作资源与0.2.9完全一致，运行日志中的二进制版本仍显示0.2.9。

游戏关闭时由用户在DMM更新本ZIP，启用同包ASI和Resources、重新挂载后启动。
若DMM保留旧自定义INI，请将Placement下ForwardMeters改为0.017后重新挂载并重启。
配置文件必须与ASI同名：MaShangWuQiAnFang.ini。其余功能和待验收项沿用0.2.9。
已校验唯一参数变化和ZIP/SHA完整性；新位置游戏内观感待确认。
撤销：改回ForwardMeters=-0.023并重新挂载重启；或在DMM停用整个Mod的ASI与Resources。
助手未部署或改游戏目录，未启动/退出游戏。
'''
(out/'USAGE.txt').write_text(usage,encoding='utf8');(payload/'使用说明.txt').write_text(usage,encoding='utf-8-sig')
old_input=json.loads((baseline/'INPUT.json').read_text('utf8'))
entries={p.relative_to(payload).as_posix():sha(p) for p in payload.rglob('*') if p.is_file()}
assert {n for n,h in entries.items() if h!=old_input['entries'][n]}=={'MaShangWuQiAnFang.ini','使用说明.txt'}
old_input.update(version='0.2.10',build_record='build/0.2.10/BUILD.json',entries=entries)
(baseline/'INPUT.json').write_text(json.dumps(old_input,ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([sys.executable,str(ROOT/'tools/maintenance/repackage_pinyin.py'),'--test-mod','马上武器安放'],check=True)
package=M/'build/test-delivery/马上武器安放-0.2.10-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and set(z.namelist())==set(entries)
 assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in entries.items())
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
(out/'SEALED.json').write_text(json.dumps({'version':'0.2.10','binary_version':'0.2.9','configuration_only':True,
 'build_record_sha256':sha(out/'BUILD.json'),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
removed=[]
for p in M.rglob('马上武器安放-*.zip'):
 if p==package:continue
 assert p.resolve().is_relative_to(M.resolve())
 removed.append({'path':str(p.relative_to(M)),'sha256':sha(p)});p.unlink()
 check=p.with_suffix('.zip.sha256')
 if check.exists():check.unlink()
(research/'DELIVERY.json').write_text(json.dumps({'before':before,'after':after,'package':str(package),'sha256':sha(package),
 'removed':removed,'binary_resources_unchanged':True,'game_files_written':False,'gameplay_verified':False},ensure_ascii=False,indent=2),encoding='utf8')
print('Verified configuration-only release:',package)
