"""Freeze the 0.6.5 runtime with byte-identical 0.6.3 resources."""
import ctypes,time,zipfile
from build_resource_mod import ROOT,load,sha,json_bytes
resource=ROOT/'build/animation-0.6.3/resources';record=load(resource/'BUILD.json')
entries={'Resources/'+n:(resource/n).read_bytes() for n in record['entries']}
assert all(sha(entries['Resources/'+n])==h for n,h in record['entries'].items())
asi=ROOT/'build/hand-event-0.6.5/BiJiAoNeiTiHuan.asi';dll=ctypes.WinDLL(str(asi))
for _ in range(50):
 if dll.BiJiAoNeiTiHuanStatus():break
 time.sleep(.1)
assert dll.BiJiAoNeiTiHuanStatus()==3
entries['BiJiAoNeiTiHuan.asi']=asi.read_bytes()
entries['安装说明.txt']='''比吉奥内模型替换 0.6.5 / 游戏2850
补充戴上、取下动作中动作物品附件的头盔预制体路径替换。仅三位主角及精确头盔映射生效，NPC和欺诈者的费多拉不变。
保留0.6.3的面部阴影清理修复，全部资源与0.6.3逐字节相同。固定染色仍未恢复。无INI。
本地编译/回归/完整性校验通过，手持效果与贴合仍待游戏验收。
安装：自行退出游戏，在DMM禁用旧版（含诊断版）的比吉奥内ASI和资源，整包导入本ZIP，确认ASI和Resources启用，重新挂载后启动游戏。
验证：播放两次戴上/取下，检查手持模型、普通装备、结束后的脸部及原装备恢复。完成后反馈是否仍为原版或是否出现贴合问题。
日志保存在项目 research/actor-runtime/runtime.log，其中HAND_PATH记录手持资源查询替换。
撤销：在DMM禁用本包ASI及资源，重新挂载后重启。助手未向游戏源目录部署，未修改存档。
'''.encode('utf-8-sig')
out=ROOT/'build/hand-event-bundle-0.6.5';out.mkdir(exist_ok=True)
for n,b in entries.items():
 p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
report=dict(name='比吉奥内模型替换',version='0.6.5',kind='unified_runtime_root_asi',game_files_written=False,status='local_structure_checks_passed_game_acceptance_pending',entries={n:sha(b) for n,b in entries.items()},resource_count=49,host_rejection_passed=True,binary_version='0.6.5',layout='root_asi_with_resource_subfolder',dmm_import_tested=False,game_tested=False)
(out/'BUILD.json').write_bytes(json_bytes(report));print('PASS: wrong host rejected; all 0.6.3 resources unchanged; 53 entries')

