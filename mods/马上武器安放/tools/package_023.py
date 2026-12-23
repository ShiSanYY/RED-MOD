"""Seal the local 0.2.3 test build through the project packager; never deploy."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile

MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/0.2.3'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert not (OUT/'SEALED.json').exists()
record_path=OUT/'BUILD.json';record=json.loads(record_path.read_text('utf8'))
assert record['version']=='0.2.3' and record['asi_sha256']==sha(OUT/'MaShangWuQiAnFang.asi')
assert record['checks']['live_replay'].startswith('PASS')
for path,digest in record['sources'].items():assert sha(MOD/path)==digest,path
compat=json.loads((MOD/'research/compatibility/CANDIDATE.json').read_text('utf8'));assert not compat['overlaps']
record.update(status='test; gameplay verification pending',
    live_limit='PID12264 current 0.2.2 runtime audit; historical flat/obstacle reader traces replayed. 0.2.3 changes placement only and removes all animation overrides. New visuals pending.',
    tests={p.name:sha(p) for p in OUT.glob('*.log')},
    compatibility_record='research/compatibility/CANDIDATE.json',
    removed_animation_overrides=True)
record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
baseline=MOD/'build/pinyin-release';payload=baseline/'payload'
assert payload.is_dir()
shutil.copyfile(OUT/'MaShangWuQiAnFang.asi',payload/'MaShangWuQiAnFang.asi')
shutil.copyfile(MOD/'MaShangWuQiAnFang.ini',payload/'MaShangWuQiAnFang.ini')
old_resources=payload/'Resources'
if old_resources.exists():
    assert old_resources.resolve()==(MOD.resolve()/'build/pinyin-release/payload/Resources')
    preserved=MOD/'build/0.2.2/Resources'
    for p in old_resources.rglob('*'):
        if p.is_file():assert (preserved/p.relative_to(old_resources)).is_file() and sha(p)==sha(preserved/p.relative_to(old_resources))
    shutil.rmtree(old_resources)

readme='''马上武器安放 0.2.3 — 位置测试版，游戏效果待验收
适配：Crimson Desert 1.0.0.2850，仅克里夫与已识别普通马、副剑/剑鞘。

按用户最新红框校准：保留马左侧和宽面朝马，向马头移近，并反转15度倾斜。
配置默认：LeftMeters=0.24、ForwardMeters=0.20、HeightMeters=1.65，单位米，修改后重启。
本次从旧版马局部Z=+0.55改为-0.20，剑柄向马头移动0.75米；因倾角反转，剑身中心位移较小。红框最终贴合待画面验证。
保留障碍父对象支持：正常父链校验后使用马的世界坐标；未知/失效父对象拒绝。

用户已取消动画替换：本包不含Resources，不修改PAA、PAAC、手部追踪或拔收时机。
重要安装步骤：自行退出游戏，在DMM同时停用旧版ASI和旧版Resources，重新挂载以撤销旧动画覆盖。
导入本ZIP后仅启用MaShangWuQiAnFang ASI，再启动游戏。新包没有Resources组件。
ASI和MaShangWuQiAnFang.ini同名同目录。不要同时启用两个版本，也不要继续启用旧版动画资源。

上马自动安放，无需按键。拔收使用原版动作，保留剑归手/鞘留马侧的显示逻辑。
测试：对照红框检查位置及前倾；拔收副剑、走动转弯、过障碍、在障碍上站立、下马。
不同马具与剑长可能仍需位置校准；不把本地测试当作游戏画面验收。
撤销：DMM禁用本ASI、重新启动；若旧版Resources仍开着，必须另行禁用并重新挂载。
不支持运行中热卸载。

本地验证：24万帧状态恢复、双加载顺序2万帧、宽面/15度、多朝向分块、平地和障碍样本回放、原生世界坐标接口、错误宿主和ZIP/SHA。
本Mod两个钩子与九个正式包46入口无重叠；第三方完整兼容未知。
助手未部署或写游戏源目录/进程/存档，未主动退出游戏。
'''
(payload/'使用说明.txt').write_text(readme,encoding='utf-8-sig')
notice=payload/'THIRD_PARTY_NOTICES.txt'
notice.write_text(notice.read_text('utf8').replace('MaShangWuQiAnFang 0.2.2','MaShangWuQiAnFang 0.2.3'),encoding='utf8')
entries={p.relative_to(payload).as_posix():sha(p) for p in payload.rglob('*') if p.is_file()}
assert set(entries)=={'MaShangWuQiAnFang.asi','MaShangWuQiAnFang.ini','使用说明.txt','THIRD_PARTY_NOTICES.txt'}
input_record={'name':'马上武器安放','version':'0.2.3','asi_name':'MaShangWuQiAnFang.asi',
              'status':'test candidate','build_record':'build/0.2.3/BUILD.json','entries':entries}
(baseline/'INPUT.json').write_text(json.dumps(input_record,ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([sys.executable,str(ROOT/'tools/maintenance/repackage_pinyin.py'),'--test-mod','马上武器安放'],check=True)
package=MOD/'build/test-delivery/马上武器安放-0.2.3-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
    assert z.testzip() is None and set(z.namelist())==set(entries)
    for n,digest in entries.items():assert hashlib.sha256(z.read(n)).hexdigest()==digest
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
for folder in ('src','tests','tools'):
    shutil.copytree(MOD/folder,OUT/'source'/folder,ignore=shutil.ignore_patterns('__pycache__'))
shutil.copyfile(MOD/'MaShangWuQiAnFang.ini',OUT/'source/MaShangWuQiAnFang.ini')
(OUT/'SEALED.json').write_text(json.dumps({'version':'0.2.3','build_record_sha256':sha(record_path),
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
(MOD/'research/placement-0.2.3/DELIVERY.json').write_text(json.dumps({'package':str(package),'sha256':sha(package),
    'removed_old_packages':removed,'gameplay_verified':False},ensure_ascii=False,indent=2),encoding='utf8')
print('Verified and sealed:',package)
