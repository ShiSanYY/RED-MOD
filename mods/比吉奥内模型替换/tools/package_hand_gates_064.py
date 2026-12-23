"""Package the diagnostic only; preserve the current 0.6.4 release."""
import ctypes, hashlib, json, time, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(data):return hashlib.sha256(data).hexdigest()
baseline=ROOT/'dist/比吉奥内模型替换-0.6.4-2850-DMM.zip'
assert sha(baseline.read_bytes())=='af15e3e12ecfb86ed03e3e1ba03e06b844629a2717bb6fabd6d3dfac71bd7e51'
folder=ROOT/'build/hand-gates-0.6.4'
asi=folder/'BiJiAoNeiTiHuan.asi'
dll=ctypes.WinDLL(str(asi))
for _ in range(50):
 if dll.BiJiAoNeiTiHuanStatus():break
 time.sleep(.1)
assert dll.BiJiAoNeiTiHuanStatus()==3
with zipfile.ZipFile(baseline) as z:entries={n:z.read(n) for n in z.namelist()}
original={n:sha(b) for n,b in entries.items()}
entries['BiJiAoNeiTiHuan.asi']=asi.read_bytes()
entries['安装说明.txt']='''比吉奥内手持加载条件诊断（基于0.6.4 / 游戏2850）
本包不是手持修复版。保留0.6.4全部资源及已验收的阴影清理，仅增加手持加载入口、角色判断、资源查询分支及失败条件的计数和限量日志。最多记录80次，无INI。
请自行退出游戏，在DMM禁用旧比吉奥内ASI和资源，再整包导入本ZIP，启用ASI与Resources并重新挂载，然后启动游戏。
进入存档后播放两次比吉奥内戴上、取下动作，回复“完成”。助手将读取项目日志，不需要另外上传文件。
日志：E:\\RED MOD\\mods\\比吉奥内模型替换\\research\\actor-runtime\\runtime.log
撤销：禁用诊断ASI及资源，重新导入dist中的原0.6.4包并挂载重启。
未自动部署游戏目录，未修改存档。正式0.6.4包保留。
'''.encode('utf-8-sig')
out=folder/'比吉奥内手持诊断-0.6.4-2850-DMM.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for n,b in entries.items():z.writestr(n,b)
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None and len(z.namelist())==len(entries)==53
 assert all(z.read(n)==b for n,b in entries.items())
 assert all(sha(z.read(n))==h for n,h in original.items() if n not in ('BiJiAoNeiTiHuan.asi','安装说明.txt'))
 assert not any(n.endswith('.ini') for n in z.namelist())
out.with_suffix('.zip.sha256').write_text(sha(out.read_bytes())+'  '+out.name+'\n',encoding='utf-8')
report=dict(kind='diagnostic_only',source='src/hand-gates-0.6.4',baseline_sha256=sha(baseline.read_bytes()),zip_sha256=sha(out.read_bytes()),asi_sha256=sha(asi.read_bytes()),entries=53,all_resource_bytes_unchanged=True,wrong_host_rejected=True,game_tested=False,game_files_written=False)
(folder/'VALIDATION.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))

