"""Seal the local 0.2.2 test build through the project packager; never deploy."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile

MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/0.2.2'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert not (OUT/'SEALED.json').exists()
record_path=OUT/'BUILD.json';record=json.loads(record_path.read_text('utf8'))
assert record['version']=='0.2.2' and record['asi_sha256']==sha(OUT/'MaShangWuQiAnFang.asi')
assert record['checks']['live_replay'].startswith('PASS')
for path,digest in record['sources'].items():assert sha(MOD/path)==digest,path
compat=json.loads((MOD/'research/compatibility/CANDIDATE.json').read_text('utf8'));assert not compat['overlaps']
record.update(status='test; gameplay verification pending',
    live_limit='PID21300 0.2.1 live capture and 12-ASI audit; 0.2.2 standalone VM_READ reader accepts obstacle parent, both saved traces replayed. New ASI not installed; new visuals pending.',
    tests={p.name:sha(p) for p in OUT.glob('*.log')},
    compatibility_record='research/compatibility/CANDIDATE.json',
    resource_checks='research/placement-0.2.2/RESOURCE-PATCH.json')
record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
baseline=MOD/'build/pinyin-release';payload=baseline/'payload'
assert payload.is_dir()
shutil.copyfile(OUT/'MaShangWuQiAnFang.asi',payload/'MaShangWuQiAnFang.asi')
shutil.copyfile(MOD/'MaShangWuQiAnFang.ini',payload/'MaShangWuQiAnFang.ini')
shutil.copytree(OUT/'Resources',payload/'Resources',dirs_exist_ok=True)
readme='''马上武器安放 0.2.2 — 测试版，游戏效果待验收
适配：Crimson Desert 1.0.0.2850，仅克里夫、普通马与已识别副剑/剑鞘。

本轮：按截图修正到马左侧，剑宽面朝马，剑柄向前倾15度。
支持马站在已识别障碍父对象上：校验父对象链后使用原生世界坐标，避免旧版因有父对象而放弃安放。
距离初值仍为左0.24、前0.55、柄高1.65米；图二精确贴合仍需游戏对照。
骑乘副剑沿用原生单手剑腰间拔收动画，将两处挂点时机对齐供体，并解除旧副剑动作中的手臂追踪。
拔剑扭曲和收剑闪回背部尚待新版本游戏复测，不保证仅调整事件即可消除渲染瞬间闪现。
鞘目标为留在马侧，剑归手；下马恢复。主武器、盾牌和马下动作不改。

安装：自行退出游戏，在DMM停用旧版，导入整个ZIP。
同时启用MaShangWuQiAnFang ASI和本包Resources，重新挂载再启动；不要同时启用两版。
ASI与MaShangWuQiAnFang.ini须同名同目录。使用无需按键，上马自动处理。
测试顺序：收剑上马核对图二位置；副剑拔出、停两秒、收回，重复三轮；再行走转弯、过障碍并站上障碍、回平地、下马。
观察宽面、前倾、手臂、剑鞘留马侧及收剑是否闪回背部。
配置：INI的LeftMeters、ForwardMeters、HeightMeters，单位米，重启生效。
兼容限制：资源含两份骑乘PAAC，仅改其中两项副剑动作。其他Mod若覆盖同一PAAC不能靠加载顺序保证两者同时生效。
当前九个正式包46入口及资源路径无重叠；第三方完整兼容、实际加载顺序和游戏组合未验收。
本地验证：24万帧状态恢复、双加载顺序2万帧、宽面/15度、多朝向分块、平地与真实障碍内存回放、世界坐标调用与父对象失效保护、错误宿主、资源逐字节范围校验。
原版动作状态长度暂保留；动画切换后的等待长度尚未测量。不能把本地测试当作画面验收。
撤销：DMM同时禁用本ASI与Resources，重新挂载后重启；不支持热卸载。
日志：E:\\RED MOD\\mods\\马上武器安放\\research\\runtime\\MaShangWuQiAnFang.jsonl
助手未部署、未修改游戏源目录/进程/存档、未启动或退出游戏。
'''
(payload/'使用说明.txt').write_text(readme,encoding='utf-8-sig')
notice=payload/'THIRD_PARTY_NOTICES.txt'
notice.write_text(notice.read_text('utf8').replace('MaShangWuQiAnFang 0.2.1','MaShangWuQiAnFang 0.2.2'),encoding='utf8')
entries={p.relative_to(payload).as_posix():sha(p) for p in payload.rglob('*') if p.is_file()}
assert len(entries)==9
manifest=json.loads((payload/'Resources/manifest.json').read_text('utf8'));assert manifest['file_count']==4
for row in manifest['files']:
    p=payload/'Resources/files'/row['path'];assert sha(p)==row['sha256'] and p.stat().st_size==row['size']
input_record={'name':'马上武器安放','version':'0.2.2','asi_name':'MaShangWuQiAnFang.asi',
              'status':'test candidate','build_record':'build/0.2.2/BUILD.json','entries':entries}
(baseline/'INPUT.json').write_text(json.dumps(input_record,ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([sys.executable,str(ROOT/'tools/maintenance/repackage_pinyin.py'),'--test-mod','马上武器安放'],check=True)
package=MOD/'build/test-delivery/马上武器安放-0.2.2-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
    assert z.testzip() is None and set(z.namelist())==set(entries)
    for n,digest in entries.items():assert hashlib.sha256(z.read(n)).hexdigest()==digest
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
for folder in ('src','tests','tools'):
    shutil.copytree(MOD/folder,OUT/'source'/folder,ignore=shutil.ignore_patterns('__pycache__'))
shutil.copyfile(MOD/'MaShangWuQiAnFang.ini',OUT/'source/MaShangWuQiAnFang.ini')
(OUT/'SEALED.json').write_text(json.dumps({'version':'0.2.2','build_record_sha256':sha(record_path),
    'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
removed=[]
for p in MOD.rglob('*.zip'):
    if p==package or 'research/public' in p.relative_to(MOD).as_posix():continue
    # Only this Mod's prior delivery packages, never research archives or tools.
    if not p.name.startswith('马上武器安放-'):continue
    assert p.resolve().is_relative_to(MOD.resolve())
    removed.append({'path':str(p.relative_to(MOD)),'sha256':sha(p)})
    p.unlink();check=p.with_suffix('.zip.sha256')
    if check.exists():check.unlink()
(MOD/'research/placement-0.2.2/DELIVERY.json').write_text(json.dumps({'package':str(package),'sha256':sha(package),
    'removed_old_packages':removed,'gameplay_verified':False},ensure_ascii=False,indent=2),encoding='utf8')
print('Verified and sealed:',package)
