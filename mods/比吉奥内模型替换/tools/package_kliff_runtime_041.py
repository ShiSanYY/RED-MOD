"""Prepare one DMM archive with directly included resource and ASI components."""
import ctypes,time
from build_resource_mod import ROOT,load,sha,json_bytes
VERSION='0.4.1'
def main():
 resource=ROOT/'build/actor-runtime/resources';record=load(resource/'BUILD.json')
 data={n:(resource/n).read_bytes() for n in record['entries']};assert all(sha(b)==record['entries'][n] for n,b in data.items())
 asi=ROOT/'build/kliff-runtime-0.4.1/BiJiAoNeiTiHuan.asi';dll=ctypes.WinDLL(str(asi))
 for _ in range(50):
  if dll.BiJiAoNeiTiHuanStatus():break
  time.sleep(.1)
 assert dll.BiJiAoNeiTiHuanStatus()==3
 entries={'Resources/'+n:b for n,b in data.items()}
 entries['BiJiAoNeiTiHuan.asi']=asi.read_bytes()
 entries['安装说明.txt']=INSTRUCTIONS.encode('utf-8-sig')
 out=ROOT/'build/unified-runtime-0.4.1';out.mkdir(exist_ok=True)
 for name,b in entries.items():
  dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
 report=dict(name='比吉奥内模型替换',version=VERSION,kind='unified_runtime_root_asi',game_files_written=False,status='local_structure_checks_passed_game_acceptance_pending',entries={p:sha(b) for p,b in entries.items()},host_rejection_passed=True,binary_version=VERSION,layout='root_asi_with_resource_subfolder',dmm_import_tested=False,game_tested=False)
 (out/'BUILD.json').write_bytes(json_bytes(report));print('Single DMM archive baseline: 53 resources + ASI; no nested ZIPs; live DMM import pending')
INSTRUCTIONS=r"""比吉奥内模型替换 0.4.1（游戏构建2850，诊断版）

固定使用此前捕获的霜降诅咒头盔（Frostcursed Plate Helm）模型、染色和材质。仅克里夫装配时替换；德米安、翁卡、NPC和未知身份保持原版。共用背包图标仍替换，名称、说明、属性和原动作保持。

只有一个安装ZIP，不要解压后分别导入，不要寻找第二个安装包。
1. 先退出游戏；在DMM禁用并移除旧0.1.0、0.2.x、0.3.x比吉奥内包与残留ASI，避免同资源重复挂载和同名ASI占用。
2. 将“比吉奥内模型替换-0.4.1-2850-DMM.zip”整包导入DMM一次。若报文件占用，请先停止导入并查明占用进程，不要反复覆盖。
3. 启用包内资源，并在ASI页确认BiJiAoNeiTiHuan已列出且启用。两个组件均必需；没有INI。
4. 重新挂载并启动游戏，验证读档、克里夫佩戴/卸下、角色切换、NPC及比吉奥内使用演出。

包内根目录BiJiAoNeiTiHuan.asi是角色校验插件，Resources是资源组件；没有Plugin子目录、dmm_pack.json或内层ZIP。0.4.1在0.4.0的装配钩子入口加入限量诊断日志，以确定克里夫身份或原版头盔来源哪一步未被识别；不保证本版立即改变外观。53项固定外观资源与0.4.0完全相同。DMM导入和游戏效果仍待验证。ASI页出现文件不等于已启用；保留DMM日志供排查。

身份校验使用装配节点的克里夫appearance白名单，不使用易变实例编号。未知演出对象不全局替换；NPC学者手持演出头盔保持原版。克里夫使用演出是目标范围，具体覆盖和贴合仍待实测。
运行日志：E:\RED MOD\mods\比吉奥内模型替换\research\actor-runtime\runtime.log。
本地检查不等于模型、染色或卸下逻辑已在游戏验证。助手未部署游戏目录。
撤销：在DMM禁用本包资源及BiJiAoNeiTiHuan插件，重新挂载并重启游戏。
"""
if __name__=='__main__':main()
